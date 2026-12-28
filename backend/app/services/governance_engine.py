"""
Governance Engine orchestrator — wires Phases 1-12 together into one
callable per symbol: Feature Engine → Rule Engine → Four Scores →
Decision Engine → Explainability → Confidence Score.

Purely additive: does not import from or modify analysis.py, scores.py,
or governance.py — every existing page (AI page, per-holding tabs,
portfolio-wide Governance page) keeps using the old finance_score exactly
as before. This powers a new endpoint only, so the old and new engines can
run side by side until the frontend is ready to switch over.
"""

from __future__ import annotations

from typing import Optional

from app.services import cache

GOVERNANCE_V2_TTL = 24 * 60 * 60


async def evaluate_company(symbol: str, db=None, company_status: Optional[str] = None,
                           sector: Optional[str] = None,
                           with_decision: bool = True) -> Optional[dict]:
    """`with_decision=False` يُسقط نداءَ مُنتِج القرار الواحد ويكتفي بدرجة
    السلامة — لجدولةِ الدرجات التي لا تقرأ القرارَ أصلاً، فلا تثقُل."""
    from app.services.governance_rules import rules_version
    # ‏D671: وبصمةُ المحرّك أيضاً — كان المفتاحُ يتبع ملفَّ القواعد وحده، فتعديلُ المؤشّرات أو الثقة يبقى خلف كاشٍ يومٍ كامل
    from app.services.analysis import _ENGINE_V
    ck = f"governance_v2:{symbol}:{sector or ''}:{rules_version()}:{_ENGINE_V}:{int(with_decision)}"  # auto-busts on any rules edit
    cached = cache.get(ck)
    if cached is not None:
        return cached

    from app.services.market_data import market_service
    from app.services import technical
    from app.services.valuation import get_valuation_context
    from app.services.four_scores import (
        build_features, compute_four_scores, technical_to_timing_snapshot,
        valuation_to_snapshot, hard_filter_flags_from_company, resolve_sector,
    )
    from app.services.decision_engine import decide
    from app.services.explainability import explain
    from app.services.confidence import compute_confidence

    data = await market_service.get_financials(symbol)
    periods = (data or {}).get("periods") or []
    if not periods:
        return None

    info = await market_service.get_company_info(symbol) or {}
    # The canonical Arabic sector (Company.sector, e.g. "البنوك") drives every
    # sector-archetype exemption. Yahoo returns English ("Financial Services"),
    # which never matches the archetype map — so the DB sector wins, falling
    # back to a resolver that maps Yahoo English → Arabic (or looks the symbol
    # up) only when no DB sector was passed.
    resolved_sector = sector or resolve_sector(info.get("sector"), symbol)
    history = await market_service.get_history(symbol, "1y")
    tech = technical.analyze(history) if history else None

    valuation_ctx = None
    if db is not None:
        try:
            valuation_ctx = await get_valuation_context(
                db, symbol, resolved_sector, info.get("pe_ratio"), info.get("price_to_book"),
            )
        except Exception as e:
            from loguru import logger
            logger.debug(f"Valuation lookup skipped for {symbol}: {e}")

    # المصدرُ الواحد للسمات — يُدقّق الأساسيات ويضيف أركان الإطار القطاعيّ،
    # فيرى هذا المحرّك ما تراه صفحة الشركة بالضبط (انظر
    # `four_scores.build_company_features`).
    from app.services.four_scores import build_company_features
    features, info, _q = build_company_features(
        periods, info=info, sector=resolved_sector,
        valuation_snapshot=valuation_to_snapshot(info, valuation_ctx),
        timing_snapshot=technical_to_timing_snapshot(tech),
        hard_filter_flags=hard_filter_flags_from_company(company_status),
        symbol=symbol,
    )
    scores = compute_four_scores(features, sector=resolved_sector)
    from app.services.decision_engine import evaluate_decision, ABSTAIN
    decision = evaluate_decision(scores, features, resolved_sector)
    explanation = explain(scores, decision)
    confidence = compute_confidence(features)

    from app.services.four_scores import composite_finance_score
    from app.services.financial_narrative import rule_based_narrative
    from app.services.expert_panel import build_expert_panel
    # ══ الدرجةُ من المحرّك الأصليّ ══ (بأمر المالك)
    # ستُّ إشاراتٍ كلٌّ منها سطرٌ يراه المستثمر في جدول القوائم نفسِه:
    # نموُّ الإيراد · جودةُ الأرباح · العائدُ على حقوق الملكية · هامشُ
    # التدفّق الحرّ · اتّجاهُ المديونية · تغطيةُ الفوائد. والبنوكُ والتأمين
    # تُعفى من ثلاثٍ منها، ويُستدَلّ عليها **من البيانات لا من اسم
    # القطاع**. وكانت الدرجةُ تأتي من `composite_finance_score` فانفصل
    # الرقمُ عن الجدول الذي تحته. (D151)
    from app.services.scores import governed_finance_score     # ‏D640: المنتِجُ الواحد بخطوطه الحمراء
    finance, _red, _warn = governed_finance_score(periods, symbol)
    narrative = rule_based_narrative(scores, explanation)
    if _red and finance == 0:                                    # ‏D640: يُستبعد ويُقال السبب — كالصفحة
        from app.services.scores import exclusion_verdict
        narrative = exclusion_verdict(_red)
    panel = build_expert_panel(features, resolved_sector, scores)  # the expert consensus

    # When the panel couldn't be adequately informed, the system abstained —
    # the UI must then withhold the (untrustworthy) numeric grade and tell
    # the user to research, rather than showing a fabricated score.
    evaluable = decision.matched_rule_id != "insufficient_data"
    scores_view = scores.to_dict()
    confidence_view = {
        "score": confidence.score, "warning": confidence.warning,
        "years_available": confidence.years_available,
        "completeness_pct": confidence.completeness_pct,
        "stability": confidence.stability, "stability_label": confidence.stability_label,   # ‏D675
    }

    # ══ مُنتِجٌ واحدٌ للقرار — والبطاقةُ تعرضه ولا تصنعه ══ (D166)
    # كان هذا المحرّكُ يُخرج `decision` خاماً من محرّك القواعد مباشرةً،
    # بينما `analysis.py` يمرّره على ستِّ بوّاباتِ أمان: خطٌّ أحمر ⇐ تجنّب،
    # ولا قيمةَ عادلة ⇐ امتناع، وتغطيةٌ دون ‎٦٠٪ ⇐ انتظار، ومسارٌ واحد أو
    # تقديرٌ شاذّ أو سوقٌ موازية ⇐ انتظار. فاختلف الحكمُ في ‎١٦ من ‎٣٠
    # شركةً حقيقيةً قِست على الخادم: البطاقةُ تقول «شراء قوي» لشركةٍ قرّر
    # التطبيقُ نفسُه «انتظار»، وتُصدر حكماً على أربعٍ امتنع عن الحكم عليها.
    #
    # والعلاجُ ليس نسخَ البوّابات هنا — النسخُ هو الذي أحدث الانحراف. بل
    # مُنتِجٌ واحد: `analyze_company` يصنع القرار، وهذه البطاقةُ تقرؤه.
    # فالتطابقُ بالبناء لا بالانضباط، ولا يمكن لأحدهما أن يسبق الآخر.
    if with_decision:
        try:
            from app.services.statement_freshness import analyze_company
            _a = await analyze_company(symbol, info.get("name") or symbol,
                                       db=db, allow_supplement=False)
            _d = (_a or {}).get("decision") or {}
            # ══ ولا القرارُ وحدَه ══ (D173)
            # وُحِّد القرارُ في D166 وبقي كلُّ ما حوله من مسارٍ ثانٍ: هذا
            # المحرّكُ يبني سماتِه وأركانَه ومجلسَه بنفسه، فخرجت الشركةُ
            # الواحدة بمجلسٍ من قراءةٍ واحدة في النافذة وأربعٍ في تبويب
            # التقييم، وبـ«بانتظار القوائم» هنا و‎74/100 هناك. والمالكُ
            # يقرأ الشاشتين عن الورقة نفسِها في الدقيقة نفسِها.
            #
            # فما ينشره المنتِجُ الواحد يُقرأ منه: المجلسُ والأركانُ
            # والثقةُ وأهليّةُ الحكم. وما لا ينشره — كالسرد ومعيار القطاع —
            # يبقى محسوباً هنا.
            if _a:
                if _a.get("expert_panel"):
                    panel = _a["expert_panel"]
                if _a.get("scores"):
                    scores_view = _a["scores"]
                if _a.get("confidence"):
                    confidence_view = _a["confidence"]
                if _a.get("evaluable") is not None:
                    evaluable = bool(_a["evaluable"])
                if _a.get("score") is not None:
                    finance = _a["score"]
            if _d.get("raw"):
                decision_view = {
                    "decision": _d.get("label") or _d["raw"],
                    "raw": _d["raw"],
                    "rule_id": _d.get("rule_id") or decision.matched_rule_id,
                    "reason": _d.get("reason") or decision.reason,
                }
            else:
                decision_view = None
        except Exception as e:                                    # noqa: BLE001
            from loguru import logger
            logger.warning(f"one-decision lookup failed for {symbol}: {e}")
            decision_view = None
    else:
        decision_view = None

    # الاحتياطُ الصريح: إن تعذّر مُنتِجُ القرار فلا يُعرض حكمٌ خامٌّ لم يمرّ
    # على البوّابات — الامتناعُ أصدقُ من «شراء» ألغاه التطبيقُ في شاشةٍ أخرى.
    if decision_view is None:
        decision_view = {"decision": ABSTAIN, "raw": ABSTAIN,
                         "rule_id": "decision_unavailable",
                         "reason": "تعذّر إصدارُ القرار الموحَّد لهذه الورقة الآن."}

    # الدرجةُ العامّة أساسيةٌ بحتة — والتوقيتُ الفنّيُّ لا يدخل الحكم.
    # وتُقرأ **بعد** المنتِج الواحد لا قبله: كانت تُثبَّت في الأعلى ثمّ
    # تُحدَّث `finance` فيبقى `overall` على القيمة القديمة.
    overall = finance

    # ‏D1203: قوائمُ جاوزت تسعةَ أشهر ← لا درجةَ هنا كما في الصفحة، والقرارُ قرارُها
    from app.services import statement_freshness as _SF
    _was = _SF.old(symbol)
    if _was:
        evaluable, narrative = False, _SF.reason(_was)

    result = {
        "symbol": symbol,
        "sector": resolved_sector,
        "evaluable": evaluable,         # False → data too thin; grade withheld
        "finance_score": finance if evaluable else None,
        "overall": overall if evaluable else None,
        "narrative": narrative,         # the finance verdict sentence
        "expert_panel": panel,          # per-legend readings → the consensus
        "enriched_fields": (features.get("_enriched_fields") or {}).get("value"),
        "scores": scores_view,
        "decision": decision_view,
        "explanation": {
            "summary": explanation.summary,
            "strengths": explanation.strengths,
            "weaknesses": explanation.weaknesses,
            "improve": explanation.improve,
        },
        "confidence": confidence_view,
    }
    cache.set(ck, result, GOVERNANCE_V2_TTL)
    return result

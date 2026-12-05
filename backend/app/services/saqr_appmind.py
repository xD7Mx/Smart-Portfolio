"""‏D948: صقر يقرأ عقلَ التطبيق الواحد — محرّكاتُه ونماذجُه لكلّ سهمٍ سعوديّ.

المالك (2026-12-05): «التعلّمُ نوعان: نوعٌ أنا أسقيه به من تطبيقي الشامل، والنوعُ الآخر من صقر…». وقِيس: صقر يأخذ من محرّكات التطبيق
الدرجةَ الماليةَ بوّابةً وحدها، ولا يرى السعرَ العادلَ بنطاقه وثقته وسجلّه، ولا نجومَ تاسي، ولا نموذجَ الأبحاث (توقّعُ الربع القادم بخطئه،
والنموُّ المركّب، والموسمية، ومكرّرُ الربحية في نطاقه التاريخيّ، والسهمُ منذ 2010 مقابل تاسي، والتوزيعات)، ولا صافيَ أصول الريت —
وهي كلُّها في مخازن التطبيق ويقرؤها «رأيُ الذكاء» لكلّ شركة (‏app_mind، ‏D548).

فهنا الملفُّ نفسُه من المخازن وحدها (لا نداءَ لمصدرٍ ولا نموذج)، ومنه:
  · شاهدُ «محرّكات التطبيق» في مجلس صقر السعوديّ — فجوةُ السعر العادل بثقته، والدرجةُ المالية، وموقعُ المكرّر من تاريخه
  · وسطورُ الملفّ كلُّها في سياق قراءة صقر الأخيرة («الرابط») — فيزنها مع بقيّة الشواهد، وأرقامُها مقبولةٌ عند حارس الأرقام
"""
from __future__ import annotations

ROLE = "محرّكات التطبيق"
TTL = 6 * 3600


def facts(sym: str, price: float | None) -> dict:
    """ملفُّ الشركة من محرّكات التطبيق — مخبّأٌ ستَّ ساعات لكلّ رمزٍ وسعر."""
    from app.services import cache
    sym = str(sym).replace(".SR", "").strip()
    ck = f"saqr:appmind:{sym}:{round(price, 2) if isinstance(price, (int, float)) else '-'}"
    hit = cache.get(ck)
    if hit is not None:
        return hit
    from app.services.app_mind import engines, research
    from app.services.content_engine import fund_store_load
    row = (fund_store_load() or {}).get(sym) or {}
    fv = row.get("fair_value") if isinstance(row.get("fair_value"), (int, float)) else None
    up = round((fv / price - 1) * 100, 1) if fv and isinstance(price, (int, float)) and price > 0 else None
    score = row.get("finance_score") if isinstance(row.get("finance_score"), (int, float)) else None
    analysis = {"price": price, "fair_value": fv, "fair_value_low": row.get("fair_value_low"), "fair_value_high": row.get("fair_value_high"),
                "fair_value_conf": row.get("fair_value_conf"), "fair_value_track": row.get("fair_value_track"), "fair_value_upside_pct": up,
                "financial": {"score": score} if score is not None else {}}
    try:
        from app.services.research_model import note as _note
        n = _note(sym, price)
    except Exception:                                             # noqa: BLE001
        n = None
    lines = []
    try:
        lines = engines(analysis, sym) + research(n)
    except Exception:                                             # noqa: BLE001
        pass
    pb = (n or {}).get("pe_band") or {}
    out = {"fv": fv, "up": up, "conf": row.get("fair_value_conf"), "score": score,
           "pe_pos": pb.get("position") if isinstance(pb.get("position"), (int, float)) else None, "lines": lines,
           "asof": str(row.get("score_asof") or "")[:10] or None}
    cache.set(ck, out, TTL)
    return out


def member(side: str, f: dict | None) -> dict:
    """شاهدُ «محرّكات التطبيق»: السعرُ العادلُ بثقته قبل كلّ شيء، ثمّ الدرجةُ المالية، ثمّ المكرّرُ في نطاقه التاريخيّ."""
    from app.services.saqr_council import _m
    f = f or {}
    up, conf, score, pe = f.get("up"), str(f.get("conf") or ""), f.get("score"), f.get("pe_pos")
    if up is None and score is None and pe is None:
        return _m(ROLE, "na", "لا تقييمَ لمحرّكات التطبيق لهذه الشركة بعد")
    parts = []
    if up is not None:
        parts.append(f"السعرُ العادل {f['fv']:,.2f} (الفجوة {up:+.0f}٪" + (f"، ثقةٌ {conf}" if conf else "") + ")")
    if score is not None:
        parts.append(f"الدرجةُ المالية {score:g}/100")
    if pe is not None:
        parts.append(f"المكرّرُ عند المئين {pe:g} من تاريخه")
    weak = "منخفض" in conf
    cheap = up is not None and up >= 10 and not weak
    dear = (up is not None and up <= -15 and not weak) or (pe is not None and pe >= 90)
    good_co = score is None or score >= 60
    if side == "long":
        v = "ok" if cheap and good_co and not dear else "warn" if dear or (score is not None and score < 40) else "na"
    else:
        v = "ok" if dear else "warn" if cheap and good_co else "na"
    return _m(ROLE, v, " · ".join(parts))

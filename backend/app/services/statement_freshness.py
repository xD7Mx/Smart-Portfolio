"""‏D1203 — لا درجةَ ولا سعرَ عادلاً يُعرضان على قوائمَ أقدمَ من تسعة أشهر.

قرارُ المالك (2026-12-27) على بند تقرير الجودة: الشركةُ التي لا يملك التطبيقُ لها قوائمَ أحدثَ من 270 يوماً تخرج درجتُها
وسعرُها العادلُ «غير متوفّر» وبسببٍ ظاهر، وإصلاحُ قراءة القوائم نفسِها بعد صقر الأمريكيّ.

**شرطُ نشرٍ لا تعديلُ محرّك:** المحرّكُ المجمَّد (‏D635) يحسب كما كان ويُقاس كما كان، والحجبُ هنا وحدَه — وتقرؤه الشاشاتُ كلُّها:
صفوفُ السوق (‏`hide_row`)، وصفحةُ الشركة ومن يقرأ تحليلَها (‏`hide_analysis` و`analyze_company`)، وما يعرض درجةً بالرمز (‏`old`).

**والعمرُ من أحدث مصدرٍ يعرفه التطبيق:** ملفّاتُ «تداول» الربعيةُ والسنوية، وتاريخا آخر تحليلٍ محفوظ (سلسلةُ الدرجة، وأحدثُ ربعٍ
قرأه السعرُ العادل). قِيس 2026-12-28: لدن والرياض ريت ودراية ريت عمرُها في الصفّ 361 يوماً وقوائمُها حتى 2026-06-30 من مصدرٍ آخر —
فملفُّ «تداول» وحدَه كان يحجب رقماً سليماً. وما لا تاريخَ له في أيّ مصدرٍ لا يُحكم عليه بالقِدم."""
from __future__ import annotations

import re
from datetime import date

MAX_DAYS = 270
RULE = "old_statements"
_ISO = re.compile(r"^20\d\d-\d\d-\d\d")
_CK = "stmt:newest:{}"
_TTL = 3600


def _day(v) -> str | None:
    s = str(v or "")[:10]
    return s if _ISO.match(s) else None


def age(asof, today: date | None = None) -> int | None:
    d = _day(asof)
    try:
        return ((today or date.today()) - date.fromisoformat(d)).days if d else None
    except ValueError:
        return None


def is_old(asof, today: date | None = None) -> bool:
    n = age(asof, today)
    return n is not None and n > MAX_DAYS


def reason(asof) -> str:
    return f"آخر قوائم مالية متاحة بتاريخ {_day(asof)}، وقد مضى عليها أكثر من تسعة أشهر."


def _base(symbol) -> str:
    return str(symbol or "").replace(".SR", "").strip()


def newest(symbol) -> str | None:
    """تاريخُ أحدث قوائمَ للشركة السعودية في أيّ مصدرٍ يعرفه التطبيق — ولا نداءَ شبكةٍ هنا."""
    s = _base(symbol)
    if not (len(s) == 4 and s.isdigit()):
        return None                                              # السوقُ الأمريكيُّ وسواه: لا يُقاس بهذه المصادر
    from app.services import cache
    hit = cache.get(_CK.format(s))
    if hit is not None:
        return hit or None
    days: list[str] = []
    try:
        from app.services import tadawul_xbrl as X
        for kind in ("quarterly", "annual"):
            days += [d for d in (_day(p.get("as_of")) for p in X.for_symbol(s, kind) or []) if d]
    except Exception:                                             # noqa: BLE001
        pass
    if not days or is_old(max(days)):
        try:
            from app.services import lastgood
            a = lastgood.load(f"analysis:{s}.SR") or {}
            days += [d for d in (_day((a.get("governance_provenance") or {}).get("تاريخ الأرقام")), _day(a.get("fair_value_asof"))) if d]
        except Exception:                                         # noqa: BLE001
            pass
    top = max(days) if days else None
    cache.set(_CK.format(s), top or "", _TTL)
    return top


def old(symbol, *seen) -> str | None:
    """تاريخُ أحدث قوائمِ الشركة إن جاوز الحدَّ — وإلا فلا شيء. ‏`seen` تواريخُ يحملها السائلُ فتُحسب معها."""
    s = _base(symbol)
    if not (len(s) == 4 and s.isdigit()):
        return None
    days = [d for d in map(_day, seen) if d]
    if days and not is_old(max(days)):
        return None
    n = newest(s)
    top = max([*days, *([n] if n else [])], default=None)
    return top if top and is_old(top) else None


_ROW_NONE = ("finance_score", "fair_value", "fair_value_upside_pct", "fair_value_conf", "fair_value_track", "fair_value_low", "fair_value_high",
             "fair_value_calibrated", "fair_value_calibration_note")


def hide_row(r: dict) -> dict:
    """صفُّ السوق: تاريخُه أحدثُ ما نعرفه، وما قَدُم فلا درجةَ له ولا عادل — والحكمُ امتناعٌ كحكم المحرّك على من لا عادلَ له."""
    if r.get("stmt_asof") and not is_old(r["stmt_asof"]):
        return r
    top = newest(r.get("symbol"))
    if not top:
        return r
    r = {**r, "stmt_asof": top, "stmt_age_days": age(top)}
    if not is_old(top):
        return r
    r.update({k: None for k in _ROW_NONE if k in r})
    r.update({"finance_score": None, "fair_value": None, "stmt_old": True, "fair_value_unavailable": reason(top), "finance_score_unavailable": reason(top)})
    if r.get("decision") is not None and not r.get("red_lines"):
        from app.services.decision_engine import ABSTAIN, public_label
        r["decision"] = public_label(ABSTAIN)
    return r


def hide_rows(rows: list | None) -> list | None:
    return [hide_row(r) if isinstance(r, dict) else r for r in rows] if rows else rows


def hide_analysis(data: dict | None, symbol=None) -> dict | None:
    """تحليلُ الشركة كما يُعرض: نسخةٌ لا تمسّ المخزَّن."""
    if not isinstance(data, dict):
        return data
    prov = data.get("governance_provenance") or {}
    top = old(symbol or data.get("symbol"), prov.get("تاريخ الأرقام"), data.get("fair_value_asof"))
    if not top:
        return data
    why = reason(top)
    from app.services.decision_engine import ABSTAIN, decision_color, is_public_mode, public_label
    out = {**data, **{k: None for k in data if k.startswith("fair_value")}}
    out.update({
        "fair_value": None, "fair_value_asof": top, "fair_value_age_days": age(top), "fair_value_stale": True,
        "fair_value_unavailable_reason": why, "fair_value_detail": {"value": None, "data_asof": top, "unavailable_reason": why},
        "financial": {**(data.get("financial") or {}), "score": None, "verdict": why},
        "score": None, "ai_score": None, "evaluable": False, "narrative": why, "decision_ceiling": None, "stmt_old": True,
    })
    if not data.get("red_lines"):
        out["decision"] = {"label": public_label(ABSTAIN), "raw": ABSTAIN, "rule_id": RULE, "color": decision_color(ABSTAIN), "reason": why,
                           "public_mode": is_public_mode()}
    return out


async def analyze_company(symbol: str, name: str | None = None, db=None, **kw) -> dict | None:
    """تحليلُ المحرّك كما يُعرض — لكلّ من يقرأ التحليلَ ليعرضه. والمسحةُ والقياسُ يقرآن المحرّكَ نفسَه."""
    from app.services import analysis
    return hide_analysis(await analysis.analyze_company(symbol, name, db=db, **kw), symbol)

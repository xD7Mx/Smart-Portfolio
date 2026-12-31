"""‏D1261 — إدارةُ المخاطر للمحفظة كلِّها، بمفتاحٍ واحد.

المالك 2026-12-31: «إدارة المخاطر اجعل لها زر تفعيل، عندما تكون مفعلة فهي تعمل بشكل عام لحماية رأس المال للمحفظة بغض النظر عن المسار نفسه».
وكانت للمضاربة اليومية وحدَها (‏D1236)، ومسارُ الارتداد والنطاقُ اليوميّ يعملان بجانبها بلا حدٍّ منها ولا وقف.

- مفعّلة (وهي كذلك ما لم يوقفها المالك): لا تزيد صفقةُ أيّ مسارٍ على «مبلغ الصفقة» (‏room)، ويُباع مركزُه عند وقف الخسارة أو الوقف المتحرّك أو الهدف (‏out) — أو بقاعدة
  مساره إن سبقتها. وما لا يُباع قبل حسمه (النطاقُ اليوميّ) لا تزيد كلفتُه كلُّها على «الخسارة عند الوقف» (‏worst)، فلا تخسر صفقةٌ في المحفظة أكثرَ ممّا على البطاقة.
- موقوفة: كلُّ مسارٍ بقاعدته وحدَها. وقاعدةُ المضاربة اليومية المقيسةُ (‏saqr_day.AUTO) فيها وقفاها، فلا يبقى عقدٌ بلا وقفٍ لمجرّد إيقافها.
- وما ضبطه المالكُ على مركزٍ بنفسه يتقدّم عليها، وما اشتراه بيده لا يُباع عنه.
- لمحفظة صقر الأمريكية على الحساب التجريبيّ. والامتحاناتُ خارجها: حجمُها ثابتٌ بأمره.
"""
from __future__ import annotations

import math

KEYS = ("size", "cut", "trail", "aim", "lots", "legs")
CODES = ("stop", "lock", "take")                                   # أسبابُ بيعها


def here(st: dict) -> bool:
    """ألِهذه المحفظة إدارةُ مخاطر؟"""
    from app.services import saqr_trader as T
    return st.get("market", "us") == "us" and not T.main_book(st)


def on(st: dict) -> bool:
    from app.services import saqr_trader as T
    return here(st) and bool(T.cfg(st).get("guard"))


def own(st: dict) -> dict:
    """ما حدّده المالكُ منها — ولا شيءَ منه وهي موقوفة."""
    from app.services import saqr_trader as T
    c = T.cfg(st)
    return {k: c.get(k) if on(st) else None for k in KEYS}


def room(st: dict) -> float:
    """مبلغُ الصفقة: أكبرُ ما تدخل به صفقةُ أيّ مسار — وبلا حدٍّ وهي موقوفة."""
    from app.services import saqr_day as DY
    from app.services import saqr_trader as T
    return min(DY.part(st) * T.equity(st), DY.CAP) if on(st) else math.inf


def worst(st: dict) -> float:
    """الخسارةُ عند الوقف: أكبرُ ما تكلّفه صفقةٌ لا تُباع قبل حسمها."""
    from app.services import saqr_day as DY
    return room(st) * (DY.rule(st)["cut"] or 100) / 100


def levels(st: dict, p: dict) -> dict | None:
    """وقفُ المركز ومتحرّكُه وهدفُه بالسعر — أو ‏None: ليس لها أن تبيعه."""
    from app.services import saqr_day as DY
    if not on(st) or not p.get("auto") or p.get("owner") or p.get("day") or p.get("rng"):
        return None                                               # صفقةُ المضاربة يحمل الوسيطُ وقفَيها (‏saqr_day)
    c, fp = DY.setup(st), float(p["entry_px"])
    return {"stop": round(fp * (1 - c["cut"]), 4) if c["cut"] else None, "lock": DY.floor(fp, float(p.get("peak") or 0), c["trail"], c["half"]), "aim": round(fp * (1 + c["aim"]), 4) if c["aim"] else None}


def _divided(p: dict, bid: float) -> bool:
    """أقُسمت أسهمُ الصندوق منذ آخر إغلاق (أو جُمعت)؟ سعرُها الجديدُ ليس ربحاً ولا خسارة — ويُصحَّح المركزُ آخرَ الجلسة (‏saqr_rebound)."""
    from app.services.saqr_rebound import split_of
    was = (p.get("eod") or {}).get("px")
    return bool(was) and bool(split_of(was, bid) or split_of(bid, was))


def out(st: dict, p: dict, bid: float | None) -> tuple[str, str] | None:
    """(السبب، الشرح) متى بلغ مركزُ أيّ مسارٍ وقفَه أو متحرّكَه أو هدفَه — أو ‏None."""
    if not bid or _divided(p, bid):
        return None
    if not p.get("owner"):
        p["peak"] = max(float(p.get("peak") or 0), bid)           # ويُحفظ أعلاه وهي موقوفة، فإن شُغّلت عرفته
    x = levels(st, p)
    if not x:
        return None
    if x["aim"] and bid >= x["aim"] - 1e-9:
        return "take", f"سعر الطلب {bid:.2f} بلغ الهدف {x['aim']:.2f} في إدارة المخاطر."
    if x["stop"] and bid <= x["stop"] + 1e-9:
        return "stop", f"سعر الطلب {bid:.2f} عند وقف الخسارة {x['stop']:.2f} في إدارة المخاطر."
    if x["lock"] and bid <= x["lock"] + 1e-9:
        return "lock", f"سعر الطلب {bid:.2f} عند الوقف المتحرك {x['lock']:.2f} بعد أعلى سعر {p['peak']:.2f}."
    return None

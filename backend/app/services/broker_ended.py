"""‏D1211 — ما انتهى من عقود المؤشّر بإغلاق يومه في حساب الوسيط: كم دفع، وأين يدخل في ربح اليوم.

المالك 2026-12-29: «يوم الخميس كان رابح… الآن أنا أنظر وجدت الخسارة، هل هي مقصودة». وكان الحسابُ رابحاً: الوسيطُ يُخرج العقدَ المنتهيَ بتنفيذٍ سعرُه
صفرٌ بلا علامة أمر، ويدفع حقَّه نقداً وحدَه ولا يُدخله في «ربح اليوم» ولا «المحقّق» حتى يُصفَّرا منتصفَ الليل في نيويورك — فعقدٌ كلفتُه
72.27$ دُفع فيه 100$ عُرض خسارةً ‎−72.27$‎ وصفُّه «بيع 0$» (قِيس 2026-12-28، والنقدُ زاد 100.19$).

  فيُحسم هنا من إغلاق المؤشّر الرسميّ كما تُحسم الدفاتر، ولا يُضاف ما دُفع إلى الرقمين إلا وقد قيّد الوسيطُ كلفةَ العقد فيهما (‏rpnl من
  ‏docker/ibgw/bridge.py) ولم يُدخل دفعتَه: عقودُ XSP تتداول ليلاً فيُصفَّر يومُها قبل أن تُخرَج ولا يُقيَّد عليها شيء.
  وما لم يُعرف إغلاقُه أو قيدُه بعدُ ⇐ الرقمان «غير متوفّر» — لا خسارةٌ لم تقع.
"""
from __future__ import annotations

import asyncio
from datetime import date, datetime, timezone

CASH = ("XSP", "XSPBW")                         # تُحسم نقداً — وعقودُ الأسهم والصناديق تُسلَّم أسهماً، فتبقى كما قالها الوسيط
_CLOSE: dict[str, float] = {}                   # الإغلاقُ الرسميُّ ليومه — يُقرأ مرّةً واحدة


def is_end(f: dict) -> bool:
    return f.get("sec") == "OPT" and f.get("sym") in CASH and f.get("px") == 0 and not f.get("ref") and all(f.get(k) for k in ("strike", "right", "expiry", "qty"))


def _long(f: dict) -> bool:
    """خرج ببيعٍ ⇐ كان مشترًى."""
    return str(f.get("side")) in ("SLD", "SELL")


def _n(f: dict) -> float:
    return float(f["qty"]) * float(f.get("mult") or 100)


def pays(f: dict, close: float) -> float:
    """ما يدفعه العقدُ الواحد من الدولار عند هذا الإغلاق — و‏XSP عُشرُ المؤشّر بخانتين."""
    x, k, up = round(close / 10, 2), float(f["strike"]), f["right"] == "C"
    return float((x >= k) is up) if f["sym"] == "XSPBW" else round(max(x - k if up else k - x, 0.0), 2)


def extra(f: dict, close: float | None) -> float | None:
    """ما ينقص رقمَي اليوم من هذا العقد — وصفرٌ متى لم يدفع أو لم يُقيَّد أو قُيّد بدفعته، وNone متى لم يُعرف."""
    if close is None:
        return None
    due = pays(f, close) * _n(f)
    if not due:
        return 0.0
    if "rpnl" not in f:
        return None
    got = f["rpnl"]
    return 0.0 if got is None or (_long(f) and got > 0) else due if _long(f) else -due


def rows(over: list[dict], close: float | None) -> list[dict]:
    """كما تعرضها الدفاتر: العقدُ اليوميُّ وحدَه، والعقدان معاً بحدّ المبيع وعرضهما (وما تقاطع من الأوامر يُخرجه الوسيطُ زوجاً أعرض)، وما بقي بلا قرينٍ وحدَه."""
    def row(f: dict, n: float, pay: float | None, **k) -> dict:
        return {**{i: f.get(i) for i in ("sym", "sec", "right", "strike", "expiry", "mult", "local")}, "qty": n / float(f.get("mult") or 100),
                "w": None, "of": None, "pl": None, "pay": None if pay is None else round(pay, 2), **k}

    def alone(f: dict, n: float) -> dict:
        got, more = f.get("rpnl"), extra(f, close)
        return row(f, n, None if close is None else pays(f, close) * n * (1 if _long(f) else -1), pl=None if got is None or more is None or n != _n(f) else round(got + more, 2),
                   **({"w": 0, "of": n} if f["sym"] == "XSPBW" else {}))
    pair = lambda f: f["sym"] == "XSP" and f["right"] == "P"   # noqa: E731
    out = [alone(f, _n(f)) for f in over if not pair(f)]
    low = [[f, _n(f)] for f in sorted(over, key=lambda f: -f["strike"]) if pair(f) and _long(f)]
    for f in sorted((f for f in over if pair(f) and not _long(f)), key=lambda f: f["strike"]):
        n = _n(f)
        for b in low:
            q, w = min(n, b[1]), round(f["strike"] - b[0]["strike"], 2)
            if q > 0 and w > 0:
                n, b[1] = n - q, b[1] - q
                out.append(row(f, q, None if close is None else (w - pays(f, close) + pays(b[0], close)) * q, w=w, of=w * q))
        out += [alone(f, n)] if n else []
    return sorted(out + [alone(f, n) for f, n in low if n], key=lambda r: (r["expiry"], r["strike"]))


async def close_of(e: str) -> float | None:
    from app.services import saqr_range as RG
    from app.services.saqr_replay import _clock
    day = f"{e[:4]}-{e[4:6]}-{e[6:8]}"
    if day not in _CLOSE:
        px = await RG.close_of(day, _clock(date.fromisoformat(day)), datetime.now(timezone.utc))
        if px is not None:
            _CLOSE[day] = px
    return _CLOSE.get(day)


async def settled(snap: dict, wait: float) -> dict:
    """اللقطةُ وما انتهى فيها صفوفٌ وحدَها (‏ended) بما دفعه، وربحُ اليوم والمحقّقُ به."""
    over = [f for f in snap.get("fills") or [] if is_end(f)]
    if not over:
        return snap
    seen, add = [], 0.0
    for e in sorted({f["expiry"] for f in over}):
        try:
            px = await asyncio.wait_for(close_of(e), max(0.1, wait))
        except Exception:                                         # noqa: BLE001 — يُسأل عنه في القراءة التالية
            px = None
        part = [f for f in over if f["expiry"] == e]
        more = [extra(f, px) for f in part]
        seen, add = seen + rows(part, px), None if add is None or None in more else add + sum(more)
    pnl = {k: v if v is None or k not in ("daily", "real") else None if add is None else round(v + add, 2) for k, v in (snap.get("pnl") or {}).items()}
    return {**snap, "pnl": pnl, "fills": [f for f in snap["fills"] if not is_end(f)], "ended": seen}

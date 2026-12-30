"""‏D1064 — صقرُ الأمريكيّ وحسابُ المالك التجريبيّ في IBKR: عميلُ خادم التطبيق لوسيط البوّابة (‏docker/ibgw/bridge.py).

المالك 2026-12-16: «اريد ان يكون صقر هو مرآة للحساب داخل التطبيق… يضع مايراه على انتركتيف عند الربط ويذهب عند فك الربط».
والمرحلةُ الأولى قراءةٌ فقط — حالُ الربط والملخّصُ والمراكزُ والأوامرُ والتنفيذات كما أكّدتها IBKR، لا كما نواها صقر:

- لا رمزَ للوسيط ⇒ «غير مربوط»، ولا طلبَ يخرج.
- خطٌّ ثانٍ بعد الوسيط: ما لا يقول عن نفسه إنه تجريبيٌّ (‏paper) ورقمُه المقنَّعُ يبدأ بـDU يُرفض ولا يُعرض.
- لا رقمَ مقدَّراً: الغائبُ يبقى None، والانقطاعُ يُقال بوقته.
- ‏D1101: ومتى رُبط الحسابُ الأساسيّ (‏IBKR_MODE=live تكتبه مهمّةُ الربط) لا يُقبل إلا هو (‏U)، كما لا يُقبل قبله إلا التجريبيّ.
"""
from __future__ import annotations

import time

import httpx

from app.core.config import settings


def configured() -> bool:
    return bool(settings.IBKR_BRIDGE_TOKEN)


NOT_OURS = "الحسابُ ليس الحسابَ المربوط — لا يُعرض منه شيء"


def live() -> bool:
    """‏D1101: البوّابةُ على حساب المالك الأساسيّ."""
    return configured() and settings.IBKR_MODE == "live"


def mode() -> str:
    """‏D1107: نوعُ الحساب المربوط — ‏live أو paper؛ وبه يُقارَن ختمُ كلّ أمر."""
    return "live" if live() else "paper"


def live_readonly() -> bool:
    """‏D1101: الأساسيُّ مربوطٌ للقراءة، ولم يفتح المالكُ أوامرَه بعد."""
    return live() and settings.IBKR_LIVE_ORDERS != "yes"


def paper_view(d) -> bool:
    return isinstance(d, dict) and d.get("paper") is True and str(d.get("account") or "").startswith("DU")


def ours(d) -> bool:
    """الحسابُ المربوطُ نفسُه: التجريبيُّ — أو الأساسيُّ متى رُبط، ولا يُقبل أحدُهما مكانَ الآخر."""
    if not live():
        return paper_view(d)
    return isinstance(d, dict) and d.get("paper") is False and str(d.get("account") or "").startswith("U")


AWAY = "تعذّر الوصولُ إلى وسيط IBKR"      # ‏D1249: لم يُعرف أوصل الأمرُ أم لا
OFF = "البوّابةُ غيرُ متّصلة"              # وهذه من البوّابة نفسِها: لم يصل — وما سواهما رفضٌ صريح


async def _get(path: str, timeout: float):
    if not configured():
        return None, "غير مربوط"
    url = settings.IBKR_BRIDGE_URL.rstrip("/") + path
    try:
        async with httpx.AsyncClient(timeout=timeout) as c:
            r = await c.get(url, headers={"X-Bridge-Token": settings.IBKR_BRIDGE_TOKEN or ""})
    except Exception as e:
        return None, f"{AWAY} ({type(e).__name__})"
    try:
        body = r.json()
    except ValueError:
        body = {}
    if r.status_code == 200:
        return body, None
    return None, (body.get("error") if isinstance(body, dict) else None) or f"ردّ الوسيط {r.status_code}"


async def health() -> dict:
    d, err = await _get("/health", 6.0)
    if d is None:
        return {"linked": configured(), "connected": False, "err": err}
    if d.get("connected") and not ours(d):
        return {"linked": True, "connected": False, "err": NOT_OURS}
    # ‏D1113: «قراءةٌ فقط» قفلُ التطبيق أيضاً — ففحصٌ لم يُجتَز يُبقيه مقفلاً والبوّابةُ مفتوحة
    return {"linked": True, **{k: v for k, v in d.items() if k != "fp"}, **({"readonly": True} if live_readonly() else {})}


async def snapshot(wait: float = 30.0) -> tuple[dict | None, str | None]:
    d, err = await _get("/snapshot", wait)
    if d is None:
        return None, err
    if not ours(d):
        return None, NOT_OURS
    return d, None


def partial(snap: dict | None) -> bool:
    """‏D1181: قائمةُ المراكز في اللقطة ناقصةٌ عمّا في الحساب (كما تقول البوّابة) — فلا يُستدلّ بغياب عقدٍ منها على شيء."""
    return snap is not None and snap.get("full") is False


async def _post(path: str, payload: dict, timeout: float = 30.0):
    """‏D1070: طلبٌ يكتب إلى الوسيط (أمرٌ أو إلغاء) — والوسيطُ نفسُه يحرس حدودَه ويرفض غيرَ التجريبيّ."""
    if not configured():
        return None, "غير مربوط"
    url = settings.IBKR_BRIDGE_URL.rstrip("/") + path
    try:
        async with httpx.AsyncClient(timeout=timeout) as c:
            r = await c.post(url, json=payload, headers={"X-Bridge-Token": settings.IBKR_BRIDGE_TOKEN or ""})
    except Exception as e:
        return None, f"{AWAY} ({type(e).__name__})"
    try:
        body = r.json()
    except ValueError:
        body = {}
    if r.status_code == 200:
        return body, None
    return None, (body.get("error") if isinstance(body, dict) else None) or f"ردّ الوسيط {r.status_code}"


OTHER = "الأمرُ لحسابٍ غيرِ الحساب المربوط — لم يُرسَل"


async def place(order: dict) -> tuple[dict | None, str | None]:
    """أمرٌ واحدٌ إلى الحساب المربوط (‏ref بعلامة صقر) — يعيد رقمَه وحالَه أو سببَ رفضه.
    ‏D1107: وعلى كلّ أمرٍ ختمُ حساب دفتره (‏acct — وما لا ختمَ له فللتجريبيّ)، ويُقابَل هنا بنوع الحساب المربوط ثمّ في الوسيط بحساب البوّابة نفسِها."""
    o = {**order, "acct": order.get("acct") or "paper"}
    if o["acct"] != mode():
        return None, OTHER
    return await _post("/order", o)


async def quotes(legs: list[dict]) -> tuple[list[dict] | None, str | None]:
    """‏D1107 (وعقدُ سهمٍ أو صندوقٍ منذ ‏D1253): طلبُ عقود XSPBW وعرضُها كما تقولهما IBKR الآن (متأخّرَين ربعَ ساعة) — قراءةٌ بلا أمر، لمحاكاة محفظة التجارب."""
    d, err = await _post("/quotes", {"legs": legs}, timeout=30.0)
    got = d.get("quotes") if isinstance(d, dict) else None
    return (got, None) if isinstance(got, list) and len(got) == len(legs) else (None, err or "ردٌّ غيرُ مفهوم من الوسيط")


async def cancel(prefix: str) -> tuple[dict | None, str | None]:
    """إلغاءُ أوامر صقر المفتوحة ببادئة علامتها."""
    return await _post("/cancel", {"prefix": prefix})


async def reconnect() -> tuple[dict | None, str | None]:
    """‏D1091: إعادةُ البوّابة بطلب المالك (زرُّ «تحديث» في «الوسيط» والاتّصالُ منقطع) — دخولٌ جديدٌ خلال دقيقتين."""
    return await _post("/reconnect", {}, timeout=10.0)


async def hold(on: bool) -> tuple[dict | None, str | None]:
    """‏D1122: فكُّ الربط بأمر المالك أو إعادتُه — والردُّ حالُ البوّابة بعده (‏held وقتُ الفكّ أو None)."""
    return await _post("/hold", {"on": on}, timeout=10.0)


# ‏D1066: آخرُ لقطةٍ صحيحةٍ في ذاكرة الخادم — فإن انقطعت البوّابةُ عُرضت بوقتها موسومةً «آخرُ قراءة»، لا أرقاماً حيّةً ولا مقدَّرة
_LAST: dict = {}
# ‏D1129: والتطبيقُ ينتظر الجوابَ ثلاثين ثانية (‏api.ts) — فاللقطةُ التي تتأخّر عن هذا تُستبدل بآخر قراءةٍ بوقتها قبل أن ينقطع هو
VIEW_WAIT = 18.0
ANSWER = 25.0                    # ‏D1211: وما يُقرأ بعد اللقطة من بقيّة الصبر — والجوابُ كلُّه قبل أن ينقطع التطبيق


async def view() -> dict:
    """حالُ الربط ولقطةُ الحساب معاً — لصقر الأمريكيّ (‏/market/saqr/broker، للمالك وحده)."""
    from app.services.broker_ended import settled
    t0 = time.monotonic()
    h = await health()
    snap, err = (await snapshot(VIEW_WAIT)) if h.get("connected") else (None, h.get("err"))
    if snap is not None:
        snap = await settled(snap, min(6.0, ANSWER - (time.monotonic() - t0)))   # ‏D1211
        _LAST["snap"] = snap
    stale = None if snap is not None or not h.get("linked") else _LAST.get("snap")
    return {"linked": h.get("linked", False), "connected": bool(h.get("connected")) and snap is not None,
            "health": h, "snapshot": snap, "stale": stale, "err": err}

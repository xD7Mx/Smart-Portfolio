"""‏D1064 — صقرُ الأمريكيّ وحسابُ المالك التجريبيّ في IBKR: عميلُ خادم التطبيق لوسيط البوّابة (‏docker/ibgw/bridge.py).

المالك 2026-12-16: «اريد ان يكون صقر هو مرآة للحساب داخل التطبيق… يضع مايراه على انتركتيف عند الربط ويذهب عند فك الربط».
والمرحلةُ الأولى قراءةٌ فقط — حالُ الربط والملخّصُ والمراكزُ والأوامرُ والتنفيذات كما أكّدتها IBKR، لا كما نواها صقر:

- لا رمزَ للوسيط ⇒ «غير مربوط»، ولا طلبَ يخرج.
- خطٌّ ثانٍ بعد الوسيط: ما لا يقول عن نفسه إنه تجريبيٌّ (‏paper) ورقمُه المقنَّعُ يبدأ بـDU يُرفض ولا يُعرض.
- لا رقمَ مقدَّراً: الغائبُ يبقى None، والانقطاعُ يُقال بوقته.
"""
from __future__ import annotations

import httpx

from app.core.config import settings


def configured() -> bool:
    return bool(settings.IBKR_BRIDGE_TOKEN)


def paper_view(d) -> bool:
    return isinstance(d, dict) and d.get("paper") is True and str(d.get("account") or "").startswith("DU")


async def _get(path: str, timeout: float):
    if not configured():
        return None, "غير مربوط"
    url = settings.IBKR_BRIDGE_URL.rstrip("/") + path
    try:
        async with httpx.AsyncClient(timeout=timeout) as c:
            r = await c.get(url, headers={"X-Bridge-Token": settings.IBKR_BRIDGE_TOKEN or ""})
    except Exception as e:
        return None, f"تعذّر الوصولُ إلى وسيط IBKR ({type(e).__name__})"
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
    if d.get("connected") and not paper_view(d):
        return {"linked": True, "connected": False, "err": "الحسابُ ليس تجريبيّاً — لا يُعرض منه شيء"}
    return {"linked": True, **d}


async def snapshot() -> tuple[dict | None, str | None]:
    d, err = await _get("/snapshot", 30.0)
    if d is None:
        return None, err
    if not paper_view(d):
        return None, "الحسابُ ليس تجريبيّاً — لا يُعرض منه شيء"
    return d, None


async def _post(path: str, payload: dict, timeout: float = 30.0):
    """‏D1070: طلبٌ يكتب إلى الوسيط (أمرٌ أو إلغاء) — والوسيطُ نفسُه يحرس حدودَه ويرفض غيرَ التجريبيّ."""
    if not configured():
        return None, "غير مربوط"
    url = settings.IBKR_BRIDGE_URL.rstrip("/") + path
    try:
        async with httpx.AsyncClient(timeout=timeout) as c:
            r = await c.post(url, json=payload, headers={"X-Bridge-Token": settings.IBKR_BRIDGE_TOKEN or ""})
    except Exception as e:
        return None, f"تعذّر الوصولُ إلى وسيط IBKR ({type(e).__name__})"
    try:
        body = r.json()
    except ValueError:
        body = {}
    if r.status_code == 200:
        return body, None
    return None, (body.get("error") if isinstance(body, dict) else None) or f"ردّ الوسيط {r.status_code}"


async def place(order: dict) -> tuple[dict | None, str | None]:
    """أمرٌ واحدٌ إلى الحساب التجريبيّ (‏ref بعلامة صقر) — يعيد رقمَه وحالَه أو سببَ رفضه."""
    return await _post("/order", order)


async def cancel(prefix: str) -> tuple[dict | None, str | None]:
    """إلغاءُ أوامر صقر المفتوحة ببادئة علامتها."""
    return await _post("/cancel", {"prefix": prefix})


async def reconnect() -> tuple[dict | None, str | None]:
    """‏D1091: إعادةُ البوّابة بطلب المالك (زرُّ «تحديث» في «الوسيط» والاتّصالُ منقطع) — دخولٌ جديدٌ خلال دقيقتين."""
    return await _post("/reconnect", {}, timeout=10.0)


# ‏D1066: آخرُ لقطةٍ صحيحةٍ في ذاكرة الخادم — فإن انقطعت البوّابةُ عُرضت بوقتها موسومةً «آخرُ قراءة»، لا أرقاماً حيّةً ولا مقدَّرة
_LAST: dict = {}


async def view() -> dict:
    """حالُ الربط ولقطةُ الحساب معاً — لصقر الأمريكيّ (‏/market/saqr/broker، للمالك وحده)."""
    h = await health()
    snap, err = (await snapshot()) if h.get("connected") else (None, h.get("err"))
    if snap is not None:
        _LAST["snap"] = snap
    stale = None if snap is not None or not h.get("linked") else _LAST.get("snap")
    return {"linked": h.get("linked", False), "connected": bool(h.get("connected")) and snap is not None,
            "health": h, "snapshot": snap, "stale": stale, "err": err}

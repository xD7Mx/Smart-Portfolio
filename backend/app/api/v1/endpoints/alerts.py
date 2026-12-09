"""تنبيهاتُ السعر وإشعارُ الجوال (‏D995 · بأمر المالك 2026-12-09) — لكلّ حسابٍ تنبيهاتُه واشتراكاتُ أجهزته في مجلّده."""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from app.core.response import success_response

router = APIRouter()


class AlertIn(BaseModel):
    symbol: str = Field(min_length=1, max_length=24)
    price: float = Field(gt=0)
    label: str = "alert"
    note: str = Field(default="", max_length=200)
    ha: str = "right"
    va: str = "above"
    color: str = ""


class AlertPatch(BaseModel):
    price: Optional[float] = Field(default=None, gt=0)
    label: Optional[str] = None
    note: Optional[str] = Field(default=None, max_length=200)
    status: Optional[str] = None
    ha: Optional[str] = None
    va: Optional[str] = None
    color: Optional[str] = Field(default=None, max_length=9)


class Prefs(BaseModel):
    push: Optional[bool] = None
    email: Optional[bool] = None
    color: Optional[str] = Field(default=None, max_length=9)


class PushSub(BaseModel):
    subscription: dict


class PushOff(BaseModel):
    endpoint: Optional[str] = None


@router.get("")
async def list_alerts(symbol: Optional[str] = None):
    from app.services import price_alerts as PA, web_push as WP
    out = await PA.list_alerts(symbol)
    out["push"] = {"key": WP.public_key(), "devices": WP.count()}
    return success_response(data=out)


@router.post("")
async def create_alert(data: AlertIn):
    from app.services import price_alerts as PA
    try:
        it = await PA.create(data.symbol, data.price, data.label, data.note, data.ha, data.va, data.color)
    except ValueError as e:
        raise HTTPException(400, str(e))
    return success_response(data=it, message="وُضع التنبيه")


@router.put("/prefs")
async def put_prefs(data: Prefs):
    from app.services import price_alerts as PA
    return success_response(data=await PA.set_prefs(push=data.push, email=data.email, color=data.color))


@router.get("/popups")
async def popups():
    """تنبيهاتٌ انطلقت ولم تُقرأ (آخرُ يوم) — تقرؤها النافذةُ المنبثقة؛ وعلامةُ X تجعلها مقروءةً (‏/notifications/{id}/read)."""
    from datetime import datetime, timedelta, timezone
    from sqlalchemy import select
    from app.core.database import AsyncSessionLocal
    from app.models.market import Notification, NotificationStatus
    since = datetime.now(timezone.utc) - timedelta(days=1)
    async with AsyncSessionLocal() as db:
        rows = (await db.execute(select(Notification).where(
            Notification.category == "price_alert", Notification.status == NotificationStatus.UNREAD,
            Notification.created_at >= since).order_by(Notification.created_at.desc()).limit(6))).scalars().all()
    return success_response(data=[{"id": n.id, "title": n.title, "message": n.message, "extra": n.extra_data or {},
                                   "created_at": n.created_at.isoformat() if n.created_at else None} for n in rows])


@router.get("/push/key")
async def push_key():
    from app.services import web_push as WP
    return success_response(data={"key": WP.public_key(), "devices": WP.count()})


@router.post("/push/subscribe")
async def push_subscribe(data: PushSub, request: Request):
    from app.services import web_push as WP
    try:
        n = WP.subscribe(data.subscription, request.headers.get("user-agent", ""))
    except ValueError as e:
        raise HTTPException(400, str(e))
    return success_response(data={"devices": n}, message="فُعِّلت إشعاراتُ هذا الجهاز")


@router.post("/push/unsubscribe")
async def push_unsubscribe(data: PushOff):
    from app.services import web_push as WP
    return success_response(data={"devices": WP.unsubscribe(data.endpoint)})


@router.post("/push/test")
async def push_test():
    from app.services import web_push as WP
    n = await WP.send_current({"title": "إشعارُ تجربة", "body": "هكذا يصلك تنبيهُ السعر على هذا الجهاز.", "url": "/watchlist", "tag": "test"})
    return success_response(data={"sent": n}, message=("أُرسل إلى أجهزتك" if n else "لا جهازَ مفعَّلٌ بعد — فعِّل الإشعارات من التطبيق المثبَّت"))


@router.patch("/{aid}")
async def patch_alert(aid: str, data: AlertPatch):
    from app.services import price_alerts as PA
    try:
        it = await PA.update(aid, data.price, data.label, data.note, data.status, data.ha, data.va, data.color)
    except KeyError:
        raise HTTPException(404, "لا تنبيهَ بهذا الرقم")
    except ValueError as e:
        raise HTTPException(400, str(e))
    return success_response(data=it)


@router.delete("/{aid}")
async def delete_alert(aid: str):
    from app.services import price_alerts as PA
    if not await PA.delete(aid):
        raise HTTPException(404, "لا تنبيهَ بهذا الرقم")
    return success_response(message="حُذف التنبيه")

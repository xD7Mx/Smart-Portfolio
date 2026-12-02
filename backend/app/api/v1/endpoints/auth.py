import time

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from loguru import logger
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import (
    check_login_rate_limit, clear_login_attempts, create_access_token,
    record_login_failure, revoke_token, verify_password, set_password,
    require_auth, require_owner, bump_token_epoch, current_token_epoch, current_user,
)
from app.core.database import get_db
from app.core.response import success_response
from app.core import users as _users

router = APIRouter()
_bearer = HTTPBearer(auto_error=False)


class LoginRequest(BaseModel):
    # ‏D878: اسمُ المستخدم وكلمةُ المرور. والاسمُ الفارغُ للمالك — واجهةٌ قديمةٌ في متصفّحٍ ما زالت ترسل كلمةَ المرور وحدها
    username: Optional[str] = None
    password: str


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str


def _client_ip(request: Request) -> str:
    # خلف وسيط، العنوان الحقيقي في X-Forwarded-For لا في request.client.
    fwd = request.headers.get("x-forwarded-for") or ""
    if fwd:
        return fwd.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


@router.post("/login")
async def login(data: LoginRequest, request: Request, db: AsyncSession = Depends(get_db)):
    ip = _client_ip(request)
    check_login_rate_limit(ip)
    try:
        user = await _users.authenticate(db, data.username, data.password)
    except Exception as e:                                  # جدولُ الحسابات غير متاح: المالكُ وحده بكلمة مروره كما كان
        logger.warning(f"login: users unavailable ({e}) — owner fallback")
        un = _users.norm_username(data.username)
        user = ({"id": None, "username": un or _users.owner_username(), "role": "owner", "display_name": None}
                if (not un or un == _users.owner_username()) and verify_password(data.password) else None)
    if not user:
        record_login_failure(ip)
        # رسالةٌ واحدةٌ للحالتين — لا يُعرف منها أيُّ الاسمين موجود
        raise HTTPException(401, "اسمُ المستخدم أو كلمةُ المرور غير صحيحة")
    clear_login_attempts(ip)
    token = create_access_token(user if user.get("id") else None)
    # تسجيل الجلسة: بصمة التوكن + الجهاز + العنوان — أساس شاشة «الجلسات النشطة».
    try:
        from jose import jwt as _jwt
        from app.core.auth import ALGORITHM as _ALG
        from app.core.config import settings as _st
        from app.core import sessions as _sess
        _payload = _jwt.decode(token, _st.JWT_SECRET, algorithms=[_ALG])
        old = _sess.open_session(
            _payload.get("jti"), ip, request.headers.get("user-agent") or "",
            expires_at=_payload.get("exp"),
            device_id=(request.headers.get("x-device-id") or "").strip()[:64] or None,
        )
        # جلسات نفس الجهاز الأقدم تُبطَل فعلياً لا شكلاً: توكنٌ لم يعد أحدٌ
        # يستعمله يجب ألا يبقى مقبولاً على الخادم.
        from app.core.auth import _revoked_jti
        for _j in old or []:
            _revoked_jti[_j] = float(_payload.get("exp") or 0) or (time.time() + 86400)
    except Exception:
        pass
    return success_response(data={"access_token": token, "token_type": "bearer"})


@router.get("/me", dependencies=[Depends(require_auth)])
async def me(db: AsyncSession = Depends(get_db)):
    """‏D878: صاحبُ الجلسة — اسمُه ودورُه. والتوكنُ القديمُ (قبل الحسابات) للمالك."""
    u = current_user() or {"id": None, "role": "owner", "username": ""}
    row = None
    try:
        uid = u.get("id") or (await _users.owner_id(db) if u.get("role") == "owner" else None)
        if uid:
            from sqlalchemy import text as _t
            row = (await db.execute(_t("SELECT id, username, role, display_name FROM users WHERE id = :i"),
                                    {"i": uid})).mappings().first()
    except Exception:
        row = None
    if row:
        return success_response(data={"username": row["username"], "role": row["role"],
                                      "display_name": row["display_name"]})
    return success_response(data={"username": u.get("username") or _users.owner_username(),
                                  "role": u.get("role") or "owner", "display_name": None})


@router.post("/change-password")
async def change_password(data: ChangePasswordRequest, db: AsyncSession = Depends(get_db),
                          _: None = Depends(require_owner)):
    """تغيير كلمة مرور المالك — يتحقّق من الحالية ثم يحفظ الجديدة (مُجزّأة) فوراً.

    ‏D878: تُحفظ في الموضعين معاً — حسابُ المالك في جدول الحسابات (به يكون الدخول) وملفُّ auth.json (احتياطُ الدخول
    إن تعذّر الجدول، ومنه يُنشأ المالكُ إن خلا) — ورفعُ الحقبة يُسقط الجلسات الأخرى كما كان."""
    oid = None
    try:
        oid = (current_user() or {}).get("id") or await _users.owner_id(db)
    except Exception:
        oid = None
    ok = await _users.verify_user_password(db, oid, data.current_password) if oid else verify_password(data.current_password)
    if not ok:
        raise HTTPException(401, "كلمة المرور الحالية غير صحيحة")
    if len(data.new_password) < 4:
        raise HTTPException(400, "كلمة المرور الجديدة قصيرة جداً")
    if not set_password(data.new_password):
        raise HTTPException(500, "تعذّر حفظ كلمة المرور — حاول مرة أخرى")
    if oid:
        await _users.set_user_password(db, oid, data.new_password)
    return success_response(message="تم تغيير كلمة المرور بنجاح.")


@router.post("/logout")
async def logout(creds: HTTPAuthorizationCredentials | None = Depends(_bearer)):
    """Actually invalidates the token server-side (adds it to the revoked
    set) instead of relying only on the client deleting it — so a
    previously-issued token can't keep working after logout."""
    if creds is not None:
        revoke_token(creds.credentials)
    return success_response(message="Logged out.")


@router.post("/revoke-all", dependencies=[Depends(require_owner)])
async def revoke_all_sessions():
    """إنهاء **كل** الجلسات على كل الأجهزة فوراً — بما فيها جلستك الحالية.

    الأداة المقصودة عند تسرّب الرابط أو كلمة المرور: لا تحتاج معرفة من يحمل
    توكناً ولا من أي جهاز — رفعُ الحقبة يُسقط كل ما صدر قبل هذه اللحظة، فتظهر
    شاشة القفل على كل نسخة مفتوحة في الحال. الدخول بعدها بكلمة المرور فقط."""
    ep = bump_token_epoch()
    return success_response(data={"epoch": ep}, message="أُنهيت كل الجلسات — يلزم تسجيل الدخول من جديد.")


@router.post("/sessions/revoke-others", dependencies=[Depends(require_owner)])
async def revoke_other_sessions(creds: HTTPAuthorizationCredentials | None = Depends(_bearer)):
    """إنهاء كل الجلسات **عدا جلستك** — الفعل المطلوب عند الشكّ: تطرد الأجهزة
    الأخرى وتبقى أنت داخل التطبيق. أما «إنهاء الكل» فيطردك معها."""
    from app.core.auth import _revoked_jti, _prune_revoked
    from app.core import sessions
    keep = _jti_of(creds)
    _prune_revoked()
    closed = sessions.close_others(keep or "")
    for jti in closed:
        _revoked_jti[jti] = time.time() + 60 * 60 * 24 * 30
    return success_response(data={"closed": len(closed)},
                            message=f"أُنهيت {len(closed)} جلسة أخرى — جلستك الحالية باقية.")


@router.get("/session-info", dependencies=[Depends(require_owner)])
async def session_info():
    """معلومات الجلسة الحالية — رقم الحقبة النافذة (لتشخيص الإبطال الشامل)."""
    return success_response(data={"epoch": current_token_epoch()})


def _jti_of(creds) -> str | None:
    """بصمة توكن الطالب — بها نُميّز «هذا الجهاز» في القائمة."""
    if creds is None:
        return None
    try:
        from jose import jwt as _jwt
        from app.core.config import settings as _st
        from app.core.auth import ALGORITHM as _ALG
        return _jwt.decode(creds.credentials, _st.JWT_SECRET, algorithms=[_ALG]).get("jti")
    except Exception:
        return None


@router.get("/sessions", dependencies=[Depends(require_owner)])
async def list_sessions(creds: HTTPAuthorizationCredentials | None = Depends(_bearer)):
    """الجلسات المسجَّلة: الجهاز · العنوان · الدخول · آخر نشاط.

    حدود ما نعرفه، بصراحة: وصف الجهاز مستنبَط من ترويسة User-Agent وهي قابلة
    للانتحال؛ والعنوان قد يكون عنوان وسيط لا عنوان المستخدم. كلاهما دليلٌ
    استرشادي لا إثبات هوية."""
    from app.core import sessions
    return success_response(data=sessions.list_sessions(current_jti=_jti_of(creds)))


@router.post("/sessions/{jti}/revoke", dependencies=[Depends(require_owner)])
async def revoke_session(jti: str):
    """إنهاء جلسة بعينها — يسقط توكنها فوراً دون المساس ببقية الأجهزة."""
    from app.core.auth import _revoked_jti, _prune_revoked
    from app.core import sessions
    _prune_revoked()
    _revoked_jti[jti] = time.time() + 60 * 60 * 24 * 30
    sessions.close_session(jti)
    return success_response(message="أُنهيت الجلسة.")

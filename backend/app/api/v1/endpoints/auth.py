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
    # ‏D893: عنوانٌ واحدٌ للتطبيق كلِّه — لا يُصدَّق X-Forwarded-For إلا من وسيطنا (‏core.auth.client_ip)
    from app.core.auth import client_ip
    return client_ip(request)


@router.post("/login")
async def login(data: LoginRequest, request: Request):
    ip = _client_ip(request)
    check_login_rate_limit(ip)
    try:
        user = await _users.authenticate(data.username, data.password)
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
    _open_session(token, request, ip, user)
    return success_response(data={"access_token": token, "token_type": "bearer", "role": user.get("role") or "owner"})


def _open_session(token: str, request: Request, ip: str, user: dict | None) -> None:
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
            user=(user or {}).get("username") if (user or {}).get("role") not in (None, "owner") else "owner",
        )
        # جلسات نفس الجهاز الأقدم تُبطَل فعلياً لا شكلاً: توكنٌ لم يعد أحدٌ
        # يستعمله يجب ألا يبقى مقبولاً على الخادم.
        from app.core.auth import _revoked_jti
        for _j in old or []:
            _revoked_jti[_j] = float(_payload.get("exp") or 0) or (time.time() + 86400)
    except Exception:
        pass


@router.get("/me", dependencies=[Depends(require_auth)])
async def me():
    """‏D878: صاحبُ الجلسة — اسمُه ودورُه. والتوكنُ القديمُ (قبل الحسابات) للمالك.
    ‏D879: و‏view = المالكُ يعرض هذا الحساب (قراءةٌ فقط) — فتُظهر الواجهةُ شريطَ «عرض» وزرَّ العودة."""
    u = current_user() or {"id": None, "role": "owner", "username": ""}
    row = None
    try:
        uid = u.get("id") or (await _users.owner_id() if u.get("role") == "owner" else None)
        row = await _users.get_user(uid) if uid else None
    except Exception:
        row = None
    base = row or {"username": u.get("username") or _users.owner_username(), "role": u.get("role") or "owner",
                   "display_name": None}
    return success_response(data={"username": base["username"], "role": base["role"],
                                  "display_name": base.get("display_name"), "view": bool(u.get("view"))})


@router.post("/change-password", dependencies=[Depends(require_auth)])
async def change_password(data: ChangePasswordRequest, request: Request):
    """تغيير كلمة المرور — يتحقّق من الحالية ثم يحفظ الجديدة (مُجزّأة) فوراً.

    ‏D878 للمالك: تُحفظ في الموضعين معاً — حسابُه في جدول الحسابات (به يكون الدخول) وملفُّ auth.json (احتياطُ الدخول
    إن تعذّر الجدول، ومنه يُنشأ المالكُ إن خلا) — ورفعُ الحقبة يُسقط الجلسات الأخرى كما كان.
    ‏D879 للعضو: في حسابه وحده، وتسقط جلساتُه الأخرى (‏token_ver) — وتوكنٌ جديدٌ يُعاد فتبقى جلستُه هذه."""
    u = current_user() or {"role": "owner"}
    if u.get("role") != "owner":
        if not await _users.verify_user_password(u["id"], data.current_password):
            raise HTTPException(401, "كلمة المرور الحالية غير صحيحة")
        if len(data.new_password) < _users.MIN_PASSWORD:
            raise HTTPException(400, f"كلمةُ المرور {_users.MIN_PASSWORD} أحرفٍ على الأقلّ")
        await _users.set_user_password(u["id"], data.new_password, bump=True)
        fresh = await _users.get_user(u["id"])
        token = create_access_token(fresh)
        _open_session(token, request, _client_ip(request), fresh)
        return success_response(data={"access_token": token}, message="تم تغيير كلمة المرور بنجاح.")
    oid = None
    try:
        oid = u.get("id") or await _users.owner_id()
    except Exception:
        oid = None
    ok = await _users.verify_user_password(oid, data.current_password) if oid else verify_password(data.current_password)
    if not ok:
        raise HTTPException(401, "كلمة المرور الحالية غير صحيحة")
    if len(data.new_password) < _users.MIN_PASSWORD:              # ‏D893: كان 4 — والدخولُ للمالك يفتح كلَّ شيء
        raise HTTPException(400, f"كلمةُ المرور {_users.MIN_PASSWORD} أحرفٍ على الأقلّ")
    if not set_password(data.new_password):
        raise HTTPException(500, "تعذّر حفظ كلمة المرور — حاول مرة أخرى")
    if oid:
        await _users.set_user_password(oid, data.new_password, bump=False)
    return success_response(message="تم تغيير كلمة المرور بنجاح.")


# ══ ‏D879 التسجيلُ المفتوح — بحدٍّ وحمايةٍ من الآليّين ══
# الزائرُ يرى «إنشاء حساب» ما دام التسجيلُ مفتوحاً تحت الحدّ (لا يُكشف له عددٌ ولا اسم). والتسجيلُ: حقلٌ خفيٌّ لا يملؤه
# إلا آليٌّ، وثلاثُ محاولاتٍ في الساعة وحسابان في اليوم من العنوان الواحد — فلا تُملأ المقاعدُ بآليٍّ في دقيقة.
_signup_hits: dict[str, list[tuple[float, bool]]] = {}


def _signup_guard(ip: str) -> None:
    now = time.time()
    hits = [h for h in _signup_hits.get(ip, []) if now - h[0] < 86400]
    _signup_hits[ip] = hits
    if sum(1 for t, _ in hits if now - t < 3600) >= 3 or sum(1 for _, ok in hits if ok) >= 2:
        raise HTTPException(429, "محاولاتٌ كثيرة — أعد المحاولة لاحقاً")


class SignupRequest(BaseModel):
    username: str
    password: str
    display_name: Optional[str] = None
    website: Optional[str] = None          # فخٌّ خفيّ: الإنسانُ لا يراه فلا يملؤه


@router.get("/signup-status")
async def signup_status():
    try:
        return success_response(data={"open": await _users.signup_open()})
    except Exception:
        return success_response(data={"open": False})


@router.post("/signup")
async def signup(data: SignupRequest, request: Request):
    ip = _client_ip(request)
    _signup_guard(ip)
    _signup_hits.setdefault(ip, []).append((time.time(), False))
    if (data.website or "").strip():
        raise HTTPException(400, "تعذّر إنشاءُ الحساب")
    if not await _users.signup_open():
        raise HTTPException(403, "التسجيلُ مغلقٌ الآن")
    try:
        user = await _users.create_member(data.username, data.password, data.display_name)
    except ValueError as e:
        raise HTTPException(400, str(e))
    _signup_hits[ip][-1] = (time.time(), True)
    token = create_access_token(user)
    _open_session(token, request, ip, user)
    return success_response(data={"access_token": token, "token_type": "bearer", "role": "member"},
                            message="أُنشئ الحساب")


# ══ ‏D879 لوحةُ المالك: الحساباتُ وضوابطُها ══
class AccountCreate(BaseModel):
    username: str
    password: str
    display_name: Optional[str] = None


class AccountPassword(BaseModel):
    new_password: str


class AccountActive(BaseModel):
    active: bool


class SignupConfig(BaseModel):
    signup_open: Optional[bool] = None
    max_members: Optional[int] = None


@router.get("/accounts", dependencies=[Depends(require_owner)])
async def accounts_list():
    rows = await _users.list_users()
    for r in rows:
        if r["role"] != "owner":
            r["stats"] = await _users.member_stats(r["id"])
    cfg = _users.signup_config()
    used = sum(1 for r in rows if r["role"] != "owner")
    return success_response(data={"accounts": rows, "config": cfg, "used": used, "hard_max": _users.HARD_MAX,
                                  "signup_open_now": cfg["signup_open"] and used < cfg["max_members"]})


@router.post("/accounts/config", dependencies=[Depends(require_owner)])
async def accounts_config(data: SignupConfig):
    return success_response(data=_users.set_signup_config(data.signup_open, data.max_members))


@router.post("/accounts", dependencies=[Depends(require_owner)])
async def accounts_create(data: AccountCreate):
    """المالكُ يُنشئ حساباً بنفسه — ولو كان التسجيلُ مغلقاً، في حدود العدد."""
    if await _users.member_count() >= _users.signup_config()["max_members"]:
        raise HTTPException(400, "بلغت الحساباتُ الحدَّ المضبوط — ارفعه أوّلاً")
    try:
        return success_response(data=await _users.create_member(data.username, data.password, data.display_name),
                                message="أُنشئ الحساب")
    except ValueError as e:
        raise HTTPException(400, str(e))


async def _member_or_404(uid: int) -> dict:
    u = await _users.get_user(uid)
    if not u or u["role"] == "owner":
        raise HTTPException(404, "لا حسابَ بهذا الرقم")
    return u


@router.post("/accounts/{uid}/password", dependencies=[Depends(require_owner)])
async def accounts_password(uid: int, data: AccountPassword):
    await _member_or_404(uid)
    if len(data.new_password or "") < _users.MIN_PASSWORD:
        raise HTTPException(400, f"كلمةُ المرور {_users.MIN_PASSWORD} أحرفٍ على الأقلّ")
    await _users.set_user_password(uid, data.new_password, bump=True)
    return success_response(message="غُيّرت كلمةُ المرور — وأُنهيت جلساتُ الحساب")


@router.post("/accounts/{uid}/active", dependencies=[Depends(require_owner)])
async def accounts_active(uid: int, data: AccountActive):
    await _member_or_404(uid)
    return success_response(data=await _users.set_active(uid, data.active),
                            message="فُعِّل الحساب" if data.active else "أُوقف الحساب — وأُنهيت جلساتُه")


@router.delete("/accounts/{uid}", dependencies=[Depends(require_owner)])
async def accounts_delete(uid: int, confirm: str = ""):
    """حذفٌ نهائيّ — يُشترط كتابةُ اسم المستخدم نفسِه تأكيداً."""
    u = await _member_or_404(uid)
    if _users.norm_username(confirm) != u["username"]:
        raise HTTPException(400, "للتأكيد: اكتب اسمَ المستخدم كما هو")
    await _users.delete_member(uid)
    return success_response(message=f"حُذف الحساب «{u['username']}» نهائياً")


class AccountCopy(BaseModel):
    portfolio_id: int
    name: Optional[str] = None


@router.get("/accounts/source-portfolios", dependencies=[Depends(require_owner)])
async def accounts_source_portfolios():
    """‏D880: محافظُ المالك التي يمكن نسخُها — من القاعدة الأصليّة وحدها (لا يمرّ بها توجيهُ حساب)."""
    from sqlalchemy import text as _t
    from app.core.database import MainSessionLocal
    async with MainSessionLocal() as d:
        rows = (await d.execute(_t(
            "SELECT p.id, p.name, p.is_archived, "
            "(SELECT count(*) FROM holdings h WHERE h.portfolio_id = p.id AND COALESCE(h.quantity, 0) > 0) AS holdings, "
            "(SELECT count(*) FROM transactions t WHERE t.portfolio_id = p.id) AS transactions "
            "FROM portfolio p ORDER BY p.is_archived, p.sort_order, p.id"))).mappings().all()
    return success_response(data=[dict(r) for r in rows])


@router.post("/accounts/{uid}/copy", dependencies=[Depends(require_owner)])
async def accounts_copy(uid: int, data: AccountCopy):
    """‏D880 (المالك: «لو قرّرتُ أعطيه نسخةً من عندي بمزاجي»): محفظةٌ من محافظ المالك تُنسخ إلى قاعدة الحساب محفظةً جديدة —
    وأرقامُ المالك تُقرأ ولا تُمسّ، والكتابةُ في قاعدة الحساب معاملةٌ واحدة."""
    await _member_or_404(uid)
    from app.services.account_copy import copy_portfolio
    try:
        out = await copy_portfolio(data.portfolio_id, uid, data.name)
    except ValueError as e:
        raise HTTPException(400, str(e))
    c = out["counts"]
    return success_response(data=out, message=f"نُسخت «{out['name']}» — المراكز {c.get('holdings', 0)} · المعاملات {c.get('transactions', 0)}")


@router.post("/accounts/{uid}/view", dependencies=[Depends(require_owner)])
async def accounts_view(uid: int):
    """عرضُ المالك لحسابٍ آخر — توكنُ قراءةٍ فقط لساعتين، لا يُسجَّل في جلسات ذلك الحساب ولا يغيّر «آخرَ دخوله»."""
    u = await _member_or_404(uid)
    if not u["is_active"]:
        raise HTTPException(400, "الحسابُ موقوف — فعِّله أوّلاً لعرضه")
    return success_response(data={"access_token": create_access_token(u, minutes=120, view=True),
                                  "username": u["username"]})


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

import time

from typing import Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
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
        from app.core.auth import jwt as _jwt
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
    try:
        from app.services.mailer import configured as _mail_ready
        mail_ready = _mail_ready()
    except Exception:                                       # noqa: BLE001
        mail_ready = False
    return success_response(data={"username": base["username"], "role": base["role"],
                                  "display_name": base.get("display_name"), "view": bool(u.get("view")),
                                  # ‏D892: البريدُ وحالُه — ورابطُ الاستعادة لا يصل إلا إلى مؤكَّد
                                  "email": base.get("email"), "email_verified": bool(base.get("email_verified")),
                                  "mail_ready": mail_ready})


@router.post("/change-password", dependencies=[Depends(require_auth)])
async def change_password(data: ChangePasswordRequest, request: Request):
    """تغيير كلمة المرور — يتحقّق من الحالية ثم يحفظ الجديدة (مُجزّأة) فوراً.

    ‏D878 للمالك: تُحفظ في الموضعين معاً — حسابُه في جدول الحسابات (به يكون الدخول) وملفُّ auth.json (احتياطُ الدخول
    إن تعذّر الجدول، ومنه يُنشأ المالكُ إن خلا) — ورفعُ الحقبة يُسقط الجلسات الأخرى كما كان.
    ‏D879 للعضو: في حسابه وحده، وتسقط جلساتُه الأخرى (‏token_ver) — وتوكنٌ جديدٌ يُعاد فتبقى جلستُه هذه."""
    u = current_user() or {"role": "owner"}
    if u.get("role") != "owner":
        if not await _users.verify_user_password(u["id"], data.current_password):
            raise HTTPException(400, "كلمة المرور الحالية غير صحيحة")   # ‏D899: لا 401 — الواجهةُ تُخرج عنده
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
        raise HTTPException(400, "كلمة المرور الحالية غير صحيحة")   # ‏D899: لا 401 — الواجهةُ تُخرج عنده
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
    # ‏D892 (المالك 2026-12-03: «خلِّ التسجيلَ بالإيميل»): البريدُ مطلوب، واسمُ المستخدم يُشتقّ منه
    email: Optional[str] = None
    username: Optional[str] = None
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
async def signup(data: SignupRequest, request: Request, background: BackgroundTasks):
    ip = _client_ip(request)
    _signup_guard(ip)
    _signup_hits.setdefault(ip, []).append((time.time(), False))
    if (data.website or "").strip():
        raise HTTPException(400, "تعذّر إنشاءُ الحساب")
    if not await _users.signup_open():
        raise HTTPException(403, "التسجيلُ مغلقٌ الآن")
    if not _users.valid_email(data.email):
        raise HTTPException(400, "اكتب بريدَك الإلكترونيّ صحيحاً — إليه يصل رابطُ الاستعادة")
    try:
        user = await _users.create_member(None, data.password, data.display_name, email=data.email)
    except ValueError as e:
        raise HTTPException(400, str(e))
    _signup_hits[ip][-1] = (time.time(), True)
    token = create_access_token(user)
    _open_session(token, request, ip, user)
    _queue_verify(background, user["id"], user.get("email"), owner=False)
    return success_response(data={"access_token": token, "token_type": "bearer", "role": "member"},
                            message="أُنشئ الحساب")


# ══ ‏D879 لوحةُ المالك: الحساباتُ وضوابطُها ══
class AccountCreate(BaseModel):
    username: str
    password: str
    display_name: Optional[str] = None
    email: Optional[str] = None             # ‏D892: اختياريٌّ حين ينشئه المالك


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
    # ‏D1003: آخرُ ظهورٍ لكلّ حساب من جلساته (ثوانٍ منذ ‏epoch) — والواجهةُ تقول «متّصلٌ الآن» أو «آخرُ ظهورٍ قبل …»
    try:
        from app.core import sessions as _sess
        seen = _sess.last_seen_by_user()
    except Exception:                                            # noqa: BLE001
        seen = {}
    for r in rows:
        r["last_seen"] = seen.get("owner" if r["role"] == "owner" else r["username"])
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
        return success_response(data=await _users.create_member(data.username, data.password, data.display_name,
                                                                email=(data.email or None)),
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
    tail = " — وهي محفظتُه الافتراضيّة، يفتح عليها" if out.get("became_default") else " — محفظةً إضافيّةً بجانب محافظه"
    return success_response(data=out, message=f"نُسخت «{out['name']}»: المراكز {c.get('holdings', 0)} · المعاملات {c.get('transactions', 0)}{tail}")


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
        from app.core.auth import jwt as _jwt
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


# ══ ‏D892 البريدُ: التسجيلُ به، وتأكيدُه، واستعادةُ كلمة المرور برابطٍ إليه ══
# المالك 2026-12-03: «خلِّ التسجيلَ بالإيميل، ولو يبغى يرجع كلمةَ السرّ توصله على الإيميل كما هو معمولٌ به في الأعراف»،
# ثمّ «اجعلها من أمازون، ونريد وضعَ حدٍّ لها حتى لا يستغلّها أحدٌ ويرفع التكلفةَ عليّ» (السقوفُ في ‏services/mailer.py).
# الطلبُ يُجاب بالجملة نفسِها وفي الزمن نفسِه أيّاً كان ما كُتب (الإرسالُ بعد الردّ) — فلا يُعرف منه بريدٌ مسجَّلٌ من غيره.
# والرابطُ إلى البريد المؤكَّد وحده (بريدٌ أُخطئ في كتابته لا يستولي صاحبُه على الحساب)؛ والمالكُ بلا بريدٍ مؤكَّدٍ يصله
# الرابطُ على تلغرامه، والعضوُ بلا بريدٍ مؤكَّدٍ يُبلَّغ عنه المالكُ فيعطيه رابطاً من لوحة الحسابات.
FORGOT_REPLY = "إن كان الحسابُ مسجَّلاً فسيصل رابطُ الاستعادة إلى بريده خلال دقائق — صالحٌ ساعةً واحدة."
_forgot_hits: dict[str, list[float]] = {}
_last_notice: dict[str, float] = {}


def _forgot_guard(ip: str) -> None:
    now = time.time()
    hits = [t for t in _forgot_hits.get(ip, []) if now - t < 86400]
    if sum(1 for t in hits if now - t < 900) >= 3 or len(hits) >= 10:
        _forgot_hits[ip] = hits
        raise HTTPException(429, "طلباتٌ كثيرة — أعد المحاولة بعد قليل")
    hits.append(now)
    _forgot_hits[ip] = hits


def _throttled(key: str, gap: float) -> bool:
    """‏True إن سبقت رسالةٌ لهذا المفتاح خلال المهلة — لا إغراقَ لتلغرام."""
    now = time.time()
    if now - _last_notice.get(key, 0) < gap:
        return True
    _last_notice[key] = now
    return False


async def _tg(text: str) -> None:
    try:
        from app.services.saqr_bot import bot
        if not await bot.send(text, keyboard=False):
            logger.warning("البريد/الاستعادة: لم تُرسَل رسالةُ تلغرام (غيرُ مهيّأ أو رُفضت)")
    except Exception as e:                                        # noqa: BLE001
        logger.warning(f"البريد/الاستعادة: تلغرام تعذّر ({type(e).__name__})")


async def _mail_reset(to: str, token: str) -> None:
    from app.services import mailer as M
    await M.send(to, *M.reset_message(M.link("/reset-password", token)))


async def _mail_verify(to: str, token: str) -> None:
    from app.services import mailer as M
    await M.send(to, *M.verify_message(M.link("/verify-email", token)))


def _queue_verify(background: BackgroundTasks, uid: int | None, email: str | None, owner: bool) -> bool:
    from app.core import auth_tokens as TK
    from app.services import mailer as M
    if not email or not M.configured():
        return False
    background.add_task(_mail_verify, email, TK.issue(uid, "verify", owner=owner, email=email))
    return True


class ForgotRequest(BaseModel):
    username: Optional[str] = None          # البريدُ أو اسمُ المستخدم


class ResetRequest(BaseModel):
    token: str
    new_password: str


class TokenBody(BaseModel):
    token: str


class EmailSet(BaseModel):
    email: str
    current_password: str


@router.post("/forgot")
async def forgot_password(data: ForgotRequest, request: Request, background: BackgroundTasks):
    from app.core import auth_tokens as TK
    from app.services import mailer as M
    _forgot_guard(_client_ip(request))
    ident = _users.norm_username(data.username)
    if not ident:
        return success_response(message=FORGOT_REPLY)
    try:
        row = await _users.get_by_login(ident)
    except Exception:                                             # جدولُ الحسابات غيرُ متاح: المالكُ باسمه كما في الدخول
        row = ({"id": None, "role": "owner", "username": ident, "is_active": True, "email": None, "email_verified": False}
               if ident == _users.owner_username() else None)
    if row and row.get("is_active"):
        owner = row.get("role") == "owner"
        if row.get("email") and row.get("email_verified") and M.configured():
            background.add_task(_mail_reset, row["email"], TK.issue(row.get("id"), "reset", owner=owner, email=row["email"]))
        elif owner:
            if not _throttled("owner-link", 60):
                link = M.link("/reset-password", TK.issue(row.get("id"), "reset", owner=True))
                background.add_task(_tg, f"🔐 رابطُ استعادة كلمة المرور — صالحٌ ساعةً ولمرّةٍ واحدة:\n{link}\n"
                                         "إن لم تطلبه فتجاهله — لا تتغيّر كلمةُ المرور بدونه.")
        elif not _throttled(f"member-{row.get('id')}", 600):
            background.add_task(_tg, f"🔐 الحساب «{row['username']}» طلب استعادةَ كلمة المرور وبريدُه غيرُ مؤكَّد.\n"
                                     "إن كان هو: الإعدادات ← الحسابات ← «رابط استعادة»، وسلّمه الرابط.")
    return success_response(message=FORGOT_REPLY)


@router.get("/reset/check")
async def reset_check(token: str = ""):
    """صالحٌ أم لا — بلا استهلاك (صفحةُ الرابط تعرض النموذجَ أو «انتهى»). الرمزُ 256 بتّاً فلا يُخمَّن."""
    from app.core import auth_tokens as TK
    return success_response(data={"valid": bool(token) and TK.peek(token, "reset") is not None})


@router.post("/reset")
async def reset_password(data: ResetRequest, request: Request, background: BackgroundTasks):
    from app.core import auth_tokens as TK
    ip = _client_ip(request)
    check_login_rate_limit(ip)
    if len(data.new_password or "") < _users.MIN_PASSWORD:        # قبل الرابط: لا يُحرق رابطٌ على كلمةٍ قصيرة
        raise HTTPException(400, f"كلمةُ المرور {_users.MIN_PASSWORD} أحرفٍ على الأقلّ")
    bad = HTTPException(400, "الرابطُ غيرُ صالحٍ أو انتهت مدّتُه — اطلب رابطاً جديداً من «نسيت كلمة المرور؟»")
    rec = TK.consume(data.token, "reset")
    if not rec:
        record_login_failure(ip)
        raise bad
    if rec.get("owner"):
        oid = rec.get("uid")
        try:
            oid = oid or await _users.owner_id()
        except Exception:                                         # noqa: BLE001
            oid = None
        if oid:
            await _users.set_user_password(oid, data.new_password, bump=False)   # به يكون الدخول
            if rec.get("email"):
                await _users.mark_email_verified(oid, rec["email"])              # فتحُ الرابط إثباتٌ لملكية البريد
        if not set_password(data.new_password):                    # ملفُّ الاحتياط — ويرفع الحقبة فتسقط كلُّ الجلسات
            bump_token_epoch()
            logger.warning("الاستعادة: تعذّر ملفُّ الاحتياط — صفُّ المالك حُفظ والجلساتُ أُسقطت")
        background.add_task(_tg, "🔐 غُيّرت كلمةُ مرور المالك برابط الاستعادة — وأُنهيت كلُّ الجلسات على كلّ جهاز.")
    else:
        u = await _users.get_user(int(rec.get("uid") or 0))
        if not u or u["role"] == "owner" or not u["is_active"]:
            raise bad
        await _users.set_user_password(u["id"], data.new_password, bump=True)      # تسقط جلساتُه كلُّها
        if rec.get("email"):
            await _users.mark_email_verified(u["id"], rec["email"])
        background.add_task(_tg, f"🔐 الحساب «{u['username']}» عيّن كلمةَ مرورٍ جديدةً برابط الاستعادة.")
    clear_login_attempts(ip)
    return success_response(message="عُيّنت كلمةُ المرور — ادخل بها الآن")


@router.post("/verify-email")
async def verify_email(data: TokenBody):
    from app.core import auth_tokens as TK
    rec = TK.consume(data.token, "verify")
    ok = False
    if rec and rec.get("email"):
        uid = rec.get("uid")
        try:
            uid = uid or (await _users.owner_id() if rec.get("owner") else None)
            ok = bool(uid) and await _users.mark_email_verified(uid, rec["email"])
        except Exception:                                         # noqa: BLE001
            ok = False
    if not ok:
        raise HTTPException(400, "الرابطُ غيرُ صالحٍ أو انتهت مدّتُه — اطلب رابطاً جديداً من الإعدادات")
    return success_response(message="تأكّد بريدُك — وإليه يصل رابطُ الاستعادة إن نسيت كلمةَ المرور.")


async def _my_uid() -> int | None:
    u = current_user() or {"role": "owner"}
    if u.get("id"):
        return int(u["id"])
    return await _users.owner_id() if u.get("role") == "owner" else None


@router.post("/email", dependencies=[Depends(require_auth)])
async def set_my_email(data: EmailSet, background: BackgroundTasks):
    """بريدُ صاحب الجلسة — بكلمة مروره الحاليّة، ثمّ رابطُ تأكيد. وخطأُ كلمة المرور 400 لا 401: الواجهةُ تخرج عند 401."""
    uid = await _my_uid()
    if not uid:
        raise HTTPException(400, "تعذّر الآن — جدولُ الحسابات غيرُ متاح")
    if not await _users.verify_user_password(uid, data.current_password):
        raise HTTPException(400, "كلمةُ المرور الحاليّة غيرُ صحيحة")
    try:
        await _users.set_email(uid, data.email)
    except ValueError as e:
        raise HTTPException(400, str(e))
    em = _users.norm_email(data.email)
    u = current_user() or {"role": "owner"}
    sent = _queue_verify(background, uid, em, owner=u.get("role") == "owner")
    return success_response(data={"email": em, "verified": False, "sent": sent},
                            message="حُفظ البريد — وأرسلنا إليه رابطَ التأكيد" if sent
                            else "حُفظ البريد — ورابطُ التأكيد يُرسَل متى فُعِّل البريدُ الصادر")


@router.post("/email/resend", dependencies=[Depends(require_auth)])
async def resend_my_verification(background: BackgroundTasks):
    from app.services import mailer as M
    uid = await _my_uid()
    row = await _users.get_user(uid) if uid else None
    if not row or not row.get("email"):
        raise HTTPException(400, "أضف بريداً أوّلاً")
    if row.get("email_verified"):
        return success_response(message="بريدُك مؤكَّدٌ من قبل")
    if not M.configured():
        raise HTTPException(400, "البريدُ الصادرُ لم يُفعَّل بعد")
    _queue_verify(background, uid, row["email"], owner=row["role"] == "owner")
    return success_response(message="أرسلنا رابطَ التأكيد — افتحه خلال يومين")


@router.post("/accounts/{uid}/reset-link", dependencies=[Depends(require_owner)])
async def accounts_reset_link(uid: int):
    """رابطُ استعادةٍ لعضوٍ بلا بريدٍ مؤكَّد — يراه المالكُ مرّةً ويسلّمه إيّاه؛ صالحٌ يوماً ولمرّةٍ واحدة."""
    from app.core import auth_tokens as TK
    from app.services import mailer as M
    u = await _member_or_404(uid)
    if not u["is_active"]:
        raise HTTPException(400, "الحسابُ موقوف — فعِّله أوّلاً")
    return success_response(data={"link": M.link("/reset-password", TK.issue(uid, "reset_owner")), "username": u["username"]},
                            message="رابطُ الاستعادة — صالحٌ يوماً ولمرّةٍ واحدة")

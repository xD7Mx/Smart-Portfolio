"""
Auth: every API route needs a valid token — reads included (the owner closed
the site entirely; GETs were once public). `require_auth` checks the JWT on
every request, routes a member's session to that member's own database and
whitelist (D879), and `require_owner` additionally rejects anyone but the owner.
The few public routes (login, signup, health, signed PDF links, the widget with
its own token, market logos and the market price stream) live on separate
public routers in app/api/v1/router.py.
"""
import secrets
import time
import uuid
from collections import defaultdict
from datetime import datetime, timedelta, timezone

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
try:                                          # ‏D966: ‏PyJWT بدلَ ‏python-jose (ثغرةُ خلط المفاتيح بلا إصلاح · ‏ecdsa)
    import jwt
    from jwt import PyJWTError as JWTError
except ImportError:                           # ‏D972 (طارئ): صورةٌ لم تُرقَّ بعدُ تقلع بمكتبتها القديمة بالواجهة نفسِها — تُزال بعد نجاح ‏deps
    from jose import JWTError, jwt  # noqa: F401

from app.core.config import settings

ALGORITHM = "HS256"
_bearer = HTTPBearer(auto_error=False)
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


# ── Password override (changeable from the UI) ───────────────────
# The owner can change the password from Settings → الأمان. We DON'T rewrite
# the plaintext .env (not mounted into the container, and plaintext is worse):
# instead we persist a salted PBKDF2 hash in the app's writable data dir. It
# takes effect immediately (no restart) and survives restarts, for BOTH copies.
# When no override exists yet, we fall back to APP_PASSWORD from .env.
import hashlib
import json
import os

_PWD_PATH = "/app/data/auth.json" if os.path.isdir("/app/data") else os.path.join(os.getcwd(), "auth.json")
_PBKDF2_ROUNDS = 200_000


def _hash_password(password: str, salt: str) -> str:
    return hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), _PBKDF2_ROUNDS).hex()


def _load_override() -> dict | None:
    try:
        with open(_PWD_PATH, encoding="utf-8") as f:
            d = json.load(f)
        return d if d.get("hash") and d.get("salt") else None
    except Exception:
        return None


def set_password(new_password: str) -> bool:
    """Persist a new owner password (salted hash). Immediate effect.

    **ويُبطل كل الجلسات القائمة.** ثغرة كانت قائمة: تغيير كلمة المرور لم يكن
    يمسّ التوكنات الصادرة سلفاً، فمن بيده توكن مسرَّب يبقى داخلاً إلى أن ينتهي
    أجله — أي أن تغيير كلمة المرور لا يطرده. الآن يُقلب حقبة التوكنات معه،
    فيسقط كل توكن قديم فوراً وتظهر شاشة القفل على كل نسخة."""
    salt = secrets.token_hex(16)
    data = {"salt": salt, "hash": _hash_password(new_password, salt)}
    try:
        os.makedirs(os.path.dirname(_PWD_PATH), exist_ok=True)
        with open(_PWD_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f)
        bump_token_epoch()
        return True
    except Exception:
        return False


def verify_password(password: str) -> bool:
    ov = _load_override()
    if ov:
        # constant-time compare of the derived hashes
        return secrets.compare_digest(_hash_password(password, ov["salt"]), ov["hash"])
    # constant-time compare — avoids leaking password length/prefix via timing
    return secrets.compare_digest(password, settings.APP_PASSWORD)


# ── Login rate-limiting ──────────────────────────────────────────
# In-memory per-client-IP tracker — this is a single-process personal app,
# not a distributed service, so no shared store is needed. Not foolproof
# behind a proxy that doesn't forward the real client IP, but it stops the
# common case of unlimited scripted password guesses.
MAX_LOGIN_ATTEMPTS = 5
LOGIN_WINDOW_SECONDS = 5 * 60
_login_attempts: dict[str, list[float]] = defaultdict(list)


def check_login_rate_limit(client_ip: str) -> None:
    now = time.time()
    recent = [t for t in _login_attempts[client_ip] if now - t < LOGIN_WINDOW_SECONDS]
    _login_attempts[client_ip] = recent
    if len(recent) >= MAX_LOGIN_ATTEMPTS:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            f"محاولات كثيرة جداً — حاول مرة أخرى بعد {LOGIN_WINDOW_SECONDS // 60} دقائق",
        )


def record_login_failure(client_ip: str) -> None:
    _login_attempts[client_ip].append(time.time())


def clear_login_attempts(client_ip: str) -> None:
    _login_attempts.pop(client_ip, None)


# ── Token issuance + real revocation on logout ───────────────────
# Each token gets a unique jti; logout adds it to an in-memory revoked set
# instead of just deleting the token client-side, so a captured/leaked
# token can actually be killed rather than staying valid until it expires.
_revoked_jti: dict[str, float] = {}  # jti -> expiry timestamp, for pruning


# ── حقبة التوكنات (Token epoch) — إبطال شامل بضغطة واحدة ─────────
# المشكلة التي تحلّها: إبطال التوكن الواحد (jti) لا يكفي حين يتسرّب الرابط أو
# كلمة المرور — عندها تريد إسقاط **كل** ما صدر سلفاً دفعةً واحدة، بلا معرفة
# بمن يحمل ماذا. كل توكن يحمل رقم الحقبة التي صدر فيها؛ ورفع الرقم يُبطل كل
# ما سبقه في اللحظة نفسها، فتظهر شاشة القفل على كل نسخة مفتوحة.
#
# الحقبة تُخزَّن على القرص (تصمد عبر إعادة التشغيل) وتُرفع في حالتين **فقط**:
#   • تغيير كلمة المرور   → لا يبقى توكن قديم بعد تغييرها
#   • طلب صريح من المالك  → «إنهاء كل الجلسات» من الإعدادات
#
# وكانت تُرفع أيضاً مع كل إقلاع، فيطرد كلُّ تحديثٍ للحزمة كلَّ الأجهزة ويطالب
# المالك بكلمة المرور من جديد. والإقلاع ليس حدثاً أمنياً: لم تتسرّب كلمة ولا
# طُلب إنهاء، وإنما أُعيد تشغيل الخدمة. فربطُ الإبطال به يجعل التحديث الروتيني
# يُقرأ كاختراق، ويُعوّد المالك على إدخال كلمته مراراً بلا سبب — وذلك بذاته
# إضعافٌ للأمان لا تعزيزٌ له.
_EPOCH_PATH = os.path.join(os.path.dirname(_PWD_PATH), "token_epoch.json")


def _read_epoch() -> int:
    try:
        with open(_EPOCH_PATH, encoding="utf-8") as f:
            return int(json.load(f).get("epoch") or 0)
    except Exception:
        return 0


def _write_epoch(value: int) -> None:
    try:
        os.makedirs(os.path.dirname(_EPOCH_PATH), exist_ok=True)
        with open(_EPOCH_PATH, "w", encoding="utf-8") as f:
            json.dump({"epoch": value, "at": int(time.time())}, f)
    except Exception:
        pass


def bump_token_epoch() -> int:
    """يرفع الحقبة → تسقط كل التوكنات الصادرة قبل هذه اللحظة."""
    global _EPOCH
    _EPOCH = _read_epoch() + 1
    _write_epoch(_EPOCH)
    # السجلّ يجب أن يطابق الواقع: لم تبقَ جلسة صالحة واحدة.
    try:
        from app.core import sessions
        sessions.clear_all()
    except Exception:
        pass
    return _EPOCH


def current_token_epoch() -> int:
    return _EPOCH


# الحقبة تُقرأ كما هي عند الإقلاع — لا تُرفع. فتبقى الجلسات القائمة صالحة عبر
# إعادة التشغيل والتحديث، ولا يسقطها إلا تغيير كلمة المرور أو إنهاءٌ صريح.
_EPOCH = _read_epoch()


def _prune_revoked() -> None:
    now = time.time()
    expired = [j for j, exp in _revoked_jti.items() if exp < now]
    for j in expired:
        _revoked_jti.pop(j, None)


def create_access_token(user: dict | None = None, *, minutes: int | None = None, view: bool = False) -> str:
    """‏D878: التوكنُ يحمل صاحبَه (رقمُه ودورُه واسمُه). وبلا حسابٍ (استدعاءٌ قديم) فهو للمالك كما كان.
    ‏D879: و‏view = عرضُ المالك لحسابٍ آخر — قراءةٌ فقط، قصيرُ العمر، ولا يُسجَّل في جلسات ذلك الحساب."""
    expire = datetime.now(timezone.utc) + timedelta(minutes=minutes or settings.JWT_EXPIRE_MINUTES)
    claims = {"sub": "owner", "role": "owner", "jti": uuid.uuid4().hex, "exp": expire, "ep": _EPOCH}
    if user:
        claims.update({"sub": str(user["id"]), "role": user.get("role") or "member", "un": user.get("username") or "",
                       "tv": int(user.get("token_ver") or 0)})   # ‏D879: إصدارُ جلسات الحساب — يرتفع عند الإيقاف وتغيير كلمة المرور
    if view:
        claims["view"] = 1
    return jwt.encode(claims, settings.JWT_SECRET, algorithm=ALGORITHM)


# ‏D878: صاحبُ الطلب الجاري — يضبطه require_auth. والتوكنُ القديمُ (‏sub=owner بلا دور) للمالك: لا تسقط جلستُه يومَ النشر
from contextvars import ContextVar as _CV

_current_user: _CV[dict | None] = _CV("sp_current_user", default=None)


def token_user(payload: dict) -> dict:
    sub = str(payload.get("sub") or "owner")
    role = payload.get("role") or ("owner" if sub == "owner" else "member")
    return {"id": int(sub) if sub.isdigit() else None, "role": role, "username": payload.get("un") or "",
            "view": bool(payload.get("view"))}


def current_user() -> dict | None:
    return _current_user.get()


def revoke_token(token: str) -> None:
    try:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[ALGORITHM])
    except JWTError:
        return
    jti = payload.get("jti")
    exp = payload.get("exp")
    if jti and exp:
        _prune_revoked()
        _revoked_jti[jti] = exp
        try:
            from app.core import sessions
            sessions.close_session(jti)
        except Exception:
            pass


_revoked_restored = False


def _restore_revoked_once() -> None:
    """تُقرأ الجلسات المُنهاة من القرص عند أوّل فحصٍ بعد الإقلاع.

    قائمة الإبطال هنا في الذاكرة، والحقبة لا تُرفع عند الإقلاع كي تبقى الجلسات
    القائمة صالحة عبر التحديث — فبدون هذه القراءة كانت إعادة تشغيل الخادم
    **تُحيي** توكناً أنهيتَه: تُنهي جلسة جهازٍ مسروق فتعود تعمل بعد أول تحديث."""
    global _revoked_restored
    if _revoked_restored:
        return
    _revoked_restored = True
    try:
        from app.core import sessions
        sessions._load()          # يستدعي داخلَه إعادة تعبئة قائمة الإبطال
    except Exception:
        pass


def _decode_and_check_revocation(token: str) -> dict:
    _restore_revoked_once()
    try:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[ALGORITHM])
    except JWTError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired session")
    if payload.get("jti") in _revoked_jti:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Session has been logged out")
    # حقبة أقدم من الحالية ⇒ توكن صادر قبل آخر إبطال شامل (إقلاع/تغيير كلمة
    # المرور/إنهاء الجلسات). لا يُقبل مهما بقي من أجله.
    if int(payload.get("ep") or 0) != _EPOCH:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Session expired — please sign in again")
    return payload


_PROXY_NETS = ("127.0.0.0/8", "::1/128", "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "fc00::/7")


def _trusted_peer(host: str) -> bool:
    """الطرفُ المتّصل مباشرةً وسيطُنا: nginx في شبكة دوكر (‏RFC1918) أو الجهازُ نفسُه — لا عنوانٌ عامّ.
    (لا ‏is_private: بايثون يعدّ نطاقاتِ التوثيق والنطاقَ المشترك «خاصّةً» وليست شبكتَنا.)"""
    import ipaddress
    try:
        ip = ipaddress.ip_address((host or "").strip())
    except ValueError:
        return False
    return any(ip in ipaddress.ip_network(n) for n in _PROXY_NETS if ipaddress.ip_network(n).version == ip.version)


def client_ip(request: Request) -> str:
    """عنوانُ العميل الذي تُحسب عليه محاولاتُ الدخول والتسجيل وتُسجَّل به الجلسات.

    ‏D893: كان يُؤخذ أوّلُ ما في X-Forwarded-For، وهو ما يكتبه العميلُ نفسُه — وnginx يُلحق به ولا يستبدله —
    فبتغييره في كلّ طلبٍ تُجرَّب كلماتُ المرور بلا حدّ. فلا تُصدَّق الترويسةُ إلا إن جاء الطلبُ من وسيطنا:
    ‏X-Real-IP يكتبه nginx بنفسه (‏$remote_addr) ويستبدل ما أرسله العميل، وإلا فآخرُ ما في X-Forwarded-For
    (ما ألحقه وسيطُنا). وطلبٌ من عنوانٍ عامٍّ مباشرةً يُحسب على عنوانه هو مهما أرسل من ترويسات."""
    peer = (getattr(request.client, "host", None) or "").strip()
    if _trusted_peer(peer):
        real = (request.headers.get("x-real-ip") or "").strip()
        if real:
            return real
        fwd = request.headers.get("x-forwarded-for") or ""
        if fwd.strip():
            return fwd.split(",")[-1].strip()
    return peer or "—"


def _track(request: Request, token: str) -> None:
    """تحديث سجلّ الجلسة — لا يُفشل الطلب أبداً مهما حدث فيه."""
    try:
        from app.core import sessions
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[ALGORITHM])
        sessions.touch(payload.get("jti") or "", client_ip(request),
                       request.headers.get("user-agent") or "",
                       device_id=(request.headers.get("x-device-id") or "").strip()[:64] or None)
    except Exception:
        pass


async def require_auth(request: Request, creds: HTTPAuthorizationCredentials | None = Depends(_bearer)) -> None:
    # قفل كامل (بقرار المالك): لا قراءة ولا كتابة بلا توكن صالح — الموقع
    # لا يُرى إطلاقاً بدون كلمة المرور. (سابقاً كانت طلبات GET عامة للقراءة.)
    if creds is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not authenticated")
    payload = _decode_and_check_revocation(creds.credentials)
    u = token_user(payload)
    _current_user.set(u)
    from app.core.database import set_db_route
    if u["role"] != "owner":
        # ‏D879 الحسابُ الآخر: نشِطٌ بإصدار جلسته (الإيقافُ وتغييرُ كلمة المرور يُسقطانها فوراً)، ولا يصل إلا إلى ما في
        # القائمة البيضاء (‏app/core/tenancy.py)، وكلُّ ما يقرؤه ويكتبه في قاعدته هو (‏database.get_bind)
        from app.core import users as _U
        from app.core.tenancy import member_allowed
        st = await _U.member_state(u["id"]) if u.get("id") else None
        if not st or not st[0] or int(payload.get("tv") or 0) != st[1]:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Session expired — please sign in again")
        if not member_allowed(request.url.path):
            raise HTTPException(status.HTTP_403_FORBIDDEN, "غيرُ متاحٍ لهذا الحساب")
        set_db_route(u["id"])
        if u.get("view"):
            # عرضُ المالك: قراءةٌ فقط، ولا أثرَ عند صاحب الحساب (لا جلسةَ تُسجَّل ولا «آخرُ نشاط»)
            if request.method not in ("GET", "HEAD", "OPTIONS"):
                raise HTTPException(status.HTTP_403_FORBIDDEN, "عرضٌ للقراءة فقط")
            return
    else:
        set_db_route(None)
    _track(request, creds.credentials)


async def require_owner(creds: HTTPAuthorizationCredentials | None = Depends(_bearer)) -> None:
    """Unlike require_auth, this checks the token on EVERY request regardless
    of HTTP method — for the rare endpoint too sensitive to expose as a
    public GET (a full data-export download is a bigger leak than any single
    read screen, even though it's technically a GET)."""
    if creds is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not authenticated")
    payload = _decode_and_check_revocation(creds.credentials)
    u = token_user(payload)
    _current_user.set(u)
    from app.core.database import set_db_route
    set_db_route(None)
    # ‏D878: الحسّاسُ للمالك وحده — والحسابُ الآخرُ (عضو) يُردّ هنا ولو صحّ توكنُه. الرفضُ هو الأصل حتى يُفتح له بندٌ بقرار
    if u["role"] != "owner":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Owner only")

"""حساباتُ الدخول (D878 · D879): التحقّقُ وتغييرُ كلمة المرور وإنشاءُ حساب المالك والحساباتِ الأخرى.

  · ‏authenticate: اسمُ المستخدم (بلا تفريقٍ بين الحروف الكبيرة والصغيرة) وكلمةُ المرور — بمقارنةٍ بزمنٍ ثابت،
    والحسابُ الموقوف لا يدخل. واسمٌ فارغٌ يعني المالك (واجهةٌ قديمةٌ مخزّنةٌ في المتصفّح ترسل كلمةَ المرور وحدها).
  · ‏ensure_owner: إن خلا الجدولُ أُنشئ المالكُ بكلمة مروره القائمة — من ملفّ التغيير (‏auth.json) إن وُجد، وإلا من
    ‏APP_PASSWORD — فلا يتغيّر على المالك شيءٌ يومَ النشر، ولا تسقط جلستُه.
  · ‏D879: الجدولُ في القاعدة الأصليّة دائماً (‏MainSessionLocal) — طلبُ العضو موجَّهٌ إلى قاعدته، والحساباتُ ليست فيها.
    والمالكُ وحده يُنشئ حساباً (حدُّه MAX_MEMBERS حمايةً للذاكرة)، ويغيّر كلمةَ مروره، ويوقفه — والإيقافُ وتغييرُ كلمة
    المرور يُسقطان جلساتِ ذلك الحساب فوراً (‏token_ver)، ولا يمسّان جلسةَ المالك.
"""
from __future__ import annotations

import re
import secrets
import time
from datetime import datetime, timezone

from loguru import logger
from sqlalchemy import text

from app.core.auth import _hash_password, _load_override
from app.core.config import settings

USERNAME_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{1,30}[a-z0-9]$")
MAX_MEMBERS = 5          # حسابٌ واحدٌ يكلّف عشراتِ الميغابايتات وهو يعمل — والخمسةُ حدٌّ آمنٌ على خادم 2 ج.ب (يُرفع بعد قياس)
MIN_PASSWORD = 8
# ‏D892: البريدُ — للتسجيل والدخول والاستعادة
EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+'-]{1,64}@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,24}$")
_COLS = "id, username, role, display_name, is_active, token_ver, created_at, last_login_at, email, email_verified_at"


def _main():
    from app.core.database import MainSessionLocal
    return MainSessionLocal()


def norm_username(u: str | None) -> str:
    return (u or "").strip().lower()


def owner_username() -> str:
    u = norm_username(getattr(settings, "OWNER_USERNAME", "") or "d7m")
    return u if USERNAME_RE.match(u) else "d7m"


def new_secret(password: str) -> tuple[str, str]:
    salt = secrets.token_hex(16)
    return salt, _hash_password(password, salt)


async def ensure_owner(conn) -> None:
    """يُستدعى من init_db بعد create_all — لا يفعل شيئاً إن وُجد حساب."""
    n = (await conn.execute(text("SELECT count(*) FROM users"))).scalar() or 0
    if n:
        return
    ov = _load_override()
    if ov:
        salt, h = ov["salt"], ov["hash"]
        src = "كلمةُ المرور المغيَّرة (auth.json)"
    else:
        salt, h = new_secret(settings.APP_PASSWORD)
        src = "APP_PASSWORD"
    await conn.execute(
        text("INSERT INTO users (username, role, pw_salt, pw_hash, is_active) VALUES (:u, 'owner', :s, :h, true)"),
        {"u": owner_username(), "s": salt, "h": h},
    )
    logger.info(f"👤 أُنشئ حسابُ المالك «{owner_username()}» بكلمة مروره القائمة ({src})")


def _pub(r) -> dict:
    return {"id": r["id"], "username": r["username"], "role": r["role"], "display_name": r["display_name"],
            "is_active": bool(r["is_active"]), "token_ver": int(r["token_ver"] or 0),
            "created_at": r["created_at"].isoformat() if r.get("created_at") else None,
            "last_login_at": r["last_login_at"].isoformat() if r.get("last_login_at") else None,
            "email": r.get("email"), "email_verified": bool(r.get("email_verified_at"))}


async def authenticate(username: str | None, password: str) -> dict | None:
    """يعيد الحسابَ أو None — ولا يكشف أيُّهما خطأ: الاسمُ أم كلمةُ المرور."""
    u = norm_username(username)
    async with _main() as db:
        if u:
            col = "lower(email)" if "@" in u else "username"      # ‏D892: الدخولُ بالبريد أو باسم المستخدم
            row = (await db.execute(text(f"SELECT {_COLS}, pw_salt, pw_hash FROM users WHERE {col} = :u"),
                                    {"u": u})).mappings().first()
        else:
            row = (await db.execute(text(f"SELECT {_COLS}, pw_salt, pw_hash FROM users "
                                         "WHERE role = 'owner' ORDER BY id LIMIT 1"))).mappings().first()
        if not row:
            _hash_password(password or "-", "00" * 16)          # زمنٌ قريبٌ من الحالة الصحيحة — لا يُعرف وجودُ الاسم من سرعة الردّ
            return None
        ok = secrets.compare_digest(_hash_password(password or "", row["pw_salt"]), row["pw_hash"])
        if not ok or not row["is_active"]:
            return None
        await db.execute(text("UPDATE users SET last_login_at = :t WHERE id = :i"), {"t": datetime.now(timezone.utc), "i": row["id"]})
        await db.commit()
        return _pub(row)


async def get_user(user_id: int) -> dict | None:
    async with _main() as db:
        r = (await db.execute(text(f"SELECT {_COLS} FROM users WHERE id = :i"), {"i": user_id})).mappings().first()
    return _pub(r) if r else None


def norm_email(e: str | None) -> str:
    return (e or "").strip().lower()


def valid_email(e: str | None) -> bool:
    e = norm_email(e)
    return len(e) <= 254 and bool(EMAIL_RE.match(e))


async def get_by_login(identifier: str | None) -> dict | None:
    """‏D892: الحسابُ ببريده أو باسمه — لاستعادة كلمة المرور (والردُّ للطالب واحدٌ أيّاً كانت النتيجة)."""
    u = norm_username(identifier)
    if not u:
        return None
    col = "lower(email)" if "@" in u else "username"
    async with _main() as db:
        r = (await db.execute(text(f"SELECT {_COLS} FROM users WHERE {col} = :u"), {"u": u})).mappings().first()
    return _pub(r) if r else None


async def derive_username(email: str) -> str:
    """‏D892: اسمُ مستخدمٍ من البريد — لا يُكتب في التسجيل؛ به يُعرف الحسابُ في لوحة المالك (وقاعدتُه برقمه)."""
    local = re.sub(r"[^a-z0-9._-]", "", norm_email(email).split("@")[0])
    local = re.sub(r"^[._-]+|[._-]+$", "", local)[:24]
    if len(local) < 3:
        local = (local + "user")[:24]
    async with _main() as db:
        for i in range(1, 500):
            cand = local if i == 1 else f"{local[:24 - len(str(i))].rstrip('._-')}{i}"
            if USERNAME_RE.match(cand) and not (await db.execute(text("SELECT 1 FROM users WHERE username = :u"),
                                                                 {"u": cand})).scalar():
                return cand
    return f"user{secrets.randbelow(10 ** 8)}"


async def set_email(user_id: int, email: str) -> None:
    """بريدٌ جديدٌ غيرُ مؤكَّد — ويرفع ValueError بسببٍ عربيّ."""
    em = norm_email(email)
    if not valid_email(em):
        raise ValueError("البريدُ الإلكترونيّ غيرُ صحيح")
    async with _main() as db:
        if (await db.execute(text("SELECT 1 FROM users WHERE lower(email) = :e AND id <> :i"),
                             {"e": em, "i": user_id})).scalar():
            raise ValueError("هذا البريدُ مستعمَلٌ لحسابٍ آخر")
        await db.execute(text("UPDATE users SET email = :e, email_verified_at = NULL WHERE id = :i"), {"e": em, "i": user_id})
        await db.commit()


async def mark_email_verified(user_id: int, email: str) -> bool:
    """يُؤكَّد البريدُ إن كان ما زال بريدَ الحساب — رابطٌ لبريدٍ قديمٍ لا يؤكّد الجديد."""
    async with _main() as db:
        n = (await db.execute(text("UPDATE users SET email_verified_at = :t WHERE id = :i AND lower(email) = :e"),
                              {"t": datetime.now(timezone.utc), "i": user_id, "e": norm_email(email)})).rowcount
        await db.commit()
    return bool(n)


async def list_users() -> list[dict]:
    async with _main() as db:
        rows = (await db.execute(text(f"SELECT {_COLS} FROM users ORDER BY (role = 'owner') DESC, id"))).mappings().all()
    return [_pub(r) for r in rows]


async def verify_user_password(user_id: int, password: str) -> bool:
    async with _main() as db:
        row = (await db.execute(text("SELECT pw_salt, pw_hash FROM users WHERE id = :i"), {"i": user_id})).mappings().first()
    return bool(row) and secrets.compare_digest(_hash_password(password or "", row["pw_salt"]), row["pw_hash"])


async def set_user_password(user_id: int, password: str, *, bump: bool = True) -> None:
    """كلمةُ مرورٍ جديدة — و‏bump يُسقط جلساتِ ذلك الحساب وحده (‏token_ver)."""
    salt, h = new_secret(password)
    async with _main() as db:
        await db.execute(text("UPDATE users SET pw_salt = :s, pw_hash = :h"
                              + (", token_ver = COALESCE(token_ver, 0) + 1" if bump else "") + " WHERE id = :i"),
                         {"s": salt, "h": h, "i": user_id})
        await db.commit()
    forget(user_id)


async def owner_id() -> int | None:
    async with _main() as db:
        return (await db.execute(text("SELECT id FROM users WHERE role = 'owner' ORDER BY id LIMIT 1"))).scalar()


def check_new_account(username: str, password: str) -> str | None:
    """سببُ الرفض بالعربية — أو None."""
    if not USERNAME_RE.match(username):
        return "اسمُ المستخدم: من 3 إلى 32 حرفاً — حروفٌ إنجليزيّةٌ صغيرةٌ وأرقامٌ و . _ - ، ويبدأ وينتهي بحرفٍ أو رقم"
    if len(password or "") < MIN_PASSWORD:
        return f"كلمةُ المرور {MIN_PASSWORD} أحرفٍ على الأقلّ"
    return None


async def create_member(username: str | None, password: str, display_name: str | None = None,
                        email: str | None = None) -> dict:
    """حسابٌ جديدٌ بدور «عضو» وقاعدته — يرفع ValueError بسببٍ عربيٍّ يُعرض كما هو.
    ‏D892: وبالبريد — والاسمُ يُشتقّ منه إن لم يُعطَ."""
    em = norm_email(email)
    if email is not None and not valid_email(em):
        raise ValueError("البريدُ الإلكترونيّ غيرُ صحيح")
    u = norm_username(username) or (await derive_username(em) if em else "")
    why = check_new_account(u, password)
    if why:
        raise ValueError(why)
    async with _main() as db:
        n = (await db.execute(text("SELECT count(*) FROM users WHERE role <> 'owner'"))).scalar() or 0
        if n >= MAX_MEMBERS:
            raise ValueError(f"بلغت الحساباتُ حدَّها ({MAX_MEMBERS}) — حمايةً لذاكرة الخادم")
        if (await db.execute(text("SELECT 1 FROM users WHERE username = :u"), {"u": u})).scalar():
            raise ValueError("اسمُ المستخدم مستعمَل")
        if em and (await db.execute(text("SELECT 1 FROM users WHERE lower(email) = :e"), {"e": em})).scalar():
            raise ValueError("هذا البريدُ مسجَّلٌ من قبل — ادخل به، أو استعد كلمةَ المرور")
        salt, h = new_secret(password)
        try:
            uid = (await db.execute(text(
                "INSERT INTO users (username, display_name, role, pw_salt, pw_hash, is_active, token_ver, email) "
                "VALUES (:u, :d, 'member', :s, :h, true, 0, :e) RETURNING id"),
                {"u": u, "d": (display_name or "").strip()[:80] or None, "s": salt, "h": h, "e": em or None})).scalar()
            await db.commit()
        except Exception as e:                                # سباقُ تسجيلين بالبريد نفسِه: الفهرسُ الفريدُ يحسمه
            await db.rollback()
            if "unique" in str(e).lower() or "duplicate" in str(e).lower():
                raise ValueError("هذا البريدُ أو الاسمُ مسجَّلٌ من قبل")
            raise
    from app.core.database import ensure_member_db
    try:
        await ensure_member_db(uid)
    except Exception as e:                                  # بلا قاعدةٍ لا حساب: يُزال فلا يبقى حسابٌ يدخل إلى لا شيء
        async with _main() as db:
            await db.execute(text("DELETE FROM users WHERE id = :i AND role <> 'owner'"), {"i": uid})
            await db.commit()
        logger.error(f"create_member: db for {uid} failed — {e}")
        raise ValueError("تعذّر إنشاءُ قاعدة الحساب — لم يُنشأ شيء")
    logger.info(f"👤 أُنشئ الحساب «{u}» (رقم {uid}) بقاعدته")
    return await get_user(uid)


async def set_active(user_id: int, active: bool) -> dict | None:
    """الإيقافُ يُسقط جلساتِ الحساب فوراً؛ والمالكُ لا يُوقَف."""
    async with _main() as db:
        await db.execute(text("UPDATE users SET is_active = :a, token_ver = COALESCE(token_ver, 0) + 1 "
                              "WHERE id = :i AND role <> 'owner'"), {"a": bool(active), "i": user_id})
        await db.commit()
    forget(user_id)
    return await get_user(user_id)


# ══ حالُ العضو لكلّ طلب — من الذاكرة (عمليةٌ واحدة)، ويُنسى عند كلّ تغيير ══
_state: dict[int, tuple[float, bool, int]] = {}
_STATE_TTL = 60.0


def forget(user_id: int | None = None) -> None:
    if user_id is None:
        _state.clear()
    else:
        _state.pop(int(user_id), None)


async def member_state(user_id: int) -> tuple[bool, int] | None:
    """(نشِط؟، إصدارُ التوكن) — أو None إن لم يوجد. يُقرأ من الأصليّة مرّةً في الدقيقة على الأكثر."""
    uid = int(user_id)
    hit = _state.get(uid)
    now = time.monotonic()
    if hit and now - hit[0] < _STATE_TTL:
        return hit[1], hit[2]
    async with _main() as db:
        r = (await db.execute(text("SELECT is_active, token_ver FROM users WHERE id = :i AND role <> 'owner'"),
                              {"i": uid})).first()
    if not r:
        _state.pop(uid, None)
        return None
    _state[uid] = (now, bool(r[0]), int(r[1] or 0))
    return bool(r[0]), int(r[1] or 0)


# ══ ‏D879 التسجيلُ المفتوح وضوابطُ المالك ══
# المالك 2026-12-02: «زرُّ إنشاء حسابٍ على اليسار، يختفي عند اكتمال العدد تلقائياً، والحريةُ للزائر — وأنا عندي لوحةُ
# التحكم: أرى المسجّلين وأدواتُ التحكم، ورؤيةُ حسابهم، والحذف». فالإعدادُ في ملفٍّ صغيرٍ بمجلّد البيانات الأصليّ:
# التسجيلُ مفتوحٌ أم مغلق، والحدُّ الأقصى (1–5). والزرُّ يُعرض متى كان مفتوحاً وتحت الحدّ — لا يُكشف للزائر عددٌ ولا اسم.
# ‏D933 (المالك 2026-12-05: «نقلّل عدد الحسابات من 10 إلى النصف») — ولكلّ حسابٍ صقرٌ سعوديٌّ قادم (دورةٌ كلَّ خمس دقائق في السوق)
# وحصّةُ الذكاء واحدةٌ للخادم: فالأعلى 5 حتى يُقاس الحسابُ بصقره. والمحفوظُ فوقه يُقرأ 5 (‏signup_config) بلا كتابةٍ في ملفّ المالك،
# والحساباتُ القائمةُ فوقه لا تُمسّ — يقف التسجيلُ الجديدُ وحده.
HARD_MAX = 5


def _cfg_path() -> str:
    import os
    d = "/app/data" if os.path.isdir("/app/data") else os.getcwd()
    return os.path.join(d, "accounts.json")


def signup_config() -> dict:
    import json
    try:
        with open(_cfg_path(), encoding="utf-8") as f:
            c = json.load(f) or {}
    except Exception:
        c = {}
    mx = c.get("max_members", MAX_MEMBERS)
    mx = max(1, min(HARD_MAX, int(mx))) if isinstance(mx, (int, float)) else MAX_MEMBERS
    return {"signup_open": bool(c.get("signup_open", True)), "max_members": mx}


def set_signup_config(signup_open: bool | None = None, max_members: int | None = None) -> dict:
    import json
    import os
    c = signup_config()
    if signup_open is not None:
        c["signup_open"] = bool(signup_open)
    if max_members is not None:
        c["max_members"] = max(1, min(HARD_MAX, int(max_members)))
    os.makedirs(os.path.dirname(_cfg_path()), exist_ok=True)
    tmp = _cfg_path() + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(c, f, ensure_ascii=False)
    os.replace(tmp, _cfg_path())
    return c


async def member_count() -> int:
    async with _main() as db:
        return int((await db.execute(text("SELECT count(*) FROM users WHERE role <> 'owner'"))).scalar() or 0)


async def signup_open() -> bool:
    c = signup_config()
    return c["signup_open"] and (await member_count()) < c["max_members"]


async def member_stats(user_id: int) -> dict:
    """ما يراه المالكُ عن الحساب في لوحته: حجمُ قاعدته، ومحافظُه، ومراكزُه، ومعاملاتُه، وآخرُ معاملة."""
    from app.core.database import engine, member_db_name, member_engine
    out: dict = {}
    try:
        async with engine.connect() as c:
            out["db_bytes"] = (await c.execute(text("SELECT pg_database_size(:n)"), {"n": member_db_name(user_id)})).scalar()
        async with member_engine(user_id).connect() as c:
            q = lambda s: c.execute(text(s))                                            # noqa: E731
            out["portfolios"] = (await q("SELECT count(*) FROM portfolio")).scalar()
            out["holdings"] = (await q("SELECT count(*) FROM holdings WHERE COALESCE(quantity, 0) > 0")).scalar()
            out["transactions"] = (await q("SELECT count(*) FROM transactions")).scalar()
            last = (await q("SELECT max(created_at) FROM transactions")).scalar()
            out["last_tx_at"] = last.isoformat() if last else None
    except Exception as e:                                                               # noqa: BLE001
        out["error"] = str(e)[:160]
    return out


async def delete_member(user_id: int) -> bool:
    """حذفٌ نهائيّ: قاعدتُه وملفّاتُه ورسومُه وحسابُه. والمالكُ لا يُحذف."""
    import os
    import shutil
    u = await get_user(user_id)
    if not u or u["role"] == "owner":
        return False
    from app.core.database import drop_member_db
    await drop_member_db(user_id)
    async with _main() as db:
        await db.execute(text("DELETE FROM users WHERE id = :i AND role <> 'owner'"), {"i": user_id})
        await db.commit()
    forget(user_id)
    d = "/app/data" if os.path.isdir("/app/data") else os.getcwd()
    shutil.rmtree(os.path.join(d, "users", f"u{int(user_id)}"), ignore_errors=True)   # ملفّاتُه ورسومُه كلُّها هنا
    logger.info(f"🗑️ حُذف الحساب «{u['username']}» (رقم {user_id}) بقاعدته وملفّاته")
    return True

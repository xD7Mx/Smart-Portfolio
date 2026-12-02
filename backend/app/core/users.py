"""حساباتُ الدخول (D878): التحقّقُ وتغييرُ كلمة المرور وإنشاءُ حساب المالك عند أوّل إقلاع.

  · ‏authenticate: اسمُ المستخدم (بلا تفريقٍ بين الحروف الكبيرة والصغيرة) وكلمةُ المرور — بمقارنةٍ بزمنٍ ثابت،
    والحسابُ الموقوف لا يدخل. واسمٌ فارغٌ يعني المالك (واجهةٌ قديمةٌ مخزّنةٌ في المتصفّح ترسل كلمةَ المرور وحدها).
  · ‏ensure_owner: إن خلا الجدولُ أُنشئ المالكُ بكلمة مروره القائمة — من ملفّ التغيير (‏auth.json) إن وُجد، وإلا من
    ‏APP_PASSWORD — فلا يتغيّر على المالك شيءٌ يومَ النشر، ولا تسقط جلستُه.
"""
from __future__ import annotations

import re
import secrets
from datetime import datetime, timezone

from loguru import logger
from sqlalchemy import text

from app.core.auth import _hash_password, _load_override
from app.core.config import settings

USERNAME_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{1,30}[a-z0-9]$")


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


async def authenticate(db, username: str | None, password: str) -> dict | None:
    """يعيد {id, username, role, display_name} أو None — ولا يكشف أيُّهما خطأ: الاسمُ أم كلمةُ المرور."""
    u = norm_username(username)
    if u:
        row = (await db.execute(text("SELECT id, username, role, display_name, pw_salt, pw_hash, is_active FROM users WHERE username = :u"),
                                {"u": u})).mappings().first()
    else:
        row = (await db.execute(text("SELECT id, username, role, display_name, pw_salt, pw_hash, is_active FROM users "
                                     "WHERE role = 'owner' ORDER BY id LIMIT 1"))).mappings().first()
    if not row:
        _hash_password(password or "-", "00" * 16)          # زمنٌ قريبٌ من الحالة الصحيحة — لا يُعرف وجودُ الاسم من سرعة الردّ
        return None
    ok = secrets.compare_digest(_hash_password(password or "", row["pw_salt"]), row["pw_hash"])
    if not ok or not row["is_active"]:
        return None
    await db.execute(text("UPDATE users SET last_login_at = :t WHERE id = :i"), {"t": datetime.now(timezone.utc), "i": row["id"]})
    await db.commit()
    return {"id": row["id"], "username": row["username"], "role": row["role"], "display_name": row["display_name"]}


async def verify_user_password(db, user_id: int, password: str) -> bool:
    row = (await db.execute(text("SELECT pw_salt, pw_hash FROM users WHERE id = :i"), {"i": user_id})).mappings().first()
    return bool(row) and secrets.compare_digest(_hash_password(password or "", row["pw_salt"]), row["pw_hash"])


async def set_user_password(db, user_id: int, password: str) -> None:
    salt, h = new_secret(password)
    await db.execute(text("UPDATE users SET pw_salt = :s, pw_hash = :h WHERE id = :i"), {"s": salt, "h": h, "i": user_id})
    await db.commit()


async def owner_id(db) -> int | None:
    return (await db.execute(text("SELECT id FROM users WHERE role = 'owner' ORDER BY id LIMIT 1"))).scalar()

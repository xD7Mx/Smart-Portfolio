"""‏D892 — روابطُ البريد لمرّةٍ واحدة: تأكيدُ البريد واستعادةُ كلمة المرور.

المالك 2026-12-03: «التسجيلُ بالإيميل، ومن أراد استرجاعَ كلمة السرّ توصله على الإيميل كما هو معمولٌ به في الأعراف».
الرابطُ يحمل رمزاً عشوائياً (32 بايتاً) لا يُحفظ نصّاً: بصمتُه بمفتاح سرّ التوقيع (‏HMAC · JWT_SECRET) فلو تسرّب الملفّ لم
يُستخرج منه رابط. ولمرّةٍ واحدة وبأجل — الاستعادةُ ساعة، والتأكيدُ يومان، ورابطُ المالك لعضوٍ بلا بريدٍ مؤكَّدٍ يوم — ورابطٌ
جديدٌ للغرض نفسِه يُبطل ما قبله لذلك الحساب.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
import threading
import time

from app.core.auth import _PWD_PATH
from app.core.config import settings

TTL = {"reset": 3600, "verify": 2 * 86400, "reset_owner": 86400}
_PATH = os.path.join(os.path.dirname(_PWD_PATH), "auth_tokens.json")
_LOCK = threading.Lock()


def _h(token: str) -> str:
    return hmac.new((settings.JWT_SECRET or "").encode(), str(token or "").encode(), hashlib.sha256).hexdigest()


def _load() -> dict:
    try:
        with open(_PATH, encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def _save(d: dict) -> None:
    now = time.time()
    d = {k: v for k, v in d.items() if isinstance(v, dict) and float(v.get("exp") or 0) > now}
    os.makedirs(os.path.dirname(_PATH), exist_ok=True)
    tmp = _PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f)
    try:
        os.chmod(tmp, 0o600)
    except OSError:
        pass
    os.replace(tmp, _PATH)


def issue(uid: int | None, purpose: str, *, owner: bool = False, email: str | None = None) -> str:
    """رابطٌ جديدٌ (نصُّ الرمز يُرسَل ولا يُحفظ) — ويُبطل ما قبله لهذا الحساب وهذا الغرض."""
    kind = "verify" if purpose == "verify" else "reset"
    token = secrets.token_urlsafe(32)
    who = "owner" if owner else f"u{uid}"
    with _LOCK:
        d = {k: v for k, v in _load().items() if not (v.get("who") == who and v.get("kind") == kind)}
        d[_h(token)] = {"who": who, "uid": uid, "owner": bool(owner), "kind": kind,
                        "email": (email or "").strip().lower() or None, "exp": time.time() + TTL[purpose]}
        _save(d)
    return token


def peek(token: str, kind: str) -> dict | None:
    """صالحٌ أم لا — بلا استهلاك (صفحةُ الرابط تعرض النموذجَ أو «انتهى»)."""
    with _LOCK:
        rec = _load().get(_h(token))
    return rec if rec and rec.get("kind") == kind and float(rec.get("exp") or 0) > time.time() else None


def consume(token: str, kind: str) -> dict | None:
    """يطابق ويحرق — لمرّةٍ واحدة."""
    key = _h(token)
    with _LOCK:
        d = _load()
        rec = d.pop(key, None)
        if rec is None:
            return None
        _save(d)
    return rec if rec.get("kind") == kind and float(rec.get("exp") or 0) > time.time() else None

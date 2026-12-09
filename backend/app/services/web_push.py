"""إشعارُ الجوال المنسدل (‏Web Push — ‏D995 · بأمر المالك 2026-12-09: «يصل للجوال كإشعارٍ منسدلٍ من الأعلى على الآيفون مثل أيّ رسالة»).

التطبيقُ المثبَّت على الشاشة الرئيسية (iOS 16.4 فما بعد، وأندرويد والحاسوب) يشترك بلمسةٍ من صاحبه داخلَه، فيعطي المتصفّحُ عنواناً
عند خدمة إشعاراته (أبل · قوقل · موزيلا · مايكروسوفت) ومفتاحين؛ والخادمُ يرسل إليه رسالةً **مشفّرةً لصاحبها وحده** (‏RFC 8291 ‏aes128gcm)
موقَّعةً بمفتاح الخادم (‏VAPID ‏RFC 8292 · ‏ES256) — فخدمةُ الإشعارات تنقلها ولا تقرأ محتواها.

  · بلا تبعيّةٍ جديدة: ‏cryptography (موجودة) للتشفير والتوقيع، و‏httpx للإرسال.
  · مفتاحُ الخادم يُولَّد مرّةً ويُحفظ في مجلّد البيانات (لا في المستودع)، والعامُّ منه وحده يُعطى للواجهة.
  · لكلّ حسابٍ اشتراكاتُه في مجلّده (‏push_subs.json)، والعنوانُ يُقبل من خدمات الإشعارات المعروفة وحدها (لا يُرسل الخادمُ إلى أيّ
    عنوانٍ يُعطى له)، والمنتهي (404/410) يُحذف.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import struct
import time
from urllib.parse import urlparse

from loguru import logger

from app.core.tenancy import _data_root, member_json, save_member_json

SUBS = "push_subs.json"
ALLOWED_HOSTS = ("web.push.apple.com", "fcm.googleapis.com", "updates.push.services.mozilla.com", "notify.windows.com",
                 "push.services.mozilla.com", "android.googleapis.com")
MAX_SUBS = 8                                     # أجهزةُ الحساب الواحد


def b64u(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def b64u_dec(s: str) -> bytes:
    s = (s or "").strip()
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def _key_path() -> str:
    return os.path.join(_data_root(), "vapid.json")


def _keys():
    """مفتاحُ الخادم (‏P-256) — يُولَّد مرّةً ويُقرأ بعدها."""
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    p = _key_path()
    try:
        with open(p, encoding="utf-8") as f:
            pem = json.load(f)["private_pem"].encode()
        priv = serialization.load_pem_private_key(pem, password=None)
    except Exception:
        priv = ec.generate_private_key(ec.SECP256R1())
        pem = priv.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
        os.makedirs(os.path.dirname(p), exist_ok=True)
        tmp = p + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"private_pem": pem.decode(), "created": int(time.time())}, f)
        os.chmod(tmp, 0o600)
        os.replace(tmp, p)
        logger.info("🔑 أُنشئ مفتاحُ إشعارات الجوال (VAPID)")
    pub = priv.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
    return priv, pub


def public_key() -> str:
    return b64u(_keys()[1])


def allowed_endpoint(url: str) -> bool:
    try:
        u = urlparse(url)
    except Exception:
        return False
    host = (u.hostname or "").lower()
    return u.scheme == "https" and any(host == h or host.endswith("." + h) for h in ALLOWED_HOSTS) and len(url) < 1200


# ── التشفير (‏RFC 8291 فوق ‏RFC 8188 ‏aes128gcm) ──────────────────────────────

def _hmac(key: bytes, data: bytes) -> bytes:
    return hmac.new(key, data, hashlib.sha256).digest()


def encrypt(payload: bytes, p256dh: str, auth: str, *, salt: bytes | None = None, as_priv=None) -> bytes:
    """رسالةٌ مشفّرةٌ لمفتاح الجهاز وسرِّه — سجلٌّ واحدٌ ‏aes128gcm (ترويسةُ الملح وحجمُ السجلّ ومفتاحُ الخادم المؤقّت ثمّ النصُّ المشفّر)."""
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    ua_pub = b64u_dec(p256dh)
    secret = b64u_dec(auth)
    if len(ua_pub) != 65 or ua_pub[0] != 4 or len(secret) != 16:
        raise ValueError("bad subscription keys")
    ua_key = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), ua_pub)
    as_priv = as_priv or ec.generate_private_key(ec.SECP256R1())
    as_pub = as_priv.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
    shared = as_priv.exchange(ec.ECDH(), ua_key)
    prk_key = _hmac(secret, shared)
    ikm = _hmac(prk_key, b"WebPush: info\x00" + ua_pub + as_pub + b"\x01")
    salt = salt or os.urandom(16)
    prk = _hmac(salt, ikm)
    cek = _hmac(prk, b"Content-Encoding: aes128gcm\x00\x01")[:16]
    nonce = _hmac(prk, b"Content-Encoding: nonce\x00\x01")[:12]
    rs = 4096
    if len(payload) + 1 + 16 > rs:
        raise ValueError("payload too large")
    ct = AESGCM(cek).encrypt(nonce, payload + b"\x02", None)        # ‏0x02: محدِّدُ السجلّ الأخير
    return salt + struct.pack(">I", rs) + bytes([len(as_pub)]) + as_pub + ct


def decrypt(body: bytes, ua_priv, auth: str) -> bytes:
    """فكُّ التشفير بمفتاح الجهاز — للحارس وحده (يتحقّق أنّ ما يُرسل يقرؤه الجهازُ نفسُه)."""
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    salt, rs, idlen = body[:16], struct.unpack(">I", body[16:20])[0], body[20]
    as_pub = body[21:21 + idlen]
    ct = body[21 + idlen:]
    ua_pub = ua_priv.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
    shared = ua_priv.exchange(ec.ECDH(), ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), as_pub))
    prk_key = _hmac(b64u_dec(auth), shared)
    ikm = _hmac(prk_key, b"WebPush: info\x00" + ua_pub + as_pub + b"\x01")
    prk = _hmac(salt, ikm)
    cek = _hmac(prk, b"Content-Encoding: aes128gcm\x00\x01")[:16]
    nonce = _hmac(prk, b"Content-Encoding: nonce\x00\x01")[:12]
    pt = AESGCM(cek).decrypt(nonce, ct, None)
    assert rs >= len(ct)
    return pt.rstrip(b"\x00")[:-1] if pt.rstrip(b"\x00").endswith(b"\x02") else pt


# ── التوقيع (‏VAPID ‏RFC 8292) ──────────────────────────────────────────

def vapid_header(endpoint: str, ttl_hours: int = 12) -> str:
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature
    from app.core.config import settings
    priv, pub = _keys()
    u = urlparse(endpoint)
    aud = f"{u.scheme}://{u.netloc}"
    head = b64u(json.dumps({"typ": "JWT", "alg": "ES256"}, separators=(",", ":")).encode())
    claims = b64u(json.dumps({"aud": aud, "exp": int(time.time()) + ttl_hours * 3600,
                              "sub": (settings.PUBLIC_URL or "https://mahfazati.org").rstrip("/")}, separators=(",", ":")).encode())
    signing = f"{head}.{claims}".encode()
    r, s = decode_dss_signature(priv.sign(signing, ec.ECDSA(hashes.SHA256())))
    sig = b64u(r.to_bytes(32, "big") + s.to_bytes(32, "big"))
    return f"vapid t={head}.{claims}.{sig}, k={b64u(pub)}"


# ── الاشتراكاتُ والإرسال ────────────────────────────────────────────────

def _subs() -> list[dict]:
    items = member_json(SUBS).get("items")
    return items if isinstance(items, list) else []


def subscribe(sub: dict, ua: str = "") -> int:
    ep = str((sub or {}).get("endpoint") or "")
    keys = (sub or {}).get("keys") or {}
    p256dh, auth = str(keys.get("p256dh") or ""), str(keys.get("auth") or "")
    if not allowed_endpoint(ep):
        raise ValueError("عنوانُ الإشعار ليس من خدمات الإشعارات المعروفة")
    try:
        if len(b64u_dec(p256dh)) != 65 or len(b64u_dec(auth)) != 16:
            raise ValueError
    except Exception:
        raise ValueError("مفاتيحُ الاشتراك غيرُ صالحة")
    items = [x for x in _subs() if x.get("endpoint") != ep]
    items.append({"endpoint": ep, "p256dh": p256dh, "auth": auth, "ua": (ua or "")[:160], "at": int(time.time())})
    save_member_json(SUBS, {"items": items[-MAX_SUBS:]})
    return len(items[-MAX_SUBS:])


def unsubscribe(endpoint: str | None = None) -> int:
    items = [x for x in _subs() if endpoint and x.get("endpoint") != endpoint]
    save_member_json(SUBS, {"items": items})
    return len(items)


def count() -> int:
    return len(_subs())


async def send_one(sub: dict, payload: dict) -> int:
    import httpx
    body = encrypt(json.dumps(payload, ensure_ascii=False).encode(), sub["p256dh"], sub["auth"])
    headers = {"TTL": "86400", "Content-Encoding": "aes128gcm", "Content-Type": "application/octet-stream",
               "Urgency": "high", "Authorization": vapid_header(sub["endpoint"])}
    async with httpx.AsyncClient(timeout=12) as c:
        r = await c.post(sub["endpoint"], content=body, headers=headers)
    return r.status_code


async def send_current(payload: dict) -> int:
    """يرسل إلى كلّ أجهزة الحساب الجاري — ويعيد عددَ ما قبلته خدمةُ الإشعارات؛ والمنتهي يُحذف."""
    sent, dead = 0, []
    for sub in _subs():
        if not allowed_endpoint(sub.get("endpoint", "")):
            dead.append(sub.get("endpoint"))
            continue
        try:
            code = await send_one(sub, payload)
        except Exception as e:                                   # noqa: BLE001
            logger.warning(f"push: send failed ({type(e).__name__})")
            continue
        if code in (200, 201, 202, 204):
            sent += 1
        elif code in (404, 410):
            dead.append(sub.get("endpoint"))
        else:
            logger.warning(f"push: service answered {code}")
    if dead:
        save_member_json(SUBS, {"items": [x for x in _subs() if x.get("endpoint") not in dead]})
    return sent

#!/usr/bin/env python3
"""كاشفُ تسليم D966 على الخادم — قارئٌ فقط: لا يكتب شيئاً ولا يدخل حساباً.

    docker exec sp_backend python /app/scripts/audit/deliver_d966_probe.py

  ١ في الحاوية العاملة: ‏curl_cffi ≥0.15 · ‏cryptography ≥50.0.1 · ‏protobuf ≥5.29.6 · ‏PyJWT ≥2.15 · ‏google-generativeai ≥0.8.5،
    ولا ‏python-jose ولا ‏ecdsa، و‏pip check نظيف
  ٢ الرمز: يُنشأ ويُقرأ بسرّ الخادم، ويُرفض المعدَّلُ و‏none — دون أن يُطبع شيءٌ منه
  ٣ الجلبُ بانتحال بصمة ‏chrome (‏docs/FETCH_METHOD.md) يعمل بالإصدار الجديد: صفحةُ «تداول» الرئيسة تردّ 200
  ٤ عبر nginx: رمزٌ معطوبٌ يُرفض (401)، وصحّةُ الخادم 200
"""
import base64
import importlib.metadata as md
import json
import re
import subprocess
import sys
import urllib.error
import urllib.request

sys.path.insert(0, "/app")
bad = 0


def say(ok, label, det=""):
    global bad
    bad += not ok
    print(f"{'✔' if ok else '✘'} {label}" + (f" — {det}" if det else ""))


def V(s):
    return tuple(int(x) for x in re.findall(r"\d+", str(s))[:4])


def ver(p):
    try:
        return md.version(p)
    except md.PackageNotFoundError:
        return None


FLOOR = {"curl_cffi": "0.15.0", "cryptography": "50.0.1", "protobuf": "5.29.6", "PyJWT": "2.15.0", "google-generativeai": "0.8.5"}
have = {p: ver(p) for p in FLOOR}
low = {p: v for p, v in have.items() if not v or V(v) < V(FLOOR[p])}
left = [p for p in ("python-jose", "ecdsa") if ver(p)]
chk = subprocess.run([sys.executable, "-m", "pip", "check"], capture_output=True, text=True)
say(not low and not left and chk.returncode == 0, "١ المكتباتُ المرقّاة عاملة، ولا ‏jose ولا ‏ecdsa، و‏pip check نظيف",
    f"{have} · باقٍ: {left or 'لا شيء'} · {(chk.stdout or chk.stderr).strip()[:100] or 'نظيف'}")

try:
    from app.core import auth as A
    from app.core.config import settings
    tok = A.create_access_token(minutes=1)
    p = A.jwt.decode(tok, settings.JWT_SECRET, algorithms=[A.ALGORITHM])
    h, pl, s = tok.split(".")

    def rej(t):
        try:
            A.jwt.decode(t, settings.JWT_SECRET, algorithms=[A.ALGORITHM])
            return False
        except A.JWTError:
            return True
    nh = base64.urlsafe_b64encode(json.dumps({"alg": "none", "typ": "JWT"}).encode()).rstrip(b"=").decode()
    say(p.get("sub") == "owner" and rej(f"{h}.{pl}.{s[:-2] + ('BB' if s[-2:] == 'AA' else 'AA')}") and rej(f"{nh}.{pl}."),
        "٢ الرمزُ يُنشأ ويُقرأ بسرّ الخادم، ويُرفض المعدَّلُ و‏none")
except Exception as e:                                           # noqa: BLE001
    say(False, "٢ الرمز", type(e).__name__)

try:
    from curl_cffi import requests as cr
    with cr.Session(impersonate="chrome") as s:
        r = s.get("https://www.saudiexchange.sa/wps/portal/saudiexchange/home", timeout=25)
    say(r.status_code == 200, "٣ الجلبُ بانتحال بصمة ‏chrome يعمل بالإصدار الجديد", f"«تداول» {r.status_code} · {len(r.content)} بايت")
except Exception as e:                                           # noqa: BLE001
    say(False, "٣ الجلبُ بانتحال البصمة", f"{type(e).__name__}: {str(e)[:120]}")


def req(u, headers=None, t=20):
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers=headers or {}), timeout=t)
        return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception:                                            # noqa: BLE001
        return 0


base = next((u for u in ("http://sp_nginx", "http://nginx") if req(u + "/api/v1/health") == 200), "http://127.0.0.1:8000")
hl = req(base + "/api/v1/health")
bad_tok = req(base + "/api/v1/auth/me", {"Authorization": "Bearer a.b.c"})
say(hl == 200 and bad_tok == 401, "٤ صحّةُ الخادم 200، ورمزٌ معطوبٌ يُرفض (401)", f"{hl} · {bad_tok} · عبر {base}")
print("\nالنتيجة: " + ("✘ عطب" if bad else "✔ نظيف"))
sys.exit(1 if bad else 0)

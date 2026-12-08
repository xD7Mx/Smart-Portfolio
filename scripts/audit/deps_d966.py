#!/usr/bin/env python3
"""حارسُ D966 (‏F-66) — مكتباتُ الخادم بلا ثغرةٍ معروفة، و‏PyJWT بدلَ ‏python-jose، والجلبُ بانتحال البصمة باقٍ.

قِيس قبلها (‏pip-audit 2026-12-07): ‏curl_cffi 0.7.4 (‏SSRF بالتحويل · إصلاحُه 0.15) · ‏python-jose 3.5.0 (خلطُ مفاتيح ‏HMAC/غير المتناظرة
· بلا إصلاح) · ‏cryptography 49 (‏PKCS7 · إصلاحُه 50) · ‏protobuf 4.25.9 (‏ParseDict · إصلاحُه 5.29.6 — وكان ‏google-generativeai 0.7.2
يحبسه دون 5) · ‏ecdsa 0.19.2 (‏Minerva · بلا إصلاح، جاء مع ‏jose).

  ١ ‏requirements.txt: ‏curl_cffi ≥0.15 · ‏cryptography ≥50.0.1 · ‏protobuf ≥5.29.6 · ‏PyJWT ≥2.15 · ‏google-generativeai ≥0.8.5 —
    ولا ‏python-jose ولا ‏ecdsa، وطريقُ النشر يزيلهما من الصورة
  ٢ لا وحدةَ في الخادم ولا في الحرّاس تستورد ‏jose
  ٣ الرمز (‏PyJWT كما يستعمله ‏app.core.auth): يُنشأ ويُقرأ بحقوله، والمعدَّلُ توقيعُه وخوارزميّةُ ‏none و‏HS512 بالسرّ نفسِه
    والمنتهي والموقَّعُ بسرٍّ آخر — كلُّها تُرفض بـ‏JWTError الذي يلتقطه التطبيق
  ٤ ‏curl_cffi بانتحال بصمة ‏chrome (‏docs/FETCH_METHOD.md): الجلسةُ تُنشأ بالواجهة نفسِها التي تستعملها مصادرُ التطبيق
  ٥ ‏Gemini: ‏google.generativeai يُستورد بالواجهة التي يستعملها ‏app/agents/base.py (‏configure · ‏GenerativeModel · ‏generate_content_async)

    python3 scripts/audit/deps_d966.py
"""
import importlib.metadata as md
import os
import re
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
B = ROOT / "backend"
sys.path.insert(0, str(B))
_SB = tempfile.mkdtemp(prefix="sp_d966_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
os.environ.setdefault("JWT_SECRET", "d966-local-only-0123456789abcdef0123")
os.environ.setdefault("APP_PASSWORD", "pw-d966")
fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {detail}" if detail else ""))


def V(s):
    return tuple(int(x) for x in re.findall(r"\d+", str(s))[:4])


# ١
req = {}
for line in (B / "requirements.txt").read_text(encoding="utf-8").splitlines():
    m = re.match(r"\s*([A-Za-z0-9_.\-]+)(?:\[[^\]]*\])?\s*==\s*([^\s#;]+)", line)
    if m:
        req[m.group(1).lower().replace("_", "-")] = m.group(2)
FLOOR = {"curl-cffi": "0.15.0", "cryptography": "50.0.1", "protobuf": "5.29.6", "pyjwt": "2.15.0", "google-generativeai": "0.8.5"}
low = {k: req.get(k) for k, v in FLOOR.items() if not req.get(k) or V(req[k]) < V(v)}
gone = [k for k in ("python-jose", "ecdsa") if k in req]
ops = (ROOT / "scripts/ops/backend_deps.sh").read_text(encoding="utf-8")
rm = re.search(r'^REMOVED="([^"]*)"', ops, re.M)
rm_ok = bool(rm) and {"python-jose", "ecdsa"} <= set(rm.group(1).split())
check(not low and not gone and rm_ok,
      "١ ‏curl_cffi ≥0.15 · ‏cryptography ≥50.0.1 · ‏protobuf ≥5.29.6 · ‏PyJWT ≥2.15 · ‏google-generativeai ≥0.8.5 — ولا ‏jose ولا ‏ecdsa، "
      "وطريقُ النشر يزيلهما من الصورة", f"دون الحدّ: {low or 'لا شيء'} · باقٍ: {gone or 'لا شيء'} · يُزال: {rm.group(1) if rm else '؟'}")

# ٢
pat = re.compile(r"^\s*(?:import|from)\s+jose\b", re.M)
files = [B / "main.py", *(B / "app").rglob("*.py"), *(ROOT / "scripts").rglob("*.py")]
# ‏D972: احتياطٌ طارئٌ واحدٌ مسمّى في ‏core/auth.py (صورةٌ لم تُرقَّ تقلع) — وما سواه ممنوع، والاستعمالُ الأوّلُ ‏PyJWT
FALLBACK = "except ImportError:                           # ‏D972 (طارئ)"
au = (B / "app/core/auth.py").read_text(encoding="utf-8")
hits = [str(p.relative_to(ROOT)) for p in files if pat.search(p.read_text(encoding="utf-8", errors="ignore"))
        and not (p == B / "app/core/auth.py" and FALLBACK in au and len(pat.findall(au)) == 1 and au.index("    import jwt") < au.index(FALLBACK))]
check(not hits, "٢ لا وحدةَ تستورد ‏jose إلا احتياطَ ‏D972 الطارئ (بعد ‏PyJWT)", str(hits or "لا شيء"))

# ٣
import base64  # noqa: E402
import json  # noqa: E402

try:
    from app.core import auth as A
    from app.core.config import settings
    jwt, JWTError = A.jwt, A.JWTError
    tok = A.create_access_token({"id": 7, "role": "member", "username": "u7", "token_ver": 2})
    p = jwt.decode(tok, settings.JWT_SECRET, algorithms=[A.ALGORITHM])
    rt = p.get("sub") == "7" and p.get("role") == "member" and p.get("un") == "u7" and p.get("tv") == 2 and bool(p.get("jti"))
    own = jwt.decode(A.create_access_token(), settings.JWT_SECRET, algorithms=[A.ALGORITHM]).get("sub") == "owner"

    def rejected(t):
        try:
            jwt.decode(t, settings.JWT_SECRET, algorithms=[A.ALGORITHM])
            return False
        except JWTError:
            return True
    h, pl, s = tok.split(".")
    tampered = f"{h}.{pl}.{s[:-2] + ('BB' if s[-2:] == 'AA' else 'AA')}"
    nh = base64.urlsafe_b64encode(json.dumps({"alg": "none", "typ": "JWT"}).encode()).rstrip(b"=").decode()
    none_t = f"{nh}.{pl}."
    hs512 = jwt.encode(dict(p), settings.JWT_SECRET, algorithm="HS512")
    exp_t = jwt.encode(dict(p, exp=datetime.now(timezone.utc) - timedelta(minutes=1)), settings.JWT_SECRET, algorithm="HS256")
    other = jwt.encode(dict(p), "another-secret-0123456789abcdef0123456", algorithm="HS256")
    rej = {"معدَّل": rejected(tampered), "none": rejected(none_t), "HS512": rejected(hs512), "منتهٍ": rejected(exp_t),
           "سرٌّ آخر": rejected(other)}
    check(rt and own and all(rej.values()) and issubclass(JWTError, Exception),
          "٣ الرمزُ يُنشأ ويُقرأ بحقوله، ويُرفض المعدَّلُ و‏none و‏HS512 والمنتهي والموقَّعُ بسرٍّ آخر",
          f"حقول {rt} · مالك {own} · رفض {rej}")
except Exception as e:                                            # noqa: BLE001
    check(False, "٣ الرمز عبر ‏PyJWT", f"{type(e).__name__}: {str(e)[:200]}")

# ٤
try:
    from curl_cffi import requests as cr
    with cr.Session(impersonate="chrome") as s:
        ok4 = hasattr(s, "get") and hasattr(s, "post")
    v4 = md.version("curl_cffi")
    check(ok4 and V(v4) >= V("0.15.0"), "٤ ‏curl_cffi: جلسةٌ بانتحال بصمة ‏chrome تُنشأ بالواجهة نفسِها", f"curl_cffi {v4}")
except Exception as e:                                            # noqa: BLE001
    check(False, "٤ ‏curl_cffi بانتحال البصمة", f"{type(e).__name__}: {str(e)[:200]}")

# ٥
try:
    import google.generativeai as genai
    import google.protobuf as pb
    ok5 = callable(genai.configure) and hasattr(genai.GenerativeModel, "generate_content_async")
    check(ok5 and V(pb.__version__) >= V("5.29.6"), "٥ ‏Gemini يُستورد بواجهة ‏agents/base.py، و‏protobuf ≥5.29.6",
          f"google-generativeai {md.version('google-generativeai')} · protobuf {pb.__version__}")
except Exception as e:                                            # noqa: BLE001
    check(False, "٥ ‏Gemini و‏protobuf", f"{type(e).__name__}: {str(e)[:200]}")

print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)

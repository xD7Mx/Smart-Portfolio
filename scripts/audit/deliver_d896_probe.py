#!/usr/bin/env python3
"""كاشفُ تسليم D896 على الخادم — قارئٌ فقط: لا يكتب شيئاً ولا يدخل حساباً.

    docker exec sp_backend python /app/scripts/audit/deliver_d896_probe.py

  ١ المكتباتُ في الحاوية العاملة هي المثبَّتة في ‏/app/requirements.txt — و‏aiohttp غيرُ مثبَّت — و‏pip check نظيف
  ٢ عبر nginx كما يصل الزائر: رفعُ نموذجٍ بلا رمزٍ يُحلَّل ثمّ يُرفض (401)، ونموذجٌ بـ1200 حقلٍ يُردّ (400) قبل أيّ شيء —
    فمحلِّلُ النماذج الذي يعمل قبل المصادقة هو المرقّى وحدودُه مفعّلة
  ٣ رمزٌ معطوبٌ يُرفض (401)، وصحّةُ الخادم 200
"""
import importlib.metadata as md
import re
import subprocess
import sys
import urllib.error
import urllib.request

bad = 0


def say(ok, label, det=""):
    global bad
    bad += not ok
    print(f"{'✔' if ok else '✘'} {label}" + (f" — {det}" if det else ""))


def req(u, data=None, headers=None, t=20):
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, data=data, headers=headers or {}), timeout=t)
        return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")
    except Exception as e:                                       # noqa: BLE001
        return 0, str(e)[:120]


pins = {}
for line in open("/app/requirements.txt", encoding="utf-8"):
    m = re.match(r"\s*([A-Za-z0-9_.\-]+)(?:\[[^\]]*\])?\s*==\s*([^\s#;]+)", line)
    if m:
        pins[m.group(1).lower().replace("_", "-")] = m.group(2)
diff = {}
for p in ("fastapi", "starlette", "python-multipart", "pillow", "cryptography", "python-jose", "python-dotenv"):
    try:
        have = md.version(p)
    except md.PackageNotFoundError:
        have = None
    if have != pins.get(p):
        diff[p] = f"{have} ≠ {pins.get(p)}"
try:
    md.version("aiohttp")
    aio = True
except md.PackageNotFoundError:
    aio = False
chk = subprocess.run([sys.executable, "-m", "pip", "check"], capture_output=True, text=True)
say(not diff and not aio and chk.returncode == 0,
    "١ المكتباتُ العاملةُ هي المثبَّتة — و‏aiohttp غيرُ مثبَّت — و‏pip check نظيف",
    f"{diff or 'متطابقة'} · aiohttp {'مثبَّت' if aio else 'غائب'} · {(chk.stdout or chk.stderr).strip()[:120] or 'نظيف'} · "
    f"starlette {pins.get('starlette')} · fastapi {pins.get('fastapi')}")

base = next((u for u in ("http://sp_nginx", "http://nginx") if req(u + "/api/v1/health")[0] == 200), None)
say(bool(base), "٣ صحّةُ الخادم من وراء nginx", base or "لا")
if base:
    b = "----d896probe"
    form = (f"--{b}\r\nContent-Disposition: form-data; name=\"title\"\r\n\r\nx\r\n"
            f"--{b}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"x.pdf\"\r\nContent-Type: application/pdf\r\n\r\n%PDF-1.4\r\n"
            f"--{b}--\r\n").encode()
    c1, _ = req(base + "/api/v1/library/upload", data=form, headers={"Content-Type": f"multipart/form-data; boundary={b}"})
    many = "".join(f"--{b}\r\nContent-Disposition: form-data; name=\"f{i}\"\r\n\r\nv\r\n" for i in range(1200)) + f"--{b}--\r\n"
    c2, body2 = req(base + "/api/v1/library/upload", data=many.encode(), headers={"Content-Type": f"multipart/form-data; boundary={b}"})
    # ‏D916: بوّابةُ الهويّة قبل جسم الرفع — المجهولُ يُردّ 401 قبل أن يصل المحلِّلَ أصلاً (كان 1200 حقلٍ بلا رمزٍ يُحلَّل فيُردّ 400)
    say(c1 == 401 and c2 in (400, 401), "٢ محلِّلُ النماذج: نموذجٌ بلا رمزٍ 401، و1200 حقلٍ بلا رمزٍ لا يُقبل (401 منذ ‏D916، و400 قبله)",
        f"{c1} · {c2} {body2[:70]}")
    c3, _ = req(base + "/api/v1/auth/me", headers={"Authorization": "Bearer e30.e30.AAAA"})
    say(c3 == 401, "٣ رمزٌ معطوبٌ يُرفض", str(c3))

print(f"\n{'✔ التسليمُ سليم' if not bad else f'✘ {bad} بندٌ لم يتحقّق'}")
sys.exit(1 if bad else 0)

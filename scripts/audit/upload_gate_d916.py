#!/usr/bin/env python3
"""حارسُ D916 — التدقيق F-46: كلُّ رفعٍ متعدّد الأجزاء يُقرأ إلى قرص الخادم قبل فحص الهويّة.

FastAPI يقرأ جسمَ ‏multipart قبل حلّ التبعيّات: الصورةُ الشخصيّة وكتبُ المكتبة وغلافُها (و‏/backups/restore قبل ‏D912) تُكتب على
القرص كاملةً ثمّ يُردّ 401 — و‏nginx يقبل 80M للطلب. وكانت الصورةُ الشخصيّة تُقرأ كلُّها إلى الذاكرة قبل رفض ما فوق 5 م.ب.

  ١ بلا توكن: رفعُ 64 م.ب إلى كلّ نقطة رفعٍ يُردّ 401 قبل أن يُقرأ منه شيءٌ يُذكر
  ٢ توكنٌ مزوّرٌ أو منتهٍ: 401 كذلك قبل القراءة
  ٣ توكنٌ صحيح: البوّابةُ تمرّره (لا 401 منها) — والنقطةُ تقرّر ما بعدها كما كانت
  ٤ المساراتُ العامّة كلُّها ‏GET (فلا رفعَ مشروعاً تمنعه البوّابة) — والبوّابةُ أعمقُ من ‏CORS
  ٥ الصورةُ الشخصيّة: الحجمُ يُفحص قبل القراءة إلى الذاكرة

    python3 scripts/audit/upload_gate_d916.py
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
B = ROOT / "backend"
fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {detail}" if detail else ""))


HARNESS = r'''
import asyncio, json, sys
from main import app
from app.core.auth import create_access_token
BOUND = b"xD916x"
MB = 1 << 20


async def raw(path, auth=None, mbs=64):
    head = (b"--" + BOUND + b'\r\nContent-Disposition: form-data; name="title"\r\n\r\nt\r\n--' + BOUND
            + b'\r\nContent-Disposition: form-data; name="file"; filename="a.bin"\r\nContent-Type: application/octet-stream\r\n\r\n')
    chunks = [head] + [b"x" * MB] * mbs + [b"\r\n--" + BOUND + b"--\r\n"]
    st = {"i": 0, "pulled": 0, "status": None}

    async def receive():
        i = st["i"]
        st["i"] += 1
        if i < len(chunks):
            st["pulled"] += len(chunks[i])
            return {"type": "http.request", "body": chunks[i], "more_body": i < len(chunks) - 1}
        await asyncio.sleep(3600)

    async def send(m):
        if m["type"] == "http.response.start":
            st["status"] = m["status"]
    hs = [(b"host", b"x"), (b"content-type", b"multipart/form-data; boundary=" + BOUND),
          (b"content-length", str(sum(map(len, chunks))).encode())]
    if auth:
        hs.append((b"authorization", auth.encode()))
    scope = {"type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1", "method": "POST", "scheme": "http",
             "path": path, "raw_path": path.encode(), "query_string": b"", "root_path": "", "headers": hs,
             "client": ("10.9.9.9", 5), "server": ("x", 80)}
    try:
        await asyncio.wait_for(app(scope, receive, send), 120)
    except Exception as e:                                       # النقطةُ نفسُها قد تفشل بلا قاعدة — يكفي أنّ البوّابةَ مرّرت
        st["status"] = st["status"] or f"exc:{type(e).__name__}"
    return st["status"], st["pulled"], sum(map(len, chunks))

PATHS = ["/api/v1/settings/avatar", "/api/v1/library/upload", "/api/v1/library/7/cover", "/api/v1/backups/restore"]


async def main():
    R = {"anon": {}, "forged": {}, "valid": {}}
    for p in PATHS:
        R["anon"][p] = await raw(p)
        R["forged"][p] = await raw(p, "Bearer eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJvd25lciJ9.forged")
    tok = create_access_token()
    R["valid"]["/api/v1/library/upload"] = await raw("/api/v1/library/upload", "Bearer " + tok, mbs=2)
    print("RESULT " + json.dumps(R))
asyncio.run(main())
'''
work = Path(tempfile.mkdtemp(prefix="sp_d916_"))
env = dict(os.environ, PYTHONPATH=str(B), SCHEDULER_ENABLED="false", TELEGRAM_ENABLED="false", JWT_SECRET="d916-gate-test-secret-0123456789abcdef",
           APP_PASSWORD="pw-d916", SP_STATE_DIR=str(work), LASTGOOD_PATH=str(work / "lg.json"), BACKUP_DIR=str(work / "b"),
           LIBRARY_DIR=str(work / "lib"), DATABASE_URL="postgresql://sp@/none?host=/nonexistent&port=1")
pr = subprocess.run([sys.executable, "-c", HARNESS], cwd=str(work), env=env, capture_output=True, text=True, timeout=600)
line = next((x for x in pr.stdout.splitlines() if x.startswith("RESULT ")), None)
if not line:
    check(False, "١–٣ السيناريو يعمل", (pr.stderr.strip().splitlines() or ["?"])[-1][:300])
else:
    R = json.loads(line[7:])
    for k, lab in (("anon", "١ بلا توكن"), ("forged", "٢ توكنٌ مزوّر")):
        bad = {p: v for p, v in R[k].items() if not (v[0] == 401 and v[1] <= (1 << 20))}
        check(not bad, f"{lab}: رفعُ 64 م.ب إلى نقاط الرفع الأربع يُردّ 401 قبل أن يُقرأ منه شيءٌ يُذكر",
              "؛ ".join(f"{p.split('/api/v1/')[1]}: {v[0]} بعد {v[1] / 1048576:.0f} م.ب" for p, v in R[k].items()))
    st, pulled, total = R["valid"]["/api/v1/library/upload"]
    check(st != 401 and pulled == total, "٣ توكنٌ صحيح: البوّابةُ تمرّره والنقطةُ تقرأ رفعَه وتقرّر ما بعده كما كانت",
          f"{st} · قُرئ {pulled / 1048576:.1f} م.ب من {total / 1048576:.1f}")

# ٤ المساراتُ العامّة كلُّها GET، والبوّابةُ أعمقُ من CORS
pub = []
for f in ("settings.py", "market.py", "widget.py", "health.py", "auth.py"):
    src = (B / "app/api/v1/endpoints" / f).read_text(encoding="utf-8")
    pub += re.findall(r"@public_router\.(\w+)\(", src)
auth_src = (B / "app/api/v1/endpoints/auth.py").read_text(encoding="utf-8")
auth_upload = "UploadFile" in auth_src or "File(" in auth_src
main = (B / "main.py").read_text(encoding="utf-8")
i_gate, i_cors = main.find("app.add_middleware(UploadAuthGate)"), main.find("app.add_middleware(\n    CORSMiddleware")
check(pub and set(pub) == {"get"} and not auth_upload and 0 <= i_gate < i_cors,
      "٤ المساراتُ العامّة كلُّها ‏GET ولا رفعَ في الدخول — فلا تمنع البوّابةُ مشروعاً — وهي أعمقُ من ‏CORS",
      f"العامّة: {sorted(set(pub))}")

# ٥ الصورةُ الشخصيّة
st_src = (B / "app/api/v1/endpoints/settings.py").read_text(encoding="utf-8")
av = st_src[st_src.index("async def upload_avatar("):]
av = av[:av.index("\n@")]
check("(file.size or 0) > 5 * 1024 * 1024" in av and av.index("(file.size or 0)") < av.index("await file.read()"),
      "٥ الصورةُ الشخصيّة: الحجمُ يُفحص قبل القراءة إلى الذاكرة")
print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)

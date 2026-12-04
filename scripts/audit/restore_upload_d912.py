#!/usr/bin/env python3
"""حارسُ D912 — التدقيق F-11: رفعُ ملفّ الاستعادة يُقرأ قبل الهويّة، وبلا سقف، ويُحمَّل ثلاثاً في الذاكرة.

قِيس على الشفرة القديمة: ‎`restore_backup(file: UploadFile = File(...))`‎ يجعل FastAPI يقرأ الرفعَ كلَّه إلى قرص الحاوية **قبل**
فحص التوكن — 64 م.ب بلا توكن قُرئت كاملةً ثمّ ردّت 401 — و‏nginx يقبل على هذا المسار حتى 2 ج.ب؛ ثمّ ‎`await file.read()`‎
و‎`json.loads`‎ يبلغان 3.0× حجمِ الملفّ في الذاكرة على خادمٍ ذاكرتُه كلُّها 2 ج.ب.

  ١ بلا توكن: رفعُ 64 م.ب يُردّ 401 قبل أن يُقرأ منه شيءٌ يُذكر
  ٢ الإعداد: حدُّ ‏nginx للمسار ≤ 600 م.ب في الملفّين (لا 2048M) ومرورُه بلا تخزينٍ وسيط، ونقطةُ الاستعادة للمالك ولا معاملَ ملفٍّ فيها
  ٣ الواجهة: ردُّ 413 من الوسيط (صفحةٌ لا نصّ) يُقال «أكبرُ من حدّ الاستعادة» لا «تعذّر» العامّة
  ٤ المالك وحجمٌ معلَنٌ فوق السقف ⇒ 413 بالعربية قبل قراءة البايت الأوّل
  ٥ المالك ورفعٌ مجزّأٌ بلا حجمٍ معلَن فوق السقف ⇒ يُقطع عند السقف (413) ولا يُقرأ الباقي
  ٦ الذاكرةُ المتاحة لا تكفي ⇒ 503 «لم يُلمس شيء»: لا صفَّ تغيّر ولا نسخةَ أمانٍ كُتبت
  ٧ الاستعادةُ السليمة تعمل: نسخةٌ بملفّات مكتبةٍ مضمَّنة ⇒ 200 والصفوفُ والملفّاتُ كما في النسخة
  ٨ الذاكرة: قراءةُ نسخةٍ بحجم S تبلغ ≤ 2.4×S (قِيس القديم في الحارس نفسه للمقارنة)

    SP_PG_PORT=55432 SP_PG_HOST=/var/tmp/sppg python3 scripts/audit/restore_upload_d912.py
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
import asyncio, base64, hashlib, io, json, os, sys, tracemalloc
MODE = sys.argv[1]
BOUND = b"xD912x"


def multipart(payload: bytes, name="file", filename="b.json"):
    return (b"--" + BOUND + b'\r\nContent-Disposition: form-data; name="' + name.encode() + b'"; filename="' + filename.encode()
            + b'"\r\nContent-Type: application/json\r\n\r\n' + payload + b"\r\n--" + BOUND + b"--\r\n")


async def raw(app, chunks, headers=(), declared=True, path="/api/v1/backups/restore"):
    st = {"pulled": 0, "i": 0, "status": None, "body": b""}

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
        elif m["type"] == "http.response.body":
            st["body"] += m.get("body", b"")
    hs = [(b"host", b"x"), (b"content-type", b"multipart/form-data; boundary=" + BOUND)] + list(headers)
    if declared:
        hs.append((b"content-length", str(sum(map(len, chunks))).encode()))
    scope = {"type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1", "method": "POST", "scheme": "http",
             "path": path, "raw_path": path.encode(), "query_string": b"", "root_path": "", "headers": hs,
             "client": ("10.9.9.9", 5), "server": ("x", 80)}
    await asyncio.wait_for(app(scope, receive, send), 300)
    try:
        detail = json.loads(st["body"] or b"{}").get("detail")
    except Exception:
        detail = None
    return st["status"], detail, st["pulled"]


def body_chunks(total_mb, head_tail=True):
    one = b"x" * (1 << 20)
    head = b"--" + BOUND + b'\r\nContent-Disposition: form-data; name="file"; filename="a.json"\r\nContent-Type: application/json\r\n\r\n'
    return [head] + [one] * total_mb + [b"\r\n--" + BOUND + b"--\r\n"]


async def main():
    R = {}
    if MODE == "noauth":
        from main import app
        s, d, pulled = await raw(app, body_chunks(64))
        R["noauth"] = [s, pulled]
        print("RESULT " + json.dumps(R, ensure_ascii=False))
        return
    from app.core.database import init_db
    await init_db()
    import httpx
    from main import app
    from app.services import backup_service as BS
    from app.api.v1.endpoints import backup as BK
    from app.services.library_service import LIBRARY_DIR
    R["cap_mb"] = getattr(BS, "RESTORE_MAX_BYTES", 8 << 20) >> 20     # الشفرةُ القديمة بلا سقف: يُقاس على 8 ليظهر عطبُها بنداً بنداً
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://x", timeout=300) as c:
        own = (await c.post("/api/v1/auth/login", json={"username": "d7m", "password": "pw-d912ru"})).json()["data"]["access_token"]
        H = {"Authorization": f"Bearer {own}"}
        HB = [(b"authorization", f"Bearer {own}".encode())]
        await c.post("/api/v1/cash/deposit", json={"amount": 10000, "date": "2026-01-02"}, headers=H)
        await c.post("/api/v1/companies", json={"symbol": "1120", "name_ar": "الراجحي"}, headers=H)
        cid = (await c.get("/api/v1/companies", headers=H)).json()["data"][0]["id"]
        buy = lambda q, d: c.post("/api/v1/transactions", json={"company_id": cid, "transaction_type": "BUY", "shares": q,
                                                                "price_per_share": 10, "transaction_date": d}, headers=H)
        n_tx = lambda: c.get("/api/v1/transactions", headers=H)
        cnt = lambda r: len((lambda d: d.get("items", d) if isinstance(d, dict) else d)(r.json()["data"]))
        await buy(100, "2026-02-01")
        # مكتبةٌ بملفّين (3 م.ب) ⇒ نسخةُ التنزيل تضمّنهما base64
        LIBRARY_DIR.mkdir(parents=True, exist_ok=True)
        blobs = {"bk1.pdf": os.urandom(2 << 20), "bk2.pdf": os.urandom(1 << 20)}
        for n, b in blobs.items():
            (LIBRARY_DIR / n).write_bytes(b)
        dump_a = (await c.get("/api/v1/backups/download", headers=H)).content
        R["dump_mb"] = round(len(dump_a) / 1048576, 2)
        R["dump_has_files"] = sorted((json.loads(dump_a).get("library_files") or {}).keys())
        R["n_dump"] = cnt(await n_tx())
        await buy(50, "2026-03-01")
        for n in blobs:
            (LIBRARY_DIR / n).unlink()
        bdir = BS.BACKUP_DIR
        safety0 = sorted(p.name for p in bdir.glob("smart-portfolio-backup-*.json")) if bdir.exists() else []
        R["n_before"] = cnt(await n_tx())

        # ٤ حجمٌ معلَنٌ فوق السقف
        big = (R["cap_mb"] + 4)
        s, d, pulled = await raw(app, body_chunks(big), headers=HB)
        R["declared"] = [s, d, pulled]
        # ٥ مجزّأٌ بلا حجمٍ معلَن
        s, d, pulled = await raw(app, body_chunks(big), headers=HB, declared=False)
        R["chunked"] = [s, d, pulled, (big + 1) << 20]
        # ٦ الذاكرةُ لا تكفي
        o = getattr(BS, "mem_available", None)
        BS.mem_available = lambda: 10 << 20
        try:
            r = await c.post("/api/v1/backups/restore", files={"file": ("a.json", dump_a, "application/json")}, headers=H)
            R["mem"] = [r.status_code, r.json().get("detail")]
        finally:
            BS.mem_available = o
        safety1 = sorted(p.name for p in bdir.glob("smart-portfolio-backup-*.json")) if bdir.exists() else []
        R["mem_untouched"] = [cnt(await n_tx()), safety1 == safety0]
        # ٧ الاستعادةُ السليمة
        r = await c.post("/api/v1/backups/restore", files={"file": ("a.json", dump_a, "application/json")}, headers=H)
        R["ok"] = [r.status_code, (r.json().get("data") or {}).get("safety_backup"), (r.json().get("detail") or "")[:120]]
        R["n_after"] = cnt(await n_tx())
        R["files_back"] = {n: ((LIBRARY_DIR / n).exists() and hashlib.sha256((LIBRARY_DIR / n).read_bytes()).hexdigest()
                               == hashlib.sha256(b).hexdigest()) for n, b in blobs.items()}

    # ٨ الذاكرة: قراءةُ نسخةٍ أكبر (≈ 6 م.ب) — الجديدة عبر ‏_read_dump، والقديمة (bytes كاملة + ‏json.loads) للمقارنة
    files = {}
    for i in range(3):
        b = os.urandom(1536 << 10)
        files[f"m{i}.pdf"] = {"sha256": hashlib.sha256(b).hexdigest(), "data": base64.b64encode(b).decode()}
    payload = json.dumps({"version": 2, "tables": {}, "library_files": files}, indent=2).encode()
    del files
    size = len(payload)
    from starlette.requests import Request
    body = multipart(payload)
    del payload
    parts = [body[i:i + 65536] for i in range(0, len(body), 65536)]
    del body
    k = {"i": 0}

    async def rcv():
        i = k["i"]
        k["i"] += 1
        return {"type": "http.request", "body": parts[i], "more_body": i < len(parts) - 1}
    scope = {"type": "http", "method": "POST", "path": "/api/v1/backups/restore", "headers": [
        (b"content-type", b"multipart/form-data; boundary=" + BOUND)], "query_string": b"", "app": app}
    new_f = None
    if hasattr(BK, "_read_dump"):
        tracemalloc.start()
        tracemalloc.reset_peak()
        base = tracemalloc.get_traced_memory()[0]
        d = await BK._read_dump(Request(scope, rcv))
        peak = tracemalloc.get_traced_memory()[1]
        tracemalloc.stop()
        new_f = round((peak - base) / size, 2) if isinstance(d, dict) else None
        del d
    # القديم: ‏await file.read() ثمّ ‏json.loads والـbytes حيّةٌ إلى نهاية الطلب
    k["i"] = 0
    from starlette.requests import Request as Rq
    form = await Rq(scope, rcv).form()
    up = form["file"]
    tracemalloc.start()
    tracemalloc.reset_peak()
    base = tracemalloc.get_traced_memory()[0]
    up.file.seek(0)
    rawb = up.file.read()
    d2 = json.loads(rawb)
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    await form.close()
    R["mem_factor"] = [new_f, round((peak - base) / size, 2), round(size / 1048576, 1)]
    del d2, rawb
    print("RESULT " + json.dumps(R, ensure_ascii=False, default=str))
asyncio.run(main())
'''


def run(mode, extra_env):
    work = Path(tempfile.mkdtemp(prefix="sp_d912_"))
    env = dict(os.environ, PYTHONPATH=str(B), SCHEDULER_ENABLED="false", TELEGRAM_ENABLED="false", APP_PASSWORD="pw-d912ru",
               JWT_SECRET="d912ru-test", SP_STATE_DIR=str(work), LASTGOOD_PATH=str(work / "lg.json"), BACKUP_DIR=str(work / "backups"),
               LIBRARY_DIR=str(work / "library"), RESTORE_MAX_MB="8", **extra_env)
    pr = subprocess.run([sys.executable, "-c", HARNESS, mode], cwd=str(work), env=env, capture_output=True, text=True, timeout=900)
    line = next((x for x in pr.stdout.splitlines() if x.startswith("RESULT ")), None)
    if not line:
        return None, (pr.stderr.strip().splitlines() or ["?"])[-1][:300]
    return json.loads(line[7:]), ""


# ١ بلا توكن (بلا قاعدة: الرفضُ قبل أيّ قاعدة)
R1, err = run("noauth", {"DATABASE_URL": "postgresql://sp@/none?host=/nonexistent&port=1"})
if R1 is None:
    check(False, "١ بلا توكن: يعمل السيناريو", err)
else:
    s, pulled = R1["noauth"]
    check(s == 401 and pulled <= (1 << 20), "١ بلا توكن: رفعُ 64 م.ب يُردّ 401 قبل أن يُقرأ منه شيءٌ يُذكر",
          f"{s} · قُرئ {pulled / 1048576:.1f} م.ب من 64")

# ٢ الإعداد
for p in ("docker/nginx.conf", "docker/nginx-app.conf"):
    t = (ROOT / p).read_text(encoding="utf-8")
    m = re.search(r"location /api/v1/backups/ \{(.*?)\n    \}", t, re.S)
    blk = m.group(1) if m else ""
    lim = re.search(r"client_max_body_size (\d+)M;", blk)
    check(bool(lim) and int(lim.group(1)) <= 600 and "proxy_request_buffering off;" in blk,
          f"٢ ‏{p}: حدُّ رفع النسخة ≤ 600 م.ب (لا 2048M) ويمرّ بلا تخزينٍ وسيط", lim.group(0) if lim else "لا حدّ")
bk = (B / "app/api/v1/endpoints/backup.py").read_text(encoding="utf-8")
rest = bk[bk.index('@router.post("/restore"'):]
rest = rest[:rest.index("\n@router", 10)]
check('@router.post("/restore", dependencies=[Depends(require_owner)])' in bk and "UploadFile" not in rest and "File(" not in rest
      and not re.search(r"=\s*await\s+file\.read\(\)", bk),
      "٢ نقطةُ الاستعادة للمالك ولا معاملَ ملفٍّ فيها (فلا قراءةَ قبل الهويّة) ولا ‎`await file.read()`‎")

# ٣ الواجهة
sp = (ROOT / "frontend/src/pages/SettingsPage.tsx").read_text(encoding="utf-8")
check("status === 413" in sp and "أكبرُ من حدّ الاستعادة" in sp,
      "٣ الواجهة: ردُّ 413 من الوسيط يُقال «أكبرُ من حدّ الاستعادة» لا «تعذّر» العامّة")

port, host = os.environ.get("SP_PG_PORT"), os.environ.get("SP_PG_HOST")
if not port:
    print("SKIP ٤–٨ السيناريو الحيّ على Postgres (عيّن SP_PG_PORT و SP_PG_HOST)")
    print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
    sys.exit(fail)
dbn = "sp_d912ru"


def sql(q, d="postgres"):
    return subprocess.run(["psql", "-h", host, "-p", port, "-U", "sp", "-d", d, "-qAt", "-c", q], capture_output=True, text=True)


sql(f"DROP DATABASE IF EXISTS {dbn} WITH (FORCE)")
sql(f"CREATE DATABASE {dbn}")
try:
    R, err = run("full", {"DATABASE_URL": f"postgresql://sp@/{dbn}?host={host}&port={port}"})
finally:
    sql(f"DROP DATABASE IF EXISTS {dbn} WITH (FORCE)")
if R is None:
    check(False, "٤–٨ السيناريو الحيّ يعمل", err)
    sys.exit(1)
cap = R["cap_mb"] << 20
s, d, pulled = R["declared"]
check(s == 413 and isinstance(d, str) and "حدّ الاستعادة" in d and "لم يُلمس" in d and pulled <= (1 << 20),
      "٤ حجمٌ معلَنٌ فوق السقف ⇒ 413 بالعربية قبل قراءة البايت الأوّل", f"{s} · {d} · قُرئ {pulled / 1048576:.1f} م.ب")
s, d, pulled, total = R["chunked"]
check(s == 413 and isinstance(d, str) and "حدّ الاستعادة" in d and cap < pulled <= cap + (2 << 20),
      "٥ رفعٌ مجزّأٌ بلا حجمٍ معلَن ⇒ يُقطع عند السقف ولا يُقرأ الباقي",
      f"{s} · قُرئ {pulled / 1048576:.1f} م.ب من {total / 1048576:.0f} (السقف {R['cap_mb']})")
s, d = R["mem"]
n_mem, no_safety = R["mem_untouched"]
check(s == 503 and isinstance(d, str) and "لم يُلمس" in d and n_mem == R["n_before"] and no_safety,
      "٦ الذاكرةُ لا تكفي ⇒ 503 «لم يُلمس شيء»: لا صفَّ تغيّر ولا نسخةَ أمانٍ كُتبت", f"{s} · {d} · عمليات {n_mem}/{R['n_before']}")
st, safety, det = R["ok"]
check(st == 200 and safety and R["n_after"] == R["n_dump"] and R["n_before"] == R["n_dump"] + 1 and all(R["files_back"].values())
      and R["dump_has_files"] == ["bk1.pdf", "bk2.pdf"],
      "٧ الاستعادةُ السليمة: نسخةٌ بملفّات مكتبةٍ مضمَّنة ⇒ 200 والعملياتُ كما في النسخة والملفّاتُ بأختامها",
      f"{st} · عمليات {R['n_before']}→{R['n_after']} · ملفّات {R['files_back']} · نسخة {R['dump_mb']} م.ب {det}")
new_f, old_f, mb = R["mem_factor"]
check(new_f is not None and new_f <= 2.4,
      "٨ الذاكرة: قراءةُ النسخة ≤ 2.4× حجمها (والطريقةُ القديمة للمقارنة)", f"الجديدة {new_f}× · القديمة {old_f}× · لنسخةٍ {mb} م.ب")
print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)

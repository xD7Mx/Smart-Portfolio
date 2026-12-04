#!/usr/bin/env python3
"""حارسُ D922 — التدقيق F-43: تنزيلُ النسخة الاحتياطيّة كان يبني النسخةَ كلَّها في الذاكرة ثمّ يضغطها دفعةً واحدة.

كان ‏GET /backups/download يقرأ ملفّاتِ المكتبة كلَّها ويرمّزها ‏base64 في قاموس، ثمّ ‏json.dumps ثمّ ‏encode: ثلاثُ نسخٍ من
المكتبة في الذاكرة معاً (مكتبةُ المالك 82 م.ب ⇐ ذروةٌ نحو 330 م.ب على خادمٍ ذاكرتُه 2 ج.ب) — ثمّ يضغط ‏GZip الجسمَ كلَّه
باستدعاءٍ واحدٍ في حلقة الأحداث، فيقف الخادمُ كلُّه (كلُّ طلبٍ ودورةُ صقر) حتى ينتهي.

  ١ الصيغةُ كما كانت بايتاً ببايت (مكتبةٌ فيها اسمٌ عربيٌّ بعلامة تنصيص وملفٌّ فارغ وملفٌّ مؤقّتٌ مستثنى · مكتبةٌ فارغة · فوقَ السقف)
  ٢ الطولُ معلومٌ قبل أوّل بايت ويساوي الجسمَ في الحالات الثلاث
  ٣ الذاكرةُ قطعةٌ لا نسخة: ذروةُ تدفّق مكتبةٍ 24 م.ب دون 6 م.ب — والطريقةُ القديمة على المكتبة نفسِها تتجاوز ضعفَيها (حساسيّةُ القياس)
  ٤ عبر التطبيق: المالكُ ينزّل (‏Content-Length = الجسم، والسجلُّ بحجمه) · ومع ‏gzip الجسمُ نفسُه وحلقةُ الأحداث لا تقف
     أكثرَ من 0.3 ث · والمجهولُ 401
  ٥ كتابٌ يُستبدل أثناء التنزيل (إعادةُ تسمية) ⇒ النسخةُ متّسقة: بصمةُ كلِّ ملفٍّ تطابق بياناتِه، والطولُ كما أُعلن ·
     وملفٌّ يتغيّر في مكانه بين القراءتين ⇒ ينقطع التنزيلُ ظاهراً لا نسخةٌ تالفة
  ٦ الاستعادةُ من النسخة المتدفّقة تُعيد الكتبَ بايتاً ببايت والجداول

    SP_PG_PORT=55432 SP_PG_HOST=/var/tmp/sppg python3 scripts/audit/backup_stream_d922.py
"""
import json
import os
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


port, host = os.environ.get("SP_PG_PORT"), os.environ.get("SP_PG_HOST")
if not port:
    print("SKIP ١–٦ (عيّن SP_PG_PORT و SP_PG_HOST)")
    sys.exit(0)
dbn = "sp_d922bs"


def sql(q, d="postgres"):
    return subprocess.run(["psql", "-h", host, "-p", port, "-U", "sp", "-d", d, "-qAt", "-c", q], capture_output=True, text=True)


HARNESS = r'''
import asyncio, base64, gzip, hashlib, json, os, re, time, tracemalloc
from pathlib import Path
R = {}
LIB = Path(os.environ["LIBRARY_DIR"])
MB = 1024 * 1024


def fixgen(src: bytes, dst: bytes) -> bytes:
    """‏dst وفيه ‏generated_at من ‏src — الوقتُ وحده يختلف بين بناءين."""
    g = re.search(rb'"generated_at": "[^"]*"', src).group(0)
    return re.sub(rb'"generated_at": "[^"]*"', lambda _: g, dst, count=1)


async def main():
    from app.core.database import init_db, AsyncSessionLocal
    await init_db()
    from app.services import backup_service as BS
    from app.models.portfolio import Note, NoteScope
    from app.models.market import Backup
    from sqlalchemy import select, delete
    async with AsyncSessionLocal() as db:
        db.add(Note(scope=NoteScope.MARKET, content="ملاحظةٌ تعود مع النسخة"))
        await db.commit()

    LIB.mkdir(parents=True, exist_ok=True)
    files = {"book-1.pdf": os.urandom(12 * MB + 1), "book-2.pdf": os.urandom(12 * MB + 2),
             'كتاب "ج".txt': ("نصُّ الكتاب\n" * 4000).encode("utf-8"), "cover-1.jpg": b"\xff", "empty.txt": b""}
    for n, raw in files.items():
        (LIB / n).write_bytes(raw)
    (LIB / "upload-x.tmp").write_bytes(b"half")
    lib_mb = sum(map(len, files.values())) / MB

    async def both():
        async with AsyncSessionLocal() as db:
            old = json.dumps(await BS.build_dump(db, include_files=True), ensure_ascii=False, indent=2).encode("utf-8")
            body, ck = await BS.build_download(db)
            new = b"".join(body)
        return old, new, body.size

    # ١ و٢: ثلاثُ حالات
    same, sizes = [], []
    old, new, size = await both()
    same.append(fixgen(old, new) == old); sizes.append(size == len(new))
    R["names"] = sorted(json.loads(new).get("library_files", {}).keys())
    cap = BS.LIBRARY_FILES_CAP
    BS.LIBRARY_FILES_CAP = 1
    o2, n2, s2 = await both()
    BS.LIBRARY_FILES_CAP = cap
    same.append(fixgen(o2, n2) == o2 and json.loads(n2).get("library_files_skipped") is True and "library_files" not in json.loads(n2))
    sizes.append(s2 == len(n2))
    hold = Path(str(LIB) + "-hold"); LIB.rename(hold); LIB.mkdir()
    o3, n3, s3 = await both()
    LIB.rmdir(); hold.rename(LIB)
    same.append(fixgen(o3, n3) == o3 and "library_files" not in json.loads(n3)); sizes.append(s3 == len(n3))
    R["same"], R["sizes"] = same, sizes

    # ٣ الذاكرة
    async with AsyncSessionLocal() as db:
        tracemalloc.start()
        body, _ = await BS.build_download(db)
        n, h = 0, hashlib.sha256()
        for c in body:
            n += len(c); h.update(c)
        R["peak_new"] = tracemalloc.get_traced_memory()[1] / MB
        tracemalloc.stop()
        tracemalloc.start()
        d = await BS.build_dump(db, include_files=True)
        p = json.dumps(d, ensure_ascii=False, indent=2).encode("utf-8")
        R["peak_old"] = tracemalloc.get_traced_memory()[1] / MB
        tracemalloc.stop()
        del d, p
    R["lib_mb"] = lib_mb

    # ٤ عبر التطبيق
    import httpx
    from main import app
    from app.core.auth import create_access_token
    tok = create_access_token(minutes=5)
    H = {"Authorization": f"Bearer {tok}"}
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://x", timeout=300) as c:
        r = await c.get("/api/v1/backups/download", headers={**H, "Accept-Encoding": "identity"})
        async with AsyncSessionLocal() as db:
            row = (await db.execute(select(Backup).order_by(Backup.id.desc()).limit(1))).scalars().first()
        R["plain"] = {"status": r.status_code, "cl": r.headers.get("content-length"), "len": len(r.content),
                      "row": row.file_size if row else None, "ce": r.headers.get("content-encoding"),
                      "files": len(json.loads(r.content).get("library_files", {})) if r.status_code == 200 else None}
        gaps, stop = [], asyncio.Event()

        async def ticker():
            last = time.perf_counter()
            while not stop.is_set():
                await asyncio.sleep(0.005)
                now = time.perf_counter()
                gaps.append(now - last)
                last = now
        t = asyncio.create_task(ticker())
        await asyncio.sleep(0.05)
        # الخادمُ يعمل كلُّه داخل الطلب (‏ASGITransport) — والقياسُ يقف قبل أن يفكّ العميلُ الضغط، فلا يُحسب على الخادم
        async with c.stream("GET", "/api/v1/backups/download", headers={**H, "Accept-Encoding": "gzip"}) as rg:
            stop.set(); await t
            zipped = b"".join([x async for x in rg.aiter_raw()])
        unz = gzip.decompress(zipped) if rg.headers.get("content-encoding") == "gzip" else zipped
        R["gz"] = {"status": rg.status_code, "ce": rg.headers.get("content-encoding"),
                   "same": rg.status_code == 200 and fixgen(r.content, unz) == r.content,
                   "gap": max(gaps) if gaps else None}
        ra = await c.get("/api/v1/backups/download")
        R["anon"] = ra.status_code
        await c.post("/api/v1/auth/logout", headers=H)

    # ٥ الاتّساق
    async with AsyncSessionLocal() as db:
        body, _ = await BS.build_download(db)
    it = iter(body)
    chunks = [next(it)]
    tmp = LIB / "book-2.pdf.tmp"
    tmp.write_bytes(os.urandom(3 * MB + 7)); tmp.rename(LIB / "book-2.pdf")
    chunks.extend(it)
    out = b"".join(chunks)
    lf = json.loads(out)["library_files"]
    ok_sha = all(hashlib.sha256(base64.b64decode(m["data"])).hexdigest() == m["sha256"] for m in lf.values())
    R["swap"] = {"len": len(out) == body.size, "sha": ok_sha,
                 "orig": base64.b64decode(lf["book-2.pdf"]["data"]) == files["book-2.pdf"]}
    (LIB / "book-2.pdf").write_bytes(files["book-2.pdf"])
    async with AsyncSessionLocal() as db:
        body, _ = await BS.build_download(db)
    err = None
    try:
        it = iter(body)
        for c in it:
            if c.startswith(b'",\n      "data": "') or c.endswith(b'",\n      "data": "'):
                if b'"book-1.pdf"' in c:
                    with open(LIB / "book-1.pdf", "r+b") as f:
                        f.write(b"\x00" * 64)
    except OSError as e:
        err = str(e)
    R["inplace"] = err
    (LIB / "book-1.pdf").write_bytes(files["book-1.pdf"])

    # ٦ الاستعادة
    async with AsyncSessionLocal() as db:
        body, _ = await BS.build_download(db)
        dump = json.loads(b"".join(body))
    for n in files:
        (LIB / n).unlink()
    async with AsyncSessionLocal() as db:
        await db.execute(delete(Note)); await db.commit()
    async with AsyncSessionLocal() as db:
        await BS.restore_dump(db, dump)
    async with AsyncSessionLocal() as db:
        notes = [x.content for x in (await db.execute(select(Note))).scalars().all()]
    R["restore"] = {"files": all((LIB / n).exists() and (LIB / n).read_bytes() == raw for n, raw in files.items()),
                    "notes": notes}
    print("RESULT " + json.dumps(R, ensure_ascii=False))
asyncio.run(main())
'''

sql(f"DROP DATABASE IF EXISTS {dbn} WITH (FORCE)")
sql(f"CREATE DATABASE {dbn}")
work = Path(tempfile.mkdtemp(prefix="sp_d922_"))
env = dict(os.environ, DATABASE_URL=f"postgresql://sp@/{dbn}?host={host}&port={port}", APP_PASSWORD="pw-d922bs", JWT_SECRET="d922bs-test-secret",
           PYTHONPATH=str(B), SCHEDULER_ENABLED="false", TELEGRAM_ENABLED="false", SP_STATE_DIR=str(work), LASTGOOD_PATH=str(work / "lg.json"),
           BACKUP_DIR=str(work / "b"), LIBRARY_DIR=str(work / "lib"), LIBRARY_BLOB_DIR=str(work / "blobs"))
try:
    pr = subprocess.run([sys.executable, "-c", HARNESS], cwd=str(work), env=env, capture_output=True, text=True, timeout=900)
finally:
    sql(f"DROP DATABASE IF EXISTS {dbn} WITH (FORCE)")
    subprocess.run(["rm", "-rf", str(work)])
line = next((x for x in pr.stdout.splitlines() if x.startswith("RESULT ")), None)
if not line:
    check(False, "١–٦ السيناريو الحيّ يعمل", (pr.stderr.strip().splitlines() or ["?"])[-1][:300])
    sys.exit(1)
R = json.loads(line[7:])
check(all(R["same"]) and R["names"] == sorted(["book-1.pdf", "book-2.pdf", 'كتاب "ج".txt', "cover-1.jpg", "empty.txt"]),
      "١ الصيغةُ كما كانت بايتاً ببايت: مكتبةٌ (اسمٌ عربيٌّ بتنصيص · ملفٌّ فارغ · والمؤقّتُ مستثنى) · مكتبةٌ فارغة · فوقَ السقف",
      f"{R['same']} · {len(R['names'])} ملفّات")
check(all(R["sizes"]), "٢ الطولُ معلومٌ قبل أوّل بايت ويساوي الجسمَ في الحالات الثلاث", f"{R['sizes']}")
check(R["peak_new"] < 6 and R["peak_old"] > 2 * R["lib_mb"],
      f"٣ الذاكرةُ قطعةٌ لا نسخة: مكتبةٌ {R['lib_mb']:.0f} م.ب ⇐ ذروةُ التدفّق {R['peak_new']:.1f} م.ب (والطريقةُ القديمة {R['peak_old']:.0f} م.ب)")
P, G = R["plain"], R["gz"]
check(P["status"] == 200 and P["cl"] == str(P["len"]) and P["row"] == P["len"] and P["files"] == 5 and not P["ce"]
      and G["status"] == 200 and G["ce"] == "gzip" and G["same"] and G["gap"] is not None and G["gap"] < 0.3 and R["anon"] == 401,
      "٤ عبر التطبيق: ‏Content-Length = الجسم والسجلُّ بحجمه · ومع ‏gzip الجسمُ نفسُه وحلقةُ الأحداث لا تقف · والمجهولُ 401",
      f"طول {P['len']} · ترويسة {P['cl']} · سجلّ {P['row']} · أطولُ توقّفٍ {G['gap']:.3f} ث · مجهول {R['anon']}" if G["gap"] is not None else json.dumps(R["plain"]))
S = R["swap"]
check(S["len"] and S["sha"] and S["orig"] and R["inplace"] and "تغيّر" in R["inplace"],
      "٥ كتابٌ يُستبدل أثناء التنزيل ⇒ نسخةٌ متّسقةٌ بالكتاب الأصليّ · وملفٌّ يتغيّر في مكانه ⇒ ينقطع ظاهراً لا نسخةٌ تالفة",
      f"{S} · {R['inplace']}")
check(R["restore"]["files"] and R["restore"]["notes"] == ["ملاحظةٌ تعود مع النسخة"],
      "٦ الاستعادةُ من النسخة المتدفّقة تُعيد الكتبَ بايتاً ببايت والجداول", json.dumps(R["restore"], ensure_ascii=False))
print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)

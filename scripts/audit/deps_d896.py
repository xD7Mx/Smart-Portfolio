#!/usr/bin/env python3
"""حارسُ D896: ترقيةُ مكتبات الخادم الأمنيّة — الإصداراتُ المثبَّتة تسدّ الثغراتِ المعروفة، والبيئةُ التي تقيسها اللجنةُ
هي التي تُشحن، وتغيُّرُ توقيت إغلاق الجلسة في FastAPI (‏≥0.118: بعد الردّ ومهامّ الخلفية) لا يحجز اتّصالةَ القاعدة.

  ١ ‏requirements.txt: ‏starlette ≥1.3.1 · ‏python-multipart ≥0.0.31 · ‏Pillow ≥13.0.0 · ‏cryptography ≥50.0.1 ·
    ‏PyJWT ≥2.15.0 (‏D966: بدلَ ‏python-jose) · ‏python-dotenv ≥1.2.2 — و‏fastapi المثبَّتُ يقبل ‏starlette المثبَّت — و‏aiohttp محذوف
  ٢ المثبَّتُ في هذا المفسِّر هو المثبَّتُ في الملفّ — فما تقيسه اللجنةُ هو ما يُشحن
  ٣ لا وحدةَ في الخادم ولا في الحرّاس تستورد ‏aiohttp (حُذف لأنّه غيرُ مستعمَلٍ وفيه 51 تنبيهاً أمنيّاً)
  ٤ حيّ: رفعُ كتابٍ يُطلق اتّصالةَ القاعدة قبل تجهيزه في الخلفية — لا «معاملةَ خاملة» طوالَ التجهيز
  ٥ حيّ: ‏Pillow: غلافٌ من صورةٍ مرفوعة ومن أوّل صفحة ‏PDF يُكتبان ‏JPEG بعرض البطاقة
  ٦ حيّ: الرمز: صحيحٌ يفتح، ومعدَّلُ التوقيع وخوارزميّةُ ‏none يُرفضان (401)
  ٧ طريقُ النشر (‏scripts/ops/backend_deps.sh · مهمّتا ‏deps و‏deps_rollback): تُحفظ الصورةُ العاملة ثمّ تُبنى فوقها ثمّ تُفحص
    ثمّ تُبدَّل — ورجوعٌ تلقائيٌّ إن لم يصحّ الخادم

    SP_PG_PORT=55432 SP_PG_HOST=/var/tmp/sppg python3 scripts/audit/deps_d896.py
"""
import importlib.metadata as md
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


def V(s):
    try:
        from packaging.version import Version
        return Version(str(s))
    except Exception:                                             # noqa: BLE001
        return tuple(int(x) for x in re.findall(r"\d+", str(s))[:4])


# ١ الملفّ
req = {}
for line in (B / "requirements.txt").read_text(encoding="utf-8").splitlines():
    m = re.match(r"\s*([A-Za-z0-9_.\-]+)(?:\[[^\]]*\])?\s*==\s*([^\s#;]+)", line)
    if m:
        req[m.group(1).lower().replace("_", "-")] = m.group(2)
FLOOR = {"starlette": "1.3.1", "python-multipart": "0.0.31", "pillow": "13.0.0", "cryptography": "50.0.1",
         "pyjwt": "2.15.0", "python-dotenv": "1.2.2"}   # ‏D966: ‏PyJWT بدلَ ‏python-jose، و‏cryptography ≥50
low = {k: req.get(k) for k, v in FLOOR.items() if not req.get(k) or V(req[k]) < V(v)}


def accepts(spec: str, ver: str) -> bool:
    """قيدُ إصدارٍ بسيطٌ (‏>=0.46.0,<1.0.0) — بلا ‏packaging، فقد تخلو منها صورةُ الخادم"""
    ops = {">=": lambda a, b: a >= b, "<=": lambda a, b: a <= b, ">": lambda a, b: a > b, "<": lambda a, b: a < b,
           "==": lambda a, b: a == b, "!=": lambda a, b: a != b}
    for clause in filter(None, (c.strip() for c in spec.split(";")[0].split(","))):
        m = re.match(r"(>=|<=|==|!=|>|<)\s*([0-9][^\s]*)", clause)
        if not m or not ops[m.group(1)](V(ver), V(m.group(2))):
            return False
    return True


fa_ok, fa_detail = False, "fastapi غيرُ مثبَّت"
if req.get("fastapi") and req.get("starlette"):
    try:
        raw = next((r for r in (md.requires("fastapi") or []) if re.match(r"starlette\b", r, re.I) and "extra" not in r), "")
        spec = re.sub(r"^starlette\s*", "", raw, flags=re.I).strip("() ")
        fa_ok = bool(raw) and accepts(spec, req["starlette"])
        fa_detail = f"fastapi {md.version('fastapi')} يطلب starlette{spec or '?'}"
    except Exception as e:                                        # noqa: BLE001
        fa_detail = f"تعذّر: {type(e).__name__}"
check(not low and fa_ok and "aiohttp" not in req,
      "١ الإصداراتُ المثبَّتة تسدّ الثغراتِ المعروفة (‏starlette ≥1.3.1 · ‏multipart ≥0.0.31 · ‏Pillow ≥13 · ‏cryptography ≥50 · "
      "‏PyJWT ≥2.15 · ‏dotenv ≥1.2.2) — و‏fastapi يقبل ‏starlette المثبَّت — و‏aiohttp محذوف",
      f"دون الحدّ: {low or 'لا شيء'} · {fa_detail}")

# ٢ المثبَّتُ هنا
diff = {}
for p in ("fastapi", "starlette", "python-multipart", "pillow", "cryptography", "pyjwt", "python-dotenv"):
    try:
        have = md.version(p)
    except md.PackageNotFoundError:
        have = None
    if req.get(p) and have != req[p]:
        diff[p] = f"{have} ≠ {req[p]}"
check(not diff, "٢ المثبَّتُ في هذا المفسِّر هو المثبَّتُ في الملفّ — فما تقيسه اللجنةُ هو ما يُشحن", str(diff or "متطابق"))

# ٣ لا استيراد
pat = re.compile(r"^\s*(?:import|from)\s+" + "aio" + r"http\b", re.M)
files = [B / "main.py", *(B / "app").rglob("*.py"), *(ROOT / "scripts").rglob("*.py")]
hits = [str(p.relative_to(ROOT)) for p in files if pat.search(p.read_text(encoding="utf-8", errors="ignore"))]
check(not hits, "٣ لا وحدةَ في الخادم ولا في الحرّاس تستورد ‏aiohttp — حُذف لأنّه غيرُ مستعمَل", str(hits or "لا شيء"))

# ٧ طريقُ النشر (ساكن): الصورةُ لا تُبنى في دورة النشر، فالترقيةُ مهمّةٌ منفردة — تحفظ العاملةَ ثمّ تبني فوقها ثمّ تفحص ثمّ تبدّل،
# وترجع وحدها إن لم يصحّ الخادم، وتعيد تحميل nginx ليحلّ عنوانَ الحاوية الجديدة
sh = ROOT / "scripts/ops/backend_deps.sh"
ops = sh.read_text(encoding="utf-8") if sh.exists() else ""
wf = (ROOT / ".github/workflows/ops.yml").read_text(encoding="utf-8")
syn = bool(ops) and subprocess.run(["bash", "-n", str(sh)], capture_output=True).returncode == 0
pos = [ops.find(s) for s in ('docker tag "$CUR" "$PREV"', "docker build", '--entrypoint pip "$NEXT" check', "deps_d896.py", 'swap_to "$NEXT"')]
tail = ops[pos[-1]:] if pos[-1] >= 0 else ""
ok7 = {
    "بناءُ الجملة": syn,
    "حفظٌ ثمّ بناءٌ ثمّ فحصٌ ثمّ تبديل": all(p >= 0 for p in pos) and pos == sorted(pos),
    "الطبقةُ فوق العاملة": "printf 'FROM %s" in ops and '"$PREV" "$REMOVED"' in ops,
    "رجوعٌ تلقائيّ": 'swap_to "$PREV"' in tail and "health 120" in tail,
    "‏nginx يُعاد تحميلُه": "nginx -s reload" in ops,
    # ‏D897: دوكر الخادم بالبنّاء القديم (لا ‏buildx) — فخيارٌ من خياراته يُسقط البناءَ قبل أن يبدأ (قِيس: ‏unknown flag: --progress)
    "بلا خياراتِ ‏buildx": not re.search(r"docker build[^\n]*--(progress|platform|load|push|builder|cache-to|cache-from)\b", ops)
                         and "docker buildx" not in ops,
    "المهمّتان في ‏ops.yml": bool(re.search(r"^\s+- deps\s", wf, re.M)) and bool(re.search(r"^\s+- deps_rollback\s", wf, re.M))
                          and "bash scripts/ops/backend_deps.sh ;;" in wf and "bash scripts/ops/backend_deps.sh rollback ;;" in wf,
}
check(all(ok7.values()), "٧ طريقُ النشر: تُحفظ الصورةُ العاملة ثمّ تُبنى فوقها ثمّ تُفحص ثمّ تُبدَّل — ورجوعٌ تلقائيٌّ إن لم يصحّ الخادم",
      str({k: v for k, v in ok7.items() if not v} or "كاملة"))

# ٤–٦ حيّ
port, host = os.environ.get("SP_PG_PORT"), os.environ.get("SP_PG_HOST")
if not port:
    print("SKIP ٤–٦ السيناريو الحيّ على Postgres (عيّن SP_PG_PORT و SP_PG_HOST)")
else:
    dbn = "sp_d896lib"

    def sql(q, d="postgres"):
        return subprocess.run(["psql", "-h", host, "-p", port, "-U", "sp", "-d", d, "-qAt", "-c", q], capture_output=True, text=True)

    sql(f"DROP DATABASE IF EXISTS {dbn} WITH (FORCE)")
    sql(f"CREATE DATABASE {dbn}")
    work = Path(tempfile.mkdtemp())
    script = r'''
import asyncio, base64, io, json, os
import httpx
async def main():
    from app.core.database import init_db
    await init_db()
    from app.services import market_data as MD
    async def fake_price(sym, *a, **k):
        return {"price": 10.0, "change": 0, "change_pct": 0}
    MD.market_service.get_price = fake_price
    import asyncpg
    from app.api.v1.endpoints import library as L
    from app.services import library_service as lib
    R = {"bg": None}
    async def probe_bg(book_id):                  # بدلُ التجهيز: يعدّ اتّصالاتِ هذه القاعدة «في معاملةٍ خاملة» أثناءه
        c = await asyncpg.connect(host=os.environ["SP_PG_HOST"], port=int(os.environ["SP_PG_PORT"]), user="sp", database="postgres")
        try:
            R["bg"] = await c.fetchval("SELECT count(*) FROM pg_stat_activity WHERE datname = $1 AND state LIKE 'idle in transaction%'",
                                       os.environ["SP_DB"])
        finally:
            await c.close()
    L._process_book = probe_bg
    from main import app
    import fitz
    doc = fitz.open(); pg = doc.new_page(); pg.insert_text((72, 72), "D896"); pdf = doc.tobytes(); doc.close()
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://x", timeout=120) as c:
        tok = (await c.post("/api/v1/auth/login", json={"username": "d7m", "password": "pw-d896lib"})).json()["data"]["access_token"]
        H = {"Authorization": f"Bearer {tok}"}
        r = await c.post("/api/v1/library/upload", files={"file": ("d896.pdf", pdf, "application/pdf")},
                         data={"title": "d896", "author": ""}, headers=H)
        R["up"] = r.status_code
        bid = ((r.json() or {}).get("data") or {}).get("id") if r.status_code == 200 else None
        for _ in range(50):
            if R["bg"] is not None:
                break
            await asyncio.sleep(0.1)
        from PIL import Image
        buf = io.BytesIO(); Image.new("RGB", (1200, 800), (40, 90, 160)).save(buf, "PNG")
        R["w"] = min(1200, lib._COVER_WIDTH)
        R["img"] = bool(bid) and lib.save_cover_from_bytes(bid, buf.getvalue())
        j1 = lib.cover_path(bid).read_bytes() if bid and lib.cover_path(bid).exists() else b""
        R["img_ok"] = j1[:2] == b"\xff\xd8" and Image.open(io.BytesIO(j1)).width == R["w"]
        R["pdf"] = bool(bid) and lib.save_cover(bid)
        j2 = lib.cover_path(bid).read_bytes() if bid and lib.cover_path(bid).exists() else b""
        R["pdf_ok"] = j2[:2] == b"\xff\xd8" and j2 != j1
        me = lambda h: c.get("/api/v1/auth/me", headers=h)
        R["tok"] = (await me(H)).status_code
        h, p, s = tok.split(".")
        R["tampered"] = (await me({"Authorization": f"Bearer {h}.{p}.{s[:-2] + ('BB' if s[-2:] == 'AA' else 'AA')}"})).status_code
        none_h = base64.urlsafe_b64encode(json.dumps({"alg": "none", "typ": "JWT"}).encode()).rstrip(b"=").decode()
        R["none"] = (await me({"Authorization": f"Bearer {none_h}.{p}."})).status_code
    print("RESULT " + json.dumps(R, ensure_ascii=False, default=str))
asyncio.run(main())
'''
    env = dict(os.environ, DATABASE_URL=f"postgresql://sp@/{dbn}?host={host}&port={port}", APP_PASSWORD="pw-d896lib",
               JWT_SECRET="d896lib-test-secret-0123456789abcdef", PYTHONPATH=str(B), SCHEDULER_ENABLED="false",
               TELEGRAM_ENABLED="false", SP_STATE_DIR=str(work), LASTGOOD_PATH=str(work / "lg.json"),
               BACKUP_DIR=str(work / "backups"), LIBRARY_DIR=str(work / "library"), SP_DB=dbn)
    pr = subprocess.run([sys.executable, "-c", script], cwd=str(work), env=env, capture_output=True, text=True, timeout=900)
    sql(f"DROP DATABASE IF EXISTS {dbn} WITH (FORCE)")
    line = next((l for l in pr.stdout.splitlines() if l.startswith("RESULT ")), None)
    if not line:
        check(False, "٤ السيناريو الحيّ يعمل", (pr.stderr.strip().splitlines() or ["?"])[-1][:300])
    else:
        R = json.loads(line[7:])
        check(R["up"] == 200 and R["bg"] == 0,
              "٤ رفعُ كتابٍ يُطلق اتّصالةَ القاعدة قبل تجهيزه في الخلفية — لا «معاملةَ خاملة» طوالَ التجهيز",
              f"ردّ {R['up']} · اتّصالاتٌ في معاملةٍ خاملة أثناء التجهيز: {R['bg']}")
        check(bool(R["img"]) and R["img_ok"] and bool(R["pdf"]) and R["pdf_ok"],
              "٥ ‏Pillow: غلافٌ من صورةٍ مرفوعة ومن أوّل صفحة ‏PDF يُكتبان ‏JPEG بعرض البطاقة",
              f"صورة {R['img']}/{R['img_ok']} · ‏PDF {R['pdf']}/{R['pdf_ok']} · العرض {R['w']}")
        check(R["tok"] == 200 and R["tampered"] == 401 and R["none"] == 401,
              "٦ الرمز: صحيحٌ يفتح، ومعدَّلُ التوقيع وخوارزميّةُ ‏none يُرفضان", f"{R['tok']} · {R['tampered']} · {R['none']}")

print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)

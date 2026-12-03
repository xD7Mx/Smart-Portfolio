#!/usr/bin/env python3
"""حارسُ D894ب: إصلاحاتُ التدقيق الآمنة — الاستعادةُ لا تمسح بلا نسخة أمان، والوثائقُ لا تُعرض علناً، ومجرى الأسعار بسقف،
والترحيلُ الذي كان يفشل عند كلّ إقلاعٍ صار مشروطاً.

  ١ حيّ على Postgres: نسخةٌ (أ) ثمّ عمليّةٌ بعدها ثمّ استعادةُ (أ) — تُكتب قبلها نسخةُ أمانٍ فيها العمليّةُ اللاحقة،
    ويُذكر اسمُها في الردّ، وتعود البياناتُ إلى (أ). وملفٌّ تالفٌ (مجموعٌ لا يطابق) يُرفض ولا تُكتب له نسخةٌ ولا يتغيّر صفّ
  ٢ ردُّ الاستعادة والفورمات بلا نصّ الاستثناء الخام
  ٣ ‏/api/docs و‏/api/redoc و‏/api/openapi.json غيرُ معروضةٍ خارج وضع التطوير
  ٤ مجرى الأسعار: سقفٌ لكلّ عنوانٍ وللمجموع — والنقطةُ تردّ 429 عند بلوغه
  ٥ ترحيلُ ‏liquidity_plan.reserved_amount مشروطٌ بوجود العمود — لا يفشل عند كلّ إقلاع

    SP_PG_PORT=55432 SP_PG_HOST=/var/tmp/sppg python3 scripts/audit/safe_fixes_d894.py
"""
import asyncio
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


# ١ حيّ
port, host = os.environ.get("SP_PG_PORT"), os.environ.get("SP_PG_HOST")
if not port:
    print("SKIP ١ السيناريو الحيّ على Postgres (عيّن SP_PG_PORT و SP_PG_HOST)")
else:
    dbn = "sp_d894rst"

    def sql(q, d="postgres"):
        return subprocess.run(["psql", "-h", host, "-p", port, "-U", "sp", "-d", d, "-qAt", "-c", q], capture_output=True, text=True)

    sql(f"DROP DATABASE IF EXISTS {dbn} WITH (FORCE)")
    sql(f"CREATE DATABASE {dbn}")
    work = Path(tempfile.mkdtemp())
    script = r'''
import asyncio, json, httpx, os
from pathlib import Path
async def main():
    from app.core.database import init_db
    await init_db()
    from app.services import market_data as MD
    async def fake_price(sym, *a, **k):
        return {"price": 10.0, "change": 0, "change_pct": 0}
    MD.market_service.get_price = fake_price
    from main import app
    R = {}
    bdir = Path(os.environ["BACKUP_DIR"])
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://x", timeout=120) as c:
        own = (await c.post("/api/v1/auth/login", json={"username": "d7m", "password": "pw-d894rst"})).json()["data"]["access_token"]
        H = {"Authorization": f"Bearer {own}"}
        await c.post("/api/v1/cash/deposit", json={"amount": 10000, "date": "2026-01-02"}, headers=H)
        await c.post("/api/v1/companies", json={"symbol": "1120", "name_ar": "الراجحي"}, headers=H)
        cid = (await c.get("/api/v1/companies", headers=H)).json()["data"][0]["id"]
        buy = lambda q, d: c.post("/api/v1/transactions", json={"company_id": cid, "transaction_type": "BUY", "shares": q,
                                                                "price_per_share": 10, "transaction_date": d}, headers=H)
        await buy(100, "2026-02-01")
        dump_a = (await c.get("/api/v1/backups/download", headers=H)).content          # النسخة (أ): عمليّةٌ واحدة
        await buy(50, "2026-03-01")                                                    # بعدها: عمليّةٌ ثانية
        txn = lambda: c.get("/api/v1/transactions", headers=H)
        R["n_before"] = len((lambda d: d.get("items", d) if isinstance(d, dict) else d)((await txn()).json()["data"]))
        files0 = sorted(p.name for p in bdir.glob("smart-portfolio-backup-*.json")) if bdir.exists() else []
        # ملفٌّ تالف: مجموعٌ لا يطابق ⇒ يُرفض ولا تُكتب نسخة ولا يتغيّر صفّ
        bad = json.loads(dump_a); bad["checksum"] = "0" * 64
        r = await c.post("/api/v1/backups/restore", files={"file": ("bad.json", json.dumps(bad).encode(), "application/json")}, headers=H)
        R["bad"] = [r.status_code, (r.json().get("detail") or "")[:80]]
        files1 = sorted(p.name for p in bdir.glob("smart-portfolio-backup-*.json")) if bdir.exists() else []
        R["bad_no_new_backup"] = files1 == files0
        R["n_after_bad"] = len((lambda d: d.get("items", d) if isinstance(d, dict) else d)((await txn()).json()["data"]))
        # الاستعادةُ الصحيحة
        r = await c.post("/api/v1/backups/restore", files={"file": ("a.json", dump_a, "application/json")}, headers=H)
        R["ok"] = [r.status_code, r.json().get("message"), (r.json().get("data") or {}).get("safety_backup")]
        R["n_after"] = len((lambda d: d.get("items", d) if isinstance(d, dict) else d)((await txn()).json()["data"]))
        name = R["ok"][2]
        if name and (bdir / name).exists():
            saved = json.loads((bdir / name).read_text(encoding="utf-8"))
            R["safety_tx"] = len((saved.get("tables") or {}).get("transactions") or [])
        else:
            R["safety_tx"] = None
    print("RESULT " + json.dumps(R, ensure_ascii=False, default=str))
asyncio.run(main())
'''
    env = dict(os.environ, DATABASE_URL=f"postgresql://sp@/{dbn}?host={host}&port={port}", APP_PASSWORD="pw-d894rst",
               JWT_SECRET="d894rst-test", PYTHONPATH=str(B), SCHEDULER_ENABLED="false", TELEGRAM_ENABLED="false",
               SP_STATE_DIR=str(work), LASTGOOD_PATH=str(work / "lg.json"), BACKUP_DIR=str(work / "backups"))
    pr = subprocess.run([sys.executable, "-c", script], cwd=str(work), env=env, capture_output=True, text=True, timeout=900)
    sql(f"DROP DATABASE IF EXISTS {dbn} WITH (FORCE)")
    line = next((l for l in pr.stdout.splitlines() if l.startswith("RESULT ")), None)
    if not line:
        check(False, "١ السيناريو الحيّ يعمل", (pr.stderr.strip().splitlines() or ["?"])[-1][:300])
    else:
        R = json.loads(line[7:])
        check(R["bad"][0] == 400 and R["bad_no_new_backup"] and R["n_after_bad"] == R["n_before"] == 2,
              "١ ملفٌّ تالفٌ يُرفض (400) قبل أيّ شيء — لا نسخةَ تُكتب ولا يتغيّر صفّ", str(R["bad"]))
        check(R["ok"][0] == 200 and bool(R["ok"][2]) and R["safety_tx"] == 2 and R["n_after"] == 1,
              "١ الاستعادةُ تكتب قبلها نسخةَ أمانٍ فيها الحالةُ السابقة (عمليّتان) وتذكر اسمَها — ثمّ تعود البياناتُ إلى النسخة (عمليّةٌ واحدة)",
              f"ردّ {R['ok'][0]} · نسخةُ الأمان {R['ok'][2]} بعمليّاتٍ {R['safety_tx']} · بعد الاستعادة {R['n_after']}")

# ٢
bk = (B / "app/api/v1/endpoints/backup.py").read_text(encoding="utf-8")
check('detail=f"تعذّرت الاستعادة: {e}"' not in bk and 'detail=f"تعذّر الفورمات: {e}"' not in bk,
      "٢ ردُّ الاستعادة والفورمات بلا نصّ الاستثناء الخام — التفصيلُ في سجلّ الخادم")

# ٣ الوثائق
work3 = Path(tempfile.mkdtemp())
os.environ["LASTGOOD_PATH"] = str(work3 / "lg.json")
os.environ["SP_STATE_DIR"] = str(work3)
os.environ["JWT_SECRET"] = "d894-test"
os.environ.setdefault("DATABASE_URL", "postgresql://sp@/sp_d894x?host=/tmp&port=1")
os.environ.pop("DEBUG", None)
sys.path.insert(0, str(B))
import httpx  # noqa: E402
from main import app  # noqa: E402


async def docs():
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://x") as c:
        return [(await c.get(p)).status_code for p in ("/api/docs", "/api/redoc", "/api/openapi.json")]
codes = asyncio.run(docs())
check(app.docs_url is None and app.redoc_url is None and app.openapi_url is None and all(x in (401, 404) for x in codes),
      "٣ وثائقُ الواجهة البرمجيّة غيرُ معروضةٍ علناً خارج وضع التطوير", str(codes))

# ٤ مجرى الأسعار
from app.services import live_stream as LS  # noqa: E402
capped = all(hasattr(LS, a) for a in ("_per_ip", "MAX_PER_IP", "MAX_SUBS", "can_open"))
if capped:
    LS._per_ip.clear()
    for _ in range(LS.MAX_PER_IP):
        LS._per_ip["198.51.100.7"] = LS._per_ip.get("198.51.100.7", 0) + 1
    blocked_ip = not LS.can_open("198.51.100.7")
    other_ok = LS.can_open("198.51.100.8")


async def stream_code():
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app, client=("198.51.100.7", 5000)), base_url="http://x") as c:
        try:                                                   # بلا سقفٍ يبقى المجرى مفتوحاً — فمهلةٌ قصيرة
            return (await asyncio.wait_for(c.get("/api/v1/market/stream"), 6)).status_code
        except asyncio.TimeoutError:
            return "مفتوحٌ بلا ردّ"
if capped:
    code = asyncio.run(stream_code())
    LS._per_ip.clear()
    check(LS.MAX_PER_IP <= 10 and LS.MAX_SUBS <= 100 and blocked_ip and other_ok and code == 429,
          "٤ مجرى الأسعار بسقفٍ لكلّ عنوانٍ وللمجموع — والعنوانُ الذي بلغه يُردّ 429 وغيرُه يفتح",
          f"لكلّ عنوان {LS.MAX_PER_IP} · للمجموع {LS.MAX_SUBS} · ردّ {code}")
else:
    check(False, "٤ مجرى الأسعار بسقفٍ لكلّ عنوانٍ وللمجموع", "لا سقفَ في الشفرة")

# ٥ الترحيل
db = (B / "app/core/database.py").read_text(encoding="utf-8")
m = re.search(r"reserved_amount[^\n]*DROP NOT NULL", db)
ctx = db[max(0, m.start() - 400):m.end() + 40] if m else ""
check(bool(m) and "information_schema.columns" in ctx and "IF EXISTS" in ctx
      and '"ALTER TABLE liquidity_plan ALTER COLUMN reserved_amount DROP NOT NULL",' not in db,
      "٥ ترحيلُ reserved_amount مشروطٌ بوجود العمود — لا يفشل عند كلّ إقلاع")

print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)

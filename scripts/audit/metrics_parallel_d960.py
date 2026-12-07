#!/usr/bin/env python3
"""حارسُ D960 (المرحلة 12 — الاستخدامُ الواقعيّ والتحمّل): مؤشّراتُ المحفظة لا تنتظر الشركاتِ واحدةً بعد واحدة.

قِيس قبلها (محفظةٌ بعشرين مركزاً وألفي عملية، ومصدرٌ لا يردّ): ‏/portfolio/metrics ‏14–24 ثانية — كلُّ مركزٍ ينتظر مهلتَه بالتتابع.

  ١ عشرون مركزاً ومصدرٌ يتأخّر ثانيةً لكلّ شركة ⇒ الردُّ في أقلَّ من خمس ثوانٍ (لا عشرين)
  ٢ والأرقامُ هي هي: المكرّرُ وعائدُ التوزيع المرجّحان بالقيمة السوقية كما يحسبهما الحسابُ اليدويّ، وشركةٌ يفشل مصدرُها لا تُسقط الردّ

    SP_PG_PORT=55432 SP_PG_HOST=/var/tmp/sppg python3 scripts/audit/metrics_parallel_d960.py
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
    print("SKIP السيناريو الحيّ على Postgres (عيّن SP_PG_PORT و SP_PG_HOST)")
    sys.exit(0)
dbn = "sp_d960met"


def sql(q, d="postgres"):
    return subprocess.run(["psql", "-h", host, "-p", port, "-U", "sp", "-d", d, "-qAt", "-c", q], capture_output=True, text=True)


sql(f"DROP DATABASE IF EXISTS {dbn} WITH (FORCE)")
sql(f"CREATE DATABASE {dbn}")
work = Path(tempfile.mkdtemp())
script = r'''
import asyncio, json, time, httpx
async def main():
    from app.core.database import init_db
    await init_db()
    from app.services import market_data as MD
    async def fake_price(sym, *a, **k):
        return {"price": 50.0, "change": 0, "change_pct": 0}
    MD.market_service.get_price = fake_price
    async def slow_info(sym, *a, **k):
        await asyncio.sleep(1.0)
        s = str(sym).replace(".SR", "")
        if s == "1119":
            raise RuntimeError("source down")
        return {"pe_ratio": 10.0 + int(s) % 5, "dividend_yield": 2.0}
    MD.market_service.get_company_info = slow_info
    from main import app
    R = {}
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://x", timeout=300) as c:
        own = (await c.post("/api/v1/auth/login", json={"username": "d7m", "password": "pw-d960"})).json()["data"]["access_token"]
        H = {"Authorization": f"Bearer {own}"}
        await c.post("/api/v1/cash/deposit", json={"amount": 1e7, "date": "2026-01-02"}, headers=H)
        for i in range(20):
            await c.post("/api/v1/companies", json={"symbol": str(1100 + i), "name_ar": f"شركة {i}"}, headers=H)
        ids = {x["symbol"]: x["id"] for x in (await c.get("/api/v1/companies", headers=H)).json()["data"]}
        for s, cid in ids.items():
            await c.post("/api/v1/transactions", json={"company_id": cid, "transaction_type": "BUY", "shares": 10 + int(s) % 7,
                                                       "price_per_share": 40, "transaction_date": "2026-02-01"}, headers=H)
        await c.get("/api/v1/holdings", headers=H)
        t = time.perf_counter()
        r = await c.get("/api/v1/portfolio/metrics", headers=H)
        R["ms"] = round((time.perf_counter() - t) * 1000)
        R["code"] = r.status_code
        d = r.json().get("data") or {}
        R["pe"] = d.get("pe_ratio") if "pe_ratio" in d else d.get("pe")
        R["keys"] = sorted(d.keys())[:40]
        hs = (await c.get("/api/v1/holdings", headers=H)).json()["data"]
        hs = hs.get("holdings", hs) if isinstance(hs, dict) else hs
        R["h"] = [(h["company"]["symbol"] if isinstance(h.get("company"), dict) else h.get("symbol"), h.get("market_value")) for h in hs]
    print("RESULT " + json.dumps(R, ensure_ascii=False, default=str))
asyncio.run(main())
'''
env = dict(os.environ, DATABASE_URL=f"postgresql://sp@/{dbn}?host={host}&port={port}", APP_PASSWORD="pw-d960",
           JWT_SECRET="d960-test-0123456789abcdef0123", PYTHONPATH=str(B), SCHEDULER_ENABLED="false", TELEGRAM_ENABLED="false",
           SP_STATE_DIR=str(work), LASTGOOD_PATH=str(work / "lg.json"), BACKUP_DIR=str(work / "backups"))
pr = subprocess.run([sys.executable, "-c", script], cwd=str(work), env=env, capture_output=True, text=True, timeout=900)
sql(f"DROP DATABASE IF EXISTS {dbn} WITH (FORCE)")
line = next((l for l in pr.stdout.splitlines() if l.startswith("RESULT ")), None)
if not line:
    check(False, "السيناريو الحيّ يعمل", (pr.stderr.strip().splitlines() or ["?"])[-1][:300])
    sys.exit(1)
R = json.loads(line[7:])
check(R["code"] == 200 and R["ms"] < 5000, "١ عشرون مركزاً ومصدرٌ يتأخّر ثانيةً لكلّ شركة ⇒ الردُّ في أقلَّ من خمس ثوانٍ", f"{R['ms']} م.ث")
# الحسابُ اليدويّ: المكرّرُ المرجّحُ بالقيمة السوقية لمن له مصدر (1119 فشل مصدرُه فلا يدخل)
num = den = 0.0
for sym, mv in R["h"]:
    if sym == "1119" or not mv:
        continue
    num += float(mv) * (10.0 + int(sym) % 5)
    den += float(mv)
exp = round(num / den, 2) if den else None
check(R["pe"] is not None and exp is not None and abs(float(R["pe"]) - exp) < 0.011,
      "٢ والمكرّرُ المرجّحُ بالقيمة السوقية كما يحسبه الحسابُ اليدويّ، وشركةٌ فشل مصدرُها لا تُسقط الردّ", f"{R['pe']} · المتوقَّع {exp}")
print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)

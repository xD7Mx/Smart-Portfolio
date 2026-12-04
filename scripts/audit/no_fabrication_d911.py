#!/usr/bin/env python3
"""حارسُ D911 — التدقيق F-15 والخطُّ الأحمر «لا اختلاق: ما لا مصدرَ له يُقال عنه غيرُ متوفّر».

كان ‏/portfolio/summary يبتلع تعذّرَ حساب المحصول والحوض فيعرض أصفاراً: الحوضُ 0.0 وحصيلةُ التصفية وربحُها والمنحةُ والمدفوعُ 0.0 —
أرقامٌ لا مصدرَ لها تُقرأ كأنها حقيقة.

  ١ الحالُ السليمة: الأرقامُ كما هي (بيعٌ رابح ⇒ ربحُ التصفية وحصيلتُها، والحوضُ رقم)
  ٢ تعذّرُ حساب المحصول ⇒ حقولُه كلُّها ‏None لا 0.0 — وتعذّرُ الحوض ⇒ ‏None — وسائرُ الملخّص يبقى (القيمةُ السوقية والتكلفة)
  ٣ الواجهة: خاناتُ التصفية والتوزيعات والمنحة تعرض شرطةً لما وصل ‏null — لا «?? 0»

    SP_PG_PORT=55432 SP_PG_HOST=/var/tmp/sppg python3 scripts/audit/no_fabrication_d911.py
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


# ٣ الواجهة (بلا قاعدة)
pp = (ROOT / "frontend/src/pages/PortfolioPage.tsx").read_text(encoding="utf-8")
check('val: s?.sale_gains != null ? fmt(s.sale_gains) : null' in pp and 'val: s?.bonus_market_value != null ? fmt(s.bonus_market_value) : null' in pp
      and 's.sale_gains ?? 0' not in pp and 's.bonus_market_value ?? 0' not in pp,
      "٣ الواجهة: خاناتُ التصفية والتوزيعات والمنحة تعرض شرطةً لما وصل ‏null — لا صفراً مختلَقاً")

port, host = os.environ.get("SP_PG_PORT"), os.environ.get("SP_PG_HOST")
if not port:
    print("SKIP ١–٢ السيناريو الحيّ على Postgres (عيّن SP_PG_PORT و SP_PG_HOST)")
    print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
    sys.exit(fail)
dbn = "sp_d911nf"


def sql(q, d="postgres"):
    return subprocess.run(["psql", "-h", host, "-p", port, "-U", "sp", "-d", d, "-qAt", "-c", q], capture_output=True, text=True)


sql(f"DROP DATABASE IF EXISTS {dbn} WITH (FORCE)")
sql(f"CREATE DATABASE {dbn}")
work = Path(tempfile.mkdtemp())
script = r'''
import asyncio, json, httpx
async def main():
    from app.core.database import init_db
    await init_db()
    from app.services import market_data as MD
    async def fake_price(sym, *a, **k):
        return {"price": 95.0, "change": 0, "change_pct": 0} if str(sym).replace(".SR", "") == "1120" else None
    MD.market_service.get_price = fake_price
    from main import app
    from app.services import portfolio_return as PR
    R = {}
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://x", timeout=120) as c:
        own = (await c.post("/api/v1/auth/login", json={"username": "d7m", "password": "pw-d911nf"})).json()["data"]["access_token"]
        H = {"Authorization": f"Bearer {own}"}
        await c.post("/api/v1/cash/deposit", json={"amount": 50000, "date": "2026-01-02"}, headers=H)
        await c.post("/api/v1/companies", json={"symbol": "1120", "name_ar": "الراجحي"}, headers=H)
        cid = (await c.get("/api/v1/companies", headers=H)).json()["data"][0]["id"]
        for t, q, p, d in (("BUY", 100, 80, "2026-02-01"), ("SELL", 40, 100, "2026-03-01")):
            await c.post("/api/v1/transactions", json={"company_id": cid, "transaction_type": t, "shares": q, "price_per_share": p,
                                                       "transaction_date": d}, headers=H)
        keys = ("realized_gains", "sale_proceeds", "bonus_value", "realized_profit", "sale_gains", "bonus_market_value", "realized_income",
                "harvest_total", "paid_in_capital", "reinvestment_pool", "market_value", "total_cost")
        s = (await c.get("/api/v1/portfolio/summary", headers=H)).json()["data"]
        R["ok"] = {k: s.get(k) for k in keys}
        async def boom(*a, **k):
            raise RuntimeError("d911 probe")
        o = (PR.compute_production, PR.compute_reinvestment_pool)
        PR.compute_production, PR.compute_reinvestment_pool = boom, boom
        try:
            r = await c.get("/api/v1/portfolio/summary", headers=H)
            R["status"] = r.status_code
            s2 = r.json()["data"]
            R["bad"] = {k: s2.get(k) for k in keys}
        finally:
            PR.compute_production, PR.compute_reinvestment_pool = o
    print("RESULT " + json.dumps(R, ensure_ascii=False, default=str))
asyncio.run(main())
'''
env = dict(os.environ, DATABASE_URL=f"postgresql://sp@/{dbn}?host={host}&port={port}", APP_PASSWORD="pw-d911nf",
           JWT_SECRET="d911nf-test", PYTHONPATH=str(B), SCHEDULER_ENABLED="false", TELEGRAM_ENABLED="false",
           SP_STATE_DIR=str(work), LASTGOOD_PATH=str(work / "lg.json"), BACKUP_DIR=str(work / "backups"))
pr = subprocess.run([sys.executable, "-c", script], cwd=str(work), env=env, capture_output=True, text=True, timeout=900)
sql(f"DROP DATABASE IF EXISTS {dbn} WITH (FORCE)")
line = next((l for l in pr.stdout.splitlines() if l.startswith("RESULT ")), None)
if not line:
    check(False, "السيناريو الحيّ يعمل", (pr.stderr.strip().splitlines() or ["?"])[-1][:300])
    sys.exit(1)
R = json.loads(line[7:])
ok, bad = R["ok"], R["bad"]
near = lambda a, b, e=0.006: a is not None and abs(float(a) - b) <= e   # noqa: E731
check(near(ok["sale_gains"], 800) and near(ok["sale_proceeds"], 4000) and isinstance(ok["reinvestment_pool"], (int, float))
      and isinstance(ok["paid_in_capital"], (int, float)) and near(ok["market_value"], 5700),
      "١ الحالُ السليمة: ربحُ التصفية 800 = 40 × (100 − 80) وحصيلتُها 4,000، والحوضُ رقم، والقيمةُ السوقية 5,700", json.dumps(ok, ensure_ascii=False))
prod_keys = ("realized_gains", "sale_proceeds", "bonus_value", "realized_profit", "sale_gains", "bonus_market_value", "realized_income",
             "harvest_total", "paid_in_capital")
check(R["status"] == 200 and all(bad[k] is None for k in prod_keys) and bad["reinvestment_pool"] is None
      and near(bad["market_value"], 5700) and near(bad["total_cost"], 4800),
      "٢ تعذّرُ الحساب ⇒ حقولُ المحصول والحوضُ ‏None («غيرُ متوفّر») لا 0.0 — وسائرُ الملخّص يبقى",
      json.dumps({k: bad[k] for k in ("sale_gains", "reinvestment_pool", "paid_in_capital", "market_value")}, ensure_ascii=False))
print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)

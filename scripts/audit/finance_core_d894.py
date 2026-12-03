#!/usr/bin/env python3
"""حارسُ D894أ: حساباتُ المحفظة الأساسيّة مطابِقةٌ لحسابٍ يدويٍّ مستقلّ — من الواجهة البرمجيّة الحقيقيّة إلى الرقم.

أُنشئ في تدقيق الجاهزية (2026-12-03): اختباراتُ الخادم القديمة (‏backend/tests) لا تعمل منذ صار الشراءُ بلا سيولةٍ مرفوضاً،
واللجنةُ لا تشغّلها — فلم يكن في البوّابة دليلٌ واحدٌ يُدخل عمليّاتٍ ويقارن الأرقام النهائيّة بحسابٍ مستقلّ.

السيناريو (أسعارٌ مثبّتة: الراجحي 95، أرامكو 30):
  إيداع 100,000 · شراء الراجحي 100×80 · أرامكو 200×27 · الراجحي 50×90 · بيع الراجحي 60×100 · توزيع أرامكو 1.0×200 · سحب 5,000
المتوقَّع يدوياً:
  النقد 83,300 · الراجحي 90 سهماً بتكلفة 7,500 (متوسّط 83.3333) · أرامكو 200 بتكلفة 5,400 · القيمة السوقيّة 14,550
  ربحُ البيع المحقَّق 1,000 · الثروة 97,850 · صافي المساهمات 95,000 · صافي الربح 2,850 · عائدُ المحفظة 22.09٪ (2,850 ÷ 12,900)
  المحصول 6,200 ÷ المدفوع 17,900 = 34.64٪
  وحذفُ البيع يعيد الراجحي 150 سهماً بتكلفة 12,500 والنقدَ 77,300 — والعمليّاتُ المرفوضة (بيعٌ فوق المملوك، كميةٌ سالبة،
  سعرٌ صفر، شراءٌ بلا سيولة) لا يُحفظ منها شيء.

    SP_PG_PORT=55432 SP_PG_HOST=/var/tmp/sppg python3 scripts/audit/finance_core_d894.py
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
dbn = "sp_d894fin"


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
    PRICES = {"1120": 95.0, "2222": 30.0}
    async def fake_price(sym, *a, **k):
        p = PRICES.get(str(sym).replace(".SR", ""))
        return {"price": p, "change": 0, "change_pct": 0} if p else None
    MD.market_service.get_price = fake_price
    from main import app
    R = {}
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://x", timeout=120) as c:
        own = (await c.post("/api/v1/auth/login", json={"username": "d7m", "password": "pw-d894fin"})).json()["data"]["access_token"]
        H = {"Authorization": f"Bearer {own}"}
        async def post(path, body):
            r = await c.post(path, json=body, headers=H)
            return r.status_code
        R["deposit"] = await post("/api/v1/cash/deposit", {"amount": 100000, "date": "2026-01-02"})
        for sym, nm in (("1120", "الراجحي"), ("2222", "أرامكو")):
            await post("/api/v1/companies", {"symbol": sym, "name_ar": nm})
        ids = {x["symbol"]: x["id"] for x in (await c.get("/api/v1/companies", headers=H)).json()["data"]}
        tx = lambda cid, t, q, p, d: post("/api/v1/transactions", {"company_id": cid, "transaction_type": t, "shares": q,
                                                                    "price_per_share": p, "transaction_date": d})
        R["ok"] = [await tx(ids["1120"], "BUY", 100, 80, "2026-02-01"), await tx(ids["2222"], "BUY", 200, 27, "2026-02-02"),
                   await tx(ids["1120"], "BUY", 50, 90, "2026-03-01"), await tx(ids["1120"], "SELL", 60, 100, "2026-04-01"),
                   await post("/api/v1/dividends", {"company_id": ids["2222"], "dividend_per_share": 1.0, "shares_at_time": 200,
                                                     "payment_date": "2026-05-01T00:00:00"}),
                   await post("/api/v1/cash/withdraw", {"amount": 5000, "date": "2026-06-01"})]
        R["bad"] = [await tx(ids["2222"], "SELL", 500, 30, "2026-06-02"), await tx(ids["2222"], "BUY", -5, 30, "2026-06-02"),
                    await tx(ids["2222"], "BUY", 5, 0, "2026-06-02"), await tx(ids["2222"], "BUY", 100000, 30, "2026-06-02")]
        s = (await c.get("/api/v1/portfolio/summary", headers=H)).json()["data"]
        R["s"] = {k: s.get(k) for k in ("net_profit", "capital_growth_pct", "np_wealth", "np_contributed", "np_cost_basis",
                                         "total_return_pct", "market_value", "total_invested")}
        def hold():
            return c.get("/api/v1/holdings", headers=H)
        hs = (await hold()).json()["data"]
        hs = hs.get("holdings", hs) if isinstance(hs, dict) else hs
        sym = lambda h: h["company"]["symbol"] if isinstance(h.get("company"), dict) else h.get("symbol")
        R["h"] = {sym(h): [h.get("quantity"), h.get("invested_amount"), h.get("average_cost"), h.get("market_value")] for h in hs}
        R["cash"] = (await c.get("/api/v1/cash", headers=H)).json()["data"].get("available_cash")
        txs = (await c.get("/api/v1/transactions", headers=H)).json()["data"]
        txs = txs.get("items", txs) if isinstance(txs, dict) else txs
        R["n_tx"] = len(txs)
        sell = [t for t in txs if str(t.get("type") or "").upper().endswith("SELL")]
        R["gain"] = sell[0].get("realized_gain") if sell else None
        if sell:
            R["del"] = (await c.delete(f"/api/v1/transactions/{sell[0]['id']}", headers=H)).status_code
            hs2 = (await hold()).json()["data"]
            hs2 = hs2.get("holdings", hs2) if isinstance(hs2, dict) else hs2
            R["h2"] = {sym(h): [h.get("quantity"), h.get("invested_amount")] for h in hs2}
            R["cash2"] = (await c.get("/api/v1/cash", headers=H)).json()["data"].get("available_cash")
    print("RESULT " + json.dumps(R, ensure_ascii=False, default=str))
asyncio.run(main())
'''
env = dict(os.environ, DATABASE_URL=f"postgresql://sp@/{dbn}?host={host}&port={port}", APP_PASSWORD="pw-d894fin",
           JWT_SECRET="d894fin-test", PYTHONPATH=str(B), SCHEDULER_ENABLED="false", TELEGRAM_ENABLED="false",
           SP_STATE_DIR=str(work), LASTGOOD_PATH=str(work / "lg.json"), BACKUP_DIR=str(work / "backups"))
pr = subprocess.run([sys.executable, "-c", script], cwd=str(work), env=env, capture_output=True, text=True, timeout=900)
sql(f"DROP DATABASE IF EXISTS {dbn} WITH (FORCE)")
line = next((l for l in pr.stdout.splitlines() if l.startswith("RESULT ")), None)
if not line:
    check(False, "السيناريو الحيّ يعمل", (pr.stderr.strip().splitlines() or ["?"])[-1][:300])
    sys.exit(1)
R = json.loads(line[7:])
near = lambda a, b, e=0.006: a is not None and abs(float(a) - b) <= e
s, h = R["s"], R["h"]
check(R["deposit"] == 200 and R["ok"] == [200] * 6, "١ الإيداعُ والعمليّاتُ الستّ تُقبل", f"{R['deposit']} · {R['ok']}")
check(R["bad"] == [422] * 4 and R["n_tx"] == 4,
      "٢ بيعٌ فوق المملوك وكميةٌ سالبة وسعرٌ صفر وشراءٌ بلا سيولة — تُرفض كلُّها (422) ولا يُحفظ منها شيء",
      f"{R['bad']} · عمليّاتٌ محفوظة {R['n_tx']}")
check(near(R["cash"], 83300), "٣ النقد 83,300 (100,000 − 8,000 − 5,400 − 4,500 + 6,000 + 200 − 5,000)", str(R["cash"]))
r1, r2 = h.get("1120") or [None] * 4, h.get("2222") or [None] * 4
check(near(r1[0], 90) and near(r1[1], 7500) and near(r1[2], 83.333333, 1e-4) and near(r1[3], 8550)
      and near(r2[0], 200) and near(r2[1], 5400) and near(r2[2], 27) and near(r2[3], 6000),
      "٤ المراكز: الراجحي 90 بتكلفة 7,500 (متوسّط 83.3333) وقيمة 8,550 · أرامكو 200 بتكلفة 5,400 وقيمة 6,000", str(h))
check(near(R["gain"], 1000), "٥ ربحُ البيع المحقَّق 1,000 = 60 × (100 − 83.3333) — بمتوسّط التكلفة", str(R["gain"]))
check(near(s["market_value"], 14550) and near(s["np_wealth"], 97850) and near(s["np_contributed"], 95000)
      and near(s["net_profit"], 2850) and near(s["np_cost_basis"], 12900),
      "٦ القيمة 14,550 · الثروة 97,850 · صافي المساهمات 95,000 · صافي الربح 2,850 · تكلفة المراكز 12,900", str(s))
check(near(s["capital_growth_pct"], 22.09, 0.001), "٧ عائدُ المحفظة 22.09٪ = صافي الربح ÷ تكلفة المراكز (‏CLAUDE.md)",
      str(s["capital_growth_pct"]))
check(near(s["total_return_pct"], 34.64, 0.001), "٨ المحصولُ على المدفوع 34.64٪ = (6,000 + 200) ÷ 17,900", str(s["total_return_pct"]))
h2 = R.get("h2") or {}
check(R.get("del") == 200 and near((h2.get("1120") or [0])[0], 150) and near((h2.get("1120") or [0, 0])[1], 12500)
      and near(R.get("cash2"), 77300),
      "٩ حذفُ البيع يعيد الراجحي 150 سهماً بتكلفة 12,500 والنقدَ 77,300", f"{R.get('del')} · {h2} · {R.get('cash2')}")
print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)

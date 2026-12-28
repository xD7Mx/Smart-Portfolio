#!/usr/bin/env python3
"""حارسُ D1191 (المالك 2026-12-27): «وأضف في بطاقة إدارة السيولة السعرَ الحاليّ والسعرَ العادل».

السعرُ العادلُ رقمُ قسم السوق وصفحة الشركة نفسُه (صفُّ فرز السوق المخزون) — لا حسابَ ثانٍ له باسمٍ واحد (‏D232)،
وما لا قيمةَ عادلةَ له يخرج ‎None‎ فتقول الشاشةُ «غير متوفّر» — لا صفراً يُقرأ «لا قيمة له». والإضافةُ عرضٌ لا حساب:
نصيبُ كلّ شركةٍ وأسهمُها لا يتغيّران بوجودها أو غيابها. والشاشةُ نفسُها يقيسها identity_d1190.mjs (البند ٧).

    SP_PG_PORT=55432 SP_PG_HOST=/var/tmp/sppg python3 scripts/audit/fair_value_d1191.py
"""
import json
import os
import pathlib
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
fail = 0


def check(ok, label, det=""):
    global fail
    fail = fail or int(not ok)
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {det}" if det else ""))


A = (ROOT / "backend/app/api/v1/endpoints/allocation.py").read_text(encoding="utf-8")
L = (ROOT / "frontend/src/components/portfolio/LiquidityTab.tsx").read_text(encoding="utf-8")
check('"fair_value": fair_by_symbol.get(' in A and "get_cached_screener" in A and "compute_fair" not in A,
      "١ السعرُ العادلُ يُقرأ من صفّ السوق نفسِه — لا حسابَ ثانٍ له في التوزيع")
check('"average_cost": _cost_of(h)' in A and "liq-cost" in L and "r.average_cost" in L, "٢ب ومتوسّطُ التكلفة رقمُ بطاقة الحيازة نفسُه (D1206)")
check("السعر الحالي" in L and "السعر العادل" in L and "غير متوفّر" in L and "r.fair_value" in L,
      "٢ والبطاقةُ تعرض الاثنين، والغائبُ «غير متوفّر»")

port, host = os.environ.get("SP_PG_PORT"), os.environ.get("SP_PG_HOST")
if not port:
    print("SKIP ٣ السيناريو الحيّ على Postgres (عيّن SP_PG_PORT و SP_PG_HOST)")
else:
    db, tmp = "sp_d1191", tempfile.mkdtemp()
    for q in (f"DROP DATABASE IF EXISTS {db}", f"CREATE DATABASE {db}"):
        subprocess.run(["psql", "-h", host, "-p", port, "-U", "sp", "-d", "postgres", "-qc", q], capture_output=True)
    script = r'''
import asyncio, json
async def main():
    from app.core.database import init_db, AsyncSessionLocal
    await init_db()
    from app.api.v1.endpoints import transactions as T, cash as C, companies as K, allocation as AL
    from app.services import market_screener as MS
    async def S(fn, *a):
        async with AsyncSessionLocal() as d:
            r = await fn(*a, db=d)
            return json.loads(r.body) if hasattr(r, "body") else r
    await S(C.deposit_cash, C.CashDeposit(amount=20000))
    for sym, name in (("1120", "الراجحي"), ("2222", "أرامكو"), ("7010", "الاتصالات")):
        await S(K.add_company, K.CompanyCreate(symbol=sym, name_ar=name))
    for cid in (1, 2, 3):
        await S(T.add_transaction, T.TransactionCreate(company_id=cid, transaction_type="BUY", shares=100, price_per_share=50, transaction_date="2026-09-01"))
    await S(AL.set_targets, AL.TargetsUpdate(items=[AL.TargetItem(company_id=1, target_weight=50), AL.TargetItem(company_id=2, target_weight=30), AL.TargetItem(company_id=3, target_weight=20)]))
    async def read(rows):
        MS.get_cached_screener = lambda: rows
        return (await S(AL.get_allocation))["data"]["items"]
    ROWS = [{"symbol": "1120", "fair_value": 104.2, "dividend_yield": 4.1, "stmt_asof": "2026-09-30", "stmt_age_days": 88, "fair_value_conf": "منخفضة", "fair_value_asof": "2026-12-26"}, {"symbol": "2222", "fair_value": None}, {"symbol": "7010", "fair_value": 0}]
    a, b, c = await read(ROWS), await read(None), await read([])
    old = await read([{"symbol": "1120", "fair_value": 9.0, "stmt_asof": "2019-06-30", "stmt_age_days": 2737, "fair_value_conf": "غير معروفة"}, {"symbol": "2222", "fair_value": 20.0, "fair_value_asof": "2026-12-26"}])
    slim = lambda items: [{k: v for k, v in x.items() if k not in ("fair_value", "dividend_yield", "fair_basis")} for x in items]
    from app.api.v1.endpoints import holdings as H
    held = await S(H.list_holdings) if hasattr(H, "list_holdings") else await S(H.get_holdings)
    held = {str(x["company"]["symbol"]): x["average_cost"] for x in (held["data"] if isinstance(held["data"], list) else held["data"]["items"])}
    print("RESULT " + json.dumps({"cost": {x["symbol"]: x["average_cost"] for x in a}, "held": held, "fair": {x["symbol"]: x["fair_value"] for x in a}, "gone": [x["fair_value"] for x in b + c], "same": slim(a) == slim(b) == slim(c), "n": len(a), "basis": [x["fair_basis"] for x in a], "old": [x["fair_basis"] for x in old], "none": [x["fair_basis"] for x in b + c]}))
asyncio.run(main())
'''
    env = dict(os.environ, DATABASE_URL=f"postgresql://sp@/{db}?host={host}&port={port}",
               LASTGOOD_PATH=f"{tmp}/lg.json", SP_STATE_DIR=tmp, SP_STATUS_LOG=f"{tmp}/s.log")
    pr = subprocess.run([sys.executable, "-c", script], cwd=str(ROOT / "backend"), env=env, capture_output=True, text=True, timeout=200)
    line = next((x for x in pr.stdout.splitlines() if x.startswith("RESULT ")), None)
    if not line:
        check(False, "٣ السيناريو الحيّ يعمل", (pr.stderr.strip().splitlines() or ["?"])[-1][:300])
    else:
        R = json.loads(line[7:])
        check(R["fair"] == {"1120": 104.2, "2222": None, "7010": None}, "٣ الرقمُ رقمُ السوق، والغائبُ والصفرُ «لا قيمة» لا رقم", json.dumps(R["fair"]))
        check(len(R["cost"]) == 3 and all(abs(v - R["held"][k]) < 0.005 for k, v in R["cost"].items()), "٣ب ومتوسّطُ التكلفة في البطاقة هو ما تعرضه الحيازات", json.dumps([R["cost"], R["held"]]))
        check(R["gone"] == [None] * 6, "٤ وغيابُ جدول السوق كلِّه لا يكسر البطاقة ولا يختلق رقماً", str(R["gone"]))
        check(R["basis"] == [{"asof": "2026-09-30", "conf": "منخفضة", "old": False}, None, None] and R["none"] == [None] * 6,
              "٦ وتاريخُه تاريخُ القوائم لا يومُ الجلب، ومعه ثقتُه — ولا شيءَ منهما بلا قيمةٍ عادلة (D1202)", json.dumps(R["basis"], ensure_ascii=False))
        check(R["old"][0] == {"asof": "2019-06-30", "conf": None, "old": True} and R["old"][1] == {"asof": None, "conf": None, "old": False},
              "٧ والقوائمُ الأقدمُ من تسعة أشهرٍ موسومة، وما لا تاريخَ له بلا تاريخٍ مختلَق", json.dumps(R["old"][:2], ensure_ascii=False))
        check(R["same"] and R["n"] == 3, "٥ ونصيبُ كلّ شركةٍ وأسهمُها لا يتغيّران بوجود السعر العادل — عرضٌ لا حساب")
    subprocess.run(["psql", "-h", host, "-p", port, "-U", "sp", "-d", "postgres", "-qc", f"DROP DATABASE IF EXISTS {db}"], capture_output=True)
print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)

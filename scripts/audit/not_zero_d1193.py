#!/usr/bin/env python3
"""حارسُ D1192 وD1193: ما لم يُحسب بعدُ «غير متوفّر» لا صفر.

‏D1193: عمودُ درجة الشركة يبدأ بالصفر (default=0)، فالشركةُ التي أُضيفت ولم تصل قوائمُها كانت تُقرأ «درجة سلامة مالية
منخفضة (0/100)»: تنبيهٌ عالٍ بلا مصدر، ووصفٌ «تحتاج مراجعة بدرجة 0»، وتقييمُ المحفظة ينزل بوزنها. فصار الصفرُ المخزونُ
«لم تُحسب» في كلّ قارئ. ‏D1192: بطاقةُ الثروة كانت تعرض أثناء التحميل القيمةَ «0» والإجماليَّ نقداً وحده.

    SP_PG_PORT=55432 SP_PG_HOST=/var/tmp/sppg python3 scripts/audit/not_zero_d1193.py
"""
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
fail = 0


def check(ok, label, det=""):
    global fail
    fail = fail or int(not ok)
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {det}" if det else ""))


G = (ROOT / "backend/app/services/governance.py").read_text(encoding="utf-8")
W = (ROOT / "frontend/src/widgets/Widgets.tsx").read_text(encoding="utf-8")
raw = [f"{p.name}:{n}" for p in sorted((ROOT / "backend/app").rglob("*.py")) for n, x in enumerate(p.read_text(encoding="utf-8").splitlines(), 1)
       if re.search(r"float\((?:h\.company|c)\.finance_score(?: or 0)?\)(?! if (?:h\.company|c)\.finance_score else None)", x)]
check(not raw and "def stored_score" in G, "١ لا قارئَ للدرجة المخزونة يأخذ صفرَها رقماً", " · ".join(raw))
w = W[W.index("export function WealthW("):W.index("/* ── Portfolio Health")]
check('hasS && hasC ? fmt(mv + cash) : "—"' in w and 'hasS ? fmt(mv) : "—"' in w and 'hasC ? fmt(cash) : "—"' in w and 'hasS ? fmt(inv) : "—"' in w,
      "٢ وبطاقةُ الثروة «—» حتى يصل طرفاها — لا «0» ولا إجماليٌّ ناقص")

port, host = os.environ.get("SP_PG_PORT"), os.environ.get("SP_PG_HOST")
if not port:
    print("SKIP ٣–٦ السيناريو الحيّ على Postgres (عيّن SP_PG_PORT و SP_PG_HOST)")
else:
    db, tmp = "sp_d1193", tempfile.mkdtemp()
    for q in (f"DROP DATABASE IF EXISTS {db}", f"CREATE DATABASE {db}"):
        subprocess.run(["psql", "-h", host, "-p", port, "-U", "sp", "-d", "postgres", "-qc", q], capture_output=True)
    script = r'''
import asyncio, json
async def main():
    from app.core.database import init_db, AsyncSessionLocal
    await init_db()
    from sqlalchemy import text
    from app.api.v1.endpoints import transactions as T, companies as K, cash as C, holdings as H, portfolio as P
    from app.services import governance as GV, governance_engine as GE, ai_content as AI
    async def none(*a, **k): return None
    GE.evaluate_company = none; AI.governance_narrative = none      # المزوّدُ غائب: يبقى المخزونُ وحده
    async def S(fn, *a):
        async with AsyncSessionLocal() as d:
            r = await fn(*a, db=d)
            return json.loads(r.body) if hasattr(r, "body") else r
    await S(C.deposit_cash, C.CashDeposit(amount=20000))
    for sym, name in (("1120", "الراجحي"), ("2222", "أرامكو")):
        await S(K.add_company, K.CompanyCreate(symbol=sym, name_ar=name))
    for cid in (1, 2):
        await S(T.add_transaction, T.TransactionCreate(company_id=cid, transaction_type="BUY", shares=100, price_per_share=50, transaction_date="2026-09-01"))
    async def put(a, b):
        async with AsyncSessionLocal() as d:
            await d.execute(text("update companies set finance_score = case symbol when '1120' then cast(:a as numeric) else cast(:b as numeric) end"), {"a": a, "b": b}); await d.commit()
    async def read():
        async with AsyncSessionLocal() as d:
            g = await GV.get_portfolio_governance(d)
        return {"score": g["overall_score"], "rows": {r["symbol"].replace(".SR", ""): r["finance_score"] for r in g["holdings"]},
                "want": round(sum((r["finance_score"] or 0) * r["market_value"] for r in g["holdings"]) / sum(r["market_value"] for r in g["holdings"])),
                "alerts": [x["message"] for x in g["attention"] if "درجة" in x["message"]], "text": g["overall_narrative"]}
    out = {}
    await put(0, 0); out["none"] = await read()
    await put(82, 0); out["one"] = await read()
    await put(82, 30); out["both"] = await read()
    out["health"] = (await S(P.get_portfolio_health))["data"]["health_score"]
    print("RESULT " + json.dumps(out, ensure_ascii=False))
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
        check(R["none"]["score"] is None and not R["none"]["alerts"] and "0/100" not in R["none"]["text"],
              "٣ لا درجةَ محسوبةً: لا تقييمَ ولا تنبيهَ ولا «0/100»", json.dumps(R["none"], ensure_ascii=False)[:260])
        check(R["one"]["score"] == 82 and R["one"]["rows"]["2222"] is None and not R["one"]["alerts"],
              "٤ وشركةٌ لم تُحسب لا تُنزل تقييمَ المحفظة ولا يُنبَّه منها", json.dumps(R["one"], ensure_ascii=False)[:260])
        check(R["both"]["score"] == R["both"]["want"] and 30 < R["both"]["score"] < 82 and len(R["both"]["alerts"]) == 1 and "30/100" in R["both"]["alerts"][0],
              "٥ والدرجةُ المنخفضةُ المحسوبةُ يبقى تنبيهُها، والتقييمُ متوسّطٌ موزونٌ بالقيمة كما كان", json.dumps(R["both"], ensure_ascii=False)[:260])
    subprocess.run(["psql", "-h", host, "-p", port, "-U", "sp", "-d", "postgres", "-qc", f"DROP DATABASE IF EXISTS {db}"], capture_output=True)
print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)

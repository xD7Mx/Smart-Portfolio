#!/usr/bin/env python3
"""حارسُ D958 (‏F-14 · ‏F-53) — لا عمليةَ تُسجَّل مرّتين بإعادة الحفظ، ولا تحريرَ يكتب فوق أحدثَ منه — من الواجهة البرمجيّة الحقيقيّة.

قِيس قبلها: ‏POST /transactions بلا مفتاح ⇒ ردٌّ ضاع وإعادةُ المالك للحفظ تُسجّل عمليتين؛ و‏PATCH بلا بصمة ⇒ تحريرٌ من نموذجٍ قديم
(جهازٌ آخر حرّر العملية بعد فتحه) يكتب فوقها صامتاً.

  ١ المفتاحُ نفسُه مرّتين ⇒ عمليةٌ واحدة، والثاني يعيد ردَّ الأوّل (‏replayed) — والنقدُ خُصم مرّةً واحدة
  ٢ طلبان متزامنان بالمفتاح نفسِه ⇒ عمليةٌ واحدة
  ٣ المفتاحُ نفسُه بحمولةٍ أخرى ⇒ ‎409‎ ولا يُحفظ شيء · ومفتاحٌ آخر ⇒ عمليةٌ جديدة · وبلا مفتاح ⇒ كما كان
  ٤ فشلٌ (بيعٌ فوق المملوك) لا يُحفظ مفتاحُه ⇒ تصحيحُه بالمفتاح نفسِه يُقبل
  ٥ التحرير: بالبصمة الحاضرة يُقبل، وبالبصمة القديمة (تغيّرت من جهازٍ آخر) ‎409‎ ولا تتغيّر العملية، وبلا بصمةٍ كما كان
  ٦ الواجهة: نموذجا الإضافة يرسلان مفتاحاً ثابتاً لكلّ عملية، والتحريرُ يرسل البصمة

    SP_PG_PORT=55432 SP_PG_HOST=/var/tmp/sppg python3 scripts/audit/tx_idem_d958.py
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
B = ROOT / "backend"
F = ROOT / "frontend" / "src"
fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {detail}" if detail else ""))


# ٦ الواجهة (ساكن)
api = (F / "services" / "api.ts").read_text(encoding="utf-8")
pp = (F / "pages" / "PortfolioPage.tsx").read_text(encoding="utf-8")
cp = (F / "pages" / "CompanyPage.tsx").read_text(encoding="utf-8")
check('"Idempotency-Key": key' in api and "export const newTxKey" in api
      and "useRef(newTxKey())" in pp and "transactionsApi.add(payload, txKey.current)" in pp
      and "useRef(newTxKey())" in cp and "transactionsApi.add(payload, txKey.current)" in cp and "p.version = t.version" in cp,
      "٦ نموذجا الإضافة يرسلان مفتاحاً ثابتاً لكلّ عملية (يبقى لإعادة الحفظ)، والتحريرُ يرسل بصمةَ ما قرأه")

port, host = os.environ.get("SP_PG_PORT"), os.environ.get("SP_PG_HOST")
if not port:
    print("SKIP السيناريو الحيّ على Postgres (عيّن SP_PG_PORT و SP_PG_HOST)")
    print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
    sys.exit(fail)
dbn = "sp_d958idem"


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
        return {"price": 95.0, "change": 0, "change_pct": 0}
    MD.market_service.get_price = fake_price
    from main import app
    R = {}
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://x", timeout=120) as c:
        own = (await c.post("/api/v1/auth/login", json={"username": "d7m", "password": "pw-d958idem"})).json()["data"]["access_token"]
        H = {"Authorization": f"Bearer {own}"}
        await c.post("/api/v1/cash/deposit", json={"amount": 100000, "date": "2026-01-02"}, headers=H)
        await c.post("/api/v1/companies", json={"symbol": "1120", "name_ar": "الراجحي"}, headers=H)
        cid = (await c.get("/api/v1/companies", headers=H)).json()["data"][0]["id"]
        body = lambda q, p, t="BUY": {"company_id": cid, "transaction_type": t, "shares": q, "price_per_share": p,
                                      "transaction_date": "2026-02-01"}
        async def post(b, key=None):
            h = dict(H, **({"Idempotency-Key": key} if key else {}))
            r = await c.post("/api/v1/transactions", json=b, headers=h)
            return r.status_code, r.json()
        async def n_tx():
            d = (await c.get("/api/v1/transactions", headers=H)).json()["data"]
            return len(d.get("items", d) if isinstance(d, dict) else d)
        async def cash():
            return (await c.get("/api/v1/cash", headers=H)).json()["data"].get("available_cash")
        a1 = await post(body(10, 80), "tx-aaaa-0001")
        a2 = await post(body(10, 80), "tx-aaaa-0001")
        R["one"] = [a1[0], a2[0], a1[1]["data"]["id"] == a2[1]["data"]["id"], bool(a2[1]["data"].get("replayed")), await n_tx(), await cash()]
        rs = await asyncio.gather(*[post(body(5, 80), "tx-bbbb-0002") for _ in range(3)])
        R["conc"] = [sorted(r[0] for r in rs), len({r[1]["data"]["id"] for r in rs}), await n_tx()]
        R["other"] = [(await post(body(7, 80), "tx-bbbb-0002"))[0], await n_tx(),
                      (await post(body(5, 80), "tx-cccc-0003"))[0], await n_tx(), (await post(body(1, 80)))[0], await n_tx()]
        f1 = await post(body(9999, 80, "SELL"), "tx-dddd-0004")
        f2 = await post(body(2, 80, "SELL"), "tx-dddd-0004")
        R["fail"] = [f1[0], f2[0], await n_tx()]
        d = (await c.get("/api/v1/transactions", headers=H)).json()["data"]
        items = d.get("items", d) if isinstance(d, dict) else d
        t0 = items[-1]
        v0 = t0.get("version")
        p1 = await c.patch(f"/api/v1/transactions/{t0['id']}", json={"price": 81, "version": v0}, headers=H)
        p2 = await c.patch(f"/api/v1/transactions/{t0['id']}", json={"price": 99, "version": v0}, headers=H)
        p3 = await c.patch(f"/api/v1/transactions/{t0['id']}", json={"price": 82}, headers=H)
        after = (await c.get(f"/api/v1/transactions/{t0['id']}", headers=H)).json()["data"]
        R["patch"] = [bool(v0), p1.status_code, p2.status_code, p3.status_code, after.get("price") or after.get("price_per_share")]
    print("RESULT " + json.dumps(R, ensure_ascii=False, default=str))
asyncio.run(main())
'''
env = dict(os.environ, DATABASE_URL=f"postgresql://sp@/{dbn}?host={host}&port={port}", APP_PASSWORD="pw-d958idem",
           JWT_SECRET="d958idem-test-0123456789abcdef", PYTHONPATH=str(B), SCHEDULER_ENABLED="false", TELEGRAM_ENABLED="false",
           SP_STATE_DIR=str(work), LASTGOOD_PATH=str(work / "lg.json"), BACKUP_DIR=str(work / "backups"))
pr = subprocess.run([sys.executable, "-c", script], cwd=str(work), env=env, capture_output=True, text=True, timeout=900)
sql(f"DROP DATABASE IF EXISTS {dbn} WITH (FORCE)")
line = next((l for l in pr.stdout.splitlines() if l.startswith("RESULT ")), None)
if not line:
    check(False, "السيناريو الحيّ يعمل", (pr.stderr.strip().splitlines() or ["?"])[-1][:300])
    sys.exit(1)
R = json.loads(line[7:])
o = R["one"]
check(o[:4] == [200, 200, True, True] and o[4] == 1 and abs(float(o[5]) - 99200) < 0.01,
      "١ المفتاحُ نفسُه مرّتين ⇒ عمليةٌ واحدة، والثاني يعيد ردَّ الأوّل — والنقدُ خُصم مرّةً (100,000 − 800)", str(o))
check(R["conc"] == [[200, 200, 200], 1, 2], "٢ ثلاثةُ طلباتٍ متزامنة بالمفتاح نفسِه ⇒ عمليةٌ واحدة", str(R["conc"]))
check(R["other"] == [409, 2, 200, 3, 200, 4],
      "٣ المفتاحُ نفسُه بحمولةٍ أخرى ⇒ ‎409‎ ولا يُحفظ · مفتاحٌ آخر ⇒ عمليةٌ جديدة · بلا مفتاح ⇒ كما كان", str(R["other"]))
check(R["fail"] == [422, 200, 5], "٤ الفشلُ لا يُحفظ مفتاحُه ⇒ التصحيحُ بالمفتاح نفسِه يُقبل", str(R["fail"]))
p = R["patch"]
check(p[0] and p[1:4] == [200, 409, 200] and abs(float(p[4] or 0) - 82) < 0.01,
      "٥ التحرير: بالبصمة الحاضرة يُقبل، وبالقديمة ‎409‎ ولا تتغيّر العملية، وبلا بصمةٍ كما كان", str(p))
print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)

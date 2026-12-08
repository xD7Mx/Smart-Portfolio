#!/usr/bin/env python3
"""حارسُ D969 — إصدارُ مخطّط القاعدة مقيَّدٌ في دفتر: كلُّ خطوةِ ترحيلٍ بنتيجتها، لكلّ قاعدة، ولا يمسّ الدفترُ صفّاً من بيانات المالك.

قِيس قبلها: ترحيلاتُ الإقلاع (‏_safe) تُطبَّق كلَّ إقلاعٍ بلا أثر — خطوةٌ تتخطّاها القاعدةُ لا تُعرف إلا من سجلٍّ عابر، ولا رقمَ إصدارٍ
للمخطّط يُسأل عنه على الخادم ولا في قاعدة حساب.

  ١ قاعدةٌ جديدة: بعد الإقلاع دفترٌ (‏schema_ledger) فيه كلُّ خطوة، وكلُّها ناجحة، ورقمُ الإصدار = عددُها
  ٢ إقلاعٌ ثانٍ: الخطواتُ نفسُها (لا تتضاعف)، و‏runs = 2، و‏first_ok_at كما كان، والإصدارُ كما هو
  ٣ ولا تتغيّر بيانات المحفظة بالإقلاع الثاني (عددُ الصفوف ومجاميعُ النقد والعمليات) — الدفترُ إضافةٌ صِرفة
  ٤ خطوةٌ تفشل تُقيَّد بخطئها (‏last_ok = false · ‏last_error) ولا تدخل الإصدار، وفشلُ الدفتر نفسِه لا يُسقط الإقلاع
  ٥ قاعدةُ الحساب (‏D879) لها دفترُها بالخطوات نفسِها

    SP_PG_PORT=55432 SP_PG_HOST=/var/tmp/sppg python3 scripts/audit/schema_ledger_d969.py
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


src = (B / "app/core/database.py").read_text(encoding="utf-8")
check("await _write_ledger(conn, ledger)" in src and "CREATE TABLE IF NOT EXISTS schema_ledger" in src,
      "٠ الإقلاعُ يكتب دفترَ المخطّط بعد خطواته")
port, host = os.environ.get("SP_PG_PORT"), os.environ.get("SP_PG_HOST")
if not port:
    print("SKIP السيناريو الحيّ على Postgres (عيّن SP_PG_PORT و SP_PG_HOST)")
    print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
    sys.exit(fail)
dbn, dbm = "sp_d969led", "sp_d969led_m"


def sql(q, d="postgres"):
    return subprocess.run(["psql", "-h", host, "-p", port, "-U", "sp", "-d", d, "-qAt", "-c", q], capture_output=True, text=True)


for d in (dbn, dbm):
    sql(f"DROP DATABASE IF EXISTS {d} WITH (FORCE)")
    sql(f"CREATE DATABASE {d}")
work = Path(tempfile.mkdtemp())
script = r'''
import asyncio, json, os, httpx
from sqlalchemy import text
async def main():
    from app.core import database as D
    R = {}
    async def ledger(eng):
        async with eng.connect() as c:
            rows = (await c.execute(text("SELECT step_id, last_ok, runs, first_ok_at, last_error FROM schema_ledger"))).all()
        return {r[0]: [r[1], r[2], str(r[3]), r[4]] for r in rows}
    await D.init_db()
    L1 = await ledger(D.engine)
    R["n1"] = len(L1); R["ok1"] = all(v[0] for v in L1.values()); R["runs1"] = sorted({v[1] for v in L1.values()})
    R["bad1"] = {k: v[3] for k, v in L1.items() if not v[0]}
    from app.services import market_data as MD
    async def fake_price(sym, *a, **k):
        return {"price": 50.0, "change": 0, "change_pct": 0}
    MD.market_service.get_price = fake_price
    from main import app
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://x", timeout=120) as c:
        own = (await c.post("/api/v1/auth/login", json={"username": "d7m", "password": "pw-d969"})).json()["data"]["access_token"]
        H = {"Authorization": f"Bearer {own}"}
        await c.post("/api/v1/cash/deposit", json={"amount": 50000, "date": "2026-01-02"}, headers=H)
        await c.post("/api/v1/companies", json={"symbol": "1120", "name_ar": "الراجحي"}, headers=H)
        cid = (await c.get("/api/v1/companies", headers=H)).json()["data"][0]["id"]
        await c.post("/api/v1/transactions", json={"company_id": cid, "transaction_type": "BUY", "shares": 100,
                     "price_per_share": 80, "transaction_date": "2026-02-01"}, headers=H)
    async def figures():
        async with D.engine.connect() as c:
            out = {}
            for t in ("transactions", "holdings", "cash_ledger", "portfolio", "companies", "transaction_audit"):
                out[t] = (await c.execute(text(f"SELECT count(*) FROM {t}"))).scalar()
            out["tx_sum"] = str((await c.execute(text("SELECT COALESCE(sum(total_amount),0) FROM transactions"))).scalar())
            out["h"] = [list(map(str, r)) for r in (await c.execute(text("SELECT quantity, invested_amount FROM holdings ORDER BY id"))).all()]
            return out
    R["before"] = await figures()
    await D.init_db()
    L2 = await ledger(D.engine)
    R["after"] = await figures()
    R["n2"] = len(L2); R["runs2"] = sorted({v[1] for v in L2.values()})
    R["first_same"] = all(L2[k][2] == L1[k][2] for k in L1)
    # ٤ خطوةٌ تفشل + دفترٌ يفشل
    async with D.engine.begin() as conn:
        await D._write_ledger(conn, [("ALTER TABLE no_such_table_d969 ADD COLUMN x INT", False, "UndefinedTableError: no_such_table_d969")])
    async with D.engine.connect() as c:
        r = (await c.execute(text("SELECT last_ok, last_error, first_ok_at FROM schema_ledger WHERE step_id = :k"),
                             {"k": D.schema_step_id("ALTER TABLE  no_such_table_d969 ADD COLUMN x INT")})).first()
        ver = (await c.execute(text("SELECT count(*) FROM schema_ledger WHERE first_ok_at IS NOT NULL"))).scalar()
    R["failstep"] = [r[0], bool(r[1]) and "no_such_table_d969" in r[1], r[2] is None] if r else None
    R["ver"] = ver
    class Boom:
        def begin_nested(self):
            raise RuntimeError("ledger down")
    try:
        await D._write_ledger(Boom(), [("SELECT 1", True, "")]); R["boom"] = "ok"
    except Exception as e:
        R["boom"] = type(e).__name__
    # ٥ قاعدةُ حساب
    from sqlalchemy.ext.asyncio import create_async_engine
    me = create_async_engine(os.environ["MEMBER_URL"])
    await D.init_db(me)
    LM = await ledger(me)
    R["member"] = [len(LM), all(v[0] for v in LM.values()), len(set(LM) - set(L1))]
    await me.dispose()
    print("RESULT " + json.dumps(R, ensure_ascii=False, default=str))
asyncio.run(main())
'''
env = dict(os.environ, DATABASE_URL=f"postgresql://sp@/{dbn}?host={host}&port={port}", APP_PASSWORD="pw-d969",
           JWT_SECRET="d969-test-0123456789abcdef0123456", PYTHONPATH=str(B), SCHEDULER_ENABLED="false", TELEGRAM_ENABLED="false",
           SP_STATE_DIR=str(work), LASTGOOD_PATH=str(work / "lg.json"), BACKUP_DIR=str(work / "backups"),
           MEMBER_URL=f"postgresql+asyncpg://sp@/{dbm}?host={host}&port={port}")
pr = subprocess.run([sys.executable, "-c", script], cwd=str(work), env=env, capture_output=True, text=True, timeout=900)
for d in (dbn, dbm):
    sql(f"DROP DATABASE IF EXISTS {d} WITH (FORCE)")
line = next((l for l in pr.stdout.splitlines() if l.startswith("RESULT ")), None)
if not line:
    check(False, "السيناريو الحيّ يعمل", (pr.stderr.strip().splitlines() or ["?"])[-1][:300])
    sys.exit(1)
R = json.loads(line[7:])
check(R["n1"] >= 60 and R["ok1"] and R["runs1"] == [1], "١ قاعدةٌ جديدة: دفترٌ بكلّ خطوة، وكلُّها ناجحةٌ مرّةً واحدة",
      f"خطوات {R['n1']} · متخطّاة {R['bad1'] or 'لا شيء'}")
check(R["n2"] == R["n1"] and R["runs2"] == [2] and R["first_same"], "٢ إقلاعٌ ثانٍ: الخطواتُ نفسُها، ‏runs = 2، وأوّلُ نجاحٍ كما كان",
      f"{R['n2']} · runs {R['runs2']} · first {R['first_same']}")
check(R["before"] == R["after"] and R["before"]["transactions"] == 1, "٣ وبياناتُ المحفظة كما هي بعد الإقلاع الثاني — الدفترُ إضافةٌ صِرفة",
      f"{R['before']} ⇒ {R['after']}" if R["before"] != R["after"] else "متطابقة")
check(R["failstep"] == [False, True, True] and R["ver"] == R["n1"] and R["boom"] == "ok",
      "٤ خطوةٌ تفشل تُقيَّد بخطئها ولا تدخل الإصدار، وفشلُ الدفتر نفسِه لا يُسقط الإقلاع", f"{R['failstep']} · إصدار {R['ver']} · {R['boom']}")
m = R["member"]
check(m[0] >= 40 and m[1] and m[2] == 0, "٥ قاعدةُ الحساب لها دفترُها بخطواتٍ من خطوات الأصليّة", str(m))
print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)

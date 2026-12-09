#!/usr/bin/env python3
"""حارسُ D880: نسخُ محفظةٍ من المالك إلى حسابٍ آخر — والمالكُ لا يُمسّ.

المالك 2026-12-02: «يستفيد من التطبيق بشكلٍ منفصل، مع دعم النسخ الاحتياطي لو قرّرتُ أعطيه نسخةً من عندي بمزاجي».

  ١ البنية: القراءةُ من الأصليّة باتّصالٍ للقراءة وحدها (‏SET TRANSACTION READ ONLY)، والكتابةُ في قاعدة الحساب وحدها
    بمعاملةٍ واحدة (‏member_engine(uid).begin())، والنقطةُ للمالك وحده (‏require_owner)
  ٢ حيّ على Postgres: بصمةُ كلّ جداول المالك قبل النسخ وبعده سواء — والنسخةُ محفظةٌ جديدةٌ بأعدادها، والتوزيعُ يشير إلى
    نسخة معاملته (لا إلى معاملة المالك)، والشركةُ الموجودةُ عند الحساب تُستعمل ولا تتكرّر، والغائبةُ تُنشأ بلا ملاحظات المالك،
    وملاحظاتُ المالك وتقاريرُه وقوائمُ متابعته لا تُنسخ، والاسمُ المكرّرُ يُميَّز
  ٣ الذرّيّة: نسخٌ يتعثّر في منتصفه لا يُبقي في قاعدة الحساب شيئاً
  ٤ لا ينسخ إلا المالك: العضوُ وعرضُ المالك (قراءةٌ فقط) مرفوضان، ومحفظةٌ غيرُ موجودةٍ رسالةٌ لا خطأُ خادم
  ٥ الحسابُ الخاملُ لا يحجز ذاكرة: اتّصالاتُ قاعدته تُغلق بعد نصف ساعة، وأوّلُ طلبٍ بعدها يفتحها من جديد
    (قِيس محلّياً: الحسابُ المستعمَل ≈ 14.5 م.ب اتّصالَ Postgres + 1.2 م.ب في عمليّة الخادم)

  ٦ ‏D992 (المالك 2026-12-09: «طلبتُ نسخَ محفظةٍ إلى حسابٍ ولم يتمّ النقل — تجاهلني!» — وقِيس على الخادم أنّ النسخةَ وصلت محفظةً ثانيةً
    والحسابُ يفتح على افتراضيّته الفارغة): النسخةُ إلى حسابٍ افتراضيّتُه فارغة تصير افتراضيّتَه والرسالةُ تقوله؛ والنسخةُ الثانية (والافتراضيّةُ
    بها معاملات) إضافيّةٌ لا تغيّرها؛ وما نُسخ قبل الإصلاح يُصحَّح عند الإقلاع (‏promote_copy_if_default_empty) مرّةً بلا أثرٍ بعدها؛
    ونتيجةُ العمل تظهر تحت بطاقة الحساب لا أعلى اللوحة

    SP_PG_PORT=55432 SP_PG_HOST=/var/tmp/sppg python3 scripts/audit/accounts_copy_d880.py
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
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {detail}" if detail and not ok else ""))


svc = (B / "app/services/account_copy.py").read_text(encoding="utf-8")
ep = (B / "app/api/v1/endpoints/auth.py").read_text(encoding="utf-8")
check('await src.execute(text("SET TRANSACTION READ ONLY"))' in svc and "async with member_engine(uid).begin() as dst:" in svc
      and "engine.begin()" not in svc and "MainSessionLocal" not in svc,
      "١ القراءةُ من الأصليّة للقراءة وحدها، والكتابةُ في قاعدة الحساب وحدها بمعاملةٍ واحدة")
check('NOT_COPIED = ("notes", "reports", "watchlist", "watchlist_groups")' in svc and 'k2 not in ("id", "notes")' in svc
      and not any(t in svc.split("COPY_TABLES = (")[1].split(")")[0] for t in ('"notes"', '"reports"', '"watchlist"')),
      "١ لا تُنسخ ملاحظاتُ المالك ولا تقاريرُه ولا قوائمُ متابعته — ولا ملاحظاتُه على الشركات")
panel = (ROOT / "frontend/src/components/settings/AccountsPanel.tsx").read_text(encoding="utf-8")
check('data-role="acc-result"' in panel and "msg.acc === a.id" in panel and "msg.acc == null" in panel,
      "٦ ‏D992 نتيجةُ العمل على الحساب تحت بطاقته (لا أعلى اللوحة بعيداً عن الزرّ)")
check('@router.post("/accounts/{uid}/copy", dependencies=[Depends(require_owner)])' in ep
      and '@router.get("/accounts/source-portfolios", dependencies=[Depends(require_owner)])' in ep,
      "١ نقطتا النسخ للمالك وحده")

port, host = os.environ.get("SP_PG_PORT"), os.environ.get("SP_PG_HOST")
if not port:
    print("SKIP ٢–٤ السيناريو الحيّ على Postgres (عيّن SP_PG_PORT و SP_PG_HOST)")
else:
    dbn = "sp_d880g"

    def sql(q, d="postgres"):
        return subprocess.run(["psql", "-h", host, "-p", port, "-U", "sp", "-d", d, "-qAt", "-c", q], capture_output=True, text=True)

    for d in (dbn, f"{dbn}_u2"):
        sql(f"DROP DATABASE IF EXISTS {d} WITH (FORCE)")
    sql(f"CREATE DATABASE {dbn}")
    work = Path(tempfile.mkdtemp())
    script = r'''
import asyncio, json, httpx
from sqlalchemy import text
MAIN = ("portfolio", "holdings", "transactions", "dividends", "bonus_shares", "installments", "cash", "cash_ledger",
        "portfolio_snapshots", "allocation", "liquidity_plan", "goals", "notes", "companies", "watchlist", "watchlist_groups",
        "reports", "users", "transaction_audit")
async def fingerprint(eng):
    out = {}
    async with eng.connect() as c:
        for t in MAIN:
            out[t] = (await c.execute(text(f"SELECT md5(coalesce(string_agg(x::text, '|' ORDER BY x::text), '')) FROM {t} x"))).scalar()
    return out
async def main():
    from app.core.database import init_db, engine, member_engine
    await init_db()
    from main import app
    R = {}
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://x", timeout=60) as c:
        H = lambda t, **k: {"Authorization": f"Bearer {t}", **k}
        own = (await c.post("/api/v1/auth/login", json={"username": "d7m", "password": "pw-one"})).json()["data"]["access_token"]
        await c.post("/api/v1/cash/deposit", json={"amount": 50000}, headers=H(own))
        for sym, nm in (("1120", "الراجحي"), ("2222", "أرامكو")):
            await c.post("/api/v1/companies", json={"symbol": sym, "name_ar": nm}, headers=H(own))
        ids = {x["symbol"]: x["id"] for x in (await c.get("/api/v1/companies", headers=H(own))).json()["data"]}
        for cid, q, p in ((ids["1120"], 100, 80), (ids["2222"], 50, 27)):
            await c.post("/api/v1/transactions", json={"company_id": cid, "transaction_type": "BUY", "shares": q,
                                                         "price_per_share": p, "transaction_date": "2026-11-01"}, headers=H(own))
        await c.post("/api/v1/notes", json={"content": "ملاحظةٌ خاصّةٌ بالمالك", "scope": "MARKET"}, headers=H(own))
        await c.post("/api/v1/market/watchlist", json={"symbol": "1120"}, headers=H(own))
        async with engine.begin() as m:            # توزيعٌ مربوطٌ بمعاملته، ولقطةٌ وهدفٌ وملاحظةٌ على شركة — بالمالك
            tx1 = (await m.execute(text("SELECT id FROM transactions WHERE company_id = :c"), {"c": ids["1120"]})).scalar()
            await m.execute(text("INSERT INTO dividends (portfolio_id, company_id, dividend_per_share, shares_at_time, received_amount, transaction_id) "
                                 "VALUES (1, :c, 1.5, 100, 150, :t)"), {"c": ids["1120"], "t": tx1})
            await m.execute(text("INSERT INTO portfolio_snapshots (portfolio_id, snapshot_date, market_value) VALUES (1, '2026-11-02', 9400)"))
            await m.execute(text("UPDATE companies SET notes = 'رأيُ المالك السرّيّ' WHERE symbol = '1120'"))
        r = await c.post("/api/v1/auth/signup", json={"email": "friend1@example.com", "password": "secret-88"}, headers={"X-Forwarded-For": "4.4.4.4"})
        mem = r.json()["data"]["access_token"]
        await c.post("/api/v1/companies", json={"symbol": "2222", "name_ar": "أرامكو"}, headers=H(mem))   # عنده مسبقاً
        acc = (await c.get("/api/v1/auth/accounts", headers=H(own))).json()["data"]["accounts"]
        uid = [a["id"] for a in acc if a["username"] == "friend1"][0]
        src = (await c.get("/api/v1/auth/accounts/source-portfolios", headers=H(own))).json()["data"]
        before = await fingerprint(engine)
        r = await c.post(f"/api/v1/auth/accounts/{uid}/copy", json={"portfolio_id": src[0]["id"]}, headers=H(own))
        R["copy"] = [r.status_code, (r.json().get("data") or {})]
        after = await fingerprint(engine)
        R["owner_changed"] = [t for t in MAIN if before[t] != after[t]]
        newpid = R["copy"][1].get("portfolio_id")
        async with member_engine(uid).connect() as m:
            q = lambda s, **k: m.execute(text(s), k)
            R["m_counts"] = {t: (await q(f"SELECT count(*) FROM {t} WHERE portfolio_id = :p", p=newpid)).scalar()
                             for t in ("holdings", "transactions", "dividends", "cash", "cash_ledger", "portfolio_snapshots",
                                       "notes", "watchlist", "reports")}
            R["m_companies"] = [tuple(r) for r in (await q("SELECT symbol, notes FROM companies ORDER BY symbol")).all()]
            R["m_div_link"] = (await q("SELECT t.quantity, t.price, c.symbol FROM dividends d JOIN transactions t ON t.id = d.transaction_id "
                                       "JOIN companies c ON c.id = t.company_id WHERE d.portfolio_id = :p", p=newpid)).first()
            R["m_div_link"] = [float(R["m_div_link"][0]), float(R["m_div_link"][1]), R["m_div_link"][2]] if R["m_div_link"] else None
            R["m_div_same_tx_portfolio"] = (await q("SELECT count(*) FROM dividends d JOIN transactions t ON t.id = d.transaction_id "
                                                    "WHERE d.portfolio_id = :p AND t.portfolio_id = :p", p=newpid)).scalar()
            R["m_cash"] = float((await q("SELECT total_cash FROM cash WHERE portfolio_id = :p", p=newpid)).scalar() or 0)
            R["m_names"] = [r[0] for r in (await q("SELECT name FROM portfolio ORDER BY id")).all()]
        async with engine.connect() as o:
            R["o_cash"] = float((await o.execute(text("SELECT total_cash FROM cash WHERE portfolio_id = 1"))).scalar() or 0)
        # ٣ الذرّيّة: يتعثّر النسخُ عند سجلّ النقد ⇒ لا محفظةَ ولا صفَّ في قاعدة الحساب
        import app.services.account_copy as AC
        orig = AC._insert
        async def boom(conn, table, row):
            if table == "cash_ledger":
                raise RuntimeError("عطبٌ مصطنعٌ في منتصف النسخ")
            return await orig(conn, table, row)
        AC._insert = boom
        async with member_engine(uid).connect() as m:
            n0 = (await m.execute(text("SELECT (SELECT count(*) FROM portfolio), (SELECT count(*) FROM transactions), (SELECT count(*) FROM companies)"))).first()
        try:
            await AC.copy_portfolio(src[0]["id"], uid)
            R["atomic_raised"] = False
        except Exception:
            R["atomic_raised"] = True
        AC._insert = orig
        async with member_engine(uid).connect() as m:
            n1 = (await m.execute(text("SELECT (SELECT count(*) FROM portfolio), (SELECT count(*) FROM transactions), (SELECT count(*) FROM companies)"))).first()
        R["atomic_same"] = tuple(n0) == tuple(n1)
        # ٦ ‏D992: الافتراضيّة
        async with member_engine(uid).connect() as m:
            R["def_after_first"] = (await m.execute(text("SELECT id FROM portfolio WHERE is_default"))).scalars().all()
        r2 = await c.post(f"/api/v1/auth/accounts/{uid}/copy", json={"portfolio_id": src[0]["id"]}, headers=H(own))
        d2 = r2.json().get("data") or {}
        R["second"] = [r2.status_code, d2.get("became_default"), r2.json().get("message", "")]
        async with member_engine(uid).connect() as m:
            R["def_after_second"] = (await m.execute(text("SELECT id FROM portfolio WHERE is_default"))).scalars().all()
        async with member_engine(uid).begin() as m:   # كما كان قبل الإصلاح: الافتراضيّةُ الفارغةُ الأولى والنسختان إضافيّتان
            await m.execute(text("UPDATE portfolio SET is_default = (id = (SELECT min(id) FROM portfolio))"))
        R["repair"] = [await AC.promote_copy_if_default_empty(uid), await AC.promote_copy_if_default_empty(uid)]
        async with member_engine(uid).connect() as m:
            R["def_after_repair"] = (await m.execute(text("SELECT id FROM portfolio WHERE is_default"))).scalars().all()
        # ٤ لا ينسخ إلا المالك
        R["deny_member"] = (await c.post(f"/api/v1/auth/accounts/{uid}/copy", json={"portfolio_id": 1}, headers=H(mem))).status_code
        v = (await c.post(f"/api/v1/auth/accounts/{uid}/view", headers=H(own))).json()["data"]["access_token"]
        R["deny_view"] = (await c.post(f"/api/v1/auth/accounts/{uid}/copy", json={"portfolio_id": 1}, headers=H(v))).status_code
        R["missing"] = (await c.post(f"/api/v1/auth/accounts/{uid}/copy", json={"portfolio_id": 999}, headers=H(own))).status_code
        # ٥ الخامل: يُغلق ثمّ يُفتح عند أوّل طلب
        from app.core import database as DBm
        await c.get("/api/v1/cash", headers=H(mem))
        async def conns():
            async with engine.connect() as o:
                return (await o.execute(text("SELECT count(*) FROM pg_stat_activity WHERE datname = :d"), {"d": DBm.member_db_name(uid)})).scalar()
        R["idle_before"] = [uid in DBm._member_engines, await conns()]
        R["idle_kept"] = await DBm.dispose_idle_members(1800)            # استُعمل للتوّ ⇒ لا يُغلق
        import time as _tm
        DBm._member_last[uid] = _tm.monotonic() - 7200                    # كأنّه خمل منذ ساعتين (لا «صفر»: زمنُ الإقلاع قد يقصر عنه)
        R["idle_closed"] = await DBm.dispose_idle_members(1800)
        R["idle_after"] = [uid in DBm._member_engines, await conns()]
        R["idle_reopen"] = (await c.get("/api/v1/cash", headers=H(mem))).status_code
    print("RESULT " + json.dumps(R, ensure_ascii=False, default=str))
asyncio.run(main())
'''
    env = dict(os.environ, DATABASE_URL=f"postgresql://sp@/{dbn}?host={host}&port={port}", APP_PASSWORD="pw-one",
               JWT_SECRET="d880-test", PYTHONPATH=str(B), SCHEDULER_ENABLED="false", TELEGRAM_ENABLED="false",
               SP_STATE_DIR=str(work), LASTGOOD_PATH=str(work / "lg.json"))
    pr = subprocess.run([sys.executable, "-c", script], cwd=str(work), env=env, capture_output=True, text=True, timeout=600)
    line = next((l for l in pr.stdout.splitlines() if l.startswith("RESULT ")), None)
    if not line:
        check(False, "٢ السيناريو الحيّ يعمل", (pr.stderr.strip().splitlines() or ["?"])[-1][:300])
    else:
        R = json.loads(line[7:])
        print("  ", {k: R[k] for k in ("copy", "owner_changed", "m_counts", "m_companies", "m_div_link", "m_cash", "o_cash", "m_names")})
        newp = R["copy"][1].get("portfolio_id")
        check(R["copy"][1].get("became_default") is True and R["def_after_first"] == [newp] and R["second"][0] == 200 and R["second"][1] is False
              and "إضافيّة" in R["second"][2] and R["def_after_second"] == [newp] and R["repair"] == [newp, None] and R["def_after_repair"] == [newp],
              "٦ ‏D992 النسخةُ إلى حسابٍ افتراضيّتُه فارغة تصير افتراضيّتَه؛ والثانيةُ إضافيّةٌ لا تغيّرها؛ وما نُسخ قبل الإصلاح يُصحَّح عند الإقلاع مرّةً بلا أثرٍ بعدها",
              json.dumps({k: R.get(k) for k in ("def_after_first", "second", "def_after_second", "repair", "def_after_repair")}, ensure_ascii=False, default=str)[:400])
        check(R["copy"][0] == 200 and R["owner_changed"] == [], "٢ بصمةُ كلّ جداول المالك قبل النسخ وبعده سواء — أرقامُه تُقرأ ولا تُمسّ",
              str(R["owner_changed"]))
        mc = R["m_counts"]
        check(mc["holdings"] == 2 and mc["transactions"] == 2 and mc["dividends"] == 1 and mc["cash"] == 1
              and mc["portfolio_snapshots"] == 1 and abs(R["m_cash"] - R["o_cash"]) < 0.005,
              "٢ النسخةُ محفظةٌ جديدةٌ بمراكزها ومعاملاتها وتوزيعها ولقطتها — ونقدُها نقدُ المصدر", f"{mc} · {R['m_cash']} / {R['o_cash']}")
        check(R["m_div_link"] == [100.0, 80.0, "1120"] and R["m_div_same_tx_portfolio"] == 1,
              "٢ والتوزيعُ يشير إلى نسخة معاملته في المحفظة الجديدة — لا إلى معاملة المالك", str(R["m_div_link"]))
        check(R["m_companies"] == [["1120", None], ["2222", None]],
              "٢ الشركةُ الموجودةُ عند الحساب تُستعمل ولا تتكرّر، والغائبةُ تُنشأ بلا رأي المالك السرّيّ", str(R["m_companies"]))
        check(mc["notes"] == 0 and mc["watchlist"] == 0 and mc["reports"] == 0,
              "٢ وملاحظاتُ المالك وقوائمُ متابعته وتقاريرُه لا تُنسخ")
        check(R["m_names"] == ["المحفظة الرئيسية", "المحفظة الرئيسية (2)"], "٢ والاسمُ المكرّرُ عنده يُميَّز ولا يُستبدل", str(R["m_names"]))
        check(R["atomic_raised"] and R["atomic_same"], "٣ نسخٌ يتعثّر في منتصفه لا يُبقي في قاعدة الحساب شيئاً (معاملةٌ واحدة)")
        check(R["deny_member"] == 403 and R["deny_view"] == 403 and R["missing"] == 400,
              "٤ لا ينسخ إلا المالك: العضوُ وعرضُ المالك مرفوضان (403)، والمحفظةُ الغائبةُ رسالةٌ (400) لا خطأُ خادم",
              f"{R['deny_member']} · {R['deny_view']} · {R['missing']}")
        check(R["idle_before"][0] and R["idle_before"][1] >= 1 and R["idle_kept"] == 0 and R["idle_closed"] >= 1
              and R["idle_after"] == [False, 0] and R["idle_reopen"] == 200,
              "٥ الحسابُ الخاملُ تُغلق اتّصالاتُه (والمستعمَلُ للتوّ يبقى)، وأوّلُ طلبٍ بعدها يفتحها",
              f"{R['idle_before']} · {R['idle_kept']} · {R['idle_closed']} · {R['idle_after']} · {R['idle_reopen']}")
    for d in (dbn, f"{dbn}_u2"):
        sql(f"DROP DATABASE IF EXISTS {d} WITH (FORCE)")
    subprocess.run(["rm", "-rf", str(work)])

print("\nالنتيجة:", "نظيف ✔" if not fail else "عطب ✖")
sys.exit(fail)

#!/usr/bin/env python3
"""حارسُ D937 — طلبٌ محميٌّ لا يحجز اتّصالاً بالقاعدة وهو ينتظر مصدراً خارجيّاً.

قِيس في تدقيق المرحلة التاسعة (2026-12-05، الواجهةُ الحقيقيّةُ على قاعدةٍ محلّيّة): «QueuePool limit of size 10 overflow 20 reached,
connection timed out» — والصفحاتُ كلُّها تسقط بخطأ ‎500‎ بعد ثلاثين ثانية. والسببُ الجذريّ:
  · كلُّ طلبٍ محميٍّ يمرّ بـ‏scope_portfolio (اعتماديّةُ الموجّه)، وهي تسأل القاعدةَ عن المحفظة النشطة بجلسة ‏get_db — فتبدأ معاملةً
    وتحجز اتّصالاً من المجمّع؛
  · وFastAPI ‏≥0.118 يُغلق اعتماديّاتِ ‏yield **بعد** إرسال الردّ (‏F-27) — فالاتّصالُ محجوزٌ طولَ الطلب كلِّه، ومنه انتظارُ ياهو وتداول
    ونموذجِ الذكاء (حتى أربعين ثانية) في طلباتٍ لا تمسّ القاعدةَ بعد ذلك أصلاً؛
  · ومجمّعُ المالك ثلاثون اتّصالاً، ومجمّعُ العضو أربعة (‏MEMBER_POOL) بمهلة عشرين ثانية — فتباطؤُ مصدرٍ خارجيٍّ يُسقط التطبيقَ كلَّه
    حتى صفحاتِه التي لا تحتاج مصدراً.

في قاعدةٍ مؤقّتةٍ على ‏Postgres المحلّيّ (لا تمسّ بياناتِ أحد)، والمصدرُ الخارجيُّ مُحاكًى بانتظار ثانيتين:
  ١ أربعون طلباً متزامناً لنقطةٍ محميّةٍ لا تمسّ القاعدة (‏/market/history) ⇒ لا يُحجز من المجمّع إلا القليلُ أثناء الانتظار، ولا معاملةَ
    «خاملةً داخل معاملة» عند ‏Postgres
  ٢ وكلُّها تنجح (‏200) في نحو زمن الانتظار — لا طابورَ على المجمّع
  ٣ والعزلُ باقٍ: الطلبُ بترويسة محفظةٍ ثانية يقرأ حيازاتِها هي، وبلا ترويسةٍ يقرأ الافتراضية
  ٤ ونقاطُ تحليل الذكاء للمحفظة تُنهي معاملةَ القراءة قبل انتظار النموذج (لا اتّصالَ محجوزٌ أثناءه)
  ٥ والطيُّ لا يُسقط الطلبَ أبداً — ولو كانت الجلسةُ بديلةً أو فشل الحفظُ والتراجعُ معاً

    SP_PG_PORT=55432 SP_PG_HOST=/var/tmp/sppg python3 scripts/audit/db_pool_hold_d937.py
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
if not port or not host:
    print("… تعذّر الفحص: لا ‏Postgres محلّيّ (‏SP_PG_PORT/SP_PG_HOST).")
    sys.exit(0)
dbn = "sp_d937"


def sql(q, d="postgres"):
    return subprocess.run(["psql", "-h", host, "-p", port, "-U", "sp", "-d", d, "-qAt", "-c", q], capture_output=True, text=True)


HARNESS = r'''
import asyncio, json, time, httpx
async def main():
    from app.core.database import init_db, engine
    await init_db()
    from app.services import market_data as MD
    async def slow_history(sym, range_="3mo"):
        await asyncio.sleep(2.0)               # مصدرٌ خارجيٌّ بطيء
        return []
    MD.market_service.get_history = slow_history
    import app.services.ai_content as AC
    probe = {}
    async def slow_eval_line(*a, **k):
        await asyncio.sleep(1.0)
        probe["eval_held"] = engine.pool.checkedout()
        return None
    async def slow_risk(holdings, cash):
        await asyncio.sleep(1.0)
        probe["risk_held"] = engine.pool.checkedout()
        return None
    AC.evaluation_narrative = slow_eval_line
    AC.portfolio_risk = slow_risk
    from main import app
    R = {}
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://x", timeout=120) as c:
        tok = (await c.post("/api/v1/auth/login", json={"username": "d7m", "password": "pw-d937-x"})).json()["data"]["access_token"]
        H = {"Authorization": f"Bearer {tok}"}
        # ٣ محفظتان بحيازتين مختلفتين
        await c.post("/api/v1/cash/deposit", json={"amount": 50000, "date": "2026-01-02"}, headers=H)
        for s, n in (("1120", "الراجحي"), ("2222", "أرامكو")):
            await c.post("/api/v1/companies", json={"symbol": s, "name_ar": n}, headers=H)
        ids = {x["symbol"]: x["id"] for x in (await c.get("/api/v1/companies", headers=H)).json()["data"]}
        await c.post("/api/v1/transactions", json={"company_id": ids["1120"], "transaction_type": "BUY", "shares": 10, "price_per_share": 80,
                                                   "transaction_date": "2026-02-01"}, headers=H)
        p2 = (await c.post("/api/v1/portfolios", json={"name": "الثانية"}, headers=H)).json()["data"]["id"]
        H2 = {**H, "X-Portfolio-Id": str(p2)}
        await c.post("/api/v1/cash/deposit", json={"amount": 9000, "date": "2026-01-02"}, headers=H2)
        await c.post("/api/v1/transactions", json={"company_id": ids["2222"], "transaction_type": "BUY", "shares": 7, "price_per_share": 30,
                                                   "transaction_date": "2026-02-01"}, headers=H2)
        # الحيازاتُ ذاتُ الكمّية — إضافةُ الشركة تُنشئ صفّاً بكمّيةٍ صفر في المحفظة النشطة، وليس مركزاً
        sym = lambda r: sorted((h.get("company") or {}).get("symbol") or h.get("symbol") for h in
                               ((r.json()["data"].get("holdings") if isinstance(r.json()["data"], dict) else r.json()["data"]) or [])
                               if float(h.get("quantity") or 0) > 0)
        R["h_default"] = sym(await c.get("/api/v1/holdings", headers=H))
        R["h_second"] = sym(await c.get("/api/v1/holdings", headers=H2))
        # ١ + ٢ أربعون طلباً متزامناً
        peak = {"n": 0}
        stop = asyncio.Event()
        async def sample():
            # المحجوزُ **أثناء الانتظار** (بين 0.8 و1.7 ث من ثانيتين) — لا لحظةَ الاندفاع الأولى حين يسأل الأربعون عن المحفظة معاً
            await asyncio.sleep(0.8)
            t_end = time.monotonic() + 0.9
            while not stop.is_set() and time.monotonic() < t_end:
                peak["n"] = max(peak["n"], engine.pool.checkedout())
                await asyncio.sleep(0.05)
        sampler = asyncio.create_task(sample())
        async def idle_tx():
            await asyncio.sleep(1.0)
            from sqlalchemy import text
            async with engine.connect() as conn:
                return (await conn.execute(text("select count(*) from pg_stat_activity where datname = current_database() "
                                                "and state = 'idle in transaction'"))).scalar()
        t0 = time.monotonic()
        res, idle = await asyncio.gather(asyncio.gather(*[c.get("/api/v1/market/history/2222?range=3mo", headers=H) for _ in range(40)]), idle_tx())
        R["elapsed"] = round(time.monotonic() - t0, 2)
        stop.set(); await sampler
        R["codes"] = sorted({r.status_code for r in res})
        R["peak"] = peak["n"]
        R["idle_in_tx"] = idle
        # ٤ تحليلُ المحفظة: لا اتّصالَ محجوزٌ أثناء انتظار النموذج
        r1 = await c.get("/api/v1/ai/evaluation", headers=H)
        r2 = await c.get("/api/v1/ai/risk", headers=H)
        R["ai_codes"] = [r1.status_code, r2.status_code]
        R["eval_held"], R["risk_held"] = probe.get("eval_held"), probe.get("risk_held")
    # ٥ الطيُّ لا يُسقط الطلبَ أبداً — ولو كانت الجلسةُ بديلةً بلا commit ولا rollback (قِيس في اللجنة 139: حارسُ D934)
    from app.core.database import release
    class Bare:
        pass
    class Broken:
        def in_transaction(self): return True
        async def commit(self): raise RuntimeError("commit failed")
        async def rollback(self): raise RuntimeError("rollback failed")
    try:
        await release(Bare()); await release(Broken())
        R["release_safe"] = True
    except Exception as e:
        R["release_safe"] = f"{type(e).__name__}: {e}"
    print("RESULT " + json.dumps(R, ensure_ascii=False))
asyncio.run(main())
'''
sql(f"DROP DATABASE IF EXISTS {dbn} WITH (FORCE)")
sql(f"CREATE DATABASE {dbn}")
work = Path(tempfile.mkdtemp(prefix="sp_d937_"))
env = dict(os.environ, DATABASE_URL=f"postgresql://sp@/{dbn}?host={host}&port={port}", APP_PASSWORD="pw-d937-x",
           JWT_SECRET="d937-test-secret-0123456789abcdef", PYTHONPATH=str(B), SCHEDULER_ENABLED="false", TELEGRAM_ENABLED="false",
           SP_STATE_DIR=str(work), LASTGOOD_PATH=str(work / "lg.json"))
try:
    pr = subprocess.run([sys.executable, "-c", HARNESS], cwd=str(work), env=env, capture_output=True, text=True, timeout=600)
finally:
    subprocess.run(["rm", "-rf", str(work)])
    sql(f"DROP DATABASE IF EXISTS {dbn} WITH (FORCE)")
line = next((x for x in pr.stdout.splitlines() if x.startswith("RESULT ")), None)
if not line:
    check(False, "السيناريو يعمل", (pr.stderr.strip().splitlines() or ["?"])[-1][:240])
else:
    R = json.loads(line[7:])
    check(R["peak"] <= 3 and R["idle_in_tx"] == 0,
          "١ أربعون طلباً محميّاً ينتظر مصدراً خارجيّاً ⇒ لا يُحجز من المجمّع إلا القليل، ولا معاملةَ خاملة",
          f"المحجوزُ أثناء الانتظار {R['peak']} من 30 · خاملةٌ داخل معاملة {R['idle_in_tx']}")
    check(R["codes"] == [200] and R["elapsed"] < 3.5, "٢ وكلُّها تنجح في نحو زمن الانتظار — لا طابورَ على المجمّع",
          f"الرموز {R['codes']} · {R['elapsed']} ث لأربعين طلباً بانتظار ‎2‎ ث")
    check(R["h_default"] == ["1120"] and R["h_second"] == ["2222"], "٣ والعزلُ باقٍ: كلُّ محفظةٍ تقرأ حيازاتِها",
          f"الافتراضيّة {R['h_default']} · الثانية {R['h_second']}")
    check(R["ai_codes"] == [200, 200] and R["eval_held"] == 0 and R["risk_held"] == 0,
          "٤ تحليلُ المحفظة يُنهي معاملةَ القراءة قبل انتظار النموذج", f"الرموز {R['ai_codes']} · المحجوزُ أثناء الانتظار {R['eval_held']} · {R['risk_held']}")
    check(R.get("release_safe") is True, "٥ طيُّ المعاملة لا يُسقط الطلبَ أبداً — ولو فشل الحفظُ والتراجعُ معاً", str(R.get("release_safe")))
print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)

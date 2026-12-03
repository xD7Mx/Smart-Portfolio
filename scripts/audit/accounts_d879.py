#!/usr/bin/env python3
"""حارسُ D879: الحساباتُ المنفصلة — قاعدةٌ لكلّ حساب، والتسجيلُ بحدّ، ولوحةُ المالك.

المالك 2026-12-02: «يستفيد من التطبيق بشكلٍ منفصل مع دعم النسخ الاحتياطي»، و«صقر وتلغرام والتداول الآلي لي وحدي»،
ثمّ «زرُّ إنشاء حسابٍ على اليسار يختفي عند اكتمال العدد تلقائياً، والحريةُ للزائر — وأنا عندي لوحةُ التحكم: أرى المسجّلين،
وأدواتُ التحكم بما فيها رؤيةُ حسابهم بدون أن يعلموا، وأستطيع الحذف». والخطُّ الأحمرُ الأوّل فوق ذلك كلِّه:
لا يرى حسابٌ آخرُ شيئاً من أرقام المالك، ولا يكتب فيها.

  ١ البنية: التوجيهُ في جلسة SQLAlchemy نفسِها (‏get_bind) — العضوُ إلى قاعدته، والمالكُ والمهامُّ الخلفيّةُ إلى الأصليّة،
    والمشتركُ وحده (الحسابات وأخبارُ السوق وعدّادُ الحصص) إلى الأصليّة؛ وحذفُ الأصليّة ممتنعٌ في الشيفرة
  ٢ القائمةُ البيضاء للعضو: ما ليس فيها مرفوض — لا صقرَ ولا ذكاءَ ولا مكتبةَ ولا نسخٌ ولا تقاريرَ ولا حسابات
  ٣ حيّ على Postgres عبر HTTP: عزلُ المال والشركات والملفّات الشخصيّة والرسوم، والعرضُ للقراءة فقط وبلا أثر، والإيقافُ
    وتغييرُ كلمة المرور يُسقطان الجلساتِ فوراً، والحذفُ يُزيل القاعدةَ والملفّات — وأرقامُ المالك كما هي بعد ذلك كلِّه
  ٤ التسجيل: مغلقٌ ⇒ مرفوض والزرُّ غائب، والحدُّ يُغلقه وحده، والفخُّ الخفيّ، وحدُّ المحاولات من العنوان الواحد
  ٥ المهامُّ الخلفيّة لكلّ حساب (‏run_for_members): تعمل في قاعدته ثمّ يعود التوجيهُ — فلا تتسرّب كتابةٌ إلى الأصليّة
  ٦ مسحٌ شامل: كلُّ صفحةٍ مفتوحةٍ للعضو (خارج بيانات السوق الحيّة) تعمل على قاعدته الفارغة — لا خطأَ خادمٍ (5xx) واحد
  ٧ والمخازنُ المشتركةُ التي تُكتب بأرقام المحافظ تحمل بادئةَ الحساب (محفظةُ العضو رقم 1 ليست محفظةَ المالك رقم 1)

    SP_PG_PORT=55432 SP_PG_HOST=/var/tmp/sppg python3 scripts/audit/accounts_d879.py
"""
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
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {detail}" if detail and not ok else ""))


def rd(p):
    return Path(p).read_text(encoding="utf-8")


db = rd(B / "app/core/database.py")
ten = rd(B / "app/core/tenancy.py")
core = rd(B / "app/core/auth.py")
ep = rd(B / "app/api/v1/endpoints/auth.py")

# ١ ─────────────────────────────────────────────────────────────────────────
check("class RoutingSession(_SyncSession)" in db and "sync_session_class=RoutingSession" in db
      and 'SHARED_TABLES = frozenset({"users", "market_news", "market_events", "api_usage", "scheduler_jobs"})' in db
      and "if uid is None:\n            return engine.sync_engine" in db,
      "١ كلُّ جلسةٍ تُوجَّه بصاحب الطلب (‏get_bind) — وبلا صاحبٍ (المالك والمهامّ الخلفيّة) إلى الأصليّة كما كانت")
check('if name == engine.url.database or not name.endswith(f"_u{int(uid)}")' in db and "WITH (FORCE)" in db,
      "١ وحذفُ قاعدة حسابٍ يمتنع إن كان الاسمُ اسمَ الأصليّة أو لا يطابق ‎<الأصليّة>_u<رقم>")
check("MainSessionLocal()" in rd(B / "app/core/users.py") and "def _main():" in rd(B / "app/core/users.py"),
      "١ والحساباتُ تُقرأ وتُكتب في الأصليّة دائماً — ولو كان الطلبُ لعضوٍ موجَّهٍ إلى قاعدته")

# ٢ ─────────────────────────────────────────────────────────────────────────
# مخزنُ الحالة إلى مجلّدٍ مؤقّت قبل أيّ استيرادٍ من app (‏audit_sandbox · D160) — لا فحصَ يكتب في بيانات المالك
_SB = tempfile.mkdtemp(prefix="d879-")
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
os.environ["SP_STATE_DIR"] = _SB
os.environ.setdefault("DATABASE_URL", "postgresql://x@/x")
sys.path.insert(0, str(B))
from app.core.tenancy import member_allowed  # noqa: E402

# ‏D885 · D887 (المالك 2026-12-03): التقريرُ اليوميّ (تقريرُ السوق وحده) والتقاريرُ لكلّ حساب — انتقلا من «المرفوض» إلى «المسموح»
deny = ["/api/v1/market/saqr", "/api/v1/market/saqr/run", "/api/v1/market/options-picks",
        "/api/v1/market/chart-read", "/api/v1/market/options-advice", "/api/v1/market/library", "/api/v1/market/stars-lab",
        "/api/v1/ai/chat", "/api/v1/library", "/api/v1/backups", "/api/v1/scheduler/status",
        "/api/v1/widget/status", "/api/v1/settings/integrations", "/api/v1/settings/telegram", "/api/v1/auth/accounts",
        "/api/v1/auth/sessions", "/api/v1/auth/revoke-all", "/api/v1/market/tadawul-probe", "/api/v1/unknown-future",
        "/api/v1/portfolio/../ai", "/api/v1/"]
allow = ["/api/v1/portfolio/summary", "/api/v1/holdings", "/api/v1/transactions", "/api/v1/cash", "/api/v1/goals/progress",
         "/api/v1/settings/layout", "/api/v1/settings/profile", "/api/v1/auth/me", "/api/v1/auth/change-password",
         "/api/v1/auth/email", "/api/v1/auth/email/resend",   # ‏D892: بريدُه وتأكيدُه
         "/api/v1/market/history/2222.SR", "/api/v1/market/watchlist", "/api/v1/market/drawings/2222",
         "/api/v1/reports", "/api/v1/market/research-desk", "/api/v1/market/research-desk/paper"]
bad_deny = [p for p in deny if member_allowed(p)]
bad_allow = [p for p in allow if not member_allowed(p)]
check(not bad_deny and not bad_allow, "٢ القائمةُ البيضاء: ما للمالك مرفوضٌ على العضو، وما ليس فيها مرفوضٌ أصلاً",
      f"مفتوحٌ خطأً: {bad_deny} · مغلقٌ خطأً: {bad_allow}")
check("if not member_allowed(request.url.path):" in core and 'if request.method not in ("GET", "HEAD", "OPTIONS"):' in core
      and "st = await _U.member_state(u[\"id\"])" in core,
      "٢ و‏require_auth يطبّقها، والعرضُ قراءةٌ فقط، والحسابُ الموقوفُ أو المتغيّرُ إصدارُه مرفوض")

# ٧ ─────────────────────────────────────────────────────────────────────────
mk = rd(B / "app/api/v1/endpoints/market.py")
check('key = f"{tenant_prefix()}indices:{active_pid()}"' in mk and 'return "" if not uid else f"u{int(uid)}:"' in ten,
      "٧ مفتاحُ بذرة «المؤشّرات» في الملفّ المشترك يحمل بادئةَ الحساب — والمالكُ بلا بادئة (مفاتيحُه كما كانت)")

# ٣–٦ حيّ ─────────────────────────────────────────────────────────────────────
port, host = os.environ.get("SP_PG_PORT"), os.environ.get("SP_PG_HOST")
if not port:
    print("SKIP ٣–٥ السيناريو الحيّ على Postgres (عيّن SP_PG_PORT و SP_PG_HOST)")
else:
    dbn = "sp_d879g"

    def sql(q, d="postgres"):
        return subprocess.run(["psql", "-h", host, "-p", port, "-U", "sp", "-d", d, "-qAt", "-c", q], capture_output=True, text=True)

    for d in (dbn, f"{dbn}_u2", f"{dbn}_u3"):
        sql(f"DROP DATABASE IF EXISTS {d} WITH (FORCE)")
    sql(f"CREATE DATABASE {dbn}")
    work = Path(tempfile.mkdtemp())
    script = r'''
import asyncio, json, os, httpx
R = {}
async def main():
    from app.core.database import init_db
    await init_db()
    from main import app
    t = httpx.ASGITransport(app=app)
    H = lambda tok: {"Authorization": f"Bearer {tok}"}
    async with httpx.AsyncClient(transport=t, base_url="http://x") as c:
        G = lambda p, tok=None: c.get("/api/v1" + p, headers=H(tok) if tok else {})
        P = lambda p, j, tok=None, ip="1.1.1.1": c.post("/api/v1" + p, json=j, headers={**(H(tok) if tok else {}), "X-Forwarded-For": ip})
        own = (await P("/auth/login", {"username": "d7m", "password": "pw-one"})).json()["data"]["access_token"]
        await P("/cash/deposit", {"amount": 12345}, own)
        await P("/companies", {"symbol": "1120", "name_ar": "الراجحي"}, own)
        await P("/settings/profile", {"name": "المالك"}, own)
        await c.put("/api/v1/market/drawings/2222", json={"items": [{"k": "owner-line"}]}, headers=H(own))
        await P("/settings/project-start", {"start_date": "2020-01-01"}, own)
        snap = lambda r: (r.json() or {}).get("data")
        R["own0"] = {"cash": snap(await G("/cash", own)), "companies": len(snap(await G("/companies", own)) or []),
                     "profile": snap(await G("/settings/profile", own)), "draw": snap(await G("/market/drawings/2222", own)),
                     "start": snap(await G("/settings/project-start", own))}
        # ٤ التسجيلُ مغلق ⇒ مرفوض
        await P("/auth/accounts/config", {"signup_open": False}, own)
        R["closed_status"] = snap(await G("/auth/signup-status"))
        R["closed_signup"] = (await P("/auth/signup", {"email": "zed1@example.com", "password": "secret-88"}, ip="9.9.9.1")).status_code
        await P("/auth/accounts/config", {"signup_open": True, "max_members": 1}, own)
        R["trap"] = (await P("/auth/signup", {"email": "bot1@example.com", "password": "secret-88", "website": "http://spam"}, ip="9.9.9.2")).status_code
        r = await P("/auth/signup", {"email": "guest1@example.com", "password": "secret-88", "display_name": "ضيف"}, ip="9.9.9.3")
        R["signup"] = r.status_code
        mem = r.json()["data"]["access_token"]
        R["full_status"] = snap(await G("/auth/signup-status"))
        R["full_signup"] = (await P("/auth/signup", {"email": "guest2@example.com", "password": "secret-88"}, ip="9.9.9.4")).status_code
        await P("/auth/accounts/config", {"max_members": 5}, own)
        R["rate"] = [(await P("/auth/signup", {"email": "x", "password": "short"}, ip="9.9.9.5")).status_code for _ in range(4)]
        # ٣ العزل
        R["mem0"] = {"cash": snap(await G("/cash", mem)), "companies": snap(await G("/companies", mem)),
                     "profile": snap(await G("/settings/profile", mem)), "draw": snap(await G("/market/drawings/2222", mem)),
                     "start": snap(await G("/settings/project-start", mem)), "portfolios": len(snap(await G("/portfolios", mem)) or [])}
        await P("/cash/deposit", {"amount": 500}, mem)
        await P("/companies", {"symbol": "2222", "name_ar": "أرامكو"}, mem)
        await P("/settings/profile", {"name": "الضيف"}, mem)
        await c.put("/api/v1/market/drawings/2222", json={"items": [{"k": "guest-line"}]}, headers=H(mem))
        R["wl_add"] = (await P("/market/watchlist", {"symbol": "2222"}, mem)).status_code
        R["wl_mem"] = [x.get("symbol") for x in (snap(await G("/market/watchlist", mem)) or [])]
        R["wl_own"] = [x.get("symbol") for x in (snap(await G("/market/watchlist", own)) or [])]
        R["mem1"] = {"cash": snap(await G("/cash", mem)), "companies": [x.get("symbol") for x in snap(await G("/companies", mem)) or []],
                     "profile": snap(await G("/settings/profile", mem)), "draw": snap(await G("/market/drawings/2222", mem))}
        R["denied"] = {p: (await G(p, mem)).status_code for p in ("/market/saqr", "/ai/status", "/library", "/backups",
                                                                   "/auth/accounts", "/settings/integrations")}
        # لوحةُ المالك والعرض
        acc = snap(await G("/auth/accounts", own))
        uid = [a["id"] for a in acc["accounts"] if a["username"] == "guest1"][0]
        st = acc["accounts"][-1].get("stats", {})
        R["panel"] = {"used": acc["used"], "portfolios": st.get("portfolios"), "transactions": st.get("transactions"),
                      "db": (st.get("db_bytes") or 0) > 0, "open_now": acc["signup_open_now"]}
        before = (await G("/auth/accounts", own)).json()["data"]["accounts"][-1]["last_login_at"]
        v = snap(await P(f"/auth/accounts/{uid}/view", {}, own))["access_token"]
        R["view"] = {"cash": snap(await G("/cash", v)), "write": (await P("/cash/deposit", {"amount": 1}, v)).status_code,
                     "me": snap(await G("/auth/me", v))}
        after = (await G("/auth/accounts", own)).json()["data"]["accounts"][-1]["last_login_at"]
        from app.core import sessions as S
        R["view_trace"] = {"last_login_same": before == after,
                           "sessions_of_guest": sum(1 for x in S.list_sessions() if x.get("user") == "guest1")}
        # كلمةُ المرور من المالك ⇒ تسقط جلساتُ الضيف فوراً
        R["pw"] = (await P(f"/auth/accounts/{uid}/password", {"new_password": "brand-new-9"}, own)).status_code
        R["mem_after_pw"] = (await G("/cash", mem)).status_code
        mem = (await P("/auth/login", {"username": "guest1", "password": "brand-new-9"}, ip="7.7.7.7")).json()["data"]["access_token"]
        R["off"] = (await P(f"/auth/accounts/{uid}/active", {"active": False}, own)).status_code
        R["mem_after_off"] = (await G("/cash", mem)).status_code
        await P(f"/auth/accounts/{uid}/active", {"active": True}, own)
        # ٥ مهمّةٌ خلفيّةٌ لكلّ حساب — في قاعدته، ثمّ يعود التوجيه
        from app.core.database import run_for_members, db_route, AsyncSessionLocal
        from sqlalchemy import text
        seen = []
        async def job():
            async with AsyncSessionLocal() as d:
                seen.append((db_route(), (await d.execute(text("SELECT current_database()"))).scalar()))
        await run_for_members(job, "probe")
        async with AsyncSessionLocal() as d:
            R["bg"] = {"seen": seen, "after": db_route(), "main_after": (await d.execute(text("SELECT current_database()"))).scalar()}
        # الحذف
        R["del_bad"] = (await c.delete(f"/api/v1/auth/accounts/{uid}", params={"confirm": "nope"}, headers=H(own))).status_code
        R["del"] = (await c.delete(f"/api/v1/auth/accounts/{uid}", params={"confirm": "guest1"}, headers=H(own))).status_code
        R["files_gone"] = not os.path.exists(os.path.join(os.getcwd(), "users", f"u{uid}"))
        R["own1"] = {"cash": snap(await G("/cash", own)), "companies": len(snap(await G("/companies", own)) or []),
                     "profile": snap(await G("/settings/profile", own)), "draw": snap(await G("/market/drawings/2222", own)),
                     "start": snap(await G("/settings/project-start", own))}
    print("RESULT " + json.dumps(R, ensure_ascii=False, default=str))
asyncio.run(main())
'''
    env = dict(os.environ, DATABASE_URL=f"postgresql://sp@/{dbn}?host={host}&port={port}", APP_PASSWORD="pw-one",
               JWT_SECRET="d879-test", PYTHONPATH=str(B), SCHEDULER_ENABLED="false", TELEGRAM_ENABLED="false",
               SP_STATE_DIR=str(work), LASTGOOD_PATH=str(work / "lg.json"))
    pr = subprocess.run([sys.executable, "-c", script], cwd=str(work), env=env, capture_output=True, text=True, timeout=600)
    line = next((l for l in pr.stdout.splitlines() if l.startswith("RESULT ")), None)
    if not line:
        check(False, "٣ السيناريو الحيّ يعمل", (pr.stderr.strip().splitlines() or ["?"])[-1][:300])
    else:
        R = json.loads(line[7:])
        o0, o1, m0, m1 = R["own0"], R["own1"], R["mem0"], R["mem1"]
        check(o0 == o1 and o0["cash"]["total_cash"] == 12345 and o0["companies"] == 1 and o0["profile"]["name"] == "المالك"
              and o0["draw"] == [{"k": "owner-line"}],
              "٣ أرقامُ المالك وشركاتُه وملفُّه ورسومُه وبدايةُ مشروعه كما هي حرفاً بعد كلّ ما فعله الحسابُ الآخر وما فُعل به",
              f"{o0} ⇒ {o1}")
        check(m0["cash"]["total_cash"] == 0 and m0["companies"] == [] and m0["profile"]["name"] == "" and m0["draw"] == []
              and (m0["start"] or {}).get("start_date") in (None, "") and m0["portfolios"] == 1,
              "٣ الحسابُ الجديد يبدأ فارغاً: لا نقدَ المالك ولا شركاتِه ولا اسمَه ولا رسومَه ولا بدايةَ مشروعه — ومحفظةٌ واحدةٌ له", str(m0))
        check(m1["cash"]["total_cash"] == 500 and m1["companies"] == ["2222"] and m1["profile"]["name"] == "الضيف"
              and m1["draw"] == [{"k": "guest-line"}],
              "٣ وما يكتبه في قاعدته ومجلّده وحده", str(m1))
        check(R["wl_add"] == 200 and any(str(x).startswith("2222") for x in R["wl_mem"]) and not any(str(x).startswith("2222") for x in R["wl_own"]),
              "٣ وقائمةُ متابعته في قاعدته — لا تظهر في قائمة المالك", f"{R['wl_add']} · {R['wl_mem']} · {R['wl_own']}")
        check(all(v == 403 for v in R["denied"].values()), "٣ وما للمالك يُردّ عليه (403)", str(R["denied"]))
        check(R["panel"] == {"used": 1, "portfolios": 1, "transactions": 0, "db": True, "open_now": True},
              "٣ لوحةُ المالك ترى الحسابَ وأرقامَه (محافظُه ومعاملاتُه وحجمُ قاعدته)", str(R["panel"]))
        vw = R["view"]
        check(vw["cash"]["total_cash"] == 500 and vw["write"] == 403 and vw["me"]["view"] is True
              and R["view_trace"] == {"last_login_same": True, "sessions_of_guest": 1},
              "٣ العرض: المالكُ يرى حسابَه، والكتابةُ مرفوضة، ولا أثرَ عنده (لا جلسةَ تُضاف ولا «آخرُ دخول»)", f"{vw} · {R['view_trace']}")
        check(R["pw"] == 200 and R["mem_after_pw"] == 401 and R["off"] == 200 and R["mem_after_off"] == 401,
              "٣ كلمةُ مرورٍ جديدةٌ من المالك، أو الإيقاف ⇒ تسقط جلساتُ الحساب فوراً", f"pw={R['mem_after_pw']} off={R['mem_after_off']}")
        check(R["del_bad"] == 400 and R["del"] == 200 and R["files_gone"],
              "٣ الحذفُ يشترط كتابةَ الاسم، ثمّ يُزيل الحسابَ ومجلّدَه", f"{R['del_bad']} · {R['del']} · {R['files_gone']}")
        check(R["closed_status"] == {"open": False} and R["closed_signup"] == 403,
              "٤ التسجيلُ مغلق ⇒ الزرُّ غائبٌ والطلبُ مرفوض")
        check(R["signup"] == 200 and R["full_status"] == {"open": False} and R["full_signup"] == 403,
              "٤ واكتمالُ العدد يُغلقه وحده: يغيب الزرُّ ويُرفض التسجيل", f"{R['full_status']} · {R['full_signup']}")
        check(R["trap"] == 400 and R["rate"][-1] == 429, "٤ والفخُّ الخفيُّ يردّ الآليّ، والمحاولاتُ الكثيرةُ من عنوانٍ واحدٍ تُوقف", str(R["rate"]))
        bg = R["bg"]
        check(len(bg["seen"]) == 1 and bg["seen"][0][1] == f"{dbn}_u2" and bg["after"] is None and bg["main_after"] == dbn,
              "٥ المهمّةُ الخلفيّةُ لكلّ حسابٍ في قاعدته — ثمّ يعود التوجيهُ إلى الأصليّة", str(bg))
    # ٦ المسحُ الشامل — قاعدةٌ مستقلّة
    sweep = r'''
import asyncio, json, re, httpx
async def main():
    from app.core.database import init_db
    await init_db()
    from main import app
    from fastapi.routing import APIRoute
    from app.core.tenancy import member_allowed
    out = {}
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://x", timeout=60) as c:
        r = await c.post("/api/v1/auth/signup", json={"email": "sweep1@example.com", "password": "secret-88"}, headers={"X-Forwarded-For": "5.5.5.5"})
        H = {"Authorization": "Bearer " + r.json()["data"]["access_token"]}
        await c.post("/api/v1/cash/deposit", json={"amount": 1000}, headers=H)
        paths = set()
        for rt in app.routes:
            if isinstance(rt, APIRoute) and "GET" in rt.methods and member_allowed(rt.path) and not rt.path.startswith("/api/v1/market"):
                p = re.sub(r"\{[a-z_]*symbol[a-z_]*\}", "2222", rt.path)
                p = re.sub(r"\{[a-z_]*id[a-z_]*\}", "1", p)
                paths.add(re.sub(r"\{[^}]+\}", "x", p))
        for p in sorted(paths):
            try:
                out[p] = (await c.get(p, headers=H)).status_code
            except Exception as e:
                out[p] = "EXC " + type(e).__name__
    print("RESULT " + json.dumps(out, ensure_ascii=False))
asyncio.run(main())
'''
    dbs = "sp_d879s"
    for d in (dbs, f"{dbs}_u2"):
        sql(f"DROP DATABASE IF EXISTS {d} WITH (FORCE)")
    sql(f"CREATE DATABASE {dbs}")
    w2 = Path(tempfile.mkdtemp())
    env2 = dict(env, DATABASE_URL=f"postgresql://sp@/{dbs}?host={host}&port={port}", SP_STATE_DIR=str(w2), LASTGOOD_PATH=str(w2 / "lg.json"))
    p2 = subprocess.run([sys.executable, "-c", sweep], cwd=str(w2), env=env2, capture_output=True, text=True, timeout=900)
    l2 = next((l for l in p2.stdout.splitlines() if l.startswith("RESULT ")), None)
    sw = json.loads(l2[7:]) if l2 else {}
    bad = {k: v for k, v in sw.items() if not (isinstance(v, int) and v < 500)}
    check(len(sw) >= 40 and not bad, f"٦ مسحٌ شامل: {len(sw)} صفحةً مفتوحةً للعضو تعمل على قاعدته الفارغة — بلا خطأ خادمٍ واحد",
          json.dumps(bad, ensure_ascii=False)[:300] if bad else ((p2.stderr.strip().splitlines() or ["?"])[-1][:300] if not sw else ""))
    for d in (dbs, f"{dbs}_u2"):
        sql(f"DROP DATABASE IF EXISTS {d} WITH (FORCE)")
    subprocess.run(["rm", "-rf", str(w2)])

    r = sql(f"SELECT count(*) FROM pg_database WHERE datname LIKE '{dbn}_u%'")
    check(r.stdout.strip() == "0", "٣ وقاعدةُ الحساب المحذوف أُزيلت من الخادم", r.stdout.strip())
    for d in (dbn, f"{dbn}_u2", f"{dbn}_u3"):
        sql(f"DROP DATABASE IF EXISTS {d} WITH (FORCE)")
    subprocess.run(["rm", "-rf", str(work)])

print("\nالنتيجة:", "نظيف ✔" if not fail else "عطب ✖")
sys.exit(fail)

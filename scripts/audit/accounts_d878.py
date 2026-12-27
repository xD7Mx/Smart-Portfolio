#!/usr/bin/env python3
"""حارسُ D878: واجهةُ الزائر والحساباتُ المتعدّدة (المرحلة الأولى).

المالك 2026-12-02: «أريد المحفظة بواجهةٍ للزوّار سادة فقط، وفي الزاوية زرُّ تسجيل دخولٍ فقط، ولا يوجد تسجيلٌ جديد لأنّ
المشروع خاصّ — ثمّ تكون متعدّدةَ الحسابات، البدايةُ اثنان وأنا الرئيسيّ»، و«باسم التطبيق وشعاره، محترمة واحترافية،
ولا يفهمها الدخلاء». والعطبُ الذي كُشف في الطريق: نقطتا الملفّ الشخصيّ والصورة كانتا **عامّتين** لشاشة القفل —
فكلُّ زائرٍ للعنوان كان يقرأ اسمَ المالك ويرى صورتَه، ووصفُ الصفحة يقول «Investment Management» و«لسوق الأسهم السعودي».

  ١ لا يُقرأ قبل الدخول شيءٌ عن المالك: الملفُّ والصورة خلف الدخول، وشاشةُ الدخول لا تطلبهما
  ٢ لا تسجيلَ جديد: لا نقطةَ ولا زرَّ يُنشئ حساباً — والمالكُ وحده يُنشأ تلقائياً
  ٣ الصفحةُ العامّة صامتة: لا وصفَ في الصفحة ولا في بيانَي التطبيق، ولا فهرسة (‏robots)
  ٤ الواجهة: الاسمُ والشعارُ وزرُّ الدخول — بألوان الرموز، وبحركةٍ تسكن لمن طلب تقليلها
  ٥ الصلاحيات: ‏require_owner يردّ العضوَ (403) ويقبل توكنَ المالك القديم (لا تسقط جلستُه يومَ النشر)
  ٦ حيّ على Postgres: إنشاءُ المالك بكلمة مروره القائمة مرّةً واحدة، والدخولُ بالاسم، والعضوُ، والموقوفُ، وتغييرُ كلمة المرور

    SP_PG_PORT=55432 SP_PG_HOST=/var/tmp/sppg python3 scripts/audit/accounts_d878.py
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
B, F = ROOT / "backend", ROOT / "frontend"
fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {detail}" if detail and not ok else ""))


def rd(p):
    return Path(p).read_text(encoding="utf-8")


st = rd(B / "app/api/v1/endpoints/settings.py")
au = rd(B / "app/api/v1/endpoints/auth.py")
core = rd(B / "app/core/auth.py")
users = rd(B / "app/core/users.py")
lp = rd(F / "src/pages/LoginPage.tsx")
css = rd(F / "src/styles/globals.css")
ix = rd(F / "index.html")

# ١ ─────────────────────────────────────────────────────────────────────────
pub = re.findall(r'@public_router\.(?:get|post|put|delete)\("([^"]+)"', st)
check('@router.get("/profile")' in st and '@router.get("/avatar")' in st and "/profile" not in pub and "/avatar" not in pub,
      "١ الملفُّ الشخصيّ والصورة خلف الدخول — لم يبقَ عامّاً في الإعدادات إلا", ", ".join(pub))
check(not re.search(r"profileApi|AvatarImg|settings/profile|settings/avatar|authApi\.me\b", lp) and lp.count("useQuery(") == 1
      and "authApi.signupStatus()" in lp,
      "١ وشاشةُ الدخول لا تطلب قبل الدخول إلا «أمفتوحٌ التسجيل؟» (‏D879) — لا اسمَ ولا صورة")

# ٢ ─────────────────────────────────────────────────────────────────────────
routes = re.findall(r'@router\.(?:get|post|put|delete|patch)\("([^"]+)"', au)
inserts = [p.relative_to(ROOT).as_posix() for p in (B / "app").rglob("*.py")
           if re.search(r"INSERT INTO users\b|User\(\s*username", p.read_text(encoding="utf-8"))]
# ‏D879 (المالك 2026-12-02): «زرُّ إنشاء حسابٍ على اليسار يختفي عند اكتمال العدد تلقائياً» — فالتسجيلُ صار بأمره:
# نقطتُه الوحيدةُ ‏/signup، والإنشاءُ في users.py وحده (‏create_member بحدّه، وensure_owner حين يخلو الجدول)
public_create = [r for r in routes if re.search(r"regist|signup|sign-up|create", r)]
check(sorted(public_create) == ["/signup", "/signup-status"] and inserts == ["backend/app/core/users.py"]
      and "async def ensure_owner" in users and "if n:\n        return" in users and "async def create_member" in users,
      "٢ التسجيلُ من نقطةٍ واحدة (‏/signup)، والإنشاءُ في users.py وحده", f"{routes} · {inserts}")
# ‏D892 (المالك 2026-12-03: «خلِّ التسجيلَ بالإيميل، ولو يبغى يرجع كلمةَ السرّ توصله على الإيميل كما هو معمولٌ به في
# الأعراف») — عدولٌ عن «لا استعادة»: صارت برابطٍ إلى البريد المؤكَّد، وحارسُها ‏email_auth_d892.py
check("{signupOpen && (" in lp and 'className="landing-signup"' in lp and 'className="landing-forgot"' in lp,
      "٢ وزرُّ «إنشاء حساب» يظهر متى فُتح التسجيل وحده — والاستعادةُ برابطٍ إلى البريد المؤكَّد (‏D892)")

# ٣ ─────────────────────────────────────────────────────────────────────────
mans = {m: json.loads(rd(F / "public" / m)) for m in ("manifest.webmanifest", "chart.webmanifest")}
robots = (F / "public/robots.txt").read_text(encoding="utf-8") if (F / "public/robots.txt").exists() else ""
check('name="description"' not in ix and 'name="robots" content="noindex' in ix
      and all("description" not in m for m in mans.values()) and re.search(r"(?m)^Disallow: /\s*$", robots),
      "٣ الصفحةُ العامّة صامتة: لا وصفَ (الصفحةُ والبيانان)، ولا فهرسةَ في محرّكات البحث")

# ٤ ─────────────────────────────────────────────────────────────────────────
# ‏D1190: قسمُ الواجهة وحده — كانت القطعةُ تمتدّ إلى آخر الملفّ فتحاسبها قواعدُ شاشاتٍ أخرى
land = css[css.find("واجهةُ الزائر"):]
land = land[:land.find("\n/* ══", 40)]
check("<Logo size={88} />" in lp and ">المحفظة الذكية<" in lp and "تسجيل الدخول" in lp
      and 'className="landing-signin"' in lp and "margin-inline-end: auto" in land and "margin-inline-start: auto" not in land,
      "٤ الواجهة: الشعارُ والاسمُ وزرُّ الدخول في الزاوية اليمنى (بأمر المالك) — لا غير")
check(not re.search(r"#[0-9a-fA-F]{3,8}\b", lp) and not re.search(r"#(?!000\b)[0-9a-fA-F]{3,8}\b", land.split("@media (prefers-reduced-motion")[0])
      and "html.light .landing" in land,
      "٤ وألوانُها من الرموز في المظهرين — لا قيمةَ ثابتة")
rm = land[land.find("@media (prefers-reduced-motion: reduce)"):]
check("animation: none" in rm and ".landing-mark .lg-bar" in rm and "transition-duration" in rm and "@keyframes landing-rise" in land,
      "٤ والحركةُ هويّة (أعمدةُ الشعار تنهض، واللوحةُ تنزلق) — وتسكن لمن طلب تقليلها")
check('autoComplete="username"' in lp and 'autoComplete="current-password"' in lp and 'autoCapitalize="none"' in lp
      and "اسمُ المستخدم أو كلمةُ المرور غير صحيحة" in lp and "اسمُ المستخدم أو كلمةُ المرور غير صحيحة" in au,
      "٤ الاسمُ وكلمةُ المرور بحقلين يعرفهما مدير كلمات المرور — والخطأُ رسالةٌ واحدة لا تكشف أيَّهما")

# ٥ ─────────────────────────────────────────────────────────────────────────
ro = core[core.find("async def require_owner("):]
check('if u["role"] != "owner"' in ro and "HTTP_403_FORBIDDEN" in ro
      and 'role = payload.get("role") or ("owner" if sub == "owner" else "member")' in core,
      "٥ ‏require_owner يردّ غيرَ المالك (403)، والتوكنُ القديم (‏sub=owner) للمالك")

# ٦ ─────────────────────────────────────────────────────────────────────────
port, host = os.environ.get("SP_PG_PORT"), os.environ.get("SP_PG_HOST")
if not port:
    print("SKIP ٦ السيناريو الحيّ على Postgres (عيّن SP_PG_PORT و SP_PG_HOST)")
else:
    db = "sp_d878"
    for q in (f"DROP DATABASE IF EXISTS {db}", f"CREATE DATABASE {db}"):
        subprocess.run(["psql", "-h", host, "-p", port, "-U", "sp", "-d", "postgres", "-qc", q], capture_output=True)
    tmp = tempfile.mkdtemp()
    script = r'''
import asyncio, json, sys
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials as HC
async def main():
    from app.core.database import init_db, AsyncSessionLocal
    from app.core import auth as A, users as U
    from app.api.v1.endpoints import auth as E
    from sqlalchemy import text
    R = {}
    body = lambda r: r if isinstance(r, dict) else json.loads(r.body)
    await init_db(); await init_db()                                     # مرّتان: لا يتكرّر المالك
    async with AsyncSessionLocal() as d:
        R["rows"] = [tuple(r) for r in (await d.execute(text("SELECT username, role, is_active FROM users"))).all()]
    class Req:
        def __init__(s):
            s.headers = {}; s.client = type("C", (), {"host": "10.0.0.%d" % len(R)})()
            s.url = type("U", (), {"path": "/api/v1/portfolio/summary"})(); s.method = "GET"
    async def login(u, p):
        try:
            r = await E.login(E.LoginRequest(username=u, password=p), Req())
            return body(r)["data"]["access_token"]
        except HTTPException as e:
            return "REJ%d:%s" % (e.status_code, e.detail)
    async def owner_ok(tok):
        try:
            await A.require_owner(HC(scheme="Bearer", credentials=tok)); return "OK"
        except HTTPException as e:
            return "REJ%d" % e.status_code
    async def auth_ok(tok):
        try:
            await A.require_auth(Req(), HC(scheme="Bearer", credentials=tok)); return A.current_user()
        except HTTPException as e:
            return "REJ%d" % e.status_code
        finally:
            from app.core.database import set_db_route
            set_db_route(None)                       # طلبٌ واحدٌ انتهى — التوجيهُ لا يمتدّ إلى ما بعده (في الخادم: سياقُ كلِّ طلبٍ مستقلّ)
    import jwt
    claims = lambda t: jwt.decode(t, A.settings.JWT_SECRET, algorithms=[A.ALGORITHM])
    t1 = await login("d7m", "pw-one")
    R["owner_claims"] = {k: claims(t1).get(k) for k in ("sub", "role", "un")} if not t1.startswith("REJ") else t1
    R["case"] = not (await login("  D7M ", "pw-one")).startswith("REJ")
    R["legacy_login"] = not (await login("", "pw-one")).startswith("REJ")
    R["wrong_pw"] = await login("d7m", "nope")
    A._login_attempts.clear()
    R["no_user"] = await login("ghost", "pw-one")
    A._login_attempts.clear()
    R["owner_gate"] = await owner_ok(t1)
    R["legacy_token_gate"] = await owner_ok(A.create_access_token())
    async with AsyncSessionLocal() as d:                              # العضو: يُنشأ هنا مباشرةً (التسجيلُ نفسُه في ‏accounts_d879)
        s, h = U.new_secret("pw-member")
        await d.execute(text("INSERT INTO users (username, role, pw_salt, pw_hash, is_active) VALUES ('guest', 'member', :s, :h, true)"), {"s": s, "h": h})
        await d.commit()
    tm = await login("guest", "pw-member")
    R["member_claims"] = {k: claims(tm).get(k) for k in ("role", "un")} if not tm.startswith("REJ") else tm
    R["member_gate"] = await owner_ok(tm)
    a = await auth_ok(tm)
    R["member_auth"] = a.get("role") if isinstance(a, dict) else a
    async with AsyncSessionLocal() as d:
        await d.execute(text("UPDATE users SET is_active = false WHERE username = 'guest'")); await d.commit()
    R["inactive"] = await login("guest", "pw-member")
    A._login_attempts.clear()
    await auth_ok(t1)
    R["me"] = body(await E.me())["data"]
    await A.require_owner(HC(scheme="Bearer", credentials=t1))
    r = await E.change_password(E.ChangePasswordRequest(current_password="pw-one", new_password="pw-three"), Req())
    R["chg"] = body(r).get("message")
    R["after_new"] = not (await login("d7m", "pw-three")).startswith("REJ")
    R["after_old"] = (await login("d7m", "pw-one"))[:6]
    R["file_synced"] = A.verify_password("pw-three")
    R["old_session"] = await owner_ok(t1)                               # رفعُ الحقبة يُسقط ما صدر قبل التغيير
    print("RESULT " + json.dumps(R, ensure_ascii=False, default=str))
asyncio.run(main())
'''
    over = r'''
import asyncio, json, os
async def main():
    from app.core import auth as A
    os.makedirs(os.path.dirname(A._PWD_PATH), exist_ok=True)
    salt = "ab" * 16
    json.dump({"salt": salt, "hash": A._hash_password("pw-changed", salt)}, open(A._PWD_PATH, "w"))
    from app.core.database import init_db, AsyncSessionLocal
    from app.core import users as U
    await init_db()
    ok_new = await U.authenticate("d7m", "pw-changed")
    ok_env = await U.authenticate("d7m", "pw-one")
    print("RESULT " + json.dumps({"override": bool(ok_new), "env_rejected": ok_env is None}))
asyncio.run(main())
'''

    def run(code, dbname, sub):
        work = Path(tmp) / sub
        work.mkdir(parents=True, exist_ok=True)
        env = dict(os.environ, DATABASE_URL=f"postgresql://sp@/{dbname}?host={host}&port={port}", APP_PASSWORD="pw-one",
                   JWT_SECRET="d878-test-secret", PYTHONPATH=str(B), SCHEDULER_ENABLED="false", TELEGRAM_ENABLED="false")
        pr = subprocess.run([sys.executable, "-c", code], cwd=str(work), env=env, capture_output=True, text=True, timeout=300)
        line = next((l for l in pr.stdout.splitlines() if l.startswith("RESULT ")), None)
        return (json.loads(line[7:]) if line else None), pr.stderr

    R, err = run(script, db, "a")
    if R is None:
        check(False, "٦ السيناريو الحيّ يعمل", (err.strip().splitlines() or ["?"])[-1][:300])
    else:
        print("  ", R)
        check(R["rows"] == [["d7m", "owner", True]], "٦ المالكُ يُنشأ وحده عند أوّل إقلاع (مرّتان ⇒ صفٌّ واحد) باسم d7m", str(R["rows"]))
        oc = R["owner_claims"]
        check(isinstance(oc, dict) and oc["role"] == "owner" and oc["un"] == "d7m" and str(oc["sub"]).isdigit()
              and R["case"] and R["legacy_login"],
              "٦ الدخولُ بالاسم وكلمة المرور القائمة نفسِها — بلا تفريقٍ بين الحروف، والواجهةُ القديمة (كلمةُ المرور وحدها) للمالك", str(oc))
        same = "اسمُ المستخدم أو كلمةُ المرور غير صحيحة"
        check(R["wrong_pw"] == f"REJ401:{same}" and R["no_user"] == f"REJ401:{same}",
              "٦ كلمةُ مرورٍ خاطئة واسمٌ غيرُ موجود: الردُّ نفسُه حرفاً (لا يُعرف أيُّ الاسمين موجود)", f"{R['wrong_pw']} · {R['no_user']}")
        check(R["owner_gate"] == "OK" and R["legacy_token_gate"] == "OK",
              "٦ المالكُ يمرّ من باب الحسّاس — وتوكنُه القديم (قبل الحسابات) يمرّ أيضاً: لا تسقط جلستُه يومَ النشر")
        mc = R["member_claims"]
        check(isinstance(mc, dict) and mc == {"role": "member", "un": "guest"} and R["member_gate"] == "REJ403" and R["member_auth"] == "member",
              "٦ العضوُ يدخل التطبيق — ويُردّ عن كلّ ما هو للمالك وحده (403)", f"{mc} · {R['member_gate']}")
        check(R["inactive"] == f"REJ401:{same}", "٦ والحسابُ الموقوف لا يدخل ولو صحّت كلمةُ مروره", R["inactive"])
        check(R["me"].get("username") == "d7m" and R["me"].get("role") == "owner", "٦ ‏/auth/me يعرف صاحبَ الجلسة", str(R["me"]))
        check(R["after_new"] and R["after_old"] == "REJ401" and R["file_synced"] and R["old_session"] == "REJ401",
              "٦ تغييرُ كلمة المرور: الجديدةُ تفتح والقديمةُ لا، وملفُّ الاحتياط معها، والجلساتُ السابقة تسقط",
              f"new={R['after_new']} old={R['after_old']} file={R['file_synced']} session={R['old_session']}")
    db2 = db + "b"
    for q in (f"DROP DATABASE IF EXISTS {db2}", f"CREATE DATABASE {db2}"):
        subprocess.run(["psql", "-h", host, "-p", port, "-U", "sp", "-d", "postgres", "-qc", q], capture_output=True)
    R2, err2 = run(over, db2, "b")
    check(R2 == {"override": True, "env_rejected": True},
          "٦ ومالكٌ غيّر كلمةَ مروره سابقاً (‏auth.json): حسابُه يُنشأ بها هي لا بكلمة البيئة", str(R2 or err2.strip()[-300:]))
    for d in (db, db2):
        subprocess.run(["psql", "-h", host, "-p", port, "-U", "sp", "-d", "postgres", "-qc", f"DROP DATABASE IF EXISTS {d}"],
                       capture_output=True)

print("\nالنتيجة:", "نظيف ✔" if not fail else "عطب ✖")
sys.exit(fail)

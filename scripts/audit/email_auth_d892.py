#!/usr/bin/env python3
"""حارسُ D892 · D899: التسجيلُ بالبريد، وتأكيدُه، واستعادةُ كلمة المرور برابطٍ إليه — تحت سقوفٍ لا تُتجاوز.

المالك 2026-12-03: «خلِّ التسجيلَ بالإيميل، ولو يبغى يرجع كلمةَ السرّ توصله على الإيميل كما هو معمولٌ به في الأعراف»،
ثمّ «اجعلها من أمازون، ونريد وضعَ حدٍّ لها حتى لا يستغلّها أحدٌ ويرفع التكلفةَ عليّ».

  ١ حيّ: التسجيلُ بالبريد يُنشئ الحساب (واسمُه مشتقٌّ منه) ويرسل رابطَ تأكيد؛ والبريدُ نفسُه ثانيةً يُرفض؛ والدخولُ بالبريد
  ٢ حيّ: «نسيت» لبريدٍ غيرِ مؤكَّدٍ لا يرسل رابطاً (ويُبلَّغ المالك)، وبعد التأكيد يرسل — والردُّ واحدٌ لكلّ ما يُكتب
  ٣ حيّ: الرابطُ يعيّن كلمةً جديدةً لمرّةٍ واحدة، وتسقط القديمةُ وجلساتُ الحساب؛ وكلمةٌ قصيرةٌ لا تحرقه؛ والمنتهي يُرفض
  ٤ حيّ: المالكُ بلا بريدٍ مؤكَّدٍ يصله الرابطُ على تلغرام، وبه يعيّن كلمته وتسقط كلُّ جلساته
  ٥ حيّ: السقوف — سقفُ الموقع اليوميّ يوقف الإرسالَ ويُبلَّغ المالكُ مرّةً، وللعنوان مهلة، و«نسيت» من الجهاز الواحد 429 بعد ثلاث
  ٦ حيّ: الرمزُ لا يُحفظ نصّاً، ورابطُ المالك لعضوٍ من لوحة الحسابات يعمل، ولا يناله عضو
  ٧ حيّ: ‏D899 — كلمةُ المرور الحاليّة الخاطئة عند التغيير 400 لا 401 (الواجهةُ تُخرج صاحبَ الجلسة عند 401)
  ٨ ساكن: الإرسالُ مشفَّر، ولا عنوانَ ولا سرَّ في السجلّ، والإعداداتُ مُعلنةٌ في config (‏.env يرفض المجهول)

    SP_PG_PORT=55432 SP_PG_HOST=/var/tmp/sppg python3 scripts/audit/email_auth_d892.py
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
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {detail}" if detail else ""))


# ٨ ساكن
mailer = (B / "app/services/mailer.py").read_text(encoding="utf-8")
cfg = (B / "app/core/config.py").read_text(encoding="utf-8")
logs = [l for l in mailer.splitlines() if "logger." in l]
check("s.starttls(context=ctx)" in mailer and "SMTP_SSL" in mailer
      and not any(re.search(r"\{(to|msg|settings\.SMTP_PASSWORD|settings\.SMTP_USER)", l) for l in logs)
      and all(k in cfg for k in ("SMTP_HOST:", "SMTP_PORT:", "SMTP_USER:", "SMTP_PASSWORD:", "MAIL_FROM:", "PUBLIC_URL:",
                                   "MAIL_DAILY_CAP:", "MAIL_MONTHLY_CAP:")),
      "٨ الإرسالُ مشفَّر (‏STARTTLS أو TLS)، ولا يُكتب في السجلّ عنوانٌ ولا سرّ، وإعداداتُه مُعلنةٌ في config")

# ٨ب ‏D901: المرسِلُ لا يتوقّف على قارئ ملفّ البيئة — قِيس: علامتا تنصيصٍ تصلان حرفيّاً فيصير العنوانُ عربيّاً ويرفع formataddr
#     استثناءً فلا تخرج رسالة (ويخرج الاستثناءُ من send التي وعدت ألّا ترفع). والإعدادُ يكتب عنواناً مجرّداً ويقيس المرسِلَ كما سيخرج.
_probe = r"""
import asyncio, json
from email.utils import parseaddr
from app.core.config import settings
from app.services import mailer as M
out = {}
for k, v in [("bare", "no-reply@mahfazati.org"), ("named", "المحفظة الذكية <no-reply@mahfazati.org>"),
             ("quoted", '"المحفظة الذكية <no-reply@mahfazati.org>"'), ("single", "'no-reply@mahfazati.org'"),
             ("garbage", "بريد بلا عنوان"), ("empty", "")]:
    settings.MAIL_FROM = v
    out[k] = list(M._sender())
sent = []
M._smtp_send = lambda msg: sent.append(str(msg["From"]))
M._take = lambda to: (True, "")
settings.MAIL_FROM = '"المحفظة الذكية <no-reply@mahfazati.org>"'
out["send_quoted"] = asyncio.run(M.send("a@example.com", "s", "t", "<p>t</p>"))
out["from_quoted"] = [parseaddr(x)[1] for x in sent]
def _down(msg):
    raise RuntimeError("smtp down")
M._smtp_send = _down
out["send_down"] = asyncio.run(M.send("b@example.com", "s", "t", "<p>t</p>"))
print("RESULT " + json.dumps(out, ensure_ascii=False))
"""
with tempfile.TemporaryDirectory() as _td:
    _pr = subprocess.run([sys.executable, "-c", _probe], cwd=_td, capture_output=True, text=True, timeout=300,
                         env=dict(os.environ, PYTHONPATH=str(B), DATABASE_URL="postgresql://sp@/sp_none?host=/nonexistent", APP_PASSWORD="pw-d901",
                                  JWT_SECRET="d901-test-secret-0123456789abcdef", SCHEDULER_ENABLED="false", TELEGRAM_ENABLED="false",
                                  SP_STATE_DIR=_td, LASTGOOD_PATH=os.path.join(_td, "lg.json"), BACKUP_DIR=os.path.join(_td, "b"),
                                  SMTP_HOST="smtp.invalid", SMTP_USER="u", SMTP_PASSWORD="p", MAIL_FROM="x", PUBLIC_URL="https://mahfazati.org"))
_line = next((l for l in _pr.stdout.splitlines() if l.startswith("RESULT ")), None)
_o = json.loads(_line[7:]) if _line else {}
_want = ["المحفظة الذكية", "no-reply@mahfazati.org"]
_ms = (ROOT / "scripts/ops/mail_setup.sh").read_text(encoding="utf-8")
check(bool(_o) and all(_o.get(k) == _want for k in ("bare", "named", "quoted", "single", "garbage", "empty"))
      and _o.get("send_quoted") is True and _o.get("from_quoted") == ["no-reply@mahfazati.org"] and _o.get("send_down") is False
      and '"MAIL_FROM": "no-reply@mahfazati.org"' in _ms and "mailer._sender()" in _ms and '"• المرسِل:"' in _ms,
      "٨ب ‏D901 المرسِلُ لا يتوقّف على قارئ ملفّ البيئة: بتنصيصٍ أو بدونه أو معطوباً يخرج no-reply@mahfazati.org باسم التطبيق، "
      "و‏send لا ترفع استثناءً، والإعدادُ يكتب عنواناً مجرّداً ويقيس المرسِلَ كما سيخرج",
      json.dumps(_o, ensure_ascii=False)[:300] if _o else (_pr.stderr.strip().splitlines() or ["?"])[-1][:300])

port, host = os.environ.get("SP_PG_PORT"), os.environ.get("SP_PG_HOST")
if not port:
    print("SKIP ١–٧ السيناريو الحيّ على Postgres (عيّن SP_PG_PORT و SP_PG_HOST)")
else:
    dbn = "sp_d892mail"

    def sql(q, d="postgres"):
        return subprocess.run(["psql", "-h", host, "-p", port, "-U", "sp", "-d", d, "-qAt", "-c", q], capture_output=True, text=True)

    sql(f"DROP DATABASE IF EXISTS {dbn} WITH (FORCE)")
    for r in sql(f"SELECT datname FROM pg_database WHERE datname LIKE '{dbn}_u%'").stdout.split():
        sql(f"DROP DATABASE IF EXISTS {r} WITH (FORCE)")
    sql(f"CREATE DATABASE {dbn}")
    work = Path(tempfile.mkdtemp())
    script = r'''
import asyncio, json, os, re, time
import httpx
async def main():
    from app.core.database import init_db
    await init_db()
    from app.services import market_data as MD
    async def fake_price(sym, *a, **k):
        return {"price": 10.0, "change": 0, "change_pct": 0}
    MD.market_service.get_price = fake_price
    from app.services import mailer as M
    from app.services.saqr_bot import bot
    MAILS, TG = [], []
    M._smtp_send = lambda msg: MAILS.append({"to": msg["To"], "subject": str(msg["Subject"]),
                                             "body": msg.get_body(preferencelist=("plain",)).get_content()})
    async def fake_send(text, keyboard=True, chat=None, menu=None):
        TG.append(text); return {"ok": True}
    bot.send = fake_send
    from app.core import auth_tokens as TK
    from main import app
    R = {}
    tok = lambda s: (re.search(r"token=([A-Za-z0-9_-]+)", s or "") or [None, None])[1]
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://x", timeout=120) as c:
        ipn = [0]
        def H(token=None, ip=None):
            ipn[0] += 1
            h = {"X-Real-IP": ip or f"198.51.100.{ipn[0]}"}
            if token: h["Authorization"] = f"Bearer {token}"
            return h
        own = (await c.post("/api/v1/auth/login", json={"username": "d7m", "password": "pw-d892mail"}, headers=H())).json()["data"]["access_token"]
        await c.post("/api/v1/auth/accounts/config", json={"signup_open": True, "max_members": 5}, headers=H(own))
        # ١ التسجيلُ بالبريد
        r = await c.post("/api/v1/auth/signup", json={"email": "Sara.M@Example.com", "password": "secret-892", "display_name": "سارة"}, headers=H())
        R["signup"] = r.status_code
        mt = (r.json().get("data") or {}).get("access_token")
        R["verify_mail"] = [m["to"] for m in MAILS if "تأكيد" in m["subject"]]
        me = (await c.get("/api/v1/auth/me", headers=H(mt))).json().get("data") or {}
        R["me1"] = [me.get("username"), me.get("email"), me.get("email_verified"), me.get("mail_ready")]
        R["dup"] = (await c.post("/api/v1/auth/signup", json={"email": "sara.m@example.com", "password": "secret-892x"}, headers=H())).status_code
        R["bad_email"] = (await c.post("/api/v1/auth/signup", json={"email": "not-an-email", "password": "secret-892x"}, headers=H())).status_code
        R["login_email"] = (await c.post("/api/v1/auth/login", json={"username": "SARA.M@example.com", "password": "secret-892"}, headers=H())).status_code
        # ٢ «نسيت» قبل التأكيد: لا رابطَ بالبريد، ويُبلَّغ المالك — والردُّ واحد
        n0, t0 = len(MAILS), len(TG)
        a = await c.post("/api/v1/auth/forgot", json={"username": "sara.m@example.com"}, headers=H())
        b = await c.post("/api/v1/auth/forgot", json={"username": "nobody@example.com"}, headers=H())
        d = await c.post("/api/v1/auth/forgot", json={"username": "ghost-user"}, headers=H())
        R["uniform"] = [x.status_code for x in (a, b, d)] + [len({x.json().get("message") for x in (a, b, d)})]
        R["unverified_no_mail"] = len(MAILS) == n0
        R["owner_told"] = any("sara.m" in t and "طلب استعادةَ" in t for t in TG[t0:])
        vt = tok(next((m["body"] for m in MAILS if "تأكيد" in m["subject"]), ""))
        R["verify"] = (await c.post("/api/v1/auth/verify-email", json={"token": vt}, headers=H())).status_code
        R["verify_again"] = (await c.post("/api/v1/auth/verify-email", json={"token": vt}, headers=H())).status_code
        R["verified"] = ((await c.get("/api/v1/auth/me", headers=H(mt))).json().get("data") or {}).get("email_verified")
        # مهلةُ العنوان (5 دقائق) تمنع رسالةً ثانيةً بُعيد رسالة التأكيد — فيُقدَّم الزمنُ في عدّاد البريد كأنّها مضت
        q = json.load(open(M._PATH)); q["addr"] = {k: [x - 400 for x in v] for k, v in (q.get("addr") or {}).items()}
        json.dump(q, open(M._PATH, "w"))
        n1 = len(MAILS)
        await c.post("/api/v1/auth/forgot", json={"username": "sara.m@example.com"}, headers=H())
        rm = MAILS[n1:] if len(MAILS) > n1 else []
        # ‏D905: عنوانُ رسالة الاستعادة «إعادة تعيين كلمة المرور — …» (باحترافية الشركات) — فتُعرف بـ«كلمة المرور»
        R["reset_mail"] = [m["to"] for m in rm if "كلمة المرور" in m["subject"]]
        rt = tok(rm[0]["body"]) if rm else None
        # ٣ الرابط
        R["check"] = ((await c.get("/api/v1/auth/reset/check", params={"token": rt}, headers=H())).json().get("data") or {}).get("valid")
        R["short"] = (await c.post("/api/v1/auth/reset", json={"token": rt, "new_password": "short"}, headers=H())).status_code
        R["check_after_short"] = ((await c.get("/api/v1/auth/reset/check", params={"token": rt}, headers=H())).json().get("data") or {}).get("valid")
        R["reset"] = (await c.post("/api/v1/auth/reset", json={"token": rt, "new_password": "brand-new-892"}, headers=H())).status_code
        R["reuse"] = (await c.post("/api/v1/auth/reset", json={"token": rt, "new_password": "brand-new-893"}, headers=H())).status_code
        R["old_pw"] = (await c.post("/api/v1/auth/login", json={"username": "sara.m@example.com", "password": "secret-892"}, headers=H())).status_code
        R["new_pw"] = (await c.post("/api/v1/auth/login", json={"username": "sara.m", "password": "brand-new-892"}, headers=H())).status_code
        R["old_session"] = (await c.get("/api/v1/auth/me", headers=H(mt))).status_code
        uid = ((await c.get("/api/v1/auth/accounts", headers=H(own))).json()["data"]["accounts"])
        uid = next(x["id"] for x in uid if x["username"] == "sara.m")
        et = TK.issue(uid, "reset", email="sara.m@example.com")
        p = TK._PATH; dd = json.load(open(p)); [v.__setitem__("exp", time.time() - 5) for v in dd.values()]; json.dump(dd, open(p, "w"))
        R["expired"] = [((await c.get("/api/v1/auth/reset/check", params={"token": et}, headers=H())).json().get("data") or {}).get("valid"),
                        (await c.post("/api/v1/auth/reset", json={"token": et, "new_password": "brand-new-894"}, headers=H())).status_code]
        # ٦ لا يُحفظ نصّاً — ورابطُ المالك لعضو
        lt = TK.issue(uid, "reset_owner")
        R["plain_in_file"] = lt in open(TK._PATH).read()
        mt2 = (await c.post("/api/v1/auth/login", json={"username": "sara.m", "password": "brand-new-892"}, headers=H())).json()["data"]["access_token"]
        R["member_cant_link"] = (await c.post(f"/api/v1/auth/accounts/{uid}/reset-link", headers=H(mt2))).status_code
        lk = (await c.post(f"/api/v1/auth/accounts/{uid}/reset-link", headers=H(own))).json().get("data") or {}
        R["owner_link"] = [bool(lk.get("link", "").startswith("https://mahfazati.org/reset-password?token=")),
                           (await c.post("/api/v1/auth/reset", json={"token": tok(lk.get("link")), "new_password": "via-owner-892"}, headers=H())).status_code,
                           (await c.post("/api/v1/auth/login", json={"username": "sara.m", "password": "via-owner-892"}, headers=H())).status_code]
        # ٧ ‏D899
        mt3 = (await c.post("/api/v1/auth/login", json={"username": "sara.m", "password": "via-owner-892"}, headers=H())).json()["data"]["access_token"]
        R["d899"] = (await c.post("/api/v1/auth/change-password", json={"current_password": "wrong-one", "new_password": "whatever-892"}, headers=H(mt3))).status_code
        # ٤ المالكُ بلا بريد: الرابطُ على تلغرام
        t1 = len(TG)
        await c.post("/api/v1/auth/forgot", json={"username": "d7m"}, headers=H())
        ot = tok(next((t for t in TG[t1:] if "رابطُ استعادة" in t), ""))
        R["owner_tg"] = bool(ot)
        R["owner_reset"] = (await c.post("/api/v1/auth/reset", json={"token": ot, "new_password": "owner-new-892"}, headers=H())).status_code
        R["owner_new"] = (await c.post("/api/v1/auth/login", json={"username": "d7m", "password": "owner-new-892"}, headers=H())).status_code
        R["owner_old_session"] = (await c.get("/api/v1/auth/me", headers=H(own))).status_code
        # ٥ السقوف
        R["ip_limit"] = [(await c.post("/api/v1/auth/forgot", json={"username": f"x{i}@example.com"}, headers=H(ip="203.0.113.77"))).status_code for i in range(4)]
        R["gap"] = [await M.send("gap@example.com", "s", "t", "<p>t</p>"), await M.send("gap@example.com", "s", "t", "<p>t</p>")]
        u0 = M.usage()
        room = u0["day_cap"] - u0["day"]
        sent = [await M.send(f"cap{i}@example.com", "s", "t", "<p>t</p>") for i in range(room + 2)]
        await asyncio.sleep(0.3)                     # تنبيهُ السقف مهمّةٌ في الحلقة — تُعطى فرصتَها
        R["cap"] = [room, sum(sent), sent[-1], sum(1 for t in TG if "سقفَه" in t)]
    print("RESULT " + json.dumps(R, ensure_ascii=False, default=str))
asyncio.run(main())
'''
    env = dict(os.environ, DATABASE_URL=f"postgresql://sp@/{dbn}?host={host}&port={port}", APP_PASSWORD="pw-d892mail",
               JWT_SECRET="d892mail-test-secret-0123456789abcdef", PYTHONPATH=str(B), SCHEDULER_ENABLED="false",
               TELEGRAM_ENABLED="false", SP_STATE_DIR=str(work), LASTGOOD_PATH=str(work / "lg.json"),
               BACKUP_DIR=str(work / "backups"), SMTP_HOST="smtp.invalid", SMTP_USER="u", SMTP_PASSWORD="p",
               MAIL_FROM="المحفظة الذكية <no-reply@mahfazati.org>", PUBLIC_URL="https://mahfazati.org", MAIL_DAILY_CAP="12")
    pr = subprocess.run([sys.executable, "-c", script], cwd=str(work), env=env, capture_output=True, text=True, timeout=900)
    for r in sql(f"SELECT datname FROM pg_database WHERE datname LIKE '{dbn}%'").stdout.split():
        sql(f"DROP DATABASE IF EXISTS {r} WITH (FORCE)")
    line = next((l for l in pr.stdout.splitlines() if l.startswith("RESULT ")), None)
    if not line:
        check(False, "١ السيناريو الحيّ يعمل", (pr.stderr.strip().splitlines() or ["?"])[-1][:300])
    else:
        R = json.loads(line[7:])
        check(R["signup"] == 200 and R["verify_mail"] == ["sara.m@example.com"] and R["me1"][:3] == ["sara.m", "sara.m@example.com", False]
              and R["dup"] == 400 and R["bad_email"] == 400 and R["login_email"] == 200,
              "١ التسجيلُ بالبريد يُنشئ الحساب (اسمُه مشتقٌّ منه) ويرسل رابطَ تأكيد — والبريدُ نفسُه ثانيةً يُرفض، والدخولُ بالبريد",
              f"{R['signup']} · {R['verify_mail']} · {R['me1']} · مكرَّر {R['dup']} · معطوب {R['bad_email']} · دخول {R['login_email']}")
        check(R["uniform"] == [200, 200, 200, 1] and R["unverified_no_mail"] and R["owner_told"] and R["verify"] == 200
              and R["verify_again"] == 400 and R["verified"] is True and R["reset_mail"] == ["sara.m@example.com"],
              "٢ «نسيت» قبل التأكيد لا يرسل (ويُبلَّغ المالك) وبعده يرسل — والردُّ واحدٌ لمسجَّلٍ ومجهول، ورابطُ التأكيد لمرّة",
              f"ردود {R['uniform']} · قبل التأكيد بلا بريد {R['unverified_no_mail']} · المالك {R['owner_told']} · تأكيد {R['verify']}/{R['verify_again']} · بعده {R['reset_mail']}")
        check(R["check"] is True and R["short"] == 400 and R["check_after_short"] is True and R["reset"] == 200 and R["reuse"] == 400
              and R["old_pw"] == 401 and R["new_pw"] == 200 and R["old_session"] == 401 and R["expired"] == [False, 400],
              "٣ الرابطُ يعيّن كلمةً جديدةً لمرّةٍ واحدة — القديمةُ وجلساتُه تسقط، والقصيرةُ لا تحرقه، والمنتهي يُرفض",
              f"صالح {R['check']} · قصيرة {R['short']} ثمّ صالح {R['check_after_short']} · تعيين {R['reset']} · ثانيةً {R['reuse']} · "
              f"القديمة {R['old_pw']} · الجديدة {R['new_pw']} · الجلسة {R['old_session']} · منتهٍ {R['expired']}")
        check(R["owner_tg"] and R["owner_reset"] == 200 and R["owner_new"] == 200 and R["owner_old_session"] == 401,
              "٤ المالكُ بلا بريدٍ مؤكَّدٍ يصله الرابطُ على تلغرام — وبه يعيّن كلمته وتسقط كلُّ جلساته",
              f"{R['owner_tg']} · {R['owner_reset']} · {R['owner_new']} · الجلسةُ القديمة {R['owner_old_session']}")
        cap = R["cap"]
        check(R["ip_limit"] == [200, 200, 200, 429] and cap[1] == cap[0] and cap[2] is False and cap[3] == 1 and R["gap"] == [True, False],
              "٥ السقوف: الموقعُ يتوقّف عند سقفه اليوميّ ويُبلَّغ المالكُ مرّةً، وللعنوان مهلة، و«نسيت» من الجهاز الواحد 429 بعد ثلاث",
              f"الجهاز {R['ip_limit']} · المتبقّي {cap[0]} أُرسل {cap[1]} وبعده {cap[2]} · تنبيه {cap[3]} · المهلة {R['gap']}")
        check(R["plain_in_file"] is False and R["member_cant_link"] in (401, 403) and R["owner_link"] == [True, 200, 200],
              "٦ الرمزُ لا يُحفظ نصّاً — ورابطُ المالك لعضوٍ من لوحة الحسابات يعمل، ولا يناله عضو",
              f"نصّاً {R['plain_in_file']} · العضو {R['member_cant_link']} · المالك {R['owner_link']}")
        check(R["d899"] == 400, "٧ ‏D899: كلمةُ المرور الحاليّة الخاطئة عند التغيير 400 لا 401 — فلا تُخرج الواجهةُ صاحبَها", str(R["d899"]))

print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)

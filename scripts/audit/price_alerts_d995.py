#!/usr/bin/env python3
"""حارسُ D995: تنبيهاتُ السعر على الرسم وإشعارُ الجوال — المالك 2026-12-09:
«المؤشّرُ في نهايته زائدٌ كتريدنق فيو… تنبيهُ السعر — الهدف، الوقف — جرسُ إشعار… لا أريد التليجرام… نافذةٌ منبثقةٌ بعلامة إكس، وفي الوقت
نفسِه يصل للجوال كإشعارٍ منسدلٍ من الأعلى على الآيفون».

  ١ البنية: الفاحصُ كلَّ دقيقة مسجَّل، والعضوُ يصل إلى «alerts» في قاعدته، ولا تلغرامَ في مسار التنبيه، والإشعارُ مشفَّرٌ بلا تبعيّةٍ جديدة
  ٢ التشفير: ‏encrypt يطابق متّجهَ ‏RFC 8291 حرفاً، والرسالةُ يفكّها الجهازُ نفسُه؛ وتوقيعُ ‏VAPID يُتحقَّق بمفتاح الخادم العامّ
  ٣ لا يُرسل الخادمُ إلى أيّ عنوان: اشتراكٌ من خارج خدمات الإشعارات المعروفة يُرفض، والمنتهي (410) يُحذف
  ٤ حيّ على Postgres (عبر الواجهة البرمجية): تنبيهٌ فوق السعر «يصعد إليه» وتحته «يهبط إليه»؛ والفاحصُ يُطلقه مرّةً واحدةً حين يُعبَر
    (إشعارٌ في الجرس فئتُه price_alert تقرؤه النافذةُ المنبثقة، وجوالٌ وبريدٌ بحسب الاختيار — والبريدُ للمؤكَّد وحده)، ولا يُطلقه ثانيةً
  ٥ لكلّ حسابٍ تنبيهاتُه: العضوُ لا يرى تنبيهَ المالك، وفاحصُه يعمل في قاعدته
  ٦ بلا سعرٍ حيٍّ لا حكم: يبقى التنبيهُ قائماً

    SP_PG_PORT=55432 SP_PG_HOST=/var/tmp/sppg python3 scripts/audit/price_alerts_d995.py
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
    fail |= not ok
    print(f"{'PASS' if ok else 'FAIL'} {label}{' — ' + str(detail)[:400] if detail else ''}")


svc = (B / "app/services/price_alerts.py").read_text(encoding="utf-8")
sch = (B / "app/scheduler/scheduler.py").read_text(encoding="utf-8")
ten = (B / "app/core/tenancy.py").read_text(encoding="utf-8")
req = (B / "requirements.txt").read_text(encoding="utf-8")
check('add_job(job_price_alerts, CronTrigger(minute="*"), id="price_alerts"' in sch and '"alerts",' in ten
      and "telegram" not in svc.lower() and "pywebpush" not in req and "http_ece" not in req,
      "١ الفاحصُ كلَّ دقيقة مسجَّل، والعضوُ يصل إلى «alerts»، ولا تلغرامَ في مسار التنبيه، ولا تبعيّةَ جديدةً للإشعار")

sys.path.insert(0, str(B))
work = Path(tempfile.mkdtemp())
os.environ["LASTGOOD_PATH"] = os.path.join(str(work), "lastgood.json")   # المخزنُ المؤقّت قبل استيراد المحرّك (‏audit_sandbox)
os.environ.setdefault("SP_STATE_DIR", str(work))
os.chdir(work)
from cryptography.hazmat.primitives.asymmetric import ec                          # noqa: E402
from cryptography.hazmat.primitives import serialization, hashes                  # noqa: E402
from app.services import web_push as W                                            # noqa: E402
salt = W.b64u_dec("DGv6ra1nlYgDCS1FRnbzlw")
as_priv = ec.derive_private_key(int.from_bytes(W.b64u_dec("yfWPiYE-n46HLnH0KqZOF1fJJU3MYrct3AELtAQ-oRw"), "big"), ec.SECP256R1())
vec = W.encrypt(b"When I grow up, I want to be a watermelon",
                "BCVxsr7N_eNgVRqvHtD0zTZsEc6-VV-JvLexhqUzORcxaOzi6-AYWXvTBHm4bjyPjs7Vd8pZGH6SRpkNtoIAiw4", "BTBZMqHH6r4Tts7J_aSIgg",
                salt=salt, as_priv=as_priv)
EXPECT = ("DGv6ra1nlYgDCS1FRnbzlwAAEABBBP4z9KsN6nGRTbVYI_c7VJSPQTBtkgcy27mlmlMoZIIgDll6e3vCYLocInmYWAmS6TlzAC8wEqKK6PBru3jl7A_yl95bQpu6cVPTpK4M"
          "qgkf1CXztLVBSt2Ks3oZwbuwXPXLWyouBWLVWGNWQexSgSxsj_Qulcy4a-fN")
ua = ec.generate_private_key(ec.SECP256R1())
ua_pub = W.b64u(ua.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint))
auth = W.b64u(os.urandom(16))
msg = json.dumps({"title": "هدف 2222: 27.00"}, ensure_ascii=False).encode()
rt = W.decrypt(W.encrypt(msg, ua_pub, auth), ua, auth) == msg
hdr = W.vapid_header("https://web.push.apple.com/QGuQyavXutnMH")
tok = hdr.split("t=")[1].split(",")[0]
h64, c64, s64 = tok.split(".")
pub = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), W.b64u_dec(hdr.split("k=")[1]))
from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature  # noqa: E402
sig = W.b64u_dec(s64)
try:
    pub.verify(encode_dss_signature(int.from_bytes(sig[:32], "big"), int.from_bytes(sig[32:], "big")), f"{h64}.{c64}".encode(), ec.ECDSA(hashes.SHA256()))
    vok = json.loads(W.b64u_dec(c64))["aud"] == "https://web.push.apple.com"
except Exception:
    vok = False
check(W.b64u(vec) == EXPECT and rt and vok, "٢ التشفيرُ يطابق متّجهَ RFC 8291 حرفاً ويفكّه الجهازُ نفسُه، وتوقيعُ VAPID صحيحٌ بمفتاح الخادم العامّ",
      f"vector={W.b64u(vec) == EXPECT} roundtrip={rt} vapid={vok}")

good = {"endpoint": "https://web.push.apple.com/QGuQyavXutnMH", "keys": {"p256dh": ua_pub, "auth": auth}}
bad_hosts = ["https://evil.example.com/push", "http://web.push.apple.com/x", "https://web.push.apple.com.evil.io/x", "https://169.254.169.254/latest"]
rej = []
for u in bad_hosts:
    try:
        W.subscribe({"endpoint": u, "keys": good["keys"]})
        rej.append(False)
    except ValueError:
        rej.append(True)
n1 = W.subscribe(good, "iPhone")
import asyncio                                                                     # noqa: E402
calls = []


async def fake_send(sub, payload):
    calls.append(payload)
    return 410


W.send_one = fake_send
sent = asyncio.run(W.send_current({"title": "x", "body": "y", "url": "/"}))
check(all(rej) and n1 == 1 and sent == 0 and len(calls) == 1 and W.count() == 0,
      "٣ لا يُرسل الخادمُ إلى عنوانٍ من خارج خدمات الإشعارات المعروفة (ولا http ولا نطاقٍ مموَّه)، والاشتراكُ المنتهي (410) يُحذف",
      f"rejected={rej} subs={n1} sent={sent} left={W.count()}")

from app.services import mailer as M                                                # noqa: E402
from datetime import datetime as _dt, timezone as _tz                              # noqa: E402
M._PATH = str(work / "mail_quota.json")
_day, _mon = _dt.now(_tz.utc).strftime("%Y-%m-%d"), _dt.now(_tz.utc).strftime("%Y-%m")
M._save({"day": _day, "month": _mon, "day_n": int(M.settings.MAIL_DAILY_CAP) - M.ALERT_RESERVE_DAY, "month_n": 0, "addr": {}, "alert_addr": {}})
r_alert, r_auth = M._take("a@b.co", "alert"), M._take("a@b.co", "auth")
M._save({"day": _day, "month": _mon, "day_n": 0, "month_n": 0, "addr": {}, "alert_addr": {}})
r_run = [M._take("x@y.co", "alert")[0] for _ in range(M.ALERT_PER_ADDRESS_DAY + 1)]
r_auth2 = M._take("x@y.co", "auth")
check(r_alert == (False, "reserve") and r_auth[0] and r_run == [True] * M.ALERT_PER_ADDRESS_DAY + [False] and r_auth2[0],
      "٣ب بريدُ التنبيه لا يأخذ ما يُحفظ لرسائل الحساب (الاستعادة والتأكيد): يقف دون السقف اليوميّ بهامش، وحدُّه للعنوان مستقلٌّ لا يحجب الاستعادة",
      f"alert@reserve={r_alert} auth@reserve={r_auth} run={r_run.count(True)} auth_after={r_auth2}")

port, host = os.environ.get("SP_PG_PORT"), os.environ.get("SP_PG_HOST", "/var/tmp/sppg")
if not port:
    print("SKIP ٤–٦ السيناريو الحيّ على Postgres (عيّن SP_PG_PORT و SP_PG_HOST)")
else:
    dbn = "sp_d995g"

    def sql(q, d="postgres"):
        return subprocess.run(["psql", "-h", host, "-p", port, "-U", "sp", "-d", d, "-qAt", "-c", q], capture_output=True, text=True)

    for d in (dbn, f"{dbn}_u2"):
        sql(f"DROP DATABASE IF EXISTS {d} WITH (FORCE)")
    sql(f"CREATE DATABASE {dbn}")
    w2 = Path(tempfile.mkdtemp())
    script = r'''
import asyncio, json, httpx
from sqlalchemy import text
async def main():
    from app.core.database import init_db, engine
    await init_db()
    from main import app
    import app.services.price_alerts as PA, app.services.web_push as WP, app.services.mailer as M
    PX = {"2222.SR": 27.0}
    async def fake_price(sym): return PX.get(sym)
    PA._price = fake_price
    pushed, mailed = [], []
    async def fake_push(payload): pushed.append(payload); return 1
    WP.send_current = fake_push
    async def fake_mail(to, subject, txt, html, kind="auth"): mailed.append([to, kind, subject]); return True
    M.send = fake_mail
    R = {}
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://x", timeout=60) as c:
        H = lambda t: {"Authorization": f"Bearer {t}"}
        own = (await c.post("/api/v1/auth/login", json={"username": "d7m", "password": "pw-one"})).json()["data"]["access_token"]
        a = (await c.post("/api/v1/alerts", json={"symbol": "2222", "price": 27.5, "label": "target", "note": "اختراق"}, headers=H(own))).json()["data"]
        b = (await c.post("/api/v1/alerts", json={"symbol": "2222", "price": 26.0, "label": "stop"}, headers=H(own))).json()["data"]
        R["dirs"] = [a["dir"], b["dir"], a["symbol"]]
        R["list"] = len((await c.get("/api/v1/alerts?symbol=2222", headers=H(own))).json()["data"]["items"])
        R["bad"] = (await c.post("/api/v1/alerts", json={"symbol": "2222", "price": -1}, headers=H(own))).status_code
        PX["2222.SR"] = 27.2                                   # بينهما ⇒ لا شيء
        R["none"] = len(await PA.check_current({}))
        PX["2222.SR"] = 27.6                                   # عبر الهدف
        async with engine.begin() as m:                        # بريدُ المالك غيرُ مؤكَّدٍ بعد
            await m.execute(text("UPDATE users SET email = 'owner@example.com', email_verified_at = NULL WHERE role = 'owner'"))
        f1 = await PA.check_current({})
        R["fired1"] = [x["id"] == a["id"] for x in f1]
        R["mailed_unverified"] = len(mailed)
        PX["2222.SR"] = 25.9
        async with engine.begin() as m:
            await m.execute(text("UPDATE users SET email_verified_at = now() WHERE role = 'owner'"))
        f2 = await PA.check_current({})
        R["fired2"] = [x["id"] == b["id"] for x in f2]
        R["again"] = len(await PA.check_current({}))           # لا يُطلق ثانيةً
        R["pushed"] = len(pushed); R["mailed"] = mailed
        pops = (await c.get("/api/v1/alerts/popups", headers=H(own))).json()["data"]
        R["pops"] = [[p["extra"].get("label"), p["extra"].get("url"), "2222" in p["title"]] for p in pops]
        R["status"] = sorted(x["status"] for x in (await c.get("/api/v1/alerts?symbol=2222", headers=H(own))).json()["data"]["items"])
        await c.patch(f"/api/v1/notifications/{pops[0]['id']}/read", headers=H(own))
        R["pops_after_x"] = len((await c.get("/api/v1/alerts/popups", headers=H(own))).json()["data"])
        R["prefs"] = (await c.put("/api/v1/alerts/prefs", json={"email": False}, headers=H(own))).json()["data"]
        PX["2222.SR"] = 27.0
        c2 = (await c.post("/api/v1/alerts", json={"symbol": "2222", "price": 28.0}, headers=H(own))).json()["data"]
        PX.pop("2222.SR")                                        # ٦ بلا سعر
        R["noprice"] = [len(await PA.check_current({})), next(x["status"] for x in (await PA.list_alerts("2222"))["items"] if x["id"] == c2["id"])]
        R["del"] = (await c.delete(f"/api/v1/alerts/{c2['id']}", headers=H(own))).status_code
        # ٥ العضو
        r = await c.post("/api/v1/auth/signup", json={"email": "friend9@example.com", "password": "secret-88"}, headers={"X-Forwarded-For": "4.4.4.9"})
        mem = r.json()["data"]["access_token"]
        R["mem_sees"] = len((await c.get("/api/v1/alerts?symbol=2222", headers=H(mem))).json()["data"]["items"])
        PX["2222.SR"] = 27.0
        m1 = (await c.post("/api/v1/alerts", json={"symbol": "2222", "price": 27.3, "label": "alert"}, headers=H(mem))).json()["data"]
        R["own_sees_mem"] = any(x["id"] == m1["id"] for x in (await c.get("/api/v1/alerts?symbol=2222", headers=H(own))).json()["data"]["items"])
        PX["2222.SR"] = 27.4
        pushed.clear()
        R["all"] = await PA.check_all()
        R["mem_pops"] = len((await c.get("/api/v1/alerts/popups", headers=H(mem))).json()["data"])
        R["own_pops"] = len((await c.get("/api/v1/alerts/popups", headers=H(own))).json()["data"])
    print("RESULT " + json.dumps(R, ensure_ascii=False, default=str))
asyncio.run(main())
'''
    env = dict(os.environ, DATABASE_URL=f"postgresql://sp@/{dbn}?host={host}&port={port}", APP_PASSWORD="pw-one",
               JWT_SECRET="d995-test", PYTHONPATH=str(B), SCHEDULER_ENABLED="false", TELEGRAM_ENABLED="false",
               SP_STATE_DIR=str(w2), LASTGOOD_PATH=str(w2 / "lg.json"))
    pr = subprocess.run([sys.executable, "-c", script], cwd=str(w2), env=env, capture_output=True, text=True, timeout=600)
    line = next((l for l in pr.stdout.splitlines() if l.startswith("RESULT ")), None)
    if not line:
        check(False, "٤ السيناريو الحيّ يعمل", (pr.stderr.strip().splitlines() or ["?"])[-1][:300])
    else:
        R = json.loads(line[7:])
        check(R["dirs"] == ["up", "down", "2222.SR"] and R["list"] == 2 and R["bad"] == 422,
              "٤ تنبيهٌ فوق السعر «يصعد إليه» وتحته «يهبط إليه» (والرمزُ السعوديّ موحَّد)، وسعرٌ سالبٌ مرفوض", json.dumps({k: R[k] for k in ("dirs", "list", "bad")}))
        check(R["none"] == 0 and R["fired1"] == [True] and R["fired2"] == [True] and R["again"] == 0 and R["pushed"] == 2
              and R["mailed_unverified"] == 0 and len(R["mailed"]) == 1 and R["mailed"][0][1] == "alert" and R["mailed"][0][0] == "owner@example.com",
              "٤ب الفاحصُ يُطلق كلَّ تنبيهٍ مرّةً حين يُعبَر سعرُه (لا قبل ولا ثانيةً)، والجوالُ لكلٍّ منهما، والبريدُ للمؤكَّد وحده بعدّاد التنبيهات",
              json.dumps({k: R[k] for k in ("none", "fired1", "fired2", "again", "pushed", "mailed_unverified", "mailed")}, ensure_ascii=False))
        check(len(R["pops"]) == 2 and all(p[2] and p[1] == "/watchlist?s=2222&z=1" for p in R["pops"]) and {p[0] for p in R["pops"]} == {"target", "stop"}
              and R["status"] == ["triggered", "triggered"] and R["pops_after_x"] == 1 and {k: R["prefs"].get(k) for k in ("push", "email")} == {"push": True, "email": False},   # ‏D998 أضاف «color»
              "٤ج النافذةُ المنبثقةُ تقرأ ما انطلق (وفيه رابطُ الرسم ونوعُه)، وعلامةُ X تجعله مقروءاً فيغيب، والاختيارُ يُحفظ",
              json.dumps({k: R[k] for k in ("pops", "status", "pops_after_x", "prefs")}, ensure_ascii=False))
        check(R["mem_sees"] == 0 and not R["own_sees_mem"] and R["all"] >= 1 and R["mem_pops"] == 1 and R["own_pops"] == 1,
              "٥ لكلّ حسابٍ تنبيهاتُه: العضوُ لا يرى تنبيهَ المالك ولا العكس، والفاحصُ يعمل في قاعدة العضو فيظهر في نافذته وحدها",
              json.dumps({k: R[k] for k in ("mem_sees", "own_sees_mem", "all", "mem_pops", "own_pops")}))
        check(R["noprice"] == [0, "active"] and R["del"] == 200, "٦ بلا سعرٍ حيٍّ لا حكم — يبقى التنبيهُ قائماً؛ والحذفُ يعمل", json.dumps(R["noprice"]))
    for d in (dbn, f"{dbn}_u2"):
        sql(f"DROP DATABASE IF EXISTS {d} WITH (FORCE)")

print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)

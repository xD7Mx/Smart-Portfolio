#!/usr/bin/env python3
"""كاشفُ تسليم D892 على الخادم — قارئٌ فقط: لا يرسل بريداً ولا يُنشئ حساباً ولا يطبع عنواناً ولا سرّاً.

    docker exec sp_backend python /app/scripts/audit/deliver_d892_probe.py

  ١ جدولُ الحسابات فيه البريدُ وتأكيدُه وفهرسُه الفريد (بلا اعتبار الحالة)
  ٢ البريدُ الصادر: مهيّأٌ أم لا (نعم/لا وحدها) · وسقوفُه والمستهلَكُ اليوم
  ٣ عبر nginx: «نسيت» باسمين عشوائيّين يردّ الجملةَ نفسَها، ورابطٌ عشوائيٌّ «غيرُ صالح» وتعيينٌ به 400
  ٤ صفحتا الرابط تُخدَمان (‏/reset-password · ‏/verify-email)
"""
import asyncio
import json
import secrets
import sys
import urllib.error
import urllib.request

for _p in ("/app", "backend", "."):
    if _p not in sys.path:
        sys.path.insert(0, _p)
bad = 0


def say(ok, label, det=""):
    global bad
    bad += not ok
    print(f"{'✔' if ok else '✘'} {label}" + (f" — {det}" if det else ""))


def req(u, data=None, headers=None, t=20):
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, data=data, headers=headers or {}), timeout=t)
        return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")
    except Exception as e:                                       # noqa: BLE001
        return 0, str(e)[:120]


async def cols():
    from sqlalchemy import text
    from app.core.database import MainSessionLocal
    async with MainSessionLocal() as d:
        c = [r[0] for r in (await d.execute(text(
            "SELECT column_name FROM information_schema.columns WHERE table_name = 'users' AND column_name IN ('email','email_verified_at')")))]
        i = (await d.execute(text("SELECT indexdef FROM pg_indexes WHERE indexname = 'users_email_lower_uq'"))).scalar()
    return sorted(c), i or ""
c, idx = asyncio.run(cols())
say(c == ["email", "email_verified_at"] and "UNIQUE" in idx and "lower" in idx, "١ جدولُ الحسابات فيه البريدُ وتأكيدُه وفهرسُه الفريد",
    f"{c} · {'فهرسٌ فريد' if idx else 'بلا فهرس'}")

from app.services import mailer as M                              # noqa: E402
u = M.usage()
say(True, "٢ البريدُ الصادر", f"مهيّأ: {'نعم' if M.configured() else 'لا (ينتظر مهمّة mail_setup)'} · اليوم {u['day']}/{u['day_cap']} · الشهر {u['month']}/{u['month_cap']}")

base = next((x for x in ("http://sp_nginx", "http://nginx") if req(x + "/api/v1/health")[0] == 200), None)
say(bool(base), "٣ nginx يُصاب من داخل الخادم", base or "لا")
if base:
    J = {"Content-Type": "application/json"}
    r1 = req(base + "/api/v1/auth/forgot", json.dumps({"username": f"probe-{secrets.token_hex(5)}@example.invalid"}).encode(), J)
    r2 = req(base + "/api/v1/auth/forgot", json.dumps({"username": f"probe-{secrets.token_hex(5)}"}).encode(), J)
    m1, m2 = [(json.loads(x[1]).get("message") if x[0] == 200 else None) for x in (r1, r2)]
    ck = req(base + "/api/v1/auth/reset/check?token=" + secrets.token_urlsafe(24))
    rs = req(base + "/api/v1/auth/reset", json.dumps({"token": secrets.token_urlsafe(24), "new_password": "probe-" + secrets.token_hex(6)}).encode(), J)
    valid = (json.loads(ck[1]).get("data") or {}).get("valid") if ck[0] == 200 else "?"
    say(r1[0] == r2[0] == 200 and m1 == m2 and bool(m1) and valid is False and rs[0] == 400,
        "٣ «نسيت» يردّ الجملةَ نفسَها لكلّ ما يُكتب، والرابطُ العشوائيّ غيرُ صالحٍ وتعيينُه 400",
        f"{r1[0]}/{r2[0]} · متطابقة {m1 == m2} · فحص {valid} · تعيين {rs[0]}")
    pages = [req(base + p)[0] for p in ("/reset-password", "/verify-email")]
    say(pages == [200, 200], "٤ صفحتا الرابط تُخدَمان", str(pages))

print(f"\n{'✔ التسليمُ سليم' if not bad else f'✘ {bad} بندٌ لم يتحقّق'}")
sys.exit(1 if bad else 0)

#!/usr/bin/env python3
"""كاشفُ تسليم D893 · D894 على الخادم — قارئٌ فقط: لا يطبع سرّاً (نعم/لا وحدها)، ولا يمسّ حساباً حقيقيّاً.

    docker exec sp_backend python /app/scripts/audit/deliver_d894_probe.py

  ١ الأسرارُ ليست القيمَ الافتراضيّة المعروفة (‏JWT_SECRET · APP_PASSWORD) — نعم/لا وحدها
  ٢ عبر nginx كما يصل الزائر: ستُّ محاولاتِ دخولٍ باسمٍ لا وجود له وترويسةٍ تتبدّل — السادسةُ 429 (‏D893)
  ٣ من العنوان العامّ للخادم نفسِه: 8000 و3000 مغلقان، و443 مفتوح (يشمل جدارَ Lightsail)
  ٤ وثائقُ الواجهة البرمجيّة غيرُ معروضة (‏D894)
  ٥ الاستعادةُ بنسخة أمانٍ قبلها، ومجرى الأسعار بسقف — في الشفرة المحمّلة (‏D894)
"""
import inspect
import secrets
import socket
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


def req(u, data=None, headers=None, t=15):
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, data=data, headers=headers or {}), timeout=t)
        return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except Exception as e:                                       # noqa: BLE001
        return 0, str(e)[:120]


from app.core.config import settings                          # noqa: E402

jwt_ok = bool(settings.JWT_SECRET) and settings.JWT_SECRET != "change_this_jwt_secret" and len(settings.JWT_SECRET) >= 32
pw_ok = bool(settings.APP_PASSWORD) and settings.APP_PASSWORD != "change_this_password"
say(jwt_ok and pw_ok, "١ الأسرارُ ليست القيمَ الافتراضيّة",
    f"JWT_SECRET سليم: {'نعم' if jwt_ok else 'لا'} · APP_PASSWORD ليس الافتراضيّ: {'نعم' if pw_ok else 'لا'}")

base = next((u for u in ("http://sp_nginx", "http://nginx") if req(u + "/api/v1/health")[0] == 200), None)
say(bool(base), "٢ nginx يُصاب من داخل الخادم", base or "لا")
if base:
    who = "probe-" + secrets.token_hex(6)                           # اسمٌ لا وجود له — لا يمسّ حساباً
    codes = []
    for i in range(6):
        c, _ = req(base + "/api/v1/auth/login", data=('{"username":"%s","password":"x-%d"}' % (who, i)).encode(),
                   headers={"Content-Type": "application/json", "X-Forwarded-For": f"10.{i}.{i}.{i}"})
        codes.append(c)
    say(codes[:5] == [401] * 5 and codes[5] == 429, "٢ ترويسةٌ تتبدّل لا تتجاوز حدَّ المحاولات — السادسةُ 429", str(codes))
    say(all(req(base + p)[0] == 404 for p in ("/api/docs", "/api/openapi.json")),
        "٤ وثائقُ الواجهة البرمجيّة غيرُ معروضة", str([req(base + p)[0] for p in ("/api/docs", "/api/openapi.json")]))

pub = (req("https://checkip.amazonaws.com", t=10)[1] or "").strip()


def port_state(p):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(4)
    try:
        return "مفتوح" if s.connect_ex((pub, p)) == 0 else "مغلق"
    except socket.timeout:
        return "مغلق (مهلة)"
    except Exception as e:                                   # noqa: BLE001
        return f"؟ {type(e).__name__}"
    finally:
        s.close()


if pub.count(".") == 3:
    st = {p: port_state(p) for p in (8000, 3000, 443)}
    say(st[8000].startswith("مغلق") and st[3000].startswith("مغلق") and st[443] == "مفتوح",
        "٣ من العنوان العامّ: الخادمُ (8000) والواجهةُ (3000) مغلقان و443 مفتوح", str(st))
else:
    say(False, "٣ تعذّر معرفةُ العنوان العامّ", pub[:60])

from app.services import backup_service as BS, live_stream as LS  # noqa: E402
src = inspect.getsource(BS.restore_dump)
say("write_backup_file(db)" in src and src.index("write_backup_file(db)") < src.index("delete(AIResult)")
    and getattr(LS, "MAX_SUBS", None) and getattr(LS, "MAX_PER_IP", None),
    "٥ الاستعادةُ تكتب نسخةَ أمانٍ قبل الحذف · ومجرى الأسعار بسقف", f"سقف {getattr(LS, 'MAX_SUBS', None)}/{getattr(LS, 'MAX_PER_IP', None)}")

print(f"\n{'✔ التسليمُ سليم' if not bad else f'✘ {bad} بندٌ لم يتحقّق'}")
sys.exit(1 if bad else 0)

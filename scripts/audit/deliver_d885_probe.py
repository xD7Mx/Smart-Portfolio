#!/usr/bin/env python3
"""كاشفُ تسليم D883–D887 على الخادم — قارئٌ فقط: لا يكتب تقريراً ولا يمسّ حساباً، ولا يطبع سرّاً.

    docker exec sp_backend python /app/scripts/audit/deliver_d885_probe.py

  ١ القائمةُ البيضاء: التقريرُ اليوميّ والتقاريرُ لكلّ حساب، وتحليلُ الذكاء والمكتبةُ للمالك
  ٢ تقريرُ السوق وحده محمّلٌ (‏MARKET · compose_market) — وكم كُتب منه (معلومة)
  ٣ عبر nginx كما يصل الزائر: التقريرُ اليوميّ والتقاريرُ خلف الدخول (401)
  ٤ الواجهةُ المنشورة تحمل وسمَ صاحب الجهاز (‏D883) والترتيبَ الافتراضيّ الجديد (‏D886)
  ٥ وصفحةُ الإعدادات بأقسامها المجمَّعة (‏D888)
"""
import os
import re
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


def req(u, t=15):
    try:
        r = urllib.request.urlopen(u, timeout=t)
        return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except Exception as e:                                       # noqa: BLE001
        return 0, str(e)[:120]


from app.core.tenancy import member_allowed                    # noqa: E402
from app.services import research_desk as RD                   # noqa: E402

opened = {p: member_allowed(p) for p in ("/api/v1/market/research-desk", "/api/v1/reports")}
closed = {p: member_allowed(p) for p in ("/api/v1/ai/report", "/api/v1/library", "/api/v1/market/saqr")}
say(all(opened.values()) and not any(closed.values()), "١ التقريرُ اليوميّ والتقاريرُ لكلّ حساب — والذكاءُ والمكتبةُ وصقرُ للمالك", str({**opened, **closed}))
try:
    n_mk = len([f for f in os.listdir(os.path.join(RD._dir(), "reports")) if f.endswith(f"_{RD.MARKET}.json")])
except OSError:
    n_mk = 0
say(RD.MARKET == "market" and callable(getattr(RD, "compose_market", None)),
    "٢ تقريرُ السوق وحده محمّل", f"مكتوبٌ منه {n_mk} — يُكتب متى وُجد حسابٌ آخر · آخرُ جلسة {RD.latest_day() or 'لا'}")

base = next((u for u in ("http://sp_nginx", "http://nginx") if req(u + "/api/v1/health")[0] == 200), None)
say(bool(base), "٣ nginx يُصاب من داخل الخادم", base or "لا")
if base:
    codes = {p: req(base + p)[0] for p in ("/api/v1/market/research-desk", "/api/v1/reports")}
    say(all(c == 401 for c in codes.values()), "٣ التقريرُ اليوميّ والتقاريرُ خلف الدخول", str(codes))
    s, ix = req(base + "/")
    js = re.findall(r'src="(/assets/[^"]+\.js)"', ix)
    main_js = req(base + js[0])[1] if js else ""
    order = '["portfolio","market","watchlist","reports","ai","library","calculators","notifications","settings"]'
    say("sp_scope_user" in main_js and order in main_js, "٤ الواجهةُ المنشورة تحمل وسمَ صاحب الجهاز والترتيبَ الافتراضيّ الجديد",
        js[0] if js else "لا حزمة")
    # ‏D888: الإعداداتُ بأقسامٍ مجمَّعة — في قطعة صفحة الإعدادات
    chunks = sorted(set(re.findall(r'(SettingsPage-[\w-]+\.js)', ix + main_js)))
    body = "".join(req(base + "/assets/" + c)[1] for c in chunks[:3])
    say("set-nav" in body and "الربط والتنبيه" in body, "٥ صفحةُ الإعدادات المنشورة بأقسامها المجمَّعة (‏D888)", ", ".join(chunks) or "لا قطعة")

print(f"\n{'✔ التسليمُ سليم' if not bad else f'✘ {bad} بندٌ لم يتحقّق'}")
sys.exit(1 if bad else 0)

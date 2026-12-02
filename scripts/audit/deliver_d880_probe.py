#!/usr/bin/env python3
"""كاشفُ تسليم D880 على الخادم — قارئٌ فقط: لا ينسخ شيئاً ولا يكتب، ولا يطبع سرّاً.

    docker exec sp_backend python /app/scripts/audit/deliver_d880_probe.py

  ١ خدمةُ النسخ محمّلةٌ بجداولها، ولا تنسخ ملاحظاتِ المالك وتقاريرَه وقوائمَ متابعته
  ٢ عبر nginx كما يصل الزائر: نقطتا النسخ خلف الدخول (401)
  ٣ الواجهةُ المنشورة تحمل «نسخ محفظة إليه» في لوحة الحسابات
"""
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


def req(u, method="GET", t=15):
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, method=method, data=b"{}" if method == "POST" else None,
                                                          headers={"Content-Type": "application/json"}), timeout=t)
        return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except Exception as e:                                       # noqa: BLE001
        return 0, str(e)[:120]


from app.services import account_copy as AC                    # noqa: E402

say("transactions" in AC.COPY_TABLES and "dividends" in AC.COPY_TABLES
    and all(t not in AC.COPY_TABLES for t in ("notes", "reports", "watchlist", "watchlist_groups")),
    "١ خدمةُ النسخ بجداولها — ولا تنسخ ملاحظاتِ المالك وتقاريرَه وقوائمَ متابعته", f"{len(AC.COPY_TABLES)} جدولاً")

base = next((u for u in ("http://sp_nginx", "http://nginx") if req(u + "/api/v1/health")[0] == 200), None)
say(bool(base), "٢ nginx يُصاب من داخل الخادم", base or "لا")
if base:
    codes = {"source-portfolios": req(base + "/api/v1/auth/accounts/source-portfolios")[0],
             "copy": req(base + "/api/v1/auth/accounts/1/copy", "POST")[0]}
    say(all(c == 401 for c in codes.values()), "٢ نقطتا النسخ خلف الدخول", str(codes))
    s, ix = req(base + "/")
    js = re.findall(r'src="(/assets/[^"]+\.js)"', ix)
    main_js = req(base + js[0])[1] if js else ""
    chunks = sorted(set(re.findall(r'(SettingsPage-[\w-]+\.js)', ix + main_js)))
    body = "".join(req(base + "/assets/" + c)[1] for c in chunks[:3])
    say("نسخ محفظة إليه" in body, "٣ الواجهةُ المنشورة تحمل «نسخ محفظة إليه»", ", ".join(chunks) or "لا قطعةَ للإعدادات")

print(f"\n{'✔ التسليمُ سليم' if not bad else f'✘ {bad} بندٌ لم يتحقّق'}")
sys.exit(1 if bad else 0)

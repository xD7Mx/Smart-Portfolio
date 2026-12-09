#!/usr/bin/env python3
"""كاشفُ تسليم D995 على الخادم — قارئٌ فقط: لا يُنشئ تنبيهاً ولا مفتاحاً ولا يرسل إشعاراً.

    docker exec sp_backend python /app/scripts/audit/deliver_d995_probe.py

  ١ الخادم: خدمتا التنبيه والإشعار تُستوردان (‏cryptography حاضرة)، والفاحصُ كلَّ دقيقة مسجَّلٌ في المجدول، و«alerts» في قائمة العضو
  ٢ نقاطُ التنبيه خلف الدخول (‏401 بلا جلسة) — القائمة والنافذةُ المنبثقة ومفتاحُ الإشعار والاشتراك
  ٣ الواجهةُ المنشورة تحمل الزائدَ وقائمتَه ومحرّرَ الملاحظة والنافذةَ المنبثقة، و‏sw.js يعرض الإشعارَ ويفتح الرسمَ عند لمسه
"""
import re
import sys
import urllib.error
import urllib.request

sys.path.insert(0, "/app")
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


try:
    from app.services import price_alerts as PA, web_push as WP   # noqa: F401
    from app.core.tenancy import MEMBER_GROUPS
    import inspect
    from app.scheduler import scheduler as SCH
    src = inspect.getsource(SCH)
    say('id="price_alerts"' in src and "job_price_alerts" in src and "alerts" in MEMBER_GROUPS
        and WP.allowed_endpoint("https://web.push.apple.com/x") and not WP.allowed_endpoint("https://evil.example/x"),
        "١ الخادم: خدمتا التنبيه والإشعار تُستوردان، والفاحصُ كلَّ دقيقة في المجدول، و«alerts» للعضو، والإرسالُ لخدمات الإشعار وحدها")
except Exception as e:                                           # noqa: BLE001
    say(False, "١ الخادم: استيرادُ خدمتي التنبيه والإشعار", f"{type(e).__name__}: {str(e)[:160]}")

base = next((u for u in ("http://sp_nginx", "http://nginx") if req(u + "/api/v1/health")[0] == 200), None)
say(bool(base), "٢ nginx يُصاب من داخل الخادم", base or "لا")
if base:
    codes = {p: req(base + "/api/v1" + p, m)[0] for p, m in (("/alerts", "GET"), ("/alerts/popups", "GET"), ("/alerts/push/key", "GET"),
                                                              ("/alerts/push/subscribe", "POST"), ("/alerts", "POST"))}
    say(all(c == 401 for c in codes.values()), "٢ نقاطُ التنبيه خلف الدخول", str(codes))
    s, ix = req(base + "/")
    todo, seen, text = re.findall(r'/assets/[\w\-.]+\.(?:js|css)', ix), set(), ""
    while todo and len(seen) < 160:
        a = todo.pop()
        if a in seen:
            continue
        seen.add(a)
        st, body = req(base + a)
        if st != 200:
            continue
        text += body
        todo += ["/assets/" + x for x in re.findall(r'["\'/(]([\w\-.]+\.(?:js|css))["\')]', body) if not x.startswith("http")]
    for label, needle in (("٣ الزائدُ عند طرف المؤشّر", "pc-plus"), ("٣ قائمةُ الزائد", "pc-plus-pop"), ("٣ محرّرُ الملاحظة", "pc-note-ed"),
                          ("٣ النافذةُ المنبثقة بعلامة X", "al-pops"), ("٣ قراءةُ ما انطلق", "/alerts/popups"),
                          ("٣ «فعِّل إشعاراتِ هذا الجهاز»", "فعِّل إشعاراتِ هذا الجهاز")):
        say(needle in text, label, f"{len(seen)} ملفّاً")
    s, sw = req(base + "/sw.js")
    say(s == 200 and "showNotification" in sw and "notificationclick" in sw, "٣ ‏sw.js يعرض الإشعارَ ويفتح الرسمَ عند لمسه", f"HTTP {s}")

print(f"\n{'✔ التسليمُ سليم' if not bad else f'✘ {bad} بندٌ لم يتحقّق'}")
sys.exit(1 if bad else 0)

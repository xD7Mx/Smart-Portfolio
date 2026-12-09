#!/usr/bin/env python3
"""كاشفُ تسليم D998 على الخادم — قارئٌ فقط: لا يُنشئ تنبيهاً ولا خطّاً.

    docker exec sp_backend python /app/scripts/audit/deliver_d998_probe.py

  ١ الخادم: خدمةُ التنبيه تعرف موضعَ النصّ ولونَه وتصفّيهما
  ٢ نقاطُ التنبيه خلف الدخول (‏401 بلا جلسة)
  ٣ الواجهةُ المنشورة تحمل الزائدَ الرماديّ وخيارَ الخطّ وإعداداتِ الخط ولونَ التنبيهات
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
    from app.services import price_alerts as PA
    say(PA.HALIGN == ("right", "center", "left") and PA.VALIGN == ("above", "on", "below")
        and PA.clean_color("#f23645") == "#f23645" and PA.clean_color("red;x") == ""
        and "ha" in __import__("inspect").signature(PA.create).parameters,
        "١ الخادم: موضعُ النصّ ولونُه في خدمة التنبيه ومصفّيان")
except Exception as e:                                           # noqa: BLE001
    say(False, "١ الخادم: خدمةُ التنبيه", f"{type(e).__name__}: {str(e)[:160]}")

base = next((u for u in ("http://sp_nginx", "http://nginx") if req(u + "/api/v1/health")[0] == 200), None)
say(bool(base), "٢ nginx يُصاب من داخل الخادم", base or "لا")
if base:
    codes = {p: req(base + "/api/v1" + p, m)[0] for p, m in (("/alerts", "GET"), ("/alerts", "POST"))}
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
    for label, needle in (("٣ الزائدُ الرماديّ", "pc-plus-i"), ("٣ «خطٌّ أفقيّ» في قائمة الزائد", "pc-plus-line"),
                          ("٣ إعداداتُ الخط", "pc-line-ed"), ("٣ موضعُ النصّ", "pc-line-ha"),
                          ("٣ لونُ التنبيهات في إعدادات الرسم", "pc-alert-color"), ("٣ مؤشّرُ السحب", "ul-drag")):
        say(needle in text, label, f"{len(seen)} ملفّاً")

print(f"\n{'✔ التسليمُ سليم' if not bad else f'✘ {bad} بندٌ لم يتحقّق'}")
sys.exit(1 if bad else 0)

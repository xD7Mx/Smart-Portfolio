#!/usr/bin/env python3
"""كاشفُ تسليم ‏D1168 · ‏D1169 على الخادم — قراءةٌ فقط: هل وصلت البطاقةُ الثابتةُ وشعارُ الوسيط إلى الواجهة المنشورة، وهل يردّ الخادمُ شعاراتِ أصول محفظة صقر؟
ومقارنةُ الخطط من دفاتر الحساب التجريبيّ وحدَه (لا تُقرأ والأساسيُّ مربوط). لا يطبع رصيدَ الحساب."""
import re
import sys
import urllib.request

sys.path.insert(0, "/app")

bad = 0


def say(ok, label, det=""):
    global bad
    bad += not ok
    print(f"{'✔' if ok else '✘'} {label}" + (f" — {det}" if det else ""))


def req(u):
    try:
        r = urllib.request.urlopen(urllib.request.Request(u), timeout=15)
        return r.status, r.read(), r.headers.get("Content-Type", "")
    except Exception as e:                                       # noqa: BLE001
        return getattr(e, "code", 0), b"", type(e).__name__


base = next((u for u in ("http://sp_nginx", "http://nginx") if req(u + "/api/v1/health")[0] == 200), None)
say(bool(base), "الخادمُ يجيب من داخله", base or "لا")
if base:
    todo, seen, text = re.findall(r"/assets/[\w\-.]+\.(?:js|css)", req(base + "/")[1].decode("utf-8", "replace")), set(), ""
    while todo and len(seen) < 200:
        a = todo.pop()
        if a in seen:
            continue
        seen.add(a)
        st, body, _ = req(base + a)
        if st == 200:
            body = body.decode("utf-8", "replace")
            text += body
            todo += ["/assets/" + x for x in re.findall(r"[\w\-.]+\.(?:js|css)", body) if re.search(r"-[\w\-]{8}\.(?:js|css)$", x)]
    say("ibkr-mark" in text and "--ibkr-red" in text, "شعارُ الوسيط في الواجهة المنشورة", f"{len(seen)} ملفّاً")
    say("bkPulse" not in text and "--glass" in text, "لا نقاطَ تجري في البطاقة، والأيقونتان على زجاج زرّ «تحديث»")
    say("su-fic" in text and "su-co" in text, "محفظةُ صقر بشعاراتها وأيقوناتها")
    say("sqb-plans" in text, "لوحةُ «مقارنة الخطط» في الواجهة المنشورة")
    for s in ("%5EGSPC", "QQQ", "SPY", "TQQQ", "UPRO", "COIN", "NVDA"):
        st, body, kind = req(f"{base}/api/v1/market/logo/{s}")
        say(st == 200 and kind.startswith("image/") and len(body) > 100, f"شعار {s.replace('%5E', '^')}", f"{st} · {kind} · {len(body)} بايت")
try:
    from app.services import broker_plans as PL
    v = PL.view()
    say(v is None or len(v["rows"]) == 5, "مقارنةُ الخطط على الخادم", "الحسابُ الأساسيُّ مربوط فلا تُعرض" if v is None else f"من {v['start']} إلى {v['goal']}")
    for x in (v or {"rows": []})["rows"]:
        print("   ", x["key"], f"الرصيد {x['value']:.2f} · الربح {x['pl']:+.2f} · رابحة {x['wins']} من {x['n']} · مفتوحة {x['open']} · الدورة {x['cycle']} · لم يكفِها الرصيد {x['short']} · بلا نتيجة {x['unknown']}")
except Exception as e:                                           # noqa: BLE001
    say(False, "مقارنةُ الخطط على الخادم", f"{type(e).__name__}: {str(e)[:160]}")
print("النتيجة:", "سليم" if not bad else f"{bad} لم يجتز")

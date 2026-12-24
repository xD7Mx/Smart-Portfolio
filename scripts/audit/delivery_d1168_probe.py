#!/usr/bin/env python3
"""كاشفُ تسليم ‏D1168 على الخادم — قراءةٌ فقط: هل وصلت البطاقةُ الثابتةُ وشعارُ الوسيط إلى الواجهة المنشورة، وهل يردّ الخادمُ شعاراتِ أصول محفظة صقر؟
لا يقرأ الحسابَ ولا يطبع منه رقماً."""
import re
import urllib.request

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
    for s in ("%5EGSPC", "QQQ", "SPY", "TQQQ", "UPRO", "COIN", "NVDA"):
        st, body, kind = req(f"{base}/api/v1/market/logo/{s}")
        say(st == 200 and kind.startswith("image/") and len(body) > 100, f"شعار {s.replace('%5E', '^')}", f"{st} · {kind} · {len(body)} بايت")
print("النتيجة:", "سليم" if not bad else f"{bad} لم يجتز")

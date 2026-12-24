#!/usr/bin/env python3
"""كاشفُ تسليم ‏D1170 على الخادم — قراءةٌ فقط: هل وصلت لوحةُ الخطط إلى محفظة صقر، وهل دفاترُها من 250$، ومقارنتُها برصيد كلّ خطّةٍ عند الوسيط.
دفترُ محفظة صقر محاكاةٌ من مالٍ تجريبيّ، ولا يُقرأ هنا حسابُ الوسيط ولا رصيدُه."""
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
    say("su-plans" in text and "su-deals" in text and "su-exec" in text, "اللوحةُ وتفصيلُ الخطط في الواجهة المنشورة", f"{len(seen)} ملفّاً")
    say("sqb-plans" in text and "ibkr-mark" in text, "وشاشةُ الوسيط كما هي")
try:
    from app.services import broker_plans as PL
    from app.services import saqr_plans as SP
    from app.services import saqr_trader as T
    st = T.load("own" if T.has_own() else "us")
    v = SP.view(st)
    keys = sorted(r["key"] for r in (v or {"plans": {"rows": []}})["plans"]["rows"])
    say(keys == ["fast", "flow", "green", "hunt", "own", "red"], "خططُ محفظة صقر على الخادم", "تعمل" if st.get("on") else "صقر موقوف")
    by = {r["key"]: r for r in (PL.view() or {"rows": []})["rows"]}
    for x in (v or {"plans": {"rows": []}})["plans"]["rows"]:
        print("   ", x["key"], f"الرصيد {x['value']:.2f} · الربح {x['pl']:+.2f} · رابحة {x['wins']} من {x['n']} · مفتوحة {x['open']} · عند الوسيط {by[x['key']]['value']:.2f}" if x["key"] in by else f"الرصيد {x['value']:.2f}")
    from app.scheduler import scheduler as S
    say(callable(getattr(S, "_saqr_plans", None)), "والخطواتُ في أعمال المجدول")
except Exception as e:                                           # noqa: BLE001
    say(False, "خططُ محفظة صقر على الخادم", f"{type(e).__name__}: {str(e)[:160]}")
print("النتيجة:", "سليم" if not bad else f"{bad} لم يجتز")

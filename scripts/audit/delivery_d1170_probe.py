#!/usr/bin/env python3
"""كاشفُ تسليم ‏D1170 و‏D1171 و‏D1172 على الخادم — قراءةٌ فقط: هل وصلت لوحةُ الخطط إلى محفظة صقر، وهل دفاترُها من 250$، ومقارنتُها برصيد كلّ خطّةٍ عند الوسيط.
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
    say(all(x in text for x in ("su-side", "su-archive", "sqb-archive", "sj-deal", "المضاربة اليومية", "تنبيهات الراصد")) and not any(x in text for x in ("su-pick", "الترشيحات قبل الجلسات", "راصد العقود", "الجاهزية للحساب الأساسي")),
        "محفظةُ صقر الجديدةُ في الواجهة المنشورة: جهةُ السوق، وبطاقةُ الصفقة المشتراة وحدَها، والأرشيف (‏D1232)")
    say("sqb-plans" in text and "ibkr-mark" in text, "وشاشةُ الوسيط كما هي")
    say(all(x in text for x in ("إدارة المخاطر", "الوقف المتحرك", "عدد العقود", "sq-risk", "su-aim-edit", "sq-each", "stp-b")) and "su-goals2" not in text, "وإدارةُ المخاطر بعدد العقود، والأهدافُ الثلاثةُ تُعدَّل في الواجهة المنشورة (‏D1233 · ‏D1236 · ‏D1237 · ‏D1240 · ‏D1241)")
try:
    from app.services import broker_plans as PL
    from app.services import saqr_plans as SP
    from app.services import saqr_trader as T
    st = T.load("own" if T.has_own() else "us")
    v = SP.view(st)
    from app.services import plan_gate as PG
    P, B = (v or {"plans": {"rows": [], "past": []}})["plans"], PL.view() or {"rows": [], "past": []}
    say(bool(PG.ARCHIVED) and {k for k in PG.RECORD if PG.allowed(k)} == {"day"}, "الخططُ السابقةُ في الأرشيف ولا تشتري، والعاملُ المضاربةُ اليومية وحدَها (‏D1232)", "تعمل" if st.get("on") else "صقر موقوف")
    say(all(r["key"] == "own" or r["open"] for r in P["rows"] + B["rows"]), "ولا سطرَ لخطّةٍ سابقةٍ إلا بمركزٍ لم يُحسم", {"صقر": [r["key"] for r in P["rows"]], "الوسيط": [r["key"] for r in B["rows"]]})
    for nm, x in (("محفظة صقر", P), ("الوسيط", B)):
        for r in x["rows"] + x["past"]:
            print("   ", nm, r["key"], f"الربح {r['pl']:+.2f} · رابحة {r['wins']} من {r['n']} · مفتوحة {r['open']}" + (f" · الرصيد {r['value']:.2f}" if r.get("value") is not None else ""))
    from app.services import broker_big as BG
    from app.services import broker_fast as FA
    from app.services import saqr_replay as RP
    from app.services import saqr_spread as SS
    say([round(BG.share(w), 2) for w in (250, 500, 1000, 5000, 10000)] == [.85, .6, .4, .2, .1], "وتقلّ حصّةُ الصفقة كلّما كبر الرصيد (‏D1186)")
    wk = ((T.view("us") or {}).get("goals") or {}).get("week") or {}
    say(bool(wk.get("value")) and T.WEEK_STEP == 10, "وهدفُ الأسبوع في «الأهداف»", {k: wk.get(k) for k in ("value", "next", "was", "left")})
    from app.services import broker_hunt as HU
    live = [r["symbol"] for r in HU.load()["rows"] + SP.load("hunt")["rows"] if r["bk"]["state"] in ("new", "sent", "open", "exits", "open-noexit", "closing")]
    say(HU.OFF == "2026-12-25", "شراءُ عقود الرادار موقوفٌ في الموضعين", f"عقودٌ مفتوحةٌ تُتابَع: {len(live)}")
    say(SS.REACH == .05 and SS.market(7400.0, 12.0, 736, 1) == round(RP.ask(740.0, 736, 12.0, "C", 1) + .05, 2), "وحدُّ أمر عقدَي المؤشّر يبلغ سعرَ السوق")
    from app.services import broker_drill_idx as BX
    g = {"k": 741, "w": 1, "qty": 2, "cap": .85}
    say(callable(getattr(BX, "_ahead", None)) and callable(getattr(FA, "_chase", None)) and SS.chase(g, {"px": 7452.0, "vol": 11.0}, 250.0) > SS.chase(g, None, 250.0) == .85,
        "وما قد لا يُنفَّذ من أوامر الامتحان يخرج آخراً، وحدُّ أوامر الخطط يلحق بالمؤشّر (‏D1213)")
    from app.services import broker_single as SI
    from app.services import uoa as U
    say(BX.ROOM == .25 and (SI.NIGHT, SI.EARLY, SI.READ) == (6, 2, 4), "وحدُّ أمر الامتحان لا يعلو ثمنَه بأكثر من 25 سنتاً، ومن المفردة اثنان قبل الإغلاق بنصف ساعة (‏D1231)")
    say(set(U.today()) >= {"side", "call", "put"} and "pick" not in (T.view("us") or {}) and "daily" in (T.view("us") or {}), "وجهةُ السوق وحالُ المضاربة اليومية يصلان الشاشة (‏D1232)", U.today()["side"])
    n = ((T.view("us") or {}).get("settings") or {}).get("lots", "غائب")
    say(n is None or n in range(1, 7), "وعددُ العقود في إعدادات محفظة صقر (‏D1233)", "تلقائي" if n is None else n)
    k = (T.view("us") or {}).get("daily", {}).get("risk") or {}
    say(k.get("amount", 0) > 0 and k.get("loss", 0) > 0 and set(k.get("auto") or {}) == {"size", "cut", "trail"} and len(((T.view("us") or {}).get("goals") or {}).get("aims") or []) == 3, "وحاسبةُ الصفقة والأهدافُ الثلاثة تصلان الشاشة (‏D1236 · ‏D1237)", k)
    from app.scheduler import scheduler as S
    say(callable(getattr(S, "_saqr_plans", None)) and callable(getattr(S, "_goal_plan", None)) and callable(getattr(S, "_big_plan", None)) and callable(getattr(S, "_buy_plan", None)) and callable(getattr(S, "_pick", None)), "والخطواتُ في أعمال المجدول")
    say(callable(getattr(S, "job_day_trade", None)), "ومهمّةُ المضاربة اليومية في المجدول")
except Exception as e:                                           # noqa: BLE001
    say(False, "خططُ محفظة صقر على الخادم", f"{type(e).__name__}: {str(e)[:160]}")
print("النتيجة:", "سليم" if not bad else f"{bad} لم يجتز")

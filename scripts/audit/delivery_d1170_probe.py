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
    say("su-plans" in text and "su-deals" in text and "su-exec" in text and "عقدا المؤشر بهدف أسبوعي" in text and "عقد المؤشر المفرد" in text and "القاعدة الأكبر" not in text and "sqb-way" in text and "وتقل الحصة مع نموه" in text, "اللوحةُ وتفصيلُ الخطط في الواجهة المنشورة", f"{len(seen)} ملفّاً")
    say("sqb-plans" in text and "ibkr-mark" in text, "وشاشةُ الوسيط كما هي")
    say(all(x in text for x in ("sj-deal", "su-pick", "الترشيحات قبل الجلسات", "بعد تراجع السوق")) and "بعد ثلاثة أيام هبوط" not in text and "الجاهزية للحساب الأساسي" not in text, "وبطاقةُ العقد بخطواتها في الواجهة المنشورة (‏D1215)، وليلةُ التراجع باسمها (‏D1219)، ولا مسارَ جاهزيةٍ فيها (‏D1216)")
    say("عقد شركة بهدف" in text, "وعقدُ الشركات بهدف 50٪ في شاشة الوسيط (‏D1220)")
try:
    from app.services import broker_plans as PL
    from app.services import saqr_plans as SP
    from app.services import saqr_trader as T
    st = T.load("own" if T.has_own() else "us")
    v = SP.view(st)
    keys = sorted(r["key"] for r in (v or {"plans": {"rows": []}})["plans"]["rows"])
    say(keys == ["big", "buy", "goal", "own"], "خططُ محفظة صقر على الخادم: الناجحةُ وحدَها (‏D1185)", "تعمل" if st.get("on") else "صقر موقوف")
    by = {r["key"]: r for r in (PL.view() or {"rows": []})["rows"]}
    for x in (v or {"plans": {"rows": []}})["plans"]["rows"]:
        print("   ", x["key"], f"الرصيد {x['value']:.2f} · الربح {x['pl']:+.2f} · رابحة {x['wins']} من {x['n']} · مفتوحة {x['open']} · عند الوسيط {by[x['key']]['value']:.2f}" if x["key"] in by else f"الرصيد {x['value']:.2f}")
    from app.services import plan_gate as PG
    say({k for k in PG.RECORD if PG.allowed(k)} == {"big", "goal", "buy", "buy3", "rng", "dip"} and sorted(by) == ["big", "buy", "goal"], "وفي حساب الوسيط كذلك، والموقوفةُ سبع", sorted(by))
    from app.services import broker_cvd as CV
    from app.services import broker_flow as FL
    late = [f"{n}: {len(FL.load()['rows']) if n == 'flow' else len(CV.load()['rows']) + len(CV.load()['pairs'])}" for n in ("flow", "cvd")]
    print("    أوامرُ الدفاتر الموقوفة منذ بدايتها —", " · ".join(late))
    from app.services import broker_goal as GO
    from app.services import saqr_replay as RP
    from app.services import saqr_spread as SS
    for name, g in (("محفظة صقر", (v or {}).get("weekly")), ("الوسيط", GO.view())):
        m = (g or {}).get("week")
        say(bool(m) and g["start"] == 250 and .05 <= g["share"] <= .85 and abs(m["aim"] - round(m["base"] * 1.1, 2)) < .011, f"خطّةُ الأهداف · {name}", m and f"الرصيد {g['value']:.2f} · هدف الأسبوع {m['aim']:.2f} · يبقى {m['left']:.2f} · أوامر {len(g['rows'])} · {g['why'] or 'بلا سبب'}")
    from app.services import broker_big as BG
    from app.services import broker_fast as FA
    b = BG.view()
    say(bool(b) and b["start"] == 250 and (BG.SHARE, BG.DOWN) == (.85, .75) and "big" in by and "big" in SP.OWNER, "القاعدةُ الأكبر بـ85٪ · الوسيط ومحفظة صقر", b and f"الرصيد {b['value']:.2f} · الأسبوع {b['week']:+.2f}٪ · أوامر {len(b['rows'])} · {b['why'] or 'بلا سبب'}")
    from app.services import broker_buy as BU
    u = BU.view()
    g = BU.pick(250, 250, 7430.93, 11.2)
    say(bool(u) and u["start"] == 250 and u["rate"] == [1.4, 3.9] and (BU.size(-.01), BU.size(.01), BU.size(None)) == (1.0, .5, .5) and "buy" in SP.OWNER and bool((v or {}).get("buy")) and g and g["w"] == 0 and SS.order({"exp": "2026-12-29"}, {**g, "ref": "saqr:buy:x:in"})["sec"] == "BIN",
        "خطّةُ عقد الغد (‏D1205): شراءٌ بلا بيع عقد، ونصفُ المبلغ متى صعد مؤشّرُ الخوف (‏D1209) · الوسيط ومحفظة صقر", u and {**g, "الرصيد": u["value"], "السبب": u["why"]})
    up = [6000 + 5 * i for i in range(320)]
    say((BU.kind(up, 7450.0, 29.9), BU.kind(up, 7450.0, 30.0), BU.kind(up, 7450.0), BU.kind(up, 7700.0, 12.0)) == ("dip", None, None, "strong") and BU.pick(3000, 3000, 7450.0, 14.0, 0.0)["qty"] == 1, "وليلةُ تراجع السوق الصاعد، قوّتُه دون 30، بعقدٍ واحد (‏D1219)",
        {k: ((T.view("us") or {}).get("rng") or {}).get(k) for k in ("st", "weak")})
    say([round(BG.share(w), 2) for w in (250, 500, 1000, 5000, 10000)] == [.85, .6, .4, .2, .1] and len((b or {}).get("ladder") or []) == 5, "وتقلّ الحصّةُ كلّما كبر الرصيد (‏D1186)", b and b["share"])
    shown = [x and x.get("rate") for x in (b, (v or {}).get("big"))]
    say(shown == [[2.8, 6.7]] * 2, "النموُّ المعروضُ كما قيس مع أمر النهار (‏D1183) في الشاشتين", shown)
    aims = [x and x.get("aim") for x in (b, (v or {}).get("big"))]
    say(all(a and abs(a["value"] - x["value"] - a["left"]) < .011 and 0 < a["left"] <= x["value"] * .1001 for a, x in zip(aims, (b, (v or {}).get("big")))), "هدفُ الأسبوع بالدولار في الموضعين (‏D1179)", aims)
    wk = ((T.view("us") or {}).get("goals") or {}).get("week") or {}
    say(bool(wk.get("value")) and T.WEEK_STEP == 10 == round(100 * GO.GOAL), "وهدفُ الأسبوع في «الأهداف»", {k: wk.get(k) for k in ("value", "next", "was", "left")})
    say(BG.climbs({}) and not FA.climbs({"strong": True}) and (SS.climb({"est": 1.7, "w": 2, "cap": 1.8}, 290) or {}).get("start") == 1.6, "وأمرُ الليلة يبدأ دون السعر المحسوب ويرتفع إلى حدّه (‏D1178)")
    from app.services import broker_hunt as HU
    live = [r["symbol"] for r in HU.load()["rows"] + SP.load("hunt")["rows"] if r["bk"]["state"] in ("new", "sent", "open", "exits", "open-noexit", "closing")]
    say(HU.OFF == "2026-12-25", "شراءُ عقود الرادار موقوفٌ في الموضعين", f"عقودٌ مفتوحةٌ تُتابَع: {len(live)}")
    m = (T.view("us") or {}).get("rng") or {}
    say(True, "مستوى الإشارة القادمة", (m.get("next") or {}).get("line"))
    say(SS.REACH == .05 and SS.market(7400.0, 12.0, 736, 1) == round(RP.ask(740.0, 736, 12.0, "C", 1) + .05, 2), "وحدُّ أمر عقدَي المؤشّر يبلغ سعرَ السوق")
    from app.services import broker_drill_idx as BX
    g = {"k": 741, "w": 1, "qty": 2, "cap": .85}
    say(callable(getattr(BX, "_ahead", None)) and callable(getattr(FA, "_chase", None)) and SS.chase(g, {"px": 7452.0, "vol": 11.0}, 250.0) > SS.chase(g, None, 250.0) == .85,
        "وما قد لا يُنفَّذ من أوامر الامتحان يخرج آخراً، وحدُّ أوامر الخطط يلحق بالمؤشّر (‏D1213)")
    from app.services import broker_single as SI
    from app.services import uoa as U
    say(BX.ROOM == .25 and (SI.NIGHT, SI.EARLY, SI.READ) == (6, 2, 4), "وحدُّ أمر الامتحان لا يعلو ثمنَه بأكثر من 25 سنتاً، ومن المفردة اثنان قبل الإغلاق بنصف ساعة (‏D1231)")
    say(U.ODDS == (57, 635), "وجهةُ الراصد معها نسبةُ صوابها السابقة (‏D1230)", U.ODDS)
    from app.scheduler import scheduler as S
    say(callable(getattr(S, "_saqr_plans", None)) and callable(getattr(S, "_goal_plan", None)) and callable(getattr(S, "_big_plan", None)) and callable(getattr(S, "_buy_plan", None)) and callable(getattr(S, "_pick", None)), "والخطواتُ في أعمال المجدول")
    from app.services import saqr_pick as PK
    p, seen = PK.view(), T.view("us") or {}
    say("pick" in seen and p["need"] == 10, "العقدُ المرشّحُ يصل الشاشة (‏D1215)", f"كُتب {len(p['rows'])} · حُسم {p['n']} · أصاب {p['ok']}" + (f" · آخرُه {p['rows'][0]['k']} لجلسة {p['rows'][0]['exp']} كُتب {p['rows'][0]['at'][:16]}" if p["rows"] else ""))
    print("    المستوى الذي دونه ثالثُ يومٍ هابط:", (m.get("next") or {}).get("fall") or "لا")
except Exception as e:                                           # noqa: BLE001
    say(False, "خططُ محفظة صقر على الخادم", f"{type(e).__name__}: {str(e)[:160]}")
print("النتيجة:", "سليم" if not bad else f"{bad} لم يجتز")

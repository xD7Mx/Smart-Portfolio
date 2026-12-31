#!/usr/bin/env python3
"""حارسُ D1261 — إدارةُ المخاطر للمحفظة كلِّها بمفتاحٍ واحد (المالك 2026-12-31: «إدارة المخاطر اجعل لها زر تفعيل، عندما تكون مفعلة فهي تعمل بشكل عام لحماية رأس المال
للمحفظة بغض النظر عن المسار نفسه»).

  ١ المفتاح: مفعّلٌ ما لم يوقفه المالك، لمحفظة صقر الأمريكية وحدها، ويُسجَّل ما غُيّر
  ٢ موقوفة: كلُّ مسارٍ بقاعدته — وقاعدةُ المضاربة اليومية فيها وقفاها، وما ضبطه المالكُ يعود متى شُغّلت
  ٣ الحجم: لا تزيد صفقةُ أيّ مسارٍ على مبلغ الصفقة، ولا دفعاتُ الارتداد مجتمعةً، ولا كلفةُ النطاق على الخسارة المحدّدة
  ٤ البيع: وقفُ الخسارة والمتحرّكُ والهدفُ على مركز أيّ مسار — ولا يُباع عن المالك ما اشتراه أو ضبطه بنفسه، ولا يُباع مركزٌ رابحٌ لأنّ أسهمه قُسمت أو متوسّطَه نزل
  ٥ والبيعُ يصل إلى الوسيط بأسهمه، ولا يُعاد الشراءُ في يومه
  ٦ والامتحاناتُ والحسابُ الأساسيُّ خارجها · ٧ والواجهةُ تقول ما يحدث
"""
import asyncio
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d1261_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
from app.services import broker_big as BG           # noqa: E402
from app.services import saqr_day as DY             # noqa: E402
from app.services import saqr_range as RG           # noqa: E402
from app.services import saqr_risk as RK            # noqa: E402
from app.services import saqr_trader as T           # noqa: E402

src = lambda p: (ROOT / p).read_text(encoding="utf-8")                # noqa: E731
NY, UTC = ZoneInfo("America/New_York"), dt.timezone.utc
fail = 0


def check(ok, name, info=""):
    global fail
    print(("PASS " if ok else "FAIL ") + name + ("" if ok or info == "" else f" — {info}"))
    fail |= 0 if ok else 1


def book(cap=250.0, **kw):
    st = T.fresh(cap, True, "us")
    st["settings"] = {**(st.get("settings") or {}), **kw}
    return st


# ١ المفتاح
st = book()
said = [T.cfg(st)["guard"], T.apply_settings(st, {"guard": False}), RK.on(st), T.apply_settings(st, {"guard": True}), RK.on(st), T.apply_settings(st, {"guard": None})]
check(said == [True, ["إدارة المخاطر: موقوفة، وكل مسار بقاعدته"], False, ["إدارة المخاطر: مفعّلة على كل المسارات"], True, []] and RK.on(T.fresh(250.0, True, "us")), "١ مفعّلةٌ ما لم يوقفها المالك، وتُوقَف وتُشغَّل بمفتاحها", said)
bad = []
for m in ("lab", "sa"):
    x = T.fresh(1000.0, True, m)
    try:
        T.apply_settings(x, {"guard": True})
        bad.append(m)
    except ValueError:
        pass
    if RK.on(x) or RK.room(x) != float("inf"):
        bad.append((m, "on"))
was, T.main_book = T.main_book, lambda _s: True
if RK.on(book()) or RK.levels(book(), {"auto": True, "entry_px": 1.0}):
    bad.append("main")
T.main_book = was
check(not bad, "١ب ولمحفظة صقر الأمريكية على الحساب التجريبيّ وحدها", bad)

# ٢ موقوفة
SET = {"size": 80, "cut": 25, "trail": 20, "aim": 60, "lots": 2, "legs": [40, 80]}
st = book(300.0, **SET)
on_ = (DY.part(st), DY.rule(st), DY.setup(st)["half"], RK.own(st), DY.risk(st)["amount"], DY.risk(st)["loss"])
T.apply_settings(st, {"guard": False})
off = (DY.part(st), DY.rule(st), DY.setup(st)["half"], RK.own(st), DY.risk(st)["legs"], RK.room(st))
T.apply_settings(st, {"guard": True})
check(on_[:3] == (.8, {"cut": 25, "trail": 20, "aim": 60}, False) and on_[3] == SET and on_[4:] == (240.0, 60.0) and off == (BG.share(300.0), DY.AUTO, True, dict.fromkeys(RK.KEYS), None, float("inf")) and DY.AUTO["cut"] and DY.AUTO["trail"]
      and DY.rule(st) == on_[1], "٢ موقوفةٌ: قاعدةُ المضاربة المقيسةُ بوقفَيها، وما ضبطه المالكُ محفوظٌ يعود متى شُغّلت", (on_, off))

# ٣ الحجم
st = book(286.5, size=80, trail=20)
amount, worst = RK.room(st), RK.worst(st)
wide = {q: T.path_qty(st, q, 5000.0) for q in (.5, 1.1, 2.29, 2.3)}
T.cfg(st)
rich = book(5000.0, size=20, per_trade=1500)
seats = T.seats_budget(rich, 5000.0, .5, 2)
T.apply_settings(rich, {"guard": False})
free = T.seats_budget(rich, 5000.0, .5, 2)
check(round(amount, 2) == 229.2 == DY.risk(st)["amount"] and round(worst, 2) == 114.6 == DY.risk(st)["loss"] and wide == {.5: 4, 1.1: 2, 2.29: 1, 2.3: 0} and seats[1] == 1000.0 and free[1] == 1500.0,
      "٣ مبلغُ الصفقة على البطاقة هو حدُّ كلّ مسار، وخسارتُها على البطاقة هي حدُّ ما لا يُباع قبل حسمه", (amount, worst, wide, seats, free))

ns = {"__file__": str(ROOT / "scripts/audit/shares_d1098.py"), "__name__": "dip"}
_s = src("scripts/audit/shares_d1098.py")
exec(compile(_s[:_s.index("\n# ١\n")], "shares_d1098", "exec"), ns)      # الحسابُ الوهميُّ ومزادُه
acct, state, decide, settle, sync, at, RB = (ns[k] for k in ("acct", "state", "decide", "settle", "sync", "at", "RB"))


def dip(**kw):
    """مركزُ ارتدادٍ اشتُري في مزاد يوم 22 عبر الحساب."""
    A, st = acct(), state(**{"guard": True, **kw})
    decide(st)
    A.close(53.0)
    settle(st, px=53.0)
    return A, st, RB.pos_of(st)


A, st, p = dip()
A2, st2, p2 = dip(size=10)
A3, st3, p3 = dip(size=5)
A4, st4, p4 = dip(guard=False)
check(p and p2 and p["qty"] < p4["qty"] and p["plan"] == round(BG.share(1000.0) * 1000, 2) and p2["qty"] == 1 and p2["cost"] <= 100 and p3 is None and "مبلغ الصفقة في إدارة المخاطر (50$)" in st3["dip_meta"]["why"] and p4["plan"] == 1000.0,
      "٣ب الارتدادُ يشتري ضمن مبلغ الصفقة، ويقول سببَه متى لم يسع سهماً، وبكامل النقد وهي موقوفة", [x and (x["qty"], x["plan"]) for x in (p, p2, p3, p4)] + [st3["dip_meta"]["why"]])
A, st, p = dip(size=20)
T.apply_settings(st, {"size": 40})
p.update(mode="calm", plan=1000.0)                                  # مركزٌ خطّتُه كاملُ النقد قبل أن تُشغَّل
was, RB.manage, log_ = RB.manage, (lambda *a: "add"), []
for day, k in ((23, .9), (24, .8), (28, .7)):
    decide(st, day, k)
    A.close(53.0 * k)
    settle(st, day, px=53.0 * k)
    log_.append((RB.pos_of(st)["cost"], st["dip_meta"]["why"]))
RB.manage, p = was, RB.pos_of(st)
check(len(p["legs"]) > 1 and p["cost"] <= .4 * 1000 + 1 and "بلغ المركز مبلغ الصفقة في إدارة المخاطر" in log_[-1][1], "٣ج ودفعاتُه مجتمعةً لا تزيد على مبلغ الصفقة، ولو بدأت قبل تشغيلها", log_)
check(p["peak"] == p["legs"][-1]["px"] and RK.out(st, dict(p), p["legs"][-1]["px"]) is None, "٣د وأعلى سعرٍ يبدأ من آخر دفعة، فلا يُباع ما نزل متوسّطُه كأنّه ربحٌ تراجع", (p["peak"], p["entry_px"]))

pn = {"__file__": str(ROOT / "scripts/audit/pair_d1139.py"), "__name__": "rng"}
_p = src("scripts/audit/pair_d1139.py").replace('"rng": True, "guard": False}', '"rng": True, **KW}')
pn["KW"] = {}
exec(compile(_p[_p.index("import"):_p.index("\n# ٢ الليلة\n")], "pair_d1139", "exec"), pn)
night, cost = pn["night"], {}
for name, cap, kw in (("off", 866.0, {"guard": False}), ("on", 866.0, {"size": 30}), ("own", 286.5, {"size": 80, "trail": 20}), ("small", 286.5, {"size": 20, "cut": 20}), ("bare", 286.5, {"size": 80, "cut": 0})):
    pn["KW"] = kw
    s = night(cap, ask=.78)[1]
    cost[name] = (sum(x["cost"] for x in s["positions"]), round(RK.worst(s), 2), s["rng_meta"].get("why") or "")
check(cost["off"][0] > cost["on"][0] > 0 and cost["on"][0] <= 866 * .3 * .5 and 0 < cost["own"][0] <= 114.6 and cost["small"][0] == 0 and "الخسارة المحددة في إدارة المخاطر 11.46$ لا تكفي أصغر أمرٍ بعقديه" in cost["small"][2] and cost["bare"][0] <= 229.2 and cost["bare"][0] >= cost["own"][0],
      "٣هـ والنطاقُ لا يُباع قبل حسمه، فكلفتُه كلُّها ضمن الخسارة المحدّدة، ويقول سببَه متى لم تكفِ", cost)
check("RK.worst(st) / SPEND" in src("backend/app/services/saqr_range.py") and src("backend/app/services/saqr_range.py").count("RK.worst(st)") == 2, "٣و ومطاردتُه قبل الإغلاق ضمنها كذلك")


# ٤ البيع
def pos(st, tag, bid=1.0, px=1.0, **kw):
    p = T.buy(st, {"contract": f"T{len(st['positions'])}", "symbol": "SPY", "type": "call", "strike": 700.0, "expiry": "2027-01-15", "ask": px, "bid": bid, "price": 700.0}, 1, ["س"], px=px)
    p.update({"auto": True, "managed": True, **({tag: True} if tag else {}), **kw})
    return p


QUOTE = {}


async def quote(p):
    return QUOTE.get(p["id"]), None, 700.0, 15


T.quote_position = quote
NOW = dt.datetime(2026, 12, 31, 12, 0, tzinfo=NY).astimezone(UTC)
T._now = lambda: NOW
for f in ("trend_exit", "vol_exit", "fwd_exit"):
    setattr(T, f, lambda *a, **k: None)                             # قاعدةُ المسار لا تقول شيئاً — فما بِيع فبإدارة المخاطر


def walk(tag, bids, guard=True, own=None, **kw):
    """المركزُ على أسعارٍ متتاليةٍ بينها دورةُ المراجعة — وسببُ بيعه أو ‏None."""
    st = book(1000.0, guard=guard, **kw)
    p = pos(st, tag, **(own or {}))
    for b in bids:
        QUOTE[p["id"]] = b
        asyncio.run(T._review(st, NOW, {}))
    return next((c["reason"] for c in st["closed"] if c["id"] == p["id"]), None)


got = {t: (walk(t, [.9, .51]), walk(t, [.9, .5]), walk(t, [1.5, 1.28]), walk(t, [1.5, 1.27]), walk(t, [1.4, 1.5], aim=50), walk(t, [.79], cut=20), walk(t, [.5, 1.5, 1.2], guard=False)) for t in ("trend", "fwd", "gap", "vol")}
want = (None, "stop", None, "lock", "take", "stop", None)
check(set(got.values()) == {want}, "٤ وقفُ الخسارة عند النصف لا قبله، والمتحرّكُ دون أعلى سعرٍ بـ15٪، والهدفُ والوقفُ كما ضبطهما المالك — على كلّ مسار، ولا شيءَ منها وهي موقوفة", got)
manual = [walk("trend", [.4], own={"auto": False}), walk("dip", [.4], own={"owner": True, "stop": 0.0}), walk("day", [.4]), walk("rng", [.4])]
x = book(1000.0)
q1, q2 = pos(x, "trend"), pos(x, "trend")
q1["owner"] = True
check(manual == [None] * 4 and RK.levels(x, q1) is None and RK.levels(x, q2) == {"stop": .5, "lock": None, "aim": None}, "٤ب ولا يُباع عن المالك ما اشتراه أو ضبطه بنفسه، وصفقةُ المضاربة عند الوسيط والنطاقُ عند حسمه", manual)
A, st, p = dip()
p["eod"] = {"date": "2026-12-22", "px": 53.0}
half = RK.out(st, p, 26.6), p["peak"]
p["eod"]["px"] = 26.4
joined = RK.out(st, p, 53.1)
RB.apply_split(p, 2.0)
check(half == (None, 53.0) and joined is None and p["peak"] == 26.5 and p["entry_px"] == 26.5 and RK.out(st, p, 26.6) is None, "٤ج وتقسيمُ الأسهم ليس خسارةً ولا جمعُها ربحاً، وأعلى سعرٍ يُقسم معها", (half, joined, p["peak"]))

# ٥ الوسيط: الارتدادُ يُباع بأسهمه، ولا يُعاد شراؤه في يومه
A, st, p = dip(cut=20)
n = int(p["qty"])


async def fund(p):
    return ns["BOX"]["bid"], None, ns["BOX"]["bid"], 999


T.quote_position = fund
mid = at(23, 12, 0)
T._now = lambda: mid.astimezone(UTC)
ns["BOX"]["bid"] = 42.45
asyncio.run(T._review(st, mid.astimezone(UTC), {}))
still = len(st["positions"])
ns["BOX"]["bid"] = 42.3
asyncio.run(T._review(st, mid.astimezone(UTC), {}))
sync(st, mid, 42.3)
sale = [o for o in A.log if o["side"] == "SELL"]
c = st["closed"][0] if st["closed"] else {}
c["closed"] = mid.astimezone(UTC).isoformat()
decide(st, 23, .9)
again = st["dip_meta"]["why"], st.get("dip_q")
decide(st, 24, .85)
check(still == 1 and c.get("reason") == "stop" and [(o["qty"], o["sec"], o["kind"]) for o in sale] == [(n, "STK", "LMT")] and "إدارة المخاطر" in again[0] and again[1] is None and st.get("dip_q"),
      "٥ وقفُه يبيع أسهمَه كلَّها عند الوسيط، ولا يُعاد الشراءُ قبل الجلسة القادمة", (still, c.get("reason"), sale, again, st.get("dip_q")))

# ٦ خارجها
SV = ROOT / "backend/app/services"
reads = sorted(f.name for f in SV.glob("*.py") if "saqr_risk" in f.read_text(encoding="utf-8"))
check(reads == ["saqr_day.py", "saqr_range.py", "saqr_rebound.py", "saqr_trader.py"], "٦ الامتحاناتُ بحجمها كما هي: لا يقرأ إدارةَ المخاطر إلا مساراتُ محفظة صقر", reads)

# ٧ الواجهة
ui = {k: src(f"frontend/src/components/saqr/{k}") for k in ("SaqrSettings.tsx", "SaqrPaths.tsx", "SaqrDeal.tsx", "SaqrUs.tsx", "SaqrBroker.tsx", "saqr.ts")}
css = src("frontend/src/styles/globals.css")
check('data-role="sq-guard"><Toggle checked={on} onChange={v => save.mutate({ guard: v })}' in ui["SaqrSettings.tsx"] and '"على كل المسارات" : "كل مسار بقاعدته"' in ui["SaqrSettings.tsx"] and "guardOn(s)" in ui["SaqrPaths.tsx"] and "p.safe" in ui["SaqrDeal.tsx"]
      and "hasGuard(" in ui["SaqrUs.tsx"] and "Risk" not in ui["SaqrBroker.tsx"] and '"daily"' in src("backend/app/services/saqr_trader.py") + src("backend/app/services/saqr_day.py"), "٧ زرٌّ واحدٌ في البطاقة، ومواصفاتُ كلّ مسارٍ وبطاقةُ مركزه تقول ما تفعله به")
still_ = css[css.index(".sq-risk-b {"):]
check("transition: grid-template-rows" in still_[:200] and ".sq-risk-b," in css and "prefers-reduced-motion" in css, "٧ب وتُطوى وتُفتح بانسيابية، وتحترم تقليلَ الحركة")

print("\n" + ("✘ سقط الحارس" if fail else "✔ إدارةُ المخاطر: مفتاحٌ واحدٌ يحمي كلَّ صفقةٍ مهما كان مسارُها — حجمُها ووقفُها ومتحرّكُها وهدفُها، ولا يمسّ ما ضبطه المالكُ بنفسه."))
sys.exit(fail)

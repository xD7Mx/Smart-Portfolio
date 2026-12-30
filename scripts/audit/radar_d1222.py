#!/usr/bin/env python3
"""حارسُ D1222 — راصدُ العقود محدَّثاً كلَّ عشر دقائق، بجهة السوق وما يتّسع له الرصيد والوقف المتحرّك.

المالك 2026-12-29: «يقرأ السوق الآن ويعمل بشكلٍ محدَّث… ويعطيني توقيت آخر تحديث»، و«لا يمنع من دخول الصفقة فقط السعرُ غيرُ المتوافق مع رأس المال»، و«نضع وقفاً متحرّكاً»،
و«اجعل للراصد لوحة مثل نبض السوق». بسلاسلَ وهميّةٍ لا بالشبكة:

  ١ جهةُ السوق: من الشركات وحدَها، 85٪ منها فأكثر على جهةٍ من سعر افتتاحها داخل نافذتها، وأوّلُ اتفاقٍ لا يتبدّل في يومه
  ٢ القراءةُ القصيرة: طلبان لكلّ رمزٍ أساسيّ بلا آجالٍ زائدة، ولا تبدأ متى ضاقت حصّةُ المصدر
    وجهةُ السوق في كلّ قراءةٍ تُحفظ مع أسعار العقود (‏D1226) ليُحكم عليها بسعرٍ مقروء
  ٣ وحجمُ عقدٍ لم يُتداول اليوم حجمُ أمسه — فلا يُنبَّه به
  ٤ الوقفُ المتحرّك: لا يبدأ قبل ‎+50٪، ولا ينزل عن ‎+20٪، ويخرج بطلب السوق أوّلَ قراءةٍ تبلغ حدَّه — والتنبيهُ الذي لم يُتابَع من أوّله لا نتيجةَ له
  ٥ واللوحةُ: وقتُ آخر قراءة، وجهةُ السوق من ‏market_side وحدَها (‏D1232 — حارسُها ‏day_d1232)، وقيمةُ كلّ جهة، وما ثمنُه في حصّة الصفقة وحدَه، وكم ربح من المحسوم
  ٦ وميلُ العقود القائمة قرب السعر من لقطة اليوم، وبلا لقطةٍ لا رقم
  ٧ والموعدُ في الجلسة الأمريكية بين دورتَي الراصد، والحدُّ من رصيد محفظة صقر بحصّة الصفقة نفسِها

    python3 scripts/audit/radar_d1222.py
"""
import asyncio
import datetime as dt
import gzip
import json
import math
import os
import re
import sys
import tempfile
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d1222_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
from app.services import broker_big as BG           # noqa: E402
from app.services import market_side as MS          # noqa: E402
from app.services import oi_snapshot as SN          # noqa: E402
from app.services import opt_tape as OT             # noqa: E402
from app.services import options_chain as OC        # noqa: E402
from app.services import uoa as U                   # noqa: E402
from app.services import usage_tracker as UT        # noqa: E402

NY, fail, ROOM_FN = ZoneInfo("America/New_York"), 0, U.room
src = lambda p: (ROOT / p).read_text(encoding="utf-8")                                   # noqa: E731
go = lambda x: asyncio.run(x)                                                            # noqa: E731


def check(ok, label, seen=""):
    global fail
    fail |= not ok
    print(f"{'PASS' if ok else 'FAIL'} {label}" + ("" if ok else f" — {seen}"))


CLOCK = {}


def at(hm, day="2026-12-29"):
    CLOCK["t"] = dt.datetime.fromisoformat(f"{day}T{hm}").replace(tzinfo=NY).astimezone(dt.timezone.utc)


U._now = lambda: CLOCK["t"]
FIRMS = [s for s in U.CORE if s not in U.ETFS and not s.startswith("^")]
px = lambda up, more=(): {**{s: (101.0 if i < up else 99.0, 100.0) for i, s in enumerate(FIRMS)}, **dict(more)}        # noqa: E731
n = len(FIRMS)

# ١ جهةُ السوق
need = math.ceil(.85 * n)
d, seen = {}, []
for hm, up in (("10:07", n), ("10:27", need - 1), ("10:47", n - need), ("11:07", n - 3), ("13:57", 0)):
    at(hm)
    U.agree(d, px(up, (("SPY", (90.0, 100.0)), ("QQQ", (90.0, 100.0)), ("^SPX", (90.0, 100.0)))))
    seen.append(d["side"]["hit"])
check(n >= 34 and seen == [None, None] + [["10:47", "put", round(100 * need / n)]] * 3 and [r[1:] for r in d["side"]["rows"]][0] == [n, n] and len(d["side"]["rows"]) == 5,
      "١ الجهةُ من الشركات وحدَها عند 85٪ داخل نافذتها، وأوّلُ اتفاقٍ لا يتبدّل", seen)
at("10:37", "2026-12-30")
few = U.agree(d, {s: (101.0, 100.0) for s in FIRMS[:U.AGREE_MIN - 1]})
kept = d["side"]["date"]
U.agree(d, px(n))
check(few is None and kept == "2026-12-29" and d["side"] == {"date": "2026-12-30", "rows": [["10:37", n, n]], "hit": ["10:37", "call", 100]}, "١ب وقراءةٌ ناقصةٌ لا يُحكم بها، ويومٌ جديدٌ يبدأ من أوّله", (few, kept, d["side"]))

# ٢ القراءةُ القصيرة
CALLS, OPEN, LATE = [], {}, {}
EXP = [{"t": 1000 + i, "date": f"2026-12-{29 + i}" if i < 3 else f"2027-01-0{i + 1}", "dte": i} for i in range(6)]
BIDS = {}


def rows(sym, side, t):
    out = []
    for i in range(-6, 7):
        k = 100.0 + i
        v = max((100 - k) if side == "C" else (k - 100), 0) + 1 + (t - 1000) * .1
        c = f"{sym}{side}{t}{i}"
        b = BIDS.get(c, round(v - .05, 2))
        out.append({"contract": c, "strike": k, "bid": b, "ask": round(v + .05, 2), "last": b, "volume": 6000 if (sym, side, t, i) in OPEN else 10, "oi": 100, "iv": .3, "last_trade": LATE.get(c, CLOCK["t"].isoformat())})
    return out


async def chain(sym, t=None):
    CALLS.append((sym, t))
    t = t or EXP[0]["t"]
    i = FIRMS.index(sym) if sym in FIRMS else 0
    return {"symbol": sym, "price": 100.0, "open": 101.0 if i < n - 2 else 99.0, "expirations": EXP, "expiry": t, "calls": rows(sym, "C", t), "puts": rows(sym, "P", t)}


async def reg():
    return {}
OC.chain, U.regime_map = chain, reg
U.room = lambda want, *a: want
at("10:47")
OPEN.update({("NVDA", "P", 1000, 0): 1, ("TSLA", "P", 1001, 0): 1, ("AAPL", "C", 1000, 0): 1, ("META", "P", 1000, 1): 1, ("AMD", "P", 1000, 0): 1})
LATE["AMDP10000"] = "2026-12-28T20:59:00+00:00"
r = go(U.run(light=True))
A = {a["contract"]: a for a in U.load()["alerts"]}
check(r["calls"] == len(CALLS) == 2 * len(U.CORE) and set(A) == {"NVDAP10000", "TSLAP10010", "AAPLC10000", "METAP10001"}, "٢ قراءةٌ قصيرةٌ بطلبين لكلّ رمزٍ أساسيّ، ومنها يُنبَّه", (r, len(CALLS), sorted(A)))
check("AMDP10000" not in A, "٣ وعقدٌ لم يُتداول اليوم لا يُنبَّه بحجم أمسه")
check(all(a["tr"] == {} and a["up"] == round(100 * 2 / n) for a in A.values()) and U.load()["side"]["hit"][:2] == ["10:47", "put"], "٢ب ويُختم على التنبيه نصيبُ الشركات فوق افتتاحها لحظتَه", [(a.get("tr"), a.get("up")) for a in A.values()])
L = list(OT.read(OT.today()))
check([x[1:] for x in OT.sides(OT.today())] == [(2, n)] and L and all(x["k"] for x in L), "٢ج ‏D1226 وجهةُ القراءة تُحفظ مع أسعار عقودها، وقارئُ العقود لا يراها", (OT.sides(OT.today()), len(L)))
old = {**A["NVDAP10000"], "contract": "WMTP10050", "symbol": "WMT", "t": 1005, "expiry": "2027-01-06", "date": "2026-12-28", "status": "مستمرة"}
s = U.load()
s["alerts"].append(old)
U.save(s)
at("10:57")
CALLS.clear()
go(U.run(light=True))
short = len(CALLS)
at("11:07")
CALLS.clear()
go(U.run())
check(short == 2 * len(U.CORE) and ("WMT", 1005) in CALLS and len(CALLS) == short + 1, "٢ج ولا تطلب أجلَ تنبيهٍ سابقٍ خارجَهما — تتابعه الدورةُ الكاملة", (short, len(CALLS)))
# وحصّةُ اليوم تضيق ظهراً (6,879 من 10,000 عند 12:33 — الخادم 2026-12-29): القراءةُ القصيرة تُحسب على حصّة السعر الحيّ، ولا تبدأ إلا إن ضاقتا
WHO = []


async def seen_by(sym, t=None):
    WHO.append(OC.COUNTER.get())
    return await chain(sym, t)
OC.chain, U.room, USED = seen_by, ROOM_FN, {}
UT.limit_for, UT.used = lambda w: {"yahoo": 10_000, "yahoo_live": 15_000}[w], lambda w: USED.get(w, 0)
got = []
for day, live, kw in ((6_879, 1_290, {"light": True}), (7_450, 1_290, {"light": True}), (7_450, 1_290, {}), (9_990, 1_290, {}), (7_450, 8_990, {"light": True}), (9_990, 8_990, {})):
    USED.update(yahoo=day, yahoo_live=live)
    WHO.clear()
    out = go(U.run(**kw))
    got.append(out if out.get("full") else (sorted(set(WHO)), len(WHO) >= 2 * len(U.CORE)))
check(got == [(["yahoo"], True), (["yahoo_live"], True), (["yahoo"], True), (["yahoo_live"], True), {"full": True}, {"full": True}] and OC.COUNTER.get() == "yahoo" and not U._JOB["on"],
      "٢د ومتى ضاقت حصّةُ اليوم حُسبت على حصّة السعر الحيّ فلا تتوقّف ظهراً، ومتى ضاقتا لا تبدأ", got)
asked = []
UT.can_call = lambda w: asked.append(w) and False
tok = OC.COUNTER.set("yahoo_live")
go(OC._get("/x"))
OC.COUNTER.reset(tok)
go(OC._get("/x"))
check(asked == ["yahoo_live", "yahoo"], "٢هـ والطلبُ نفسُه يُسجَّل على العدّاد الذي اختير له", asked)

# وما لم يصل لا يُجدّد «آخر تحديث»، وخطأٌ في المسح لا يوقف ما بعده
async def none(sym, t=None):
    return None


async def bad(n=0):
    raise RuntimeError("x")
U.room, was = (lambda want, *a: want), U.load()["at"]
at("11:17")
OC.chain = none
go(U.run())
dead = U.load()["at"]
OC.chain, wl, U.wide_list = chain, U.wide_list, bad
try:
    go(U.run(wide=True))
except RuntimeError:
    pass
U.wide_list = wl
at("11:27")
again = go(U.run(light=True))
check(dead == was and "calls" in again and U.load()["at"].startswith("2026-12-29T16:27"), "٢و «آخر تحديث» وقتُ قراءةٍ وصلت، وخطأٌ في مسحٍ لا يوقف ما بعده", (was, dead, again, U.load()["at"]))

# ٤ الوقفُ المتحرّك
a = {"entry": 1.0, "tr": {}}
got = []
for bid in (.95, 1.49, .70, 1.60, 1.25, 2.5, 1.55, 1.50, 3.0):
    U.trail(a, bid)
    t = U.trailed(a)
    got.append(t and (t["state"], t["pct"]))
check(got == [None, None, None, ("on", 20.0), ("on", 20.0), ("on", 50.0), ("on", 50.0), ("out", 50.0), ("out", 50.0)], "٤ لا يبدأ قبل ‎+50٪ ولا ينزل عن ‎+20٪ ويتبع القمّةَ بفارق 40٪ ثمّ يخرج مرّةً واحدة", got)
gap = {"entry": 1.0, "tr": {}}
for bid in (2.0, .60):
    U.trail(gap, bid)
dead, none = {"entry": 1.0, "tr": {}, "status": "منتهية"}, {"entry": 1.0, "status": "منتهية"}
for x in (dead, none):
    U.trail(x, .4)
    U.trail(x, None)
check(U.trailed(gap) == {"state": "out", "pct": -40.0} and U.trailed(dead) == {"state": "out", "pct": -60.0} and "tr" not in none and U.trailed(none) is None,
      "٤ب وما قفز فوق حدّه يخرج بسعره المقروء لا بالحدّ، والمنتهي نتيجتُه آخرُ طلبٍ قُرئ، وما لم يُتابَع من أوّله لا نتيجةَ له", (U.trailed(gap), U.trailed(dead)))

# ٥ اللوحة
at("11:17")
BIDS["NVDAP10000"] = 1.70
go(U.run(light=True))
at("11:27")
BIDS["NVDAP10000"] = 1.20
go(U.run(light=True))
SEEN, MS_VIEW = {"word": "put", "up": 10, "n": 37}, MS.view
MS.view = lambda now: {**SEEN, "for": now}
v = U.today(cap=1.10)
MS.view = MS_VIEW
al = {x["contract"]: x for x in U.load()["alerts"]}
check(v["date"] == "2026-12-29" and v["at"] == U.load()["at"] and U._now().strftime("%H:%M") in v["at"] and v["cap"] == 1.10 and v["side"] == {**SEEN, "for": U._now()} and U.load()["side"]["hit"][1] == "put",
      "٥ وقتُ آخر قراءةٍ، وجهةُ السوق كما تقرؤها ‏market_side — واتفاقُ الشركات يبقى مسجَّلاً للقياس", {k: v[k] for k in ("date", "at", "cap", "side")})
want = sorted((c for c in ("NVDAP10000", "TSLAP10010", "METAP10001")), key=lambda c: -al[c]["prem"])
check([x["contract"] for x in v["put"]["rows"]] == want and v["put"]["n"] == 3 and [x["contract"] for x in v["put"]["best"]] == ["NVDAP10000"] and v["put"]["fit"] == 1 and v["call"]["fit"] == 1 and v["put"]["prem"] == sum(al[c]["prem"] for c in want)
      and v["put"]["won"] == [1, 3] and v["put"]["best"][0]["tr"] == {"state": "out", "pct": round((1.2 / al["NVDAP10000"]["entry"] - 1) * 100, 1)}, "٥ب المناسبُ ما ثمنُه في الحدّ وحدَه، والأعلى قيمةً أوّلاً، و‏D1246 الرابحُ يُعدّ من التنبيهات كلِّها لا من المحسوم", v["put"])
free = U.today()
check([U.result(x) for x in ({"entry": 1.0, "tr": {"hi": 2.0, "now": .4, "out": 1.2}}, {"entry": 1.0, "tr": {"hi": 1.1, "now": .4}}, {"entry": 1.0, "tr": {"hi": 1.3, "now": 1.1}}, {"entry": 1.0, "tr": {}}, {"entry": 1.0})] == [20.0, -60.0, 10.0, None, None],
      "٥هـ ‏D1246 ما بِيع بنتيجة بيعه، وما بقي بطلب السوق الآن رابحاً أو خاسراً، وما لم يُقرأ لا يُعدّ")
whole = U.today(None, 1.10)
check(len(whole["put"]["rows"]) == whole["put"]["n"] and [r["contract"] for r in whole["put"]["rows"] if r["go"]] == [r["contract"] for r in whole["put"]["best"]] and len(U.today(1, 1.10)["put"]["rows"]) == 1,
      "٥و ‏D1250 وبلا عددٍ فالتنبيهاتُ كلُّها، والمناسبُ منها بعلامته", [len(whole[k]["rows"]) for k in ("put", "call")])
check(free["put"]["fit"] == 3 and free["cap"] is None and U.today(1, cap=.01)["put"]["best"] == [], "٥ج وبلا رصيدٍ يُعرض الكلّ، وبحدٍّ لا يكفي لا شيء")
s = U.load()
check(U.today()["side"] is None, "٥د وما لم تُقرأ الجهةُ فلا كلمةَ مختلَقة")

# ٥هـ ‏D1228: عقدٌ رمزُه نفسُه ضدّ اتجاهه ليس من الأعلى
day = "2026-12-29"
mv = dict(s["own"]["v"])
U.save(s)
was = U.today()
s["own"]["v"] = {**mv, "NVDA": .17}
U.save(s)
now_ = U.today()
s["own"] = {"date": "2026-12-28", "v": {k: 1.0 for k in mv}}
U.save(s)
old = U.today()
names = lambda v, k="best": [x["contract"] for x in v["put"][k]]                                   # noqa: E731
check(s["side"]["date"] == day and mv["NVDA"] < 0 and "NVDAP10000" in names(was) and "NVDAP10000" not in names(now_) and "NVDAP10000" in names(now_, "rows") and now_["put"]["go"] == was["put"]["go"] - 1 and now_["put"]["fit"] == was["put"]["fit"]
      and next(x["mv"] for x in now_["put"]["rows"] if x["contract"] == "NVDAP10000") == .17 and len(names(old)) == old["put"]["fit"], "٥هـ بيعُ رمزٍ فوق افتتاحه يخرج من الأعلى ويبقى في القائمة، وحركةُ أمسِ لا يُحكم بها", (names(was), names(now_)))
check(all("mv" in x for x in al.values() if x.get("src", "live") == "live" and x["date"] == day) and al["NVDAP10000"]["mv"] < 0, "٥هـ وحركةُ الرمز ساعةَ التنبيه محفوظةٌ معه ليُقاس عليها", {c: x.get("mv") for c, x in al.items()})
at("13:36")

# ٦ ميلُ العقود القائمة
day = "2026-12-29"
book = {k: {"calls": 5000 if k > 100 else 1000, "puts": 1000} for k in range(90, 111)}


def shot(flip=False):
    with gzip.open(os.path.join(SN._dir(), f"{day}.json.gz"), "wt", encoding="utf-8") as f:
        json.dump({"syms": {"SPY": {"price": 100.0, "exp": {e: [[float(k), *((b["puts"], b["calls"]) if flip else (b["calls"], b["puts"])), .2, .2] for k, b in book.items()] for e in ("2026-12-29", "2026-12-30", "2027-01-15")}}}}, f)


empty = SN.lean("SPY", day, {"2026-12-30": .01})
shot()
up = SN.lean("SPY", day, {"2026-12-30": .01})
g = [math.exp(-.5 * (math.log(k / 100) / .01) ** 2) for k in range(98, 103)]
c, p = sum(x * book[k]["calls"] for x, k in zip(g, range(98, 103))), sum(x * 1000 for x in g)
far = SN.lean("SPY", day, {"2026-12-31": .01 * 2 ** .5})                          # انتهاءٌ لم تُقرأ حركتُه تُمدّ إليه بجذر الأيّام
shot(True)
down = SN.lean("SPY", day, {"2026-12-30": .01})
check(empty is None and up == round((c - p) / (c + p), 2) > 0 and down == -up and far == up and SN.lean("QQQ", day, {"2026-12-30": .01}) is None and SN.lean("SPY", day, {}) is None and SN.lean("SPY", day, {day: .01}) is None,
      "٦ ميلُ العقود القائمة من لقطة اليوم موزوناً بقربها من السعر، وبلا لقطةٍ أو بلا حركةٍ لا رقم", (empty, up, down, far))
d = {}
at("10:27")
U.agree(d, px(n // 2), {"SPY": {"2026-12-30": .01}, "QQQ": {"2026-12-30": .01}})
at("10:37")
shot()
U.agree(d, px(n // 2), {"SPY": {"2026-12-30": .01}})
ch = go(chain("SPY", 1001))
check(d["side"]["lean"] == down and abs(U._width(ch, 100.0) - (1.1 + 1.1) / 100 / .7979) < 1e-9 and U._width({"calls": [], "puts": []}, 100.0) is None and U._width(ch, 150.0) is None, "٦ب ويُقرأ مرّةً في اليوم من ثمن عقدَي السعر", d["side"].get("lean"))

# ٧ الوصل
sch, ep, ui = src("backend/app/scheduler/scheduler.py"), src("backend/app/api/v1/endpoints/market.py"), src("frontend/src/components/saqr/SaqrAlerts.tsx")
job = sch[sch.index("async def job_uoa_light"):sch.index("async def job_uoa_wide")]
mins = lambda name: {int(x) for x in re.search(rf'add_job\({name}, CronTrigger\(day_of_week=US_TRADING_DAYS, hour="16-23", minute="([\d,]+)"', sch)[1].split(",")}          # noqa: E731
every = sorted(mins("job_uoa") | mins("job_uoa_light"))
check(len(every) == 6 and all(b - a == 10 for a, b in zip(every, every[1:])) and not mins("job_uoa") & mins("job_uoa_light") and '"open"' in job and "uoa.run(light=True)" in job, "٧ قراءةٌ كلَّ عشر دقائق في الجلسة الأمريكية بين دورتَي الراصد", every)
end = ep[ep.index("async def saqr_alerts"):ep.index('@router.get("/saqr/presession")')]
check("BG.share(worth) * worth / 100" in end and "T.equity(T.load(\"us\"))" in end and BG.share(250.0) == .85 and BG.share(10000.0) == .10, "٧ب والحدُّ من رصيد محفظة صقر بحصّة الصفقة: 85٪ عند 250$ و10٪ عند 10,000$", (BG.share(250.0), BG.share(10000.0)))
check(all(x in ui for x in ('data-role="radar"', "آخر تحديث", "<h2>جهة السوق</h2>", "المناسب للرصيد", "عقود {NAME[k]} رابحة", 'className="pulse-b"')) and '"open": q.get("regularMarketOpen")' in src("backend/app/services/options_chain.py") and OT is not None,
      "٧ج واللوحةُ بأصناف «نبض السوق» وسعرُ الافتتاح من السلسلة نفسِها")
print("\nالنتيجة:", "فيه ما يُصلَح ✖" if fail else "نظيف ✔")
sys.exit(int(fail))

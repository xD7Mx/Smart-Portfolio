#!/usr/bin/env python3
"""حارسُ D1170 — خططُ محفظة صقر هي خططُ حساب الوسيط (المالك 2026-12-24: «اعطِ محفظة صقر نفس الحركة، لوحة مقارنة وخطط متعددة… يجب ألا نتشتّت»).

  ١ العقدُ المفرد: يُشترى بعرض السوق ما لم يزد على حدّ أمر الوسيط، ويُباع بطلبه في وقت خطّته — وما لم يُقرأ سعرُه لا يُشترى به ولا يُباع
  ٢ ومتى انتهى أجلُه بلا طلبٍ حُسم بإغلاق أصله الرسميّ، وقبل وصول الإغلاق ينتظر بلا رقم
  ٣ والصيد: لا يُباع قبل 50٪ وانعكاس الشموع، ولا بعد الوصول إليها إلا بالانعكاس أو بآخر يومه
  ٤ عقدا المؤشّر بكلفتهما المحسوبة مع العمولة، ويُحسمان بالإغلاق الرسميّ، ومالُ الدفتر يساوي ما دخل وما خرج
  ٥ القرارُ واحد: كلُّ خطّةٍ تسأل دالّةَ القرار نفسَها التي يسألها حسابُ الوسيط، ولا قاعدةَ هنا ولا رقمَ من أرقامها
  ٦ لا تحتاج وسيطاً ولا تمسّ دفتراً غيرَ دفاترها: لا محفظةَ صقر ولا دفاترَ الوسيط، ولا أمرَ يُرسَل ولا إشعار
  ٧ تقف بإيقاف صقر وما اشتُري يُتابَع، ولا تظهر للأساسيّ ولا السعوديّ، وسطرُ المحفظة نفسِها من دفترها
  ٨ كلُّ خطوةٍ بعد خطوة الوسيط في العمل نفسِه وفي محاولةٍ مستقلّة، وعطلُها لا يوقف غيرَها — وفي الواجهة لوحةٌ واحدةٌ للموضعين

    python3 scripts/audit/plans_d1170.py
"""
import asyncio
import datetime as dt
import hashlib
import os
import re
import sys
import tempfile
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d1170_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
from app.services import broker_cvd as CV           # noqa: E402
from app.services import broker_fast as FA          # noqa: E402
from app.services import broker_flow as FL          # noqa: E402
from app.services import broker_hunt as HU          # noqa: E402
from app.services import broker_ibkr as BK          # noqa: E402
from app.services import broker_plans as PL         # noqa: E402
from app.services import live_quote as LQ           # noqa: E402
from app.services import options_chain as OC        # noqa: E402
from app.services import saqr_plans as SP           # noqa: E402
from app.services import saqr_range as RG           # noqa: E402
from app.services import saqr_spread as SS          # noqa: E402
from app.services import saqr_trader as T           # noqa: E402
from app.services.market_data import market_service as M   # noqa: E402
from app.services import plan_gate as PG  # noqa: E402

PG.allowed = lambda key: True                                          # ‏D1185: هذا الحارسُ يمتحن طريقَ الشراء نفسَه، والبوّابةُ كما تُنشر في gate_d1185.py

NY, UTC = ZoneInfo("America/New_York"), dt.timezone.utc
DAY, NEXT = "2026-12-28", "2026-12-29"
src = lambda p: (ROOT / p).read_text(encoding="utf-8")                # noqa: E731
run = asyncio.run
fail = 0


def check(ok, label, detail=""):
    global fail
    fail |= not ok
    print(f"{'PASS' if ok else 'FAIL'} {label}{' — ' + str(detail) if detail != '' else ''}")


def at(hm, day=DAY, s=5):
    return dt.datetime(*map(int, day.split("-")), *map(int, hm.split(":")), s, tzinfo=NY).astimezone(UTC)


# ── سوقٌ وهميّ: سلسلةُ عقدٍ واحد، وسعرٌ حيٌّ لأصله، وتاريخٌ يوميّ
BOOK = {"bid": None, "ask": None, "px": 740.0, "t": None, "days": {}, "turn": False, "calls": 0}


async def chain(sym, t=None):
    BOOK["calls"] += 1
    x = {"contract": BOOK.get("c"), "bid": BOOK["bid"], "ask": BOOK["ask"]}
    return {"expirations": [{"t": 1, "date": DAY}, {"t": 2, "date": "2026-12-31"}], "puts": [x] if t else [], "calls": [x] if t else []}


async def quotes(syms):
    return {s: {"regularMarketPrice": BOOK["px"], "regularMarketTime": BOOK["t"]} for s in syms}


async def bars(sym, tf, *a, **k):
    return [{"date": d, "close": c} for d, c in BOOK["days"].items()]


async def turned(r, now):
    return BOOK["turn"]
OC.chain, LQ.must_quotes, M.get_bars, HU._turned = chain, quotes, bars, turned
BK.configured = lambda: False                                         # لا وسيطَ أصلاً
sent = []


async def boom(*a, **k):
    sent.append(a)
    raise AssertionError("أُرسل إلى الوسيط")
for name in ("place", "cancel", "snapshot"):
    setattr(BK, name, boom)


def book(k, **row):
    r = {"id": "x", "date": DAY, "contract": "SPY261228P00739000", "symbol": "SPY", "type": "put", "strike": 739.0, "expiry": DAY, "t": None, "qty": 1, "ask": 1.0, "take_x": 0, "stop_x": 0.0,
         "opened": at("11:00").isoformat(), "bk": {"state": "new"}, **row}
    BOOK.update(c=r["contract"], bid=None, ask=None, turn=False, t=None, days={}, calls=0)
    SP.save(k, {**SP.load(k), "rows": [r]})


one = lambda k: SP.load(k)["rows"][-1]                                 # noqa: E731
flow = lambda **m: book("flow", gat="15:55", last_min=4, **m)          # noqa: E731


def step(hm, day=DAY, **q):
    BOOK.update(q)
    run(SP.night(at(hm, day)) if hm >= "15:00" else SP.tick(at(hm, day)))


# ١
flow()
step("11:01", ask=1.4, bid=1.3)
a = one("flow")["bk"]["state"]
step("11:05", ask=.98, bid=.95)
r = one("flow")
check(a == "new" and r["bk"]["state"] == "open" and r["bk"]["fill_px"] == .98 and r["bk"]["fee_in"] == T.FEE, "١ يُشترى بعرض السوق متى نزل إلى حدّ أمر الوسيط، لا فوقه", r["bk"])
step("15:54", bid=2.0)
a = one("flow")["bk"]["state"]
step("15:55", bid=1.9, ask=2.0)
r = one("flow")["bk"]
check(a == "open" and r["state"] == "closed" and r["exit_px"] == 1.9 and r["pl"] == round((1.9 - .98) * 100 - 2 * T.FEE, 2), "١ ويُباع بطلب السوق 15:55 لا قبلها، وعمولتاه من ربحه", r)
flow()
step("11:01", ask=1.4)
step("11:11")
b = one("flow")["bk"]
flow()
step("11:01")
step("11:11")
c = one("flow")["bk"]
check(b["state"] == c["state"] == "unfilled" and b["why"] != c["why"] and "fill_px" not in b and "fill_px" not in c, "١ وبعد عشر دقائق: لم يُشترَ، وسببُه يُقال — فوق الحدّ أو بلا سعر", (b["why"], c["why"]))

# ٢
flow()
step("11:01", ask=.9)
step("15:56", bid=None)
step("16:01", px=737.2, t=at("15:59").timestamp())
a = dict(one("flow")["bk"])
step("16:02", px=737.2, t=at("16:00", s=0).timestamp())
r = one("flow")["bk"]
check(a["state"] == "open" and "exit_px" not in a and r["state"] == "closed" and r["exit_px"] == 1.8 and r["ended"] is True and r["pl"] == round(90 - T.FEE, 2), "٢ بلا طلبٍ يُحسم بإغلاق أصله الرسميّ (739 − 737.20)، ولا رقمَ قبل وصوله", r)
flow()
step("11:01", ask=.9)
step("11:00", NEXT, days={DAY: 741.5})
r = one("flow")["bk"]
check(r["state"] == "closed" and r["exit_px"] == 0 and r["pl"] == round(-90 - T.FEE, 2), "٢ وفي يومٍ لاحقٍ من تاريخه، والخاسرُ بخسارته كاملة", r["pl"])
flow()
step("11:01", ask=.9)
step("11:00", NEXT)
check(one("flow")["bk"]["state"] == "open", "٢ وما لم يصل إغلاقُه ينتظر ولا يُختلق له رقم")

# ٣
hunt = lambda: book("hunt", contract="ANT261231C00160000", symbol="ANT", type="call", strike=160.0, expiry="2026-12-31", ask=2.0, run_x=HU.RUN)  # noqa: E731
hunt()
step("11:01", ask=2.0, bid=1.9)
step("11:05", bid=2.9, turn=True)
a = one("hunt")["bk"]["state"]
step("11:10", bid=3.0, turn=False)
b = dict(one("hunt")["bk"])
step("11:15", bid=2.7, turn=True)
r = one("hunt")["bk"]
check(a == "open" and b["state"] == "open" and b["ran"] and r["state"] == "closed" and r["exit_px"] == 2.7, "٣ لا يُباع بانعكاسٍ قبل ربح النصف، ويُباع بأوّل انعكاسٍ بعده", (a, b["state"], r["exit_px"]))
hunt()
step("11:01", ask=2.0, bid=1.9)
step("14:44", "2026-12-31", bid=1.1)
a = one("hunt")["bk"]["state"]
SAVED = T.us_clock
run(SP.tick(at("15:44", "2026-12-31")))
b = one("hunt")["bk"]["state"]
run(SP.tick(at("15:45", "2026-12-31")))
r = one("hunt")["bk"]
check(a == b == "open" and r["state"] == "closed" and r["exit_px"] == 1.1, "٣ وفي آخر يومه قبل الإغلاق بربع ساعة ولو خسر", r.get("pl"))

# ٤ · الخطّةُ السريعة: ليلةٌ تربح ثمّ ليلةٌ تخسر — بقرارها الحقيقيّ وقراءةٍ مصنوعة
closes = [7000 + i * 2 for i in range(260)]
X = {"closes": closes, "px": 7520.0, "seen": 7520.0, "vol": 11.0, "fear": 0.0}
END = {}


async def read(now, end=None):
    return dict(X), ""


async def close_of(day, end, now):
    return END.get(day)
RG.read, RG.close_of = read, close_of
f = FA.plan()
run(SP.night(at("15:56")))
d = SP.load("fast")
r = d["rows"][-1]
cost = round(100 * r["px"] * r["qty"] + r["fee"], 2)
check(r["state"] == "held" and r["px"] == r["est"] and r["fee"] == round(SS.FEE * r["qty"], 2) and d["cash"] == round(f["start"] - cost, 2) and r["exp"] == NEXT, "٤ عقدا الليلة بكلفتهما المحسوبة مع العمولة، من مال الدفتر", (r["k"], r["w"], r["qty"], r["px"], d["cash"]))
run(SP.night(at("15:57")))
check(len(SP.load("fast")["rows"]) == 1, "٤ وقرارُ الليلة مرّةٌ واحدة")
END[NEXT] = r["k"] * 10 + 40
run(SP.night(at("16:30", NEXT)))
d = SP.load("fast")
w = d["rows"][0]
check(w["state"] == "done" and w["paid"] == round(100 * r["w"] * r["qty"], 2) and d["cash"] == round(f["start"] - cost + w["paid"], 2) and w["pl"] == round(w["paid"] - cost, 2), "٤ ويُحسمان بالإغلاق الرسميّ، والمالُ ما بقي وما دُفع", (w["pl"], d["cash"]))
d.update(day=None, cash=float(f["start"]), rows=[])
d["from"] = None
SP.save("fast", d)
run(SP.night(at("15:56")))
k = SP.load("fast")["rows"][-1]
END[NEXT] = (k["k"] - k["w"]) * 10 - 60
run(SP.night(at("16:30", NEXT)))
d = SP.load("fast")
check(d["rows"][-1]["paid"] == 0 and d["rows"][-1]["pl"] == -cost and d["past"][-1]["value"] == round(f["start"] - cost, 2) and (d["n"], d["cash"]) == (2, f["start"]), "٤ والخاسرةُ بكلفتها كاملة، وما نفد رصيدُه يبدأ دورةً جديدةً وخسارتُه باقية", d["past"])
check(next(r for r in PL.board(d, SP.load("cvd"), SP.load("flow"), SP.load("hunt"))["rows"] if r["key"] == "fast")["pl"] < 0, "٤ وتبقى خسارتُه في سطره من اللوحة")

# ٥
body = src("backend/app/services/saqr_plans.py")
code = re.sub(r'""".*?"""', "", body, flags=re.S)
OWNER = list(SP.OWNER)
check(all(x in code for x in ("HU.wanted(", "HU.enter(", "FL.decide(", "FM.decide(", "CV.decide(", "me.decide(", "HU._turned(", "OWNER[k]._settle(", "PL.board("))
      and all(re.search(rf"await decide\({arg}", src(f"backend/app/services/broker_{n}.py")) for n, arg in (("flow", r"load\(\)"), ("cvd", r"load\(\)"), ("firm", r"load\(\)"))) and "await me.decide(d, now" in src("backend/app/services/broker_fast.py") and "await FA.tick(now, sys.modules[__name__])" in src("backend/app/services/broker_goal.py") and OWNER == ["fast", "cvd", "flow", "hunt", "goal", "big", "buy", "firm"] and "await wanted(load(), day)" in src("backend/app/services/broker_hunt.py"),
      "٥ دالّةُ القرار واحدةٌ يسألها الوسيطُ ومحفظةُ صقر")
nums = set(re.findall(r"(?<![\w.])\d+(?:\.\d+)?", re.sub(r"#.*", "", code)))
check(not nums - {"0", "0.0", "1", "2", "4", "5", "9", "10", "15", "20", "40", "60", "100"} | ({"250", "1000"} & nums), "٥ ولا رقمَ من أرقام الخطط هنا", sorted(nums, key=float))
seen = []
for mod, name in ((FL, "flow"), (CV, "cvd")):
    async def dec(d, now, clock, free, name=name):
        seen.append((name, free("SPY", DAY, 700.0)))
        return None
    keep, mod.decide = mod.decide, dec
    run(getattr(SP, name)(at("11:01")))
    mod.decide = keep
check(seen == [("flow", 700.0), ("cvd", 700.0)], "٥ والدرجةُ كما في القاعدة: لا حسابَ هنا يمنع عقدين متطابقين", seen)

# ٦
check(not sent and not re.search(r"BK\.(place|cancel|snapshot)|T\.save|notify|push|telegram", code), "٦ لا أمرَ أُرسل ولا إشعار")
st = T.load("us")
T.save(st) if not os.path.exists(T._path("us")) else None
own = [p for p in Path(_SB, "saqr").glob("*") if not p.name.startswith("plan_")]
sig = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in own}
for hm in ("11:01", "15:56", "16:20"):
    run(SP.tick(at(hm)))
    run(SP.flow(at(hm)))
    run(SP.cvd(at(hm)))
    run(SP.night(at(hm)))
check(sig and {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in Path(_SB, "saqr").glob("*") if not p.name.startswith("plan_")} == sig, "٦ ولم يتغيّر حرفٌ في محفظة صقر ولا في دفاتر الوسيط", sorted(sig))
check(sorted(p.name for p in Path(_SB, "saqr").glob("plan_*.json")) == ["plan_big.json", "plan_buy.json", "plan_cvd.json", "plan_fast.json", "plan_flow.json", "plan_goal.json", "plan_hunt.json"], "٦ ودفاترُها سبعةٌ وحدَها")

# ٧
SP.save("fast", {**SP.load("fast"), "day": None, "rows": [], "cash": 250.0, "from": None})
st["on"] = False
T.save(st)
run(SP.night(at("15:56")))
flow()
step("11:01", ask=.9)
check(not SP.load("fast")["rows"] and one("flow")["bk"]["state"] == "open", "٧ أوقف المالكُ صقراً: لا شراءَ جديد، وما كُتب يُتابَع")
st["on"] = True
T.save(st)
v = SP.view(st)
keys = [r["key"] for r in v["plans"]["rows"]]
mine = next(r for r in v["plans"]["rows"] if r["key"] == "own")
check(sorted(keys) == ["big", "buy", "fast", "firm", "flow", "goal", "green", "hunt", "own", "red"] and mine["value"] == T.equity(st) and mine["pl"] == round(T.equity(st) - st["capital"], 2) and set(v) == {"plans", "fast", "weekly", "big", "buy", "firm", "cvd", "flow_put", "hunt"}, "٧ عشرةُ أسطر، وسطرُ المحفظة من دفترها", mine)
check(SP.view({**st, "acct": "live"}) is None and SP.view({"market": "sa"}) is None and SP.view({"market": "lab"}) is None and T.view("us")["plans"]["plans"]["rows"], "٧ ولا تظهر للأساسيّ ولا السعوديّ ولا التجارب، وتصل محفظةَ صقر")

# ٨
sch = src("backend/app/scheduler/scheduler.py")
order = [("job_saqr_cycle", '_hunt("tick")', "tick"), ("job_flow_put", "FL.step()", "flow"), ("job_cvd_day", "CV.step()", "cvd"), ("job_saqr_auction", "FA.tick()", "night")]
part = lambda n: sch[sch.index(f"async def {n}("):].split("\nasync def ", 1)[0]  # noqa: E731
check(all(part(n).index(x) < part(n).index(f'_saqr_plans("{s}")') for n, x, s in order) and sch.count('    await _hunt("seek")\n    await _saqr_plans("seek")\n') == 2, "٨ كلُّ خطوةٍ بعد خطوة الوسيط في عملها")
from app.scheduler import scheduler as S            # noqa: E402


async def bad(now=None):
    raise RuntimeError("عطل")
keep, SP.tick = SP.tick, bad
try:
    run(S._saqr_plans("tick"))
    ok = True
except Exception:                                   # noqa: BLE001
    ok = False
SP.tick = keep
check(ok and all(callable(getattr(SP, s, None)) for *_, s in (*order, ("seek",))), "٨ وعطلُها لا يوقف غيرَها")
ui, home, tr, br = (src(f"frontend/src/components/saqr/{n}.tsx") for n in ("SaqrPlans", "SaqrHome", "SaqrTrades", "SaqrBroker"))
names = ui[ui.index("const PLAN:"):ui.index("function Plans(")]
check(all(re.search(rf"^  {k}: \{{ name:", names, re.M) for k in keys) and "<Plans" not in home and "<SaqrBooks s={s} />" in tr and "past = s.plans?.plans.past" in (rec := src("frontend/src/components/saqr/SaqrRecords.tsx")) and "<Archive" in rec and "<Archive" not in tr and "past={sl.plans.past}" in br and "<Plans d={sl.plans}" in br and "<PlanBooks d={sl}" in br and "function Plans" not in br and "IBKR" not in ui, "٨ وصفقاتُها وأرشيفُها بلوحةٍ واحدةٍ للموضعين، ولكلّ خطّةٍ اسمُها (‏D1232: ولا مقارنةَ في «المحفظة»)")
sys.exit(fail)

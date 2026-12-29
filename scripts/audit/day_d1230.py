#!/usr/bin/env python3
"""حارسُ D1230 — عقدُ اليوم من الراصد (المالك 2026-12-29: «جعلت صقر عقيما لا ينجب عقود عوض هذا الخلل الذي صنعته»).

سلسلةُ عقودٍ مصنوعةٌ متأخّرةٌ عن السعر كما هي في المصدر، ودفترُ راصدٍ فيه جهةُ اليوم، وحسابٌ وهميٌّ أمامه حدودُ البوّابة الحقيقيّة:

  ١ العقدُ يُسعَّر على سعر الصندوق الآن لا على العرض المتأخّر، كولاً وبوتاً
  ٢ أقربُ درجةٍ إلى السعر يتّسع الرصيدُ لأمرها — وإلا فلا شراء
  ٣ الدرجاتُ: 30 ⇐ 10، و50 ⇐ 25، و100 ⇐ 60٪ من القمّة؛ والحدُّ لا ينزل
  ٤ جهةُ الراصد تُشترى مرّةً بأمرٍ دون الثمن 20٪ في عقد الجلسة القادمة، ومعه بيعٌ 15:55 من يومه
  ٥ الربحُ يُحفظ: يُباع حين ينزل إلى الحدّ، وما لم يبلغ درجةً يُباع قبل الإغلاق، وما لم يُنفَّذ في ساعتين يُلغى
    والخاسرُ يُباع متى زال اتّفاقُ الشركات
  ٦ لا شراء: بلا جهة، أو فات وقتُها، أو جهةُ أمس، أو أوقفه المالك، أو فكّ الربط، أو الأساسيّ، أو البوّابةُ مغلقة — والمعلَّقُ يُلغى
  ٧ محفظةُ صقر بالقرار نفسِه وقاعدة الخروج نفسِها في دفترها
  ٨ أرقامُه أرقامُ القياس، وقراءاتُه على حصّة السعر الحيّ، ودفترُ الراصد لا يُقرأ إلا إذا تغيّر، وموصولٌ بوظيفته وشاشته

    python3 scripts/audit/day_d1230.py
"""
import asyncio
import copy
import datetime as dt
import importlib.util
import math
import os
import re
import sys
import tempfile
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d1230_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
from app.core.config import settings                # noqa: E402
from app.services import broker_day as DY           # noqa: E402
from app.services import broker_ibkr as BK          # noqa: E402
from app.services import broker_mirror as BM        # noqa: E402
from app.services import broker_plans as PL         # noqa: E402
from app.services import options_chain as OC        # noqa: E402
from app.services import plan_gate as PG            # noqa: E402
from app.services import saqr_plans as SP           # noqa: E402
from app.services import saqr_rebound as RB         # noqa: E402
from app.services import saqr_trader as T           # noqa: E402
from app.services import uoa as U                   # noqa: E402

src = lambda p: (ROOT / p).read_text(encoding="utf-8")                # noqa: E731
NY, UTC = ZoneInfo("America/New_York"), dt.timezone.utc
settings.IBKR_BRIDGE_TOKEN = "t0k"
BM.LOOK_S = 0
_f = src("scripts/audit/flow_put_d1156.py")
spec = importlib.util.spec_from_file_location("sp_bridge", ROOT / "docker/ibgw/bridge.py")
BR = importlib.util.module_from_spec(spec)
spec.loader.exec_module(BR)
fail = 0
exec(_f[_f.index("def check(ok"):_f.index("def walk(")] + _f[_f.index("class Account:"):_f.index("def run(A,")])       # الحسابُ الوهميُّ وتقويمُه من حارس التدفّق
check, at, Account, ledger = (globals()[k] for k in ("check", "at", "Account", "ledger"))
DAY, NEXT = "2026-12-14", "2026-12-15"
SHIPPED = (PG.RECORD.get("day"), dict(PG.OWNER_OK))
PG.RECORD["day"], PG.OWNER_OK["day"] = (71, 76, True, "H299"), "2026-12-29"                 # هنا آليّتُها؛ وما نُشر يُسأل عنه في ‏٦ب


def series(S, S0, s, w=.012, sym="QQQ", e=NEXT):
    """عروضٌ بسعر الصندوق قبل ربع ساعة ‏S0، والسعرُ الحيُّ ‏S."""
    C, P = [], []
    for k in range(int(S * .95), int(S * 1.05)):
        for L, g, right in ((C, 1, "C"), (P, -1, "P")):
            x = DY.worth(S0, float(k), s, g)
            L.append({"contract": f"{sym}{e[2:].replace('-', '')}{right}{k * 1000:08d}", "strike": float(k), "bid": round(x * (1 - w / 2), 4), "ask": round(x * (1 + w / 2), 4)})
    return {"calls": C, "puts": P, "price": S}


# ١ الثمنُ الآن
off = []
for S, S0 in ((700.0, 698.0), (700.0, 702.5), (640.0, 640.0)):
    ch = series(S, S0, .008)
    for g, side in ((1, "calls"), (-1, "puts")):
        for r in ch[side]:
            if abs(r["strike"] / S - 1) < .012:
                b, a = DY.at_spot(ch, r, g)
                off.append((abs((a + b) / 2 / DY.worth(S, r["strike"], .008, g) - 1), abs((r["bid"] + r["ask"]) / 2 / DY.worth(S, r["strike"], .008, g) - 1)))
check(max(x for x, _ in off) < .02 < max(y for _, y in off), "١ ثمنُ العقد على سعر الصندوق الآن لا على العرض المتأخّر", f"أبعدُه {max(x for x, _ in off):.1%} والمتأخّرُ {max(y for _, y in off):.0%}")
ch = series(700.0, 698.0, .008)
check(DY.at_spot({**ch, "puts": []}, ch["calls"][30], 1) is None and DY.at_spot(ch, {**ch["calls"][30], "bid": 0}, 1) is None and DY.at_spot({**ch, "price": None}, ch["calls"][30], 1) is None, "١ب وما غاب سعرُه لا يُقدَّر")

# ٢ الدرجة
near, far, none = DY.choose(ch, 1, 900.0), DY.choose(ch, 1, 150.0), DY.choose(ch, 1, 4.0)
put = DY.choose(ch, -1, 900.0)
check(near["strike"] == 700.0 == put["strike"] and near["contract"] != put["contract"] and far["strike"] > 700 and 100 * far["lmt"] <= 150 and none is None
      and 100 * DY.choose(ch, 1, 100 * near["lmt"])["lmt"] <= 100 * near["lmt"] and abs(near["lmt"] / near["px"] - .8) < .01, "٢ أقربُ درجةٍ إلى السعر يتّسع لأمرها الرصيد، وأمرُها دون ثمنها بخُمسه", (near, far["strike"]))
prev = [r for r in ch["calls"] if 700 <= r["strike"] < far["strike"]]
check(all(100 * round(DY.at_spot(ch, r, 1)[1] * .8, 2) > 150 for r in prev), "٢ب ولا درجةَ أقربُ منها تتّسع له")

# ٣ الدرجات
got = [DY.floor(1.0, x) for x in (1.29, 1.30, 1.49, 1.5, 1.9, 2.0, 3.0)]
check(got[0] is None and [round(x, 2) for x in got[1:]] == [1.1, 1.1, 1.25, 1.25, 1.6, 2.2], "٣ عند 30 يُحفظ 10، وعند 50 يُحفظ 25، وعند الضعف 60٪ من أعلى ربح", got)
study = src("scripts/research/saqr_paths/side_day.py")
check("STEPS = ((.3, .1, 0), (.5, .25, 0), (1., .5, .6))" in study and "(.85, .2, .7, 0)" in study and DY.STEPS == ((.3, .1, 0), (.5, .25, 0), (1., .5, .6)), "٣ب وهي درجاتُ القياس نفسُها")

READS = []
SPOT = {"S": 700.0, "S0": 700.0, "s": .008}


async def chain(sym, t=None):
    READS.append(OC.COUNTER.get())
    es = [{"t": 1, "date": DAY}, {"t": 2, "date": NEXT}, {"t": 3, "date": "2026-12-16"}]
    e = next(x for x in es if x["t"] == (t or 1))
    return {**series(SPOT["S"], SPOT["S0"], SPOT["s"] if e["t"] == 2 else .005, e=e["date"]), "expirations": es, "expiry": e["t"]}
OC.chain = chain


def side(hit, date=DAY, rows=()):
    U.save({"side": {"date": date, "rows": list(rows), "hit": hit}, "alerts": []})
    os.utime(U._path(), (len(READS) + 1e9 + side.n, len(READS) + 1e9 + side.n))
    side.n += 1
side.n = 0


def fresh():
    for p in (DY._path(), SP._path("day")):
        if os.path.exists(p):
            os.remove(p)


def go(A, start, stop, st=None, day=DAY, each=1, who=None):
    st = st or ledger()
    T.load = lambda market="us": st
    BK.place, BK.cancel, BK.snapshot = A.place, A.cancel, A.snapshot
    now, end = at(day, start), at(day, stop)
    while now < end:
        A.now, T._now = now, lambda now=now: now
        A.trade()
        asyncio.run((who or DY.step)())
        now += dt.timedelta(minutes=each)
    return SP.load("day") if who else DY.load()


# ٤ شراءٌ واحد
fresh()
side(None)
A, st = Account(ask=9.0), ledger()
d = go(A, "10:20", "10:31", st)
quiet = (len(d["rows"]), len(A.log), d["day"])
side(["10:27", "put", 88])
SPOT.update(S=700.0, S0=701.0)
d = go(A, "10:31", "10:36", st)
r, buy = d["rows"][0], [o for o in A.log if o["side"] == "BUY"]
want = DY.choose({**asyncio.run(chain("QQQ", 2))}, -1, .85 * 250 - T.FEE)
check(quiet == (0, 0, "") and len(buy) == 1 and buy[0]["right"] == "P" and buy[0]["expiry"] == NEXT.replace("-", "") and buy[0]["lmt"] == want["lmt"] == r["ask"] and buy[0]["strike"] == want["strike"] and buy[0]["ref"] == f"saqr:day:{DAY}-QQQ:in"
      and 100 * buy[0]["lmt"] <= 212.5 and r["bk"]["state"] == "sent" and d["side"][1] == "put", "٤ جهةُ الراصد تُشترى مرّةً بأمرٍ دون الثمن في عقد الجلسة القادمة", (quiet, buy[0]["strike"], buy[0]["lmt"]))
A.ask, A.bid = r["ask"], round(r["ask"] * .98, 2)
d = go(A, "10:40", "10:43", st)
sells = [(o["ref"].rsplit(":", 1)[1], o["kind"], o.get("gat"), o["tif"]) for o in A.log if o["side"] == "SELL"]
check(d["rows"][0]["bk"]["state"] == "exits" and sells == [("tx", "MKT", "20261214 15:55:00 US/Eastern", "GTC")] and A.own == 1, "٤ب ومتى نُفّذ أُودع بيعُه 15:55 من يومه", sells)

# ٥ الخروج
fp = d["rows"][0]["bk"]["fill_px"]


def spot_for(x, g=-1):
    """سعرُ الصندوق الذي يصير عنده طلبُ العقد ‏x ضعفَ ثمنه."""
    lo, hi = (690.0, 710.0)
    for _ in range(40):
        m = (lo + hi) / 2
        SPOT.update(S=m, S0=m)
        b = asyncio.run(DY.price(r))[0]
        lo, hi = (m, hi) if (b < x * fp) == (g > 0) else (lo, m)
    SPOT.update(S=lo, S0=lo)
    return asyncio.run(DY.price(r))[0] / fp


up = spot_for(1.55)
d = go(A, "11:00", "11:02", st)
held = (d["rows"][0]["bk"]["state"], round(d["rows"][0]["bk"]["lock"] / fp, 2))
spot_for(1.40)
d = go(A, "11:05", "11:07", st)
still = (d["rows"][0]["bk"]["state"], round(d["rows"][0]["bk"]["lock"] / fp, 2))
down = spot_for(1.2)
A.bid = round(fp * down, 2)
d = go(A, "11:10", "11:13", st)
b = d["rows"][0]["bk"]
check(held == still == ("exits", 1.25) and b["state"] == "closed" and A.own == 0 and b["pl"] == round((b["exit_px"] - fp) * 100 - 1.3, 2) > 0 and not A.orders, "٥ بلغ ‎+55٪ فحُفظ 25٪، ونزل إليه فبِيع بربحه", (held, still, b["pl"]))
v = DY.view()
check(v["wins"] == v["n"] == 1 and v["value"] == round(250 + b["pl"], 2) and len(go(A, "11:15", "12:30", st, each=5)["rows"]) == 1, "٥ب ولا ثانيةَ في يومه، ورصيدُه برصيد دفتره", v["value"])
fresh()
SPOT.update(S=700.0, S0=700.0)
A, st = Account(ask=9.0), ledger()
go(A, "10:30", "10:32", st)
r = DY.load()["rows"][0]
A.ask, A.bid, fp = r["ask"], round(r["ask"] * .6, 2), r["ask"]
go(A, "10:40", "10:42", st)
spot_for(.6)
kept = go(A, "14:00", "14:03", st)["rows"][0]["bk"]["state"]
d = go(A, "15:52", "16:03", st)
b = d["rows"][0]["bk"]
check(kept == "exits" and b["state"] == "closed" and A.own == 0 and b["pl"] < 0 and b["closed"] < at(DAY, "15:58").isoformat(), "٥ج وما لم يبلغ درجةً يُباع قبل إغلاق يومه", (kept, b["exit_px"], b["pl"]))
seen = {}
for name, rows, x in (("زال وهو خاسر", [["10:27", 4, 36], ["10:47", 20, 36], ["11:07", 14, 36]], .8), ("باقٍ وهو خاسر", [["10:27", 4, 36], ["11:07", 9, 36], ["11:17", 20, 36]], .8), ("زال وهو رابح", [["10:27", 4, 36], ["11:07", 14, 36]], 1.1)):
    fresh()
    SPOT.update(S=700.0, S0=700.0)
    side(["10:27", "put", 89], rows=rows[:1])
    A, st = Account(ask=9.0), ledger()
    go(A, "10:30", "10:32", st)
    r = DY.load()["rows"][0]
    A.ask, fp = r["ask"], r["ask"]
    A.bid = round(fp * x, 2)
    go(A, "10:40", "10:42", st)
    spot_for(x)
    side(["10:27", "put", 89], rows=rows)
    seen[name] = go(A, "11:20", "11:23", st)["rows"][0]["bk"]["state"], A.own
check(seen == {"زال وهو خاسر": ("closed", 0), "باقٍ وهو خاسر": ("exits", 1), "زال وهو رابح": ("exits", 1)} and DY.GONE == .7, "٥هـ والخاسرُ يُباع متى نزل اتّفاقُ الشركات دون 70٪ في أوّل قراءة نصف الساعة، والرابحُ يبقى لدرجاته", seen)
side(["10:27", "put", 88])
fresh()
SPOT.update(S=700.0, S0=700.0)
A = Account(ask=9.0)
d = go(A, "10:30", "12:40", each=5)
check(d["rows"][0]["bk"]["state"] == "unfilled" and not A.orders and DY.view()["value"] == 250.0, "٥د وما لم ينزل إليه السعرُ في ساعتين أُلغي", d["rows"][0]["bk"]["why"])

# ٦ لا شراء
none = {}
for name, hit, date, kw in (("بلا جهة", None, DAY, {}), ("فات وقتُها", ["10:27", "call", 90], DAY, {"late": 1}), ("جهةُ أمس", ["10:27", "call", 90], "2026-12-11", {}), ("أوقفه المالك", ["10:27", "call", 90], DAY, {"st": ledger(broker=False)}),
                            ("فُكّ الربط", ["10:27", "call", 90], DAY, {"held": 1}), ("الأساسي", ["10:27", "call", 90], DAY, {"live": 1}), ("البوّابة", ["10:27", "call", 90], DAY, {"shut": 1}), ("ضاق الرصيد", ["10:27", "call", 90], DAY, {"poor": 1})):
    fresh()
    side(hit, date)
    A, st, live = Account(), kw.get("st") or ledger(), BK.live
    if kw.get("held"):
        BM.meta(st)["held"] = True
    if kw.get("poor"):
        SPOT["s"] = .09
    BK.live = (lambda: True) if kw.get("live") else live
    keep, PG.OWNER_OK = PG.OWNER_OK, {} if kw.get("shut") else PG.OWNER_OK
    d = go(A, "10:45" if kw.get("late") else "10:29", "10:50" if kw.get("late") else "10:36", st)
    none[name] = (len(d["rows"]), len(A.log), d["why"])
    BK.live, PG.OWNER_OK, SPOT["s"] = live, keep, .008
check(all(x[:2] == (0, 0) for x in none.values()) and none["فات وقتُها"][2] == "فات وقت الشراء." and none["ضاق الرصيد"][2] == "لا عقد يناسب الرصيد.", "٦ ولا شراءَ بلا جهةٍ أو بعد وقتها أو وقد أُوقف أو في الأساسيّ أو والبوّابةُ مغلقة", none)
fresh()
side(["10:27", "call", 90])
A = Account(ask=9.0)
go(A, "10:29", "10:31")
hang = [o["ref"] for o in A.orders]
asyncio.run(BM.halt(T.load()))
check(hang == [f"saqr:day:{DAY}-QQQ:in"] and not A.orders, "٦ب والمعلَّقُ يُلغى بزرّ الإيقاف", hang)
rec, ok = SHIPPED
check(rec is None or (PG.RECORD["day"][3] == rec[3] == "H299"), "٦ج وسجلُّها في البوّابة بفرضيّتها", rec)

# ٧ محفظةُ صقر
st = {**ledger(), "on": True}
T.has_own = lambda: False
seen = {}
for name, dip, x, rows, end in (("ربحٌ محميّ", 699.0, 1.55, (), "12:00"), ("لم ينزل", 700.0, None, (), "12:40"), ("إلى آخر يومه", 699.0, 1.05, (), "15:59"), ("زال الاتّفاق", 699.0, .8, [["10:27", 32, 36], ["11:07", 20, 36]], "11:20")):
    fresh()
    SPOT.update(S=700.0, S0=700.0)
    side(["10:27", "call", 89], rows=rows[:1])
    A = Account()
    d = go(A, "10:29", "10:31", st, who=SP.day)
    r = d["rows"][0]
    lim = (r["bk"]["state"], r["ask"])
    if dip != 700.0:
        lo, hi = 690.0, 700.0                                      # ينزل السعرُ حتى يبلغ العرضُ حدَّ الأمر
        for _ in range(40):
            m = (lo + hi) / 2
            SPOT.update(S=m, S0=m)
            lo, hi = (m, hi) if asyncio.run(DY.price(r))[1] <= r["ask"] else (lo, m)
        SPOT.update(S=lo, S0=lo)
        r = go(A, "10:40", "10:42", st, who=SP.day)["rows"][0]
        fp = r["bk"].get("fill_px") or 0
        spot_for(x, 1)
        go(A, "10:45", "10:47", st, who=SP.day)
        if x > 1.5:
            spot_for(1.2, 1)
        side(["10:27", "call", 89], rows=rows)
    b = go(A, "11:15" if end != "15:59" else "15:50", end, st, who=SP.day, each=1 if end != "12:40" else 5)["rows"][0]["bk"]
    seen[name] = (lim[0], b["state"], b.get("fill_px") == lim[1], round((b.get("exit_px") or 0) / lim[1], 2), not A.log)
check([seen[k][:3] + seen[k][4:] for k in seen] == [("new", "closed", True, True), ("new", "unfilled", False, True), ("new", "closed", True, True), ("new", "closed", True, True)] and 1.15 < seen["ربحٌ محميّ"][3] <= 1.25 and .95 < seen["إلى آخر يومه"][3] < 1.12
      and .7 < seen["زال الاتّفاق"][3] < .9 and DY.load()["rows"] == [], "٧ محفظةُ صقر بالقرار نفسِه وقاعدة الخروج نفسِها في دفترها، بلا أمرٍ عند الوسيط", seen)
v = SP.view(st)
check(any(x["key"] == "day" for x in v["plans"]["rows"]) and v["day"]["start"] == 250.0 and v["day"]["n"] == 1, "٧ب ويظهر في مقارنتها وبلوحته", v["day"]["pl"])

# ٨ الوصل
sch, scr, code = src("backend/app/scheduler/scheduler.py"), src("frontend/src/components/saqr/SaqrPlans.tsx"), src("backend/app/services/broker_day.py")
READS.clear()
loads, was = [], U.load
U.load = lambda: loads.append(1) or was()
DY._SIDE = (None, {})
for _ in range(5):
    DY.hit(at(DAY, "10:30"))
side(["10:37", "put", 86])
fresh_hit = DY.hit(at(DAY, "10:38"))
U.load = was
fresh()
go(Account(ask=9.0), "10:38", "10:40")
check(len(loads) == 2 and fresh_hit[0] == "10:37" and READS and set(READS) == {"yahoo_live"}, "٨ دفترُ الراصد يُقرأ متى تغيّر وحدَه، والقراءاتُ على حصّة السعر الحيّ", (len(loads), sorted(set(READS))))
job = sch[sch.index("async def job_day"):sch.index("async def job_cvd_day")]
check("DY.step()" in job and '_saqr_plans("day")' in job and "except Exception" in job and 'job_day, CronTrigger(day_of_week=US_TRADING_DAYS, hour="10-16", second=35, timezone="America/New_York"), id="day"' in sch and '"day": PG.seen(DY.view(), "day")' in src("backend/app/services/saqr_trader.py")
      and "DY.halted()" in src("backend/app/services/broker_mirror.py") and "role={`${id}-day`}" in scr and re.search(r"day: \{ name:", scr) is not None and "day?: DayView" in src("frontend/src/components/saqr/saqr.ts"), "٨ب وظيفتُه وحدَها، ويوقفها المالك، وتعرضه الشاشة")
row = next(x for x in PL.view()["rows"] if x["key"] == "day")
check(row["value"] == 250.0 and (DY.PULL, DY.WAIT, DY.SYM) == (.20, 120, "QQQ") and U.AGREE == .85 and U.AGREE_AT == ("10:25", "13:35"), "٨ج ومكانُه في المقارنة برصيده، وأرقامُه أرقامُ القياس", row["value"])
print("\n" + ("✘ سقط الحارس" if fail else "✔ عقدُ اليوم من الراصد كما قيس: يُشترى في جهته، ويُحمى ربحُه، ويُباع في يومه"))
sys.exit(fail)

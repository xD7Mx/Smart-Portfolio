#!/usr/bin/env python3
"""حارسُ D1232 — المضاربةُ اليومية بجهة السوق (المالك 2026-12-30: «دعنا نطبق المضاربة اليومي… الأهم أن تكون اختيارات الراصد في الاتجاه الصحيح»،
و«أريد تطابقاً بين محفظة صقر والحساب التجريبي»، و«عند عدم الاتفاق يذكر محايد أو أيام العرضية أو الركود»).

سلسلةُ عقودٍ مصنوعةٌ متأخّرةٌ عن السعر كما هي في المصدر، ودفترُ راصدٍ، وقراءاتُ جهةٍ دقيقةً دقيقة، وحسابٌ وهميٌّ أمامه حدودُ البوّابة الحقيقيّة:

  ١ قراءاتُ الصندوق الخمسُ واتّفاقُ العشر مع 60٪ من الشركات
  ٢ لا جهةَ قبل عشر دقائق ثبات، والانقطاعُ يعيد العدّ، وتبقى ما دام ميزانُها معها؛ وعند عدم الاتّفاق: محايد أو عرضي أو ركود
  ٣ العقدُ من تنبيهات الراصد في الجهة وحدَها، والصندوقان أوّلاً، وما يتّسع له الرصيد — وإلا فعقدُ الجلسة القادمة
  ٤ يُشترى مرّةً ومعه بيعٌ مودَعٌ 15:50، ومحفظةُ صقر تكتب التنفيذَ نفسَه: السعرُ والعمولةُ والوقت والنتيجة
  ٥ الربحُ يُحفظ، وانقلابُ الجهة يبيع، وما بقي يُباع في يومه، وأمرُ المالك يُنفَّذ في الحساب قبل الدفتر
  ٦ ما لم يُنفَّذ يُعاد ما بقيت الجهة، ثلاثاً على الأكثر، والمرفوضُ لا يُعاد
  ٧ لا شراء: بلا جهة، أو خارج وقتها، أو أوقفه المالك، أو فكّ الربط، أو الأساسيّ، أو البوّابةُ مغلقة، أو خبرٌ مؤثّر، أو ضاق الرصيد
  ٨ الخططُ السابقةُ في الأرشيف لا تشتري، ومحفظةُ صقر تبدأ بالمضاربة وحدَها، وموصولٌ بوظيفته ولوحته

    python3 scripts/audit/day_d1232.py
"""
import asyncio
import copy
import datetime as dt
import importlib.util
import os
import sys
import tempfile
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d1232_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
from app.core.config import settings                # noqa: E402
from app.services import broker_ibkr as BK          # noqa: E402
from app.services import broker_mirror as BM        # noqa: E402
from app.services import econ_calendar as EC        # noqa: E402
from app.services import market_side as MS          # noqa: E402
from app.services import options_chain as OC        # noqa: E402
from app.services import plan_gate as PG            # noqa: E402
from app.services import saqr_day as DY             # noqa: E402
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
check, at, Account = (globals()[k] for k in ("check", "at", "Account"))
DAY, NEXT, FAR = "2026-12-14", "2026-12-15", "2026-12-18"

# ١ القراءات
bar = lambda o, c, v=100.0: (o, max(o, c) + .1, min(o, c) - .1, c, v)     # noqa: E731
rise = [bar(100 + i * .5, 100.5 + i * .5) for i in range(12)]
fall = [bar(100 - i * .5, 99.5 - i * .5) for i in range(12)]
up_, dn_ = MS.signs(rise, 106.5, 99.0), MS.signs(fall, 93.5, 101.0)
check(set(up_.values()) == {1} and set(dn_.values()) == {-1} and len(up_) == 5 and MS.signs(rise[:5], 103, 99) is None and MS.signs(rise, 106.5, None) is None and MS.signs(rise, 100.4, 99.0)["range"] == 0,
      "١ خمسُ قراءاتٍ لكلّ صندوقٍ من شموع يومه المكتملة، ولا قراءةَ قبل أوّل نصف ساعة", (up_, dn_))
check([MS.agreed(5, 5, 24, 40), MS.agreed(5, 5, 23, 40), MS.agreed(5, 4, 40, 40), MS.agreed(-5, -5, 16, 40), MS.agreed(-5, -5, 17, 40), MS.agreed(5, 5, 29, 29), MS.agreed(5, -5, 40, 40)] == ["call", None, None, "put", None, None, None],
      "١ب الجهةُ باتّفاق القراءات العشر ومعها 60٪ من الشركات — وما اختلف فيه الصندوقان فلا جهة")

# ٢ الثبات والكلمة
mins = lambda a, n, w, step=1: [[f"{(600 + a + i * step) // 60:02d}:{(600 + a + i * step) % 60:02d}", 30, 40, 5, 5, w, 0, 0] for i in range(n)]      # noqa: E731
check(MS.steady(mins(30, 10, "call")) is None and MS.steady(mins(30, 11, "call")) == ("call", "10:30") and MS.steady(mins(30, 6, "call") + mins(40, 5, "call")) is None
      and MS.steady(mins(30, 11, "call") + mins(41, 1, None)) is None and MS.steady(mins(30, 6, "put") + mins(36, 11, "call")) == ("call", "10:36"), "٢ عشرُ دقائق ثباتٍ بلا انقطاع")
seen = []
d = {"rows": [], "side": None, "since": None}
for i, (s, q, w) in enumerate([(5, 5, "call")] * 11 + [(3, 1, None), (1, 0, None), (0, 0, None), (-2, 1, None)]):
    d["rows"].append([f"11:{i:02d}", 30, 40, s, q, w, 0, 0])
    MS.hold(d)
    seen.append(d["side"])
check(seen == [None] * 10 + ["call"] * 3 + [None, None], "٢ب وتبقى ما دام ميزانُ القراءات معها ثمّ تزول", seen)
word = lambda *r: MS.word({"side": None, "rows": [["11:00", 20, 40, *r]]})     # noqa: E731
use = {"r": [.01] * 78, "v": [1000.0] * 78}
quiet = [(100.0, 100.2, 99.9, 100.1, 50.0)] * 8
check([word(2, 1, None, 0, 0), word(2, 1, None, 1, 0), word(2, 1, None, 1, 1)] == ["mixed", "range", "flat"] and MS.still(quiet, use) and not MS.still([(100.0, 101.2, 99.9, 100.1, 50.0)] * 8, use) and not MS.still([(100.0, 100.2, 99.9, 100.1, 500.0)] * 8, use)
      and not MS.still(quiet, None), "٢ج وعند عدم الاتّفاق: محايد أو عرضي أو ركود — والركودُ بضيق المدى وقلّة الحجم معاً")


# ══ السوقُ المصنوع ══

DY.LAG = dt.timedelta(0)                                               # الحسابُ الوهميُّ هنا يُنفِّذ بسعر الآن — وتأخّرُ التجريبيّ ربعَ ساعةٍ يختبره حارسُه ‏lag_d1258
SPOT = {"SPY": [700.0, 700.0], "QQQ": [600.0, 600.0], "NVDA": [180.0, 180.0], "s": .008}
READS: list = []


VOL: dict[int, int] = {}                                               # ما تُداول من درجةٍ بعينها


def series(sym, S, S0, s, e, w=.012):
    """عروضٌ بسعر الأصل قبل ربع ساعة ‏S0، والسعرُ الحيُّ ‏S."""
    C, P = [], []
    for k in range(int(S * .95), int(S * 1.05)):
        for L, g, right in ((C, 1, "C"), (P, -1, "P")):
            x = DY.worth(S0, float(k), s, g)
            L.append({"contract": f"{sym}{e[2:].replace('-', '')}{right}{k * 1000:08d}", "strike": float(k), "bid": round(x * (1 - w / 2), 4), "ask": round(x * (1 + w / 2), 4), "volume": VOL.get(k, 2000)})
    return {"calls": C, "puts": P, "price": S}


async def chain(sym, t=None):
    READS.append((sym, OC.COUNTER.get()))
    es = [{"t": 1, "date": DAY}, {"t": 2, "date": NEXT}, {"t": 5, "date": FAR}]
    e = next(x for x in es if x["t"] == (t or 1))
    return {**series(sym, *SPOT[sym], {1: .4, 2: 1, 5: 2}[e["t"]] * SPOT["s"], e["date"]), "expirations": es, "expiry": e["t"]}
OC.chain = chain
NEWS: list = []


async def week():
    return NEWS
EC.raw_week, EC.shape = week, lambda x, impacts=None: x
T.event_block = lambda ev, now: ev[0] if ev else None


async def norm(now):
    return None
MS._norm = norm
SIDE = {"rows": lambda hm: (32, 40, 5, 5)}


async def read(now):
    hm = now.astimezone(NY).strftime("%H:%M")
    got = SIDE["rows"](hm)
    if got is None:
        return None
    up, n, a, b = got
    return [hm, up, n, a, b, MS.agreed(a, b, up, n), 0], [(100.0, 101.0, 99.0, 100.0, 100.0)] * 8
MS.read = read


def alert(sym, k, side, entry, prem, e=NEXT, t=2, **kw):
    return {"contract": f"{sym}{e[2:].replace('-', '')}{'C' if side == 'call' else 'P'}{k * 1000:08d}", "symbol": sym, "type": side, "strike": float(k), "expiry": e, "t": t, "date": DAY, "at": f"{DAY}T15:07:00+00:00",
            "entry": entry, "cur": entry, "prem": prem, "src": "live", **kw}


def radar(*rows, own=None):
    U.save({"alerts": list(rows), "own": {"date": DAY, "v": own or {}}, "side": {}})


BOOK: dict = {}


def fresh_all():
    for p in (DY._path(), MS._path()):
        if os.path.exists(p):
            os.remove(p)
    MS._BARS.clear()


def book(cap=250.0, **kw):
    st = T.fresh(cap, True, "us")
    st["settings"] = {**st["settings"], "dip": False, "rng": False, "fwd": True, "broker": True, **kw}
    st["started"] = at(DAY, "09:00").isoformat()
    return st


def go(A, start, stop, st, each=1):
    T.load, T.save = lambda market="us": st, lambda st_: None
    BK.place, BK.cancel, BK.snapshot, BK.quotes = A.place, A.cancel, A.snapshot, A.quotes
    now, end = at(DAY, start), at(DAY, stop)
    while now < end:
        A.now, T._now = now, lambda now=now: now
        A.trade()
        asyncio.run(DY.step(now))
        now += dt.timedelta(minutes=each)
    return DY.load()


# ٣ العقد
cost = lambda sym, k, side, s=1: next(DY.at_spot(c, r, 1 if side == "call" else -1)[1] for c in [series(sym, *SPOT[sym], s * SPOT["s"], NEXT)] for r in c["calls" if side == "call" else "puts"] if r["strike"] == k)      # noqa: E731
spy, qqq, nv = cost("SPY", 702, "call"), cost("QQQ", 602, "call"), cost("NVDA", 180, "call")
radar(alert("NVDA", 180, "call", round(nv, 2), 9e6), alert("SPY", 702, "call", round(spy, 2), 2e6), alert("QQQ", 602, "call", round(qqq, 2), 3e6), alert("SPY", 697, "put", 1.2, 50e6), own={"SPY": .4, "QQQ": .5, "NVDA": -1.0})
picked = asyncio.run(DY.pick("call", DAY, NEXT, 212.0))[0]
order = [a["symbol"] for a in DY.listed("call", DAY, NEXT)]
check(picked["symbol"] == "QQQ" and picked["from"] == "radar" and order == ["QQQ", "SPY"] and 100 * picked["lmt"] <= 212 and picked["lmt"] > picked["px"], "٣ من تنبيهات الراصد في الجهة وحدَها: الصندوقان أوّلاً بالأعلى قيمة، وما خالف سهمُه اتجاهَه لا يُختار", (order, picked["contract"], picked["px"], picked["lmt"]))
radar(alert("QQQ", 602, "call", round(qqq / 1.4, 2), 3e6), own={"QQQ": .5})
late = asyncio.run(DY.pick("call", DAY, NEXT, 212.0))[0]
radar(alert("NVDA", 180, "call", round(nv, 2), 9e6), own={"NVDA": 1.0})       # ‏D1243: تنبيهُ شركةٍ وحدَه، وعقدُ SPY يتّسع له الرصيد
first = [asyncio.run(DY.pick("call", DAY, NEXT, m, k))[0] for m, k in ((900.0, 1), (212.0, 1), (100 * nv * 1.05 + 5, 1), (900.0, 6))]
check([(x["symbol"], x["from"]) for x in first[:2]] == [("SPY", "fund")] * 2 and first[2]["symbol"] == "NVDA" and first[2]["from"] == "radar", "٣أ والجهةُ من SPY وQQQ فالعقدُ عليهما قبل الشركات، والشركةُ متى لم يتّسع الرصيدُ لهما", [(x["symbol"], x["strike"], x["n"], x["lmt"]) for x in first if x])
radar()
fund, put = asyncio.run(DY.pick("call", DAY, NEXT, 212.0))[0], asyncio.run(DY.pick("put", DAY, NEXT, 900.0))[0]
none = asyncio.run(DY.pick("call", DAY, NEXT, 5.0))
check(late["from"] == "fund" and fund["symbol"] == "SPY" and fund["expiry"] == NEXT and fund["strike"] > 700 and put["strike"] == 700.0 and put["contract"][9] == "P" and none == (None, True) and all(100 * x["lmt"] <= 900 for x in (fund, put)),
      "٣ب وما ارتفع بعد تنبيهه لا يُلاحق، وبلا تنبيهٍ مناسبٍ فأقربُ درجةٍ يتّسع لها الرصيدُ في عقد الجلسة القادمة", (late["strike"], fund["strike"], put["strike"]))
VOL.update({701: 499})
thin, call_ = asyncio.run(DY.pick("put", DAY, NEXT, 900.0))[0], asyncio.run(DY.pick("call", DAY, NEXT, 212.0))[0]
VOL.update({k: 0 for k in range(500, 800)})
dry = asyncio.run(DY.pick("call", DAY, NEXT, 212.0))
radar(alert("QQQ", 602, "call", round(qqq, 2), 3e6), own={"QQQ": .5})
dry2 = asyncio.run(DY.pick("call", DAY, NEXT, 212.0))
VOL.clear()
radar()
check(fund["strike"] == 701 != call_["strike"] and thin["strike"] == 700 and dry == dry2 == (None, True), "٣ب والسيولةُ شرطٌ في العقد نفسِه: ما لم يُتداول منه 500 عقدٍ في يومه لا يُشترى، من الراصد كان أو من عقد الجلسة القادمة", (fund["strike"], call_["strike"], call_["symbol"]))
SPOT["SPY"] = [703.0, 700.0]
c = series("SPY", 703.0, 700.0, .008, NEXT)
r0 = next(r for r in c["calls"] if r["strike"] == 703)
b0, a0, dl = DY.at_spot(c, r0, 1)
check(abs((a0 + b0) / 2 / DY.worth(703.0, 703.0, .008, 1) - 1) < .02 < abs((r0["bid"] + r0["ask"]) / 2 / DY.worth(703.0, 703.0, .008, 1) - 1) and .4 < dl < .6, "٣ج والثمنُ على سعر الأصل الآن لا على العرض المتأخّر", (round(a0, 2), r0["ask"]))
SPOT["SPY"] = [700.0, 700.0]

# ٤ يومٌ كامل
fresh_all()
READS.clear()
radar(alert("SPY", 702, "call", round(spy, 2), 2e6), own={"SPY": .4})
A, st = Account(ask=9.0), book()
SIDE["rows"] = lambda hm: (32, 40, 5, 5) if hm >= "10:35" else (20, 40, 1, 2)
d = go(A, "10:00", "10:45", st)
before = (len(d["rows"]), len(A.log), MS.load()["side"])
d = go(A, "10:45", "10:47", st)
r, buy = d["rows"][0], [o for o in A.log if o["side"] == "BUY"]
check(before == (0, 0, None) and len(buy) == 1 and buy[0]["ref"] == f"saqr:day:{DAY}-SPY:in" and buy[0]["lmt"] == r["ask"] and buy[0]["strike"] == 702.0 and r["bk"]["state"] == "sent" and st["positions"] == [] and st["cash"] == 250.0,
      "٤ يُشترى بعد عشر دقائق ثباتٍ مرّةً، ولا يُكتب في محفظة صقر قبل تنفيذه", (before, buy[0]["strike"], buy[0]["lmt"]))
A.ask, A.bid = r["ask"], round(r["ask"] * .98, 2)
d = go(A, "10:47", "10:49", st)
fp, p = d["rows"][0]["bk"]["fill_px"], (st["positions"] or [{}])[0]
sells = [(o["ref"].rsplit(":", 1)[1], o["kind"], o.get("gat"), o.get("tif")) for o in A.log if o["side"] == "SELL"]
check(sells == [("tx", "MKT", "20261214 15:50:00 US/Eastern", "GTC"), ("out", "STP", None, None)] and A.own == 1 and p.get("entry_px") == fp and p.get("day") == r["id"] and p.get("fwd") and round(st["cash"], 2) == round(250 - 100 * fp - .65, 2) and p["bk"]["fill_px"] == fp,
      "٤ب ومتى نُفّذ أُودع بيعُه 15:50 من يومه ومعه وقفُ خسارته (‏D1238)، وكُتب في محفظة صقر بسعر التنفيذ وعمولته", (sells, p.get("entry_px"), st["cash"]))


def spot_for(row, x, g=1):
    """سعرُ الأصل الذي يصير عنده طلبُ العقد ‏x ضعفَ ثمنه."""
    sym, f = row["symbol"], row["bk"]["fill_px"]
    S = {"SPY": 700.0, "QQQ": 600.0}[sym]
    lo, hi = S - 12, S + 12
    for _ in range(40):
        m = (lo + hi) / 2
        SPOT[sym] = [m, m]
        lo, hi = (m, hi) if (asyncio.run(DY.price(row))[0] < x * f) == (g > 0) else (lo, m)
    SPOT[sym] = [lo, lo]
    return asyncio.run(DY.price(row))[0]


spot_for(r | {"bk": d["rows"][0]["bk"]}, 1.55)
A.bid = round(asyncio.run(DY.price(r))[0], 2)
d = go(A, "11:00", "11:02", st)
held = (d["rows"][0]["bk"]["state"], round(d["rows"][0]["bk"]["lock"] / fp, 2), abs(st["positions"][0]["bid"] / fp - 1.55) < .02)
A.bid = round(spot_for(d["rows"][0], 1.2), 2)
d = go(A, "11:10", "11:13", st)
b, c = d["rows"][0]["bk"], (st["closed"] or [{}])[0]
check(held[0::2] == ("exits", True) and abs(held[1] - .85 * 1.55) <= .02 and b["state"] == "closed" and b["out"] == "lock" and A.own == 0 and not A.orders and c.get("exit_px") == b["exit_px"] and round(c["pl"], 2) == round(b["pl"], 2) > 0 and st["positions"] == []
      and round(st["cash"], 2) == round(250 + b["pl"], 2) and T.REASON_AR["lock"] in c["reason_ar"], "٤ج بلغ ‎+55٪ فصعد الوقفُ المتحرّكُ معه، ونزل إليه فبِيع، والنتيجةُ واحدةٌ في الموضعين", (held, b["pl"], c.get("pl"), st["cash"]))
n = len(A.log)
d = go(A, "11:15", "14:50", st, each=5)
check(len(d["rows"]) == 1 and len(A.log) == n and len(st["closed"]) == 1 and {x for _, x in READS} == {"yahoo_live"}, "٤د ولا ثانيةَ في يومه، وقراءاتُه على حصّة السعر الحيّ", len(d["rows"]))

# ٥ الخروج
got = [DY.floor(1.0, x, .15) for x in (1.0, 1.2, 1.22, 1.5, 2.0, 3.0)] + [DY.floor(1.0, 3.0, 0)]
check(got[:2] == [None, None] == got[6:] + [None] and [round(x, 3) for x in got[2:6]] == [1.037, 1.275, 1.7, 2.55], "٥ الوقفُ المتحرّكُ دون أعلى ثمنٍ بـ15٪، ولا يبدأ قبل أن يغطّي الشراءَ وعمولتَه (‏D1236)", got)


def opened(side="call", rows=None):
    """يومٌ اشتُري فيه عقدُ SPY في الجهة ونُفّذ."""
    fresh_all()
    SPOT.update(SPY=[700.0, 700.0], QQQ=[600.0, 600.0])
    radar()
    SIDE["rows"] = rows or ((lambda hm: (32, 40, 5, 5)) if side == "call" else (lambda hm: (8, 40, -5, -5)))
    A, st = Account(ask=9.0), book()
    d = go(A, "10:30", "10:42", st)
    A.ask = d["rows"][0]["ask"]
    A.bid = round(A.ask * .98, 2)
    go(A, "10:42", "10:44", st)
    return A, st


seen = {}
for side, g in (("call", 1), ("put", -1)):
    A, st = opened(side)
    typ, own = st["positions"][0]["type"], A.own
    turn = {"call": (18, 40, -2, -1), "put": (22, 40, 2, 1)}[side]
    SIDE["rows"] = lambda hm: turn if hm >= "11:05" else (20, 40, -g, -g)
    d = go(A, "11:00", "11:04", st)
    mid = d["rows"][0]["bk"]["state"]
    d = go(A, "11:04", "11:09", st)
    seen[side] = (typ, own, mid, d["rows"][0]["bk"]["state"], d["rows"][0]["bk"].get("out"), st["closed"][0]["reason"], A.own)
check(seen == {"call": ("call", 1, "exits", "closed", "flip", "flip", 0), "put": ("put", 1, "exits", "closed", "flip", "flip", 0)}, "٥ب انقلابُ السوق على العقد يبيعه، والتردّدُ وحده لا يبيعه — شراءً وبيعاً", seen)
A, st = opened()
kept = go(A, "14:00", "14:03", st)["rows"][0]["bk"]["state"]
d = go(A, "15:49", "15:56", st)
b = d["rows"][0]["bk"]
check(kept == "exits" and b["state"] == "closed" and A.own == 0 and b["closed"] < at(DAY, "15:55").isoformat() and st["closed"][0]["reason"] == "eod" and st["closed"][0]["exit_px"] == b["exit_px"], "٥ج وما بقي يُباع في يومه قبل الإغلاق", (kept, b["exit_px"], b["pl"]))
A, st = opened()
pid = st["positions"][0]["id"]
res = asyncio.run(T.manual_close(pid, "us"))
still = [p["id"] for p in st["positions"]]
d = go(A, "11:00", "11:03", st)
check(still == [pid] and d["rows"][0]["bk"]["state"] == "closed" and A.own == 0 and st["closed"][0]["reason"] == "manual" and st["closed"][0]["exit_px"] == d["rows"][0]["bk"]["exit_px"], "٥د وأمرُ المالك بالإغلاق يُنفَّذ في الحساب التجريبيّ ثمّ يُكتب بسعره", st["closed"][0]["reason_ar"])
A, st = opened()
f = st["positions"][0]["entry_px"]
asyncio.run(T.close_limit(st["positions"][0]["id"], round(f * 1.1, 2), "us"))
go(A, "11:00", "11:02", st)
wait = len(st["closed"])
A.bid = round(spot_for(DY.load()["rows"][0], 1.12), 2)
go(A, "11:02", "11:05", st)
check(wait == 0 and len(st["closed"]) == 1 and st["closed"][0]["reason"] == "lmt" and st["closed"][0]["exit_px"] == A.bid, "٥هـ وسعرُ بيعه يُنتظر حتى يبلغه العقد", (wait, st["closed"][0]["exit_px"], round(f * 1.1, 2)))

# ٦ ما لم يُنفَّذ
fresh_all()
SPOT.update(SPY=[700.0, 700.0], QQQ=[600.0, 600.0])
SIDE["rows"] = lambda hm: (32, 40, 5, 5)
A, st = Account(ask=9.0), book()
d = go(A, "10:30", "11:20", st)
ids = [(r["id"], r["bk"]["state"]) for r in d["rows"]]
check(ids == [(f"{DAY}-SPY", "unfilled"), (f"{DAY}-SPY-2", "unfilled"), (f"{DAY}-SPY-3", "unfilled")] and not A.orders and st["cash"] == 250.0 and st["positions"] == st["closed"] == [], "٦ ما لم يُنفَّذ في خمس دقائق يُلغى ويُعاد، ثلاثاً على الأكثر", ids)
fresh_all()
A, st = Account(ask=9.0), book()


async def refuse(o):
    A.log.append(o)
    return None, "رُفض"
A.place = refuse
d = go(A, "10:30", "11:20", st)
check(len(d["rows"]) == 1 and d["rows"][0]["bk"]["state"] == "error" and st["cash"] == 250.0 and st["closed"] == [], "٦ب والمرفوضُ لا يُعاد في يومه، ولا يدخل محفظةَ صقر", d["rows"][0]["bk"])
fresh_all()
SIDE["rows"] = lambda hm: (32, 40, 5, 5) if hm < "10:42" else (20, 40, 1, 1)
A, st = Account(ask=9.0), book()
d = go(A, "10:30", "11:20", st)
check(len(d["rows"]) == 1 and d["rows"][0]["bk"]["state"] == "unfilled", "٦ج وإن زالت الجهةُ فلا يُعاد", len(d["rows"]))

# ٧ لا شراء
none = {}
yes = lambda hm: (32, 40, 5, 5)                                        # noqa: E731
for name, rows, kw in (("محايد", lambda hm: (32, 40, 5, 4), {}), ("شركاتٌ قليلة", lambda hm: (23, 40, 5, 5), {}), ("بعد وقتها", lambda hm: yes(hm) if hm >= "14:25" else (20, 40, 0, 0), {}), ("قراءةٌ لم تصل", lambda hm: yes(hm) if hm < "10:38" else None, {}),
                       ("أوقف المسار", yes, {"st": book(fwd=False)}), ("أوقف الأوامر", yes, {"st": book(broker=False)}), ("فُكّ الربط", yes, {"held": 1}), ("الأساسي", yes, {"live": 1}), ("البوّابة", yes, {"shut": 1}), ("خبرٌ مؤثّر", yes, {"news": 1}), ("ضاق الرصيد", yes, {"st": book(25.0)})):
    fresh_all()
    SIDE["rows"] = rows
    A, st, live, run = Account(), kw.get("st") or book(), BK.live, dict(PG.OWNER_RUN)
    if kw.get("held"):
        BM.meta(st)["held"] = True
    BK.live = (lambda: True) if kw.get("live") else live
    NEWS[:] = [{"title": "قرار الفائدة"}] if kw.get("news") else []
    if kw.get("shut"):
        PG.OWNER_RUN.clear()
    d = go(A, "14:15" if name == "بعد وقتها" else "10:30", "14:50" if name == "بعد وقتها" else "10:50", st)
    none[name] = (len(d["rows"]), len(A.log), d["why"])
    BK.live = live
    PG.OWNER_RUN.update(run)
    NEWS.clear()
check(all(x[:2] == (0, 0) for x in none.values()) and "قرار الفائدة" in none["خبرٌ مؤثّر"][2] and none["ضاق الرصيد"][2] == "لا عقد يناسب الرصيد في جهة السوق.", "٧ ولا شراءَ بلا جهةٍ ثابتةٍ أو خارج وقتها أو وقد أُوقف أو قربَ خبرٍ مؤثّر", none)
fresh_all()
SIDE["rows"] = yes
A, st = Account(ask=9.0), book()
go(A, "10:30", "10:42", st)
hang = [o["ref"] for o in A.orders]
asyncio.run(BM.halt(T.load()))
check(hang == [f"saqr:day:{DAY}-SPY:in"] and not A.orders, "٧ب والمعلَّقُ يُلغى بزرّ الإيقاف", hang)
A, st = opened()
st["started"] = at(DAY, "12:00").isoformat()
st.update(positions=[], closed=[], cash=250.0)
go(A, "12:30", "12:33", st)
check(st["positions"] == [] and st["cash"] == 250.0, "٧ج ومحفظةٌ بدأت بعد الصفقة لا تكتبها")

# ٨ البداية الجديدة والوصل
shut = [k for k in PG.RECORD if PG.allowed(k)]
new = T.fresh(250.0, True, "us")
check(shut == ["day"] and PG.ARCHIVED == PG.OWNER_RUN["day"] == "2026-12-30" and PG.RECORD["day"][:3] == (51, 61, False) and PG.RECORD["day"][3] == "H305", "٨ الخططُ السابقةُ كلُّها في الأرشيف، والمضاربةُ اليوميةُ وحدَها تشتري بإذن المالك باسمها", shut)
check(callable(getattr(T, "set_capital", None)) and new["capital"] == 250.0 and new["positions"] == [] and "_d1232" in new, "٨ب ومحفظةُ صقر تبدأ برأس مالها بلا مركز")
sch, tr, mk = src("backend/app/scheduler/scheduler.py"), src("backend/app/services/saqr_trader.py"), src("backend/app/services/uoa.py")
job = sch[sch.index("async def job_day_trade"):sch.index("async def job_flow_put")]
check("DY.step()" in job and "except Exception" in job and 'job_day_trade, CronTrigger(day_of_week=US_TRADING_DAYS, hour="10-19", minute="*", second=35, timezone="America/New_York"), id="day_trade"' in sch and '"side": MS.view(' in mk and '"side": MS.view(' in tr and '"daily": {**DY.view(' in tr
      and "DY.halted()" in src("backend/app/services/broker_mirror.py"), "٨ج وظيفتُه وحدَها كلَّ دقيقة، ولوحةُ الراصد ومحفظةُ صقر بالجهة نفسِها، ويوقفها المالك")
print("\n" + ("✘ سقط الحارس" if fail else "✔ المضاربةُ اليومية: تُشترى في جهة السوق، ويُحمى ربحُها، وتُباع في يومها، وصفقتُها واحدةٌ في الموضعين"))
sys.exit(fail)

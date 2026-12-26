#!/usr/bin/env python3
"""حارسُ D1178 — الشراءُ بسعرٍ أفضل على الحساب التجريبيّ (المالك 2026-12-25: «جرّب الشراء بسعر أفضل على الحساب التجريبيّ»): سعرُ العقدين يبدأ دون المحسوب ويرتفع إلى حدّه قبل الإغلاق.

  ١ الوسيطُ لا يقبل السعرَ المتدرّج إلا على التجريبيّ، وبدايتُه دون الحدّ، وفي مدّةٍ محدودة
  ٢ أمرٌ واحدٌ يُعدَّل سعرُه صعوداً حتى حدّه ولا يتجاوزه، ولا يُحسب أمراً جديداً في سقف اليوم
  ٣ متى نُفّذ أو أُلغي أو فُكّ الربطُ وقف سعرُه — فلا يُشترى مرّتين ولا يعود بعد إلغائه
  ٤ العلامةُ نفسُها بالحدّ الكامل ترفع ما وقف في الطريق، ولا تُخفض سعراً، ولا يُمسّ أمرٌ في الحساب الأساسيّ
  ٥ البدايةُ دون المحسوب بقدر الحدّ فوقه، ويبلغ حدَّه قبل الإغلاق بدقيقةٍ ونصف، وما ضاق وقتُه يُرسل بحدّه
  ٦ في الليلة أمرٌ متدرّجٌ واحد: للخطّة المعتمدة ليلةَ الإشارة وللسريعة في غيرها — والامتحانُ وسائرُ الأوامر كما كانت
  ٧ ليالٍ كاملةٌ بالمجدول: يُشترى دون العرض متى قبله بائعٌ وتُسجَّل كلفتُه الفعليّة، وما وقف سعرُه يُرفع إلى حدّه قبل الإغلاق فلا يفوت، وما لم يُقبل يُلغى ولا يُنقص المال

    python3 scripts/audit/climb_d1178.py
"""
import asyncio
import copy
import datetime as dt
import importlib.util
import inspect
import os
import sys
import tempfile
import types
from pathlib import Path
from types import SimpleNamespace as NS
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d1178_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
for k in ("IBKR_MODE", "IBKR_LIVE_ORDERS"):
    os.environ.pop(k, None)
os.environ["IBKR_READONLY"] = "no"
from app.services import broker_big as BG            # noqa: E402
from app.services import broker_drill_idx as BX      # noqa: E402
from app.services import broker_fast as FA           # noqa: E402
from app.services import broker_goal as GO           # noqa: E402
from app.core.config import settings                 # noqa: E402
from app.services import broker_ibkr as BK           # noqa: E402
from app.services import broker_mirror as BM         # noqa: E402,F401
from app.services import saqr_range as RG            # noqa: E402
from app.services import saqr_rebound as RB          # noqa: E402,F401
from app.services import saqr_replay as RP           # noqa: E402
from app.services import saqr_spread as SS           # noqa: E402
from app.services import saqr_trader as T            # noqa: E402
from app.services import plan_gate as PG  # noqa: E402

PG.allowed = lambda key: True                                          # ‏D1185: هذا الحارسُ يمتحن طريقَ الشراء نفسَه، والبوّابةُ كما تُنشر في gate_d1185.py

spec = importlib.util.spec_from_file_location("sp_bridge", ROOT / "docker/ibgw/bridge.py")
BR = importlib.util.module_from_spec(spec)
spec.loader.exec_module(BR)
fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}{' — ' + str(detail) if detail != '' else ''}")


G = {"k": 736, "w": 2, "est": 1.70, "cap": 1.80, "qty": 1, "ref": "saqr:big:2026-12-28:in"}
Q = {"exp": "2026-12-29"}
O = SS.order(Q, {**G, "climb": SS.climb(G, 290)})
FULL = SS.order(Q, G)

# ١
bad = {"فوق الحدّ": {"start": 1.85}, "عند الحدّ": {"start": 1.80}, "صفر": {"start": 0.0}, "بلا مدّة": {"secs": None}, "بلا بداية": {"start": None}, "قصيرة": {"secs": 5}, "طويلة": {"secs": 900}, "كسر": {"secs": 60.5}, "نصّ": {"start": "x"}}
let = [n for n, x in bad.items() if BR.check_order({**O, **x})[0]]
good = BR.check_order(O)[0]
os.environ["IBKR_MODE"] = "live"
main = BR.check_order({**O, "acct": "live", "ref": "saqr:main:rg-1-C:in", "low": 735.0, "lmt": .9, "start": .8})
flat = BR.check_order({**FULL, "acct": "live", "ref": "saqr:main:rg-1-C:in", "low": 735.0, "lmt": .9})
os.environ.pop("IBKR_MODE")
check(good and (good["start"], good["secs"], good["lmt"]) == (1.60, 200, 1.80) and not let and main[0] is None and "التجريبيّ" in main[1] and flat[0] and flat[0]["start"] is None and BR.check_order(FULL)[0]["start"] is None,
      "١ لا يُقبل السعرُ المتدرّج إلا على التجريبيّ وبدايتُه دون الحدّ وفي مدّته", [let, main[1]])


LATE: list = []                                                    # تعديلٌ وصل أمراً انتهى أو طُلب إلغاؤه


class IB:
    """بوّابةٌ وهميّة: التعديلُ إعادةُ إرسال الأمر برقمه، ويُنفَّذ متى بلغ سعرُه ما يقبله السوق."""

    def __init__(self, take=None):
        self.t, self.new, self.moves, self.take, self.up = [], 0, [], take, True
        self.gone, self.no = [], {}                                # ما وصل IBKR من إلغاء، وما تردّه من تعديل: السعرُ ← الحالُ بعده

    def isConnected(self):
        return self.up

    async def reqOpenOrdersAsync(self):
        return []

    def trades(self):
        return self.t

    def openTrades(self):
        return [t for t in self.t if t.orderStatus.status not in ("Filled", "Cancelled", "Inactive")]

    def fills(self):
        return []

    async def qualifyContractsAsync(self, *cs):
        for c in cs:
            c.conId = int(c.strike)
        return list(cs)

    def cancelOrder(self, od):
        self.gone.append(od.orderId)
        t = next(t for t in self.t if t.order is od)
        if t.orderStatus.status != "Cancelled":                    # كالمكتبة: ما عدّته منتهياً لا تغيّر حالَه
            t.orderStatus.status = "PendingCancel"

    def placeOrder(self, c, od):
        t = next((t for t in self.t if t.order is od), None)
        if t is None:
            self.new += 1
            od.orderId = od.permId = self.new
            t = NS(contract=c, order=od, orderStatus=NS(status="Submitted", filled=0.0, avgFillPrice=0.0, remaining=float(od.totalQuantity)), log=[])
            self.t.append(t)
        LATE.extend([t.orderStatus.status] if t.orderStatus.status in ("Filled", "Cancelled", "PendingCancel") else [])
        self.moves.append(round(od.lmtPrice + 2, 2))
        if self.moves[-1] in self.no:
            t.orderStatus.status = self.no.pop(self.moves[-1])
        elif t.orderStatus.status == "ValidationError":
            t.orderStatus.status = "Submitted"
        if self.take is not None and self.moves[-1] >= self.take:
            t.orderStatus.status = "Filled"
        return t


m = types.ModuleType("ib_async")
m.Option = lambda sym, exp, k, right, exch, **_: NS(symbol=sym, secType="OPT", strike=k, right=right)
m.Stock = lambda *a, **k: NS(conId=0)
m.Contract = lambda **k: NS(comboLegs=None, **k)
m.ComboLeg = lambda **k: NS(**k)
m.LimitOrder = lambda a, q, p: NS(action=a, totalQuantity=q, lmtPrice=p, orderType="LMT", orderRef="", tif="", account="", outsideRth=None)
m.MarketOrder = lambda a, q: NS(action=a, totalQuantity=q, orderType="MKT")
sys.modules["ib_async"] = m


async def play(ib, first, then=None, at=3):
    """أمرٌ يُرسل ثمّ يتدرّج حتى ينتهي — و‏then يقع بعد ‏at خطوات."""
    keep, n = asyncio.sleep, [0]

    async def nap(s):
        if s == BR.CLIMB_S:
            n[0] += 1
            if then and n[0] == at:
                await then(ln)
        await keep(0)
    BR.asyncio.sleep = nap
    try:
        ln = BR.Link(ib)
        ln.accts = ["DU1234567"]
        said = await ln.place(dict(first))
        await asyncio.gather(*ln.climbs)
        return said, ln, n[0]
    finally:
        BR.asyncio.sleep = keep


# ٢
A = IB()
said, ln, n = asyncio.run(play(A, O))
up = all(b > a for a, b in zip(A.moves, A.moves[1:]))
check(said[0] == 200 and A.new == 1 and len(A.t) == 1 and A.moves[0] == 1.60 and A.moves[-1] == 1.80 and up and max(b - a for a, b in zip(A.moves, A.moves[1:])) <= .021 and n == 200 // BR.CLIMB_S and list(ln.day.values()) == [1],
      "٢ أمرٌ واحدٌ يرتفع سعرُه سنتاً أو اثنين في الخطوة حتى حدّه، ولا يُعدّ أوامرَ جديدة", A.moves)
P = IB()
asyncio.run(play(P, FULL))
check(P.moves == [1.80] and P.new == 1, "٢ب والأمرُ بلا تدرّجٍ يخرج بحدّه كما كان", P.moves)

# ٣
F = IB(take=1.68)
asyncio.run(play(F, O))


async def stop(ln):
    assert (await ln.cancel(G["ref"]))[1] == {"cancelled": 1}


async def cut(ln):
    ln.ib.up = False


C, D = IB(), IB()
asyncio.run(play(C, O, stop))
asyncio.run(play(D, O, cut))
check(F.moves[-1] == 1.68 and F.new == 1 and max(C.moves) < 1.66 and C.t[0].orderStatus.status == "PendingCancel" and max(D.moves) < 1.66 and not LATE, "٣ متى نُفّذ أو أُلغي أو انقطع الاتّصالُ وقف سعرُه", [F.moves, C.moves, D.moves, LATE])

# ٣ب الرفضُ في الطريق
V, X = IB(), IB()
V.no, X.no = {1.80: "ValidationError"}, {1.68: "Cancelled"}


async def end(first, ib):
    _, ln, _ = await play(ib, first)
    if ib is V:
        await ln.place(dict(FULL))
    return (await ln.cancel(G["ref"]))[1]


ends = [asyncio.run(end(O, V)), asyncio.run(end(O, X))]
check(V.moves[-2:] == [1.80, 1.80] and V.new == X.new == 1 and X.moves[-1] == 1.68 and X.gone == [1] and V.gone == [1] and ends == [{"cancelled": 1}] * 2,
      "٣ب ما ردّته IBKR من تعديلٍ يُعاد بحدّه، وما عدّته المكتبةُ منتهياً برفض تعديله يصل IBKR إلغاؤه عند الإغلاق", [V.moves[-3:], X.moves[-2:], X.gone])

# ٤


async def again(ib, *orders):
    keep = asyncio.sleep
    BR.asyncio.sleep = lambda _s: keep(0)
    try:
        ln = BR.Link(ib)
        ln.accts = ["DU1234567"]
        return [await ln.place(dict(o)) for o in orders]
    finally:
        BR.asyncio.sleep = keep


D.up = True
r = asyncio.run(again(D, FULL, {**FULL, "lmt": 1.5}))
os.environ["IBKR_MODE"] = "live"
L = IB()
L.t.append(NS(contract=NS(secType="BAG"), order=NS(orderRef=G["ref"], action="BUY", lmtPrice=-.4, totalQuantity=1, orderId=1, permId=1), orderStatus=NS(status="Submitted", filled=0.0), log=[]))
ln = BR.Link(L)
ln.connected = lambda: True
may, BR.orders_on = BR.orders_on, lambda: True                      # ولو فُتحت أوامرُ الأساسيّ يوماً
kept = ln._lift(L.t[0], {"strike": 736.0, "low": 734.0}, 1.8)
BR.orders_on = may
os.environ.pop("IBKR_MODE")
check([x[0] for x in r] == [200, 200] and r[0][1]["again"] and D.moves[-1] == 1.80 and D.new == 1 and kept is False and not L.moves and L.t[0].order.lmtPrice == -.4,
      "٤ ما وقف في الطريق يُرفع إلى حدّه بعلامته، ولا يُخفَض، ولا يُمسّ أمرٌ في الأساسيّ", D.moves[-3:])

# ٥
late = [SS.climb(G, x) for x in (300, 290, 200, 134, 60)]
near = SS.climb({**G, "w": 1, "est": .05, "cap": .10}, 290)
check([c and (c["start"], c["secs"]) for c in late] == [(1.60, 210), (1.60, 200), (1.60, 110), None, None] and near["start"] == SS.EDGE and SS.market(7400, 11, 736, 2) >= SS.climb({**G, "cap": SS.market(7400, 11, 736, 2)}, 290)["start"]
      and 60 < SS.FULL_S < 120, "٥ يبدأ دون المحسوب ويبلغ حدَّه قبل الإغلاق، وما ضاق وقتُه يُرسل بحدّه", late)

# ٦
src = {x.__name__.split(".")[-1]: inspect.getsource(x) for x in (BX, GO, FA)}
sched = (ROOT / "backend/app/scheduler/scheduler.py").read_text(encoding="utf-8")
job = sched[sched.index("async def job_saqr_auction"):sched.index("async def job_saqr_levels")]
check(BG.climbs({"strong": True}) and FA.climbs({"strong": False}) and not FA.climbs({"strong": True}) and not hasattr(GO, "climbs") and "climb" not in src["broker_drill_idx"] and job.index("BX.tick") < job.index("FA.tick") < job.index("_goal_plan()") < job.index("_big_plan()")
      and not any(k in FULL for k in ("start", "secs", "climb")), "٦ أمرٌ متدرّجٌ واحدٌ في الليلة وهو آخرُ ما يُرسل، والامتحانُ وسائرُ الأوامر كما كانت")

# ٧
NY, UTC = ZoneInfo("America/New_York"), dt.timezone.utc
settings.IBKR_BRIDGE_TOKEN = "t0k"
SS.LOOK_S = 0
_src = lambda p: (ROOT / "scripts/audit" / p).read_text(encoding="utf-8")                # noqa: E731
_f, _b = _src("fast_d1154.py"), _src("big_d1174.py")
exec(_f[_f.index("def at(day, hm):"):_f.index("def run(A,")])         # الحسابُ الوهميّ وتقويمُه من حارس الخطّة السريعة، والليالي من حارس القاعدة المعتمدة
STRONG = [5000 + i * .5 for i in range(320)]
exec(_b[_b.index("def run(A, start"):_b.index("KEEP = RG.read")])
_Acc = globals()["Account"]


class Climb(_Acc):
    """أمرٌ متدرّجٌ يرتفع سعرُه كما في الوسيط، ويُنفَّذ بسعره متى بلغ ما يقبله البائع (‏take بين الوسط والعرض)."""

    def __init__(self, take=0.0, stuck=False):
        super().__init__()
        self.take, self.stuck, self.sent = take, stuck, []

    def seller(self, q):
        return round(RP.ask(self.px / 10, q["strike"], self.vol, "C", int(q["strike"] - q["low"])) + self.take, 2)

    async def place(self, o):
        q, err = BR.check_order(o)
        assert not err, err
        m = round((self.now - T.us_clock(self.now)[1]).total_seconds() / 60)
        self.sent.append((m, o.get("start"), o["lmt"]))
        x = next((x for x in self.orders if x["ref"] == o["ref"]), None)
        if x is None and not any(f["ref"] == o["ref"] for f in self.fills):
            x = {**q, "t0": self.now, "full": q["start"] is None}
            self.orders.append(x)
        elif x is not None and q["start"] is None:
            x["full"] = True
        self.move()
        return {"ref": o["ref"]}, None

    def move(self):
        for x in list(self.orders):
            part = 1 if x["full"] else 0 if self.stuck else min(1, (self.now - x["t0"]).total_seconds() / x["secs"])
            px = x["lmt"] if x["full"] else x["start"] + (x["lmt"] - x["start"]) * part
            if self.seller(x) <= px + 1e-9:
                self.orders.remove(x)
                self.fill(x, x["qty"], self.seller(x))


def night(A, strong=True, books=(BG,)):
    keep = RG.read, RG.close_of
    try:
        run(A, "2026-12-28", [7400.0, 7400.0], strong=strong, books=books, before=lambda *_: A.move())       # noqa: F821
    finally:
        RG.read, RG.close_of = keep
    d = books[-1].load()
    return next(r for r in d["rows"] if r["date"] == "2026-12-28"), d


good, _ = night(Climb(take=-.05))
A7 = Climb(stuck=True)
hung, _ = night(A7)
N7 = Climb(take=.40)
none, dn = night(N7)
ask = hung["px"]
F7 = Climb()
quick, _ = night(F7, strong=False, books=(FA,))
check(good["state"] == "done" and good["px"] == round(good["est"] - .05, 2) < ask and abs(good["paid"] - good["pl"] - 100 * good["px"] * good["qty"] - good["fee"]) < .011 and good["climb"]["start"] <= good["px"]
      and hung["state"] == "done" and hung["px"] == hung["est"] and [x[0] for x in A7.sent[:2]] == [-5, -1] and A7.sent[0][1] and A7.sent[1][1] is None and A7.sent[1][2] == A7.sent[0][2]
      and none["state"] == "missed" and dn["cash"] == 250 and quick["climb"] and F7.sent[0][1] < quick["est"], "٧ يُشترى دون العرض متى قُبل بكلفته الفعليّة، وما وقف سعرُه يبلغ حدَّه قبل الإغلاق، وما لم يُقبل لا يُنقص المال",
      [good["px"], good["est"], hung["px"], A7.sent[:3], none["state"], dn["cash"], quick["climb"]])
print("النتيجة:", "سليم" if not fail else "فيه خلل")
sys.exit(fail)

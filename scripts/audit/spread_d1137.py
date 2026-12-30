#!/usr/bin/env python3
"""حارسُ D1137 — عقدا ليلة القوّة على XSP في أمرٍ واحد: ما يقبله الوسيطُ منهما وما يرسله إلى IBKR، وكيف تُقرأ كلفتُهما ومركزُهما وحسمُهما.

  ١ الوسيطُ لا يقبل إلا بيعَ بوتٍ وشراءَ الذي تحته بنقطةٍ إلى ثلاث، لليوم وبحدّ كلفةٍ دون ما بينهما وبسقوف الشراء — وعلى التجريبيّ وحده
  ٢ يخرج إلى IBKR أمرٌ واحدٌ بعقديه: يُشترى الأدنى ويُباع الأعلى، وسعرُه ما يُحصَّل بالسالب؛ والعلامةُ نفسُها لا تُرسَل مرّتين، وعقدٌ غيرُ موجودٍ يُردّ الأمرُ كلُّه
  ٣ سجلُّ الأوامر يقول الأمرَ وحده لا مجموعَه مع عقديه — وتنفيذُ العقد الواحد كما كان
  ٤ أسعارُ بوت XSP تُقرأ بلا أمرٍ حتى ستّة، وعقدُ XSPBW كما كان حتى أربعة، ولا يُخلطان
  ٥ الكلفةُ من تنفيذَي العقدين، ومن الأمر ما لم يصلا — وعقدٌ وصل دون صاحبه لا يُعدّ
  ٦ المركزُ يُعرف بعد التقاصّ بين الأوامر المتجاورة، وساقٌ ناقصةٌ لا تُعدّ
  ٧ الحسمُ كلُّه عند الحدّ فأعلى ولا شيءَ دون الأدنى وبينهما بقدره — وهو فرقُ العقدين نفسُه
  ٨ أعلى سعرٍ دون نسبة التحقّق المقيسة بعمولة الأمر وسنتٍ على الأقلّ

    python3 scripts/audit/spread_d1137.py
"""
import asyncio
import importlib.util
import itertools
import json
import math
import os
import sys
import tempfile
import types
from pathlib import Path
from types import SimpleNamespace as NS

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d1137_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
for k in ("IBKR_MODE", "IBKR_READONLY", "IBKR_LIVE_ORDERS"):
    os.environ.pop(k, None)
from app.services import saqr_range as RG           # noqa: E402
from app.services import saqr_spread as SS          # noqa: E402

spec = importlib.util.spec_from_file_location("sp_bridge", ROOT / "docker/ibgw/bridge.py")
BR = importlib.util.module_from_spec(spec)
spec.loader.exec_module(BR)
fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}{' — ' + str(detail) if detail != '' else ''}")


O = SS.order({"exp": "2026-12-24"}, {"k": 728, "cap": 0.95, "qty": 1, "ref": "saqr:test:idx-2026-12-23-a:in"})
# ١ الحدود
bad = {"درجةٌ أدنى فوق الأعلى": {"low": 729.0}, "درجةٌ واحدة": {"low": 728.0}, "أربعُ نقاط": {"low": 724.0}, "نصفُ نقطة": {"strike": 728.5}, "بلا أدنى": {"low": None}, "كول": {"right": "C"}, "رمزٌ آخر": {"sym": "SPY"},
       "العقدُ الثنائيّ": {"sym": "XSPBW"}, "بيع": {"side": "SELL"}, "سوق": {"kind": "MKT"}, "يبقى": {"tif": "GTC"}, "مؤجَّل": {"gat": "20261223 15:45:00 US/Eastern"}, "كلفةُ النقطة كلِّها": {"lmt": 1.0},
       "بلا كلفة": {"lmt": 0.0}, "كلفةٌ سالبة": {"lmt": -0.15}, "سبعة": {"qty": 7}, "كسر": {"qty": 1.5}, "علامةٌ غريبة": {"ref": "manual:1"}, "أجلٌ غيرُ مفهوم": {"expiry": "2026-12-24"}}
let = [n for n, x in bad.items() if BR.check_order({**O, **x})[0]]
ok, err = BR.check_order(O)
two = BR.check_order({**O, "low": 726.0, "lmt": 1.9})[0]
BR.MAX_NOTIONAL = 100.0
money = BR.check_order({**O, "qty": 2})[1]
BR.MAX_NOTIONAL = 1500.0
os.environ["IBKR_MODE"] = "live"
live = [BR.check_order({**O, "acct": "live", "ref": r, **k})[1] for r, k in ((O["ref"], {}), ("saqr:main:rg-1-C:in", {"qty": 2}), ("saqr:main:rg-1-C:in", {"low": 726.0}))]   # ‏D1139
os.environ.pop("IBKR_MODE")
check(err is None and ok["low"] == 727.0 and ok["strike"] == 728.0 and two and not let and "فوق حدّه" in (money or "") and all(live), "١ الوسيطُ لا يقبل إلا بيعَ بوتٍ وشراءَ ما تحته بنقطةٍ إلى ثلاث، بحدوده — وما ليس لصقر أو زاد على نقطةٍ وواحدٍ لا يصل إلى الأساسيّ", [err, let, live])


# ٢ الإرسال
class IB:
    def __init__(self, miss=()):
        self.placed, self._t, self.miss, self.execs, self.done = [], [], miss, [], []

    def isConnected(self):
        return True

    async def reqOpenOrdersAsync(self):
        return []

    def trades(self):
        return self._t
    openTrades = trades

    kept: list = []

    def fills(self):                                               # ‏D1140: المحفوظُ عند المكتبة — وفيه وحدَه تُكتب العمولةُ حين تصل
        return self.kept

    def positions(self, _a=""):
        return []

    async def reqPositionsAsync(self):                             # ‏D1138: تُسأل عنها لحظةَ البيع
        return self.positions()

    def portfolio(self, _a):
        return []

    async def accountSummaryAsync(self, _a):
        return []

    async def reqExecutionsAsync(self):
        return self.execs

    async def reqCompletedOrdersAsync(self, _x):
        return self.done

    async def qualifyContractsAsync(self, *cs):
        for c in cs:
            c.conId = 0 if c.strike in self.miss else int(c.strike)
        return list(cs)

    def placeOrder(self, c, od):
        od.orderId = od.permId = 1 + len(self.placed)
        self.placed.append((c, od))
        self._t.append(NS(contract=c, order=od, orderStatus=NS(status="Submitted", filled=0.0, avgFillPrice=0.0, remaining=1.0), log=[]))
        return self._t[-1]


m = types.ModuleType("ib_async")
m.Option = lambda sym, exp, k, right, exch, multiplier="", currency="", tradingClass="": NS(symbol=sym, secType="OPT", lastTradeDateOrContractMonth=exp, strike=k, right=right, exchange=exch, multiplier=multiplier, currency=currency, tradingClass=tradingClass, conId=0)
m.Stock = lambda *a, **k: NS(conId=0)
m.Contract = lambda **k: NS(**{"right": "", "strike": 0.0, "lastTradeDateOrContractMonth": "", "multiplier": "", "conId": 0, "localSymbol": "", "comboLegs": None, **k})
m.ComboLeg = lambda **k: NS(**k)
m.LimitOrder = lambda a, q, p: NS(action=a, totalQuantity=q, lmtPrice=p, orderType="LMT", orderRef="", tif="", account="", outsideRth=None)
m.MarketOrder = lambda a, q: NS(action=a, totalQuantity=q, orderType="MKT")
sys.modules["ib_async"] = m


def link(ib):
    ln = BR.Link(ib)
    ln.accts = ["DU1234567"]
    return ln


async def send(ib, *orders):
    keep, BR.asyncio.sleep = BR.asyncio.sleep, (lambda _s, k=asyncio.sleep: k(0))
    try:
        ln = link(ib)
        return [await ln.place(dict(o)) for o in orders]
    finally:
        BR.asyncio.sleep = keep


off = asyncio.run(send(IB(), O))
os.environ["IBKR_READONLY"] = "no"
A = IB()
r = asyncio.run(send(A, O, O))
c, od = A.placed[0]
legs = [(x.conId, x.ratio, x.action, x.exchange) for x in c.comboLegs]
B = IB(miss=(727.0,))
gone = asyncio.run(send(B, O))
check(off[0][0] == 403 and [x[0] for x in r] == [200, 200] and r[1][1]["again"] and len(A.placed) == 1 and (c.secType, c.symbol, c.exchange) == ("BAG", "XSP", "SMART") and legs == [(727, 1, "BUY", "SMART"), (728, 1, "SELL", "SMART")]
      and (od.action, od.totalQuantity, od.lmtPrice, od.orderType, od.tif, od.orderRef, od.account, od.outsideRth) == ("BUY", 1, -0.05, "LMT", "DAY", O["ref"], "DU1234567", False) and gone[0][0] == 422 and not B.placed,
      "٢ أمرٌ واحدٌ بعقديه: يُشترى الأدنى ويُباع الأعلى بما يُحصَّل، ولا يُرسَل مرّتين، وعقدٌ غيرُ موجودٍ يُردّ الأمرُ كلُّه", [legs, od.lmtPrice, gone[0]])


# ٣ اللقطة
def ct(sec, k=None):
    return NS(symbol="XSP", secType=sec, right="P" if k else "", strike=k or 0.0, lastTradeDateOrContractMonth="20261224" if k else "", multiplier="100" if k else "", conId=int(k or 28812380), localSymbol="", currency="USD")


def ex(c, side, px, perm, ref, fee):
    return NS(contract=c, execution=NS(time=None, side=side, shares=1.0, price=px, orderRef=ref, execId=f"{perm}{side}{px}", permId=perm), commissionReport=NS(commission=fee, execId=f"{perm}{side}{px}") if fee is not None else None)


def fin(c, perm, ref):
    return NS(contract=c, order=NS(action="BUY", totalQuantity=0.0, filledQuantity=1.0, permId=perm, orderType="LMT", lmtPrice=-0.05, orderRef=ref), orderStatus=NS(status="Filled", filled=0.0, avgFillPrice=0.0), log=[])


A.execs = [ex(ct("BAG"), "BOT", -0.12, 7, O["ref"], None), ex(ct("OPT", 727.0), "BOT", 0.21, 7, O["ref"], 1.1), ex(ct("OPT", 728.0), "SLD", 0.33, 7, O["ref"], 1.12), ex(ct("OPT", 700.0), "BOT", 0.4, 8, "saqr:test:x:in", 1.0)]
A.done = [fin(ct("BAG"), 7, O["ref"]), fin(ct("OPT", 700.0), 8, "saqr:test:x:in")]
S = json.loads(json.dumps(asyncio.run(link(A).snapshot())))
H = {h["ref"]: (h["sec"], h["filled"], h["avg"]) for h in S["history"]}
check(H == {O["ref"]: ("BAG", 1.0, -0.12), "saqr:test:x:in": ("OPT", 1.0, 0.4)} and len(S["fills"]) == 4, "٣ سجلُّ الأوامر يقول ما حُصِّل من الأمر بعقديه، وتنفيذُ العقد الواحد كما كان", H)
full, bare = A.execs, []
for f in full:                                                     # ‏D1140: كما تعود من المكتبة في كلّ طلبٍ بعد الأوّل: عمولةٌ فارغةٌ بصفرٍ وبلا معرّف
    bare.append(NS(contract=f.contract, execution=f.execution, commissionReport=NS(commission=0.0, execId="")))
A.execs, A.kept = bare, [full[1], NS(contract=full[2].contract, execution=full[2].execution, commissionReport=NS(commission=0.0, execId="")), full[3]]
part = [f["fee"] for f in asyncio.run(link(A).snapshot())["fills"]]
A.kept = full[1:]
whole = asyncio.run(link(A).snapshot())["fills"]
A.kept = []
check(part == [None, 1.1, None, 1.0] and [f["fee"] for f in whole] == [None, 1.1, 1.12, 1.0] and SS.filled({"fills": whole}, O["ref"], 728.0)[2] == 2.22,
      "٣ب ‏D1140 العمولةُ من التنفيذ المحفوظ لا من نسخة الطلب، وما لم تصل عمولتُه يقول «لم تصل» لا صفراً", [part, [f["fee"] for f in whole]])

# ٤ الأسعار
P = [{"sym": "XSP", "expiry": "20261224", "strike": 725.0 + i, "right": "P"} for i in range(7)]
W = [{"sym": "XSPBW", "expiry": "20261224", "strike": 725.0 + i, "right": "C"} for i in range(5)]
q4 = {"ستّة": P[:6], "سبعة": P, "أربعةٌ ثنائيّة": W[:4], "خمسةٌ ثنائيّة": W, "خليط": [P[0], W[0]], "كول": [{**P[0], "right": "C"}], "نصف": [{**P[0], "strike": 725.5}], "مؤشّرٌ آخر": [{**P[0], "sym": "SPX"}], "صندوق": [{**P[0], "sym": "SPY"}], "صندوقٌ ومؤشّر": [{**P[0], "sym": "SPY"}, P[0]], "لا شيء": []}      # ‏D1253: وعقدُ الصندوق والسهم لصفقة اليوم، وحدَه
got4 = {k: (x := BR.check_quotes({"legs": v})[0]) and len(x) for k, v in q4.items()}
check(got4 == {"ستّة": 6, "سبعة": None, "أربعةٌ ثنائيّة": 4, "خمسةٌ ثنائيّة": None, "خليط": None, "كول": None, "نصف": None, "مؤشّرٌ آخر": None, "صندوق": 1, "صندوقٌ ومؤشّر": None, "لا شيء": None} and BR.check_quotes({"legs": P[:1]})[0][0]["sym"] == "XSP"
      and "sym" not in BR.check_quotes({"legs": W[:1]})[0][0], "٤ أسعارُ بوت XSP حتى ستّة وعقدِ XSPBW حتى أربعة، ولا يُخلطان ولا غيرُهما", got4)
seen = []


class QIB(IB):
    def __init__(self):
        super().__init__()
        self.errorEvent = types.SimpleNamespace(__iadd__=None)

    def reqMarketDataType(self, _n):
        pass

    def reqMktData(self, c, *_a):
        seen.append((c.symbol, c.tradingClass, c.exchange, c.strike, c.right))

        class T:
            marketDataType, last = 3, math.nan
            bid, ask, bidSize, askSize = property(lambda s: 0.3, lambda s, v: None), property(lambda s: 0.31, lambda s, v: None), property(lambda s: 5.0, lambda s, v: None), property(lambda s: 6.0, lambda s, v: None)
        return T()

    def cancelMktData(self, _c):
        pass


class Ev:
    def __iadd__(self, _f):
        return self

    def __isub__(self, _f):
        return self


qi = QIB()
qi.errorEvent = Ev()
rows = asyncio.run(link(qi).quotes({"legs": P[:2]}))[1]["quotes"]
asyncio.run(link(qi).quotes({"legs": W[:1]}))
check([(x["sym"], x["strike"], x["bid"], x["ask"], x["type"]) for x in rows] == [("XSP", 725.0, 0.3, 0.31, 3), ("XSP", 726.0, 0.3, 0.31, 3)] and seen == [("XSP", "XSP", "CBOE", 725.0, "P"), ("XSP", "XSP", "CBOE", 726.0, "P"), ("XSPBW", "XSPBW", "CBOE", 725.0, "C")],
      "٤ب وتُقرأ بصنفها عند بورصتها", seen)

# ٥ الكلفة
F = S["fills"]
part = {"العقدان والأمر": F, "الأمرُ وحده": F[:1], "عقدٌ وصل دون صاحبه": F[:2], "بلا تنفيذ": F[3:], "سعرٌ مستحيل": [{**F[0], "px": 0.12}]}
got5 = {k: SS.filled({"fills": v}, O["ref"], 728) for k, v in part.items()}
check(got5 == {"العقدان والأمر": (1, 0.88, 2.22), "الأمرُ وحده": (1, 0.88, 0.0), "عقدٌ وصل دون صاحبه": None, "بلا تنفيذ": None, "سعرٌ مستحيل": None}, "٥ الكلفةُ من العقدين بعمولتهما، ومن الأمر ما لم يصلا، وعقدٌ دون صاحبه لا يُعدّ", got5)

# ٦ المركز — كلُّ مجموعةٍ ممكنةٍ من خمسة أوامرَ متجاورة وأمرٍ بعيد
KS, wrong = [729, 728, 727, 726, 725, 720], 0
for n in range(len(KS) + 1):
    for on in itertools.combinations(KS, n):
        net = {}
        for k in on:
            net[k], net[k - 1] = net.get(k, 0) - 1, net.get(k - 1, 0) + 1
        snap = {"positions": [{"sym": "XSP", "sec": "OPT", "right": "P", "expiry": "20261224", "strike": float(k), "qty": float(v)} for k, v in net.items() if v]}
        wrong += SS.inside(snap, "2026-12-24", KS) != set(on)
half = {"positions": [{"sym": "XSP", "sec": "OPT", "right": "P", "expiry": "20261224", "strike": 728.0, "qty": -1.0}]}
other = {"positions": [{"sym": "XSP", "sec": "OPT", "right": "P", "expiry": e, "strike": k, "qty": q} for e, k, q in (("20261228", 728.0, -1.0), ("20261228", 727.0, 1.0))]}
check(wrong == 0 and SS.inside(half, "2026-12-24", [728]) == set() and SS.inside(other, "2026-12-24", [728]) == set() and SS.held(other, "2026-12-28") == {728.0: -1.0, 727.0: 1.0} and not SS.held(other, "2026-12-24"),
      "٦ يُعرف كلُّ أمرٍ في الحساب بعد التقاصّ، وساقٌ ناقصةٌ أو أجلٌ آخرُ لا يُعدّ", wrong)

# ٧ الحسم
bad7 = [x for x in (7260 + i / 7 for i in range(200)) if abs(SS.paid(728, x) - (1 - max(728 - round(x / 10, 2), 0) + max(727 - round(x / 10, 2), 0))) > 0.0051]
check(not bad7 and [SS.paid(728, x) for x in (7400, 7280, 7275, 7270, 7000)] == [1, 1, 0.5, 0, 0], "٧ الحسمُ هو فرقُ العقدين عند الإغلاق الرسميّ", bad7[:3])

# ٨ الحدّ
over = []
for vol in (9, 12, 16, 22, 35):
    for px in (6900.0, 7310.0, 7444.4):
        for down in (.6, .7, .8, .9, 1.1):
            a = SS.one(px, vol, down=down)
            if a:
                s, x = RG.VOL_K * vol / 100 / math.sqrt(252), px / 10
                top = [RG.odds(RG.LOW, max(-1.4, math.log((a["k"] - i / 20) / x) / s)) for i in range(21)]
                if a["cap"] > sum(top) / 21 - 0.034 + 0.004 or a["cap"] < sum(top) / 21 - 0.06 or a["k"] != RG.one(px, vol, down=down)["k"]:
                    over.append((vol, px, down, a))
check(not over and SS.limit(7310, 12, 731) is None and SS.limit(7310, 12, 700) == round(math.floor((0.952 - 0.034) * 100) / 100, 2) and all(RG.cap(RG.LOW, x) == math.floor((RG.odds(RG.LOW, x) - RG.EDGE) * 100 + 1e-9) / 100 for x in (-1.4, -1.03, -.8, -.6)),
      "٨ أعلى سعرٍ دون نسبة التحقّق المقيسة بعمولة الأمر وسنت، والأقربُ ممّا قيس لا سعرَ له", over[:2])
print("نظيف ✔" if not fail else "✘ أخفق")
sys.exit(fail)

#!/usr/bin/env python3
"""حارسُ D1238 · D1239 — وقفا صفقة اليوم محفوظان لدى الوسيط، والصفقةُ المفتوحة تتبع إعداداتِ الخروج.

المالك 2026-12-30: «هل الوسيط جاهز لتنفيذ الوقف المتحرك كما نريده نحن؟»، ثمّ «ماذا لو أردت التعديل على الخروج والإعدادات هل تتزامن بشكل سريع
عند وضع العقد مثلاً بلا وقف هل تسجل البطاقة بلا وقف».

  ١ البوّابة: ما تقبله من وقفٍ وما ترفضه، والأمرُ الذي يصل IBKR بنوعه وسعره ونسبته ومجموعته
  ٢ وقفُ الخسارة يُودَع مع الشراء، والمتحرّكُ متى بلغ العقدُ سعرَ بدئه لا قبله، وفي مجموعة إلغاءٍ واحدة مع بيع آخر اليوم
  ٣ ويبيع الوسيطُ ولو توقّف الخادم، ثمّ تُقيَّد النتيجةُ بسببها وسعرها في الموضعين
  ٤ وما رفضه الوسيطُ يحرسه صقر كما كان، وما حفظه ولم ينفّذه يبيعه صقر في الدقيقة الثالثة
  ٤ب ‏D1245: وما أسقطه الوسيطُ بعد قبوله يُودَع من جديد، وما باعه المالكُ بنفسه في تطبيق الوسيط يُقيَّد وتُلغى أوامرُه
  ٥ والخروجُ بأيّ سببٍ آخر لا يترك أمراً بعده
  ٦ وتغييرُ الإعداد يتبعه المفتوح: بطاقتُه ساعتَه، وأمرُه لدى الوسيط في الدقيقة التالية بعلامةٍ جديدة
  ٨ ‏D1244 («أريده عندما تظهر كلمة محفوظ أن يكون صادقاً»): لا تُقال إلا لأمر بيعٍ قائمٍ لدى الوسيط الآن، بسعره هو
  ٧ ‏D1242 («الخروج لم يخرج بالرغم أنه وصل لأعلى من 20% ثم نزل… لا يكون معلقاً أو بطيء التصرف»): متى بلغ الربحُ خُمسَ الثمن حُفظ نصفُه، ويُباع من دقيقته
"""
import asyncio
import copy  # noqa: F401 — يقرؤه الحسابُ الوهميُّ
import datetime as dt
import importlib.util
import os
import sys
import tempfile
import types
from pathlib import Path
from types import SimpleNamespace as NS
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d1238_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
from app.core.config import settings                # noqa: E402
from app.services import broker_ibkr as BK          # noqa: E402
from app.services import broker_mirror as BM        # noqa: E402
from app.services import econ_calendar as EC        # noqa: E402
from app.services import market_side as MS          # noqa: E402
from app.services import options_chain as OC        # noqa: E402
from app.services import saqr_day as DY             # noqa: E402
from app.services import saqr_trader as T           # noqa: E402
from app.services import uoa as U                   # noqa: E402

src = lambda p: (ROOT / p).read_text(encoding="utf-8")                # noqa: E731
NY, UTC = ZoneInfo("America/New_York"), dt.timezone.utc
settings.IBKR_BRIDGE_TOKEN = "t0k"
BM.LOOK_S = 0
_f, _d, _r = (src(f"scripts/audit/{x}.py") for x in ("flow_put_d1156", "day_d1232", "risk_d1236"))
spec = importlib.util.spec_from_file_location("sp_bridge", ROOT / "docker/ibgw/bridge.py")
BR = importlib.util.module_from_spec(spec)
spec.loader.exec_module(BR)
fail = 0
exec(_f[_f.index("def check(ok"):_f.index("def walk(")] + _f[_f.index("class Account:"):_f.index("def run(A,")])
DAY, NEXT, FAR = "2026-12-14", "2026-12-15", "2026-12-18"
exec(_d[_d.index("# ══ السوقُ المصنوع ══"):_d.index("# ٣ العقد")])
exec(_d[_d.index("def spot_for("):_d.index("spot_for(r | ")])
exec(_r[_r.index("def opened("):_r.index("# ٢ النصيبُ")])
check, at, Account, go, book, opened, spot_for, SPOT, SIDE = (globals()[k] for k in ("check", "at", "Account", "go", "book", "opened", "spot_for", "SPOT", "SIDE"))
SIDE["rows"] = lambda hm: (32, 40, 5, 5)

# ١ البوّابة
O = {"ref": "saqr:day:2026-12-14-SPY-s1:out", "sym": "SPY", "expiry": "20261215", "strike": 702.0, "right": "C", "side": "SELL", "qty": 2, "kind": "STP", "stop": .87, "oca": "saqr:day:2026-12-14-SPY:x"}
TR = {**O, "ref": "saqr:day:2026-12-14-SPY-s2:out", "kind": "TRAIL", "stop": 1.77, "pct": 15.0}
bad = {"شراء": {"side": "BUY"}, "بلا مجموعة": {"oca": None}, "مؤجَّل": {"gat": "20261214 15:50:00 US/Eastern"}, "بلا سعر": {"stop": None}, "صفر": {"stop": 0}, "نصٌّ": {"stop": "x"}, "كميّة": {"qty": 9}, "بلا نسبة": {"kind": "TRAIL"}, "نسبةٌ ضيّقة": {"kind": "TRAIL", "pct": 1},
       "نسبةٌ واسعة": {"kind": "TRAIL", "pct": 90}, "علامة": {"ref": "x"}, "الأساسي": {"acct": "live"}, "نوعٌ آخر": {"kind": "STP LMT"}}
let = [n for n, x in bad.items() if BR.check_order({**O, **x})[0]]
got = BR.check_order(O)[0], BR.check_order(TR)[0]
SENT: list = []


class IB:
    def __init__(self, own=2.0):
        self.own, self.t = own, []

    def isConnected(self):
        return True

    async def reqOpenOrdersAsync(self):
        return []

    async def reqPositionsAsync(self):
        return [NS(account="DU1234567", contract=NS(conId=7), position=self.own)]

    trades = openTrades = lambda self: self.t
    fills = lambda self: []

    async def qualifyContractsAsync(self, c):
        c.conId = 7
        return [c]

    def placeOrder(self, c, od):
        od.orderId = od.permId = len(self.t) + 1
        self.t.append(NS(contract=c, order=od, orderStatus=NS(status="PreSubmitted", filled=0.0, remaining=float(od.totalQuantity)), log=[]))
        SENT.append(od)
        return self.t[-1]


m = types.ModuleType("ib_async")
m.Option = lambda *a, **k: NS(secType="OPT")
m.Stock = lambda *a, **k: NS(conId=0)
m.LimitOrder = lambda a, q, p: NS(action=a, totalQuantity=q, lmtPrice=p, orderType="LMT")
m.MarketOrder = lambda a, q: NS(action=a, totalQuantity=q, orderType="MKT", lmtPrice=0.0)
m.Order = lambda **k: NS(**{"lmtPrice": 0.0, **k})
sys.modules["ib_async"] = m


async def real(*orders, own=2.0):
    keep = asyncio.sleep
    BR.asyncio.sleep = lambda s: keep(0)
    try:
        ln = BR.Link(IB(own))
        ln.accts = ["DU1234567"]
        return [await ln.place(o) for o in orders]
    finally:
        BR.asyncio.sleep = keep


on, BR.orders_on, BR.freed_at = BR.orders_on, lambda: True, lambda: None
EOD = {**{k: v for k, v in O.items() if k != "stop"}, "ref": "saqr:day:2026-12-14-SPY:tx", "kind": "MKT", "gat": "20261214 15:50:00 US/Eastern", "tif": "GTC"}
ans = asyncio.run(real(EOD, O, TR))
other = asyncio.run(real(EOD, {**O, "oca": "saqr:day:2026-12-14-QQQ:x"}))
s, t = SENT[1], SENT[2]
check(not let and [x["kind"] for x in got] == ["STP", "TRAIL"] and (got[0]["stop"], got[1]["stop"], got[1]["pct"]) == (.87, 1.77, 15.0) and [a[0] for a in ans] == [200] * 3 and other[1][0] == 422
      and (s.orderType, s.auxPrice, s.action, s.totalQuantity, s.ocaGroup, s.ocaType, s.tif) == ("STP", .87, "SELL", 2, O["oca"], 1, "DAY") and (t.orderType, t.trailStopPrice, t.trailingPercent, t.ocaGroup) == ("TRAIL", 1.77, 15.0, O["oca"]) and not hasattr(t, "goodAfterTime"),
      "١ الوقفان يُقبلان بيعاً لما يُملك في مجموعة إلغائه، ويصلان IBKR بنوعيهما وسعريهما ونسبته، وما خالف يُرفض", (let, [a[0] for a in ans], other))

rests = lambda A: {o["kind"]: (o.get("stop"), o.get("pct"), o["ref"].split(":")[2][-2:], o["oca"] == f"saqr:day:{DAY}-SPY:x") for o in A.orders if o["kind"] in ("STP", "TRAIL")}      # noqa: E731


def move(A, x):
    A.bid = round(spot_for(DY.load()["rows"][0], x), 2)


# ٢ الإيداع
A, st = opened()
r, p = DY.load()["rows"][0], st["positions"][0]
fp = r["bk"]["fill_px"]
first, arm = rests(A), p["arm"]
move(A, (arm - .03) / fp)
go(A, "11:00", "11:02", st)
near = rests(A)
move(A, (arm + .03) / fp)
go(A, "11:02", "11:04", st)
armed, hi = rests(A), DY.load()["rows"][0]["bk"]["hi"]
check([DY.arm(1.74, .15), DY.arm(1.0, .3), DY.arm(2.0, 0)] == [2.09, 1.48, None] and first == near == {"STP": (int(fp * 50) / 100, None, "s1", True)} and set(armed) == {"STP", "TRAIL"} and armed["TRAIL"][1:] == (15.0, "s2", True) and armed["STP"] == (int(100 * DY.step_up(fp, hi) + 1e-6) / 100, None, "s1", True) and abs(armed["TRAIL"][0] - .85 * hi) <= .011 and armed["TRAIL"][0] >= fp + .02
      and sum(o["kind"] == "MKT" for o in A.orders) == 1, "٢ وقفُ الخسارة مع الشراء، والمتحرّكُ متى بلغ سعرَ بدئه المكتوبَ على بطاقته، ومعهما بيعُ آخر اليوم في مجموعةٍ واحدة", (first, near, armed, arm, hi))

# ٣ والخادمُ متوقّف
A.bid = round(fp * 1.9, 2)
A.trade()
top = next(o["stop"] for o in A.orders if o["kind"] == "TRAIL")
A.bid = round(top - .01, 2)
A.trade()
alone = (A.own, len(A.orders))
b, c = go(A, "11:40", "11:42", st)["rows"][0]["bk"], (st["closed"] or [{}])[0]
check(abs(top - .85 * round(fp * 1.9, 2)) < .001 and alone == (0, 0) and b["state"] == "closed" and b["out"] == c.get("reason") == "lock" and b["exit_px"] == c["exit_px"] == A.bid and round(b["pl"], 2) == round(c["pl"], 2) > 0 and st["positions"] == [] and round(st["cash"], 2) == round(250 + b["pl"], 2),
      "٣ يصعد وقفُه لدى الوسيط ويبيع ولو توقّف الخادم، ثمّ تُقيَّد النتيجةُ بسببها وسعرها في الموضعين", (top, alone, b.get("out"), c.get("pl")))
A, st = opened()
A.bid = round(fp * .4, 2)
A.trade()
b, c = go(A, "11:40", "11:42", st)["rows"][0]["bk"], (st["closed"] or [{}])[0]
check(A.own == 0 and b["out"] == c.get("reason") == "stop" and b["exit_px"] == c["exit_px"] == A.bid and c["pl"] < 0, "٣ب ووقفُ الخسارة كذلك", (b.get("out"), c.get("pl")))


# ٤ الوسيطُ لا يقبل، أو لا ينفّذ
class Deaf(Account):
    """يحفظ الوقفَ ولا ينفّذه."""

    def trade(self):
        for o in self.orders:
            if o["kind"] in ("STP", "TRAIL"):
                o["stop"], o["pct"] = 0.0, 100.0
        super().trade()


class Refuse(Account):
    async def place(self, o):
        if o["kind"] in ("STP", "TRAIL"):
            self.log.append(o)
            return None, "رفضته IBKR (الرمز 387)"
        return await super().place(o)


when = {}
for cls in (Refuse, Deaf):
    was, globals()["Account"] = Account, cls
    A, st = opened()
    globals()["Account"] = was
    go(A, "10:44", "10:50", st)
    tries = sum(o["kind"] == "STP" for o in A.log)
    move(A, .45)
    for n in range(1, 6):
        b = go(A, f"11:0{n}", f"11:0{n + 1}", st)["rows"][0]["bk"]
        if b["state"] != "exits":
            break
    go(A, "11:08", "11:11", st)
    when[cls.__name__] = (n, tries, A.own, A.orders, st["closed"][0]["reason"])
check(when == {"Refuse": (1, 3, 0, [], "stop"), "Deaf": (3, 1, 0, [], "stop")}, "٤ ما رفضه الوسيطُ يبيعه صقر من دقيقته ولا يُعاد إرسالُه فوق ثلاث، وما حفظه ولم ينفّذه يبيعه صقر في الثالثة", when)

# ٤ب ‏D1245: قبله ثمّ أسقطه
class Drop(Account):
    """يقبل الوقفَ ثمّ يُسقطه: أوّلَ ‏lose مرّاتٍ."""
    lose = 1

    def trade(self):
        super().trade()
        gone = [o for o in self.orders if o["kind"] == "STP"]
        if gone and self.lose:
            self.lose -= 1
            self.orders = [o for o in self.orders if o not in gone]


back = {}
for k in (1, 9):
    Drop.lose, was, globals()["Account"] = k, Account, Drop
    A, st = opened()
    globals()["Account"] = was
    go(A, "10:44", "10:56", st)
    refs = [o["ref"] for o in A.log if o["kind"] == "STP"]
    here = [o["ref"] for o in A.orders if o["kind"] == "STP"]
    move(A, .45)
    go(A, "11:00", "11:03", st)
    back[k] = (len(refs), len(set(refs)), here == refs[-1:], A.own, len(A.orders), st["closed"][0]["reason"])
check(back == {1: (2, 2, True, 0, 0, "stop"), 9: (4, 4, False, 0, 0, "stop")}, "٤ب ‏D1245 وما أسقطه الوسيطُ بعد قبوله يُودَع من جديدٍ بعلامةٍ جديدة، ثلاثاً على الأكثر، ثمّ يحرسه صقر", back)


# ٤ج ‏D1245: باعه المالكُ بنفسه في تطبيق الوسيط
def byhand(A, st, n, hm, px, ref=None, old=False):
    """بيعٌ من خارج صقر على العقد نفسِه — ولا يعرف الوسيطُ أنّ أوامرَ صقر له."""
    c = next(o for o in A.log if o["side"] == "BUY")
    A.own -= n
    A.fills.append({"sec": "OPT", "sym": c["sym"], "expiry": c["expiry"], "strike": c["strike"], "right": c["right"], "ref": ref, "side": "SLD", "qty": float(n), "px": px, "fee": .7, "exec": f"e{len(A.fills)}", "t": at(DAY, "09:40" if old else hm).isoformat()})


A, st = opened()
fp, cash = DY.load()["rows"][0]["bk"]["fill_px"], st["cash"]
move(A, 1.3)
go(A, "11:00", "11:03", st)
had = len(A.orders)
byhand(A, st, 1, "11:03", 2.0)
go(A, "11:03", "11:04", st)
c, sent = st["closed"][0], len(A.log)
one = (had, A.orders, A.own, c["reason"], c["exit_px"], c["fee_out"], round(st["cash"] - cash, 2), st["positions"])
go(A, "11:04", "11:30", st)
A2, st2 = opened(3000.0, lots=3)
move(A2, 1.3)
go(A2, "11:00", "11:03", st2)
byhand(A2, st2, 1, "11:03", 2.0)
go(A2, "11:03", "11:05", st2)
p, c = st2["positions"][0], st2["closed"][0]
two = (p["qty"], c["qty"], c["reason"], c["exit_px"], sorted({o["qty"] for o in A2.orders}), sorted(o["kind"] for o in A2.orders), p["kept"] and p["kept"]["px"] > p["entry_px"])
A2.bid = .3
A2.trade()
go(A2, "11:05", "11:08", st2)
two += (A2.own, len(A2.orders), len(st2["positions"]), sum(x["qty"] for x in st2["closed"]))
A3, st3 = opened()
byhand(A3, st3, 0, "11:00", 2.0, old=True)
A3.fills[-1]["qty"] = 1.0
go(A3, "11:00", "11:03", st3)
check(one == (3, [], 0, "manual", 2.0, .7, 199.3, []) and len(A.log) == sent and two == (2, 1, "manual", 2.0, [2], ["MKT", "STP", "TRAIL"], True, 0, 0, 0, 3) and len(st3["positions"]) == 1,
      "٤ج ‏D1245 وما باعه المالكُ بنفسه في تطبيق الوسيط: يُقيَّد بسعره وعمولته وتُلغى أوامرُ خروجه، وما بقي من عقودها تُودَع أوامرُه بعدده — وبيعٌ سبق شراءَها ليس منها", (one, len(A.log) - sent, two, len(st3["positions"])))

# ٥ الخروجُ بغيرهما
left = {}
for name in ("manual", "eod", "flip", "lmt"):
    A, st = opened()
    move(A, 1.3)
    go(A, "11:00", "11:03", st)
    two = len(rests(A))
    if name == "manual":
        asyncio.run(T.manual_close(st["positions"][0]["id"], "us"))
    if name == "lmt":
        asyncio.run(T.close_limit(st["positions"][0]["id"], round(A.bid * .99, 2), "us"))
    if name == "flip":
        SIDE["rows"] = lambda hm: (18, 40, -2, -1)
    go(A, *(("15:49", "15:56") if name == "eod" else ("11:05", "11:10")), st)
    SIDE["rows"] = lambda hm: (32, 40, 5, 5)
    left[name] = (two, A.own, len(A.orders), (st["closed"] or [{}])[0].get("reason"))
check(left == {k: (2, 0, 0, k) for k in left}, "٥ أمرُ المالك وآخرُ اليوم وانقلابُ الجهة: يخرج مرّةً ولا يبقى بعده أمر", left)

# ٦ الإعدادُ والمفتوح
A, st = opened()
p = st["positions"][0]
step = lambda a, b: (go(A, a, b, st), rests(A))[1]                       # noqa: E731
move(A, 1.0)
T.apply_settings(st, {"cut": 0})
now0 = (p["cut"], p["arm"] == arm, "STP" in rests(A))
off = step("11:00", "11:01")
said = " ".join(p["why"])
T.apply_settings(st, {"cut": 25, "trail": 0})
now1 = (p["cut"], p["arm"])
tight = step("11:01", "11:02")
T.apply_settings(st, {"cut": None, "trail": 10, "aim": 50})
now2 = (p["cut"], p["aim"], p["arm"] == DY.arm(fp, .1))
move(A, 1.3)
back = step("11:02", "11:04")
T.apply_settings(st, {"trail": 30})
now3 = p["lock"]
wide = step("11:04", "11:06")
refs = [o["ref"] for o in A.log if o["kind"] in ("STP", "TRAIL")]
check(now0 == (0, True, True) and off == {} and "وقف الخسارة" not in said and "الوقف المتحرك 15%" in said and now1 == (.25, None) and tight == {"STP": (int(fp * 75 + 1e-6) / 100, None, "s3", True)} and now2 == (.5, .5, True) and back["STP"][2] == "s3" and back["TRAIL"][1:3] == (10.0, "s4")
      and now3 is None and set(wide) == {"STP"} and wide["STP"][2] == "s6" and len(set(refs)) == 4 and [o["ref"].split(":")[2][-2:] for o in A.orders if o["kind"] == "MKT"] == ["s8"] and A.own == 1 and st["closed"] == [],
      "٦ «بلا وقف» وكلُّ تغييرٍ يظهر على بطاقة المفتوح ساعتَه، ويتبعه أمرُه لدى الوسيط في الدقيقة التالية، ولا يُباع به", (now0, off, now1, tight, now2, back, now3, wide, refs))
move(A, 1.6)
b = go(A, "11:10", "11:13", st)["rows"][0]["bk"]
check(b["state"] == "closed" and st["closed"][0]["reason"] == "take" and not A.orders, "٦ب والهدفُ الذي وُضع بعد الشراء يعمل", b.get("out"))
A, st = opened()
was = [p.get(k) for p in st["positions"] for k in ("cut", "arm")]
T.apply_settings(st, {"size": 20, "lots": 2})
go(A, "11:00", "11:02", st)
check([p.get(k) for p in st["positions"] for k in ("cut", "arm")] == was and DY.load()["rows"][0]["qty"] == 1 and A.own == 1, "٦ج وحجمُ الصفقة وعددُ العقود للصفقة القادمة وحدَها", was)

# ٧ نصفُ الربح
fl = [DY.floor(1.74, x, .15, True) for x in (2.0, 2.0467, 2.1378, 2.4, 3.0)] + [DY.floor(1.74, 2.1378, .15), DY.floor(1.74, 2.1378, 0, True)]
A, st = opened()
p = st["positions"][0]
levels = []
for x in (1.15, 1.23, 1.235, 1.30, 1.27, 1.5):
    move(A, x)
    b = go(A, "11:00", "11:01", st)["rows"][0]["bk"]
    levels.append((round(b["hi"] / fp, 2), rests(A)["STP"][0], rests(A)["STP"][2], sum(o["kind"] == "STP" for o in A.orders)))
want = [round(int(100 * (fp + .5 * (x * fp - fp)) + 1e-6) / 100, 2) for x in (1.23, 1.30)]
check([v and round(v, 3) for v in fl] == [None, None, 1.939, 2.07, 2.55, 1.817, None] and [v[2] for v in levels] == ["s1"] * 6 and [v[3] for v in levels] == [1] * 6 and abs(levels[1][1] - want[0]) <= .011 and abs(levels[3][1] - want[1]) <= .011 and A.own == 1 and p["lock"] and abs(p["lock"] - .85 * b["hi"]) < .01,
      "٧ من 20٪ يُرفع وقفُه إلى نصف الربح ثمّ يصعد معه ولا ينزل، ومتى علا المتحرّكُ فوقه فالعملُ له، وأمرُ وقفٍ واحدٌ في كلّ حين", (fl, levels, want, p["lock"], b["hi"]))
A, st = opened()
move(A, 1.23)
go(A, "11:00", "11:01", st)
up = rests(A)["STP"][0]
A.bid = round(up - .01, 2)
A.trade()                                                              # والخادمُ متوقّف
sold = A.own
b, c = go(A, "11:20", "11:22", st)["rows"][0]["bk"], (st["closed"] or [{}])[0]
check(sold == 0 and b["out"] == c.get("reason") == "lock" and c["pl"] > 0 and c["exit_px"] >= fp + .4 * .23 * fp - .02 and not A.orders, "٧ب وما بلغ 23٪ ثمّ نزل يبيعه الوسيطُ عند نصف ربحه ولو توقّف الخادم، وبسببه في الموضعين", (up, b.get("out"), c.get("pl"), c.get("exit_px")))
was, globals()["Account"] = Account, Refuse
A, st = opened()
globals()["Account"] = was
move(A, 1.23)
go(A, "11:00", "11:01", st)
move(A, 1.10)
b = go(A, "11:01", "11:02", st)["rows"][0]["bk"]
gat = [o["gat"] for o in A.log if o["kind"] == "MKT" and "-x" in o["ref"]]
A, st = opened()
move(A, 1.23)
go(A, "11:00", "11:01", st)
T.apply_settings(st, {"trail": 15})
go(A, "11:01", "11:02", st)
own = (rests(A), st["positions"][0]["lock"], " ".join(DY.reason(DY.load()["rows"][0])))
check(b["state"] in ("closing", "closed") and b["out"] == "lock" and gat == ["20261214 11:01:10 US/Eastern"], "٧ج وما لم يحفظه الوسيطُ يبيعه صقر من دقيقته، ووقتُ أمره بعد ثوانٍ لا بعد دقيقة", (b["state"], b.get("out"), gat))
check(abs(own[0]["STP"][0] - own[1]) < .02 and own[0]["TRAIL"][1] == 15.0 and abs(own[1] - .85 * 1.23 * fp) < .02 and "نصف الربح" not in own[2] and '"half": c["trail"] is None' in src("backend/app/services/saqr_day.py"), "٧د ومتى حدّد المالكُ متحرّكَه عُمل به وحدَه", own)

# ٨ «محفوظ» صادقة
class Odd(Account):
    """يقبل الوقفَ ثمّ يُظهره بحالٍ آخر، أو بكميّةٍ أقلّ."""
    how: dict = {}

    async def snapshot(self, *a, **k):
        d, e = await super().snapshot(*a, **k)
        return {**d, "orders": [{**o, **(self.how if o["type"] in ("STP", "TRAIL") else {})} for o in d["orders"]]}, e


def saved(x=1.23, cls=Account, **how):
    """(بعد دقيقةٍ من بلوغه، بعد دقيقتين) كما على البطاقة — ثمّ الحسابُ والمحفظة."""
    was, globals()["Account"], Odd.how = Account, cls, how
    A, st = opened()
    globals()["Account"] = was
    move(A, x)
    out = []
    for a, b in (("11:00", "11:01"), ("11:01", "11:02")):
        go(A, a, b, st)
        out.append(st["positions"][0].get("kept"))
    return *out, A, st


one, two, A, st = saved()
stp = next(o for o in A.orders if o["kind"] == "STP")
A.bid = stp["stop"]
A.trade()
go(A, "11:02", "11:04", st)
real_pl = st["closed"][0]["pl"]
odd = {n: saved(1.23, c, **h)[1] for n, c, h in (("رفضٌ", Refuse, {}), ("ملغى", Odd, {"status": "Cancelled"}), ("معطَّل", Odd, {"status": "Inactive"}), ("لم يصل", Odd, {"status": "PendingSubmit"}), ("بلا سعر", Odd, {"stop": None}))}
low = saved(1.1)[1]
_, k1, A, st = saved()
T.apply_settings(st, {"trail": 0})
k2 = st["positions"][0]["kept"]
go(A, "11:02", "11:04", st)
k3 = st["positions"][0]["kept"]
check(one == two and two and two["px"] == stp["stop"] and abs(two["pl"] - real_pl) <= .02 and real_pl > 0, "٨ لا يُقال «محفوظ» حتى يُرى الأمرُ قائماً في قائمة الوسيط، وبسعره هو، والمبلغُ ما يدخل المحفظةَ إن بِيع به بعد العمولة", (one, two, real_pl))
check(all(v is None for v in odd.values()) and low is None, "٨ب وما رُفض أو أُلغي أو لم يستقرّ لدى الوسيط، أو كان دون كلفة الصفقة، لا يُقال عنه محفوظ", (odd, low))
check(k1 and k2 is None and k3 is None, "٨ج ومتى غُيّر الإعدادُ سقطت الكلمةُ ساعتَها حتى يؤكّد الوسيطُ الأمرَ الجديد", (k1, k2, k3))

# ٩ الواجهة
deal, br = (src(f"frontend/src/components/saqr/{x}.tsx") for x in ("SaqrDeal", "SaqrBroker"))
check('"بلا وقف"' in deal and "الوقف المتحرك من <Num v={px(arm)} />" in deal and "p.lock == null ? p.arm : null" in deal and "o.stop != null" in br and '"stop": num(t.order.trailStopPrice' in src("docker/ibgw/bridge.py"), "٩ البطاقةُ تقول «بلا وقف» وسعرَ بدء الوقف المتحرّك، وقائمةُ الأوامر تعرض سعرَ الوقف")

print("نظيف ✔" if not fail else f"عطبٌ في {fail} ✖")
sys.exit(1 if fail else 0)

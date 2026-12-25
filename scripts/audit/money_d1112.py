#!/usr/bin/env python3
"""حارسُ D1112 — المالُ الحقيقيّ: ما قد يضيع بين التطبيق والوسيط وIBKR (المالك 2026-12-22: «حافظ عليه من النزيف لأنّ المال حقيقي»).

حسابٌ نقديٌّ وهميٌّ كحساب IBKR الأساسيّ (نقدٌ مسوّى، وأوامرُ تبقى عندها ولو نسيتها ذاكرةُ الوسيط، وتنفيذٌ يصل على أجزاء) — وأمامه الوسيطُ الحقيقيُّ كلُّه
(‏docker/ibgw/bridge.py) وشيفرةُ صقر الحقيقيّة. ولا يخرج أمرٌ ولا اتّصال:

  ١ طلبان معاً بالعلامة نفسِها ⇐ أمرٌ واحد — وإيقافُ المالك يلغي أمراً في طريقه
  ٢ وسيطٌ أُعيد ولم تصله قائمةُ أوامره ⇐ لا أمرَ ثانياً: يُسأل عنها قبل كلّ أمرٍ جديد، وما لم يُجَب لا يُرسَل
  ٣ المشترياتُ المعلّقةُ محسوبةٌ على النقد المسوّى — فلا يتجاوزه أمران معاً
  ٤ التنفيذُ على أجزاء: يُنتظر باقيه قبل أن يُسجَّل؛ وما نُفّذ بعضُه وحده يُسجَّل بعضُه
  ٥ سقفا العدد والمبلغ للشراء وحده — فلا يحبسان بيعاً لما يملكه الحساب
  ٦ أسهمٌ في الحساب لا يعرفها دفترُ صقر ⇐ إشعارٌ واحدٌ للمالك، ولا تُباع ولا تُحسب
  ٧ في وضع الأساسيّ لا يُقبل من ثلاثين ألف أمرٍ عشوائيٍّ إلا سهمُ TQQQ أو UPRO بعلامة مسار الارتداد
  ٨ دورةٌ معلّقةٌ تُقطع قبل دقائق المزاد — فالقفلُ واحدٌ لهما، ومعه البيع
  ٩ سعرُ المؤشّر أبعدُ من 20٪ عن إغلاق أمس رقمٌ فاسدٌ لا هبوط ⇐ لا قرارَ به
  ١٠ بيعُ المالك مركزَ صقر بيده في IBKR يُسجَّل بيعاً وحده — لا إيداعاً ولا سحباً
  ١١ بيعٌ لم يصل إلى IBKR (بوّابةٌ مفصولةٌ في دقائقه) ⇐ إشعارٌ للمالك في الحال، والمركزُ باقٍ في الدفتر، والمشترياتُ موقوفة
  ١٢ توقّفٌ بين الإرسال والتسجيل ثمّ إعادةُ الخادم والوسيط ⇐ أمرٌ واحدٌ ودفترٌ مطابق
"""
import asyncio
import contextlib
import copy
import datetime as dt
import importlib.util
import json
import os
import random
import sys
import tempfile
import types
from pathlib import Path
from types import SimpleNamespace as NS
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d1112_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
os.environ.update(IBGW_ASKED=os.path.join(_SB, "asked"), IBGW_NOW=os.path.join(_SB, "now"),
                  IBKR_BRIDGE_TOKEN="t0k", IBKR_MODE="live", IBKR_LIVE_ORDERS="yes")
from app.core.config import settings          # noqa: E402
from app.services import broker_ibkr as BK    # noqa: E402
from app.services import broker_mirror as BM  # noqa: E402
from app.services import saqr_rebound as RB   # noqa: E402
from app.services import saqr_trader as T     # noqa: E402

settings.IBKR_BRIDGE_TOKEN, settings.IBKR_MODE, settings.IBKR_LIVE_ORDERS = "t0k", "live", "yes"
NY, UTC, ME = ZoneInfo("America/New_York"), dt.timezone.utc, "U7654321"
fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}{' — ' + str(detail)[:320] if detail != '' else ''}", flush=True)


class Order:
    def __init__(self, action, totalQuantity, lmtPrice=None):
        self.action, self.totalQuantity, self.lmtPrice, self.orderType = action, totalQuantity, lmtPrice, "LMT"
        self.orderRef = self.tif = self.account = self.goodAfterTime = self.ocaGroup = ""
        self.outsideRth, self.ocaType, self.orderId, self.permId = False, 0, 0, 0


fake = types.ModuleType("ib_async")
IDS = {"TQQQ": 1, "UPRO": 2}
fake.Stock = lambda sym, exch, currency="", primaryExchange="": NS(symbol=sym, secType="STK", exchange=exch, currency=currency, primaryExchange=primaryExchange, conId=0,
                                                                  right="", strike=0.0, lastTradeDateOrContractMonth="", multiplier="", localSymbol=sym)
fake.Option = lambda *a, **k: NS(symbol=a[0], secType="OPT", conId=0)
fake.LimitOrder, fake.MarketOrder = Order, lambda a, q: Order(a, q)
sys.modules["ib_async"] = fake
spec = importlib.util.spec_from_file_location("sp_bridge_money", ROOT / "docker/ibgw/bridge.py")
BR = importlib.util.module_from_spec(spec)
spec.loader.exec_module(BR)
os.environ["IBKR_ACCT"] = BR.fp(ME)


class IBKR:
    """خوادمُ IBKR: ما عندها يبقى ولو أُعيد الوسيط. و‏seen ذاكرةُ الوسيط وحدها."""

    def __init__(self, cash=200.0, settled=None, slow=0.0, **own):
        self.cash, self.settled, self.slow, self.own = cash, cash if settled is None else settled, slow, dict(own)
        self.real, self.seen, self.done, self.up, self.deaf = [], [], [], True, False

    def isConnected(self):
        return self.up

    def managedAccounts(self):
        return [ME]

    def disconnect(self):
        self.up = False

    async def accountSummaryAsync(self, acct=""):
        await asyncio.sleep(self.slow)
        gross = sum(q * 50.0 for q in self.own.values())
        return [NS(account=ME, tag=t, value=str(v), currency="USD") for t, v in (("TotalCashValue", self.cash), ("SettledCash", self.settled), ("GrossPositionValue", gross))]

    async def qualifyContractsAsync(self, c):
        await asyncio.sleep(self.slow)
        c.conId = IDS.get(c.symbol, 99)
        return [c]

    async def reqOpenOrdersAsync(self):
        if self.deaf:
            await asyncio.sleep(60)
        self.seen = [t for t in self.real if t.orderStatus.status == "PreSubmitted"]
        return self.seen

    async def reqExecutionsAsync(self, *a):
        return list(self.done)

    async def reqCompletedOrdersAsync(self, *a):
        return []

    def placeOrder(self, c, od):
        od.orderId = od.permId = len(self.real) + 1
        t = NS(contract=c, order=od, orderStatus=NS(status="PreSubmitted", filled=0.0, remaining=float(od.totalQuantity), avgFillPrice=0.0), log=[])
        self.real.append(t)
        self.seen.append(t)
        return t

    def cancelOrder(self, od):
        for t in self.real:
            if t.order is od:
                t.orderStatus.status = "Cancelled"

    def trades(self):
        return list(self.seen)

    def openTrades(self):
        return [t for t in self.seen if t.orderStatus.status == "PreSubmitted"]

    def fills(self):
        return list(self.done) if self.seen else []

    def positions(self, acct=""):
        return [NS(contract=NS(conId=IDS[s], symbol=s), position=q) for s, q in self.own.items() if q]

    async def reqPositionsAsync(self):                             # ‏D1138: تُسأل عنها لحظةَ البيع
        return self.positions()

    def portfolio(self, acct):
        return [NS(contract=NS(**{**vars(fake.Stock(s, "SMART", "USD")), "conId": IDS[s]}), position=q, averageCost=50.0, marketPrice=50.0, marketValue=q * 50.0, unrealizedPNL=0.0, realizedPNL=0.0) for s, q in self.own.items() if q]

    def fill(self, n, px, t=None, last=True, fee=0.35):
        t = t or self.real[-1]
        o, s = t.order, 1 if t.order.action == "BUY" else -1
        self.own[t.contract.symbol] = self.own.get(t.contract.symbol, 0) + s * n
        self.cash -= s * n * px + fee
        self.settled -= n * px + fee if s > 0 else fee
        self.done.append(NS(contract=t.contract, execution=NS(time=dt.datetime.now(UTC), side="BOT" if s > 0 else "SLD", shares=float(n), price=px, orderRef=o.orderRef, execId=f"e{len(self.done)}", permId=o.permId),
                            commissionReport=NS(execId="x", commission=fee)))
        t.orderStatus.filled += n
        t.orderStatus.remaining -= n
        if last:
            t.orderStatus.status = "Filled"


def link(ib):
    ln = BR.Link(ib)
    ln.accts, ln.since = [ME], 1.0
    return ln


async def ask(ln, method, path, body=None):
    code, d = await BR.route(ln, method, path, {"x-bridge-token": "t0k"}, json.dumps(body or {}).encode())
    return (d, None) if code == 200 else (None, d.get("error") or str(code))


def join(ib):
    """التطبيقُ ⇐ الوسيطُ الحقيقيُّ ⇐ الحسابُ الوهميّ."""
    ln = link(ib)
    BK._get = lambda path, timeout=0: ask(ln, "GET", path)
    BK._post = lambda path, payload, timeout=0: ask(ln, "POST", path, payload)
    return ln


REAL = asyncio.sleep
BM.asyncio = NS(sleep=lambda s: REAL(0))
BR.asyncio = NS(**{k: getattr(asyncio, k) for k in ("wait_for", "TimeoutError", "get_running_loop", "ensure_future", "Lock")}, sleep=lambda s: REAL(0))
_wf = asyncio.wait_for
BR.asyncio.wait_for = lambda aw, t: _wf(aw, min(t, 0.4))           # مهلُ الوسيط كما هي ترتيباً، وأقصرُ زمناً
BUY = {"sec": "STK", "acct": "live", "sym": "TQQQ", "ref": "saqr:main:dip-2026-12-23-TQQQ:in", "side": "BUY", "qty": 1, "kind": "LOC", "lmt": 57.0}
SELL = {**BUY, "ref": "saqr:main:dip-2026-12-24-TQQQ:out", "side": "SELL", "lmt": 45.0}


# ١
async def twice():
    ib = IBKR(slow=0.05)
    ln = link(ib)
    got = await asyncio.gather(*(ask(ln, "POST", "/order", BUY) for _ in range(3)))
    ib2 = IBKR(slow=0.05)
    ln2 = link(ib2)
    way = asyncio.ensure_future(ask(ln2, "POST", "/order", BUY))
    await REAL(0.02)                                               # أوقف المالكُ والأمرُ في طريقه
    cut, _ = await ask(ln2, "POST", "/cancel", {"prefix": BUY["ref"]})
    await way
    return len(ib.real), [bool(d and d.get("again")) for d, _ in got], cut, [t.orderStatus.status for t in ib2.real]


n, again, cut, left = asyncio.run(twice())
check(n == 1 and sorted(again) == [False, True, True] and cut == {"cancelled": 1} and left == ["Cancelled"],
      "١ ثلاثةُ طلباتٍ معاً بالعلامة نفسِها ⇐ أمرٌ واحدٌ عند IBKR، وإيقافٌ يصل والأمرُ في طريقه يلغيه", f"أوامرُ IBKR {n} · {again} · {cut} · {left}")


# ٢
async def forgot():
    ib = IBKR()
    await ask(link(ib), "POST", "/order", BUY)
    ib.seen = []                                                   # أُعيد الوسيطُ وانقضت مهلةُ قائمة الأوامر عند الاتّصال
    ok, e1 = await ask(link(ib), "POST", "/order", BUY)
    one, ib.seen, ib.deaf = len(ib.real), [], True                 # ثمّ أُعيد والبوّابةُ لا تجيب عن القائمة
    no, e2 = await ask(link(ib), "POST", "/order", BUY)
    return one, ok, no, e2, len(ib.real)


one, ok, no, e2, tot = asyncio.run(forgot())
check(one == 1 and ok and ok.get("again") and no is None and tot == 1, "٢ وسيطٌ نسي أوامرَه بعد إعادته لا يرسل أمراً ثانياً — يسأل IBKR عنها أوّلاً، وما لم تُجب لا يُرسَل", f"أوامرُ IBKR {tot} · {e2}")


# ٣
async def two_buys():
    ib = IBKR(cash=200.0)
    ln = link(ib)
    a, _ = await ask(ln, "POST", "/order", {**BUY, "qty": 3})      # ‏171$
    b, err = await ask(ln, "POST", "/order", {**BUY, "sym": "UPRO", "ref": "saqr:main:dip-2026-12-23-UPRO:in", "lmt": 120.0})
    return a, b, err, len(ib.real)


a, b, err, tot = asyncio.run(two_buys())
check(a and b is None and tot == 1, "٣ المشترياتُ المعلّقةُ محسوبةٌ على النقد المسوّى: 171$ معلّقةٌ من 200$ ⇐ لا أمرَ بـ120$ بعدها", err)

# ٥ (قبل الرابع: حدودُ الوسيط وحدها)
q1, e1 = BR.check_order({**SELL, "qty": 900, "lmt": 50.0})
q2, e2 = BR.check_order({**BUY, "qty": BR.MAX_SHARES + 1, "lmt": 5.0})
q3, e3 = BR.check_order({**BUY, "qty": 250, "lmt": 57.0})
ib = IBKR(TQQQ=900)
sold = asyncio.run(ask(link(ib), "POST", "/order", {**SELL, "qty": 900, "lmt": 50.0}))
over = asyncio.run(ask(link(IBKR(TQQQ=900)), "POST", "/order", {**SELL, "qty": 901, "lmt": 50.0}))
check(q1 and sold[0] and over[0] is None and q2 is None and q3 is None, "٥ سقفا الوسيط للشراء وحده: 900 سهمٍ يملكها الحسابُ تُباع كلُّها، و901 لا، والشراءُ فوق سقفَيه مرفوض", f"{e1 or 'قُبل البيع'} · {over[1]} · {e2} · {e3}")


# ٤ التنفيذُ على أجزاء — من أمر صقر إلى تسجيله (‏D1133: ومسارُ الارتداد لا يعمل في الأساسيّ قبل اكتمال امتحان مزاد الأسهم)
from app.services import broker_drill as BD   # noqa: E402
BD.save({**BD.load(), "clean": 10, "done": "2026-12-20T21:00:00+00:00"})


def at(day, hh, mm, ss=0):
    return dt.datetime(2026, 12, day, hh, mm, ss, tzinfo=NY)


def go(coro, now):
    T._now = lambda: now.astimezone(UTC)
    return asyncio.run(coro)


FALL, BOX = [300 - i * 0.5 for i in range(260)], {}
DAYS, d = [], dt.date(2026, 12, 21)
while len(DAYS) < 260:
    if d.weekday() < 5:
        DAYS.append(d.isoformat())
    d -= dt.timedelta(days=1)
DAYS = DAYS[::-1]


async def rd(now):
    px = FALL[-1] - 12.0
    return {i: {"dates": DAYS, "closes": FALL, "px": px if i == "QQQ" else FALL[-1] + 6, "seen": px, "fund": f, "bid": 50.0, "ask": 50.0, "last": 50.0, "fund_prev": None} for i, f in RB.PAIRS}, ""


async def official(q, now):
    return BOX.get("px")


READ = RB.read
RB.read, RB.close_px, T.save = rd, official, lambda st: None
CLOCK = (at(22, 9, 30), at(22, 16, 0))


def order(cash=700.0, **own):
    """شراءُ يوم 22 في السوق الهابط بنصف النقد: 7 أسهمٍ من TQQQ بـ50$."""
    ib = IBKR(cash=cash, **own)
    join(ib)
    st = T.fresh(cash, True, "us")
    st["settings"] = {"dip": True}
    go(RB.step(st, at(22, 15, 50).astimezone(UTC), CLOCK, []), at(22, 15, 50))
    return ib, st


def settle(st, mm, ss=0, px=49.0):
    BOX["px"] = px
    return go(RB.settle(st, at(22, 16, mm, ss).astimezone(UTC)), at(22, 16, mm, ss))


ib, st = order()
want = ib.real[0].order.totalQuantity if ib.real else 0
ib.fill(3, 49.0, last=False)
r1 = settle(st, 1)
ib.fill(want - 3, 49.0, fee=0.0)
r2 = settle(st, 2)
p = RB.pos_of(st)
whole = r1 is None and r2 and p and p["qty"] == want == ib.own["TQQQ"] and abs(ib.cash - st["cash"]) < 0.01
ib2, st2 = order()
ib2.fill(3, 49.0)                                                  # نُفّذ منه ثلاثةٌ وحدها وسقط الباقي
part = [settle(st2, m) for m in (1, 2, 3)], settle(st2, 5), RB.pos_of(st2)
check(whole and part[0] == [None] * 3 and part[1] and part[2]["qty"] == 3 and abs(ib2.cash - st2["cash"]) < 0.01,
      "٤ تنفيذٌ وصل على جزأين يُسجَّل كاملاً، وما نُفّذ بعضُه وحده يُسجَّل بعضُه بعد أربع دقائق — والدفترُ والحسابُ متطابقان",
      f"المطلوب {want} · في الحساب {ib.own.get('TQQQ')} · في الدفتر {p and p['qty']} · والجزئيّ {part[2] and part[2]['qty']}")


# ٦ أسهمٌ لا يعرفها الدفتر
SENT = []


async def notify(title, lines, *a, **k):
    SENT.append((title, list(lines)))
import app.services.advisor_memory as AM      # noqa: E402
AM.notify = notify
ib = IBKR(cash=200.0, TQQQ=2)
join(ib)
st = T.fresh(200.0, True, "us")
st["settings"] = {"dip": True}
for mm in (0, 5, 10, 15):
    go(BM.funded(st, at(23, 11, mm).astimezone(UTC)), at(23, 11, mm))
ib.own["TQQQ"] = 3
for mm in (20, 25, 30):
    go(BM.funded(st, at(23, 11, mm).astimezone(UTC)), at(23, 11, mm))
quiet_n, sent0 = len(SENT), len(ib.real)
ib3, st3 = order()
ib3.fill(ib3.real[0].order.totalQuantity, 49.0)
settle(st3, 1)
for mm in (0, 5, 10):
    go(BM.funded(st3, at(23, 11, mm).astimezone(UTC)), at(23, 11, mm))
check(quiet_n == 2 and "2 من أسهم TQQQ" in SENT[0][1][0] and "3 من أسهم TQQQ" in SENT[1][1][0] and len(SENT) == 2 and sent0 == 0 and st["cash"] == 200.0 and BM.channel(st, "BUY") == "broker" and RB.pos_of(st3),
      "٦ أسهمٌ في الحساب لا يعرفها الدفترُ ⇐ إشعارٌ واحدٌ لكلّ عدد، ولا تُباع ولا يتوقّف المسار — ومركزُ صقر نفسُه لا يُشعَر به", SENT)

# ٧
R, passed = random.Random(7), []
GOOD = {"sec": "STK", "acct": "live", "sym": "TQQQ", "ref": "saqr:main:dip-2026-12-23-TQQQ:in", "side": "BUY", "qty": 3, "kind": "LOC", "lmt": 57.0, "tif": "DAY"}
ODD = {"sec": ("OPT", "BIN", None, "FUT", "CASH", "stk"), "sym": ("UPRO", "SQQQ", "SPXU", "SPY", "XSP", "XSPBW", "AAPL", "tqqq", "TQQQ ", ""), "ref": ("saqr:main:a:out", "saqr:test:a:in", "saqr:lab:a:in", "manual", ""), "side": ("SELL", "buy", None),
       "qty": (1, 300, 301, 1000, 0, -1, 1.5, True, "2"), "kind": ("LMT", "MKT", "STP", "MOC"), "lmt": (0.5, None, 0, -5, 1e9, 2000, "57"), "tif": ("GTC", "OPG"), "gat": ("20261223 15:45:00 US/Eastern",), "oca": ("saqr:main:a:x",), "right": ("C", "P"), "strike": (700.0,), "expiry": ("20261224",)}
for _ in range(30000):                                             # أمرٌ صحيحٌ تُفسَد منه خانةٌ إلى أربع — أقربُ ما يكون إلى القبول
    o = dict(GOOD)
    for k in R.sample(sorted(ODD), R.randint(0, 4)):
        o[k] = R.choice(ODD[k])
    got, err = BR.check_order(o)
    if got:
        passed.append((got["sec"], got["sym"], got["kind"], got["tif"], o["ref"].startswith("saqr:main:"), got["side"] == "SELL" or got["qty"] * got["lmt"] <= BR.MAX_SH_NOTIONAL and got["qty"] <= BR.MAX_SHARES))
kinds = set(passed)
check(len(passed) > 1000 and all(s == "STK" and y in ("TQQQ", "UPRO") and k in ("LMT", "LOC") and t == "DAY" and r and n for s, y, k, t, r, n in kinds),
      "٧ في وضع الأساسيّ: ثلاثون ألف أمرٍ عشوائيّ، ولم يُقبل إلا سهمُ TQQQ أو UPRO بسعرٍ محدَّدٍ لليوم وبعلامة المسار", f"قُبل {len(passed)} · الأنواع {len(kinds)}")

# ٨
import app.scheduler.scheduler as SC          # noqa: E402


async def stuck():
    async with T._LOCK:
        await asyncio.Event().wait()
LIM, REAL_CYCLE = [], T.cycle


def short(aw, t):
    LIM.append(t)
    return _wf(aw, 0.05)
async def tick():
    with contextlib.suppress(asyncio.TimeoutError):                # شيفرةٌ بلا حدٍّ تُحسب إخفاقاً لا تعليقاً للحارس
        await _wf(SC.job_saqr_cycle(), 2)
T._LOCK, T.cycle, asyncio.wait_for = asyncio.Lock(), stuck, short
asyncio.run(tick())
settings.IBKR_MODE = "paper"
asyncio.run(tick())
settings.IBKR_MODE, T.cycle, asyncio.wait_for = "live", REAL_CYCLE, _wf
check(LIM == [240, 1500] and not T._LOCK.locked(), "٨ دورةٌ معلّقةٌ في الحساب الأساسيّ تُقطع بعد أربع دقائق ويُفكّ قفلُها — فدورةُ 15:45 لا تمنع قرارَ 15:50", LIM)

# ٩
import app.services.live_quote as LQ          # noqa: E402
import app.services.market_data as MD         # noqa: E402
NOW = at(22, 15, 50)


async def bars(sym, tf="1d", *a, **k):
    return [{"date": x, "close": c} for x, c in zip(DAYS, FALL)]


def quoted(px):
    fresh = {"regularMarketTime": NOW.timestamp() - 20}
    rows = {"QQQ": {**fresh, "regularMarketPrice": px, "regularMarketPreviousClose": FALL[-1]}, "SPY": {**fresh, "regularMarketPrice": FALL[-1] + 6, "regularMarketPreviousClose": FALL[-1]},
            **{f: {**fresh, "regularMarketPrice": 50.0, "bid": 49.99, "ask": 50.01, "regularMarketPreviousClose": 50.0} for f in ("TQQQ", "UPRO")}}

    async def f(syms):
        return {x: rows[x] for x in syms if x in rows}
    return f


MD.market_service.get_bars, RB.read = bars, READ
sent = {}
for name, px in (("هبوطٌ حقيقيّ", FALL[-1] - 12), ("نصفُ السعر", FALL[-1] / 2), ("عُشرُه", FALL[-1] / 10), ("ضعفُه", FALL[-1] * 2)):
    LQ.yahoo_quotes = quoted(px)
    ib = IBKR(cash=500.0)
    join(ib)
    st = T.fresh(500.0, True, "us")
    st["settings"] = {"dip": True}
    go(RB.step(st, NOW.astimezone(UTC), CLOCK, []), NOW)
    sent[name] = len(ib.real), bool((st.get("dip_meta") or {}).get("done"))
RB.read = rd
check(sent == {"هبوطٌ حقيقيّ": (1, True), "نصفُ السعر": (0, False), "عُشرُه": (0, False), "ضعفُه": (0, False)}, "٩ سعرُ مؤشّرٍ فاسدٌ (نصفُه أو عُشرُه أو ضعفُه) لا يُشترى به ويُعاد السؤالُ في الدقيقة التالية", sent)

# ١٠
ib, st = order()
ib.fill(ib.real[0].order.totalQuantity, 49.0)
settle(st, 1)
n, base = RB.pos_of(st)["qty"], len(st.get("fundings") or [])


async def sold_at(p):
    return 51.0, 51.02, 51.0, 999
T.quote_position = sold_at
ib.own["TQQQ"], ib.cash, ib.settled = 0, ib.cash + n * 51 - .35, ib.cash
ib.done = [NS(contract=fake.Stock("TQQQ", "SMART", "USD"), execution=NS(time=dt.datetime.now(UTC), side="SLD", shares=float(n), price=51.0, orderRef="", execId="m1", permId=77), commissionReport=NS(execId="x", commission=.35))]
for mm in range(0, 40, 5):
    for f in (BM.funded, BM.sync):
        go(f(st, at(23, 11, mm).astimezone(UTC)), at(23, 11, mm))
c = (st["closed"] or [{}])[0]
check(not st["positions"] and c.get("exit_px") == 51.0 and len(st.get("fundings") or []) == base and abs(st["cash"] - ib.cash) < 0.01 and len(ib.real) == 1,
      "١٠ باع المالكُ مركزَ صقر من تطبيق IBKR ⇐ صفقةٌ بسعرها هناك، بلا قيدِ إيداعٍ ولا سحبٍ وهميّ، والنقدان متطابقان", f"{c.get('qty')} بـ{c.get('exit_px')} · تمويلات {len(st.get('fundings') or [])} · {st['cash']} = {round(ib.cash, 2)}")

# ١١
ib, st = order()
ib.fill(ib.real[0].order.totalQuantity, 49.0)
settle(st, 1)
p = RB.pos_of(st)
SENT.clear()
ib.up = False
END = at(23, 16, 0)
st["dip_q"] = {"acct": "live", "date": "2026-12-23", "close": END.isoformat(), "at": END.isoformat(), "side": "SELL", "kind": "gain", "pid": p["id"], "idx": "QQQ", "fund": "TQQQ", "mode": "panic", "qty": int(p["qty"]), "lmt": 49.2, "px": 55.0, "sig": 170.0,
               "say": "", "age": 1, "had": int(p["qty"]), "ref": "saqr:main:dip-2026-12-23-TQQQ:out", "bk": {"state": "retry", "err": "البوّابةُ غيرُ متّصلة"}}
BOX["px"] = 55.0


async def late(mm):
    await RB.settle(st, at(23, 16, mm).astimezone(UTC))
    await REAL(0)
go(late(1), at(23, 16, 1))
ib.up = True
go(late(5), at(23, 16, 5))
said = " ".join(SENT[0][1]) if SENT else ""
check(len(SENT) == 1 and "لم يصل إلى IBKR" in said and "البيع" in said and RB.pos_of(st) and not st.get("dip_q") and BM.channel(st, "BUY") == "paused" and BM.channel(st, "SELL", p) == "broker",
      "١١ بيعٌ لم يصل إلى IBKR ⇐ إشعارٌ للمالك في الحال والمركزُ باقٍ والبيعُ مفتوح", SENT)

# ١٢
disk = []
T.save = lambda s: disk.append(copy.deepcopy(s))
ib, _ = order()
T.save = lambda s: None
st, was, ib.seen = disk[0], disk[0]["dip_q"]["bk"]["state"], []       # ما في القرص حُفظ قبل الإرسال، والوسيطُ الجديدُ بلا ذاكرة
join(ib)
go(RB.step(st, at(22, 15, 52).astimezone(UTC), CLOCK, []), at(22, 15, 52))
ib.fill(ib.real[0].order.totalQuantity, 49.0)
settle(st, 1)
check(was == "retry" and len(ib.real) == 1 and RB.pos_of(st)["qty"] == ib.own["TQQQ"] and abs(st["cash"] - ib.cash) < 0.01,
      "١٢ توقّفٌ بين الإرسال والتسجيل ثمّ إعادةُ الخادم والوسيط ⇐ أمرٌ واحد، والدفترُ مطابقٌ للحساب", f"أوامرُ IBKR {len(ib.real)} · {st['cash']} = {round(ib.cash, 2)}")
print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)

#!/usr/bin/env python3
"""حارسُ D1098 — أسهمُ مسار الارتداد في حساب IBKR: المحفظةُ هي الحساب (المالك 2026-12-21: «الأهمّ أن تنجح برأس مالٍ ابتدائيٍّ 200 دولار للحساب الأساسي»).

حسابٌ وهميٌّ كحساب IBKR (أسهمٌ وأوامرُ وتنفيذاتٌ وعمولةٌ تتأخّر ومزادٌ يحكمه الحدّ)، وأمامه شيفرةُ صقر الحقيقيّة وحدودُ الوسيط الحقيقيّة:

  ١ أمرُ الشراء محدَّدٌ في مزاد الإغلاق (‏LOC) بعلامة صقر، محفوظٌ في الدفتر قبل إرساله، والوسيطُ يقبله — ولا مركزَ قبل التنفيذ
  ٢ ويُسجَّل ما نفّذته IBKR: عددُه وسعرُه وعمولتُه — وتُنتظر العمولةُ ما دامت لم تصل
  ٣ والبيعُ كذلك: الصفقةُ بسعر IBKR وعمولتها، والنقدُ والحسابُ متطابقان
  ٤ ما لم يُنفَّذ لا يُسجَّل: فوق الحدّ يُقال، وضمن الحدّ عطلٌ يُقال ويُعدّ
  ٥ ردٌّ ضاع أو بوّابةٌ انقطعت ⇐ يُعاد بالعلامة نفسِها ولا يُشترى مرّتين؛ وما رُفض يُقال برمزه
  ٦ انقطعت البوّابةُ بعد الإغلاق حتى الغد ⇐ يُعرف التنفيذُ من تغيّر أسهم الحساب، بسعر الإغلاق الرسميّ — وأسهمُ المالك فيه لا تُحسب
  ٧ إيقافُ المالك يوقف الأمرين، وخطآن في يومٍ يوقفان الشراءَ وحده؛ ومركزٌ اشتُري بلا وسيطٍ يُباع في محفظته
  ٨ إغلاقُ المالك في صقر يبيع أسهمَه عند IBKR ثمّ يُصحَّح صفُّه بسعر التنفيذ — وسعرٌ كتبه بنفسه يبقى
  ٩ ما باعه المالكُ في IBKR نفسِها يُسجَّل في صقر بسعره هناك — وقائمةُ مراكزَ لم تكتمل لا يُبنى عليها
  ١٠ محفظةٌ تبدأ من جديد ولها أسهمٌ في الحساب: تُباع، ونقدُ الجديدة لا يُمسّ
  ١١ حدودُ الوسيط: صندوقا المسار وحدهما، بأمرٍ محدَّدٍ لليوم، وبسقفي العدد والمبلغ، ولا بيعَ على المكشوف، والمرفوضُ مرفوض
  ١٣ ‏D1101 الحسابُ الأساسيّ: قراءةٌ أوّلاً، ثمّ من النقد المسوّى وحده، والإيداعُ والسحبُ تمويلٌ، وخطأٌ واحدٌ يوقف الشراء
  ١٤ ‏D1102 زرُّ الإيقاف يلغي المشتريات المعلّقة ولا يعيدها، والبيعُ باقٍ
  ١٢ ‏D1100 امتحانُ التنفيذ: سهمٌ واحدٌ بالطريق نفسِه حتى عشر صفقاتٍ متتالية، على التجريبيّ وحده، ويتنحّى للمسار ويقف بأمر المالك، والخطأُ يُعيد العدّ
"""
import asyncio
import datetime as dt
import importlib.util
import os
import re
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace as NS
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d1098s_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
from app.core.config import settings          # noqa: E402
from app.services import broker_ibkr as BK    # noqa: E402
from app.services import broker_mirror as BM  # noqa: E402
from app.services import saqr_rebound as RB   # noqa: E402
from app.services import saqr_trader as T     # noqa: E402

spec = importlib.util.spec_from_file_location("sp_bridge", ROOT / "docker/ibgw/bridge.py")
BR = importlib.util.module_from_spec(spec)
spec.loader.exec_module(BR)
NY, UTC = ZoneInfo("America/New_York"), dt.timezone.utc
settings.IBKR_BRIDGE_TOKEN = "t0k"
fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}{' — ' + detail if detail else ''}")


class Account:
    """حسابٌ كحساب IBKR: ما تملكه، وأوامرُه، وتنفيذاتُ يومه وحده، وعمولةٌ تصل بعد التنفيذ. وكلُّ أمرٍ يمرّ بحدود الوسيط الحقيقيّة."""

    def __init__(self, **own):
        self.own, self.cash = dict(own), 0.0
        self.orders, self.fills, self.log, self.cancelled = [], [], [], []
        self.down = self.lost = self.reject = False
        self.fee, self.fee_late, self.hide, self.bid = 1.0, False, False, 54.0

    async def place(self, o):
        self.log.append(o)
        q, err = BR.check_order(o)
        if err:
            return None, err
        if self.down:
            return None, "البوّابةُ غيرُ متّصلة"
        if any(x["ref"] == o["ref"] for x in self.orders + self.fills):
            return {"ref": o["ref"], "status": "PreSubmitted", "again": True}, None
        if self.reject:
            return None, "رفضته IBKR (الرمز 201)"
        if o["side"] == "SELL" and self.own.get(o["sym"], 0) < o["qty"]:
            return None, "البيعُ يتجاوز ما يملكه الحساب"
        self.orders.append(dict(o))
        if o["kind"] == "LMT" and (self.bid >= o["lmt"] if o["side"] == "SELL" else self.bid <= o["lmt"]):
            self.do(self.orders[-1], self.bid)
        if self.lost:                                             # وصل الأمرُ وضاع ردُّه
            self.lost = False
            return None, "لم تردّ البوّابةُ في وقتها"
        return {"ref": o["ref"], "status": "PreSubmitted", "again": False}, None

    def do(self, o, px, qty=None):
        n = qty or o["qty"]
        s = 1 if o["side"] == "BUY" else -1
        self.own[o["sym"]] = self.own.get(o["sym"], 0) + s * n
        self.cash -= s * n * px + self.fee
        self.fills.append({"sec": "STK", "sym": o["sym"], "ref": o["ref"], "side": "BOT" if s > 0 else "SLD", "qty": float(n), "px": px, "fee": None if self.fee_late else self.fee})
        self.orders = [x for x in self.orders if x is not o]

    def close(self, px, qty=None):
        """مزادُ الإغلاق: ما وافق حدَّه يُنفَّذ بسعر الإغلاق، وما خالفه يسقط."""
        for o in list(self.orders):
            if o["kind"] == "LOC" and (px <= o["lmt"] if o["side"] == "BUY" else px >= o["lmt"]):
                self.do(o, px, qty)
        self.orders = []

    def night(self):
        self.fills, self.orders = [], []

    async def cancel(self, prefix):
        self.cancelled.append(prefix)
        self.orders = [o for o in self.orders if not o["ref"].startswith(prefix)]
        return {"cancelled": 1}, None

    async def snapshot(self):
        if self.down:
            return None, "البوّابةُ غيرُ متّصلة"
        pos = [] if self.hide else [{"sec": "STK", "sym": k, "qty": float(v), "mv": v * self.bid} for k, v in self.own.items() if v]
        return {"paper": True, "account": "DU•••67", "positions": pos, "orders": [dict(o) for o in self.orders], "fills": [dict(f) for f in self.fills], "history": [],
                "summary": {"GrossPositionValue": sum(v * self.bid for v in self.own.values())}}, None


def at(day, hh, mm, ss=0):
    return dt.datetime(2026, 12, day, hh, mm, ss, tzinfo=NY)


DAYS, d = [], dt.date(2026, 12, 21)
while len(DAYS) < 260:
    if d.weekday() < 5:
        DAYS.append(d.isoformat())
    d -= dt.timedelta(days=1)
DAYS = DAYS[::-1]
FALL = [300 - i * 0.5 for i in range(260)]                        # سوقٌ هابط — وهبوطٌ حادٌّ يومَ 22


def feed(day=22, k=1.0, drop=-12.0):
    """قراءةُ يوم ‏day: المؤشّرُ عند إغلاقه السابق + ‏drop والصندوقُ ×k."""
    extra = [x for x in ("2026-12-22", "2026-12-23") if x < f"2026-12-{day}"]
    cl = FALL + [FALL[-1] - 12.0] * len(extra)
    px = cl[-1] + drop
    f = round(54.19 * k, 2)
    return {i: {"dates": DAYS + extra, "closes": cl, "px": px if i == "QQQ" else cl[-1] + 6, "seen": px, "fund": fd, "bid": f, "ask": f, "last": f, "fund_prev": None} for i, fd in RB.PAIRS}


BOX = {}


async def rd(now):
    return BOX["d"], ""


async def official(q, now):
    return BOX.get("px")


async def nap(_s):
    return None


async def quoted(p):
    return BOX["bid"], BOX["bid"] + 0.02, BOX["bid"], 999
RB.read, RB.close_px, T.quote_position = rd, official, quoted
BM.asyncio = NS(sleep=nap)
SAVED = []
T.save = lambda st: SAVED.append((st.get("dip_q") or {}).get("ref"))


def go(coro, now):
    T._now = lambda: now.astimezone(UTC)
    return asyncio.run(coro)


def acct(**own):
    A = Account(**own)
    BK.place, BK.cancel, BK.snapshot = A.place, A.cancel, A.snapshot
    return A


def state(cash=1000.0, **kw):
    st = T.fresh(cash, True, "us")
    st["settings"] = {"dip": True, "guard": False, **kw}   # ‏D1261: المسارُ بقاعدته وحدها — وإدارةُ المخاطر عليه في guard_d1261
    return st


def decide(st, day=22, k=1.0, drop=-12.0, mm=50):
    BOX["d"] = feed(day, k, drop)
    now = at(day, 15, mm)
    go(RB.step(st, now.astimezone(UTC), (at(day, 9, 30), at(day, 16, 0)), []), now)
    return st.get("dip_q")


def settle(st, day=22, hh=16, mm=1, px=None):
    BOX["px"] = px
    now = at(day, hh, mm)
    return go(RB.settle(st, now.astimezone(UTC)), now)


def bought(px=53.0, cash=1000.0, **own):
    """مركزٌ اشتُري في مزاد يوم 22 عبر الحساب."""
    A, st = acct(**own), state(cash)
    decide(st)
    A.close(px)
    settle(st, px=px)
    return A, st, RB.pos_of(st)


def sync(st, now, bid=54.0):
    BOX["bid"] = bid
    go(BM.sync(st, now.astimezone(UTC)), now)


# ١
A, st = acct(), state()
SAVED.clear()
q = decide(st)
o = A.log[0]
check(len(A.log) == 1 and o == {"sec": "STK", "acct": "paper", "sym": "TQQQ", "ref": "saqr:main:dip-2026-12-22-TQQQ:in", "side": "BUY", "qty": 9, "kind": "LOC", "lmt": round(54.19 * 1.05, 2)} and SAVED == [o["ref"]]
      and not st["positions"] and st["cash"] == 1000.0 and q["bk"]["state"] == "sent" and q["held"] == 0 and "أمرُ شراء 9 أسهم من TQQQ" in st["dip_meta"]["why"],
      "١ الشراءُ أمرٌ محدَّدٌ في مزاد الإغلاق يقبله الوسيط، محفوظٌ قبل إرساله، ولا مركزَ قبل التنفيذ", f"{o} · {st['dip_meta']['why']}")
decide(st, mm=51)
check(len(A.log) == 1, "١ب ولا يُرسَل ثانيةً في الدقائق التالية")

# ٢
A.fee_late = True
A.close(53.07)
early = settle(st, px=53.05)
A.fills[0]["fee"] = 1.0
p = settle(st, mm=2, px=53.05)
check(early is None and p and p["qty"] == 9 and p["entry_px"] == 53.07 and p["fee_in"] == 1.0 and p["cost"] == round(9 * 53.07 + 1, 2) and st["cash"] == round(1000 - p["cost"], 2)
      and p["opened"] == at(22, 16, 0).isoformat() and p["bk"]["state"] == "held" and p["bk"]["fill_px"] == 53.07 and p["bk"]["fill_qty"] == 9 and not st.get("dip_q") and abs(1000 + A.cash - st["cash"]) < 0.005,
      "٢ المركزُ بما نفّذته IBKR (53.07 لا السعرُ الرسميّ 53.05) وعمولتها 1.00$ بعد وصولها — ونقدُ صقر نقدُ الحساب", f"{p['qty']:g} × {p['entry_px']} · {p['fee_in']}$ · النقد {st['cash']}")
A2, st2 = acct(), state()
A2.fee_late = True
decide(st2)
A2.close(53.0)
late = [settle(st2, mm=1, px=53.0), settle(st2, mm=3, px=53.0), settle(st2, mm=4, px=53.0)]
check(late[:2] == [None, None] and late[2] and late[2]["fee_in"] == T.fee_of("us", "stock", 9, 53.0), "٢ب وما لم تصل عمولتُه في أربع دقائق يُسجَّل بالعمولة المحسوبة")
A = acct(TQQQ=9)

# ٣
A, st, p = bought()
q = decide(st, 23, 1.02)
o = A.log[-1]
need = RB.even(9, p["cost"], lambda c: max(1.0, T.fee_of("us", "stock", 9, c)))
A.close(55.5)
c = settle(st, 23, px=55.5)
s = BM.summary(st)
check(o["side"] == "SELL" and o["kind"] == "LOC" and o["qty"] == 9 and o["lmt"] == need and o["ref"] == "saqr:main:dip-2026-12-23-TQQQ:out" and c and c["exit_px"] == 55.5 and c["fee_out"] == 1.0
      and c["pl"] == round(9 * 2.5 - 2, 2) and c["reason"] == "rebound" and c["closed"] == at(23, 16, 0).isoformat() and A.own["TQQQ"] == 0 and abs(1000 + A.cash - st["cash"]) < 0.005
      and c["bk"]["state"] == "closed" and s["main"]["closed"] == 1 and s["main"]["wins"] == 1 and s["main"]["pl"] == c["pl"] and s["main"]["open"] == 0,
      "٣ البيعُ بأدنى سعرٍ يربح بعد العمولة الفعليّة، والصفقةُ بسعر IBKR وعمولتها — والنقدُ مطابقٌ للحساب", f"الحدّ {o['lmt']} · النتيجة {c['pl']:+} · النقد {st['cash']}")
n_log = len(A.log)
sync(st, at(24, 9, 40))
check(len(A.log) == n_log, "٣ب وما أُغلق في المزاد لا يُباع ثانيةً في الدورة التالية")

# ٤
A, st = acct(), state()
decide(st)
A.close(57.5)
r1 = settle(st, mm=2, px=57.5)
wait_ = bool(st.get("dip_q"))
settle(st, mm=5, px=57.5)
far = st["dip_meta"]["why"], sum((st.get("bk_meta") or {}).get("errors", {}).values())
A, st2 = acct(), state()
decide(st2)
A.night()                                                         # أُغلق ضمن الحدّ ولم تنفّذه IBKR
settle(st2, mm=5, px=54.0)
odd = st2["dip_meta"]["why"], sum(st2["bk_meta"]["errors"].values())
check(r1 is None and wait_ and not st["positions"] and st["cash"] == 1000.0 and "فوق الحدّ" in far[0] and far[1] == 0 and "لم تنفّذه IBKR" in odd[0] and odd[1] == 1 and not st2["positions"] and not st2.get("dip_q"),
      "٤ ما لم يُنفَّذ لا يُسجَّل: فوق الحدّ خبرٌ، وضمن الحدّ عطلٌ يُقال ويُعدّ", f"{far[0]} · {odd[0]}")
A, st = acct(), state()
decide(st)
hold_ = [settle(st, mm=m, px=54.0) for m in (5, 20)]
A.do(A.orders[0], 54.01)                                          # نفّذه المحاكي متأخّراً
ok4 = settle(st, mm=21, px=54.0)
A, st2 = acct(), state()
decide(st2)
settle(st2, mm=26, px=54.0)
check(hold_ == [None, None] and ok4 and ok4["entry_px"] == 54.01 and A.cancelled == ["saqr:main:dip-2026-12-22-TQQQ:in"] and not st2.get("dip_q") and not st2["positions"],
      "٤ب أمرٌ ما زال معلّقاً عند IBKR يُنتظر 25 دقيقة ثمّ يُلغى — فلا يُنفَّذ بعد أن حُسم")

# ٥
A, st = acct(), state()
A.lost = True
q = decide(st)
A.close(53.0)
p = settle(st, px=53.0)
once = A.own["TQQQ"] == 9 and p and p["qty"] == 9 and q["bk"]["state"] == "sent"
A, st = acct(), state()
A.down = True
q = decide(st)
w = st["dip_meta"]["why"]
due = RB.due(st, at(22, 15, 51), (at(22, 9, 30), at(22, 16, 0)))
A.down = False
decide(st, mm=51)
again = st["dip_q"]["bk"]["state"], len(A.orders)
A, st2 = acct(), state()
A.reject = True
for m in (50, 51, 52):
    decide(st2, mm=m)
settle(st2, mm=5, px=54.0)
check(once and q and "ويُعاد خلال دقيقة" in w and due and again == ("sent", 1) and "لم يصل إلى IBKR (رفضته IBKR (الرمز 201))" in st2["dip_meta"]["why"] and not st2["positions"] and st2["cash"] == 1000.0,
      "٥ ردٌّ ضاع أو بوّابةٌ انقطعت ⇐ يُعاد بالعلامة نفسِها والشراءُ واحد؛ والمرفوضُ يُقال برمزه", f"{w} · {st2['dip_meta']['why']}")

# ٦
A, st = acct(TQQQ=5), state()                                     # خمسةُ أسهمٍ للمالك في الحساب نفسِه
decide(st)
A.close(53.0)
A.down = True
d0 = [settle(st, mm=m, px=53.0) for m in (1, 10, 30)]
A.night()
A.down = False
p = settle(st, 23, 9, 30, px=53.02)
A2, st2 = acct(TQQQ=5), state()
decide(st2)
A2.down = True
settle(st2, px=54.0)
A2.night()
A2.down = False
settle(st2, 23, 9, 30, px=54.0)
check(d0 == [None] * 3 and p and p["qty"] == 9 and p["entry_px"] == 53.02 and p["fee_in"] == T.fee_of("us", "stock", 9, 53.02) and p["opened"] == at(22, 16, 0).isoformat() and not st2["positions"] and not st2.get("dip_q"),
      "٦ انقطعت البوّابةُ حتى الغد: يُعرف التنفيذُ من تغيّر أسهم الحساب بسعر الإغلاق الرسميّ — وأسهمُ المالك فيه لا تُحسب، وما لم يُنفَّذ لا يُسجَّل", f"{p and p['qty']}")

# ٧
A, st = acct(), state(broker=False)
decide(st)
w1 = st["dip_meta"]["why"], len(A.log), len(st["positions"])
A, st, p = bought()
st["settings"]["broker"] = False
n0 = len(A.log)
decide(st, 23, 1.05)
w2 = st["dip_meta"]["why"], len(A.log) - n0, len(st["positions"]), st.get("dip_q")
A, st, p = bought()
st["bk_meta"] = {"paused": True, "errors": {}}
decide(st, 23, 1.05)
w3 = (st.get("dip_q") or {}).get("side")
A, st4 = acct(), state()
st4["bk_meta"] = {"paused": True, "errors": {}}
decide(st4)
w4 = st4.get("dip_q"), st4["dip_meta"]["why"]
A, st5, p5 = bought()
p5.pop("bk")
n5 = len(A.log)
decide(st5, 23, 1.05)
c5 = settle(st5, 23, px=57.0)
check("لا مشتريات" in w1[0] and w1[1:] == (0, 0) and "لا يُباع" in w2[0] and w2[1:] == (0, 1, None) and w3 == "SELL" and w4[0] is None and "لا مشتريات" in w4[1] and c5 and c5["exit_px"] == 57.0 and len(A.log) == n5,
      "٧ إيقافُ المالك يوقف الشراءَ والبيع ويقوله، وخطآن في يومٍ يوقفان الشراءَ وحده، ومركزٌ اشتُري بلا وسيطٍ يُباع في محفظته", f"{w1[0]} · {w2[0]}")

# ٨
A, st, p = bought()
cash0 = st["cash"]
c = T.sell(st, p["id"], 54.10, "manual", "أغلقه المالك.")
A.bid = 53.95
n0 = len(A.log)
sync(st, at(23, 10, 0), 53.95)
o = A.log[-1]
check(len(A.log) == n0 + 1 and o["side"] == "SELL" and o["kind"] == "LMT" and o["lmt"] == round(53.95 * 0.995, 2) and o["qty"] == 9 and A.own["TQQQ"] == 0 and c["bk"]["state"] == "closed" and c["exit_px"] == 53.95
      and c["fee_out"] == 1.0 and c["pl"] == round(9 * 53.95 - 1 - c["cost"], 2) and st["cash"] == round(cash0 + 9 * 53.95 - 1, 2) and abs(1000 + A.cash - st["cash"]) < 0.005,
      "٨ إغلاقُ المالك (54.10) يبيع أسهمَه عند IBKR في الدورة نفسِها، ثمّ يُصحَّح الصفُّ والنقدُ بسعر التنفيذ (53.95) وعمولته", f"{o} · {c['pl']:+}")
A, st, p = bought()
c = T.sell(st, p["id"], 54.10, "manual", "أغلقه المالك.")
c["typed"] = True
A.bid = 53.95
kept = dict(c)
sync(st, at(23, 10, 0), 53.95)
typed = (c["exit_px"], c["pl"], c["proceeds"]) == (kept["exit_px"], kept["pl"], kept["proceeds"]) and c["bk"]["exit_px"] == 53.95
A, st, p = bought()
c = T.sell(st, p["id"], 54.10, "tp", "حارس")
A.bid = 52.0                                                      # هوى السعرُ بين القراءة والأمر: لا يُنفَّذ، فيُلغى ويُعاد بسعرٍ جديد
sync(st, at(23, 10, 0), 53.95)
s1 = c["bk"]["state"], A.own["TQQQ"]
sync(st, at(23, 10, 5), 52.0)
refs = [o["ref"] for o in A.log if o["kind"] == "LMT"]
check(typed and s1 == ("closing", 9) and c["bk"]["state"] == "closed" and A.own["TQQQ"] == 0 and c["exit_px"] == 52.0 and len(refs) == len(set(refs)) == 2 and A.cancelled,
      "٨ب وسعرٌ كتبه المالكُ بنفسه يبقى كما كتبه، وما لم يُنفَّذ يُلغى ويُعاد بسعرٍ جديدٍ ولا يُباع مرّتين", f"{refs}")

# ٩
A, st, p = bought()
A.bid = 55.0
A.own["TQQQ"] = 5
A.fills.append({"sec": "STK", "sym": "TQQQ", "ref": None, "side": "SLD", "qty": 4.0, "px": 55.02, "fee": 1.0})
n0, cost0 = len(A.log), p["cost"]
sync(st, at(23, 10, 0), 55.0)
once_ = len(st["closed"])
sync(st, at(23, 10, 5), 55.0)
c = st["closed"][0] if st["closed"] else {}
check(once_ == 0 and c.get("qty") == 4 and c["exit_px"] == 55.02 and c["fee_out"] == 1.0 and c["reason"] == "manual" and p["qty"] == 5 and p["bk"]["fill_qty"] == 5 and abs(p["cost"] + c["cost"] - cost0) < 0.005
      and len(A.log) == n0 and "خارج صقر" in c["note"], "٩ ما باعه المالكُ في IBKR (4 من 9) يُسجَّل بسعره هناك بعد نظرتين، والباقي قائمٌ بكلفته — ولا أمرَ يُرسَل", f"{c.get('note')} {c.get('pl')}")
sync(st, at(23, 10, 10), 55.0)
sync(st, at(23, 10, 15), 55.0)
A, st2, p2 = bought()
A.hide = True                                                     # أُعيد الاتّصالُ ولم تُحمَّل المراكزُ بعد
for m in range(0, 30, 5):
    sync(st2, at(23, 10, m), 55.0)
check(len(st["closed"]) == 1 and st2["positions"] and not st2["closed"], "٩ب ويُسجَّل مرّةً واحدة — وقائمةُ مراكزَ فارغةٌ والحسابُ يقول إنّ له مراكز لا يُبنى عليها بيع")

# ١٠
A, st, p = bought()
new = T.fresh(200.0, True, "us")
new["bk_left"] = BM.left_rows(st)
A.bid = 54.0
sync(new, at(23, 10, 0), 54.0)
check(A.own["TQQQ"] == 0 and new["cash"] == 200.0 and not new["bk_left"] and not new["closed"], "١٠ محفظةٌ جديدةٌ ولها أسهمٌ في الحساب: تُباع ونقدُها لا يُمسّ")

# ١٢ ‏D1100
from app.services import broker_drill as BD   # noqa: E402
from app.services import live_quote as LQ     # noqa: E402
OPEN_DAYS = [x for x in (dt.date(2026, 12, 22) + dt.timedelta(days=i) for i in range(30)) if T.us_clock(dt.datetime(x.year, x.month, x.day, 12, tzinfo=NY))]


def drill(days, A, before=None, at_close=None, ledger=None, fresh=True, px=54.0):
    """أيّامُ تداولٍ متتاليةٌ دقيقةً دقيقةً حول الإغلاق: ‏before(يوم، دقائق قبل الإغلاق) و‏at_close(يوم) لما يقع في الحساب."""
    if fresh and os.path.exists(BD._path()):
        os.remove(BD._path())
    BOX["px"], T.load, when = px, (lambda market="us": ledger or T.fresh(1000.0, True, "us")), []

    async def quotes(_syms):
        t = T._now().timestamp()
        return {f: {"regularMarketPrice": px, "bid": px - 0.01, "ask": px + 0.01, "regularMarketTime": t} for f in BD.FUNDS}
    LQ.yahoo_quotes = quotes
    for i, x in enumerate(days):
        end = T.us_clock(dt.datetime(x.year, x.month, x.day, 12, tzinfo=NY))[1]
        for k in range(12, -6, -1):
            now = end - dt.timedelta(minutes=k)
            if before:
                before(i, k)
            if k == 0:
                (at_close or (lambda _i: A.close(px)))(i)
            n = len(A.log)
            go(BD.tick(now.astimezone(UTC)), now)
            when += [(o, k) for o in A.log[n:]]
        A.night()
    return BD.load(), when


load0 = T.load
A = acct()
most = []
d, when = drill(OPEN_DAYS[:14], A, before=lambda i, k: most.append(max(A.own.values() or [0])))
o = [w[0] for w in when]
flow = [(x["side"], x["sym"], x["ref"].split("drill-")[1][:10]) for x in o]
check(d["clean"] == 10 and d["done"] and not d["hold"] and not any(A.own.values()) and max(most) == 1 and len(o) == 20 and {x["qty"] for x in o} == {1} and {x["kind"] for x in o} == {"LOC"}
      and {k for _, k in when} == {8} and all(x["ref"].startswith("saqr:test:drill-") for x in o) and flow[0] == ("BUY", "TQQQ", "2026-12-22") and flow[1:3] == [("SELL", "TQQQ", "2026-12-23"), ("BUY", "UPRO", "2026-12-23")]
      and flow[-1][0] == "SELL" and len({x[2] for x in flow}) == 11 and BD.view() == {"clean": 10, "need": 10, "done": True, "why": None},
      "١٢ امتحانُ التنفيذ: سهمٌ واحدٌ يُشترى ويُباع في مزادَي يومين حتى عشر صفقاتٍ في 11 يومَ تداول (وبينها جلسةٌ مختصرة)، ثمّ ينتهي بلا سهمٍ باقٍ", f"{len(o)} أمراً · {flow[:3]} · آخرُها {flow[-1]}")
A = acct()
d, _ = drill(OPEN_DAYS[:4], A, at_close=lambda i: A.orders.clear() if i == 2 else A.close(54.0))      # يومُ الرابع والعشرين: لم تنفّذ IBKR شيئاً والإغلاقُ ضمن الحدّ
back = d["clean"], sorted(A.own.items()), [r["state"] for r in d["rows"]]
A = acct()
d3, _ = drill(OPEN_DAYS[:3], A, at_close=lambda i: A.orders.clear() if i == 2 else A.close(54.0))
A2 = acct()
A2.lost = True
d2, w2 = drill(OPEN_DAYS[:2], A2)
A3 = acct()


def cut(i, k):
    A3.down = i == 1 and k > 0


d4, w4 = drill(OPEN_DAYS[:3], A3, before=cut)
check(back[0] == 1 and "missed" in back[2] and d3["clean"] == 0 and d3["why"] == "أمر شراء TQQQ يوم 24 ديسمبر لم تنفّذه IBKR، فبدأ العدّ من جديد." and d2["clean"] == 1 and len({x[0]["ref"] for x in w2}) == 3 and A2.own == {"TQQQ": 0, "UPRO": 1}
      and d4["clean"] == 1 and {x[0]["ref"].split("drill-")[1][:10] for x in w4} == {"2026-12-22", "2026-12-24"} and max(A3.own.values()) == 1,
      "١٢ب ما لم يُنفَّذ والإغلاقُ ضمن حدّه يُعيد العدَّ من الصفر ويقول السبب، وردٌّ ضاع لا يُنشئ أمراً ثانياً، ويومُ الانقطاع يُنتظر", f"{d3['why']}")
A = acct()
held = T.fresh(1000.0, True, "us")
held["positions"] = [{"dip": True, "id": "x"}]
dq, off = T.fresh(1000.0, True, "us"), T.fresh(1000.0, True, "us")
dq["dip_q"] = {"side": "BUY"}
off["settings"]["broker"] = False
aside = [drill(OPEN_DAYS[:1], A, ledger=x) for x in (held, dq, off)]
snap0 = BK.snapshot


async def live_snap():
    s, e = await snap0()
    return {**s, "account": "U•••67", "paper": False}, e
BK.snapshot = live_snap
real = drill(OPEN_DAYS[:1], A)
check(not A.log and "مركزٌ أو أمرٌ" in aside[0][0]["why"] and not real[1], "١٢ج يتنحّى ومركزُ المسار قائمٌ أو له أمر، ويقف بإيقاف المالك، ولا يرسل أمراً إلى حسابٍ غير تجريبيّ")
T.load, BK.snapshot = load0, snap0


# ١٤ ‏D1102 زرُّ الإيقاف والأمرُ معلَّقٌ في المزاد
def stop(st):
    """«إيقاف» كما يضغطه المالك — على المحفظة نفسِها."""
    T.load = lambda market="us": st
    done = asyncio.run(T.settings({"broker": False}))
    T.load = load0
    return done


def halted_day(refuse=False, retry=False, px=54.0):
    A, st = acct(), state()
    A.reject = retry
    decide(st)
    A.reject = False
    if refuse:
        A.cancel = BK.cancel = no_cancel
    n = len(A.log)
    done = stop(st)
    for mm in (51, 52, 53):
        decide(st, mm=mm)
    left = [x["ref"] for x in A.orders]
    A.close(px)
    settle(st, mm=5, px=px)
    return A, st, done, left, len(A.log) - n


async def no_cancel(_prefix):
    return {"cancelled": 0}, None


if os.path.exists(BD._path()):
    os.remove(BD._path())
A, st, done, left, more = halted_day()
A2, st2, _d, left2, _m = halted_day(refuse=True)
A3, st3, _d, left3, more3 = halted_day(retry=True)
err = lambda s: sum((s.get("bk_meta") or {}).get("errors", {}).values())            # noqa: E731
check("إلغاءُ المشتريات المعلّقة" in " ".join(done) and A.cancelled == ["saqr:test", "saqr:main:dip-2026-12-22-TQQQ:in"] and not left and not more and not RB.pos_of(st) and not st.get("dip_q") and not err(st)
      and "أُلغي بإيقاف" in st["dip_meta"]["why"] and T.cfg(st)["broker"] is False and left3 == [] and more3 == 0 and not err(st3),
      "١٤ ‏D1102 «إيقاف» والأمرُ معلَّق: يُلغى الشراءُ عند IBKR ولا يُعاد في الدقائق التالية، وليس خطأَ تنفيذ", st["dip_meta"]["why"])
check(left2 and RB.pos_of(st2) and RB.pos_of(st2)["qty"] == 9 and A2.own["TQQQ"] == 9 and not err(st2), "١٤ب وما لم تقبل البورصةُ إلغاءَه يُسجَّل بما نُفّذ — فلا سهمَ في الحساب لا يعرفه صقر")
A, st, p = bought()
decide(st, 23, 1.02)
stop(st)
kept = [x["side"] for x in A.orders]
A.close(55.5)
sold = settle(st, 23, px=55.5)
A = acct()
state0 = T.fresh(1000.0, True, "us")
d, _w = drill(OPEN_DAYS[:2], A, before=lambda i, k: stop(state0) if (i, k) == (1, 6) else None, ledger=state0)
check(kept == ["SELL"] and sold and not A.orders and d["clean"] == 0 and d["why"] is None and [x["state"] for x in d["rows"]] == ["done", "missed", "missed"] and list(d["hold"]) == ["TQQQ"],
      "١٤ج والبيعُ المعلَّق يبقى فيُنفَّذ، وما أُلغي من أوامر الامتحان لا يُعدّ خطأً ولا صفقةً نظيفة", f"{[x['state'] for x in d['rows']]} · {d['why']}")
T.load = load0


# ١٣ ‏D1101 الحسابُ الأساسيّ
class Main(Account):
    """الحسابُ الأساسيّ: نقدٌ بالدولار، ومنه ما لم يُسوَّ بعد."""

    def __init__(self, cash, settled=None, **own):
        super().__init__(**own)
        self.cash, self.settled, self.paper, self.fee = cash, settled, False, 0.35

    async def snapshot(self):
        s, e = await super().snapshot()
        if s is None:
            return s, e
        s.update(paper=self.paper, account="U•••21", ccy="USD")
        s["summary"].update(TotalCashValue=round(self.cash, 2), SettledCash=self.cash if self.settled is None else None if self.settled < 0 else self.settled)
        return (s, None) if BK.ours(s) else (None, BK.NOT_OURS)


def main_acct(*a, **own):
    A = Main(*a, **own)
    BK.place, BK.cancel, BK.snapshot = A.place, A.cancel, A.snapshot
    return A


settings.IBKR_MODE = os.environ["IBKR_MODE"] = "live"
settings.IBKR_LIVE_ORDERS = "yes"                                 # ‏D1133: ولا تعمل أسهمُ الارتداد فيه دون 400$ ولا قبل اكتمال امتحان المزاد
early = []
for cash_, done_ in ((399.0, True), (500.0, False), (500.0, True)):
    BD.save({**BD.load(), "clean": 10 if done_ else 9, "done": "2026-12-20T21:00:00+00:00" if done_ else None})
    A, st = main_acct(cash_), state(cash_)
    decide(st)
    early.append((len(A.log), T.cfg(st)["dip"]))
check(early == [(0, False), (0, False), (1, True)], "١٣ز ‏D1133 أسهمُ الارتداد في الأساسيّ من 400$ وبعد اكتمال امتحان المزاد — ودونهما لا أمرَ منها", str(early))
settings.IBKR_LIVE_ORDERS = "no"
A, st = main_acct(812.0), state(500.0)
decide(st)
now = at(22, 11, 0)
for k in (0, 5):
    go(BM.funded(st, (now + dt.timedelta(minutes=k)).astimezone(UTC)), now + dt.timedelta(minutes=k))
check(not A.log and not st.get("dip_q") and "مربوط للقراءة" in st["dip_meta"]["why"] and st["cash"] == st["capital"] == 500.0 and BM.summary(st)["on"] is False,
      "١٣ ‏D1101 الحسابُ الأساسيُّ للقراءة: لا أمرَ يُرسَل ولا يُمسّ نقدُ صقر حتى يفتح المالكُ الأوامر", st["dip_meta"]["why"])
settings.IBKR_LIVE_ORDERS = "yes"
A, st = main_acct(500.0), state(500.0)
decide(st)
A.close(54.0)
settle(st, px=54.0)
p = RB.pos_of(st)
check(A.log and A.log[0]["qty"] == 5 and p["qty"] == 5 and p["fee_in"] == 0.35 and st["cash"] == 229.65 and abs(st["cash"] - A.cash) < 0.01 and A.own == {"TQQQ": 5},
      "١٣أ وأوامرُه مفتوحة: 500$ تشتري بنصفها خمسةَ أسهم في مزاد الإغلاق، ونقدُ صقر هو نقدُ الحساب إلى السنت", f"{st['cash']} · {A.cash:.2f}")
out = []
for free in (60.0, 40.0, -1.0):
    A, st = main_acct(500.0, free), state(500.0)
    decide(st)
    out.append((len(A.log), A.log[0]["qty"] if A.log else 0, st["dip_meta"].get("why"), bool(st["dip_meta"].get("done"))))
check(out[0][:2] == (1, 1) and out[1][0] == 0 and "المسوّى لا يكفي" in out[1][2] and out[2][0] == 0 and out[2][2] == RB.NO_CASH and not out[2][3],
      "١٣ب لا يُشترى بأكثر من النقد المسوّى كما تقوله IBKR — وما لم يصل يُنتظر إلى الدقيقة التالية", f"{out[1][2]} · {out[2][2]}")
st, A = state(200.0), main_acct(300.0)
t0 = at(22, 11, 0)
steps = []
for k, cash in ((0, 300.0), (3, 300.0), (5, 300.0), (10, 250.0), (15, 240.0), (20, 240.0), (25, 240.4)):
    A.cash = cash
    now = t0 + dt.timedelta(minutes=k)
    go(BM.funded(st, now.astimezone(UTC)), now)
    steps.append((st["cash"], st["capital"], len(st.get("fundings") or [])))
A.cash, st["dip_q"] = 500.0, {"side": "BUY"}
for k in (40, 50):
    now = t0 + dt.timedelta(minutes=k)
    go(BM.funded(st, now.astimezone(UTC)), now)
check(steps == [(200.0, 200.0, 0), (200.0, 200.0, 0), (300.0, 300.0, 1), (300.0, 300.0, 1), (300.0, 300.0, 1), (240.0, 240.0, 2), (240.0, 240.0, 2)] and st["cash"] == 240.0
      and T.equity(st) - st["capital"] == 0 and any("زاد نقدُ الحساب 100.00$" in x["text"] for x in st["log"]) and any("نقص نقدُ الحساب 60.00$" in x["text"] for x in st["log"]),
      "١٣ج الإيداعُ والسحبُ في الحساب يُقرآن تمويلاً بعد نظرتين — لا ربحاً ولا خسارة، ولا يُقرآن وللمسار أمر", str(steps[2]))
st, A = state(500.0, fwd=True, gap=True, auto=True), main_acct(500.0)
c = T.cfg(st)
no = []
for f in (lambda: T.apply_settings(st, {"fwd": True}), lambda: T.apply_settings(st, {"equity_to": 900}), lambda: asyncio.run(T.manual_open("AAPL", 1, 200.0)), lambda: asyncio.run(T.place_order("SPY261222C00600000", 1))):
    try:
        f()
        no.append("")
    except ValueError as e:
        no.append(str(e))
BM.lab_rows(st, {"id": "z", "opened": at(22, 11, 0).isoformat(), "entry_px": 1.0, "qty": 1})
n0 = len(A.log)
dd, _w = drill(OPEN_DAYS[:1], A)
check(c["dip"] and not any(c[k] for k in ("fwd", "gap", "vol", "trend", "auto")) and all(no) and "التطبيق" not in no[0] and not st.get("lab") and not BM.enabled(st) and len(A.log) == n0 and BD.view() is None,
      "١٣د لا يعمل على الأساسيّ إلا الارتدادُ والعقدُ اليوميّ (‏D1133): لا ما يُجرَّب من مسارات العقود ولا مختبرَ ولا امتحانَ ولا شراءَ يدويّاً في الدفتر", no[2])
T.load = load0
from app.services import advisor_memory as AM           # noqa: E402
told, up_, note0, health0 = [], {"v": False}, AM.notify, BK.health


async def note(title, lines, raw=False):
    told.append((title, lines))


async def health():
    return {"linked": True, "connected": up_["v"]}
AM.notify, BK.health = note, health
st = state(200.0)
seen_ = []
for d, h, m, on_ in ((22, 9, 0, False), (22, 9, 35, False), (22, 9, 37, False), (22, 9, 40, False), (22, 9, 45, False), (22, 15, 50, False), (23, 9, 35, False), (23, 9, 40, True), (23, 9, 45, False), (23, 16, 5, False)):
    up_["v"], now = on_, at(d, h, m)
    go(BM.waiting(st, now.astimezone(UTC)), now)
    seen_.append(len(told))
settings.IBKR_MODE = "paper"
go(BM.waiting(state(200.0), at(24, 11, 0).astimezone(UTC)), at(24, 11, 0))
settings.IBKR_MODE = "live"
AM.notify, BK.health = note0, health0
check(seen_ == [0, 0, 0, 1, 1, 1, 1, 1, 1, 1] and len(told) == 1 and "وافق على الدخول" in told[0][1][1] and not re.search(r"\d", "".join(told[0][1])),
      "١٣و والبوّابةُ تنتظر موافقتَه والسوقُ مفتوح: إشعارٌ واحدٌ في اليوم بما يفعله — لا قبل الافتتاح ولا بعد الإغلاق ولا لانقطاعٍ عابر", str(seen_))
st, A = state(200.0), main_acct(200.0)
BM.fault(st, "TQQQ", "رُفض أمر", at(22, 16, 1).astimezone(UTC))
one = BM.channel(st, "BUY"), BM.channel(st, "SELL", {"bk": True}), BM.meta(st)["why"]
A.paper = True
wrong = asyncio.run(BK.snapshot())
settings.IBKR_MODE, settings.IBKR_LIVE_ORDERS = "paper", "no"
os.environ["IBKR_MODE"] = "paper"
A.paper = False
wrong2 = asyncio.run(BK.snapshot())
check(one[:2] == ("paused", "broker") and "خطأُ تنفيذٍ في الحساب الأساسيّ" in one[2] and wrong == (None, BK.NOT_OURS) and wrong2 == (None, BK.NOT_OURS),
      "١٣ه خطأُ تنفيذٍ واحدٌ في الأساسيّ يوقف الشراءَ ولا يوقف البيع، ولا يُقبل حسابٌ مكانَ الآخر", one[2])

# ١١ الوسيطُ نفسُه
base = {"sec": "STK", "sym": "TQQQ", "ref": "saqr:main:dip-2026-12-22-TQQQ:in", "side": "BUY", "qty": 3, "kind": "LOC", "lmt": 56.9}
good = [BR.check_order(x)[0] for x in (base, {**base, "kind": "LMT"}, {**base, "sym": "UPRO", "lmt": 129.0, "side": "SELL"})]
bad = [BR.check_order(x)[1] for x in ({**base, "sym": "SPY"}, {**base, "kind": "MKT"}, {**base, "kind": "MOC"}, {**base, "tif": "GTC"}, {**base, "qty": 301}, {**base, "qty": 0}, {**base, "qty": 2.5}, {**base, "qty": 200},
                                      {**base, "ref": "x:main:1:in"}, {**base, "lmt": None}, {**base, "side": "SHORT"}, {**base, "gat": "20261222 15:59:00 US/Eastern"})]
check(all(good) and [g["kind"] for g in good] == ["LOC", "LMT", "LOC"] and [g["exch"] for g in good] == ["NASDAQ", "NASDAQ", "ARCA"] and all(bad),
      "١١ يُقبل الصندوقان وحدهما بأمرٍ محدَّدٍ لليوم (في التداول أو المزاد)، ويُرفض ما سواهما وما جاوز 300 سهم أو 10,000$", " · ".join(str(b) for b in bad[:4]))


class IB:
    """ما يكفي الوسيطَ من ‏ib_async: أمرٌ يُقبل أو يُرفض، وأسهمٌ في الحساب."""

    def __init__(self, own=0, code=0):
        self.t, self.own, self.code = [], own, code

    def isConnected(self):
        return True

    def trades(self):
        return self.t

    def openTrades(self):
        return [x for x in self.t if x.orderStatus.status == "PreSubmitted"]

    async def reqOpenOrdersAsync(self):                           # ‏D1112: يُسأل عنها قبل كلّ أمرٍ جديد
        return self.openTrades()

    def fills(self):
        return []

    def positions(self, a):
        return [NS(contract=NS(conId=7), position=float(self.own))]

    async def reqPositionsAsync(self):                             # ‏D1138: تُسأل عنها لحظةَ البيع
        return self.positions("")

    async def qualifyContractsAsync(self, c):
        c.conId = 7
        return [c]

    def placeOrder(self, c, od):
        od.orderId, od.permId, od.contract = len(self.t) + 1, 900 + len(self.t), c
        log = [NS(errorCode=self.code, message="Order rejected")] if self.code else []
        self.t.append(NS(contract=c, order=od, log=log, orderStatus=NS(status="Inactive" if self.code else "PreSubmitted", filled=0.0, remaining=od.totalQuantity)))
        return self.t[-1]


class Order(NS):
    pass


def lim(side, q, px):
    return Order(action=side, totalQuantity=q, lmtPrice=px, orderType="LMT", ocaGroup="", orderRef="")


sys.modules["ib_async"] = NS(Stock=lambda s, x, c, primaryExchange="": NS(symbol=s, exchange=x, currency=c, primaryExchange=primaryExchange, conId=0), Option=lambda *a, **k: NS(conId=0),
                             LimitOrder=lim, MarketOrder=lambda s, q: Order(action=s, totalQuantity=q, orderType="MKT"), IB=IB)
os.environ["IBKR_READONLY"] = "no"
BR.asyncio.sleep = nap


def bridge(own=0, code=0):
    L = BR.Link(IB(own, code))
    L.accts = ["DU1234567"]
    return L


L = bridge()
b1 = asyncio.run(L.place(base))
b2 = asyncio.run(L.place(base))
od, con = L.ib.t[0].order, L.ib.t[0].contract
L2 = bridge(own=3)
sell = {**base, "side": "SELL", "ref": "saqr:main:dip-2026-12-23-TQQQ:out", "lmt": 51.0}
b3 = asyncio.run(L2.place(sell))
b4 = asyncio.run(L2.place({**sell, "ref": "saqr:main:dip-2026-12-23-TQQQb:out", "qty": 1}))
L3 = bridge(code=201)
b5 = asyncio.run(L3.place(base))
b6 = asyncio.run(L3.place(base))
check(b1[0] == 200 and b1[1]["again"] is False and b2[1]["again"] is True and len(L.ib.t) == 1 and od.orderType == "LOC" and od.lmtPrice == 56.9 and od.tif == "DAY" and od.orderRef == base["ref"] and con.primaryExchange == "NASDAQ"
      and b3[0] == 200 and b4[0] == 422 and "المكشوف" in b4[1]["error"] and b5[0] == b6[0] == 422 and "201" in b5[1]["error"] and len(L3.ib.t) == 1,
      "١١ب عند IBKR أمرٌ واحدٌ من نوع LOC لليوم من بورصة إدراجه، ولا بيعَ فوق ما في الحساب مع المعلّق، والمرفوضُ رفضٌ برمزه لا «أُرسل»", f"{b5[1]}")
sys.exit(fail)

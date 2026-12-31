#!/usr/bin/env python3
"""حارسُ D1249 · D1252 — ما كشفه اختبارُ الأوامر الحقيقيّ في الحساب التجريبيّ (2026-12-30).

المالك: «المهم أن يتقن صقر أوامر الوسيط بدقة وجميع ما ربطناه به للوسيط حتى لا نواجه مفاجآت».

  ١ البوّابة: ردُّ الوسيط سعرَ الشراء يُقال بما يقبله، ولا يُظنّ إلغاءً طلبناه؛ والشراءُ ينقضي عنده وحدَه بعد مهلته
  ٢ البوّابة: الوقفُ يُرفع في أمره نفسِه ولا يُخفَض، وما ردّه الوسيطُ فعلى سعره قبله
  ٣ التطبيق: يُعاد الشراءُ بأعلى ما يقبله الوسيطُ ما دام يبلغ ثمنَ العقد، وإلا انتهى من فوره
  ٤ ولا يُحسب ذلك من محاولات اليوم، ويُنتظر حتى يلحق سعرُ الوسيط، ثمّ يُشترى
  ٥ وما ردّه بعد قبوله يُعرف في الدورة التالية، وما أُلغي في تطبيقه لا يُعاد شراؤه، وما لم يُعرف وصولُه يُتابَع حتى يُودَع وقفُه
  ٧ ‏D1256: وردُّه يُعرف بأيّ ترتيبٍ وصل نصُّه، ولو لم يصل
  ٦ ‏D1252: إلغاءُ أمرٍ من مجموعةٍ يُلغيها كلَّها عند الوسيط — فالرفعُ لا يُلغي شيئاً، وبعد كلّ تغييرٍ تعود الأوامرُ كلُّها: الوقفان وبيعُ آخر اليوم
"""
from pathlib import Path

_s = (Path(__file__).resolve().parent / "stops_d1238.py").read_text(encoding="utf-8")
exec(compile(_s[_s.index("import asyncio"):_s.index("on, BR.orders_on")], str(Path(__file__).resolve()), "exec"))
MSG = "Order Canceled - reason:We cannot accept an order at a limit price at or more aggressive than 1.81. Please submit your order using a <br>limit price that is closer to the current market price of 1.56. or convert"
IN = {"ref": "saqr:day:2026-12-14-SPY:in", "sym": "SPY", "expiry": "20261215", "strike": 702.0, "right": "C", "side": "BUY", "qty": 1, "kind": "LMT", "lmt": 2.09}


# ١ ٢ البوّابة
class Desk(IB):
    """وسيطٌ يردّ بما يُقال له: ‏say على الأمر الجديد، و‏no على رفع الوقف."""
    say = no = None

    def placeOrder(self, c, od):
        old = next((t for t in self.t if t.order is od), None)
        if old is None:
            t = super().placeOrder(c, od)
            if self.say:
                t.orderStatus.status = "Cancelled"
                t.log.append(NS(errorCode=202, message=self.say))
            return t
        SENT.append((od.orderId, od.auxPrice))
        if self.no:
            old.orderStatus.status = "Cancelled"                        # كما تفعل المكتبةُ بردّ التعديل، والأمرُ قائمٌ عند IBKR
            old.log.append(NS(errorCode=self.no, message="x"))
        return old


async def talk(ib, *orders, cut=()):
    keep, was = asyncio.sleep, (BR.orders_on, BR.freed_at)
    BR.asyncio.sleep, BR.orders_on, BR.freed_at = lambda s: keep(0), lambda: True, lambda: None
    try:
        ln = BR.Link(ib)
        ln.accts, ln.cut = ["DU1234567"], set(cut)
        return [await ln.place(o) for o in orders]
    finally:
        BR.asyncio.sleep, (BR.orders_on, BR.freed_at) = keep, was


def desk(own=2.0, **kw):
    ib = Desk(own)
    for k, v in kw.items():
        setattr(ib, k, v)
    return ib


refused = asyncio.run(talk(desk(say=MSG), IN))[0]
ours = asyncio.run(talk(desk(say="Order Canceled - reason:"), IN, cut=[1]))[0]
hand = asyncio.run(talk(desk(say="Order Canceled - reason:"), IN))[0]
check(refused[0] == 200 and (refused[1].get("dropped"), refused[1].get("cap"), refused[1].get("mkt")) == (True, 1.81, 1.56) and "dropped" not in ours[1] and (hand[1].get("dropped"), hand[1].get("cap")) == (True, None),
      "١ ردُّ الوسيط سعرَ الشراء يُقال بما يقبله وبسعره، وما ألغيناه ليس ردّاً، وما أُلغي في تطبيقه يُعرف", (refused, ours, hand))
SENT.clear()
ib = desk()
now = dt.datetime.now(UTC)
code = asyncio.run(talk(ib, {**IN, "ttl": 360}, {**IN, "ref": "saqr:day:2026-12-14-SPY-b2:in"}))
g, plain = ib.t[0].order, ib.t[1].order
left_ = (dt.datetime.strptime(g.goodTillDate[:17], "%Y%m%d %H:%M:%S").replace(tzinfo=NY) - now).total_seconds()
no = [x for x in (30, 5000, "360", 360.5, True) if BR.check_order({**IN, "ttl": x})[0]] + [1 for _ in [0] if BR.check_order({**O, "ttl": 360})[0]]
check([c[0] for c in code] == [200, 200] and g.tif == "GTD" and BR.GAT_RX.match(g.goodTillDate) and 355 <= left_ <= 362 and plain.tif == "DAY" and not hasattr(plain, "goodTillDate") and not no, "١ب والشراءُ بمهلةٍ ينقضي عند الوسيط وحدَه، وللشراء وحده", (g.tif, left_, plain.tif, no))

ib = desk()
SENT.clear()
ans = asyncio.run(talk(ib, O, {**O, "stop": 1.2}, {**O, "stop": 1.1}, O))
one = (len(ib.t), ib.t[0].order.auxPrice, [x for x in SENT if isinstance(x, tuple)], [a[0] for a in ans])
ib = desk(no=201)
ans = asyncio.run(talk(ib, O, {**O, "stop": 1.2}))
check(one == (1, 1.2, [(1, 1.2)], [200] * 4) and ans[1][0] == 422 and ib.t[0].order.auxPrice == .87 and len(ib.t) == 1, "٢ الوقفُ يُرفع في أمره نفسِه بعلامته ولا يُخفَض ولا يُنشأ ثانٍ، وما ردّه الوسيطُ فعلى سعره قبله", (one, ans[1]))


# ٣ ٤ ٥ التطبيق
class Late(Account):
    """وسيطٌ يقيس حدَّ الشراء على سعرٍ متأخّر ‏ref ويقبل فوقه ‏gap — و‏slow: يردّه بعد أن يقبله، و‏away: يصل الأمرُ ولا يصل جوابُه، و‏off: غيرُ متّصل."""
    ref, gap, slow, away, off, hand = 99.0, .25, False, False, False, False

    async def place(self, o):
        if o["side"] != "BUY":
            return await super().place(o)
        if self.off:
            return None, BK.OFF
        cap = round(self.ref + self.gap, 2)
        said = {"ref": o["ref"], "status": "Cancelled", "dropped": True, "cap": None if self.hand else cap, "mkt": None if self.hand else self.ref}
        again = any(x["ref"] == o["ref"] for x in self.log)
        self.log.append(o)
        if again and not any(x["ref"] == o["ref"] for x in self.orders + self.fills):
            return said, None
        if o["lmt"] >= cap or self.hand:
            return ({"ref": o["ref"], "status": "PreSubmitted"}, None) if self.slow else (said, None)
        self.log.pop()
        res = await super().place(o)
        return (None, f"{BK.AWAY} (ReadTimeout)") if self.away else res


def day(cap=250.0, until="10:43", spot=None, **kw):
    fresh_all()
    SPOT.update(SPY=spot or [700.0, 700.0], QQQ=[600.0, 600.0])
    radar()
    was = Late(ask=99.0)
    st = book(cap)
    for k, v in kw.items():
        setattr(was, k, v)
    d = go(was, "10:30", until, st)
    return was, st, d


buys = lambda A: [(o["ref"].split(":")[2][10:], o["lmt"]) for o in A.log if o["side"] == "BUY"]      # noqa: E731
A, st, d = day()
r = d["rows"][0]
est, lmt = r["est"], r["ask"]
near = day(ref=round(est + .01 - .25 + .01, 2))                       # يقبل دون ‏est+.02: فالمقبولُ الأعلى ‏est+.01 يبلغ الثمن
b = near[2]["rows"][0]["bk"]
check(len(buys(A)) == 1 and A.log[0]["ttl"] == 360 and buys(near[0]) == [("-SPY", lmt), ("-SPY-b2", round(est + .01, 2))] and (b["state"], b["ref"]) == ("sent", "saqr:day:2026-12-14-SPY-b2:in"), "٣ يُعاد الشراءُ من فوره بأعلى ما يقبله الوسيطُ متى بلغ ثمنَ العقد، والمتابعةُ بعلامته الجديدة", (est, lmt, buys(near[0]), b))
near[0].ask, near[0].bid = est, round(est * .98, 2)
d = go(near[0], "10:43", "10:45", near[1])
b = d["rows"][0]["bk"]
check(b["state"] == "exits" and b["fill_px"] == est and len(near[1]["positions"]) == 1 and sorted(o["kind"] for o in near[0].orders) == ["MKT", "STP"], "٣ب ويُقيَّد تنفيذُه وتُودَع أوامرُ خروجه", (b["state"], b.get("fill_px")))
check([DY.under(x) for x in (1.81, .5, 3.0, 3.02, 3.35, 4.0)] == [1.8, .49, 2.99, 3.0, 3.3, 3.95], "٣ج وأعلى المقبول على درجة العقد", [DY.under(x) for x in (1.81, .5, 3.0, 3.02, 3.35, 4.0)])

# ٤ السهمُ تحرّك إلى جهتنا في ربع الساعة الأخير: سعرُ الوسيط متأخّرٌ عن ثمن العقد
A, st, d = day(spot=[701.5, 700.0], cap=400.0)
r = d["rows"][0]
raw = r["raw"] if "raw" in r else None
est = r["est"]
A, st, d = day(spot=[701.5, 700.0], cap=400.0, ref=round(est - .6, 2), until="10:58")
late = [x for x in d["rows"] if x["bk"].get("late")]
few = (len(late), {x["bk"]["state"] for x in late}, d["why"], len(st["positions"]))
clock = T.us_clock(at(DAY, "10:58"))
free = DY.why_not(d, st, at(DAY, "10:58"), clock)
SPOT.update(SPY=[701.5, 701.5])                                        # ولحق سعرُ السلسلة وسعرُ الوسيط
A.ref = est
d = go(A, "10:58", "11:00", st)
A.ask, A.bid = d["rows"][-1]["est"], round(d["rows"][-1]["est"] * .98, 2)
d = go(A, "11:00", "11:03", st)
check(3 <= few[0] <= 4 and few[1:] == ({"unfilled"}, "لم يقبل الوسيط سعر الشراء بعد.", 0) and free is None and d["rows"][-1]["bk"]["state"] == "exits" and len(st["positions"]) == 1 and len({o["ref"] for o in A.log if o["side"] == "BUY"}) == len(buys(A)),
      "٤ وما ردّ الوسيطُ سعرَه لا يُحسب من محاولات اليوم ولا يُعاد كلَّ دقيقة، ويُشترى متى لحق سعرُه", (few, free, d["rows"][-1]["bk"]["state"], buys(A)))
rows = [{"date": DAY, "opened": at(DAY, "10:30").isoformat(), "bk": {"state": "unfilled", "late": True}}] * (DY.TRIES + DY.LATES)
check(DY.why_not({"rows": rows[:DY.TRIES + DY.LATES - 1]}, st | {"positions": []}, at(DAY, "11:00"), clock) is None and DY.why_not({"rows": rows}, st | {"positions": []}, at(DAY, "11:00"), clock) == "انتهت صفقة اليوم."
      and DY.why_not({"rows": [{**rows[0], "bk": {"state": "unfilled"}}] * DY.TRIES}, st | {"positions": []}, at(DAY, "11:00"), clock) == "انتهت صفقة اليوم.", "٤ب ولهما سقفٌ في اليوم")

# ٥ ما يقع بعد القبول
A, st, d = day(slow=True, ref=1.0, until="10:41")
s0 = d["rows"][0]["bk"]["state"]
d = go(A, "10:41", "10:42", st)
b = d["rows"][0]["bk"]
H, sth, dh = day(slow=True, hand=True, until="10:44")
o = dh["rows"][0]["bk"]
h2 = go(H, "10:44", "11:00", sth)
check(s0 == "sent" and (b["state"], b.get("late"), b.get("cap")) == ("unfilled", True, 1.25) and o["state"] == "skipped" and len(h2["rows"]) == 1 and len({x["ref"] for x in H.log}) == 1, "٥ وما ردّه بعد قبوله يُعرف في الدورة التالية، وما أُلغي في تطبيقه لا يُعاد شراؤه في يومه", (s0, b, o))
W, stw, dw = day(away=True, until="10:41")
w0 = (dw["rows"][0]["bk"]["state"], len(W.orders))
W.ask, W.bid = dw["rows"][0]["est"], round(dw["rows"][0]["est"] * .98, 2)
dw = go(W, "10:41", "10:44", stw)
F, stf, df = day(off=True, until="10:41")
f0 = df["rows"][0]["bk"]["state"]
F.off = False
df = go(F, "10:41", "10:42", stf)
check(w0 == ("sent", 1) and dw["rows"][0]["bk"]["state"] == "exits" and W.own == 1 and sorted(o["kind"] for o in W.orders) == ["MKT", "STP"] and f0 == "unfilled" and df["rows"][-1]["bk"]["state"] == "sent" and len(df["rows"]) == 2,
      "٥ب وما لم يُعرف وصولُه يُتابَع حتى تُودَع أوامرُ خروجه، وما لم يصل يُعاد", (w0, dw["rows"][0]["bk"]["state"], f0, [x["bk"]["state"] for x in df["rows"]]))

# ٦ مجموعةُ الإلغاء
kinds = lambda A: {o["kind"]: (o["ref"].split(":")[2][-2:], o.get("stop")) for o in A.orders}      # noqa: E731
A, st = opened()
fp = DY.load()["rows"][0]["bk"]["fill_px"]
first = kinds(A)
move = lambda x: setattr(A, "bid", round(spot_for(DY.load()["rows"][0], x), 2))      # noqa: E731
move(1.24)
go(A, "11:00", "11:02", st)
up = kinds(A)
n0 = len(A.cancelled)
T.apply_settings(st, {"cut": 0, "trail": 18})
go(A, "11:02", "11:04", st)
off = kinds(A)
T.apply_settings(st, {"cut": 30, "trail": 18})
go(A, "11:04", "11:06", st)
back = kinds(A)
check(set(first) == {"STP", "MKT"} and set(up) >= {"STP", "MKT"} and up["STP"][0] == first["STP"][0] and up["MKT"][0] == first["MKT"][0] and up["STP"][1] > first["STP"][1] and n0 == 0
      and set(off) == {"MKT", "STP", "TRAIL"} and off["STP"][1] == off["TRAIL"][1] and set(back) >= {"STP", "MKT"} and A.own == 1 and len({o["oca"] for o in A.orders}) == 1, "٦ يُرفع الوقفُ ولا يُلغى شيء، وبعد كلّ تغييرٍ تعود أوامرُ الخروج كلُّها ومعها بيعُ آخر اليوم", (first, up, off, back, n0))
A, st = opened()
A.orders = [o for o in A.orders if o["kind"] != "MKT"]                 # أسقط الوسيطُ البيعَ المودَع
go(A, "10:45", "10:47", st)
again = kinds(A)
go(A, "15:49", "15:52", st)
check(set(again) == {"STP", "MKT"} and A.own == 0 and not A.orders and st["closed"][0]["reason"] == "eod", "٦ب والبيعُ قبل الإغلاق يُودَع من جديدٍ إن أسقطه الوسيط", (again, A.own))

A, st = opened()
for n in range(4):                                                     # أربعةُ تبديلاتٍ ثمّ بيعٌ بيد المالك
    T.apply_settings(st, {"cut": 30 + n, "trail": 0})
    go(A, f"11:0{n}", f"11:0{n + 1}", st)
    T.apply_settings(st, {"cut": 60 + n})
    go(A, f"11:1{n}", f"11:1{n + 1}", st)
n0 = len(A.cancelled)
asyncio.run(T.manual_close(st["positions"][0]["id"], "us"))
go(A, "11:20", "11:22", st)
check(A.own == 0 and not A.orders and len(A.cancelled) - n0 <= 2 and st["closed"][0]["reason"] == "manual" and len(DY.load()["rows"][0]["bk"]["refs"]) >= 6, "٦ج ومهما كثر ما أُودع فإلغاؤه قبل البيع بطلبٍ واحد، فلا يتأخّر البيع", (A.cancelled[n0:], len(DY.load()["rows"][0]["bk"]["refs"])))

# ٧ ‏D1256 ترتيبُ الردّ: «أُلغي» قبل نصّ الرفض — فالمكتبةُ لا تحفظ النصّ
async def late_word(code, msg, status="Cancelled", cut=(), warn=None):
    keep, was = asyncio.sleep, (BR.orders_on, BR.freed_at)
    BR.orders_on, BR.freed_at = lambda: True, lambda: None
    ib = Desk(0.0)
    ln = BR.Link(ib)
    ln.accts, ln.cut = ["DU1234567"], set(cut)

    async def nap(_s):
        for t in ib.t:
            t.orderStatus.status = status                              # بلا سطرٍ في سجلّ الأمر
            for c, m_ in ((warn, "x"), (code, msg)):
                if c:
                    ln._hear(t.order.orderId, c, m_)
        await keep(0)
    BR.asyncio.sleep = nap
    try:
        return await ln.place(IN), await ln.place(IN)
    finally:
        BR.asyncio.sleep, (BR.orders_on, BR.freed_at) = keep, was


w = {k: asyncio.run(late_word(*a, **kw)) for k, (a, kw) in {"نصّ": ((202, MSG), {}), "بلا نصّ": ((None, ""), {}), "طلبناه": ((202, "x"), {"cut": [1]}), "رفض": ((201, "x"), {}), "تنبيه": ((None, ""), {"status": "Submitted", "warn": 399}), "معلّق": ((None, ""), {"status": "Inactive"})}.items()}
got = {k: [(c, bool(b_.get("dropped")), b_.get("cap")) for c, b_ in v] for k, v in w.items()}
check(got == {"نصّ": [(200, True, 1.81)] * 2, "بلا نصّ": [(200, True, None)] * 2, "طلبناه": [(200, False, None)] * 2, "رفض": [(422, False, None)] * 2, "تنبيه": [(200, False, None)] * 2, "معلّق": [(200, False, None)] * 2}
      and "self.ib.errorEvent += self._hear" in src("docker/ibgw/bridge.py"), "٧ ‏D1256 ردُّ الوسيط يُعرف بأيّ ترتيبٍ وصل، وبلا نصٍّ أيضاً، ولا يُعدّ التنبيهُ ردّاً", got)


class Shy(Account):
    """يردّ أوّلَ أمرٍ من النوع بعد قبوله (بلا نصّ)."""
    kind, n = "STP", 1

    async def place(self, o):
        if o["kind"] == self.kind and self.n and o["side"] == "SELL" and (self.kind != "MKT" or "15:50" not in o["gat"]):
            self.n -= 1
            self.log.append(o)
            return {"ref": o["ref"], "dropped": True, "cap": None}, None
        return await super().place(o)


def shy(kind, until):
    fresh_all()
    SPOT.update(SPY=[700.0, 700.0], QQQ=[600.0, 600.0])
    radar()
    A, st = Shy(ask=99.0), book(250.0)
    A.kind = kind
    d = go(A, "10:30", "10:41", st)
    A.ask, A.bid = d["rows"][0]["est"], round(d["rows"][0]["est"] * .98, 2)
    return A, st, go(A, "10:41", until, st)


A, st, d = shy("STP", "10:42")
b = d["rows"][0]["bk"]
one = (b["rest"]["stop"]["ok"], b.get("kept"))
d = go(A, "10:42", "10:44", st)
b = d["rows"][0]["bk"]
stps = [o["ref"].split(":")[2][-3:] for o in A.log if o["kind"] == "STP"]
check(one == (False, None) and b["rest"]["stop"]["ok"] and len(set(stps)) == 2 and any(o["kind"] == "STP" for o in A.orders), "٧ب ووقفٌ ردّه الوسيطُ لا يُقال «محفوظ»، ويُعاد في الدقيقة التالية بعلامةٍ جديدة", (one, stps))
A, st, d = shy("MKT", "10:44")
T.save(st)
DY_side, SIDE["rows"] = SIDE["rows"], lambda hm: (5, 40, -5, -5)
d = go(A, "10:44", "11:00", st)
SIDE["rows"] = DY_side
b = d["rows"][0]["bk"]
sells = [o for o in A.log if o["kind"] == "MKT" and "15:50" not in o["gat"]]
check(b["state"] == "closed" and b["out"] == "flip" and len(sells) == 2 and A.own == 0 and not A.orders, "٧ج وبيعٌ ردّه الوسيطُ يُعاد في الدقيقة التالية لا بعد أربع", (b["state"], b.get("out"), len(sells), A.own))

print("\nالنتيجة:", "نظيف ✔" if not fail else "✖ عيوب")
sys.exit(fail)

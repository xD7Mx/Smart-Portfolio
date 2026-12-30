#!/usr/bin/env python3
"""حارسُ D1254 — وقفُ الخسارة والبيعُ قبل الإغلاق يُرسَلان مع الشراء نفسِه، فيقومان عند الوسيط ساعةَ تنفيذه ولو انقطع الخادم.

المالك 2026-12-30: «المهم أن يتقن صقر أوامر الوسيط بدقة وجميع ما ربطناه به للوسيط حتى لا نواجه مفاجآت».
كان الوقفُ يُودَع بعد أن يعلم صقر بالتنفيذ: فلو انقطع الخادمُ بين الإرسال والتنفيذ لبقي العقدُ بلا وقفٍ ولا بيعٍ قبل الإغلاق.

  ١ البوّابة: تُرسَل الثلاثةُ معاً، ولا يعمل الشراءُ حتى يصل آخرُها، وما خالف العقدَ أو عددَه أو مجموعتَه يُرفض كلُّه
  ٢ وما لم يُثبته الاختبارُ الحقيقيّ لا يُستعمل: الشراءُ وحدَه ثمّ أوامرُه كما كانت
  ٣ ومتى أُثبت: يقومان مع التنفيذ، ويُرفع الوقفُ إلى موضعه في أمره نفسِه، ولا يُودَع بيعٌ ثانٍ قبل الإغلاق
  ٤ والخادمُ منقطعٌ من الإرسال حتى الإغلاق: يحرسه الوسيطُ وحدَه، ثمّ تُقيَّد نتيجتُه بسببها
  ٥ وما أُعيد إرسالُه فبعلاماتٍ جديدة، وما لم يُنفَّذ لا يترك أمراً، و«بلا وقف» لا يُرسل وقفاً
"""
from pathlib import Path

_s = (Path(__file__).resolve().parent / "stops_d1238.py").read_text(encoding="utf-8")
exec(compile(_s[_s.index("import asyncio"):_s.index("on, BR.orders_on")], str(Path(__file__).resolve()), "exec"))
GRP = f"saqr:day:{DAY}-SPY:x"
C = {"sym": "SPY", "expiry": "20261215", "strike": 702.0, "right": "C", "qty": 2}
IN = {**C, "ref": f"saqr:day:{DAY}-SPY:in", "side": "BUY", "kind": "LMT", "lmt": 2.09, "ttl": 360}
KS = {**C, "ref": f"saqr:day:{DAY}-SPY-s1:out", "side": "SELL", "kind": "STP", "stop": .97, "oca": GRP}
KM = {**C, "ref": f"saqr:day:{DAY}-SPY-s2:out", "side": "SELL", "kind": "MKT", "gat": "20261214 15:50:00 US/Eastern", "tif": "GTC", "oca": GRP}


# ١ البوّابة
async def send(*orders, own=0.0):
    keep, was = asyncio.sleep, (BR.orders_on, BR.freed_at)
    BR.asyncio.sleep, BR.orders_on, BR.freed_at = lambda s: keep(0), lambda: True, lambda: None
    ib = IB(own)
    ib.client = NS(getReqId=iter(range(70, 90)).__next__)
    put = ib.placeOrder

    def place(c, od):
        i = getattr(od, "orderId", None)
        t = put(c, od)
        if i:
            od.orderId = i
        return t
    ib.placeOrder = place
    try:
        ln = BR.Link(ib)
        ln.accts = ["DU1234567"]
        return [await ln.place(o) for o in orders], ib.t, ln
    finally:
        BR.asyncio.sleep, (BR.orders_on, BR.freed_at) = keep, was


ans, t, ln = asyncio.run(send({**IN, "with": [KS, KM]}, {**IN, "with": [KS, KM]}, {**IN, "ref": f"saqr:day:{DAY}-SPY-b2:in", "with": [KS, KM]}))
p, s, m = [x.order for x in t] if len(t) == 3 else [NS(), NS(), NS()]
g = lambda o, *k: tuple(getattr(o, x, None) for x in k)              # noqa: E731
check([a[0] for a in ans] == [200, 200, 422] and ans[1][1].get("again") is True and len(t) == 3 and g(p, "orderId", "transmit", "action", "tif", "orderRef") == (70, False, "BUY", "GTD", IN["ref"])
      and g(s, "parentId", "transmit", "orderType", "auxPrice", "action", "totalQuantity", "ocaGroup", "ocaType", "orderRef") == (70, False, "STP", .97, "SELL", 2, GRP, 1, KS["ref"])
      and g(m, "parentId", "transmit", "orderType", "goodAfterTime", "tif", "ocaGroup", "orderRef") == (70, True, "MKT", KM["gat"], "GTC", GRP, KM["ref"]) and s.account == m.account == "DU1234567" and (list(ln.day.values()), list(ln.out.values())) == ([1], [2]),
      "١ الثلاثةُ تُرسَل معاً ولا يعمل أوّلُها حتى يصل آخرُها، وإعادتُها لا تنشئ ثانياً", ([a for a in ans], [vars(x) for x in (p, s, m)]))
one = asyncio.run(send(IN))[1][0].order
bad = {"عددٌ آخر": [{**KS, "qty": 1}], "عقدٌ آخر": [{**KS, "strike": 703.0}], "شراء": [{**KS, "side": "BUY"}], "بلا مجموعة": [{**KS, "oca": None}], "مجموعتان": [KS, {**KM, "oca": f"saqr:day:{DAY}-QQQ:x"}], "وقفان": [KS, {**KS, "ref": KM["ref"]}],
       "ثلاثة": [KS, KM, {**KS, "ref": f"saqr:day:{DAY}-SPY-s3:out"}], "علامةٌ واحدة": [KS, {**KM, "ref": KS["ref"]}], "متداخل": [{**KS, "with": [KM]}], "متحرّك": [{**KS, "kind": "TRAIL", "pct": 15}], "بلا سعر": [{**KS, "stop": None}], "بلا وقت": [{**KM, "gat": None}], "نصّ": "x"}
let = [n for n, k in bad.items() if BR.check_order({**IN, "with": k})[0]] + [1 for _ in [0] if BR.check_order({**KS, "with": [KM]})[0]]
check(not let and not hasattr(one, "transmit") and not hasattr(one, "orderId") or not let and one.orderId == 1 and not hasattr(one, "transmit"), "١ب وما خالف العقدَ أو عددَه أو مجموعتَه يُرفض، والشراءُ وحدَه كما كان", let)


# ٢ ٣ التطبيق
class Desk(Account):
    cap = None                                                        # يردّ ما بلغ هذا الحدّ، كما في الحساب التجريبيّ

    async def place(self, o):
        if o["side"] == "BUY" and self.cap and o["lmt"] >= self.cap and not any(x["ref"] == o["ref"] for x in self.orders + self.fills):
            self.log.append(o)
            return {"ref": o["ref"], "dropped": True, "cap": self.cap, "mkt": round(self.cap - .25, 2)}, None
        return await super().place(o)


def day(until="10:41", proven=True, cut=None, **kw):
    fresh_all()
    SPOT.update(SPY=[700.0, 700.0], QQQ=[600.0, 600.0])
    radar()
    A, st = Desk(ask=99.0), book(400.0)
    for k, v in kw.items():
        setattr(A, k, v)
    if cut is not None:
        T.apply_settings(st, {"cut": cut})
    if proven is not None:
        DY.prove(proven, at(DAY, "09:00"))
    return A, st, go(A, "10:30", until, st)


def fill(A, d):
    e = d["rows"][0]["est"]
    A.ask, A.bid = e, round(e * .98, 2)
    return e


show = lambda A: {o["kind"]: (o["ref"].split(":")[2][10:], o.get("stop"), o.get("wait")) for o in A.orders}      # noqa: E731
sold = lambda A: [f for f in A.fills if f["side"] == "SLD"]            # noqa: E731
a0 = day(proven=None)
a1 = day(proven=False)
none = [[("with" in o) for o in x[0].log if o["side"] == "BUY"] for x in (a0, a1)]
fill(a0[0], a0[2])
go(a0[0], "10:41", "10:43", a0[1])
check(none == [[False], [False]] and show(a0[0])["MKT"][0] == "-SPY" and show(a0[0])["STP"][0] == "-SPY-s1", "٢ وما لم يُثبته الاختبارُ فالشراءُ وحدَه، وتُودَع أوامرُه بعد تنفيذه كما كانت", (none, show(a0[0])))

A, st, d = day()
e = d["rows"][0]["est"]
w = show(A)
low = w.get("STP", (0, 0))[1]
check(set(w) == {"LMT", "STP", "MKT"} and w["STP"][0] == "-SPY-s1" and w["MKT"][0] == "-SPY-s2" and w["STP"][2] == w["MKT"][2] == f"saqr:day:{DAY}-SPY:in" and e * .97 * .5 - .011 <= low <= e * .97 * .5 and d["rows"][0]["bk"]["state"] == "sent",
      "٣ ومتى أُثبت فالوقفُ والبيعُ قبل الإغلاق مع الشراء، والوقفُ دون موضعه قليلاً حتى يُعرف الثمن", (w, e))
fill(A, d)
d = go(A, "10:41", "10:44", st)
b = d["rows"][0]["bk"]
w = show(A)
check(b["state"] == "exits" and set(w) == {"STP", "MKT"} and w["STP"][:2] == ("-SPY-s1", math_floor := int(b["fill_px"] * 50 + 1e-6) / 100) and w["MKT"][0] == "-SPY-s2" and not A.cancelled and not [o for o in A.log if o["ref"].endswith(":tx")] and A.own == d["rows"][0]["qty"]
      and len(st["positions"]) == 1, "٣ب وبعد التنفيذ: الوقفُ رُفع إلى موضعه في أمره نفسِه، ولا بيعَ ثانياً قبل الإغلاق، ولم يُلغَ شيء", (w, b["fill_px"], A.cancelled))
d = go(A, "10:44", "15:58", st)
check(d["rows"][0]["bk"]["state"] == "closed" and d["rows"][0]["bk"]["out"] == "eod" and A.own == 0 and not A.orders and len(sold(A)) == 1 and not st["positions"], "٣ج ويُباع مرّةً واحدةً قبل الإغلاق", (d["rows"][0]["bk"].get("out"), len(sold(A)), A.own))


# ٤ الخادمُ منقطع
def gone(px, start="10:41", stop="16:00", back="16:00"):
    A, st, d = day()
    fill(A, d)
    now = at(DAY, start)
    while now < at(DAY, stop):                                        # الوسيطُ وحدَه
        A.now = now
        A.trade()
        if now >= at(DAY, "11:30"):
            A.bid = round(d["rows"][0]["est"] * px, 2)
        now += dt.timedelta(minutes=1)
    own = A.own, len(sold(A)), len(A.orders)
    A.now = at(DAY, back)
    d = go(A, back, back[:3] + f"{int(back[3:]) + 3:02d}", st)
    return own, d["rows"][0]["bk"], st


hit, flat = gone(.4), gone(.9)
later = gone(.4, back="18:40")
check(hit[0] == flat[0] == (0, 1, 0) and [x[1]["state"] for x in (hit, flat)] == ["closed", "closed"] and (hit[1]["out"], flat[1]["out"]) == ("stop", "eod") and hit[1]["pl"] < flat[1]["pl"] < 0 and not hit[2]["positions"] and len(hit[2]["closed"]) == 1,
      "٤ والخادمُ منقطعٌ منذ الإرسال: باعه الوسيطُ بوقفه أو قبل الإغلاق وحدَه، ثمّ قُيّدت نتيجتُه بسببها", [(x[0], x[1]["state"], x[1].get("out"), x[1].get("pl")) for x in (hit, flat)])

check(later[1]["state"] == "closed" and later[1]["pl"] == hit[1]["pl"] and len(later[2]["closed"]) == 1 and not later[2]["positions"] and 'job_day_trade, CronTrigger(day_of_week=US_TRADING_DAYS, hour="10-19"' in src("backend/app/scheduler/scheduler.py"),
      "٤ب ‏D1255: ولو عاد الخادمُ بعد الإغلاق بساعات", (later[1]["state"], later[1].get("pl"), hit[1].get("pl")))

# ٥ الإعادة، وما لم يُنفَّذ، وبلا وقف
A, st, d = day(cap=round(e + .02, 2))
buys = [o for o in A.log if o["side"] == "BUY"]
tags = [k["ref"].split(":")[2][10:] for o in buys for k in o["with"]]
w = show(A)
fill(A, d)
d2 = go(A, "10:41", "10:44", st)
check(len(buys) == 2 and tags == ["-SPY-s1", "-SPY-s2", "-SPY-s3", "-SPY-s4"] and (w["STP"][0], w["MKT"][0]) == ("-SPY-s3", "-SPY-s4") and d2["rows"][0]["bk"]["state"] == "exits" and set(show(A)) == {"STP", "MKT"} and not [o for o in A.log if o["ref"].endswith(":tx")],
      "٥ وما أُعيد إرسالُه بسعرٍ يقبله الوسيطُ فمعه أوامرُ خروجٍ بعلاماتٍ جديدة", (tags, w, d2["rows"][0]["bk"]["state"]))
A, st, d = day(until="10:47")
B, stb, db = day(cut=0)
fill(B, db)
wb = [k["kind"] for k in next(o for o in B.log if o["side"] == "BUY")["with"]]
db = go(B, "10:41", "10:44", stb)
check(d["rows"][0]["bk"]["state"] == "unfilled" and all(o["ref"].startswith(d["rows"][-1]["bk"]["ref"][:-3]) for o in A.orders) and len(A.orders) in (0, 3) and wb == ["MKT"] and set(show(B)) == {"MKT"} and db["rows"][0]["bk"]["state"] == "exits",
      "٥ب وما لم يُنفَّذ لا يترك أمراً، و«بلا وقف» لا يُرسل وقفاً", ([x["bk"]["state"] for x in d["rows"]], show(A), wb, show(B)))
os.remove(DY._proof())

print("\nالنتيجة:", "عطب ✖" if fail else "نظيف ✔")
sys.exit(fail)

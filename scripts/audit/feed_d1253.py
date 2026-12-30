#!/usr/bin/env python3
"""حارسُ D1253 — صفقةُ اليوم تُشترى وتُتابَع بسعر الوسيط المباشر متى فُعّل اشتراكُه، وبالمحسوب كما كانت ما لم يُفعَّل.

المالك 2026-12-30: «لو اشتركت بالأسعار المباشرة هل سيتعرف عليها صقر ويستفيد منها أم أيضاً سيكون صقر متأخراً ربع ساعة لأنه مستقل».

  ١ البوّابة: سعرُ عقد السهم والصندوق يُسأل عنه عقداً أو عقدين، والمؤشّراتُ بطريقها وحدَه
  ٢ يُسأل الوسيطُ مرّةً في اليوم قبل وقت الشراء، وما لم يُجب يُعاد سؤالُه
  ٣ وسعرٌ متأخّرٌ لا يُؤخذ على أنّه مباشر (وما يُفعل به يختبره ‏lag_d1258)
  ٤ وبالاشتراك: الأمرُ من عرض الوسيط، والوقفُ على طلبه، وما انقطع منه فبالمحسوب
  ٥ والفارقُ الواسعُ لا يُشترى به
"""
from pathlib import Path

_s = (Path(__file__).resolve().parent / "stops_d1238.py").read_text(encoding="utf-8")
exec(compile(_s[_s.index("import asyncio"):_s.index("# ١ البوّابة")], str(Path(__file__).resolve()), "exec"))
SPYC = {"sym": "SPY", "expiry": "20261215", "strike": 702.0, "right": "C"}

# ١ البوّابة
ok = lambda *g: BR.check_quotes({"legs": list(g)})[0]                  # noqa: E731
bin_ = {"sym": "XSPBW", "expiry": "20261215", "strike": 700.0, "right": "C"}
xsp = {"sym": "XSP", "expiry": "20261215", "strike": 700.0, "right": "P"}
no = [g for g in ([SPYC] * 3, [{**SPYC, "sym": "SPXW"}], [{**SPYC, "sym": "NDX"}], [{**SPYC, "sym": "spy"}], [{**SPYC, "expiry": "2026-12-15"}], [{**SPYC, "right": "X"}], [{**SPYC, "strike": 0}], [SPYC, bin_], []) if ok(*g)]
check(ok(SPYC) == [SPYC] and ok({**SPYC, "strike": 702.5}, {**SPYC, "sym": "QQQ"}) and ok(bin_) == [{k: bin_[k] for k in ("expiry", "strike", "right")}] and ok(xsp) == [xsp] and not no,
      "١ البوّابةُ تقرأ سعرَ عقد السهم والصندوق، عقداً أو عقدين، وطريقُ عقود المؤشّر على حاله", no)
SAW: list = []
m = types.ModuleType("ib_async")
m.Option = lambda *a, **k: SAW.append((a[4], k.get("tradingClass"))) or NS(conId=len(SAW), a=a)
sys.modules["ib_async"] = m


class Ev(list):
    def __iadd__(self, f):
        self.append(f)
        return self

    def __isub__(self, f):
        self.remove(f)
        return self


class Feed:
    def __init__(self, kind):
        self.kind, self.errorEvent, self.t = kind, Ev(), []

    async def qualifyContractsAsync(self, *cs):
        return list(cs)

    reqMarketDataType = lambda self, n: None      # noqa: E731
    cancelMktData = lambda self, c: None          # noqa: E731

    def reqMktData(self, c, *a):
        self.t.append(NS(contract=c, marketDataType=self.kind, bid=1.0, ask=1.0, last=1.0, bidSize=1.0, askSize=1.0))
        return self.t[-1]


async def tell(kind, *legs):
    ln = BR.Link(Feed(kind))
    ln.connected = lambda: True
    keep = asyncio.sleep

    async def tick(_s):
        for t in ln.ib.t:
            t.bid, t.ask, t.bidSize, t.askSize = 1.9, 1.94, 5.0, 7.0
        await keep(0)
    BR.asyncio.sleep = tick
    try:
        return await ln.quotes({"legs": list(legs)})
    finally:
        BR.asyncio.sleep = keep


one, two = asyncio.run(tell(1, SPYC)), asyncio.run(tell(3, xsp))
check(one[0] == two[0] == 200 and (one[1]["quotes"][0]["bid"], one[1]["quotes"][0]["ask"], one[1]["quotes"][0]["type"]) == (1.9, 1.94, 1) and two[1]["quotes"][0]["type"] == 3 and SAW == [("SMART", None), ("CBOE", "XSP")],
      "١ب ويُقال سعرُه ونوعُه: مباشرٌ أو متأخّر", (one, two, SAW))


# ٢ ٣ السؤالُ مرّةً في اليوم
def day(feed=3, start="09:31", until="10:45", mute=(), cap=400.0, ask=99.0, bid=98.0):
    fresh_all()
    SPOT.update(SPY=[700.0, 700.0], QQQ=[600.0, 600.0])
    radar()
    A = Account(ask=ask, bid=bid)
    A.feed, A.asked, A.times, say = feed, [], [], A.quotes

    async def quotes(legs):
        hm = A.now.astimezone(NY).strftime("%H:%M")
        A.times.append(hm)
        return (None, "x") if hm in mute else await say(legs)
    A.quotes = quotes
    st = book(cap)
    return A, st, go(A, start, until, st)


A, st, d = day()
r = d["rows"][0]
B, stb, db = day(mute=("09:50", "09:51"))
C, stc, dc = day(start="10:30")
asked = lambda x: [t for t in x.times if t < "10:30"]                   # noqa: E731 — وما بعدها سؤالٌ عن ثمن العقد المختار
check(asked(A) == ["09:50"] and A.asked[0]["sym"] == "SPY" and A.asked[0]["strike"] == 700.0 and A.asked[0]["right"] == "C" and d["feed"] == {"day": DAY, "live": False} and asked(B) == ["09:50", "09:51", "09:52"] and asked(C) == [] and "feed" not in dc,
      "٢ يُسأل الوسيطُ مرّةً في اليوم بعد عشرين دقيقةً من الافتتاح، وما لم يُجب يُعاد سؤالُه", (A.times, B.times, C.times, d.get("feed")))
c = dc["rows"][0]
check(not r["live"] and (r["est"], r["ask"], r["qty"], r["contract"]) == (c["est"], c["ask"], c["qty"], c["contract"]) and r["est"] < 10, "٣ وسعرٌ متأخّرٌ لا يُؤخذ على أنّه مباشر", (r["est"], c["est"], A.times))

# ٤ بالاشتراك
A, st, d = day(1, ask=2.4, bid=2.36)
r = d["rows"][0]
b = r["bk"]
stop = next((o["stop"] for o in A.orders if o["kind"] == "STP"), None)
check(d["feed"]["live"] and r["live"] and (r["est"], r["ask"]) == (2.4, BM.tick(2.4 * 1.03)) and b["fill_px"] == 2.4 and b["bid"] == 2.36 and stop == round(2.4 * .5, 2), "٤ وبالاشتراك: الأمرُ من عرض الوسيط، والمتابعةُ والوقفُ على طلبه", (r["est"], r["ask"], b.get("bid"), stop))
A.bid, A.ask = 2.9, 2.95                                                            # والمحسوبُ على سعر الأصل لم يتحرّك
d = go(A, "10:45", "10:47", st)
b = d["rows"][0]["bk"]
hi = b["hi"]
A.feed = 3                                                             # انقطع المباشر
d = go(A, "10:47", "10:48", st)
gone = d["rows"][0]["bk"]["bid"]
calc = round(asyncio.run(DY.price({**d["rows"][0], "live": False}))[0], 4)
check(hi == 2.9 and b["lock"] and next(o["stop"] for o in A.orders if o["kind"] == "STP") > stop and gone == calc != 2.9 and A.own == r["qty"], "٤ب ويُحفظ الربحُ بسعره المباشر، وما انقطع منه فبالمحسوب ولا يُباع لانقطاعه", (hi, b["lock"], gone, calc))

# ٥ الفارقُ الواسع
A, st, d = day(1, ask=2.4, bid=2.0)
check(not d["rows"] and d["why"] == "الفارق بين الطلب والعرض واسع." and not [o for o in A.log if o["side"] == "BUY"], "٥ والفارقُ الواسعُ لا يُشترى به، ويُقال سببُه", (d.get("why"), len(d["rows"])))
A, st, d = day(1, ask=9.0, bid=8.9)
check(not d["rows"] and d["why"] == "لا عقد يناسب الرصيد في جهة السوق.", "٥ب وما زاد سعرُه المباشر على الرصيد لا يُشترى", d.get("why"))

print("\nالنتيجة:", "عطب ✖" if fail else "نظيف ✔")
sys.exit(fail)

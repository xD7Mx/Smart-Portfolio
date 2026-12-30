#!/usr/bin/env python3
"""حارسُ D1258 — نتيجةُ الحساب التجريبيّ هي ما كان سيقع في السوق: صقر يقرأ بتأخّر الوسيط نفسِه، فلا ربحَ ولا خسارةَ من فارق الساعة.

قِيس على الوسيط (2026-12-30): بلا اشتراكٍ يعرض التجريبيُّ ويُنفِّذ بسعر السوق قبل ربع ساعة. فكان صقر يقرّر بسعر الآن ويشتري بما مضى.
سوقٌ مصنوعٌ يتحرّك دقيقةً دقيقة، وحسابان: مباشرٌ، ومتأخّرٌ ربعَ ساعة — ويومُ التداول نفسُه في كليهما.

  ١ الصفقةُ نفسُها في الحسابين: العقدُ وثمنُ شرائه وبيعِه وسببُه ونتيجتُه — بفارق ربع ساعةٍ في الساعة
  ٢ وكذلك متى انقلب السوق، أو لم تصل قراءةُ الوسيط
  ٣ والعطبُ القديم يُرى: القرارُ بسعر الآن والتنفيذُ بما مضى يُربح ما لا يُربح في السوق
  ٤ ويُقال سببُ الانتظار، ووقتُ الشراء على اللوحة بساعته
  ٥ وتنبيهٌ ظهر بعد لحظة القرار لا يُشترى به

    python3 scripts/audit/lag_d1258.py
"""
import math
from pathlib import Path

_s = (Path(__file__).resolve().parent / "stops_d1238.py").read_text(encoding="utf-8")
exec(compile(_s[_s.index("import asyncio"):_s.index("# ١ البوّابة")], str(Path(__file__).resolve()), "exec"))
REAL = dt.timedelta(minutes=15)
DY.LAG = REAL
CLOCK = {"now": None}


def track(peak: float, fall: float):
    """سعرُ SPY بالدقيقة منذ منتصف الليل: ثابتٌ حتى 10:30، ثمّ يصعد ‏peak في ساعة، ثمّ يهبط ‏fall في ساعتين."""
    def S(m: float) -> float:
        up, dn = min(max(m - 630, 0), 60) / 60, min(max(m - 690, 0), 120) / 120
        return 700.0 + peak * up - fall * dn + .06 * math.sin(m / 3)
    return S


S = {"f": track(2.4, 4.0)}
minute = lambda t: (lambda x: x.hour * 60 + x.minute)(t.astimezone(NY))      # noqa: E731
was = lambda late=0: S["f"](minute(CLOCK["now"]) - late)                     # noqa: E731


async def moving(sym, t=None):
    es = [{"t": 1, "date": DAY}, {"t": 2, "date": NEXT}, {"t": 5, "date": FAR}]
    e, k = next(x for x in es if x["t"] == (t or 1)), {"SPY": 1.0, "QQQ": .9}.get(sym, .3)
    return {**series(sym, was() * k, was(15) * k, {1: .4, 2: 1, 5: 2}[e["t"]] * SPOT["s"], e["date"]), "expirations": es, "expiry": e["t"]}
OC.chain = moving


class Broker(Account):
    """يعرض ويُنفِّذ بسعر العقد قبل ‏late دقيقة."""
    def __init__(self, late):
        self.late, self.leg, self.mute = late, None, False
        super().__init__()
        self.feed = 3 if late else 1

    def side(self, up):
        if not self.leg:
            return 99.0
        x = DY.worth(was(self.late) * {"SPY": 1.0, "QQQ": .9}[self.leg["sym"]], self.leg["strike"], SPOT["s"], 1 if self.leg["right"] == "C" else -1)
        return round(x * (1 + up * .006), 2)
    ask = property(lambda self: self.side(1), lambda self, v: None)
    bid = property(lambda self: self.side(-1), lambda self, v: None)

    async def place(self, o):
        self.leg = o
        return await super().place(o)

    async def quotes(self, legs):
        self.leg = self.leg if self.own else legs[0]
        return (None, "x") if self.mute else await super().quotes(legs)


BUYS: dict = {}


def trade(late, sides, lag=REAL, mute=False, until="16:05", cap=400.0, alerts=()):
    fresh_all()
    radar(*alerts)
    SIDE["rows"], DY.LAG = sides, lag
    A, st = Broker(late), book(cap)
    A.mute = mute
    T.load, T.save = lambda market="us": st, lambda st_: None
    BK.place, BK.cancel, BK.snapshot, BK.quotes = A.place, A.cancel, A.snapshot, A.quotes
    now, why = at(DAY, "09:31"), {}
    BUYS.clear()
    while now < at(DAY, until):
        CLOCK["now"] = A.now = now
        T._now = lambda now=now: now
        A.trade()
        asyncio.run(DY.step(now))
        v = DY.view(now)
        why[(hm := now.astimezone(NY).strftime("%H:%M"))] = v["why"]
        BUYS[hm] = v["buy"] and dt.datetime.fromisoformat(v["buy"]).astimezone(NY).strftime("%H:%M")
        now += dt.timedelta(minutes=1)
    d = DY.load()
    DY.LAG = REAL
    return d["rows"][0] if d["rows"] else None, why, v, A


def told(r):
    b, hm = r["bk"], lambda x: minute(dt.datetime.fromisoformat(x))      # noqa: E731
    return (r["contract"], b.get("out"), b["fill_px"], b.get("exit_px"), b.get("pl"), r["qty"]), (hm(r["opened"]), hm(b["closed"]))


long_ = lambda hm: (32, 40, 5, 5) if hm >= "10:20" else (20, 40, 0, 0)      # noqa: E731
turn = lambda hm: (32, 40, 5, 5) if "10:20" <= hm < "11:20" else (18, 40, -2, -2)      # noqa: E731

# ١ ٢
same = {}
for name, path, sides, mute in (("الوقف المتحرّك", (2.4, 4.0), long_, False), ("وقف الخسارة", (.2, 6.0), long_, False), ("انقلاب السوق", (1.0, .5), turn, False), ("بلا قراءةٍ من الوسيط", (2.4, 4.0), long_, True)):
    S["f"] = track(*path)
    live, late = trade(0, sides)[0], trade(15, sides, mute=mute)[0]
    a, b = told(live), told(late)
    near_ = all(x == y if isinstance(x, (str, int)) or x is None else abs(x - y) <= (.03 if mute else 1e-6) * (100 if i == 4 else 1) for i, (x, y) in enumerate(zip(a[0], b[0])))
    same[name] = (near_ and {y - x for x, y in zip(a[1], b[1])} <= ({15} if not mute else {14, 15, 16}) and a[0][1] is not None, a, b)
check(same["الوقف المتحرّك"][0] and same["وقف الخسارة"][0], "١ الصفقةُ نفسُها في الحسابين: العقدُ وثمناه وسببُ بيعه ونتيجتُه، بفارق ربع ساعة", same)
check({same[k][1][0][1] for k in ("الوقف المتحرّك", "وقف الخسارة")} == {"lock", "stop"} or len({same[k][1][0][1] for k in same}) >= 3, "١ب وفي مخارجها كلّها لا مخرجٍ واحد", {k: v[1][0][1] for k, v in same.items()})
check(same["انقلاب السوق"][0] and same["انقلاب السوق"][1][0][1] == "flip" and same["بلا قراءةٍ من الوسيط"][0], "٢ وكذلك متى انقلب السوقُ، أو لم تصل قراءةُ الوسيط فقُرئ المتأخّرُ من السلسلة", {k: same[k] for k in list(same)[2:]})

# ٣ العطبُ القديم
S["f"] = track(2.4, 4.0)
true, old = trade(0, long_)[0], trade(15, long_, lag=dt.timedelta(0))[0]
check(true and old and old["bk"].get("fill_px") and old["bk"]["fill_px"] <= true["bk"]["fill_px"] and round(old["bk"].get("pl", 0) - true["bk"]["pl"], 2) != 0, "٣ والعطبُ القديم يُرى: القرارُ بسعر الآن والتنفيذُ بما مضى نتيجتُه غيرُ نتيجة السوق",
      (true and told(true), old and (old["bk"].get("fill_px"), old["bk"].get("pl"), old["bk"]["state"])))

# ٤ ما يُقال وهو ينتظر
r, why, v, _ = trade(15, long_, until="10:55")
said = dict(BUYS)
r2, _, v2, _ = trade(0, long_, until="10:41")
first = next((k for k, x in why.items() if x == DY.LATER), None)
check(r is None and first == "10:40" and why["10:54"] == DY.LATER and why["10:39"] is None and {said[k] for k in said if k >= "10:40"} == {"10:55"} and said["10:39"] is None and v2["buy"] is None
      and (v["from"][11:16], v["to"][11:16]) == ("10:45", "14:45") and (v2["from"][11:16], v2["to"][11:16]) == ("10:30", "14:30"),
      "٤ من ثبات الجهة حتى الشراء يُقال متى يُشترى بالدقيقة، ووقتُ الشراء على اللوحة بساعته", (first, r, v, v2, {k: said[k] for k in list(said)[-18:]}))
gone_ = lambda hm: (32, 40, 5, 5) if "10:20" <= hm < "10:45" else (20, 40, 0, 0)      # noqa: E731
r3, why3, _, _ = trade(15, gone_, until="11:00")
check(r3 and minute(dt.datetime.fromisoformat(r3["opened"])) == 655 and why3["10:54"] == DY.LATER and BUYS["10:54"] == "10:55", "٤ب وجهةٌ ثبتت ثمّ زالت قبل أن يبلغها السعرُ تُشترى في دقيقتها كما كان سيقع، ولا يُقال قبلها «لا شراء»", (r3 and r3["opened"], why3.get("10:54"), BUYS.get("10:54")))

# ٥ التنبيه
CLOCK["now"] = at(DAY, "10:41")
S["f"] = track(.2, .2)
x = lambda k: DY.worth(700.0, k, SPOT["s"], 1)      # noqa: E731
early = alert("SPY", 702, "call", round(x(702), 2), 5e6)
got = {}
for k, hm in (("قبل القرار", "15:35"), ("بعده", "15:50")):
    r = trade(15, long_, until="11:00", alerts=[{**early, "at": f"{DAY}T{hm}:00+00:00"}])[0]
    got[k] = r and (r["from"], r["strike"])
check(got["قبل القرار"] == ("radar", 702.0) and got["بعده"] and got["بعده"][0] == "fund", "٥ وتنبيهٌ ظهر بعد لحظة القرار لا يُشترى به", got)

print("\nالنتيجة:", "عطب ✖" if fail else "نظيف ✔")
sys.exit(fail)

#!/usr/bin/env python3
"""حارسُ D1139 — مسارُ ليلة القوّة في محافظ صقر بعقدَي XSP معاً (المالك 2026-12-23: «هيا ابغى نتيجة قوية»): العقدُ اليوميُّ لا بائعَ له قبل يومه، فكان المسارُ لا يُنفَّذ.

  ١ العرضُ والعددُ بحصّة الليلة، وأصغرُه نقطةٌ واحدة، ولا يزيد على النقد ولا على حدّ الوسيط — وكلُّ ما يُختار يقبله الوسيطُ نفسُه
  ٢ الليلةُ كاملةً على التجريبيّ: أمرٌ واحدٌ بعقديه، ومركزٌ بكلفته وعمولته، وربحُه وخسارتُه معلنان
  ٣ والحسمُ بإغلاق المؤشّر: كلُّه عند الحدّ فأعلى، ولا شيءَ دون الأدنى، وبينهما بقدره بعد الرقم النهائيّ
  ٤ والبوّابةُ منقطعةٌ ليلتَها ⇐ من مركزَي العقدين في الحساب، وعمولةٌ وصل نصفُها تُنتظر، وعقدٌ وصل دون صاحبه لا يُسجَّل
  ٥ ومحفظةُ التجارب وصقر بسعر العقدين المقروء: أوّلُ كلفةٍ عند الحدّ فأدنى وبأقلّ ما عُرض منهما، وما ليس سوقاً لا يُسجَّل
  ٦ وعلى تاريخ السوق بالعقدين معاً، وثمنُهما متوسّطُ العقد اليوميّ بين حدّيهما
  ٧ والقيمةُ الآن من مركزَي العقدين، وقراءةٌ ناقصةٌ لا تُؤخذ

    python3 scripts/audit/pair_d1139.py
"""
import asyncio
import copy
import datetime as dt
import importlib.util
import math
import os
import random
import sys
import tempfile
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d1139_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
for k in ("IBKR_MODE", "IBKR_READONLY", "IBKR_LIVE_ORDERS"):
    os.environ.pop(k, None)
from app.core.config import settings               # noqa: E402
from app.services import broker_ibkr as BK          # noqa: E402
from app.services import saqr_range as RG           # noqa: E402
from app.services import saqr_replay as RP          # noqa: E402
from app.services import saqr_spread as SS          # noqa: E402
from app.services import saqr_trader as T           # noqa: E402

spec = importlib.util.spec_from_file_location("sp_bridge", ROOT / "docker/ibgw/bridge.py")
BR = importlib.util.module_from_spec(spec)
spec.loader.exec_module(BR)
NY, UTC = ZoneInfo("America/New_York"), dt.timezone.utc
settings.IBKR_BRIDGE_TOKEN = "t0k"
T.save = lambda st: None
fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}{' — ' + str(detail)[:600] if detail != '' else ''}")


PX, VOL, REF = 7310.0, 12.0, "saqr:main:rg-2026-12-22-C:in"
# ١ العددُ والعرض
sizes = {e: [(g["w"], g["qty"]) for g in SS.choose(e, e, PX, VOL)] for e in (60.0, 95.0, 200.0, 866.0, 2000.0, 50000.0)}
hot = [(g["w"], g["qty"]) for g in SS.choose(866.0, 866.0, PX, VOL, True)]
rnd, wrong = random.Random(3), []
for _ in range(1500):
    e = rnd.uniform(60, 60000)
    cash, px, vol, best = e * rnd.uniform(.05, 1), rnd.uniform(4000, 9000), rnd.uniform(5, 60), rnd.random() < .3
    for g in SS.choose(e, cash, px, vol, best):
        q, err = BR.check_order(SS.order({"exp": "2026-12-23"}, {**g, "ref": REF}))
        cost, share = g["qty"] * (100 * g["cap"] + SS.FEE), SS.HOT_SHARE if best else SS.SHARE
        if err or q["strike"] - q["low"] != g["w"] or cost > cash or not 0 < g["cap"] < g["w"] or g["k"] * 10 >= px or (cost > 2.05 * share * e + 1 and (g["w"], g["qty"]) != (1, 1)):
            wrong.append((round(e), round(cash), g, err))
check(not wrong and sizes[60.0] == [] and sizes[95.0] == [(1, 1)] and sizes[200.0] == [(1, 1)] and sizes[866.0] == hot == [(3, 1)] and sizes[50000.0][0][1] <= RG.MAX_SETS and SS.SHARE == RG.SOLO_SHARE and RG.PAIR is True,
      "١ أعرضُ أمرٍ تتّسع له حصّةُ الليلة (إلى أقرب عدد، فلا يبلغ ضِعفَها)، وأصغرُه نقطةٌ واحدة — و1,500 حالةٍ عشوائيّةٍ يقبلها الوسيطُ كلُّها ولا تزيد على النقد", wrong[:2] or sizes)


class Account:
    """الحسابُ التجريبيّ: كلفةُ النقطة ‏ask، والعقدان مركزان، والعمولةُ لكلّ عقدٍ وحدها."""

    def __init__(self, ask=0.84, fee=(1.1, 1.2)):
        self.ask, self.fee, self.log, self.live_, self.fills, self.own, self.cut, self.down = ask, fee, [], [], [], {}, [], False

    async def place(self, o):
        self.log.append(o)
        q, err = BR.check_order(o)
        if err or self.down:
            return None, err or "البوّابةُ غيرُ متّصلة"
        self.live_.append(q)
        self.go()
        return {"ref": o["ref"], "status": "Submitted", "again": False}, None

    def go(self):
        for o in list(self.live_):
            w, n = o["strike"] - o["low"], o["qty"]
            if w * self.ask > o["lmt"] + 1e-9:
                continue
            self.live_.remove(o)
            hi, lo = 0.60, round(0.60 - w * (1 - self.ask), 4)
            for k, s, p, f in ((o["strike"], -1, hi, self.fee[0]), (o["low"], 1, lo, self.fee[1])):
                self.own[(o["expiry"], k)] = {"qty": float(s * n), "avg": round(100 * p - s * (f or 0) * -1, 4) if s > 0 else round(100 * p - (f or 0), 4), "px": p}
                self.fills.append({"sec": "OPT", "sym": "XSP", "right": "P", "strike": k, "ref": o["ref"], "side": "BOT" if s > 0 else "SLD", "qty": float(n), "px": p, "fee": f and f * n})
            self.fills.append({"sec": "BAG", "sym": "XSP", "ref": o["ref"], "side": "BOT", "qty": float(n), "px": round(lo - hi, 4), "fee": None})

    async def cancel(self, prefix):
        self.cut.append(prefix)
        self.live_ = [o for o in self.live_ if not o["ref"].startswith(prefix)]
        return {"cancelled": 1}, None

    async def snapshot(self):
        if self.down:
            return None, "البوّابةُ غيرُ متّصلة"
        return {"paper": True, "account": "DU•••67", "orders": list(self.live_), "fills": copy.deepcopy(self.fills), "history": [], "summary": {},
                "positions": [{"sec": "OPT", "sym": "XSP", "expiry": e, "right": "P", "strike": k, **v} for (e, k), v in self.own.items()]}, None


CL, BOX = [6000 + i * 5.0 for i in range(260)], {}


async def rd(_now, end=None):
    return BOX["d"], ""


async def official(_day, _end, _now):
    return BOX.get("px")


async def _past(_now):                                             # ‏D1147: آخرُ ستّين أمراً رابحة — وحكمُها في ‏tired_d1147.py
    return {"n": 60, "sum": 257.0, "won": 50, "to": "2026-12-22"}

RG.read, RG.close_of, RP.past = rd, official, _past


def at(day, hh, mm, ss=0):
    return dt.datetime(2026, 12, day, hh, mm, ss, tzinfo=NY)


def tick(st, day=22, hh=15, mm=55, px=PX, fear=None):
    now = at(day, hh, mm)
    T._now = lambda: now.astimezone(UTC)
    BOX["d"] = {"closes": list(CL), "px": px, "seen": px, "vol": VOL, "fear": fear}
    clock = T.us_clock(now)
    if RG.due(st, now, clock):
        asyncio.run(RG.step(st, now.astimezone(UTC), clock))


def night(cash=866.0, mins=((15, 55), (15, 56), (16, 0), (16, 1)), fear=None, **k):
    A, st = Account(**k), T.fresh(cash, True, "us")
    BK.place, BK.cancel, BK.snapshot = A.place, A.cancel, A.snapshot
    st["settings"] = {"dip": True, "rng": True, "guard": False}   # ‏D1261: المسارُ بقاعدته وحدها — وإدارةُ المخاطر عليه في guard_d1261
    for hh, mm in mins:
        tick(st, hh=hh, mm=mm, fear=fear)
    return A, st


# ٢ الليلة
A, st = night()
p = st["positions"][0] if st["positions"] else {}
o = A.log[0] if A.log else {}
check(len(A.log) == 1 and (o["sec"], o["sym"], o["strike"], o["low"], o["qty"], o["ref"]) == ("SPR", "XSP", 728.0, 725.0, 1, REF) and len(st["positions"]) == 1 and p["contract"] == "XSP 2026-12-23 728/725P" and p["name"] == "عند 7,280 فأعلى"
      and p["cost"] == round(252 + 2.3, 2) and p["fee_in"] == 2.3 and p["win"] == round(300 - p["cost"], 2) and p["loss"] == -p["cost"] and st["cash"] == round(866 - p["cost"], 2) and p["sides"][0]["w"] == 3 and "عقدين معاً" in st["rng_meta"]["why"]
      and any("بيع 728 وشراء 725" in x for x in p["why"]) and not st.get("rng_q"), "٢ أمرٌ واحدٌ بعقديه، ومركزٌ بكلفته وعمولته كما قالتهما IBKR، وربحُه وخسارتُه معلنان", [p.get("contract"), p.get("cost"), p.get("win"), st["rng_meta"]["why"]])
A2, dear = night(ask=0.97)
check(not dear["positions"] and dear["cash"] == 866.0 and dear["rng_meta"]["do"] == "missed" and A2.cut == ["saqr:main:rg-2026-12-22"] and len(A2.log) == 1, "٢ب وما طلب السوقُ فيه فوق الحدّ يُلغى عند الإغلاق ولا يُسجَّل", dear["rng_meta"]["why"])
one, big = night(200.0, ask=0.78)[1], night(5000.0, fear=-.06, ask=0.78)[1]
check([(x["sides"][0]["w"], x["qty"]) for x in one["positions"]] == [(1, 1)] and [(x["sides"][0]["w"], x["qty"]) for x in big["positions"]] == [(3, 6)] and big["positions"][0]["sides"][0]["k"] == 729 and "12 عقداً" in big["rng_meta"]["why"] and big["cash"] == round(5000 - big["positions"][0]["cost"], 2),
      "٢ج ومن 200$ عقدان بنقطةٍ واحدة، وليلةُ أقوى الأيّام بحصّتها", big["rng_meta"]["why"])

# ‏D1143 (المالك 2026-12-23: «لنتنازل قليلا ونقول ان النجاح يكون 80% واكثر» ثمّ «اجعل محفظة صقر 200 دولار… لدخول بنفس المبلغ على الحساب الاساسي»): الحدُّ أقربُ من حدّ العقد اليوميّ
# ولا يبلغ السعر، ولا يُدفع فوق ما قيس من نجاحه — والحسابُ الأساسيّ بالحدّ والسعرِ نفسِهما: ما يُمتحن هو ما يعمل
far, off = [], []
for _ in range(3000):
    px, vol, hot_ = rnd.uniform(4000, 9000), rnd.uniform(6, 50), rnd.random() < .3
    mine = SS.choose(9000.0, 9000.0, px, vol, hot_)
    main, day_ = SS.careful(mine, px, vol, 9000.0), RG.one(px, vol, down=RG.HOT_DOWN if hot_ else None)
    s_ = RG.VOL_K * vol / 100 / math.sqrt(252)
    at_ = lambda k: max(RG.LOW[0], math.log(k * 10 / px) / s_)     # noqa: E731
    if not mine or not main or main[0]["k"] != mine[0]["k"] or (main[0]["w"], main[0]["qty"], main[0]["cap"]) != (1, 1, SS.limit(px, vol, mine[0]["k"], 1)) or (day_ and day_["k"] > mine[0]["k"]):
        off.append((round(px), round(vol, 1), mine, main))
    elif at_(mine[0]["k"]) > -(SS.HOT_DOWN if hot_ else SS.DOWN) + 1e-9 or mine[0]["k"] * 10 >= px or mine[0]["cap"] / mine[0]["w"] >= RG.odds(RG.LOW, at_(mine[0]["k"] - mine[0]["w"])):
        far.append((round(px), round(vol, 1), mine[0]))
steps_ = [RG.odds(RG.LOW, -1.40 + .05 * i) for i in range(23)]
check(not off and not far and (SS.DOWN, SS.HOT_DOWN, SS.MAIN_FEE) == (.5, .4, 2.29) and None not in steps_ and steps_ == sorted(steps_, reverse=True) and RG.odds(RG.LOW, -.25) is None and abs(RG.odds(RG.LOW, -.4) - .747) < 1e-6,
      "٢د الحدُّ أقربُ (84٪) وهو نفسُه في محفظة صقر والحساب الأساسيّ وبعمولة أمرٍ واحد (2.29$)، وجدولُ النجاح مقيسٌ حتى ‎−0.30 ولا سعرَ لِما بعده", off[:1] or far[:2] or steps_[-3:])


# ٣ الحسم
def close_at(px, mm=20, src=None):
    s = copy.deepcopy(src or st)
    BOX["px"] = px
    tick(s, day=23, hh=16, mm=mm)
    return s["closed"][0] if s["closed"] else None


up, dn, mid, fin, edge = close_at(7281.5), close_at(7230.0), close_at(7272.0), close_at(7272.0, 50), close_at(7280.4)
check(up["pl"] == p["win"] and dn["pl"] == p["loss"] and mid is None and edge is None and fin["exit_px"] == 2.2 and fin["pl"] == round(220 - p["cost"], 2) and up["exit_px"] == 3.0 and dn["exit_px"] == 0.0 and all(x["reason"] == "settled" and x["fee_out"] == 0 for x in (up, dn, fin)),
      "٣ كلُّه عند الحدّ فأعلى ولا شيءَ دون الأدنى، وبينهما بقدره — وما قرُب من الحدّين ينتظر الرقمَ النهائيّ", [up["pl"], dn["pl"], fin["pl"]])

# ٤ العثرات
B, s4 = night(mins=((15, 55),), fee=(None, 1.2))
wait = bool(s4.get("rng_q")) and not s4["positions"]
tick(s4, hh=16, mm=1)
late = s4["positions"][0]["fee_in"] if s4["positions"] else None
C, s5 = night(mins=())
C.down = False
tick(s5)
s5 = T.fresh(866.0, True, "us")
s5["settings"] = {"dip": True, "rng": True, "guard": False}
C2 = Account(fee=(None, None))
BK.place, BK.cancel, BK.snapshot = C2.place, C2.cancel, C2.snapshot
tick(s5)
C2.down = True
tick(s5, hh=16, mm=1)
pend = bool(s5.get("rng_q")) and not s5["positions"]
C2.down, C2.fills = False, []
tick(s5, day=23, hh=9, mm=35)
from_acct = s5["positions"][0]["cost"] if s5["positions"] else None
half = [f for f in A.fills if not (f["sec"] == "OPT" and f["strike"] == 724.0)]
check(wait and late == SS.FEE and pend and from_acct == 252.0 and SS.filled({"fills": half}, REF, 727, 3) is None and SS.owned({"positions": [x for x in asyncio.run(A.snapshot())[0]["positions"] if x["qty"] < 0]}, "2026-12-23", {"k": 727, "w": 3, "qty": 1}) is None,
      "٤ عمولةٌ وصل نصفُها تُنتظر ثمّ تُحسب المعروفة، وبوّابةٌ انقطعت ليلتَها ⇐ من مركزَي العقدين، وعقدٌ دون صاحبه لا يُسجَّل", [wait, late, pend, from_acct])


# ٥ بلا وسيط: السعرُ المقروء
def lab(quote, cash=866.0, mins=((15, 55), (16, 5), (16, 10), (16, 11), (16, 16))):
    s, seen = T.fresh(cash, True, "lab"), []
    s["settings"] = {"dip": True, "rng": True}

    async def quotes(legs):
        q, err = BR.check_quotes({"legs": legs})
        seen.append([(x["sym"], x["strike"], x["right"]) for x in q or []])
        return (None, err) if err else quote(len(seen))
    BK.quotes = quotes
    for hh, mm in mins:
        tick(s, hh=hh, mm=mm)
    return s, seen


Q = lambda b, a, bs=5, as_=9, typ=3: ([{"type": typ, "bid": b, "ask": b + .02, "bid_size": bs, "ask_size": 9}, {"type": typ, "bid": a - .02, "ask": a, "bid_size": 9, "ask_size": as_}], None)      # noqa: E731
s1, n1 = lab(lambda i: Q(.60, .55) if i == 1 else Q(.80, .32))
bad = {k: lab(lambda _i, f=f: f) for k, f in {"حيٌّ في غير وقته": Q(.80, .32, typ=1), "بلا طلب": Q(0, .32), "طلبٌ بلا عدد": Q(.80, .32, bs=0), "مستحيل": Q(3.4, .30), "دون السوق": Q(1.9, .20), "لا جواب": (None, "لم تردّ البوّابةُ في وقتها")}.items()}
p1 = s1["positions"][0] if s1["positions"] else {}
thin = lab(lambda _i: Q(.9, .4, bs=2, as_=3), cash=5000.0)[0]
check(n1 == [[("XSP", 728.0, "P"), ("XSP", 725.0, "P")]] * 2 and p1.get("cost") == round(252 + SS.FEE, 2) and not p1.get("bk") and "محاكاة بسعر عرض IBKR: 2.52$." in p1["why"] and not [k for k, (x, _) in bad.items() if x["positions"] or x["cash"] != 866.0]
      and thin["positions"][0]["qty"] == 2 and thin["positions"][0]["sides"][0]["w"] == 3,
      "٥ أوّلُ كلفةٍ عند الحدّ فأدنى من عرضَي العقدين وبأقلّ ما عُرض منهما، وما ليس سوقاً لا يُسجَّل", {k: x["rng_meta"]["why"] for k, (x, _) in bad.items()} if not p1 else [p1["cost"], thin["positions"][0]["qty"]])

# ٦ تاريخُ السوق
r = random.Random(5)
DATA, x, v, d = {s: {} for s in RP.SYMS}, 6000.0, 17.0, dt.date(2025, 1, 2)
prev: dict = {}
while d <= dt.date(2026, 12, 22):
    if T.us_clock(dt.datetime.combine(d, dt.time(12), UTC)):
        m = r.gauss(.0011, .008)
        x, v = x * (1 + m), max(10.0, min(45.0, v * (1 - 6 * m) + .15 * (16 - v)))
        DATA["^GSPC"][d.isoformat()], DATA["^VIX"][d.isoformat()], DATA["^VIX1D"][d.isoformat()] = round(x, 2), round(v, 2), round(v * .8, 2)
        for i, f, k in (("QQQ", "TQQQ", 1.3), ("SPY", "UPRO", 1.0)):
            for s, b, lev in ((i, 600.0, 1), (f, 15.0, 3)):
                prev[s] = DATA[s][d.isoformat()] = round(prev.get(s, b) * (1 + lev * k * m), 2)
    d += dt.timedelta(days=1)
T._now = lambda: dt.datetime(2026, 12, 23, 1, 0, tzinfo=UTC)
hist = T.fresh(600.0, True, "lab")
hist["settings"] = dict(T.LAB_START)
RP.walk(hist, copy.deepcopy(DATA), "2026-01-20")
rows = [c for c in hist["closed"] if c.get("rng")]
bound = [(k, w, vol) for vol in (8.0, 12.0, 20.0) for k in (725, 731, 735) for w in (1, 2, 3) if not w * (RP.ask(740.0, k, vol, "C") - .02) - 1e-9 <= RP.ask(740.0, k, vol, "C", w) <= w * RP.ask(740.0, k - w, vol, "C") + .02 + 1e-9]
check(len(rows) >= 8 and all(c["sides"][0]["w"] in (1, 2, 3) and c["fee_in"] == round(SS.FEE * c["qty"], 2) and "محسوب" in " ".join(c["why"]) for c in rows) and abs(600 + sum(c["pl"] for c in hist["closed"]) + sum(T.mark_of(y) - y["cost"] for y in hist["positions"]) - hist["equity"][-1][1]) < .02
      and not bound, "٦ وعلى تاريخ السوق بالعقدين معاً، والحسابُ يستوي، وثمنُهما بين ثمنَي العقد اليوميّ عند حدّيهما", [len(rows), bound[:2]])

# ٧ القيمة
snap = asyncio.run(A.snapshot())[0]
g = copy.deepcopy(p)
RG.mark(g, snap, "x")
kept = g["bid"]
snap["positions"][0]["px"] = None
RG.mark(g, snap, "x")
snap["positions"][0]["px"] = 9.0
RG.mark(g, snap, "x")
check(kept == 2.52 and g["bid"] == 2.52, "٧ القيمةُ الآن من مركزَي العقدين، وقراءةٌ ناقصةٌ أو مستحيلةٌ لا تُؤخذ", [kept, g["bid"]])
print("\nالنتيجة:", "نظيف ✔" if not fail else "عطب ✖")
sys.exit(fail)

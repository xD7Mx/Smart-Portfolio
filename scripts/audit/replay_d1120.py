#!/usr/bin/env python3
"""‏D1120 — محفظةُ التجارب على تاريخ السوق (المالك 2026-12-23: «تبدأ الصفقات من الآن خارج وقت السوق اعتماداً على تاريخ الماضي»).

  ١ لا قرارَ يرى ما بعد يومه   ٢ حسابُها يستوي: النقدُ والصفقاتُ والمنحنى   ٣ كلُّ صفقةٍ موسومةٌ وتقول إنّ سعر عقدها محسوب   ٤ وعقدُ الصعود وحده، ومالُ عقدٍ حُسم لا يُشترى به في يومه
  ٥ لمحفظة التجارب وحدها، والسابقةُ في الأرشيف   ٦ وتاريخٌ ناقصٌ أو بدايةٌ خارج المدى ⇐ لا تتغيّر المحفظة   ٧ وثمنُ العقد كما في القياس   ٨ ومهمّةُ الخادم تقبله بشكله وحده
"""
import asyncio
import copy
import datetime as dt
import os
import random
import re
import sys
import tempfile

TMP = tempfile.mkdtemp(prefix="sp_d1120_")
os.environ["LASTGOOD_PATH"] = os.path.join(TMP, "l.json")
os.environ["SP_STATE_DIR"] = TMP
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [os.path.join(ROOT, "backend"), os.path.join(ROOT, "scripts", "ops")]
from app.services import market_data as MD, saqr_range as RG, saqr_rebound as RB, saqr_replay as RP, saqr_trader as T  # noqa: E402

fail, RG.PAIR = 0, False                                          # ‏D1139: بالعقد اليوميّ هنا — والعقدان معاً في ‏pair_d1139.py


def check(ok, name, got=""):
    global fail
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f" — {str(got)[:500]}"))
    fail |= not ok


NOW = dt.datetime(2026, 12, 23, 1, 0, tzinfo=dt.timezone.utc)
T._now = lambda: NOW
rnd, DAYS, d = random.Random(5), [], dt.date(2025, 1, 2)
while d <= dt.date(2026, 12, 22):
    if T.us_clock(dt.datetime.combine(d, dt.time(12), dt.timezone.utc)):
        DAYS.append(d.isoformat())
    d += dt.timedelta(days=1)
DATA, p, v = {s: {} for s in RP.SYMS}, 6000.0, 17.0
for x in DAYS:
    m = rnd.gauss(.0011, .008)
    p *= 1 + m
    v = max(10.0, min(45.0, v * (1 - 6 * m) + .15 * (16 - v)))
    DATA["^GSPC"][x], DATA["^VIX"][x], DATA["^VIX1D"][x] = round(p, 2), round(v, 2), round(v * .8, 2)
    for i, f, k in (("QQQ", "TQQQ", 1.3), ("SPY", "UPRO", 1.0)):
        a = DATA[i].get(DAYS[max(0, DAYS.index(x) - 1)], 600.0)
        b = DATA[f].get(DAYS[max(0, DAYS.index(x) - 1)], 15.0)
        DATA[i][x], DATA[f][x] = round(a * (1 + k * m), 2), round(b * (1 + 3 * k * m), 2)
START = "2026-01-20"


def run(data, cap=200.0, start=START):
    st = T.fresh(cap, True, "lab")
    st["settings"] = dict(T.LAB_START)
    return RP.walk(st, copy.deepcopy(data), start)


key = lambda c: (c["opened"], c["closed"], c["contract"], c["qty"], c["entry_px"], c["pl"])      # noqa: E731
st = run(DATA)
rows = sorted(st["closed"], key=lambda c: c["closed"])
rng, dip = [c for c in rows if c.get("rng")], [c for c in rows if c.get("dip")]
cut, late = "2026-08-31", copy.deepcopy(DATA)
for s in late.values():
    for x in s:
        if x > cut:
            s[x] = round(s[x] * (1.3 if x < "2026-10-15" else .7), 2)
st2 = run(late)
one, two = ([key(c) for c in sorted(z["closed"], key=lambda c: c["closed"]) if c["closed"][:10] <= cut] for z in (st, st2))
check(len(rng) >= 10 and len(dip) >= 3 and one == two and len(one) >= 8 and [e for e in st["equity"] if e[0][:10] <= cut] == [e for e in st2["equity"] if e[0][:10] <= cut],
      "١ ما بعد اليوم لا يغيّر قراراً ولا قيمةً قبله: تاريخان يفترقان في أيلول ومحفظتاهما حتى آب سواء", [len(rng), len(dip), len(one), len(two)])
val = sum(T.mark_of(x) for x in st["positions"])
steps = [e[0][:10] for e in st["equity"][1:]]
check(abs(200 + sum(c["pl"] for c in rows) + sum(T.mark_of(x) - x["cost"] for x in st["positions"]) - st["equity"][-1][1]) < .02 and abs(st["cash"] + val - T.equity(st)) < .01
      and steps == [x for x in DAYS if x >= START] and all(c["pl"] == round(c["proceeds"] - c["cost"], 2) and c["fee_in"] > 0 for c in rows) and min(e[1] for e in st["equity"]) > 0,
      "٢ ورأسُ المال وصافي الصفقات قيمتُها الآن، ونقطةٌ لكلّ جلسة، والعمولةُ على كلّ شراء", [st["equity"][-1], st["cash"], len(steps)])
check(all(c.get("replay") for c in rows + st["positions"]) and all("سعر العقد محسوب" in " ".join(c["why"]) and "IBKR" not in " ".join(c["why"]) for c in rng) and not any(c.get("bk") for c in rows)
      and st["replay"] == {"from": START, "to": "2026-12-22", "n": len(rows) + len(st["positions"])} and st["started"][:10] == START and all(e["at"][:10] <= "2026-12-22" for e in st["log"]) and T.goals(st, NOW) and T.weeks(st, NOW),
      "٣ وكلُّ صفقةٍ موسومةٌ وتقول إنّ سعر عقدها محسوب، ولا تُنسب إلى IBKR، والسجلُّ بأيّامه", st["replay"])
solo = all(len(c["sides"]) == 1 and c["sides"][0]["right"] == "C" and .6 <= c["entry_px"] <= .94 for c in rng)
spent = {}
for c in rng:
    spent.setdefault(c["opened"][:10], []).append(c)
eq = {e[0][:10]: e[1] for e in st["equity"]}
sized = all(sum(c["cost"] for c in z) <= max(100, RG.HOT_SHARE * eq[x] * 1.35) for x, z in spent.items())
tight = run(DATA, 120.0)
gap = [(a["closed"][:10], b["opened"][:10]) for a, b in zip(sorted((c for c in tight["closed"] if c.get("rng")), key=lambda c: c["opened"]), sorted((c for c in tight["closed"] if c.get("rng")), key=lambda c: c["opened"])[1:])]
check(solo and sized and gap and all(b >= a for a, b in gap) and any(a == b for a, b in gap) is False, "٤ عقدُ صعودٍ واحدُ الجهة بحصّته، و120$ لا تشتري يومَ حسم عقدها: مالُه في الجلسة التالية", [solo, sized, gap[:4]])


async def bars(sym, tf):
    return [{"date": x, "close": c} for x, c in sorted(SRC.get(sym, {}).items())]
SRC = DATA
MD.market_service.get_bars = bars
go = lambda c: asyncio.run(c)                                      # noqa: E731


def tried(*a):
    T._LOCK = asyncio.Lock()
    try:
        return go(T.set_capital(*a))
    except ValueError as e:
        return str(e)
us0 = T.load("us")
T.save(us0)
first = T.fresh(200.0, True, "lab")
first["settings"] = {**T.LAB_START, "rng": True}
first["rng_meta"] = {"date": "2026-12-22", "next": {"from": "2026-12-22", "line": 7000.0}}
T.buy(first, {"contract": "AAPL", "symbol": "AAPL", "ask": 1.0, "price": 1.0}, 1, ["x"], kind="stock")
T.sell(first, first["positions"][0]["id"], 1.1, "manual")
T.save(first)
no = tried(200.0, "us", START)
lab = tried(200.0, "lab", START)
kept = T.load("us")
check(isinstance(no, str) and "التجارب وحدها" in no and kept["capital"] == us0["capital"] and not kept.get("replay") and lab["replay"]["from"] == START and [key(c) for c in lab["closed"]] == [key(c) for c in st["closed"]]
      and lab["settings"] == first["settings"] and lab["runs"][0].get("archive") and lab["rng_meta"]["next"]["line"] == 7000.0 and T.view("lab")["replay"] == lab["replay"] and lab["acct"] == "sim",
      "٥ لمحفظة التجارب وحدها: السابقةُ في الأرشيف والأوامرُ كما هي، والحسابُ المربوط لا يُمسّ", [no, str(lab)[:200]])
before, says = T.load("lab"), []
for hole, start in ((("^GSPC", "2026-12-22"), START), (("TQQQ", "2026-06-10"), START), (None, "2023-01-03"), (None, "2027-01-04"), (None, "x")):
    SRC = copy.deepcopy(DATA)
    if hole:
        del SRC[hole[0]][hole[1]]
    says.append(tried(200.0, "lab", start))
SRC = DATA
check(all(isinstance(x, str) for x in says) and "ناقص" in says[0] and "TQQQ" in says[1] and "خارج المدى" in says[2] and T.load("lab") == before, "٦ وتاريخٌ ناقصٌ أو بدايةٌ خارج المدى ⇐ يُقال السبب ولا تتغيّر المحفظة", says)
sys.path.insert(0, os.path.join(ROOT, "scripts", "research", "saqr_paths"))
import range_daily as RS                          # noqa: E402
off = [(k, w, r, RP.ask(740.0, k, w, r), RS.ask(740.0, k, .9 * w / 100 / 252 ** .5, -.10, r)) for w in (8.0, 12.0, 20.0, 35.0) for k in (728, 733, 736, 739) for r in ("C", "P")]
bad = [x for x in off if x[4] < .985 and not -.0019 <= x[3] - x[4] <= .0101]
check(not bad and RP.ask(740.0, 735, 12.0, "C") > RP.ask(740.0, 737, 12.0, "C"), "٧ وثمنُ العقد ثمنُ القياس نفسُه مقرَّباً إلى السنت الأعلى — والعمولةُ فوقه", bad[:3])
ops = open(os.path.join(ROOT, ".github", "workflows", "ops.yml"), encoding="utf-8").read()
script = open(os.path.join(ROOT, "scripts", "ops", "saqr_restart.py"), encoding="utf-8").read()
line = next((x for x in ops.splitlines() if "D1120" in x), "")
ns = {}
parse = re.search(r'    arg, _, past = .*\n    m, _, amt = .*\n', script)
got = []
for a in ("lab:200:2026-01-02", "lab:200", "us:cash", "us", "sa:50000"):
    ns = {"arg": a}
    exec(re.sub(r"^    ", "", parse.group(0), flags=re.M), ns)
    got.append((ns["m"], ns["amt"], ns["past"]))
check("lab:[0-9]*:20[0-9][0-9]-[0-9][0-9]-[0-9][0-9])" in line and "[!0-9:-]" in line and got == [("lab", "200", "2026-01-02"), ("lab", "200", ""), ("us", "cash", ""), ("us", "", ""), ("sa", "50000", "")] and RB.MAX_AGE == 10,
      "٨ ومهمّةُ الخادم تقبل lab:200:2026-01-02 بشكلها وحده، وسائرُ مداخلها كما كانت", [line[:60], got])


# ══ ‏D1125 (المالك 2026-12-23): محفظةُ التجارب على الماضي وحده — كلُّ جلسةٍ تُضاف بعد انقضائها، ومحفظةُ صقر على الآتي وحده
CUT = "2026-12-01"
upto = lambda x: {s: {d: z for d, z in v.items() if d <= x} for s, v in DATA.items()}              # noqa: E731
grow, steps = run(upto(CUT)), 0
kept = [key(c) for c in grow["closed"]]
for x in [d for d in DAYS if d > CUT]:
    steps += RP.add(grow, upto(x)) == [x]
same = lambda a, b: [key(c) for c in a["closed"]] == [key(c) for c in b["closed"]] and a["equity"] == b["equity"] and abs(a["cash"] - b["cash"]) < 1e-9 and a["replay"] == b["replay"]      # noqa: E731
check(steps == len([d for d in DAYS if d > CUT]) >= 14 and same(grow, st) and set(kept) <= {key(c) for c in grow["closed"]} and RP.add(grow, DATA) == [] and same(grow, st),
      "٩ وجلسةٌ بعد جلسةٍ كالمشي مرّةً واحدة، وما سُجّل لا يُعاد حسابُه ولا تُضاف جلسةٌ مرّتين", [steps, grow["equity"][-1], st["equity"][-1]])
utc = lambda *a: dt.datetime(2026, 12, *a, tzinfo=dt.timezone.utc)      # noqa: E731


def day_at(now, src):
    global SRC
    SRC, T._LOCK, T._now = src, asyncio.Lock(), lambda: now
    try:
        return go(T.lab_day())
    except ValueError as e:
        return str(e)
T.save(run(upto("2026-12-21")))
us1, told = T.load("us"), [day_at(utc(22, 19), upto("2026-12-21")), day_at(utc(22, 21, 20), DATA)]     # في الجلسة · بعد إغلاقها بعشرين دقيقة
no_fear = copy.deepcopy(DATA)
del no_fear["^VIX1D"]["2026-12-22"]
told += [day_at(utc(22, 21, 31), no_fear), T.load("lab")["replay"]["to"], day_at(utc(22, 21, 33), DATA), day_at(utc(22, 21, 34), DATA)]
check(told[0] == [] and told[1] == [] and "الخوف" in told[2] and told[3] == "2026-12-21" and told[4] == ["2026-12-22"] and told[5] == [] and same(T.load("lab"), st) and T.load("us") == us1,
      "١٠ تُضاف بعد الإغلاق بنصف ساعةٍ مرّةً واحدة، وناقصُ الخوف يُنتظر، ومحفظةُ صقر لا تُمسّ", told)
ran = []


async def spy(market="us", **k):
    ran.append(market)
real = T.cycle, T.auction, T.after_close, T.lab_day
hand = [tried_ for tried_ in ()]
for f, a in ((T.manual_open, ("AAPL", 1, 1.0, "lab")), (T.manual_close, ("x", 1.0, "lab")), (T.close_limit, ("x", 1.0, "lab"))):
    T._LOCK = asyncio.Lock()
    try:
        go(f(*a))
        hand.append("مرّ")
    except ValueError as e:
        hand.append(str(e))
own = go(T.cycle(force=True, market="lab"))
before = T.load("lab")
T.cycle, T.auction = spy, spy
T.after_close = T.lab_day = lambda market="lab", **k: spy(market)
T._now = lambda: utc(22, 17)
go(T.beside("cycle")), go(T.beside("auction"))
quiet = list(ran)
go(T.beside("after_close"))
after, live = len(ran), T.load("lab")
live.pop("replay")
T.save(live)
ran.clear()
go(T.beside("cycle"))
T.cycle, T.auction, T.after_close, T.lab_day = real
check(quiet == [] and after == 2 and ran == ["lab"] and hand == [T.PAST_ONLY] * 3 and own == {"ran": False, "why": T.PAST_ONLY} and before["positions"] == T.load("lab")["positions"],
      "١١ ولا دورةَ لها في الجلسة ولا مزادَ ولا أمرَ بيد — ومحفظةُ تجاربٍ بلا تاريخٍ كما كانت", [quiet, after, ran, hand])
print("\nالنتيجة:", "نظيف ✔" if not fail else "عطب ✖")
sys.exit(fail)

#!/usr/bin/env python3
"""حارسُ D1098 — «مسارُ الارتداد» لصقر الأمريكيّ (المالك 2026-12-21: «أريد أن أرى المحفظةَ خضراء» و«الأهمّ أن تنجح برأس مالٍ ابتدائيٍّ 200 دولار»).

  ١ ما يعمل في صقر هو ما قِيس: قرارُ الخادم وأمرُه وتسجيلُ مزاده (‏saqr_rebound.step ثمّ settle) على سنين مصنوعةٍ تطابق القاعدةَ المقيسة
    (‏rebound_close.sim) صفقةً صفقة — يومَ الشراء ويومَ البيع والصندوقَ والحالَ والدفعاتِ والربح، بـ200$ وبـ1,000$
  ٢ القراءة: RSI(2) بحسابٍ يدويّ، و«سعرُ الشراء» المعروضُ للمالك هو الحدُّ بعينه (دونه بسنتٍ إشارةٌ وفوقه لا)
  ٣ أسهمٌ صحيحةٌ من 200$: سهمٌ على الأقلّ في الدفعة الأولى، ولا تتجاوز الكلفةُ النقد
  ٤ قرارٌ واحدٌ في اليوم قبل الإغلاق بعشر دقائق — وفي الجلسة المختصرة 12:50 — ومركزٌ واحدٌ في كلّ وقت؛ ولا مركزَ قبل أن يُعرف سعرُ المزاد
  ٥ إيقافُ المالك يمنع الشراءَ لا البيع، وأيّامُ الخسارة والأحداث لا تمنعه (القاعدةُ المقيسةُ تشملها)
  ٦ سعرٌ قديمٌ أو تاريخٌ ناقصٌ أو إغلاقُ أمس يختلف بين مصدرين ⇐ لا قرار
  ٧ أوامرُ المالك تتقدّم: مركزٌ ضبط أوامرَه لا يبيعه المسارُ ولا يزيده ويُباع بأمره — وفي مراكز المسارات كلِّها (كانت تُسجَّل ولا تُنفَّذ)
  ٨ التحويلُ مرّةٌ واحدةٌ ويُعكس: المساراتُ الأربعةُ تتوقّف وما فعّله المالكُ بعدها يبقى
  ٩ تقسيمُ أسهم الصندوق يُعرف ويُضبط به المركز، وكلفتُه كما هي
  ١٠ الأمرُ محدَّد: ما أُغلق خارج حدّه لا يُسجَّل، وبيعُ الربح لا يُنفَّذ بخسارة، وبعضُ التنفيذ يُغلق بعضَ المركز — والنقدُ والكلفةُ محفوظان إلى السنت
  ١١ ولا يُغلق مركزٌ ولا تُعاد محفظةٌ ولها أمرٌ في المزاد لم يُعرف ما نُفّذ منه — ولا يحبس أمرٌ عالقٌ المالكَ أكثرَ من يوم

وما يخصّ حسابَ IBKR (الإرسالُ والتنفيذُ والعمولةُ والبيعُ خارج صقر) له حارسُه: ‏shares_d1098.py
"""
import asyncio
import csv
import datetime as dt
import gzip
import importlib.util
import inspect
import json
import os
import random
import sys
import tempfile
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d1098_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
os.environ["DATA"] = _SB
from app.services import saqr_rebound as RB  # noqa: E402
from app.services import saqr_trader as T    # noqa: E402
from app.services import broker_ibkr as BK    # noqa: E402

NY, UTC = ZoneInfo("America/New_York"), dt.timezone.utc
fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}{' — ' + detail if detail else ''}")


sys.path.insert(0, str(ROOT / "scripts/research/saqr_paths"))
import rebound_close as RC_   # noqa: E402
RL = RC_.L
BK.configured = lambda: False                                     # بلا وسيط: يحكم الأمرَ سعرُ الإغلاق وحده


# ── سنونٌ مصنوعة: مؤشّران بأيّام صعودٍ وهبوطٍ وانهيار، وصندوقاهما ثلاثةُ أضعاف — ثلاثُ شموعٍ تكفي القراءة (15:45 · 15:50 · 15:55)
def make(seed, days=1500):
    rnd = random.Random(seed)
    d, out = dt.date(2011, 1, 3), []
    while len(out) < days:
        if d.weekday() < 5:
            out.append(d)
        d += dt.timedelta(days=1)
    vol, px, rows = 0.01, {"QQQ": 100.0, "SPY": 200.0}, {"QQQ": [], "SPY": []}
    for i, x in enumerate(out):
        drift = -0.0025 if (i // 170) % 4 == 3 else 0.0011
        vol = max(0.006, min(0.035, vol * rnd.uniform(0.9, 1.115) * (1.25 if drift < 0 and rnd.random() < 0.08 else 1)))
        z = rnd.gauss(0, 1)
        for s, k in (("QQQ", 1.2), ("SPY", 0.9)):
            r = drift + vol * k * (0.85 * z + 0.5 * rnd.gauss(0, 1))
            a = px[s] * (1 + r + vol * 0.15 * rnd.gauss(0, 1))
            b = a * (1 + vol * 0.05 * rnd.gauss(0, 1))
            px[s] = px[s] * (1 + r)
            rows[s].append((x, round(a, 4), round(b, 4), round(px[s], 4)))
    return rows


def feed(seed):
    """شموعٌ في مجلّدٍ يقرؤه البحثُ نفسُه — فالقراءةُ والقاعدةُ من ملفّه لا من نسخةٍ هنا."""
    for s, rows in make(seed).items():
        with gzip.open(os.path.join(_SB, f"{s}.csv.gz"), "wt", newline="") as f:
            w = csv.writer(f)
            w.writerow(["t", "o", "h", "l", "c", "v", "vwap"])
            for x, a, b, z in rows:
                for m in range(570, 960, 10):
                    if m not in (940, 950):
                        t = dt.datetime.combine(x, dt.time(m // 60, m % 60), NY)
                        w.writerow([int(t.timestamp()), a, a, a, a, 1, a])
                for m, v in ((945, a), (950, b), (955, z)):
                    t = dt.datetime.combine(x, dt.time(m // 60, m % 60), NY)
                    w.writerow([int(t.timestamp()), v, v, v, v, 1, v])
    return [RL.Index("QQQ", "TQQQ"), RL.Index("SPY", "UPRO")]


RL.HALF = 0.0
RL.fee = lambda sh, v, mn=.35: T.fee_of("us", "stock", sh, v / sh) if sh > 0 else 0.0


def at(day, hh, mm, ss=0):
    return dt.datetime.combine(day if isinstance(day, dt.date) else dt.date.fromisoformat(day), dt.time(hh, mm, ss), NY)


def run(coro, now):
    T._now = lambda: now
    try:
        return asyncio.run(coro)
    finally:
        T._now = _now0


def replay(U, cash):
    """الأيّامُ نفسُها على خطوة الخادم ثمّ مزاده: قراءةٌ وهميّةٌ بأسعار البحث، ودفترُ صقر الحقيقيّ. الصندوقُ يبدأ كلَّ مركزٍ بسعره الثابت ثمّ يتحرّك بحركته (كما في البحث)."""
    st = T.fresh(cash, True, "us")
    st["settings"] = {"dip": True, "guard": False}   # ‏D1261: المسارُ بقاعدته وحدها — وإدارةُ المخاطر عليه في guard_d1261
    held, box, extra = {}, {}, {"double": 0, "two": 0}

    async def fake_read(now):
        return box["d"], ""

    async def fake_close(q, now):
        return box["c"][q["fund"]]
    RB.read, RB.close_px = fake_read, fake_close
    for i in range(RL.N + 5, len(U[0].d)):
        day, p0, p1 = U[0].d[i], {}, {}
        for K in U:                                              # سعرُ الصندوق عند القرار وفي المزاد: من إغلاق أمس بحركته، وغيرُ المملوك يبدأ من سعره
            base = held.get(K.sym)
            p0[K.sym] = base * K.f0[i] if base else RL.PRICE[K.sym]
            p1[K.sym] = base * K.f2[i] if base else RL.PRICE[K.sym] * K.f2[i] / K.f0[i]
        box["d"] = {K.sym: {"dates": U[0].d[:i], "closes": K.c[:i].tolist(), "px": float(K.p[i]), "seen": float(K.p[i]), "fund": dict(RB.PAIRS)[K.sym],
                            "bid": p0[K.sym], "ask": p0[K.sym], "last": p0[K.sym], "fund_prev": None} for K in U}
        box["c"] = {dict(RB.PAIRS)[k]: v for k, v in p1.items()}
        clock = (at(day, 9, 30), at(day, 16, 0))
        legs = lambda: (len(st["closed"]), sum(len(p.get("legs") or []) for p in st["positions"] + st["closed"]))  # noqa: E731
        n0, asked = legs(), []
        for hh, mm in ((12, 0), (15, 50), (15, 51), (15, 55)):
            now = at(day, hh, mm).astimezone(UTC)
            run(RB.step(st, now, clock, []), now)
            asked.append(json.dumps(st.get("dip_q"), sort_keys=True))
        extra["double"] += asked[0] != "null" or not (asked[1] == asked[2] == asked[3]) or legs() != n0
        now = at(day, 16, 1).astimezone(UTC)
        run(RB.settle(st, now), now)
        extra["double"] += st.get("dip_q") is not None or run(RB.settle(st, now), now) is not None
        extra["two"] = max(extra["two"], len(st["positions"]))
        pos = RB.pos_of(st)
        held = {pos["idx"]: p1[pos["idx"]]} if pos else {}
    return st, extra


_now0 = T._now
seen = {"calm": 0, "panic": 0, "add": 0, "loss": 0}
for seed, cash in ((7, 200.0), (7, 1000.0), (21, 1000.0), (33, 200.0)):
    U = feed(seed)
    E, tr, ds = RC_.sim(cash, U, "2000", "2099")
    st, extra = replay(U, cash)
    day = lambda iso: dt.datetime.fromisoformat(iso).astimezone(NY).date().isoformat()  # noqa: E731
    mine = [(day(c["opened"]), day(c["closed"]), c["idx"], c["mode"], c["n"], c["pl"]) for c in reversed(st["closed"])]
    ref = [(a, b, s, m, n, pl) for a, b, s, m, pl, cost, age, n in tr]
    bad = next((k for k, (x, y) in enumerate(zip(mine, ref)) if x[:5] != y[:5] or abs(x[5] - y[5]) > 0.05), None)
    eq = T.equity(st)
    for r in ref:
        seen[r[3]] += 1
        seen["add"] += r[4] > 1
        seen["loss"] += r[5] < 0
    check(len(mine) == len(ref) and len(ref) >= 15 and bad is None and extra == {"double": 0, "two": 1},
          f"١ البذرة {seed} بـ{cash:,.0f}$: {len(ref)} صفقةً تطابق القاعدةَ المقيسة يوماً بيوم، وأمرٌ واحدٌ في اليوم ومركزٌ واحد",
          f"الخادم {len(mine)} · البحث {len(ref)} · أوّلُ اختلاف {None if bad is None else (mine[bad], ref[bad])} · {extra} · القيمة {eq:,.2f} / {E[-1]:,.2f}")
check(all(v >= 5 for v in seen.values()), "١ب العيّنةُ تمرّ بالحالين وبالدفعات وبالخروج الخاسر — فالمطابقةُ اختبرت القاعدةَ كلَّها", str(seen))

# ٢ القراءةُ والحدّ
cl = [10.0] * 28 + [11.0, 10.5, 12.0]
g = l_ = 0.0
for a, b in zip(cl, cl[1:]):
    g, l_ = (g + max(b - a, 0)) / 2, (l_ + max(a - b, 0)) / 2
check(abs(RB.rsi2(cl) - (100 - 100 / (1 + g / l_))) < 1e-9 and RB.rsi2([1.0] * 40) == 100.0 and RB.rsi2(cl[:20]) is None,
      "٢ RSI(2) بتنعيم وايلدر كما يُحسب باليد", f"{RB.rsi2(cl):.2f}")
rnd, off = random.Random(5), 0
for _ in range(400):
    c, v = [100.0], rnd.uniform(0.004, 0.03)
    for _ in range(260):
        c.append(c[-1] * (1 + rnd.gauss(rnd.choice((-0.002, 0.0008)), v)))
    b = RB.buy_line(c)
    off += not (RB.open_mode(RB.read_at(c, b - 0.01)) and not RB.open_mode(RB.read_at(c, b + 0.01)))
check(off == 0, "٢ب «سعرُ الشراء» المعروضُ هو الحدُّ بعينه: دونه بسنتٍ إشارةٌ وفوقه لا إشارة (400 تاريخٍ مصنوع)", f"خالف {off}")

# ٣ أسهمٌ صحيحةٌ من 200$
q1 = [RB.leg_qty(0, 200, 0, 200, 54.19), RB.half_qty(200, 54.19), RB.leg_qty(0, 200, 0, 200, 123.1), RB.half_qty(200, 123.1), RB.leg_qty(0, 40, 0, 40, 54.19), RB.half_qty(40, 54.19)]
q2 = [RB.leg_qty(n, 200, s_, 200 - s_, 54.19) for n, s_ in ((1, 54.19), (2, 54.19), (3, 108.38))]
over = sum(1 for cash in range(60, 3000, 7) for px in (31.3, 54.19, 123.1, 260.0) for q in (RB.shares(cash, px),) if q and q * round(px * RB.CAP, 2) + T.fee_of("us", "stock", q, px * RB.CAP) > cash + 0.15)
check(q1 == [1, 2, 1, 1, 0, 0] and q2 == [0, 1, 1] and over == 0, "٣ أسهمٌ صحيحةٌ من 200$: سهمٌ أوّلاً ثمّ إلى ثلاثةٍ في الصاعد، وسهمان من TQQQ في الهابط، وما لا يكفي سهماً لا يُشترى، ولا كلفةَ فوق النقد ولو أُغلق عند حدّ الأمر",
      f"{q1} · {q2} · فوق النقد {over}")


# ── حالاتٌ محدَّدةٌ على قراءةٍ مصنوعة
def world(qqq, spy, qpx, spx, fund=54.19, fund2=123.1):
    ds, d = [], dt.date(2026, 12, 21)
    while len(ds) < len(qqq):
        if d.weekday() < 5:
            ds.append(d.isoformat())
        d -= dt.timedelta(days=1)
    ds = ds[::-1]
    return {"QQQ": {"dates": ds, "closes": qqq, "px": qpx, "seen": qpx, "fund": "TQQQ", "bid": fund, "ask": fund, "last": fund, "fund_prev": None},
            "SPY": {"dates": ds, "closes": spy, "px": spx, "seen": spx, "fund": "UPRO", "bid": fund2, "ask": fund2, "last": fund2, "fund_prev": None}}


UPT = [100 + i * 0.5 for i in range(260)]                         # صاعدٌ هادئ
DIP = UPT[:-2] + [UPT[-3] - 2, UPT[-3] - 4]                       # يومان هابطان فوق المتوسّط
FALL = [300 - i * 0.5 for i in range(260)]                        # هابطٌ دون متوسّطه


def go(st, d, hh=15, mm=50, day=dt.date(2026, 12, 22), close=16, gates=(), end=True, px=None):
    """خطوةٌ في وقتها، ثمّ (‏end) تسجيلُ المزاد بعد الإغلاق بدقيقة بسعر ‏px — أو بسعر القرار نفسِه."""
    async def rd(now):
        return (d, "") if isinstance(d, dict) else (None, d)

    async def cl(q, now):
        return px if px is not None else next(v["last"] for v in d.values() if v["fund"] == q["fund"])
    RB.read, RB.close_px = rd, cl
    now = at(day, hh, mm).astimezone(UTC)
    run(RB.step(st, now, (at(day, 9, 30), at(day, close, 0)), list(gates)), now)
    now = at(day, close, 1).astimezone(UTC)
    return run(RB.settle(st, now), now) if end else st.get("dip_q")


def later(d, idx=0.0, k=1.0, day="2026-12-22"):
    """اليومُ التالي: قراءةُ أمس إغلاقٌ، والمؤشّرُ يتحرّك ‏idx نقطةً والصندوقُ ×k."""
    return {i: {**v, "dates": v["dates"] + [day], "closes": v["closes"] + [v["px"]], "px": v["px"] + idx, "seen": v["px"] + idx, "bid": v["bid"] * k, "ask": v["ask"] * k, "last": v["last"] * k} for i, v in d.items()}


def fresh(cash=1000.0, **kw):
    st = T.fresh(cash, True, "us")
    st["settings"] = {"dip": True, "guard": False, **kw}
    return st


D22, D23 = dt.date(2026, 12, 22), dt.date(2026, 12, 23)

# ٤ الوقتُ والجلسةُ المختصرة
W = world(DIP, UPT, DIP[-1] - 1, UPT[-1] + 1)
st = fresh()
q0 = go(st, W, 15, 45, end=False)
why = st["dip_meta"].get("why") or ""
clock = (at(D22, 9, 30), at(D22, 16, 0))
due = [RB.due(st, at(D22, *hm), clock) for hm in ((15, 45), (15, 49, 59), (15, 50), (15, 54), (15, 55))]
q1 = go(st, W, 15, 50, end=False)
none_yet, eq0 = not st["positions"] and st["cash"] == 1000.0, dict(q1 or {})
due2 = [RB.due(st, at(D22, *hm), clock) for hm in ((15, 51), (16, 0, 30), (16, 1))]
r2 = go(st, W, 15, 51, px=53.0)
due3 = RB.due(st, at(D22, 16, 2), clock)
half = fresh()
h1 = go(half, W, 12, 45, close=13, end=False)
h2 = go(half, W, 12, 50, close=13)
sch = (ROOT / "backend/app/scheduler/scheduler.py").read_text(encoding="utf-8")
job = 'job_saqr_auction, CronTrigger(day_of_week=US_TRADING_DAYS, hour="12,13,15,16", minute="*", timezone="America/New_York")' in sch
check(q0 is None and "ينتظر هبوطاً" in why and due == [False, False, True, True, False] and q1 and q1["side"] == "BUY" and q1["lmt"] == round(54.19 * 1.05, 2) and none_yet and due2 == [False, False, True]
      and r2 and r2["symbol"] == "TQQQ" and r2["mode"] == "calm" and r2["entry_px"] == 53.0 and r2["opened"] == at(D22, 16, 0).isoformat() and not due3 and job
      and h1 is None and h2 and h2["opened"] == at(D22, 13, 0).isoformat() and half["dip_meta"]["next_at"] == "20:50" and st["dip_meta"]["next_at"] == "23:50",
      "٤ القرارُ بين 15:50 و15:54 نيويورك (23:50 الرياض) والأمرُ بحدّ 5٪، والمركزُ بسعر الإغلاق ووقتِه بعد دقيقةٍ منه — وفي الجلسة المختصرة 12:50 (20:50)",
      f"{why} · {due} · {due2} · {st['dip_meta'].get('next_at')} · {half['dip_meta'].get('next_at')} · {st['dip_meta'].get('why')}")

# ٥ البوّابات
off_ = fresh()
go(off_, W, gates=["صقرٌ موقوفٌ بأمر المالك."])
FALLD = world(FALL, FALL, FALL[-1] - 12, FALL[-1] + 6)
sell_st = fresh()
go(sell_st, FALLD)
p = RB.pos_of(sell_st)
pq = p and p["qty"]
go(sell_st, later(FALLD, 4, 1.05), day=D23, gates=["صقرٌ موقوفٌ بأمر المالك."])
stp = inspect.getsource(T._dip_step)
g_off = T.gates({**fresh(), "on": False}, at(D22, 15, 50), clock, [])
check(not off_["positions"] and not off_.get("dip_q") and "موقوف" in off_["dip_meta"]["why"] and p and p["mode"] == "panic" and pq == round(0.5 * 1000 / (54.19 * 1.002)) and not sell_st["positions"]
      and sell_st["closed"][0]["reason"] == "rebound" and "x.startswith(RB.HARD_GATES)" in stp and g_off[0].startswith(RB.HARD_GATES) and T.gates(fresh(), at(D22, 8, 0), clock, [])[0].startswith(RB.HARD_GATES)
      and not any(x.startswith(RB.HARD_GATES) for x in T.gates(fresh(), at(D22, 15, 50), clock, [])),
      "٥ إيقافُ المالك يمنع الشراءَ لا البيع — وبوّاباتُ الأحداث والخسارة وآخرِ الجلسة لا تمنع هذا المسار", f"{off_['dip_meta'].get('why')} · {pq} · {sell_st['closed'][0]['reason_ar'] if sell_st['closed'] else None}")

# ٥ب الهابط: عشرُ جلساتٍ بأيّ نتيجة، ولا بيعَ بخسارةٍ قبلها
st = fresh()
go(st, FALLD)
cur, day, prev, sold = FALLD, D22, D22, None
for k in range(1, 12):
    prev, day = day, day + dt.timedelta(days=1)
    while day.weekday() > 4:
        day += dt.timedelta(days=1)
    cur = later(cur, -0.4, 0.99, prev.isoformat())
    go(st, cur, day=day)
    if not st["positions"]:
        sold = k
        break
check(sold == 10 and st["closed"][0]["reason"] == "hold" and st["closed"][0]["pl"] < 0, "٥ب السوقُ الهابط: يحتفظ بالخاسر حتى الجلسة العاشرة ثمّ يبيع بأيّ نتيجة", f"بِيع في الجلسة {sold}")

# ٦ سلامةُ القراءة — ‏read() نفسُها بمصدرَين وهميّين
import app.services.live_quote as LQ          # noqa: E402
import app.services.market_data as MD         # noqa: E402
from app.services.market_session import _us_day  # noqa: E402
spec2 = importlib.util.spec_from_file_location("rb_clean", ROOT / "backend/app/services/saqr_rebound.py")
RC = importlib.util.module_from_spec(spec2)
spec2.loader.exec_module(RC)
NOW = dt.datetime(2026, 12, 22, 20, 50, tzinfo=UTC)
days, d = [], dt.date(2026, 12, 21)
while len(days) < 300:
    if _us_day(d):
        days.append(d.isoformat())
    d -= dt.timedelta(days=1)
days = days[::-1]


def sources(drop=None, prev=250.0, age=30, fage=30, bid=54.18, ask=54.20):
    bars = [{"date": x, "close": 100 + i * 0.5 + 0.5} for i, x in enumerate(days) if x != drop]
    bars[-1]["close"] = 250.0

    async def gb(sym, tf):
        return bars

    async def yq(syms):
        ts = NOW.timestamp()
        q = {s: {"regularMarketPrice": 251.0, "regularMarketTime": ts - age, "regularMarketPreviousClose": prev} for s in ("QQQ", "SPY")}
        q.update({s: {"regularMarketPrice": 54.19, "regularMarketTime": ts - fage, "bid": bid, "ask": ask, "regularMarketPreviousClose": 54.0} for s in ("TQQQ", "UPRO")})
        return q
    MD.market_service.get_bars, LQ.yahoo_quotes = gb, yq
    return asyncio.run(RC.read(NOW))


ok_, _e = sources()
nohole, e1 = sources(drop=days[-3])
late, _ = sources(drop=days[-1])                                  # إغلاقُ أمس لم يصل بعدُ في التاريخ — من السعر الحيّ
diff, e2 = sources(prev=245.0)
old, _ = sources(age=400)
fold, _ = sources(fage=400)
wide, _ = sources(bid=50.0, ask=58.0)
check(ok_ and ok_["QQQ"]["px"] == 251.0 and ok_["QQQ"]["bid"] == 54.18 and nohole is None and "ناقص" in e1 and late and late["QQQ"]["closes"][-1] == 250.0 and diff is None and "يختلف" in e2
      and old["QQQ"]["px"] is None and fold["QQQ"]["ask"] is None and wide["QQQ"]["ask"] == 54.20,
      "٦ لا قرارَ على تاريخٍ ينقصه يومٌ أو إغلاقُ أمس يختلف 1٪ أو سعرٍ أقدمَ من دقيقتين ونصف — وطلبٌ وعرضٌ شاذّان لا يُشترى بهما", f"{e1} · {e2}")
stw = fresh()
nopx = {k: {**v, "px": None} for k, v in W.items()}
w1 = go(stw, nopx, 15, 50, end=False)
w2 = go(stw, W, 15, 53)
half_px = {**W, "SPY": {**W["SPY"], "px": None}}
sth = fresh()
w3 = go(sth, half_px, 15, 53, end=False)
w4 = go(sth, half_px, 15, 54)
check(w1 is None and w2 and w3 is None and w4 and w4["symbol"] == "TQQQ", "٦ب سعرٌ لم يصل عند 15:50 يُنتظر كلَّ دقيقةٍ إلى 15:54، ثمّ يُقرَّر بما وصل — ولا يضيع اليوم")

# ٦ج سعرُ المزاد من مصدره: ما بعد الإغلاق لا ما قبله، وفي يومٍ لاحقٍ من التاريخ اليوميّ
qz = {"fund": "TQQQ", "date": "2026-12-22", "close": at(D22, 16, 0).isoformat()}


def quote_at(ts):
    async def yq(syms):
        return {"TQQQ": {"regularMarketPrice": 53.21, "regularMarketTime": ts}}

    async def gb(sym, tf):
        return [{"date": "2026-12-21", "close": 54.0}, {"date": "2026-12-22", "close": 53.25}, {"date": "2026-12-23", "close": 55.0}]
    LQ.yahoo_quotes, MD.market_service.get_bars = yq, gb


end = at(D22, 16, 0).timestamp()
quote_at(end - 20)
z1 = asyncio.run(RC.close_px(qz, at(D22, 16, 1)))
quote_at(end)
z2 = asyncio.run(RC.close_px(qz, at(D22, 16, 1)))
quote_at(end - 20)
z3 = asyncio.run(RC.close_px(qz, at(D22, 16, 6)))
z4 = asyncio.run(RC.close_px(qz, at(D23, 9, 31)))
check((z1, z2, z3, z4) == (None, 53.21, 53.21, 53.25), "٦ج سعرُ المزاد: يُنتظر حتى يصل سعرُ الإغلاق نفسُه، وفي اليوم التالي من التاريخ اليوميّ", f"{z1} · {z2} · {z3} · {z4}")

# ٧ أوامرُ المالك
own = fresh()
go(own, W)
p = RB.pos_of(own)
p.update(owner=True, stop=40.0, take_x=1.1, tp_px=round(p["entry_px"] * 1.1, 2))
n0 = len(p["legs"])
go(own, later(W, -1, 0.97), day=D23)
kept = bool(own["positions"]) and len(p["legs"]) == n0 and own["dip_meta"]["do"] == "owner"


async def qp(pp, box={}):                                         # noqa: B006
    return box["bid"], box["bid"] + 0.02, box["bid"], 0 if pp.get("fwd") else 999
T.quote_position = qp


def review(st_, bid, when=None):
    qp.__defaults__[0]["bid"] = bid
    asyncio.run(T._review(st_, when or dt.datetime(2026, 12, 23, 16, 0, tzinfo=UTC), None))


review(own, 56.0)
mid = bool(own["positions"])
review(own, 60.0)
flow = fresh()
k = {"contract": "QQQ261223P00600000", "symbol": "QQQ", "type": "put", "strike": 600.0, "expiry": "2026-12-23", "ask": 1.0, "bid": 0.98, "price": 610.0, "dte": 0, "stop": 0.0, "take_x": 4.0}
fp = T.buy(flow, k, 1, ["حارس"], src="fwd")
fp.update(auto=True, fwd=True, managed=True, close_px=1.5)
review(flow, 1.4)
f1 = bool(flow["positions"])
review(flow, 1.55)
f2 = flow["closed"][0]["reason"] if flow["closed"] else None
fl2 = fresh()
fp2 = T.buy(fl2, k, 1, ["حارس"], src="fwd")
fp2.update(auto=True, fwd=True, managed=True, owner=True, stop=0.5, take_x=2.0, tp_pct=100)
review(fl2, 0.45)
fl3 = fresh()
fp3 = T.buy(fl3, k, 1, ["حارس"], src="fwd")
fp3.update(auto=True, fwd=True, managed=True)
review(fl3, 0.45)
check(kept and mid and not own["positions"] and own["closed"][0]["reason"] == "tp" and f1 and f2 == "lmt" and fl2["closed"] and fl2["closed"][0]["reason"] == "sl" and fl3["positions"],
      "٧ أوامرُ المالك على مركز مسارٍ تُنفَّذ وتتقدّم (جنيُه · وقفُه · سعرُ إغلاقه) — والمسارُ لا يبيع ما ضبطه ولا يزيده، وما لم يضبطه يبقى بقاعدته",
      f"{own['closed'][0]['reason_ar'] if own['closed'] else None} · {f2} · {fl2['closed'][0]['reason'] if fl2['closed'] else None}")

# ٨ التحويلُ مرّةٌ واحدة
pth = T._path("us")
os.makedirs(os.path.dirname(pth), exist_ok=True)
old_ = T.fresh(1000.0, True, "us")
old_.pop("_d1098")
old_["settings"] = {"fwd": True, "trend": True, "vol": True, "auto": False, "per_trade": 200}
with open(pth, "w", encoding="utf-8") as f:
    json.dump(old_, f)
a = T.load("us")
T.save(a)
msgs = sum("بدأ مسارُ الارتداد" in x["text"] for x in a["log"])
T.apply_settings(a, {"fwd": True})
T.save(a)
b = T.load("us")
c_ = T.cfg(b)
check(T.cfg(a)["dip"] and a["settings"]["trend"] is False and a["settings"]["vol"] is False and a["settings"]["gap"] is False and a["settings"]["per_trade"] == 200 and msgs == 1
      and c_["fwd"] is True and c_["dip"] is True and sum("بدأ مسارُ الارتداد" in x["text"] for x in b["log"]) == 1 and b["cash"] == 1000.0,
      "٨ المساراتُ الأربعةُ تتوقّف مرّةً واحدةً بسطرٍ في السجلّ ويعمل مسارُ الارتداد — وما يفعّله المالكُ بعدها يبقى، ونقدُه وإعداداتُه الأخرى كما هي")
T.apply_settings(b, {"dip": False})
check(T.cfg(b)["dip"] is False and T.path_caps(b)["dip"] == {"full": 200.0, "mode": "scale"}, "٨ب زرُّ المسار بيد المالك، وأفضلُ بدايةٍ له 200$")

# ٩ التقسيم
sp = fresh()
go(sp, W)
p = RB.pos_of(sp)
q0, e0, c0 = p["qty"], p["entry_px"], p["cost"]
nxt = {k: {**v, "bid": 27.2, "ask": 27.2, "last": 27.2, "fund_prev": 27.3} for k, v in later(W).items()}
go(sp, nxt, 10, 0, day=D23, end=False)
q1_, e1_ = p["qty"], p["entry_px"]
go(sp, nxt, 10, 5, day=D23, end=False)
check(q1_ == 2 * q0 and abs(e1_ - e0 / 2) < 1e-3 and p["cost"] == c0 and p["qty"] == q1_ and RB.split_of(54.0, 53.0) is None and RB.split_of(54.0, 36.0) is None and RB.split_of(90.0, 30.1) == 3.0,
      "٩ تقسيمُ الصندوق 2 مقابل 1: أسهمُ المركز تتضاعف وسعرُه ينتصف وكلفتُه كما هي — مرّةً واحدة، وهبوطٌ حادٌّ ليس تقسيماً", f"{q0:g}→{q1_:g} · {e0:.2f}→{e1_:.2f}")

# ١٠ حدودُ الأمر
hi = fresh()
go(hi, W, px=57.5)                                                # أُغلق فوق سعر القرار بـ6٪
m_hi = hi["dip_meta"]["why"]
ad = fresh()
go(ad, W)
p = RB.pos_of(ad)
d2 = later(W, -1, 0.97)
snap = (p["n"], p["last"], p["qty"], ad["cash"])
go(ad, d2, day=D23, px=round(54.19 * 0.97 * 1.06, 2))             # دفعةٌ ثانيةٌ أُغلق فوق حدّها: كأنّها لم تكن
same = snap == (p["n"], p["last"], p["qty"], ad["cash"])
ad2 = fresh()
go(ad2, W)
go(ad2, d2, day=D23)
p2 = RB.pos_of(ad2)
eq2 = abs(1000.0 - ad2["cash"] - p2["cost"]) < 0.005 and p2["n"] == 2 and p2["last"] == d2["QQQ"]["px"] and len(p2["legs"]) == 2 and p2["legs"][1]["qty"] == p2["qty"] - p2["legs"][0]["qty"]
gn = fresh()
go(gn, FALLD)
p3 = RB.pos_of(gn)
ev = RB.even(p3["qty"], p3["cost"], lambda c: T.fee_of("us", "stock", p3["qty"], c))
go(gn, later(FALLD, 1, 1.0), day=D23, px=round(ev - 0.01, 2))     # دون أدنى سعرٍ رابحٍ بسنت: لا بيع
kept_ = bool(gn["positions"])
m_gn = gn["dip_meta"]["why"]
go(gn, later(later(FALLD, 1), 1, day="2026-12-23"), day=dt.date(2026, 12, 24), close=13, hh=12, px=ev)
won = gn["closed"][0]["pl"] if gn["closed"] else None
bad_even = 0
for _ in range(3000):
    n_, cost_ = rnd.randint(1, 300), rnd.uniform(20, 260)
    c_ = round(n_ * cost_ + rnd.uniform(0.3, 3), 2)
    f_ = lambda c, n_=n_: T.fee_of("us", "stock", n_, c)  # noqa: E731
    e_ = RB.even(n_, c_, f_)
    pl = lambda x, n_=n_, c_=c_, f_=f_: round(n_ * x - f_(x), 2) - c_  # noqa: E731
    bad_even += not (pl(e_) > 0.004 and pl(round(e_ - 0.01, 2)) < 0.006)
check(not hi["positions"] and hi["cash"] == 1000.0 and "فوق الحدّ" in m_hi and same and eq2 and kept_ and "دون الحدّ" in m_gn and won is not None and 0 < won < 0.01 * p3["qty"] + 0.011 and bad_even == 0,
      "١٠ ما أُغلق خارج حدّه لا يُسجَّل ولا يُغيّر المركز، وبيعُ الربح لا يُنفَّذ إلا رابحاً ولو بسنت، والدفعةُ تزيد الكلفةَ بما نقص من النقد", f"{m_hi} · {m_gn} · أوّلُ ربحٍ {won} · خالف {bad_even}")
pt = fresh()
go(pt, FALLD)
p = RB.pos_of(pt)
tot = (p["qty"], p["cost"], p["fee_in"], pt["cash"])
part = RB.part_of(pt, p, 4)
c = T.sell(pt, part["id"], 60.0, "rebound", "حارس", fee=0.35, at=at(D23, 16, 0).isoformat())
check(p["qty"] + c["qty"] == tot[0] and abs(p["cost"] + c["cost"] - tot[1]) < 0.005 and abs(p["fee_in"] + c["fee_in"] - tot[2]) < 0.005 and abs(pt["cash"] - tot[3] - 4 * 60 + 0.35) < 0.005
      and len(pt["positions"]) == 1 and pt["positions"][0] is p and c["closed"] == at(D23, 16, 0).isoformat() and RB.part_of(pt, p, int(p["qty"])) is p,
      "١٠ب بعضُ التنفيذ يُغلق بعضَ المركز بنصيبه من الكلفة، والباقي قائمٌ بما بقي — إلى السنت", f"{tot[0]:g} = {c['qty']:g} + {p['qty']:g}")

# ١١ أمرٌ في المزاد
lk = fresh()
go(lk, FALLD)
go(lk, later(FALLD, 1, 1.0), day=D23, end=False)
pid, T.save, T.load = RB.pos_of(lk)["id"], lambda st_: None, lambda market="us": lk
said = []
for f in (lambda: T.manual_close(pid, 55.0), lambda: T.close_limit(pid, 55.0), lambda: T.set_capital(500.0)):
    try:
        run(f(), at(D23, 15, 52).astimezone(UTC))
        said.append(None)
    except ValueError as e:
        said.append(str(e))
lk["positions"][0].update(owner=True, stop=50.0, close_px=52.0)
T._now = lambda: at(D23, 15, 55).astimezone(UTC)
review(lk, 53.0)
T._now = _now0
still = bool(lk["positions"])
free = not RB.in_auction(lk, at(dt.date(2026, 12, 24), 16, 1), pid) and RB.in_auction(lk, at(D23, 15, 55), pid) and not RB.in_auction(lk, at(D23, 15, 55), "x")
check(all(x and "مزاد الإغلاق" in x for x in said) and still and free, "١١ مركزٌ له أمرٌ في المزاد لا يُغلق ولا تُعاد محفظتُه حتى يُعرف ما نُفّذ — ولا يُحبس أكثرَ من يوم", str(said[0]))

# ١٢ ‏D1104: مستوياتُ الجلسة القادمة للعرض وحده — من إغلاقاتٍ كاملة، وهي نقطةُ الشراء التي يقرّر بها غداً
from app.services import live_quote as LQ_                       # noqa: E402
from app.services import market_data as MD_                      # noqa: E402
days_, d_ = [], dt.date(2026, 12, 22)
while len(days_) < 330:
    if RB.around(dt.datetime.combine(d_, dt.time(20), NY))[0] == d_:
        days_.append(d_.isoformat())
    d_ -= dt.timedelta(days=1)
rnd_, CL_ = random.Random(3), {}
for sym_, x0 in (("QQQ", 600.0), ("SPY", 700.0)):
    v_ = [x0]
    while len(v_) < 330:
        v_.append(round(v_[-1] * (1 + rnd_.gauss(0.0006, 0.009)), 2))
    CL_[sym_] = v_
SKIP_, LAST_ = set(), {}


async def bars_(sym_, tf="1d", *a, **k):
    return [{"date": x, "close": c} for x, c in zip(days_[::-1], CL_[sym_]) if x not in SKIP_]


async def quotes_(syms, *a, **k):
    return LAST_
MD_.market_service.get_bars, LQ_.yahoo_quotes = bars_, quotes_
END_ = at("2026-12-22", 16, 0)


def last_(t):
    LAST_.clear()
    LAST_.update({"QQQ": {"regularMarketPrice": CL_["QQQ"][-1], "regularMarketTime": t.timestamp()}, "SPY": {"regularMarketPrice": CL_["SPY"][-1], "regularMarketTime": t.timestamp()},
                  "TQQQ": {"regularMarketPrice": 5.1}, "UPRO": {"regularMarketPrice": 11.4}})


def lev(when):
    return run(RB.levels(when.astimezone(UTC)), when.astimezone(UTC))


ar = [RB.around(at(*x)) for x in (("2026-12-22", 9, 30), ("2026-12-22", 16, 2), ("2026-12-22", 16, 3), ("2026-12-23", 9, 0), ("2026-12-24", 13, 4), ("2026-12-26", 12, 0))]
check(ar[0] is None and ar[1] is None and [(x[0].isoformat(), x[2].isoformat(), x[3].hour) for x in ar[2:]] == [("2026-12-22", "2026-12-23", 16), ("2026-12-22", "2026-12-23", 16), ("2026-12-24", "2026-12-28", 16), ("2026-12-24", "2026-12-28", 16)],
      "١٢ بين الإغلاق والافتتاح وحدَه، ويومُ 24 القصيرُ جلستُه القادمة 28 بعد العطلة", str([x and x[2].isoformat() for x in ar]))
last_(END_)
L1 = lev(at("2026-12-22", 16, 5))
want = {i: round(RB.buy_line(CL_[i]), 2) for i in ("QQQ", "SPY")}
last_(at("2026-12-22", 15, 59, 30))
early_ = lev(at("2026-12-22", 16, 5))
last_(END_)
SKIP_.add("2026-12-18")
gap_ = lev(at("2026-12-22", 16, 5))
SKIP_.clear()
SKIP_.add("2026-12-22")
live_ = lev(at("2026-12-22", 16, 5))
SKIP_.clear()
check(L1 and L1["from"] == "2026-12-22" and L1["date"] == "2026-12-23" and L1["at"] == "23:50" and {i: x["buy_at"] for i, x in L1["idx"].items()} == want and early_ is None and gap_ is None and live_ and {i: x["buy_at"] for i, x in live_["idx"].items()} == want,
      "١٢ب وهي حدُّ الغد بعينه من الإغلاقات كلِّها؛ وبلا إغلاقٍ مكتملٍ أو بيومٍ ناقصٍ لا مستوى", str(want))
due_ = {"market": "us", "settings": {"dip": True}, "positions": [], "dip_meta": {"date": "2026-12-22"}}
n1 = RB.levels_due(due_, at("2026-12-22", 16, 5))
due_["dip_meta"]["next"] = L1
check(n1 and not RB.levels_due(due_, at("2026-12-22", 18, 0)) and not RB.levels_due(due_, at("2026-12-23", 11, 0)) and RB.levels_due(due_, at("2026-12-23", 16, 5)) and not RB.levels_due({**due_, "settings": {"dip": False}, "dip_meta": {}}, at("2026-12-22", 16, 5)),
      "١٢ج تُحسب مرّةً بعد كلّ إغلاق، ولا تُحسب والمسارُ موقوفٌ بلا مركز")
sys.exit(fail)

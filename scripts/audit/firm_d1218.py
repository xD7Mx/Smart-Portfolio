#!/usr/bin/env python3
"""حارسُ D1218 — عقدُ الشركات بعد تراجعٍ في سوقٍ صاعد (المالك 2026-12-29: «انفيديا توجد لها عقود، و تسلا، ميتا… يختار العقد الصحيح
والمدة الصحيحة … فيلزم الخروج قبل انتهاء تاريخ العقد»).

شموعٌ وسلاسلُ مصنوعةٌ تُسأل بها دوالُّ الخادم وملفُّ القياس معاً، وحسابٌ وهميٌّ أمامه حدودُ البوّابة الحقيقيّة:

  ١ قوّةُ السوق هي نفسُها في القياس والخادم، والشموعُ الناقصةُ أو المتأخرة لا يُقرَّر عليها
  ٢ صفاتُ الشركة وترتيبُها كما قيست
  ٣ الأجلُ أوّلُ جمعةٍ بعد يومين (والخميسُ متى كانت عطلة)، والبيعُ في الجلسة الثالثة أو آخر جلسةٍ في عمره
  ٤ العقدُ دون السعر بحركة يوم، بفارقٍ لا يزيد على 3٪ وثمنٍ يكفيه الرصيد، ولا نتائجَ في عمره ولا ما يُجهل موعدُها
  ٥ صفقةٌ واحدة: أمرُ ‎+10٪ وبيعٌ مؤجَّلٌ إلى جلسته الأخيرة، وما أُسقط يُباع، ولا ثانيةَ وهي مفتوحة
  ٦ لا شراء: فوق 30، أو دون متوسّط 200 يوم، أو نصفُ جلسة، أو أوقفه المالك، أو الأساسيّ — والمعلَّقُ يُلغى
  ٧ محفظةُ صقر بالقرار نفسِه وتبيع عند الهدف وفي الجلسة نفسِها
  ٨ موصولٌ بوظيفته وشاشته وسجلِّه في البوّابة
  ٩ ‏D1220: وخطّتُه الثانيةُ بهدف ‎+50٪ (المالك 2026-12-29: «شغّل هدف 50%»): العقدُ عند السعر من القراءة نفسِها، بدفترٍ وحدَه، على التجريبيّ وحدَه وبكلمته،
    ولا يجتمع لهما على عقدٍ واحدٍ أمرُ شراءٍ وأمرُ بيع — فترفضه IBKR (الرمز 201)

    python3 scripts/audit/firm_d1218.py
"""
import asyncio
import copy
import datetime as dt
import importlib.util
import json
import math
import os
import random
import re
import sys
import tempfile
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d1218_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
from app.core.config import settings                # noqa: E402
from app.services import broker_firm as FM          # noqa: E402
from app.services import broker_firm50 as F5        # noqa: E402
from app.services import broker_ibkr as BK          # noqa: E402
from app.services import broker_mirror as BM        # noqa: E402
from app.services import broker_plans as PL         # noqa: E402
from app.services import market_data as MD          # noqa: E402
from app.services import options_chain as OC        # noqa: E402
from app.services import plan_gate as PG            # noqa: E402
from app.services import saqr_plans as SP           # noqa: E402
from app.services import saqr_rebound as RB         # noqa: E402
from app.services import saqr_trader as T           # noqa: E402
from app.services import saqr_universe as SU        # noqa: E402

src = lambda p: (ROOT / p).read_text(encoding="utf-8")                # noqa: E731
NY, UTC, RYD = ZoneInfo("America/New_York"), dt.timezone.utc, ZoneInfo("Asia/Riyadh")
settings.IBKR_BRIDGE_TOKEN = "t0k"
BM.LOOK_S = 0
_f = src("scripts/audit/flow_put_d1156.py")
spec = importlib.util.spec_from_file_location("sp_bridge", ROOT / "docker/ibgw/bridge.py")
BR = importlib.util.module_from_spec(spec)
spec.loader.exec_module(BR)
fail = 0
exec(_f[_f.index("def check(ok"):_f.index("def walk(")] + _f[_f.index("class Account:"):_f.index("def run(A,")])       # الحسابُ الوهميُّ وتقويمُه من حارس التدفّق
check, days_to, at, Account, ledger = (globals()[k] for k in ("check", "days_to", "at", "Account", "ledger"))
DAY = "2026-12-14"
PG.ARCHIVED = None                                                   # ‏D1232: الخططُ في الأرشيف — وهنا تُمتحن آليّتُها، والبوّابةُ كما تُنشر في gate_d1185.py
SHIPPED5, PG.RECORD["firm50"] = (PG.RECORD["firm50"], dict(PG.OWNER_OK)), (59, 72, True, "H291")       # ‏D1229: وأوقف المالكُ هدفَ 50٪ (‏٩ز) — وهنا آليّتُه بإذنه الأوّل
PG.OWNER_OK["firm50"] = "2026-12-29"
SHIPPED, PG.RECORD["firm"] = PG.RECORD["firm"], (86, 96, True, "H281")      # ‏D1221: الخطّةُ موقوفةٌ في البوّابة (‏٨ب) — وهنا آليّتُها، وبها يشتري هدفُ 50٪


def walk(seed, last=DAY, n=45, fall=.0, px=600.0):
    """شموعُ ‏n جلسةً صاعدةٍ آخرُ يومين منها بميل ‏fall لكلّ شمعة."""
    r, out, ds = random.Random(seed), [], days_to(last, n)
    for i, d in enumerate(ds):
        for k in range(78):
            o, px = px, px * (1 + (fall if i >= n - 2 else .00003) + r.gauss(0, .0006))
            t = (dt.datetime(d.year, d.month, d.day, 9, 30, tzinfo=NY) + dt.timedelta(minutes=5 * k)).astimezone(RYD)
            out.append({"date": t.strftime("%Y-%m-%d %H:%M"), "open": o, "high": max(o, px), "low": min(o, px), "close": px, "volume": 1e5})
    return out


# ١ قوّةُ السوق
spec = importlib.util.spec_from_file_location("frames_call", ROOT / "scripts/research/saqr_paths/frames_call.py")
FC = importlib.util.module_from_spec(spec)
spec.loader.exec_module(FC)
off, seen = [], []
for seed in range(24):
    b = walk(seed, fall=(-.0005, 0, .0003)[seed % 3])
    A = np.array([[x["open"], x["high"], x["low"], x["close"]] for x in b]).reshape(-1, 78, 4)
    for hm, k in (("15:50", 75), ("16:00", 77)):
        st, px = FM.strength(b, at(DAY, hm))
        off.append(abs(st - FC.strength(A, k)[0][-1]) + abs(px - A[-1, k, 3]))
        seen.append(st)
check(max(off) < 1e-6 and min(seen) < 30 < 60 < max(seen), "١ قوّةُ السوق هي نفسُها في القياس والخادم", f"{len(off)} قراءة، من {min(seen):.0f} إلى {max(seen):.0f}")
b = walk(1)
short = [FM.strength(x, at(DAY, "15:50")) for x in ([], b[:-78], b[-78 * 30:], b[:-30], b[:-78] + b[-70:])]
check(all(x == (None, None) for x in short), "١ب وما نقص من الشموع أو تأخّر لا يُقرَّر عليه", len(short))

# ٢ صفاتُ الشركة وترتيبُها
rnd = np.random.default_rng(7)
ds = [str(d) for d in days_to(DAY, 260)]
q = 600 * np.exp(np.cumsum(rnd.normal(.0006, .011, 260)))
ref, bad, F = dict(zip(ds, q)), [], []
study = src("scripts/research/saqr_paths/company_flow/pullback_company.py")
DAILY = {"QQQ": [{"date": d, "close": c, "volume": 5e7} for d, c in zip(ds, q)]}
NAMES = [f"A{chr(65 + i // 26)}{chr(65 + i % 26)}" for i in range(48)]
for i, s in enumerate(NAMES):
    r = .6 * np.diff(np.log(q), prepend=math.log(q[0])) * (i % 5) / 2 + rnd.normal((i % 9 - 3) * .0004, .012 + .0004 * i, 260)
    c = (30 + i) * np.exp(np.cumsum(r) - r.sum())
    v = 1e7 * (1.2 + np.sin(np.arange(260) / 9)) * (60 - i)
    DAILY[s] = [{"date": d, "close": float(x), "volume": float(y)} for d, x, y in zip(ds, c, v)]
    t = FM.traits(DAILY[s], ref, DAY, None)
    lr, lq = np.diff(np.log(c)), np.diff(np.log(q))
    want = (math.log(c[-6] / c[-127]), lr[-20:].std(ddof=1), np.corrcoef(lr[-60:], lq[-60:])[0, 1], (c * v)[-61:-1].mean())
    bad += [(s, t, want)] if max(abs(a / w - 1) for a, w in zip(t, want)) > 1e-9 else []
    F.append({"s": s, "m6": t[0], "corr": t[2], "cheap": float(rnd.uniform(.8, 1.4))})
pct = lambda v: np.array([(np.sum(np.array(v) < x) + (np.sum(np.array(v) == x) + 1) / 2) / len(v) for x in v])           # noqa: E731
sc = pct([-x["m6"] for x in F]) + pct([x["cheap"] for x in F]) + pct([-x["corr"] for x in F])
check(not bad and [x["s"] for x in FM.ranked(F)] == [F[i]["s"] for i in sorted(range(len(F)), key=lambda i: (round(sc[i], 9), F[i]["s"]))]
      and all(x in study for x in ("np.log(c.shift(5) / c.shift(126))", "r.rolling(20).std()", "z.a.rolling(60).corr(z.b)", "U.iv / U.sd", "U.dr <= 40", '(("m6", False), ("cheap", True), ("corr", False))'))
      and FM.TOP == 40 and FM.CAP == 245.0 and "CAP, FEE" in study and "245.0" in study, "٢ صفاتُ الشركة وترتيبُها كما قيست", bad[:1] or FM.ranked(F)[0]["s"])
check(FM.traits(DAILY["AAA"][-100:], ref, DAY, None) is None and FM.traits(DAILY["AAA"][:-1], ref, DAY, None) is None and FM.traits(DAILY["AAA"][:-1], ref, DAY, 31.0) is not None, "٢ب وما لا يكفي تاريخُه لا يدخل، واليومُ بسعره الآن")

# ٣ الأجلُ وجلسةُ البيع
exp = lambda *d: [{"t": int(dt.datetime.fromisoformat(x + "T00:00+00:00").timestamp()), "date": x} for x in d]              # noqa: E731
E = exp("2026-12-14", "2026-12-16", "2026-12-18", "2026-12-21", "2026-12-24", "2026-12-31", "2027-01-08")
got = {d: (e := FM.friday(E, d, 2)) and (e["date"], FM.sessions(d, e["date"])[:FM.HOLD][-1]) for d in ("2026-12-14", "2026-12-15", "2026-12-16", "2026-12-17", "2026-12-18", "2026-12-28", "2026-12-30")}
check(got == {"2026-12-14": ("2026-12-18", "2026-12-17"), "2026-12-15": ("2026-12-18", "2026-12-18"), "2026-12-16": ("2026-12-18", "2026-12-18"), "2026-12-17": ("2026-12-24", "2026-12-22"),
              "2026-12-18": ("2026-12-24", "2026-12-23"), "2026-12-28": ("2026-12-31", "2026-12-31"), "2026-12-30": ("2027-01-08", "2027-01-05")}, "٣ أوّلُ جمعةٍ بعد يومين — والخميسُ قبل عطلتها — والبيعُ في الثالثة أو آخر عمره", got)


# ٤ العقد
def chain_of(S, iv, n, e, w=.01, S0=None, sym="AAA"):
    """سلسلةٌ بدرجات نصف دولار — والعروضُ بسعر السهم قبل ربع ساعة ‏S0."""
    S0, z = S0 or S, iv * math.sqrt(n)
    N = lambda x: .5 * (1 + math.erf(x / math.sqrt(2)))                # noqa: E731
    C, P = [], []
    for k in np.arange(math.floor(S * .85 * 2) / 2, S * 1.15, .5):
        d = math.log(S0 / k) / z + z / 2
        c = S0 * N(d) - k * N(d - z)
        for L, x, right in ((C, c, "C"), (P, c - S0 + k, "P")):
            L.append({"contract": f"{sym}{e[2:].replace('-', '')}{right}{int(k * 1000):08d}", "strike": float(k), "bid": round(x * (1 - w / 2), 4), "ask": round(x * (1 + w / 2), 4)})
    return {"calls": C, "puts": P, "price": S}


ch = chain_of(60.0, .025, 4, "2026-12-18", S0=59.7)
c, im = FM.contract(ch, 60.0, .025, 4), FM.implied(ch, 4)
fair = next(x for x in chain_of(60.0, .025, 4, "2026-12-18")["calls"] if x["strike"] == c["strike"])["ask"]
stale = next(x for x in ch["calls"] if x["strike"] == c["strike"])["ask"]
check(c["strike"] == 58.5 and abs(im[0] - 59.7) < .02 and abs(im[1] / .025 - 1) < .01 and abs(c["est"] - fair) < .02 < fair - stale, "٤ الدرجةُ دون السعر بحركة يوم، وثمنُها بسعر السهم الآن لا بعرضٍ متأخّر", (c, round(stale, 2), round(fair, 2)))
check(FM.contract(chain_of(60.0, .025, 4, "2026-12-18", w=.05), 60.0, .025, 4) is None and FM.WIDE == .03 and FM.contract({"calls": ch["calls"], "puts": []}, 60.0, .025, 4) is None
      and FM.contract({**ch, "calls": [r for r in ch["calls"] if r["strike"] < 50]}, 60.0, .025, 4) is None, "٤ب وما اتّسع فارقُه أو غابت أسعارُه أو درجتُه لا يُشترى")

EARN = {"AAB": "2026-12-19", "AAC": None}
LAST_PX = {s: DAILY[s][-1]["close"] for s in NAMES}
MOVE = {}                                                              # ما تحرّكه السهمُ بعد الشراء
FIVE = {}


def world(day, hm, fall=-.0005, over=True, dead=False):
    """السوقُ كما تراه الخدمةُ في هذه الدقيقة."""
    now, n = at(day, hm), {"calls": 0}
    if (day, fall) not in FIVE:
        FIVE[(day, fall)] = walk(3, last=day, fall=fall)
    five = [] if dead else [x for x in FIVE[(day, fall)] if dt.datetime.strptime(x["date"], "%Y-%m-%d %H:%M").replace(tzinfo=RYD) + dt.timedelta(minutes=5) <= now]

    async def bars(sym, tf):
        if tf == "5m":
            return five
        px = five[-1]["close"] if five else 600.0
        return [{"date": str(d), "close": px * (.9 if over else 1.1), "volume": 1e7} for d in days_to(day, 230)]

    class Y:
        async def daily_base(self, s, r):
            n["calls"] += 1
            return DAILY[s]

    async def market():
        rows = [{"name": s, "type": "stock", "is_primary": True, "close": LAST_PX[s], "average_volume_10d_calc": 1e7 * (60 - i),
                 "earnings_release_next_date": None if EARN.get(s, 1) is None else at(EARN.get(s, "2027-02-10"), "12:00").timestamp()} for i, s in enumerate(NAMES)]
        return rows + [{"name": "SPY", "type": "fund", "close": 700.0, "average_volume_10d_calc": 9e9}]

    async def chain(s, t=None):
        n["calls"] += 1
        i = NAMES.index(s)
        es = exp("2026-12-16", "2026-12-18", "2026-12-24", "2026-12-31")
        e = next((x for x in es if x["t"] == t), es[0])
        S = LAST_PX[s] * MOVE.get(s, 1.0)
        return {**chain_of(S, .018 + .0004 * (i % 11), max(len(FM.sessions(day, e["date"])), 1) + .3, e["date"], w=.08 if i % 7 == 3 else .01, sym=s), "expirations": es, "expiry": e["t"]}
    MD.market_service.get_bars, MD.market_service._yahoo, SU.tv_market, OC.chain = bars, Y, market, chain
    return n


world(DAY, "15:51")
field = asyncio.run(FM.field(at(DAY, "15:51")))
offers = FM.shaped(asyncio.run(FM.offers(field, DAY)))
have = {r["s"] for r in offers}
check(len(field) == 40 and field[0]["dv"] >= field[-1]["dv"] and not {"SPY", "AAB", "AAC"} & have and not any(NAMES.index(s) % 7 == 3 for s in have) and len(have) > 20
      and all(r["expiry"] == "2026-12-18" and .5 <= (r["S"] - r["strike"]) / r["S"] / r["iv"] <= 1.5 for r in offers), "٤ج من الأربعين تخرج ذاتُ النتائج القريبة والمجهولة والفارقِ الواسع", len(have))


# ٥ صفقةٌ واحدة
def fresh():
    for p in (FM._path(), F5._path(), SP._path("firm")):
        if os.path.exists(p):
            os.remove(p)
    FM._SEEN.clear()


def go(A, day, start, stop, st=None, who=FM.step, **w):
    st = st or ledger()
    T.load = lambda market="us": st
    BK.place, BK.cancel, BK.snapshot = A.place, A.cancel, A.snapshot
    now, end, n = at(day, start), at(day, stop), 0
    while now < end:
        n += world(day, now.astimezone(NY).strftime("%H:%M"), **w)["calls"] * 0
        A.now, T._now = now, lambda now=now: now
        A.trade()
        asyncio.run(who())
        now += dt.timedelta(minutes=5)
    return FM.load()


A, st = Account(), ledger()
frozen = copy.deepcopy({k: v for k, v in st.items() if k != "bk_meta"})
d = go(A, DAY, "15:31", "15:50", st=st)
early = (len(d["rows"]), len(A.log), bool(FM._SEEN.get("firms")))
fit = FM.ranked([r for r in offers if r["est"] * 100 <= 245])[0]
A.ask, A.bid = round(fit["est"], 2), round(fit["est"] - .02, 2)
d = go(A, DAY, "15:51", "16:00", st=st)
r = d["rows"][0]
buys, sells = [o for o in A.log if o["side"] == "BUY"], [(o["ref"].rsplit(":", 1)[1], o["kind"], o.get("lmt"), o.get("gat"), o["tif"]) for o in A.log if o["side"] == "SELL"]
aim = round(A.ask * 1.10, 2)
check(early == (0, 0, True) and len(d["rows"]) == len(buys) == 1 and r["symbol"] == fit["s"] and r["contract"] == fit["contract"] and r["leave"] == "2026-12-17" and r["st"] < 30 and buys[0]["ref"] == f"saqr:firm:{DAY}-{fit['s']}:in"
      and buys[0]["right"] == "C" and fit["est"] <= buys[0]["lmt"] <= min(fit["est"] * 1.03 + .01, 2.45) and r["bk"]["state"] == "exits", "٥ يُشترى الأوّلُ في الترتيب بعقدٍ واحدٍ آخرَ الجلسة", (r["symbol"], r["strike"], r["est"], buys[0]["lmt"]))
check(sells == [("tp", "LMT", aim, None, "GTC"), ("tx", "MKT", None, "20261217 15:55:00 US/Eastern", "GTC")], "٥ب ومعه أمرُ ‎+10٪ وبيعٌ في الجلسة الثالثة — قبل انتهائه بيوم", sells)
d = go(A, "2026-12-15", "09:31", "16:00", st=st)
check(len(d["rows"]) == 1 and d["rows"][0]["bk"]["state"] == "exits" and d["day"] == "2026-12-15" and d["why"] == "صفقة مفتوحة.", "٥ج ولا ثانيةَ وهي مفتوحة", d["why"])
A.bid = round(aim + .01, 2)
d = go(A, "2026-12-16", "09:31", "09:40", st=st)
b = d["rows"][0]["bk"]
v = FM.view()
check(b["state"] == "closed" and b["exit_ref"] == "tp" and A.own == 0 and b["pl"] == round((b["exit_px"] - b["fill_px"]) * 100 - 1.3, 2) > 0 and v["wins"] == v["n"] == 1 and v["value"] == round(250 + b["pl"], 2) and v["st"] < 30 == v["buy"],
      "٥د وبِيع عند هدفه: يُسجَّل ربحُه في رصيده", (b["exit_px"], b["pl"], v["value"]))
fresh()
A = Account(ask=round(fit["est"], 2), bid=round(fit["est"] * .9, 2))
go(A, DAY, "15:51", "15:56")
for x in ("2026-12-15", "2026-12-16"):
    go(A, x, "09:31", "10:00")
go(A, "2026-12-17", "15:41", "15:55")
kept = (FM.load()["rows"][0]["bk"]["state"], A.own)
A.orders.clear()                                                  # أسقط الوسيطُ البيعَ المودَع
b = go(A, "2026-12-17", "15:56", "16:00", fall=0.0)["rows"][0]["bk"]
d = go(A, "2026-12-18", "09:31", "09:50", fall=0.0)
b = d["rows"][0]["bk"]
check(kept == ("exits", 1) and b["state"] == "closed" and A.own == 0 and b["pl"] < 0, "٥هـ وما أُسقط بيعُه يُباع في جلسته الأخيرة أو أوّلَ التي تليها — ولا يبلغ انتهاءَه", (kept, b["exit_px"], b["pl"]))
fresh()
FM.save({**FM.load(), "rows": [{**r, "id": "old", "date": "2026-12-01", "bk": {"sleeve": "firm", "state": "closed", "fill_px": 2.0, "fill_qty": 1, "filled": "2026-12-01T20:51:00+00:00", "closed": "2026-12-02T20:51:00+00:00", "pl": -140.0, "fee_in": 1.0}}]})
A = Account(ask=.5)
d = go(A, DAY, "15:51", "16:00")
check(all(o["lmt"] <= 1.10 for o in A.log if o["side"] == "BUY") and (len(d["rows"]) == 2 or d["why"] == "لا عقد يناسب الرصيد."), "٥و وبعد خسارةٍ لا يُشترى إلا ما يكفيه الرصيد", d["why"] or d["rows"][-1]["ask"])



class Full(Account):
    """والوسيطُ يعطي قائمةَ مراكزه كاملة."""
    async def snapshot(self, wait=30.0):
        s, e = await super().snapshot(wait)
        c = next((o for o in self.log if o["side"] == "BUY"), None)
        return {**s, "full": True, "positions": [{"sec": "OPT", "sym": c["sym"], "expiry": c["expiry"], "strike": c["strike"], "right": "C", "qty": float(self.own)}] if self.own else []}, e


fresh()
A = Full(ask=9.0, bid=round(fit["est"] * .9, 2))
go(A, DAY, "15:51", "15:56")
A.ask = round(fit["est"], 2)
A.now = at(DAY, "15:55")
A.trade()
d = go(A, DAY, "15:56", "15:57")
late = d["rows"][0]["bk"]["state"]
A.bid = round(A.ask * 1.2, 2)                                     # بِيع عند هدفه في آخر دقيقة
A.now = at(DAY, "15:59")
A.trade()
n = len(A.log)
d = go(A, DAY, "16:01", "16:02")
b = d["rows"][0]["bk"]
check(late == "exits" and b["state"] == "closed" and b["exit_ref"] == "tp" and len(A.log) == n, "٥ز وما نُفّذ في آخر دقيقتين يُقيَّد بعد الإغلاق مباشرة", (late, b["state"], b["pl"]))
seen = {}
for name, gone in (("مركزُه باقٍ", False), ("خرج ولم يُقرأ خبرُه", True)):
    fresh()
    A = Full(ask=round(fit["est"], 2), bid=round(fit["est"] * .9, 2))
    go(A, DAY, "15:51", "15:57")
    if gone:
        A.own, A.orders, A.fills = 0, [], []
    n = len(A.log)
    d = go(A, "2026-12-17", "15:51", "15:59", fall=0.0)
    seen[name] = (d["rows"][0]["bk"]["state"], len(A.log) - n)
check(seen == {"مركزُه باقٍ": ("closed", 0), "خرج ولم يُقرأ خبرُه": ("error", 0)}, "٥ح ولا يُباع ما لم يعد في الحساب", seen)
fresh()
A = Account(ask=9.0)
d = go(A, DAY, "15:51", "15:57")
check(d["rows"][0]["bk"]["state"] == "unfilled" and not A.orders, "٥ط وما لم يُنفَّذ أُلغي قبل الإغلاق", d["rows"][0]["bk"]["why"])

# ٦ لا شراء
none = {}
for name, kw, how in (("فوق 30", {}, dict(fall=.0003)), ("دون متوسّط 200", {}, dict(over=False)), ("بلا شموع", {}, dict(dead=True)), ("أوقف", {"st": ledger(broker=False)}, {}), ("فُكّ", {"st": {**ledger(), "bk_meta": {"held": "x"}}}, {})):
    fresh()
    A = Account()
    d = go(A, DAY, "15:31", "16:00", **kw, **how)
    none[name] = (len(d["rows"]), len(A.log), d["why"])
fresh()
A = Account()
d = go(A, "2026-12-24", "12:31", "13:00")
none["نصفُ جلسة"] = (len(d["rows"]), len(A.log), d["why"])
fresh()
A, live = Account(), BK.live
BK.live = lambda: True
d = go(A, DAY, "15:46", "16:00")
none["الأساسي"] = (len(d["rows"]), len(A.log), FM.view())
BK.live = live
PG.RECORD["firm"], keep = (70, 96, True, "H281"), PG.RECORD["firm"]
fresh()
d = go(A, DAY, "15:46", "16:00")
none["البوّابة"] = (len(d["rows"]), len(A.log), d["why"])
PG.RECORD["firm"] = keep
check(all(x[:2] == (0, 0) for x in none.values()) and none["الأساسي"][2] is None, "٦ ولا شراءَ في غير ليلته، ولا وقد أوقفه المالك أو فكّ الربط أو في الأساسيّ", {k: x[2] for k, x in none.items() if x[2]})
fresh()
A = Account(ask=9.0)
go(A, DAY, "15:51", "15:56")
hang = [o["ref"] for o in A.orders]
asyncio.run(BM.halt(T.load()))
check(hang == [f"saqr:firm:{DAY}-{fit['s']}:in"] and not A.orders, "٦ب والمعلَّقُ يُلغى بزرّ الإيقاف", hang)

# ٧ محفظةُ صقر
fresh()
st, A = {**ledger(), "on": True}, Account()
T.has_own = lambda: False
MOVE.clear()
go(A, DAY, "15:46", "15:59", st=st, who=SP.firm)
r7 = SP.load("firm")["rows"][0]
MOVE[r7["symbol"]] = 1.02
go(A, "2026-12-15", "09:31", "09:40", st=st, who=SP.tick)
b = SP.load("firm")["rows"][0]["bk"]
check(r7["contract"] == fit["contract"] and r7["bk"]["state"] == "open" and b["state"] == "closed" and b["exit_px"] == BM.tick(b["fill_px"] * 1.1) and not A.log and FM.load()["rows"] == [], "٧ محفظةُ صقر بالعقد نفسِه وتبيع عند هدفها — بلا أمرٍ عند الوسيط", (r7["symbol"], b["fill_px"], b["exit_px"], b["pl"]))
fresh()
MOVE.clear()
go(A, DAY, "15:51", "15:59", st=st, who=SP.firm)
MOVE[r7["symbol"]] = .99
go(A, "2026-12-17", "15:41", "15:55", st=st, who=SP.tick)
kept = SP.load("firm")["rows"][0]["bk"]["state"]
go(A, "2026-12-17", "15:56", "16:00", st=st, who=SP.tick)
b = SP.load("firm")["rows"][0]["bk"]
check(kept == "open" and b["state"] == "closed" and not b.get("ended") and b["pl"] < 0, "٧ب وإلا باعته في الجلسة الثالثة قبل إغلاقها", (kept, b["exit_px"], b["pl"]))

# ٨ الوصل
sch, scr = src("backend/app/scheduler/scheduler.py"), src("frontend/src/components/saqr/SaqrPlans.tsx")
job = sch[sch.index("async def job_firm"):sch.index("async def job_cvd_day")]
check("FM.step()" in job and '_saqr_plans("firm")' in job and 'hour="9-16", minute="1-59/5", second=20, timezone="America/New_York"), id="firm"' in sch and '"firm": PG.seen(FM.view(), "firm")' in src("backend/app/services/saqr_trader.py")
      and 'role={`${id}-firm`}' in scr and re.search(r"firm: \{ name:", scr) is not None and "firm?: FirmView" in src("frontend/src/components/saqr/saqr.ts"), "٨ وظيفتُه وحدَها، وتعرضه الشاشةُ في الموضعين")
fresh()
row = next((x for x in PL.board({**SP.load("fast")}, SP.load("cvd"), SP.load("flow"), SP.load("hunt"), PL.firm(FM.load()))["rows"] if x["key"] == "firm"), None)
rows = {x["id"]: x for v in json.loads(src("docs/saqr_hypotheses.json")).values() if isinstance(v, list) for x in v}
PG.RECORD["firm"], keep = SHIPPED, PG.RECORD["firm"]
A = Account()
d = go(A, DAY, "15:46", "16:00")
off, shown = (len(d["rows"]), len(A.log), d["why"]), "firm" in [x["key"] for x in PL.view()["rows"]]
fresh()
SP.save("firm", {**SP.load("firm"), "rows": [], "day": None})
go(A, DAY, "15:46", "15:59", st={**ledger(), "on": True}, who=SP.firm)
off2 = len(SP.load("firm")["rows"])
PG.RECORD["firm"] = keep
check(row and row["value"] == 250.0 and SHIPPED == (76, 88, False, "H281") and off == (0, 0, None) and off2 == 0 and not shown and rows["H281"]["status"] == "rejected" and "D1221" in rows["H281"]["evidence"] and "76" in rows["H281"]["evidence"],
      "٨ب ‏D1221: موقوفةٌ بفارق السوق الفعليّ — لا تشتري في الموضعين ولا تُعرض، وفرضيّتُها مرفوضةٌ في السجلّ", [SHIPPED, off, off2, shown])
fresh()

# ٩ ‏D1220: وبهدف ‎+50٪
atm = FM.contract(ch, 60.0, .025, 4, F5.KIND.deep)
near = [FM.contract(ch, 60.0, .025, 4, deep, {c["contract"], atm["contract"]})["strike"] for deep in (FM.MAIN.deep, F5.KIND.deep)]
trim = FM.around(ch, 60.0, .025)
check(len(trim["calls"]) < len(ch["calls"]) and all(FM.contract(trim, 60.0, .025, 4, k.deep) == FM.contract(ch, 60.0, .025, 4, k.deep) for k in (FM.MAIN, F5.KIND)), "٩ وما يُحفظ من السلسلة حول السعر يكفي الشكلين", (len(ch["calls"]), len(trim["calls"])))
check(F5.KIND == ("firm50", 0.0, 1.5) and FM.MAIN == ("firm", 1.0, 1.1) and atm["strike"] == 60.0 and near[0] in (58.0, 59.0) and near[1] in (59.5, 60.5), "٩ عقدُها عند السعر، وما عليه أمرٌ للخطّة الأخرى تُؤخذ الدرجةُ التي تليه", (atm["strike"], near))


class Strict(Account):
    """ولا يقبل أمرين على جهتي عقدٍ واحد."""
    async def place(self, o):
        if any(x["side"] != o["side"] and all(x[k] == o[k] for k in ("sym", "expiry", "strike", "right")) for x in self.orders):
            self.log.append(o)
            return None, "201"
        return await super().place(o)


async def both():
    await FM.step()
    await F5.step()


refs = lambda A, side: [o["ref"].split(":")[1] for o in A.log if o["side"] == side]                    # noqa: E731
fresh()
MOVE.clear()
world(DAY, "15:51")
bold = FM.ranked([r for r in FM.shaped(asyncio.run(FM.offers(field, DAY)), 0.0) if r["est"] * 100 <= 245])[0]
A, st = Strict(ask=round(bold["est"], 2), bid=round(bold["est"] * .95, 2)), ledger()
T.load = lambda market="us": st
BK.place, BK.cancel, BK.snapshot = A.place, A.cancel, A.snapshot
A.now, n = at(DAY, "15:51"), world(DAY, "15:51")
T._now = lambda: A.now
asyncio.run(FM.step())
once = n["calls"]
asyncio.run(F5.step())
a, b = FM.load()["rows"], F5.load()["rows"]
sells = [(o["ref"].rsplit(":", 1)[1], o["kind"], o.get("lmt"), o.get("gat"), o["tif"]) for o in A.log if o["side"] == "SELL" and ":firm50:" in o["ref"]]
check(once > 40 and n["calls"] - once <= 1 and refs(A, "BUY") == ["firm", "firm50"] and len(a) == len(b) == 1 and b[0]["symbol"] == bold["s"] and abs(b[0]["strike"] / b[0]["S"] - 1) <= .5 * b[0]["vol"] and a[0]["strike"] < a[0]["S"]
      and b[0]["qty"] == 1 and b[0]["bk"]["sleeve"] == "firm50" and sells == [("tp", "LMT", BM.tick(b[0]["bk"]["fill_px"] * 1.5), None, "GTC"), ("tx", "MKT", None, "20261217 15:55:00 US/Eastern", "GTC")],
      "٩ب تشتري بعد سابقتها من القراءة نفسِها بعقدٍ واحد، ومعه أمرُ ‎+50٪ وبيعٌ في الجلسة الثالثة", (b[0]["symbol"], b[0]["strike"], round(b[0]["S"], 2), sells[0][2]))
A.bid = round(b[0]["bk"]["fill_px"] * 1.2, 2)
go(A, "2026-12-15", "09:31", "09:40", st=st, who=both)
mid = (FM.load()["rows"][0]["bk"]["state"], F5.load()["rows"][0]["bk"]["state"])
A.bid = round(b[0]["bk"]["fill_px"] * 1.5 + .03, 2)
go(A, "2026-12-16", "09:31", "09:40", st=st, who=both)
x, v = F5.load()["rows"][0]["bk"], F5.view()
check(mid == ("closed", "exits") and x["state"] == "closed" and x["pl"] > 30 and v["value"] == round(250 + x["pl"], 2) and FM.view()["value"] == round(250 + FM.load()["rows"][0]["bk"]["pl"], 2) != v["value"], "٩ج ولكلٍّ دفترُه: تلك باعت عند ‎+10٪ وهذه انتظرت ‎+50٪", (mid, x["pl"], v["value"]))
cross = {}
for name, first, second, want, deaf in (("لها عقدُ الثانية", FM, F5, bold, False), ("وللثانية عقدُها", F5, FM, fit, False), ("بلا حارسه", F5, FM, fit, True)):
    fresh()
    A = Strict(ask=round(want["est"], 2), bid=round(want["est"] * .95, 2))
    BK.place, BK.cancel, BK.snapshot, A.now = A.place, A.cancel, A.snapshot, at("2026-12-11", "15:51")
    row = {"id": f"2026-12-11-{want['s']}", "date": "2026-12-11", "contract": want["contract"], "symbol": want["s"], "type": "call", "strike": want["strike"], "expiry": want["expiry"], "t": want["t"], "qty": 1, "ask": want["est"],
           "take_x": 1.5, "stop_x": 0.0, "leave": want["expiry"], "gat": "15:55", "last_min": 4, "wait_min": 1.5, "opened": A.now.isoformat(),
           "bk": {"sleeve": first.KEY, "state": "exits", "ref": f"saqr:{first.KEY}:2026-12-11-{want['s']}:in", "fill_px": want["est"], "fill_qty": 1, "fee_in": .65, "filled": A.now.isoformat()}}
    first.save({**first.load(), "rows": [row]})
    assert asyncio.run(A.place({**BM.contract_of(row), "ref": f"saqr:{first.KEY}:2026-12-11-{want['s']}:tp", "side": "SELL", "qty": 1, "kind": "LMT", "lmt": 9.0, "tif": "GTC"}))[0] and A.orders
    held, first.held = first.held, (lambda: set()) if deaf else first.held
    go(A, DAY, "15:51", "15:56", who=second.step)
    first.held = held
    r2 = second.load()["rows"][-1]
    cross[name] = (r2["contract"] == want["contract"], r2["bk"]["state"])
check(all(not cross[k][0] and cross[k][1] in ("sent", "exits") for k in ("لها عقدُ الثانية", "وللثانية عقدُها")) and cross["بلا حارسه"] == (True, "error"), "٩د ولا يجتمع لهما على عقدٍ شراءٌ وبيع — يُؤخذ ما يليه", cross)
none = {}
for name, kw in (("بلا إذن المالك", {"ok": {}}), ("خسر في عهد", {"rec": (59, 72, False, "H291")}), ("الأساسي", {"live": True}), ("أوقف", {"st": ledger(broker=False)})):
    fresh()
    ok, rec, live = dict(PG.OWNER_OK), PG.RECORD["firm50"], BK.live
    PG.OWNER_OK.clear()
    PG.OWNER_OK.update(kw.get("ok", ok))
    PG.RECORD["firm50"], BK.live = kw.get("rec", rec), (lambda: True) if kw.get("live") else live
    A = Account(ask=round(bold["est"], 2))
    go(A, DAY, "15:46", "16:00", st=kw.get("st"), who=F5.step)
    none[name] = (len(F5.load()["rows"]), len(A.log), F5.view() is None)
    PG.OWNER_OK.update(ok)
    PG.RECORD["firm50"], BK.live = rec, live
fresh()
A = Account(ask=9.0)
go(A, DAY, "15:51", "15:56", who=F5.step)
hang = [o["ref"] for o in A.orders]
asyncio.run(BM.halt(T.load()))
check(all(x[:2] == (0, 0) for x in none.values()) and none["الأساسي"][2] and hang == [f"saqr:firm50:{DAY}-{bold['s']}:in"] and not A.orders, "٩هـ ولا شراءَ بلا إذن المالك ولا في الأساسيّ ولا وقد أوقف الأوامر، والمعلَّقُ يُلغى معها", {k: x[:2] for k, x in none.items()})
fresh()
sl, h = T._sleeves(ledger()), rows["H291"]
check("firm50" not in SP.OWNER and "firm50" not in src("backend/app/services/saqr_plans.py") and "firm50" in [x["key"] for x in PL.view()["rows"]] and sl["firm50"]["value"] == 250.0
      and "D1220" in h["ref"] and "شغّل هدف 50%" in h["evidence"] and job.index("FM.step()") < job.index('_saqr_plans("firm")') < job.index("F5.step()")
      and 'role={`${id}-firm50`}' in scr and re.search(r"firm50: \{ name:", scr) is not None, "٩و لحساب الوسيط وحدَه لا لمحفظة صقر، وآخراً في وظيفته، وإذنُ المالك مكتوبٌ في فرضيّته", PG.RECORD["firm50"])
PG.RECORD["firm50"] = SHIPPED5[0]
PG.OWNER_OK.clear()
PG.OWNER_OK.update(SHIPPED5[1])
fresh()
A = Account(ask=round(bold["est"], 2))
go(A, DAY, "15:46", "16:00", who=F5.step)
gone = (len(F5.load()["rows"]), len(A.log), T._sleeves(ledger())["firm50"], [x["key"] for x in PL.view()["rows"] if x["key"] == "firm50"])
check(SHIPPED5 == ((57, 67, False, "H291"), {}) and gone == (0, 0, None, []) and h["status"] == "rejected" and "D1229" in h["ref"] and "أوقف خطة الشركة" in h["evidence"], "٩ز ‏D1229: أوقفها المالك — لا تشتري ولا تُعرض، وفرضيّتُها مرفوضةٌ بفارق السوق", (SHIPPED5, gone))
fresh()
print("\nالنتيجة:", "نظيف ✔" if not fail else "فيها عيب ✘")
sys.exit(fail)

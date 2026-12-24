#!/usr/bin/env python3
"""حارسُ ‏D1157 — «إغلاقُ أمس» من السعر وتغيّره، لا من حقلٍ يتأخّر جلسةً.

قيس على الخادم 2026-12-24 (‏prev_close_probe.py): حقلُ ‏regularMarketPreviousClose لمؤشّر S&P 500 كان إغلاقَ 21 ديسمبر والسعرُ إغلاقُ 23 — فكلُّ قراءةٍ
تقابله بالتاريخ اليوميّ تقول «يختلف بين مصدرين» وتمنع القرار. والصفوفُ هنا هي ما ردّ به المزوّدُ نفسُه.

    python3 scripts/audit/prev_close_d1157.py
"""
import asyncio
import datetime as dt
import os
import re
import sys
import tempfile
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d1157_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
from app.services import live_quote as LQ      # noqa: E402
from app.services import market_data as MD     # noqa: E402
from app.services import presession as P       # noqa: E402
from app.services import saqr_range as RG      # noqa: E402
from app.services import saqr_rebound as RB    # noqa: E402
from app.services import saqr_trader as T      # noqa: E402

NY, bad = ZoneInfo("America/New_York"), []


def check(ok, name, got=""):
    print(("PASS " if ok else "FAIL ") + name + (f" — {got}" if got != "" and not ok else ""))
    if not ok:
        bad.append(name)


def at(d, h, m, s=0):
    return dt.datetime(2026, 12, d, h, m, s, tzinfo=NY)


def row(px, prev, ch, t, **k):
    return {"regularMarketPrice": px, "regularMarketPreviousClose": prev, "regularMarketChange": ch, "regularMarketTime": t.timestamp(), **k}


# ١ — الصفوفُ كما وصلت: (السعر، الحقل، التغيّر) والإغلاقُ الصحيحُ من التاريخ
SEEN = {"^GSPC": (7378.44, 7349.16, 60.370117, 7318.07), "^NDX": (27865.043, 27528.256, 336.7871, 27528.26), "^VIX": (15.57, 15.68, -.11000061, 15.68), "^VIX1D": (12.42, 12.39, -.60999966, 13.03),
        "SPY": (734.44, 728.7, 5.73999, 728.7), "QQQ": (677.26, 669.19, 8.07001, 669.19), "AAPL": (342.43, 341.54, .889984, 341.54)}
got = {s: LQ.prev_close(row(px, f, ch, at(23, 16, 0))) for s, (px, f, ch, _) in SEEN.items()}
check(all(abs(got[s] - v[3]) < .006 for s, v in SEEN.items()) and got["SPY"] == 728.7 and got["AAPL"] == 341.54, "١ الإغلاقُ السابقُ صحيحٌ في الرموز المقيسة كلِّها — والحقلُ كما هو متى وافق", got)
check(LQ.prev_close({"regularMarketPreviousClose": 100.0}) == 100.0 and LQ.prev_close({"regularMarketPrice": 5.0}) is None and LQ.prev_close({}) is None and LQ.prev_close({"regularMarketPrice": 5.0, "regularMarketChange": 9.0, "regularMarketPreviousClose": 4.0}) == 4.0,
      "١ب وما نقص منه السعرُ أو التغيّرُ أو استحال ⇐ الحقلُ كما هو")

# ٢ — قراءةُ S&P 500: قبل الافتتاح، وفي الجلسة والحقلُ متأخّر، وتاريخٌ منزاحٌ يوماً يبقى مرفوضاً
days, d = [], dt.date(2026, 12, 23)
while len(days) < 260:
    if d.weekday() < 5 and T.us_clock(dt.datetime.combine(d, dt.time(12), NY)):
        days.append(d.isoformat())
    d -= dt.timedelta(days=1)
days = days[::-1]
CL = [6000 + 5.0 * i for i in range(255)] + [7196.60, 7301.33, 7349.16, 7318.07, 7378.44]
BARS, Q = [], {}


async def bars_(sym, tf="1d", *a, **k):
    return BARS


async def quotes_(syms, *a, **k):
    return Q


MD.market_service.get_bars, LQ.yahoo_quotes = bars_, quotes_


def read(now, gspc, bars=None, vix=None, end=None):
    BARS[:] = bars or [{"date": x, "close": c} for x, c in zip(days, CL)]
    Q.clear()
    Q.update({"^GSPC": gspc, "^VIX1D": row(12.42, 12.39, -.61, now - dt.timedelta(minutes=16)), "^VIX": vix or {}})
    return asyncio.run(RG.read(now.astimezone(dt.timezone.utc), end))


PRE = row(7378.44, 7349.16, 60.370117, at(23, 16, 31, 24))
x, err = read(at(24, 5, 18), PRE)
check(x and x["closes"][-1] == 7378.44 and x["px"] is None and x["seen"] == 7378.44, "٢ قبل الافتتاح: السعرُ نفسُه إغلاقُ أمس فيوافق التاريخ، ولا يُقرَّر على سعرٍ ليس من اليوم", err)
now, end = at(24, 12, 56), at(24, 13, 0)
lag = row(7390.0, 7318.07, 11.56, now - dt.timedelta(seconds=5))
x, err = read(now, lag, end=end)
check(x and x["px"] == 7390.0 and x["closes"][-1] == 7378.44, "٢ب في دقائق القرار والحقلُ متأخّرٌ جلسةً ⇐ يُقرأ القرارُ ولا يُمنع", err)
x, err = read(now, lag, bars=[{"date": x, "close": c} for x, c in zip(days[:-1], CL)], end=end)
check(x and abs(x["closes"][-1] - 7378.44) < .01, "٢ج وإن لم يصل إغلاقُ أمس في التاريخ أُخذ الصحيحُ لا ما قبله", x and x["closes"][-1] or err)
sh = [{"date": x, "close": c} for x, c in zip(days, [CL[0], *CL[:-1]])]
x, err = read(now, lag, bars=sh, end=end)
check(x is None and "يختلف" in err, "٢د وتاريخٌ منزاحٌ يوماً يبقى مرفوضاً — ولو وافق الحقلَ المتأخّر", err)
x, err = read(now, row(7390.0, 7378.44, 11.56, now - dt.timedelta(seconds=5)), vix=row(15.0, 17.35, -.68, now - dt.timedelta(minutes=16)), end=end)
check(x and abs(x["fear"] - (15.0 / 15.68 - 1)) < 1e-6, "٢ه وهبوطُ مؤشّر الخوف من إغلاق أمس لا ممّا قبله", x and x["fear"])

# ٣ — قراءةُ الارتداد بالحكم نفسِه
IDX = [p for p in RB.PAIRS]
fresh = now - dt.timedelta(seconds=5)
BARS[:] = [{"date": x, "close": c} for x, c in zip(days[:-1], CL)]
Q.clear()
Q.update({s: row(7390.0, 7318.07, 11.56, fresh) for s, _ in IDX} | {f: row(50.0, 48.0, 1.0, fresh, bid=49.99, ask=50.01) for _, f in IDX})
r, err = asyncio.run(RB.read(now.astimezone(dt.timezone.utc)))
check(r and all(abs(v["closes"][-1] - 7378.44) < .01 and v["px"] == 7390.0 and v["fund_prev"] == 49.0 for v in r.values()), "٣ الارتدادُ يقرأ إغلاقَ أمس الصحيح لمؤشّره وصندوقه", err or {k: (v["closes"][-1], v["fund_prev"]) for k, v in r.items()})

# ٤ — جهةُ اليوم وفجوتُه، وفجوةُ ما قبل الجلسة من إغلاق أمس
Q.clear()
Q.update({s: row(101.0, 90.0, 1.0, fresh) for s in ("SPY", "QQQ")})
check(abs(asyncio.run(T.day_dir())[1] - .01) < 1e-9 and abs(T.gap_of({**Q["SPY"], "regularMarketOpen": 99.0}) + .01) < 1e-9, "٤ جهةُ اليوم وفجوةُ افتتاحه من الإغلاق الصحيح")
pre = {**row(342.43, 341.54, .889984, at(23, 16, 0)), "marketState": "PRE", "preMarketPrice": 345.0}
check(P.ext_gap(pre)[0] == round((345 / 342.43 - 1) * 100, 2) and P.ext_gap({"regularMarketPreviousClose": 100, "preMarketPrice": 97.5})[0] == -2.5, "٤ب وفجوةُ ما قبل الافتتاح من إغلاق أمس — لا تحمل حركةَ أمس معها", P.ext_gap(pre))
y = LQ.from_yahoo({**PRE, "marketState": "PRE"})
check(abs(y["prev_close"] - 7318.07) < .006, "٤ج وما تعرضه الشاشاتُ «إغلاقاً سابقاً» هو الصحيح", y["prev_close"])

# ٥ — لا يقرأ أحدٌ الحقلَ مباشرةً
raw = [f"{p.name}:{i}" for p in (ROOT / "backend/app").rglob("*.py") for i, ln in enumerate(p.read_text(encoding="utf-8").split("\n"), 1) if re.search(r"get\(\s*\"regularMarketPreviousClose\"", ln)]
src = (ROOT / "backend/app/services/live_quote.py").read_text(encoding="utf-8")
check(raw == [] and src.count("regularMarketPreviousClose") == 1, "٥ الحقلُ يُقرأ في ‏prev_close وحدها", raw)
print("\nالنتيجة:", "نظيف ✔" if not bad else "فيها عيب ✘")
sys.exit(1 if bad else 0)

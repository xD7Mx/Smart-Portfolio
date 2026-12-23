#!/usr/bin/env python3
"""‏D1126 — إغلاقُ آخر جلسةٍ الذي يُفرغه ياهو ليلاً من الشمعة اليوميّة يُقرأ من الردّ نفسِه (قِيس 2026-12-23 04:50 بتوقيت الرياض: محفظةُ التجارب امتنعت «تاريخ QQQ ناقص»).

  ١ إغلاقٌ فارغٌ وسعرُه الرسميُّ ليومه ⇐ يُملأ   ٢ وسعرُ يومٍ آخرَ أو خارجَ مدى الشمعة أو فراغٌ في وسط التاريخ ⇐ لا يُملأ
  ٣ والسعوديُّ والأسبوعيُّ كما كانا   ٤ ومحفظةُ التجارب تقرأ تاريخها حتى آخر إغلاق
"""
import asyncio
import datetime as dt
import os
import sys
import tempfile

TMP = tempfile.mkdtemp(prefix="sp_d1126_")
os.environ["LASTGOOD_PATH"] = os.path.join(TMP, "l.json")
os.environ["SP_STATE_DIR"] = TMP
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "backend"))
from app.services import cache, market_data as MD, saqr_replay as RP, saqr_trader as T  # noqa: E402

fail = 0


def check(ok, name, got=""):
    global fail
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f" — {str(got)[:500]}"))
    fail |= not ok


at = lambda d, h=14, m=30: int(dt.datetime.combine(d, dt.time(h, m), dt.timezone.utc).timestamp())      # noqa: E731
D, d = [], dt.date(2025, 1, 2)
while d <= dt.date(2026, 12, 22):
    if T.us_clock(dt.datetime.combine(d, dt.time(12), dt.timezone.utc)):
        D.append(d)
    d += dt.timedelta(days=1)
REPLY = {}


def reply(hole=-1, px=669.19, when=None, n=None):
    days = D[-n:] if n else D
    close = [600.0 + i * .1 for i in range(len(days))]
    q = {"open": [x - 1 for x in close], "high": [x + 3 for x in close], "low": [x - 3 for x in close], "volume": [1000] * len(close), "close": close}
    q["high"][-1], q["low"][-1] = 670.27, 663.36
    if hole is not None:
        q["close"][hole] = None
    return {"chart": {"result": [{"timestamp": [at(x) for x in days], "indicators": {"quote": [q]}, "meta": {"regularMarketPrice": px, "regularMarketTime": when or at(days[-1], 21, 0)}}]}}


class Net:
    def __init__(self, *a, **k):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False

    async def get(self, url, **k):
        sym = url.split("/chart/")[1].split("?")[0]
        return type("R", (), {"status_code": 200, "json": lambda s: REPLY.get(sym) or REPLY["*"]})()
real = MD.httpx.AsyncClient
MD.httpx.AsyncClient = Net
Y = MD.YahooFinanceAdapter()


def points(r, sym="QQQ", tf="1d"):
    REPLY.clear()
    REPLY["*"] = r
    return {p["date"]: p for p in asyncio.run(Y._fetch_chart_points(sym, "10y", tf))}
last, mid = D[-1].isoformat(), D[-3].isoformat()
p = points(reply())
check(p[last]["close"] == 669.19 and p[last]["high"] == 670.27 and p[last]["low"] == 663.36 and len(p) == len(D), "١ إغلاقُ آخر جلسةٍ الفارغُ يُقرأ من سعرها الرسميّ في الردّ نفسِه", p.get(last))
old, far, gap, whole = points(reply(when=at(D[-2], 21))), points(reply(px=700.0)), points(reply(hole=-3)), points(reply(hole=None))
check(last not in old and last not in far and mid not in gap and last in gap and whole[last]["close"] == round(600 + (len(D) - 1) * .1, 3),
      "٢ وسعرُ يومٍ آخرَ أو خارجَ مدى الشمعة أو فراغٌ في وسط التاريخ لا يُملأ، والحاضرُ لا يُبدَّل", [last in old, last in far, mid in gap])
check(last not in points(reply(), "2222.SR") and last not in points(reply(), "QQQ", "1wk"), "٣ والسعوديُّ والأسبوعيُّ كما كانا")
T._now = lambda: dt.datetime(2026, 12, 23, 1, 50, tzinfo=dt.timezone.utc)
cache.clear() if hasattr(cache, "clear") else None
REPLY.clear()
REPLY["*"] = reply()
for s in ("^GSPC", "^VIX", "^VIX1D"):
    REPLY[s] = reply(hole=None)
try:
    data = asyncio.run(RP.load("2026-01-02", T._now()))
    got = {s: data[s].get(last) for s in RP.SYMS}
except ValueError as e:
    got = str(e)
check(isinstance(got, dict) and all(got[s] == 669.19 for s in ("QQQ", "SPY", "TQQQ", "UPRO")), "٤ ومحفظةُ التجارب تقرأ تاريخها حتى آخر إغلاقٍ والمصدرُ يُفرغه", got)
MD.httpx.AsyncClient = real
print("\nالنتيجة:", "نظيف ✔" if not fail else "عطب ✖")
sys.exit(fail)

#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها — ‏D1157: «الإغلاقُ السابق» في السعر الحيّ مقابلَ التاريخ اليوميّ لكلّ رمزٍ يقرأه قرارُ صقر — أمتأخّرٌ جلسةً هو؟"""
import asyncio
import datetime as dt
import sys
from zoneinfo import ZoneInfo

sys.path.insert(0, "/app")
NY = ZoneInfo("America/New_York")
SYMS = ["^GSPC", "^NDX", "^VIX", "^VIX1D", "SPY", "QQQ", "TQQQ", "UPRO", "AAPL"]


async def main():
    from app.services.live_quote import must_quotes
    from app.services.market_data import market_service as M
    q = await must_quotes(SYMS) or {}
    for s in SYMS:
        r = q.get(s) or {}
        at, prev = r.get("regularMarketTime"), r.get("regularMarketPreviousClose")
        try:
            h = [(str(x["date"])[:10], round(float(x["close"]), 2)) for x in (await asyncio.wait_for(M.get_bars(s, "1d"), 40) or [])[-4:]]
        except Exception as e:                                    # noqa: BLE001
            h = type(e).__name__
        hit = [d for d, c in h if isinstance(prev, (int, float)) and abs(c / prev - 1) < 2e-4] if isinstance(h, list) else []
        print(f"{s}: السعر {r.get('regularMarketPrice')} في {dt.datetime.fromtimestamp(at, NY):%m-%d %H:%M}" if at else f"{s}: بلا سعر", "· السابق", prev, "هو إغلاقُ", hit, "· التغيّر", r.get("regularMarketChange"),
              r.get("regularMarketChangePercent"), "·", r.get("marketState"), "· التاريخ", h)
    b = [x for x in await M.get_bars("SPY", "5m") or []]
    last = {}
    for x in b:
        t = dt.datetime.strptime(str(x["date"])[:16], "%Y-%m-%d %H:%M").replace(tzinfo=ZoneInfo("Asia/Riyadh")).astimezone(NY)
        if 570 <= t.hour * 60 + t.minute < 960:
            last[t.date().isoformat()] = (t.strftime("%H:%M"), x["close"])
    print("SPY من شموع خمس الدقائق:", list(last.items())[-5:])


asyncio.run(main())

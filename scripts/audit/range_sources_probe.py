#!/usr/bin/env python3
"""كاشفُ مصادر «النطاق اليوميّ» على الخادم — قراءةٌ لا تكتب شيئاً: مؤشّرُ S&P 500 وVIX1D كما يقرؤهما التطبيق، ووقتُ كلّ قراءةٍ وتطابقُ الإغلاق بين مصدرين.

    docker exec sp_backend python /app/scripts/audit/range_sources_probe.py
"""
import os
import time

os.environ.setdefault("TZ", "Asia/Riyadh")
time.tzset()

import asyncio  # noqa: E402
import sys  # noqa: E402
from datetime import datetime  # noqa: E402

sys.path.insert(0, "/app")


async def main():
    from app.services.live_quote import tv_scan, yahoo_quotes
    from app.services.market_data import market_service as M
    from app.services.market_session import NY
    now = datetime.now(NY)
    print("الآن بنيويورك", now.strftime("%m-%d %H:%M:%S"))
    q = await yahoo_quotes(["^GSPC", "^VIX1D", "^XSP", "^VIX"])
    for s in ("^GSPC", "^VIX1D", "^XSP", "^VIX"):
        r = q.get(s) or {}
        t = r.get("regularMarketTime")
        print("  ", s, "السعر", r.get("regularMarketPrice"), "· إغلاقُ أمس", r.get("regularMarketPreviousClose"), "· وقتُه", datetime.fromtimestamp(t, NY).strftime("%m-%d %H:%M:%S") if t else None,
              "· الحال", r.get("marketState"), "· التأخير", r.get("exchangeDataDelayedBy"), r.get("quoteSourceName"))
    for s in ("^GSPC", "^VIX1D"):
        b = await M.get_bars(s, "1d")
        print("  يوميّ", s, "عددُه", len(b or []), [(str(x["date"])[:10], x["close"]) for x in (b or [])[-4:]])
    m = await M.get_bars("^GSPC", "5m")
    print("  خمسُ دقائق ^GSPC", len(m or []), [(str(x["date"]), x["close"]) for x in (m or [])[-3:]])
    tv = await tv_scan("america", ["SP:SPX", "CBOE:VIX1D", "TVC:VIX"])
    for k, r in tv.items():
        print("  TradingView", k, r.get("close"), r.get("update_mode"), r.get("current_session"))


asyncio.run(main())

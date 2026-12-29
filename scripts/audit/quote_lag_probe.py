#!/usr/bin/env python3
"""كاشفُ تأخّر عروض العقود — قراءةٌ فقط، لا يكتب ولا يرسل أمراً.

    docker exec sp_backend python /app/scripts/audit/quote_lag_probe.py

سعرُ الصندوق في سلسلة عقوده أمام السعر الحيّ، وأمام السعر الذي تقوله عروضُ العقود نفسُها (من تساوي الكول والبوت) — فبه يُسعَّر عقدُ الراصد على السعر الآن (‏D1230).
"""
import asyncio
import os
import sys
import tempfile
import time

sys.path.insert(0, "/app")
os.environ.setdefault("LASTGOOD_PATH", os.path.join(tempfile.mkdtemp(), "lastgood.json"))
from app.services import broker_firm as FM  # noqa: E402
from app.services import saqr_trader as T  # noqa: E402
from app.services.live_quote import must_quotes  # noqa: E402
from app.services.options_chain import chain  # noqa: E402
from app.services.saqr_range import _today  # noqa: E402


async def main():
    day = _today(T._now())
    for k in range(3):
        for s in ("QQQ", "SPY"):
            base = await chain(s) or {}
            e = next((x for x in base.get("expirations") or [] if x["date"] > day), None)
            ch = await chain(s, e["t"]) if e else None
            q = (await must_quotes([s]) or {}).get(s) or {}
            if not ch:
                print(s, "لا سلسلة")
                continue
            im = FM.implied(ch, 1)
            near = sorted(ch["calls"], key=lambda r: abs(r["strike"] - (ch.get("price") or 0)))[:1]
            w = [round((r["ask"] - r["bid"]) / r["ask"], 4) for r in near if r.get("ask") and r.get("bid")]
            print(s, e["date"], "· السلسلة", ch.get("price"), "· الحيّ", q.get("regularMarketPrice"), "منذ", round(time.time() - (q.get("regularMarketTime") or 0)), "ث · من العروض", round(im[0], 2) if im else None, "· الفارق عند السعر", w)
        if k < 2:
            await asyncio.sleep(22)
asyncio.run(main())

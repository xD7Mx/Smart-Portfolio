#!/usr/bin/env python3
"""كاشفُ D1197 — قراءةٌ فقط: أيتطابق سعرُ القائمة وسعرُ الرسم على الخادم الحيّ؟ أسعارُ سوقٍ عامّةٌ لرموزٍ ثابتة، لا شيءَ من بيانات المحفظة.
يقرأ لكلّ رمزٍ ثلاثَ مرّاتٍ بفاصل ستّ ثوانٍ: ما تعطيه القائمةُ (‏get_prices) وما يعطيه الرسمُ (‏live) والفرقَ بينهما.
"""
import asyncio
import sys
import time

sys.path.insert(0, "/app")
SA, US = ["2222.SR", "1120.SR", "2010.SR", "7010.SR", "8030.SR", "^TASI.SR"], ["AAPL", "NVDA", "SPY", "^GSPC", "BTC-USD"]


async def main():
    from app.services import live_quote as LQ, tadawul_market as TM
    from app.services.market_data import market_service as M
    worst = 0.0
    for k in range(3):
        t = time.monotonic()
        lst = await M.get_prices(SA + US)
        t1 = time.monotonic() - t
        out = []
        for s in SA + US:
            one, a = await LQ.live(s) or {}, (lst.get(s) or {}).get("price")
            b = one.get("price")
            if a and b:
                worst = max(worst, abs(a - b) / b * 100)
            out.append(f"{s} {a}|{b}")
        print(f"{k + 1}) القائمة|الرسم · {t1:.2f}ث · عمرُ لقطة «تداول» {TM.age_seconds()}ث :: " + " · ".join(out))
        await asyncio.sleep(6)
    brd = await LQ.board(US) if hasattr(LQ, "board") else None
    print("لوحةُ الأسعار:", "—" if brd is None else f"{len(brd['q'])}/{len(US)} · السوق الأمريكيّ {brd['us']}")
    print(f"أكبرُ فرقٍ بين القائمة والرسم: {worst:.3f}%")
    print("سليم ✔" if worst < 0.15 else "مختلف ✖")


asyncio.run(main())

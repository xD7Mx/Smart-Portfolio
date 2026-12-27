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
        one = {s: (await LQ.live(s) or {}).get("price") for s in SA + US}
        again = await M.get_prices(SA + US)          # السعرُ يتحرّك أثناء القراءة: يُقارَن الرسمُ بأقرب قراءتَي القائمة قبله وبعده
        out = []
        for s in SA + US:
            a, z, b = (lst.get(s) or {}).get("price"), (again.get(s) or {}).get("price"), one[s]
            if b and (a or z):
                worst = max(worst, min(abs(x - b) for x in (a, z) if x) / b * 100)
            out.append(f"{s} {z or a}|{b}")
        print(f"{k + 1}) القائمة|الرسم · {t1:.2f}ث · عمرُ لقطة «تداول» {TM.age_seconds()}ث :: " + " · ".join(out))
        await asyncio.sleep(6)
    brd = await LQ.board(US) if hasattr(LQ, "board") else None
    print("القائمةُ والمؤشّر: خدمةُ «تداول» لتاسي تجيب بـ", (await TM.index_quote() or {}).get("price"))
    print("لوحةُ الأسعار:", "—" if brd is None else f"{len(brd['q'])}/{len(US)} · السوق الأمريكيّ {brd['us']}")
    print(f"أكبرُ فرقٍ بين القائمة والرسم: {worst:.3f}%")
    print("سليم ✔" if worst < 0.05 else "مختلف ✖")


asyncio.run(main())

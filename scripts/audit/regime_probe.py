#!/usr/bin/env python3
"""‏D1024 كاشفٌ للقراءة وحدها: اتّجاهُ السوق (‏SPY · ‏QQQ) في فترة عيّنة الصفقات غير الاعتيادية — هل تفوّقُ البيع على الشراء طبيعةٌ أم
حالةُ سوقٍ هابطة؟ وتوزيعُ التنبيهات على أيامها. لا يكتب شيئاً."""
import asyncio
import sys
from collections import Counter
from datetime import datetime, timezone

sys.path.insert(0, "/app")
from app.services.market_data import market_service as M  # noqa: E402
from app.services import uoa  # noqa: E402


def d(b):
    t = b.get("time")
    return datetime.fromtimestamp(t, tz=timezone.utc).date().isoformat() if isinstance(t, (int, float)) else str(t)[:10]


async def main():
    al = uoa.load().get("alerts") or []
    days = sorted({a["date"] for a in al})
    print("أيامُ التنبيهات:", days[0] if days else None, "→", days[-1] if days else None, "· عدد", len(days))
    c = Counter(a["date"] for a in al)
    print("التوزيع:", dict(sorted(c.items())))
    for s in ("SPY", "QQQ", "IWM"):
        bars = await M.get_bars(s, "1d") or []
        bars = [b for b in bars if days and d(b) >= days[0]]
        if bars:
            print(f"{s}: من {bars[0].get('close')} ({d(bars[0])}) إلى {bars[-1].get('close')} ({d(bars[-1])}) · التغيّر {round((bars[-1]['close'] / bars[0]['close'] - 1) * 100, 2)}٪"
                  f" · أعلى {max(b['high'] for b in bars)} · أدنى {min(b['low'] for b in bars)}")
            print("   ", [(d(b)[5:], round(b['close'], 1)) for b in bars][-25:])

asyncio.run(main())

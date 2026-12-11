#!/usr/bin/env python3
"""‏D1016 كاشفٌ للقراءة وحدها: هل يحفظ المصدرُ تاريخَ عقود الخيارات المنتهية (يوميّاً وداخلَ اليوم) فتُملأ لوحةُ الصفقات غير
الاعتيادية من الماضي؟ يبني رموزَ عقودٍ لآجالٍ مضت (جُمَع الشهرين الماضيين) حول سعر السهم قبلها، ويقرأ شموعَها. لا يكتب شيئاً."""
import asyncio
import sys
from datetime import date, timedelta

sys.path.insert(0, "/app")
from app.services.market_data import market_service as M   # noqa: E402


def occ(sym, d, cp, k):
    return f"{sym}{d.strftime('%y%m%d')}{cp}{int(round(k * 1000)):08d}"


async def bars(s, tf):
    try:
        return await asyncio.wait_for(M.get_bars(s, tf), 40) or []
    except Exception as e:                         # noqa: BLE001
        return f"تعذّر {type(e).__name__}"


async def main():
    today = date(2026, 12, 11)
    fridays = [today - timedelta(days=(today.weekday() - 4) % 7 + 7 * i) for i in range(0, 10)]
    for sym, step in (("ORCL", 5), ("NVDA", 5), ("SPY", 5), ("TSLA", 10)):
        d1 = await bars(sym, "1d")
        closes = {str(b.get("time"))[:10]: b.get("close") for b in (d1 if isinstance(d1, list) else [])}
        print(f"══ {sym} · يوميّ السهم {len(closes)} شمعة")
        for f in fridays:
            ref = [v for k, v in sorted(closes.items()) if k <= (f - timedelta(days=7)).isoformat()]
            if not ref:
                continue
            k = round(ref[-1] / step) * step
            for cp in ("C", "P"):
                c = occ(sym, f, cp, k)
                d = await bars(c, "1d")
                h = await bars(c, "1h")
                m5 = await bars(c, "5m")
                def rng(x):
                    if not isinstance(x, list) or not x:
                        return str(x) if isinstance(x, str) else "0"
                    vol = sum((b.get("volume") or 0) for b in x)
                    return f"{len(x)} [{str(x[0].get('time'))[:16]} → {str(x[-1].get('time'))[:16]}] حجم {vol}"
                print(f"  {c}: 1d {rng(d)} · 1h {rng(h)} · 5m {rng(m5)}")
            await asyncio.sleep(0.3)

asyncio.run(main())

"""‏H071 — هل يُسعَّر XSPBW في ربع الساعة بعد الإغلاق (16:00–16:15 بتوقيت نيويورك)، حين يشتري «النطاق اليوميّ»؟ قراءةٌ وحدها من تاريخ
البوّابة لجلسة أمس: طلبُ وعرضُ كلّ دقيقةٍ لعقود أجل اليوم، ومعها أوّلُ جلسة اليوم — وما لا يصل يُقال."""
import asyncio
import datetime as dt
from collections import defaultdict
from zoneinfo import ZoneInfo

from ib_async import IB, Contract, Index

NY = ZoneInfo("America/New_York")


async def main():
    ib, errs = IB(), defaultdict(int)
    ib.errorEvent += lambda r, code, msg, c=None: errs.__setitem__((code, str(msg)[:60]), errs[(code, str(msg)[:60])] + 1) if code not in (2104, 2106, 2107, 2108, 2158, 2119) else None
    await ib.connectAsync("127.0.0.1", 4002, clientId=93, timeout=20, readonly=True)
    now = dt.datetime.now(NY)
    today = now.strftime("%Y%m%d")
    x = Index("XSP", "CBOE", "USD")
    await ib.qualifyContractsAsync(x)
    b = await asyncio.wait_for(ib.reqHistoricalDataAsync(x, "", "2 D", "5 mins", "TRADES", True, 2), 60)
    prev = [q for q in b if q.date.astimezone(NY).strftime("%Y%m%d") < today]
    spot = prev[-1].close
    print("إغلاقُ أمس", spot, "· آخرُ سعرٍ اليوم", b[-1].close, b[-1].date.astimezone(NY).strftime("%H:%M"))
    ds = await asyncio.wait_for(ib.reqContractDetailsAsync(Contract(secType="OPT", symbol="XSPBW", exchange="CBOE", currency="USD", lastTradeDateOrContractMonth=today)), 60)
    have = {(d.contract.strike, d.contract.right): d.contract for d in ds}
    pick = [have[k] for k in [(float(round(spot * (1 + m))), "C") for m in (-.012, -.008, -.006, -.005, -.004, 0)] + [(float(round(spot * (1 + m))), "P") for m in (0, .003, .004, .006, .008)] if k in have]
    n = 0
    for c in pick:
        try:
            h = await asyncio.wait_for(ib.reqHistoricalDataAsync(c, "", "2 D", "1 min", "BID_ASK", False, 2), 60)
        except Exception as e:                                   # noqa: BLE001
            print(c.strike, c.right, "✘", type(e).__name__)
            continue
        rows = [(q.date.astimezone(NY), q.open, q.close) for q in h or []]
        y = [(t, bi, a) for t, bi, a in rows if t.strftime("%Y%m%d") < today]
        aft = [(t, bi, a) for t, bi, a in y if 960 <= t.hour * 60 + t.minute < 976]
        end = [(t, bi, a) for t, bi, a in y if 950 <= t.hour * 60 + t.minute < 960]
        td = [(t, bi, a) for t, bi, a in rows if t.strftime("%Y%m%d") == today and t.hour * 60 + t.minute >= 570]
        f = lambda v: " ".join(f"{t:%H:%M} {bi:.2f}/{a:.2f}" for t, bi, a in v)   # noqa: E731
        n += len([1 for _, bi, a in aft if 0 < a <= 1])
        print(f"{c.strike:g}{c.right} ({c.strike / spot * 100 - 100:+.2f}%) · قبل الإغلاق {f(end[-2:])} · بعده ({len(aft)}) {f(aft[::4])} · اليوم {f(td[:1] + td[-1:])}")
        await asyncio.sleep(.4)
    print("دقائقُ بعد الإغلاق التي فيها عرض:", n, "· أخطاء", dict(list(errs.items())[:4]))
    ib.disconnect()


asyncio.run(main())

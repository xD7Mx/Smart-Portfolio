"""‏D1258 — سعرُ عقد المضاربة اليومية كما يقوله الوسيطُ الآن، وكم يتأخّر: قراءةٌ وحدها بعميلٍ مستقلّ.

لعقدَي الجلسة القادمة عند السعر على SPY وQQQ: الطلبُ والعرضُ ونوعُ السعر (١ مباشر · ٣ و٤ متأخّر) ستَّ مرّاتٍ في دقيقتين، ومعها السهمُ نفسُه.
وصفقاتُ الدقيقة من تاريخه تُطبع للمقابلة: أيُّ دقيقةٍ تطابق السعرَ المتأخّر.
"""
import asyncio
import datetime as dt
import math
from zoneinfo import ZoneInfo

from ib_async import IB, Option, Stock

NY = ZoneInfo("America/New_York")
errs: dict = {}


def note(reqId, code, msg, contract=None):
    if code not in (2104, 2106, 2107, 2108, 2158, 2119):
        errs[code] = str(msg)[:90]


v = lambda x: f"{x:.2f}" if isinstance(x, (int, float)) and math.isfinite(x) and x > 0 else "—"      # noqa: E731


async def main():
    ib = IB()
    ib.errorEvent += note
    await ib.connectAsync("127.0.0.1", 4002, clientId=96, timeout=20, readonly=True)
    ib.reqMarketDataType(4)
    st = [Stock(s, "SMART", "USD") for s in ("SPY", "QQQ")]
    await ib.qualifyContractsAsync(*st)
    ts = [ib.reqMktData(c, "", False, False) for c in st]
    await asyncio.sleep(5)
    day, cs = dt.datetime.now(NY).date() + dt.timedelta(days=1), []
    for c, t in zip(st, ts):
        px = next((x for x in (t.last, t.bid, t.close) if v(x) != "—"), None)
        print(c.symbol, "السهم", v(t.bid), v(t.ask), "آخر", v(t.last), "النوع", t.marketDataType)
        for k in range(5) if px else ():
            e = (day + dt.timedelta(days=k)).strftime("%Y%m%d")
            o = [Option(c.symbol, e, float(round(px)), r, "SMART", multiplier="100", currency="USD") for r in "CP"]
            await asyncio.wait_for(ib.qualifyContractsAsync(*o), 20)
            if all(x.conId for x in o):
                cs += o
                break
    ts = [(c, ib.reqMktData(c, "", False, False)) for c in cs]
    for _ in range(6):
        await asyncio.sleep(20)
        print(dt.datetime.now(NY).strftime("%H:%M:%S"), " · ".join(f"{c.symbol} {c.right}{c.strike:g} {v(t.bid)}/{v(t.ask)} آخر {v(t.last)} نوع {t.marketDataType}" for c, t in ts), flush=True)
    for c in cs[:2]:
        b = await asyncio.wait_for(ib.reqHistoricalDataAsync(c, "", "2400 S", "1 min", "BID_ASK", True, 2), 40)
        print(c.symbol, c.right, c.strike, "بالدقيقة (متوسّطُ الطلب/متوسّطُ العرض):", " ".join(f"{x.date.astimezone(NY):%H:%M}={x.open:.2f}/{x.close:.2f}" for x in b[-30:]))
    print("رسائل:", errs)
    ib.disconnect()


asyncio.run(main())

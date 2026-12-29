"""‏H253 — قراءةٌ وحدها: طلبُ وعرضُ «عقد الغد» (‏XSPBW) في دقائق إغلاق آخر جلسة، ومعه عقودُ SPY للأجل نفسِه — دون انتظار الأرشيف (‏D1210).

    docker exec -i sp_ibgw python - < scripts/ops/ibkr_binary_close.py | docker exec -i sp_backend python /app/scripts/ops/binary_ladder.py

يُخرج ما وصل بصيغة الأرشيف نفسِها، فيقرؤه ‏binary_ladder.py كما يقرأ ملفَّ اليوم. وعميلُه مستقلٌّ لا أوامرَ معه، ولا يطبع رقمَ حساب.
"""
import asyncio
import datetime as dt
import sys
from zoneinfo import ZoneInfo

from ib_async import IB, Contract, Index, Option, Stock

NY = ZoneInfo("America/New_York")
errs: dict = {}


def note(reqId, code, msg, contract=None):
    if code not in (2104, 2106, 2107, 2108, 2158, 2119):
        errs[code, str(msg)[:70]] = errs.get((code, str(msg)[:70]), 0) + 1


def log(*a):
    print(*a, file=sys.stderr, flush=True)


async def main():
    ib, out = IB(), ["sym,exp,strike,right,what,t,o,h,l,c"]
    ib.errorEvent += note
    await ib.connectAsync("127.0.0.1", 4002, clientId=94, timeout=20, readonly=True)
    now, x, spy = dt.datetime.now(NY), Index("XSP", "CBOE", "USD"), Stock("SPY", "SMART", "USD")
    await ib.qualifyContractsAsync(x, spy)

    async def bars(c, size, what, rth):
        try:
            return await asyncio.wait_for(ib.reqHistoricalDataAsync(c, "", "2 D", size, what, rth, 2), 45) or []
        except Exception as e:                                   # noqa: BLE001
            errs[0, type(e).__name__] = errs.get((0, type(e).__name__), 0) + 1
            return []
    five = await bars(x, "5 mins", "TRADES", True)
    days = sorted({b.date.astimezone(NY).date() for b in five})
    if days and days[-1] == now.date() and now.hour * 60 + now.minute < 976:      # جلسةُ اليوم لم تُغلق ⇐ التي قبلها
        days.pop()
    if not days:
        log("لم تصل شموعُ المؤشّر", errs); return
    day = days[-1]
    at = lambda b: b.date.astimezone(NY)                          # noqa: E731
    mine = [b for b in five if at(b).date() == day]
    spot = next((b.open for b in mine if at(b).strftime("%H:%M") == "15:55"), mine[-1].close)
    out += [f"XSP,,,,TRADES,{int(b.date.timestamp())},{b.open},{b.high},{b.low},{b.close}" for b in mine]
    ds = []
    for m in sorted({day.strftime("%Y%m"), (day + dt.timedelta(days=6)).strftime("%Y%m")}):
        try:
            ds += await asyncio.wait_for(ib.reqContractDetailsAsync(Contract(secType="OPT", symbol="XSPBW", exchange="CBOE", currency="USD", lastTradeDateOrContractMonth=m)), 60)
        except Exception as e:                                   # noqa: BLE001
            errs[0, type(e).__name__] = 1
    own = day.strftime("%Y%m%d")
    exp = min((d.contract.lastTradeDateOrContractMonth for d in ds if d.contract.lastTradeDateOrContractMonth > own), default=None)
    if not exp:
        log("لا أجلَ بعد", own, errs); return
    bins = sorted((d.contract for d in ds if d.contract.lastTradeDateOrContractMonth == exp and d.contract.right == "C" and float(d.contract.strike).is_integer() and -.016 <= d.contract.strike / spot - 1 <= 0),
                  key=lambda c: abs(c.strike / spot - .993))[:10]
    s5 = [b for b in await bars(spy, "5 mins", "TRADES", True) if at(b).date() == day]
    base = next((b.open for b in s5 if at(b).strftime("%H:%M") == "15:55"), s5[-1].close if s5 else spot)
    opts = [Option("SPY", exp, float(k), "P", "SMART", tradingClass="SPY") for k in range(int(base * .982), int(base) + 4)]
    opts += [Option("SPY", exp, float(k), "C", "SMART", tradingClass="SPY") for k in range(int(base) - 2, int(base) + 3)]
    opts = [o for o in await ib.qualifyContractsAsync(*opts) if o and o.conId]
    sem = asyncio.Semaphore(5)

    async def one(c, name, rth):
        async with sem:
            bs = await bars(c, "1 min", "BID_ASK", rth)
        keep = [b for b in bs if at(b).date() == day and 840 <= at(b).hour * 60 + at(b).minute < 976]
        out.extend(f"{name},{exp},{c.strike:g},{c.right},BID_ASK,{int(b.date.timestamp())},{b.open},{b.high},{b.low},{b.close}" for b in keep)
        return len(keep)
    n = await asyncio.gather(*(one(c, "XSPBW", False) for c in bins), *(one(o, "SPY", True) for o in opts))
    ib.disconnect()
    log(f"جلسةُ {day} · أجلُ {exp} · المؤشّرُ عند 15:55 {spot} · عقودُ الغد {len(bins)} وعقودُ SPY {len(opts)} · الشموع {sum(n)} · أخطاء {dict(list(errs.items())[:4])}")
    print("\n".join(out))


asyncio.run(main())

"""‏H068 · ‏H079 (المالك 2026-12-22: «أهدافٌ يومية… وسّع مداركك لكامل عقود السوق الأمريكي») — أيُّ عقود «نعم أو لا» اليوميّة تعرضها IBKR لهذا الحساب؟

كلُّها تدفع مبلغاً ثابتاً أو لا شيء (الخسارةُ محدَّدةٌ بثمن العقد، بلا هامش). ثبت منها ‏Cboe الثنائيّ على XSP (‏XSPBW). ويذكر سجلُّ IBKR نوعاً
مستقلّاً (‏EC) على ES وNQ وRTY وYM وبيتكوين وإيثر، وبورصتَي KALSHI وFORECASTX — والطلبُ به مرفوض («Unsupported type»)، فتُقرأ أصنافُها
وآجالُها من سجلّ الآجال نفسِه (‏reqSecDefOptParams) ثمّ تُطلب بصنفها. قراءةٌ وحدها: لا أمرَ يُرسَل، ولا رقمَ حسابٍ ولا سرّ.
"""
import asyncio
import datetime as dt
from zoneinfo import ZoneInfo

from ib_async import IB, Contract

NY = ZoneInfo("America/New_York")
errs: list = []
f = lambda x: None if x is None or x != x or x == -1 else x      # noqa: E731


def note(reqId, code, msg, contract=None):
    if code not in (2104, 2106, 2107, 2108, 2158, 2119, 10090, 10167):
        errs.append((code, str(msg)[:110]))


async def safe(coro, sec=20):
    errs.clear()
    try:
        return await asyncio.wait_for(coro, sec) or []
    except Exception as e:                                       # noqa: BLE001
        errs.append((0, type(e).__name__))
        return []


async def main():
    ib = IB()
    ib.errorEvent += note
    await ib.connectAsync("127.0.0.1", 4002, clientId=94, timeout=20, readonly=True)
    ib.reqMarketDataType(3)
    today = dt.datetime.now(NY).strftime("%Y%m%d")
    print("══ الأسماء")
    und: dict = {}
    for q in ("KXINX", "KXNASDAQ", "KXBTCD", "KXINXU", "Event Contracts on", "Event Contracts on Gold", "Event Contracts on Bitcoin", "Bitcoin Price", "S&P 500 Index close", "Nasdaq-100 close", "Gold price", "ES", "NQ", "RTY"):
        for x in await safe(ib.reqMatchingSymbolsAsync(q), 15):
            c = x.contract
            if "EC" in (x.derivativeSecTypes or []) or c.primaryExchange in ("KALSHI", "FORECASTX"):
                und.setdefault((c.symbol, c.primaryExchange), (c, (c.description or "")[:60]))
        await asyncio.sleep(1.05)
    for (s, e), (c, d) in und.items():
        print(f"  {s}@{e} · {d} · {c.secType} {c.conId}")
    print("══ أصنافُ الآجال")
    n = 0
    for (s, e), (c, d) in und.items():
        if n >= 16:
            break
        n += 1
        rows = await safe(ib.reqSecDefOptParamsAsync(s, e if s in ("ES", "NQ", "RTY", "YM") else "", c.secType, c.conId), 15)
        rows = [r for r in rows if s not in ("ES", "NQ", "RTY", "YM") or r.tradingClass.startswith("EC") or r.multiplier in ("1", "20", "100")]
        for r in rows[:4]:
            ex = sorted(x for x in r.expirations if x >= today)
            ks = sorted(r.strikes)
            print(f"  {s}@{e} · {r.exchange} صنف {r.tradingClass} مضاعف {r.multiplier} · آجال {ex[:5]} ({len(ex)}) · درجات {len(ks)} {ks[:2]}…{ks[-2:]}")
        if not rows:
            print(f"  {s}@{e} ⇐ لا صنف {errs[:1]}")
    print("══ العقودُ بأسعارها")
    done = 0
    for (s, e), (c, d) in und.items():
        if done >= 6:
            break
        for st in ("OPT", "FOP"):
            ds = await safe(ib.reqContractDetailsAsync(Contract(secType=st, symbol=s, exchange=e, currency="USD", lastTradeDateOrContractMonth=today if e == "CME" else "")), 20)
            if s in ("ES", "NQ", "RTY", "YM"):
                ds = [x for x in ds if (x.contract.tradingClass or "").startswith("EC")]
            if not ds:
                print(f"  {s}@{e} {st} ⇐ 0 {errs[:1]}")
                continue
            done += 1
            cs = [x.contract for x in ds]
            ex = sorted({x.lastTradeDateOrContractMonth for x in cs if x.lastTradeDateOrContractMonth >= today})
            print(f"  {s}@{e} {st} ⇐ {len(cs)} · {ds[0].longName} · صنف {sorted({x.tradingClass for x in cs})[:4]} · مضاعف {sorted({x.multiplier for x in cs})[:3]} · آجال {ex[:6]}")
            near = sorted((x for x in cs if ex and x.lastTradeDateOrContractMonth == ex[0]), key=lambda x: (x.strike, x.right))
            for x in near[len(near) // 2 - 3: len(near) // 2 + 3]:
                t = ib.reqMktData(x, "", False, False)
                await asyncio.sleep(1.5)
                ib.cancelMktData(x)
                print(f"       {x.lastTradeDateOrContractMonth} {x.strike:g}{x.right} · طلب {f(t.bid)} ×{f(t.bidSize)} · عرض {f(t.ask)} ×{f(t.askSize)} · آخر {f(t.last)} · إغلاق {f(t.close)}")
            break
    ib.disconnect()


asyncio.run(main())

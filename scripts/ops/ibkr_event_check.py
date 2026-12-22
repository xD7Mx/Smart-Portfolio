"""‏H068 · ‏H078 (المالك 2026-12-22: «أهدافٌ يومية… وسّع مداركك لكامل عقود السوق الأمريكي») — أيُّ عقود «نعم أو لا» اليوميّة تعرضها IBKR لهذا الحساب؟

كلُّها تدفع مبلغاً ثابتاً أو لا شيء (الخسارةُ محدَّدةٌ بثمن العقد، بلا هامش). ثبت منها ‏Cboe الثنائيّ على XSP (‏XSPBW). وكان فحصُ عقود CME
بنوعٍ لا تُعرَف به (‏FOP)، وسجلُّ IBKR نفسُه يذكر لها نوعاً مستقلّاً: ‏EC — فيُعاد الفحصُ به على كلّ مؤشّرٍ وسلعة.
يطبع: الآجالَ والدرجاتِ والمضاعف، والطلبَ والعرض، والعمولةَ والقبولَ أو سببَ الرفض («ماذا لو» لا يُرسَل). لا رقمَ حسابٍ ولا سرّ.
"""
import asyncio
import datetime as dt
from zoneinfo import ZoneInfo

from ib_async import IB, Contract, LimitOrder

NY = ZoneInfo("America/New_York")
errs: list = []


def note(reqId, code, msg, contract=None):
    if code not in (2104, 2106, 2107, 2108, 2158, 2119, 10090, 10167):
        errs.append((code, str(msg)[:160]))


async def details(ib, sec=25, **kw):
    errs.clear()
    try:
        return await asyncio.wait_for(ib.reqContractDetailsAsync(Contract(**kw)), sec) or []
    except Exception as e:                                       # noqa: BLE001
        errs.append((0, type(e).__name__))
        return []


async def main():
    ib = IB()
    ib.errorEvent += note
    await ib.connectAsync("127.0.0.1", 4002, clientId=94, timeout=20, readonly=True)
    ib.reqMarketDataType(3)
    today = dt.datetime.now(NY).strftime("%Y%m%d")
    names: dict = {}
    print("══ ما يذكر له السجلُّ عقودَ «نعم أو لا» (EC)")
    for q in ("ES", "NQ", "E-mini Russell 2000", "RTY", "YM", "GC", "CL", "BTC", "Kalshi", "Event Contract"):
        try:
            m = await asyncio.wait_for(ib.reqMatchingSymbolsAsync(q), 15) or []
        except Exception as e:                                   # noqa: BLE001
            print("  ", q, type(e).__name__)
            m = []
        for x in m:
            if "EC" in (x.derivativeSecTypes or []) or x.contract.secType == "EC":
                names[(x.contract.symbol, x.contract.primaryExchange)] = (x.contract.secType, (x.contract.description or "")[:50])
        await asyncio.sleep(1.05)
    for k, v in names.items():
        print("  ", *k, v)
    print("══ العقودُ نفسُها")
    for (sym, exch), _ in list(names.items())[:12]:
        ds = await details(ib, secType="EC", symbol=sym, exchange=exch, currency="USD")
        print(f"  {sym}@{exch} EC ⇐ {len(ds)}", errs[:2])
        if not ds:
            continue
        cs = [d.contract for d in ds]
        ex = sorted({c.lastTradeDateOrContractMonth for c in cs if c.lastTradeDateOrContractMonth >= today})
        d = ds[0]
        print(f"     {d.longName} · الآجال {ex[:8]} · الأصناف {sorted({c.tradingClass for c in cs})[:5]} · المضاعف {sorted({c.multiplier for c in cs})[:4]} · أقلُّ تغيّر {d.minTick}"
              f" · {(d.contract.localSymbol or '')[:40]} · الحقوق {sorted({c.right for c in cs})}")
        near = [c for c in cs if c.lastTradeDateOrContractMonth == (ex[0] if ex else "")]
        ks = sorted({c.strike for c in near})
        if not ks:
            continue
        mid = ks[len(ks) // 2]
        for c in [c for c in near if abs(ks.index(c.strike) - ks.index(mid)) <= 2][:8]:
            t = ib.reqMktData(c, "", False, False)
            await asyncio.sleep(2)
            ib.cancelMktData(c)
            f = lambda x: None if x is None or x != x or x == -1 else x      # noqa: E731
            print(f"       {c.lastTradeDateOrContractMonth} {c.strike:g}{c.right} · طلب {f(t.bid)} ×{f(t.bidSize)} · عرض {f(t.ask)} ×{f(t.askSize)} · آخر {f(t.last)} · إغلاق {f(t.close)}")
        o = LimitOrder("BUY", 1, 0.5)
        o.tif = "DAY"
        errs.clear()
        try:
            s = await asyncio.wait_for(ib.whatIfOrderAsync(near[0], o), 12)
            print("       ماذا لو:", getattr(s, "status", None), getattr(s, "commission", None), errs[:2])
        except Exception as e:                                   # noqa: BLE001
            print("       ماذا لو:", type(e).__name__, errs[:2])
    ib.disconnect()


asyncio.run(main())

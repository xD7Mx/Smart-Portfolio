"""‏H068 (المالك 2026-12-22: «أهدافٌ يومية… وسّع مداركك لكامل عقود السوق الأمريكي») — هل تعرض IBKR لهذا الحساب عقوداً صغيرةَ الوحدة تنتهي كلَّ يوم؟ سؤالٌ بلا أمر.

ثلاثُ عائلات، كلُّها تدفع مبلغاً ثابتاً أو لا شيء (الخسارةُ محدَّدةٌ بثمن العقد، بلا هامش):
  ١ ‏Cboe الثنائيّ على XSP (‏XSPBW · ‏XSPBX): ‏100$
  ٢ ‏CME اليوميّ على العقود المستقبليّة (‏ECES · ‏ECNQ …): ‏100$
  ٣ ‏ForecastEx: دولارٌ واحد
يطبع: أمعروفٌ العقدُ هنا؟ وآجالَه ودرجاتِه، والطلبَ والعرض، والعمولةَ والقبولَ أو سببَ الرفض («ماذا لو» لا يُرسَل). لا رقمَ حسابٍ ولا رصيد.
"""
import asyncio
import datetime as dt
from zoneinfo import ZoneInfo

from ib_async import IB, Contract, LimitOrder

NY = ZoneInfo("America/New_York")
errs: list = []


def note(reqId, code, msg, contract=None):
    if code not in (2104, 2106, 2107, 2108, 2158, 2119):
        errs.append((code, str(msg)[:200]))


async def details(ib, sec=40, **kw):
    errs.clear()
    try:
        return await asyncio.wait_for(ib.reqContractDetailsAsync(Contract(**kw)), sec) or []
    except Exception as e:                                       # noqa: BLE001
        errs.append((0, type(e).__name__))
        return []


async def quote(ib, c):
    t = ib.reqMktData(c, "", False, False)
    await asyncio.sleep(3.5)
    ib.cancelMktData(c)
    f = lambda x: None if x is None or x != x or x == -1 else x      # noqa: E731
    return f"طلب {f(t.bid)} ×{f(t.bidSize)} · عرض {f(t.ask)} ×{f(t.askSize)} · آخر {f(t.last)} · إغلاق {f(t.close)}"


async def whatif(ib, c, q, lmt):
    errs.clear()
    o = LimitOrder("BUY", q, lmt)
    o.tif = "DAY"
    try:
        s = await asyncio.wait_for(ib.whatIfOrderAsync(c, o), 20)
    except Exception as e:                                       # noqa: BLE001
        return f"لا جواب ({type(e).__name__}) · {errs[:3]}"
    return f"الحال {getattr(s, 'status', None)} · العمولة {[getattr(s, k, None) for k in ('commission', 'minCommission', 'maxCommission')]} · {str(getattr(s, 'warningText', '') or '')[:200]} · {errs[:3]}"


async def show(ib, nm, ds, px, lim, step=1.0):
    today = dt.datetime.now(NY).strftime("%Y%m%d")
    cs = [d.contract for d in ds]
    ex = sorted({c.lastTradeDateOrContractMonth for c in cs if c.lastTradeDateOrContractMonth >= today})
    print(f"  {nm}: {len(cs)} عقداً · الآجال {ex[:10]} · الأصناف {sorted({c.tradingClass for c in cs})[:6]} · المضاعف {sorted({c.multiplier for c in cs})[:4]}")
    if ds:
        d = ds[0]
        print("   ", d.longName, "·", d.validExchanges[:60], "· أقلُّ تغيّر", d.minTick, "· الساعات", (d.tradingHours or "")[:110], "·", (d.contract.localSymbol or "")[:40])
    if not (ex and px):
        return
    for e in ex[:2]:
        ks = sorted({c.strike for c in cs if c.lastTradeDateOrContractMonth == e})
        near = sorted(sorted(ks, key=lambda k: abs(k / px - 0.99))[:3])
        print(f"    {e}: درجات {len(ks)} من {ks[0]} إلى {ks[-1]} · قرب 1% دون السعر {near}")
        for k in near[:2]:
            for r in ("C", "P"):
                c = next((c for c in cs if c.lastTradeDateOrContractMonth == e and c.strike == k and c.right == r), None)
                if c:
                    print(f"      {k:g}{r} · {await quote(ib, c)}")
        c = next((c for c in cs if c.lastTradeDateOrContractMonth == e and c.strike == near[0] and c.right == "C"), None)
        if c:
            print("      ماذا لو:", await whatif(ib, c, 1, lim))


async def main():
    ib = IB()
    ib.errorEvent += note
    await ib.connectAsync("127.0.0.1", 4002, clientId=94, timeout=20, readonly=True)
    ib.reqMarketDataType(4)
    print("══ البحثُ بالاسم")
    for q in ("S&P 500", "SPX", "US 500", "Nasdaq 100", "FORECASTX", "XSPBW"):
        errs.clear()
        try:
            m = await asyncio.wait_for(ib.reqMatchingSymbolsAsync(q), 20) or []
        except Exception as e:                                   # noqa: BLE001
            m = []
            errs.append((0, type(e).__name__))
        hit = [(x.contract.symbol, x.contract.secType, x.contract.primaryExchange, x.derivativeSecTypes, (x.contract.description or "")[:40]) for x in m]
        print(f"  «{q}»:", [h for h in hit if "FORECAST" in (h[2] or "") or "EC" in (h[3] or []) or h[1] in ("IND", "EC")][:8] or hit[:4], errs[:1])
        await asyncio.sleep(1.1)
    print("══ ١ ‏Cboe الثنائيّ")
    day = (dt.datetime.now(NY) + dt.timedelta(days=1)).strftime("%Y%m")
    for kw in ({"symbol": "XSP", "tradingClass": "XSPBW"}, {"symbol": "XSP", "tradingClass": "XSPBX"}, {"symbol": "XSPBW"}, {"symbol": "XSPBX"}):
        for ex in ("CBOE", "SMART"):
            ds = await details(ib, secType="OPT", exchange=ex, currency="USD", lastTradeDateOrContractMonth=day, **kw)
            print("  ", kw, ex, "⇐", len(ds), errs[:1])
            if ds:
                await show(ib, "الثنائيّ", ds, 734.9, 0.85)
                break
    print("══ ٢ ‏CME اليوميّ")
    fut = await details(ib, secType="CONTFUT", symbol="ES", exchange="CME", currency="USD")
    print("  العقدُ المستقبليّ:", [(d.contract.localSymbol, d.contract.multiplier) for d in fut][:2], errs[:1])
    for sym, cl, px in (("ES", "ECES", 7400.0), ("NQ", "ECNQ", None)):
        ds = await details(ib, 60, secType="FOP", symbol=sym, exchange="CME", currency="USD", tradingClass=cl)
        print("  ", cl, "⇐", len(ds), errs[:2])
        if ds:
            await show(ib, cl, ds, px, 85.0)
    print("══ ٣ ‏ForecastEx")
    for sym in ("SPX", "SPXD", "ES", "US500", "SP500", "NDX", "FF"):
        ds = await details(ib, 30, secType="OPT", symbol=sym, exchange="FORECASTX", currency="USD")
        print("  ", sym, "⇐", len(ds), errs[:1])
        if ds:
            await show(ib, sym, ds, 7349.0 if sym != "FF" else None, 0.85)
    ib.disconnect()


asyncio.run(main())

"""سؤالُ المالك 2026-12-21: «ألا يوفّرها IBKR الموجودُ لدينا؟» — امتحانٌ للقراءة وحدها: ما تعطيه بوّابةُ الحساب التجريبيّ من تاريخ الأسعار.

يُشغَّل داخل حاوية البوّابة (‏sp_ibgw) بعميلٍ مستقلٍّ للقراءة وحدها، فلا يمسّ الوسيطَ ولا الأوامر:
  ١ SPY: أقدمُ تاريخٍ متاح، وشموعُ الدقيقة ليومين والخمس دقائق لشهر والساعة لسنة
  ٢ عقدُ SPY عند السعر لأجل أقرب أجلٍ قائم (شراءٌ وبيع): شموعُ الدقيقة لليوم — صفقاتٌ ومنتصفٌ وطلبٌ وعرض
  ٣ عقدٌ منتهٍ (آخرُ جمعةٍ مضت): هل يُعطى تاريخُه — وهو ما يحتاجه قياسُ سنتين
لا يُطبع رقمُ الحساب ولا شيءٌ من بيانات الدخول.
"""
import asyncio
import datetime as dt

from ib_async import IB, Option, Stock

errs: list = []


def note(reqId, code, msg, contract=None):
    if code not in (2104, 2106, 2107, 2108, 2158):              # رسائلُ اتّصالٍ عاديّة
        errs.append((code, str(msg)[:140]))


async def bars(ib, c, dur, size, what):
    errs.clear()
    try:
        b = await asyncio.wait_for(ib.reqHistoricalDataAsync(c, "", dur, size, what, True, 1), 90)
    except Exception as e:                                       # noqa: BLE001
        return f"تعذّر ({type(e).__name__})"
    if not b:
        return f"لا شموع · {errs[:2]}"
    return f"{len(b)} شمعة · {b[0].date} ← {b[-1].date} · آخرُها {b[-1].close}"


async def main():
    ib = IB()
    ib.errorEvent += note
    await ib.connectAsync("127.0.0.1", 4002, clientId=91, timeout=20, readonly=True)
    spy = Stock("SPY", "SMART", "USD")
    await ib.qualifyContractsAsync(spy)
    print("══ ١ SPY")
    try:
        head = await asyncio.wait_for(ib.reqHeadTimeStampAsync(spy, "TRADES", True, 1), 60)
        print("  أقدمُ تاريخٍ متاح:", head)
    except Exception as e:                                       # noqa: BLE001
        print("  أقدمُ تاريخ: تعذّر", type(e).__name__, errs[:2])
    for dur, size in (("2 D", "1 min"), ("1 M", "5 mins"), ("1 Y", "1 hour")):
        print(f"  {size:7s} لـ{dur}:", await bars(ib, spy, dur, size, "TRADES"))
    last = await asyncio.wait_for(ib.reqHistoricalDataAsync(spy, "", "1 D", "5 mins", "TRADES", True, 1), 60)
    px = last[-1].close if last else None
    print("══ ٢ عقدُ SPY عند السعر لأقرب أجل · السعر", px)
    chains = await asyncio.wait_for(ib.reqSecDefOptParamsAsync("SPY", "", "STK", spy.conId), 60)
    ch = next((c for c in chains if c.exchange == "SMART" and c.tradingClass == "SPY"), None) or next((c for c in chains if c.exchange == "SMART"), None)
    print("  السلاسل:", [(c.exchange, c.tradingClass, len(c.expirations), min(c.expirations) if c.expirations else None) for c in chains][:6])
    today = dt.datetime.now(dt.timezone(dt.timedelta(hours=-5))).strftime("%Y%m%d")
    exp = min((e for e in (ch.expirations if ch else []) if e >= today), default=None)
    if px and exp:
        K = min(ch.strikes, key=lambda k: abs(k - px))
        for right in ("C", "P"):
            o = Option("SPY", exp, K, right, "SMART", tradingClass="SPY")
            q = await ib.qualifyContractsAsync(o)
            if not q:
                print(f"  {right} {K:g} {exp}: لم يُعرَّف · {errs[:2]}")
                continue
            for what in ("TRADES", "MIDPOINT", "BID_ASK"):
                print(f"  {right} {K:g} {exp} {what:8s}:", await bars(ib, o, "1 D", "1 min", what))
    print("══ ٣ عقدٌ منتهٍ")
    d = dt.date.today()
    fri = d - dt.timedelta(days=(d.weekday() - 4) % 7 or 7)
    if px:
        o = Option("SPY", fri.strftime("%Y%m%d"), round(px), "C", "SMART", tradingClass="SPY")
        o.includeExpired = True
        errs.clear()
        q = await ib.qualifyContractsAsync(o)
        print(f"  {o.lastTradeDateOrContractMonth} {o.strike:g}C معرَّف: {bool(q)} · {errs[:2]}")
        if q:
            print("  شموعُ الدقيقة:", await bars(ib, o, "1 D", "1 min", "TRADES"))
    ib.disconnect()


asyncio.run(main())

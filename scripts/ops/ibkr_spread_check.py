"""‏H066 (المالك 2026-12-22: «أريد نتائج يومية وأسبوعية على الأقل») — هل يقبل حسابُ IBKR صفقةً محدَّدةَ الخسارة على XSP؟ سؤالٌ بلا أمر: «ماذا لو» لا يُرسَل.

ثلاثةُ أشكالٍ للصفقة نفسِها (يربح الحسابُ إن أغلق المؤشّرُ فوق سعر التنفيذ يومَ الانتهاء):
  ١ فارقُ شراءٍ مدفوع (شراءُ Call أدنى وبيعُ Call أعلى) — لا هامشَ له
  ٢ فارقُ بيعٍ محصَّل (بيعُ Put وشراءُ Put أدنى)
  ٣ عقدٌ ثنائيٌّ من Cboe (‏XSPBW: مئةُ دولارٍ أو لا شيء) إن كانت IBKR تعرضه
ويطبع: نوعَ الحساب (نقديٌّ أم هامش)، وأصنافَ عقود XSP، والعمولةَ والقبولَ أو سببَ الرفض، والطلبَ والعرض لكلّ ساق. لا رقمَ حسابٍ ولا رصيد.
يُشغَّل داخل حاوية البوّابة بعميلٍ مستقلٍّ للقراءة وحدها.
"""
import asyncio
import datetime as dt
from zoneinfo import ZoneInfo

from ib_async import IB, ComboLeg, Contract, Index, LimitOrder, Option

NY = ZoneInfo("America/New_York")
errs: list = []


def note(reqId, code, msg, contract=None):
    if code not in (2104, 2106, 2107, 2108, 2158):
        errs.append((code, str(msg)[:220]))


async def whatif(ib, c, side, q, lmt):
    errs.clear()
    o = LimitOrder(side, q, lmt)
    o.tif = "DAY"
    try:
        s = await asyncio.wait_for(ib.whatIfOrderAsync(c, o), 25)
    except Exception as e:                                       # noqa: BLE001
        return f"لا جواب ({type(e).__name__}) · {errs[:3]}"
    fee = [getattr(s, k, None) for k in ("commission", "minCommission", "maxCommission")]
    return f"الحال {getattr(s, 'status', None)} · العمولة {fee} · الهامشُ المضاف {getattr(s, 'initMarginChange', None)} · تنبيه {str(getattr(s, 'warningText', '') or '')[:240]} · {errs[:3]}"


async def last_quote(ib, c):
    try:
        b = await asyncio.wait_for(ib.reqHistoricalDataAsync(c, "", "2 D", "30 mins", "BID_ASK", True, 2), 40)
        return (b[-1].open, b[-1].close, b[-1].date.astimezone(NY).strftime("%m-%d %H:%M")) if b else (None, None, errs[:1])
    except Exception as e:                                       # noqa: BLE001
        return None, None, type(e).__name__


async def main():
    ib = IB()
    ib.errorEvent += note
    await ib.connectAsync("127.0.0.1", 4002, clientId=95, timeout=20, readonly=True)
    vals = {v.tag: v.value for v in ib.accountValues() if v.tag in ("AccountType", "TradingType-S", "AccountOrGroup-x", "SegmentTitle-S")}
    print("══ نوعُ الحساب:", vals)
    xsp = Index("XSP", "CBOE", "USD")
    await ib.qualifyContractsAsync(xsp)
    ch = await asyncio.wait_for(ib.reqSecDefOptParamsAsync("XSP", "", "IND", xsp.conId), 60)
    seen = {}
    for c in ch:
        seen.setdefault(c.tradingClass, set()).add(c.exchange)
    print("  أصنافُ العقود:", {k: sorted(v) for k, v in seen.items()})
    px = None
    for what, i, div in (("XSP", xsp, 1), ("SPX", Index("SPX", "CBOE", "USD"), 10)):
        await ib.qualifyContractsAsync(i)
        try:
            b = await asyncio.wait_for(ib.reqHistoricalDataAsync(i, "", "2 D", "30 mins", "TRADES", True, 2), 40)
            if b:
                px = b[-1].close / div
                print(f"  {what}: {b[-1].close} في {b[-1].date}")
                break
        except Exception as e:                                   # noqa: BLE001
            print(f"  {what}: تعذّر", type(e).__name__)
        print("  ", errs[:2])
    if not px:
        px = 734.9
        print("  يُستعمل آخرُ إغلاقٍ معروف", px)
    today = dt.datetime.now(NY).date()
    cls = next((c for c in ch if c.tradingClass == "XSP" and c.exchange == "SMART"), None) or next((c for c in ch if c.tradingClass == "XSP"), None)
    exps = sorted(e for e in cls.expirations if e > today.strftime("%Y%m%d"))[:9]
    print("  الآجالُ القريبة:", exps, "· درجاتُ التنفيذ قرب السعر:", [k for k in sorted(cls.strikes) if abs(k - px) <= 4])
    exp = exps[4] if len(exps) > 4 else exps[-1]
    k = round(px * 0.98)
    legs = {}
    for right, kk in (("P", k), ("P", k - 1), ("C", k), ("C", k - 1)):
        o = Option("XSP", exp, kk, right, "SMART", tradingClass="XSP")
        q = await ib.qualifyContractsAsync(o)
        legs[(right, kk)] = o if q else None
        print(f"  {exp} {kk}{right}:", "معرَّف" if q else f"غير معرَّف {errs[:1]}", "· الطلبُ والعرض", await last_quote(ib, o) if q else "")

    def bag(sell, buy):
        c = Contract(symbol="XSP", secType="BAG", exchange="SMART", currency="USD")
        c.comboLegs = [ComboLeg(conId=buy.conId, ratio=1, action="BUY", exchange="SMART"), ComboLeg(conId=sell.conId, ratio=1, action="SELL", exchange="SMART")]
        return c
    if all(legs.values()):
        print("══ ١ فارقُ شراءٍ مدفوع:", await whatif(ib, bag(legs[("C", k)], legs[("C", k - 1)]), "BUY", 1, 0.85))
        print("══ ٢ فارقُ بيعٍ محصَّل:", await whatif(ib, bag(legs[("P", k)], legs[("P", k - 1)]), "BUY", 1, -0.15))
        print("══ ساقٌ واحدةٌ للمقارنة (شراءُ Put):", await whatif(ib, legs[("P", k)], "BUY", 1, 3.0))
    for bc in [c for c in ch if "B" in c.tradingClass.replace("XSP", "")][:2]:
        e2 = sorted(e for e in bc.expirations if e > today.strftime("%Y%m%d"))[:6]
        ks = [x for x in sorted(bc.strikes) if abs(x / px - 1) < 0.03]
        print(f"══ ٣ ثنائيّ {bc.tradingClass} على {bc.exchange}: الآجال {e2} · الدرجات {ks[:12]}…")
        if e2 and ks:
            kk = min(ks, key=lambda z: abs(z - px * 0.98))
            o = Option("XSP", e2[min(4, len(e2) - 1)], kk, "C", bc.exchange, tradingClass=bc.tradingClass)
            q = await ib.qualifyContractsAsync(o)
            print("   ", "معرَّف" if q else f"غير معرَّف {errs[:2]}", await last_quote(ib, o) if q else "", await whatif(ib, o, "BUY", 1, 0.85) if q else "")
    for sym, exch, div in (("XND", "PHLX", 1), ("MRUT", "RUSSELL", 1), ("DJX", "CBOE", 1)):
        errs.clear()
        i = Index(sym, exch, "USD")
        q = await ib.qualifyContractsAsync(i)
        if not q:
            print(f"  {sym}: غير معرَّف {errs[:1]}")
            continue
        c2 = await asyncio.wait_for(ib.reqSecDefOptParamsAsync(sym, "", "IND", i.conId), 60)
        print(f"  {sym}: أصنافُه {sorted({c.tradingClass for c in c2})} · آجالٌ قريبة {sorted({e for c in c2 for e in c.expirations if e > today.strftime('%Y%m%d')})[:6]}")
    ib.disconnect()


asyncio.run(main())

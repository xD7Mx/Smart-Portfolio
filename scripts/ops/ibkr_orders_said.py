"""‏D1231 — قراءةٌ وحدها: كيف انتهى كلُّ أمرٍ لصقر اليومَ كما تقوله IBKR، وساعاتُ تداول «عقد الغد» ومنافذُه، وطلبُه وعرضُه وصفقاتُه دقيقةً دقيقةً قرب الإغلاق

    docker exec -i sp_ibgw python - < scripts/ops/ibkr_orders_said.py

للحساب التجريبيّ وحده، ولا يطبع رقمَ حسابٍ ولا مستخدماً.
"""
import asyncio
import datetime as dt
import sys
from zoneinfo import ZoneInfo

from ib_async import IB, Contract

NY = ZoneInfo("America/New_York")
errs: dict = {}


def note(reqId, code, msg, contract=None):
    if code not in (2104, 2106, 2107, 2108, 2158, 2119):
        errs[code, str(msg)[:90]] = errs.get((code, str(msg)[:90]), 0) + 1


async def main():
    ib = IB()
    ib.errorEvent += note
    await ib.connectAsync("127.0.0.1", 4002, clientId=93, timeout=20, readonly=True)
    if any(not a.startswith("DU") for a in ib.managedAccounts()):
        ib.disconnect()
        sys.exit("✘ للحساب التجريبيّ وحده")
    for t in sorted(await ib.reqCompletedOrdersAsync(False), key=lambda t: t.orderStatus.status):
        if not str(t.order.orderRef or "").startswith("saqr:"):
            continue
        s = getattr(t, "orderState", None) or getattr(t.order, "orderState", None)
        c = t.contract
        print("أمر", t.order.orderRef, "·", c.secType, c.localSymbol or c.symbol, c.exchange, "· حدّ", t.order.lmtPrice, "·", t.order.tif, "·", t.orderStatus.status, "·",
              *(f"{k}={v}" for o in (s, t.orderStatus, t.order) if o for k in ("completedStatus", "completedTime", "warningText", "whyHeld", "filled", "outsideRth", "auxPrice", "trailStopPrice", "trailingPercent")
                if (v := getattr(o, k, None)) not in (None, "", 0, 0.0) and not (isinstance(v, float) and v > 1e9)))
    now = dt.datetime.now(NY)
    day, k = now.date(), 734.0
    ds = await asyncio.wait_for(ib.reqContractDetailsAsync(Contract(secType="OPT", symbol="XSPBW", exchange="SMART", currency="USD", strike=k, right="C", lastTradeDateOrContractMonth=day.strftime("%Y%m"))), 60)
    ds = sorted((d for d in ds if d.contract.lastTradeDateOrContractMonth > day.strftime("%Y%m%d")), key=lambda d: d.contract.lastTradeDateOrContractMonth)
    for d in ds[:1]:
        c = d.contract
        print("العقد", c.localSymbol, c.lastTradeDateOrContractMonth, "· المنافذ", d.validExchanges, "· أصغرُ خطوة", d.minTick, "· قواعدُ السعر", d.marketRuleIds, "· المنطقة", d.timeZoneId)
        print("  ساعاتُ التداول", d.tradingHours[:260])
        print("  ساعاتُ السيولة", d.liquidHours[:260])
        print("  أنواعُ الأوامر", d.orderTypes[:400])
        for what in ("BID_ASK", "TRADES"):
            try:
                bs = await asyncio.wait_for(ib.reqHistoricalDataAsync(c, "", "1 D", "1 min", what, False, 2), 45) or []
            except Exception as e:                                # noqa: BLE001
                bs = []
                print("  ", what, type(e).__name__)
            keep = [b for b in bs if (h := b.date.astimezone(NY)).hour * 60 + h.minute >= 950]
            print("  ", what, "شموع", len(bs), "·", " · ".join(f"{b.date.astimezone(NY):%H:%M} {b.open:g}/{b.high:g}/{b.low:g}/{b.close:g}{f' ×{b.volume:g}' if what == 'TRADES' else ''}" for b in keep[:26]))
    print("أخطاء", dict(list(errs.items())[:6]))
    ib.disconnect()


asyncio.run(main())

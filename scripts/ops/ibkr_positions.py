"""‏D1181 — ما يملكه الحسابُ التجريبيُّ كما تقوله IBKR من طريقين: المراكزُ (‏reqPositions) وملخّصُ الحساب (‏portfolio) — قراءةٌ وحدها.

يُشغَّل داخل حاوية البوّابة (‏sp_ibgw) بعميلٍ مستقلّ:
    docker exec -i sp_ibgw python - < scripts/ops/ibkr_positions.py
قِيس 2026-12-25 بعد دخولٍ جديدٍ في يوم عطلة: الجسرُ يعرض «مراكز 0» وثلاثُ عمليّاتٍ من الامتحان مفتوحة إلى 28 ديسمبر. فأيُّ الطريقين صادق؟
‏D1211 (المالك 2026-12-29: «الان انا انظر وجدت الخسارة»): ومعها كيف يُقيَّد عقدٌ انتهى — رُفع بسعر صفرٍ ودُفعت تسويتُه نقداً.
ويمتنع عن أيّ رقمٍ على غير الحساب التجريبيّ، ولا يُطبع رقمُ الحساب.
"""
import asyncio

from ib_async import IB


def line(p) -> str:
    c = p.contract
    return f"{p.position:g} {c.symbol} {c.secType} {c.strike or ''} {c.right or ''} {c.lastTradeDateOrContractMonth or ''}".strip()


async def settled(ib, acct):
    """‏D1211: كيف تقيّد IBKR عقداً انتهى؟ — لكلّ عقدٍ مملوكٍ أو منتهٍ ربحُ يومه ومحقّقُه وقيمتُه، ثمّ مجموعُ الحساب ونقدُه."""
    fills = await asyncio.wait_for(ib.reqExecutionsAsync(), 15)
    done = {f.execution.execId: f.commissionReport for f in ib.fills()}
    over = [f for f in fills if not f.execution.orderRef and f.contract.secType == "OPT" and not f.execution.price]
    seen = {p.contract.conId: p.contract for p in ib.positions(acct)}
    for f in over:
        c, r = f.contract, done.get(f.execution.execId) or f.commissionReport
        seen.setdefault(c.conId, c)
        print(f"انتهى: {f.execution.time:%H:%M:%S}Z {f.execution.side} {f.execution.shares:g} {c.symbol} {c.strike:g} {c.right} {c.lastTradeDateOrContractMonth} بـ{f.execution.price:g} · محقّقُه في التقرير: {r.realizedPNL if r and r.execId else 'لم يصل'}")
    tot = ib.reqPnL(acct)
    one = {i: ib.reqPnLSingle(acct, "", i) for i in seen}
    await asyncio.sleep(8)
    f2 = lambda v: "—" if v is None or v != v or abs(v) > 1e300 else f"{v:.2f}"   # noqa: E731
    for i, x in one.items():
        c = seen[i]
        print(f"العقد: {c.symbol} {c.strike or ''} {c.right or ''} {c.lastTradeDateOrContractMonth or ''} · يومُه {f2(x.dailyPnL)} · غيرُ المحقّق {f2(x.unrealizedPnL)} · المحقّق {f2(x.realizedPnL)} · القيمة {f2(x.value)} · الكميّة {x.position}")
    print(f"الحساب: يومُه {f2(tot.dailyPnL)} · غيرُ المحقّق {f2(tot.unrealizedPnL)} · المحقّق {f2(tot.realizedPnL)}")
    for v in ib.accountValues(acct):
        if v.tag in ("TotalCashBalance", "RealizedPnL", "UnrealizedPnL", "NetLiquidationByCurrency", "OptionMarketValue", "StockMarketValue", "AccruedCash") and v.currency == "BASE":
            print(f"  {v.tag}: {v.value}")


async def main():
    ib = IB()
    await ib.connectAsync("127.0.0.1", 4002, clientId=96, timeout=20, readonly=True)
    accts = list(ib.managedAccounts())
    if len(accts) != 1 or not accts[0].startswith("DU"):
        print("✘ للحساب التجريبيّ وحده")
        ib.disconnect()
        return
    print("عند الاتّصال — الملخّص:", len(ib.portfolio(accts[0])), "· المراكز:", len(ib.positions(accts[0])))
    for i in range(2):
        try:
            rows = await asyncio.wait_for(ib.reqPositionsAsync(), 15)
            print(f"سؤالُ المراكز {i + 1}:", len(rows or []), "·", " | ".join(line(p) for p in rows or []))
        except asyncio.TimeoutError:
            print(f"سؤالُ المراكز {i + 1}: لم تُجب البوّابة")
        await asyncio.sleep(5)
    print("الملخّصُ بعدها:", len(ib.portfolio(accts[0])), "·", " | ".join(line(p) for p in ib.portfolio(accts[0])))
    # وهل يُعيد طلبُ الملخّص ثانيةً في الاتّصال نفسِه إرسالَ المراكز كلِّها؟ (عليه يقوم إصلاحُ الجسر)
    for how in ("كما هو", "بعد إيقافه"):
        seen: list = []
        ib.updatePortfolioEvent += seen.append
        if how != "كما هو":
            ib.client.reqAccountUpdates(False, accts[0])
        try:
            await asyncio.wait_for(ib.reqAccountUpdatesAsync(accts[0]), 15)
            print(f"طلبُ الملخّص ثانيةً ({how}): وصل {len(seen)} مركزاً")
        except asyncio.TimeoutError:
            print(f"طلبُ الملخّص ثانيةً ({how}): لم تُجب البوّابة، ووصل {len(seen)}")
        ib.updatePortfolioEvent -= seen.append
        await asyncio.sleep(3)
    gross = [v.value for v in await asyncio.wait_for(ib.accountSummaryAsync(accts[0]), 15) if v.tag == "GrossPositionValue" and v.account == accts[0]]
    print("مجموعُ قيمة المراكز كما تحسبه IBKR:", gross[0] if gross else "غيرُ متوفّر")
    await settled(ib, accts[0])
    ib.disconnect()


asyncio.run(main())

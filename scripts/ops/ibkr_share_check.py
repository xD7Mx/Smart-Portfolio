"""‏D1098 — هل يقبل حسابُ IBKR التجريبيّ أسهمَ TQQQ وUPRO؟ سؤالٌ بلا أمر: «ماذا لو» (‏whatIf) لا يُرسَل إلى السوق ولا يفتح مركزاً.

يُشغَّل داخل حاوية البوّابة (‏sp_ibgw) بعميلٍ مستقلّ:
    docker exec -i sp_ibgw python - < scripts/ops/ibkr_share_check.py
يطبع: تعريفَ الصندوق وأنواعَ الأوامر التي نحتاجها (المحدَّد · مزادُ الإغلاق · الوقف · المؤجَّل بوقت · الإلغاء المتبادل)، وعمولةَ IBKR نفسِها لكميّاتٍ يشتريها حسابٌ
من 200$ إلى 5,000$، وما ترفضه الصلاحيّاتُ إن رفضت. لا يُطبع رقمُ الحساب ولا رصيدُه.
"""
import asyncio

from ib_async import IB, LimitOrder, Order, Stock

errs: list = []


def note(reqId, code, msg, contract=None):
    if code not in (2104, 2106, 2107, 2108, 2158):
        errs.append((code, str(msg)[:200]))


async def main():
    ib = IB()
    ib.errorEvent += note
    await ib.connectAsync("127.0.0.1", 4002, clientId=93, timeout=20, readonly=True)
    for sym in ("TQQQ", "UPRO"):
        errs.clear()
        d = await asyncio.wait_for(ib.reqContractDetailsAsync(Stock(sym, "SMART", "USD")), 30)
        if not d:
            print(f"✘ {sym}: لا تعريف", errs[:2])
            continue
        x = d[0]
        have = set((x.orderTypes or "").split(","))
        print(f"✔ {sym}: {x.longName} · {x.stockType} · {x.contract.primaryExchange} · درجةُ السعر {x.minTick} · أنواعُ الأوامر:",
              " · ".join(f"{k} {'✔' if k in have else '✘'}" for k in ("LMT", "MKT", "MOC", "LOC", "STP", "GAT", "OCA", "WHATIF")))
        b = await asyncio.wait_for(ib.reqHistoricalDataAsync(x.contract, "", "1 D", "5 mins", "TRADES", True, 1), 60)
        px = b[-1].close if b else None
        print(f"  آخرُ سعر {px}")
        if not px:
            continue
        for q, kind in ((1, "LMT"), (3, "LMT"), (16, "LMT"), (90, "LMT"), (300, "LMT"), (3, "MOC")):
            errs.clear()
            o = LimitOrder("BUY", q, round(px * 1.005, 2)) if kind == "LMT" else Order(action="BUY", totalQuantity=q, orderType=kind)
            o.tif = "DAY"
            try:
                s = await asyncio.wait_for(ib.whatIfOrderAsync(x.contract, o), 20)
            except Exception as e:                               # noqa: BLE001
                s = None
                errs.append(("timeout", type(e).__name__))
            fee = [getattr(s, k, None) for k in ("commission", "minCommission", "maxCommission", "commissionCurrency")] if s else None
            print(f"  شراءُ {q} سهماً {kind} (ماذا لو): الحال {getattr(s, 'status', None)} · العمولة/الأدنى/الأقصى {fee} · تنبيه {str(getattr(s, 'warningText', '') or '')[:200]} · أخطاء {errs[:2]}")
    ib.disconnect()


asyncio.run(main())

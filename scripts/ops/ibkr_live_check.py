"""‏D1101 — هل يقبل الحسابُ الأساسيُّ أوامرَ مسار الارتداد؟ سؤالٌ بلا أمر: «ماذا لو» (‏whatIf) لا يُرسَل إلى السوق ولا يفتح مركزاً.

يُشغَّل داخل حاوية البوّابة (‏sp_ibgw) بعميلٍ مستقلّ، بعد فتح الأوامر (‏ibkr_setup live-orders):
    docker exec -i sp_ibgw python - < scripts/ops/ibkr_live_check.py
يقول: هل عملةُ الحساب الدولار، وهل تكفي الصلاحيّاتُ لشراء سهمٍ من TQQQ وUPRO في مزاد الإغلاق، وهل العمولةُ على الخطّة المتدرّجة — بلا رقمٍ واحدٍ من الحساب.
"""
import asyncio
import re

SKIP = (2104, 2106, 2107, 2108, 2158, 399, 10349)              # أخبارُ الاتّصال وتنبيهاتُ التوقيت — ليست رفضاً


def plan_of(fee, px: float) -> str | None:
    """خطّةُ العمولة من عمولة سهمٍ واحد: الثابتةُ أدناها دولار، والمتدرّجةُ 0.35$ — وكلتاهما لا تتجاوز 1٪ من الصفقة. وما لا يُميَّز لا يُقال."""
    fixed, tiered = min(1.0, 0.01 * px), min(0.35, 0.01 * px)
    if not isinstance(fee, (int, float)) or not 0 < fee < 100 or fixed - tiered < 0.1:
        return None
    return "tiered" if abs(fee - tiered) < abs(fee - fixed) else "fixed"


def clean(msg: str) -> str:
    """نصُّ الرفض بلا أرقامه — قد يذكر رصيدَ الحساب."""
    return re.sub(r"\d[\d.,]*", "#", re.sub(r"<[^>]+>", " ", str(msg)))[:160].strip()


async def main() -> int:
    from ib_async import IB, LimitOrder, Stock
    errs: list = []
    ib = IB()
    ib.errorEvent += lambda rid, code, msg, c=None: errs.append((code, clean(msg))) if code not in SKIP else None
    await ib.connectAsync("127.0.0.1", 4002, clientId=94, timeout=20)
    # المسارُ يشتري من النقد المسوّى بالدولار وحده — وحسابٌ عملتُه الأساسيّةُ غيرُه لا يُشترى فيه شيء
    summ = await asyncio.wait_for(ib.accountSummaryAsync(), 20)
    usd = {v.currency for v in summ if v.tag == "SettledCash"} == {"USD"}
    print("✔ عملةُ الحساب الدولار" if usd else "✘ عملةُ الحساب الأساسيّةُ ليست الدولار — تُغيَّر من إعدادات الحساب قبل الأمر الأوّل")
    bad, plans = int(not usd), set()
    for sym in ("TQQQ", "UPRO"):
        errs.clear()
        s = None
        try:
            d = await asyncio.wait_for(ib.reqContractDetailsAsync(Stock(sym, "SMART", "USD")), 30)
            b = await asyncio.wait_for(ib.reqHistoricalDataAsync(d[0].contract, "", "2 D", "1 hour", "TRADES", True, 1), 60)
            px = float(b[-1].close)
            o = LimitOrder("BUY", 1, round(px * 1.05, 2))
            o.orderType, o.tif = "LOC", "DAY"
            s = await asyncio.wait_for(ib.whatIfOrderAsync(d[0].contract, o), 20)
        except Exception as e:                                    # noqa: BLE001
            errs.append((type(e).__name__, ""))
        if not getattr(s, "status", None):
            bad += 1
            print(f"✘ {sym}: لا يقبله الحسابُ — {errs[:2]}")
            continue
        fees = [x for x in (getattr(s, "commission", None), getattr(s, "minCommission", None)) if isinstance(x, (int, float)) and 0 < x < 100]
        plans.add(plan_of(min(fees), px) if fees else None)
        print(f"✔ {sym}: يقبل الحسابُ شراءَه في مزاد الإغلاق")
    ib.disconnect()
    plans.discard(None)
    if plans:
        print("✔ العمولةُ على الخطّة المتدرّجة" if plans == {"tiered"} else "✘ العمولةُ على الخطّة الثابتة — تُغيَّر إلى المتدرّجة قبل الأمر الأوّل")
    else:
        print("• لم تُعرف خطّةُ العمولة من الردّ")
    return 1 if bad or "fixed" in plans else 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))

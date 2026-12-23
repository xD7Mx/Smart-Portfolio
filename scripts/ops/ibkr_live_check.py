"""‏D1101 · ‏D1133 — هل يقبل الحسابُ الأساسيُّ أوامرَ صقر؟ سؤالٌ بلا أمر: «ماذا لو» (‏whatIf) لا يُرسَل إلى السوق ولا يفتح مركزاً.

يُشغَّل داخل حاوية البوّابة (‏sp_ibgw) بعميلٍ مستقلّ، بعد فتح الأوامر (‏ibkr_setup live-orders):
    docker exec -i sp_ibgw python - < scripts/ops/ibkr_live_check.py
يقول: هل عملةُ الحساب الدولار، وهل تكفي الصلاحيّاتُ لشراء العقد اليوميّ (‏XSPBW)، وهل عمولةُ الأمر كما حُسبت — وهذه شروطُ فتح الأوامر. ويقول أيضاً هل تكفي لشراء
سهمٍ من TQQQ وUPRO في مزاد الإغلاق: مسارُ الارتداد لا يعمل في الأساسيّ إلا من 400$، فلا يمنع نقصُها البداية. بلا رقمٍ واحدٍ من أرقام الحساب في السجلّ.
"""
import asyncio
import datetime as dt
import re

SKIP = (2104, 2106, 2107, 2108, 2158, 399, 10349)              # أخبارُ الاتّصال وتنبيهاتُ التوقيت — ليست رفضاً
FEE = 2.29                                                     # ما حُسبت به صفقاتُ الأساسيّ (قولُ المالك 2026-12-23) — كما في ‏saqr_range.MAIN_FEE


def clean(msg: str) -> str:
    """نصُّ الرفض بلا أرقامه — قد يذكر رصيدَ الحساب."""
    return re.sub(r"\d[\d.,]*", "#", re.sub(r"<[^>]+>", " ", str(msg)))[:160].strip()


def fee_of(s) -> float | None:
    """عمولةُ الأمر من ردّ «ماذا لو» — وما لا يقوله IBKR يبقى غيرَ معروف."""
    fees = [x for x in (getattr(s, "commission", None), getattr(s, "minCommission", None)) if isinstance(x, (int, float)) and 0 < x < 100]
    return min(fees) if fees else None


async def main() -> int:
    from ib_async import IB, Contract, LimitOrder, Stock
    errs: list = []
    ib = IB()
    ib.errorEvent += lambda rid, code, msg, c=None: errs.append((code, clean(msg))) if code not in SKIP else None
    await ib.connectAsync("127.0.0.1", 4002, clientId=94, timeout=20)
    # صقرٌ يشتري من النقد المسوّى بالدولار وحده — وحسابٌ عملتُه الأساسيّةُ غيرُه لا يُشترى فيه شيء
    summ = await asyncio.wait_for(ib.accountSummaryAsync(), 20)
    usd = {v.currency for v in summ if v.tag == "SettledCash"} == {"USD"}
    print("✔ عملةُ الحساب الدولار" if usd else "✘ عملةُ الحساب الأساسيّةُ ليست الدولار — تُغيَّر من إعدادات الحساب قبل الأمر الأوّل")

    async def day():
        """العقدُ اليوميّ: أقربُ أجلٍ بعد اليوم، ودرجةٌ من وسط سلّمه، بنصف دولار."""
        now, ds = dt.datetime.now(dt.timezone.utc).date(), []
        for m in sorted({now.strftime("%Y%m"), (now + dt.timedelta(days=5)).strftime("%Y%m")}):
            ds += await asyncio.wait_for(ib.reqContractDetailsAsync(Contract(secType="OPT", symbol="XSPBW", exchange="CBOE", currency="USD", lastTradeDateOrContractMonth=m)), 60)
        cs = [d.contract for d in ds if d.contract.right == "C" and d.contract.lastTradeDateOrContractMonth > now.strftime("%Y%m%d")]
        exp = min(c.lastTradeDateOrContractMonth for c in cs)
        cs = sorted((c for c in cs if c.lastTradeDateOrContractMonth == exp), key=lambda c: c.strike)
        o = LimitOrder("BUY", 1, 0.5)
        o.tif = "DAY"
        return cs[len(cs) // 2], o

    async def share(sym: str):
        d = await asyncio.wait_for(ib.reqContractDetailsAsync(Stock(sym, "SMART", "USD")), 30)
        b = await asyncio.wait_for(ib.reqHistoricalDataAsync(d[0].contract, "", "2 D", "1 hour", "TRADES", True, 1), 60)
        o = LimitOrder("BUY", 1, round(float(b[-1].close) * 1.05, 2))
        o.orderType, o.tif = "LOC", "DAY"
        return d[0].contract, o

    bad = int(not usd)
    for name, ask, must, yes in (("العقد اليوميّ على S&P 500", day(), True, "يقبل الحسابُ شراءَه"),
                                 ("TQQQ", share("TQQQ"), False, "يقبل الحسابُ شراءَه في مزاد الإغلاق"), ("UPRO", share("UPRO"), False, "يقبل الحسابُ شراءَه في مزاد الإغلاق")):
        errs.clear()
        s = None
        try:
            s = await asyncio.wait_for(ib.whatIfOrderAsync(*await ask), 20)
        except Exception as e:                                    # noqa: BLE001
            errs.append((type(e).__name__, ""))
        if not getattr(s, "status", None):
            bad += must
            print(f"{'✘' if must else '•'} {name}: لا يقبله الحسابُ — {errs[:2]}" + ("" if must else " · ولا يلزم قبل بلوغ مسار الارتداد بدايتَه"))
            continue
        print(f"✔ {name}: {yes}")
        fee = fee_of(s)
        if fee is None:
            print("• لم تُعرف عمولةُ هذا الأمر من الردّ")
        elif fee > FEE + 0.01:
            bad += must
            print(f"{'✘' if must else '•'} عمولةُ هذا الأمر أعلى ممّا حُسبت به صفقاتُ صقر" + (" — تُراجَع قبل الأمر الأوّل" if must else ""))
        else:
            print("✔ وعمولةُ أمره كما حُسبت أو أقلّ")
    ib.disconnect()
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))

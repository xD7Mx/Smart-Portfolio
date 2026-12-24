"""‏D1101 · ‏D1133 · ‏D1139 — هل يقبل الحسابُ الأساسيُّ أوامرَ صقر؟ سؤالٌ بلا أمر: «ماذا لو» (‏whatIf) لا يُرسَل إلى السوق ولا يفتح مركزاً.

يُشغَّل داخل حاوية البوّابة (‏sp_ibgw) بعميلٍ مستقلّ، بعد فتح الأوامر (‏ibkr_setup live-orders):
    docker exec -i sp_ibgw python - < scripts/ops/ibkr_live_check.py
يقول: هل عملةُ الحساب الدولار، وهل تكفي الصلاحيّاتُ لعقدَي XSP في أمرٍ واحد، وهل عمولةُ الأمر كما حُسبت — وهذه شروطُ فتح الأوامر. ويقول أيضاً هل تكفي لشراء
سهمٍ من TQQQ وUPRO في مزاد الإغلاق: مسارُ الارتداد لا يعمل في الأساسيّ إلا من 400$، فلا يمنع نقصُها البداية. بلا رقمٍ واحدٍ من أرقام الحساب في السجلّ.
"""
import asyncio
import datetime as dt
import re

SKIP = (2104, 2106, 2107, 2108, 2158, 399, 10349)              # أخبارُ الاتّصال وتنبيهاتُ التوقيت — ليست رفضاً
FEE, PAIR_FEE = 2.29, 2.29                                     # ما حُسبت به صفقاتُ الأساسيّ (قولُ المالك 2026-12-23: 2.29$ للأمر الواحد، والعقدان أمرٌ واحد) — كما في ‏saqr_range.MAIN_FEE و‏saqr_spread.MAIN_FEE


def clean(msg: str) -> str:
    """نصُّ الرفض بلا أرقامه — قد يذكر رصيدَ الحساب."""
    return re.sub(r"\d[\d.,]*", "#", re.sub(r"<[^>]+>", " ", str(msg)))[:160].strip()


def fee_of(s) -> float | None:
    """عمولةُ الأمر من ردّ «ماذا لو» — وما لا يقوله IBKR يبقى غيرَ معروف."""
    fees = [x for x in (getattr(s, "commission", None), getattr(s, "minCommission", None)) if isinstance(x, (int, float)) and 0 < x < 100]
    return min(fees) if fees else None


async def main() -> int:
    from ib_async import IB, ComboLeg, Contract, LimitOrder, Stock
    errs: list = []
    ib = IB()
    ib.errorEvent += lambda rid, code, msg, c=None: errs.append((code, clean(msg))) if code not in SKIP else None
    await ib.connectAsync("127.0.0.1", 4002, clientId=94, timeout=20)
    # صقرٌ يشتري من النقد المسوّى بالدولار وحده — وحسابٌ عملتُه الأساسيّةُ غيرُه لا يُشترى فيه شيء
    summ = await asyncio.wait_for(ib.accountSummaryAsync(), 20)
    ccy = {v.currency for v in summ if v.tag == "SettledCash" and v.currency}
    usd = ccy == {"USD"}
    # ‏D1152: حسابٌ لم يُموَّل قد لا يذكر نقداً ولا عملة — وغيابُها ليس عملةً أخرى
    print("✔ عملةُ الحساب الدولار" if usd else "✘ عملةُ الحساب الأساسيّةُ ليست الدولار — تُغيَّر من إعدادات الحساب قبل الأمر الأوّل" if ccy else "✘ لم يذكر الحسابُ عملةَ نقده — يُسأل من جديدٍ بعد تمويله")

    async def day():
        """العقدان معاً كما يرسلهما الوسيط: بوتا XSP لأقرب أجلٍ بعد اليوم من وسط سلّمه، بينهما نقطة — يُباع الأعلى ويُشترى الأدنى."""
        now = dt.datetime.now(dt.timezone.utc).date()
        for n in range(1, 6):
            m = (now + dt.timedelta(days=n)).strftime("%Y%m%d")
            ds = await asyncio.wait_for(ib.reqContractDetailsAsync(Contract(secType="OPT", symbol="XSP", exchange="SMART", currency="USD", lastTradeDateOrContractMonth=m, right="P", tradingClass="XSP")), 60)
            by = {d.contract.strike: d.contract for d in ds or []}
            two = [k for k in sorted(by) if k - 1 in by]
            if two:
                break
        k = two[len(two) // 2]
        c = Contract(symbol="XSP", secType="BAG", exchange="SMART", currency="USD")
        c.comboLegs = [ComboLeg(conId=by[x].conId, ratio=1, action=a, exchange="SMART") for x, a in ((k - 1, "BUY"), (k, "SELL"))]
        o = LimitOrder("BUY", 1, -0.1)
        o.tif = "DAY"
        return c, o

    async def share(sym: str):
        d = await asyncio.wait_for(ib.reqContractDetailsAsync(Stock(sym, "SMART", "USD")), 30)
        b = await asyncio.wait_for(ib.reqHistoricalDataAsync(d[0].contract, "", "2 D", "1 hour", "TRADES", True, 1), 60)
        o = LimitOrder("BUY", 1, round(float(b[-1].close) * 1.05, 2))
        o.orderType, o.tif = "LOC", "DAY"
        return d[0].contract, o

    bad = int(not usd)
    for name, ask, must, yes in (("العقدان على S&P 500 في أمرٍ واحد", day(), True, "يقبلهما الحسابُ معاً"),
                                 ("TQQQ", share("TQQQ"), False, "يقبل الحسابُ شراءَه في مزاد الإغلاق"), ("UPRO", share("UPRO"), False, "يقبل الحسابُ شراءَه في مزاد الإغلاق")):
        errs.clear()
        s = None
        try:
            order = await ask
            errs.clear()                                          # ‏D1152: ردودُ البحث عن الأجل (أيّامٌ بلا عقود) ليست رفضَ الحساب — كانت تُطبع مكانَه
            s = await asyncio.wait_for(ib.whatIfOrderAsync(*order), 20)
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
        elif fee > (PAIR_FEE if must else FEE) + 0.01:
            bad += must
            print(f"{'✘' if must else '•'} عمولةُ هذا الأمر أعلى ممّا حُسبت به صفقاتُ صقر" + (" — تُراجَع قبل الأمر الأوّل" if must else ""))
        else:
            print("✔ وعمولةُ أمره كما حُسبت أو أقلّ")
    ib.disconnect()
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))

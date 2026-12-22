"""‏H069 · ‏H070 — سلّمُ أسعار العقد الثنائيّ على XSP (‏XSPBW) كما تقوله IBKR الآن: لكلّ درجةٍ حول المؤشّر طلبُها وعرضُها (متأخّرَين ربعَ ساعة) وإغلاقُها، ومعها مستوى XSP وVIX1D.
قراءةٌ وحدها بعميلٍ مستقلّ — بها يُقابَل نموذجُ التسعير بالسوق عند كلّ بُعد، لا عند البُعد الواحد.
"""
import asyncio
import datetime as dt
import math
from collections import defaultdict
from zoneinfo import ZoneInfo

from ib_async import IB, Contract, Index

NY = ZoneInfo("America/New_York")
errs: dict = defaultdict(int)


def note(reqId, code, msg, contract=None):
    if code not in (2104, 2106, 2107, 2108, 2158, 2119, 10090, 10167, 354):
        errs[(code, str(msg)[:70])] += 1


def ok(x):
    return isinstance(x, (int, float)) and math.isfinite(x) and x > 0


async def main():
    ib = IB()
    ib.errorEvent += note
    await ib.connectAsync("127.0.0.1", 4002, clientId=95, timeout=20, readonly=True)
    now = dt.datetime.now(NY)
    ib.reqMarketDataType(4)
    idx = {n: Index(n, "CBOE", "USD") for n in ("XSP", "VIX1D", "VIX9D", "VIX")}
    await ib.qualifyContractsAsync(*idx.values())
    lv = {}
    for n, c in idx.items():
        try:
            b = await asyncio.wait_for(ib.reqHistoricalDataAsync(c, "", "2 D", "5 mins", "TRADES", True, 2), 40)
            lv[n] = [(x.date.astimezone(NY).strftime("%m-%d %H:%M"), x.close) for x in b]
        except Exception as e:                                   # noqa: BLE001
            errs[(0, type(e).__name__)] += 1
            lv[n] = []
        print("  ", n, "آخرُه", lv[n][-1:], "· عند 15:55", [x for x in lv[n] if x[0].endswith("15:55")][-1:], "· عند 16:10", [x for x in lv[n] if x[0].endswith("16:10")][-1:])
    spot = lv["XSP"][-1][1] if lv["XSP"] else 734.9
    ds = []
    for m in sorted({now.strftime("%Y%m"), (now + dt.timedelta(days=4)).strftime("%Y%m")}):
        try:
            ds += await asyncio.wait_for(ib.reqContractDetailsAsync(Contract(secType="OPT", symbol="XSPBW", exchange="CBOE", currency="USD", lastTradeDateOrContractMonth=m)), 60)
        except Exception as e:                                   # noqa: BLE001
            errs[(0, type(e).__name__)] += 1
    today = now.strftime("%Y%m%d")
    exps = sorted({d.contract.lastTradeDateOrContractMonth for d in ds if d.contract.lastTradeDateOrContractMonth >= today})[:3]
    print("══ المؤشّر", spot, "· الآن", now.strftime("%m-%d %H:%M"), "· الآجال", exps)
    for e in exps:
        by = {(d.contract.strike, d.contract.right): d.contract for d in ds if d.contract.lastTradeDateOrContractMonth == e}
        ks = [k for k in sorted({k for k, _ in by}) if 0.975 <= k / spot <= 1.02 and float(k).is_integer()]
        got = {}
        for i in range(0, len(ks), 20):
            part = [(k, r) for k in ks[i:i + 20] for r in "CP" if (k, r) in by]
            tk = {kr: ib.reqMktData(by[kr], "", False, False) for kr in part}
            await asyncio.sleep(9)
            for kr, t in tk.items():
                got[kr] = (t.bid, t.ask, t.last, t.close)
                ib.cancelMktData(by[kr])
            await asyncio.sleep(0.5)
        print("── أجل", e, "· درجات", len(ks))
        for k in ks:
            row = []
            for r in "CP":
                b, a, l_, c = got.get((k, r), (None,) * 4)
                row.append(f"{r} {b:.2f}/{a:.2f}" if ok(b) and ok(a) else f"{r} —/—")
                row.append(f"إغلاق {c:.2f}" if ok(c) else "إغلاق —")
                if ok(l_):
                    row.append(f"آخر {l_:.2f}")
            print(f"   {k:g} ({(k / spot - 1) * 100:+.2f}%) " + " · ".join(row))
    print("أخطاء:", dict(list(errs.items())[:6]))
    ib.disconnect()


asyncio.run(main())

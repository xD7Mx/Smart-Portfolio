"""‏H068 — العقدُ الثنائيّ على XSP (‏XSPBW: يدفع 100$ إن أغلق المؤشّرُ فوق درجته (C) أو دونها (P)، ولا شيءَ بعدها): كم فارقُه الحقيقيّ في الجلسة، وكم سعرُه
مقابل ما يقوله مؤشّرُ الخوف؟ قراءةٌ وحدها من تاريخ البوّابة (الطلبُ والعرض كلَّ نصف ساعة) للآجال القائمة، ويطبع الخلاصة.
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
    if code not in (2104, 2106, 2107, 2108, 2158, 2119):
        errs[(code, str(msg)[:70])] += 1


async def hist(ib, c, what, days, sem, rth=True):
    async with sem:
        try:
            return await asyncio.wait_for(ib.reqHistoricalDataAsync(c, "", days, "15 mins", what, rth, 2), 45)
        except Exception as e:                                   # noqa: BLE001
            errs[(0, type(e).__name__)] += 1
            return []


async def main():
    ib = IB()
    ib.errorEvent += note
    await ib.connectAsync("127.0.0.1", 4002, clientId=93, timeout=20, readonly=True)
    sem, now = asyncio.Semaphore(8), dt.datetime.now(NY)
    ds = await asyncio.wait_for(ib.reqContractDetailsAsync(Contract(secType="OPT", symbol="XSPBW", exchange="CBOE", currency="USD", lastTradeDateOrContractMonth=now.strftime("%Y%m"))), 60)
    print("══ العقود", len(ds), "· الآجال", sorted({d.contract.lastTradeDateOrContractMonth for d in ds}))
    d0 = next((d for d in ds if d.contract.lastTradeDateOrContractMonth > now.strftime("%Y%m%d")), ds[0])
    print("  ساعاتُه:", (d0.liquidHours or "")[:170], "· أنواعُ الأوامر:", (d0.orderTypes or "")[:260])
    idx = {n: Index(n, "CBOE", "USD") for n in ("XSP", "VIX1D", "VIX9D", "VIX")}
    await ib.qualifyContractsAsync(*idx.values())
    px = {}
    for n, c in idx.items():
        b = await hist(ib, c, "TRADES", "3 D", sem)
        px[n] = {x.date.astimezone(NY): x.close for x in b}
        print("  ", n, [(t.strftime("%m-%d %H:%M"), v) for t, v in list(px[n].items())[-2:]])
    spot = list(px["XSP"].values())[-1] if px["XSP"] else 734.9
    today = now.strftime("%Y%m%d")
    exps = sorted({d.contract.lastTradeDateOrContractMonth for d in ds if d.contract.lastTradeDateOrContractMonth >= today})[:2]
    pick = []
    for e in exps:
        ks = sorted({d.contract.strike for d in ds if d.contract.lastTradeDateOrContractMonth == e and float(d.contract.strike).is_integer()})
        near = [k for k in ks if 0.972 <= k / spot <= 1.018][::1]
        for k in near:
            for r in (("C", "P") if k in near[::6] else ("C",)):
                c = next((d.contract for d in ds if d.contract.lastTradeDateOrContractMonth == e and d.contract.strike == k and d.contract.right == r), None)
                if c:
                    pick.append(c)
    print("  المقروء:", len(pick), "عقداً للآجال", exps)
    got = await asyncio.gather(*(hist(ib, c, "BID_ASK", "2 D", sem) for c in pick))
    rows = defaultdict(list)
    for c, b in zip(pick, got):
        for x in b:
            t = x.date.astimezone(NY)
            rows[(c.lastTradeDateOrContractMonth, t)].append((c.strike, c.right, x.open, x.close, x.high, x.low))
    keys = sorted(rows)
    print("══ عددُ الأشرطة", len(keys), "· أخطاء", dict(list(errs.items())[:5]))
    wid = defaultdict(list)
    for (e, t), v in rows.items():
        for k, r, b, a, *_ in v:                                   # متوسّطُ الطلب ثمّ متوسّطُ العرض في الشريط
            if 0 < b < a <= 1.05:
                m = (a + b) / 2
                wid[("ذيل 5–12¢" if m < .12 else "12–35¢" if m < .35 else "35–65¢" if m <= .65 else "65–88¢" if m < .88 else "ذيل 88–99¢", "آخرُ الجلسة" if (t.hour, t.minute) >= (15, 45) else "أثناءها")].append(a - b)
    for k, v in sorted(wid.items()):
        v.sort()
        print(f"  الفارق {k[0]:12} {k[1]:12} · العدد {len(v):4} · الوسيط {v[len(v)//2]:.3f} · الربيعان {v[len(v)//4]:.3f}–{v[3*len(v)//4]:.3f}")
    for e in exps:
        for t in [t for (e2, t) in keys if e2 == e and (t.hour, t.minute) in ((10, 0), (13, 0), (15, 30), (15, 45), (16, 0))][-7:]:
            s = px["XSP"].get(t) or next((v for q, v in reversed(list(px["XSP"].items())) if q <= t), None)
            v1 = next((v for q, v in reversed(list(px["VIX1D"].items())) if q <= t), None)
            line = " ".join(f"{k:g}{r}:{b:.2f}/{a:.2f}" for k, r, b, a, *_ in sorted(rows[(e, t)]) if r == "C" and s and abs(k / s - 1) < .02)
            both = [(k, b, a) for k, r, b, a, *_ in rows[(e, t)] if r == "P"]
            print(f"  أجل {e} عند {t.strftime('%m-%d %H:%M')} · XSP {s} · VIX1D {v1}\n     {line}\n     P {both[:4]}")
    ib.disconnect()


asyncio.run(main())

"""‏H121 — هل لعقد الغد (‏XSPBW لأجل الجلسة القادمة) سوقٌ في جلسة اليوم؟ صقر يشتريه قبيل الإغلاق، وقراءتا 2026-12-23 صباحاً وجدتا
عقدَ اليوم مسعَّراً بفارق سنتٍ إلى ثلاثة، وعقدَ الغد بلا طلبٍ ولا عرض. قراءةٌ وحدها بعميلٍ مستقلّ، بلا أمر:
  ١ ساعاتُ تداول كلّ أجلٍ كما تقولها IBKR
  ٢ طلبُ عقد الغد وعرضُه (متأخّرَين ربعَ ساعة — والحيُّ والمجمَّدُ لا يعطيهما اشتراكُنا، 2026-12-23)
  ٣ وبديلُه من عقود XSP العاديّة للأجل نفسِه: بيعُ بوتِ K وشراءُ بوتِ K−1 (أو K−2) — ربحُه ربحُ «المؤشّر عند K فأعلى» نفسُه
  ٤ ومتى ظهر سوقُ عقد اليوم أمس: شموعُه ونبضاتُه التاريخيّة إن أعطتها البوّابة
"""
import asyncio
import datetime as dt
import math
from collections import defaultdict
from zoneinfo import ZoneInfo

from ib_async import IB, Contract, Index, Option

NY = ZoneInfo("America/New_York")
errs: dict = defaultdict(int)


def note(reqId, code, msg, contract=None):
    if code not in (2104, 2106, 2107, 2108, 2158, 2119, 10167):
        errs[(code, str(msg)[:60])] += 1


def ok(x):
    return isinstance(x, (int, float)) and math.isfinite(x) and x > 0


def s2(x):
    return f"{x:.2f}" if ok(x) else "—"


async def read(ib, cs, kind, wait=9):
    ib.reqMarketDataType(kind)
    tk = {k: ib.reqMktData(c, "", False, False) for k, c in cs.items()}
    await asyncio.sleep(wait)
    out = {k: (t.bid, t.ask, t.bidSize, t.askSize, t.last, t.close, t.marketDataType) for k, t in tk.items()}
    for c in cs.values():
        ib.cancelMktData(c)
    await asyncio.sleep(.4)
    return out


async def eve(ib, d, spot):
    """‏H253: هل كان لعقد اليوم بائعٌ ساعةَ إغلاق الجلسة السابقة — وهو يومئذٍ «عقدُ الغد»؟ أسعارُ العرض والطلب المحفوظة، ساعةً ساعة."""
    async def one(k):
        h = await asyncio.wait_for(ib.reqHistoricalDataAsync(d[k].contract, "", "5 D", "5 mins", "BID_ASK", False, 2), 25)
        g = defaultdict(list)
        for q in h:                                               # شمعةُ BID_ASK: ‏open وسطُ الطلب، وclose وسطُ العرض، وlow أدنى طلب، وhigh أعلى عرض
            t = q.date.astimezone(NY)
            g[t.strftime("%m-%d %H")].append((q.open, q.close))
        return f"{k[0]:g}C ({(k[0] / spot - 1) * 100:+.2f}%): {len(h)} شمعة · " + " · ".join(
            f"{t} [{len(v)}] {s2(sorted(x[0] for x in v)[len(v) // 2])}/{s2(sorted(x[1] for x in v)[len(v) // 2])}" for t, v in sorted(g.items()))
    ks = [(float(round(spot * (1 + m))), "C") for m in (-.012, -.008, -.005, -.003, 0)]
    print("── عقدُ اليوم في الجلسات السابقة (وسيطُ الطلب/العرض لكلّ ساعةٍ بتوقيت نيويورك):")
    for t in await asyncio.gather(*[one(k) for k in ks if k in d], return_exceptions=True):
        print("   ", t if isinstance(t, str) else f"✘ {type(t).__name__}")


async def past(ib, d, spot, now):
    """متى كان لعقد اليوم سوقٌ أمس؟ — الطلباتُ معاً، ولكلٍّ اثنتا عشرةَ ثانية."""
    a0 = dt.datetime.combine(now.date() - dt.timedelta(days=(4 if now.strftime("%m%d") == "1228" else 3) if now.weekday() == 0 else 1), dt.time(9, 30), NY)
    k = (float(round(spot) - 4), "C")
    if k not in d:
        return
    c = d[k].contract
    ny = lambda x: x.astimezone(NY).strftime("%m-%d %H:%M:%S") if hasattr(x, "hour") else str(x)   # noqa: E731

    async def bars(what, size, dur):
        h = await asyncio.wait_for(ib.reqHistoricalDataAsync(c, "", dur, size, what, False, 2), 12)
        return f"{what} {size}: {len(h)} شمعة · " + " · ".join(f"{ny(q.date)} {q.open:g}/{q.close:g}" for q in h[:3] + h[-2:])

    async def ticks(what, st):
        h = await asyncio.wait_for(ib.reqHistoricalTicksAsync(c, st, "", 40, what, False), 12)
        g = [f"{ny(q.time)} " + (f"{q.priceBid:g}/{q.priceAsk:g}" if what == "BID_ASK" else f"{q.price:g}×{q.size:g}") for q in h[:4] + h[-2:]]
        return f"نبض {what} من {ny(st)}: {len(h)} · " + " · ".join(g)
    jobs = [bars("BID_ASK", "1 min", "2 D"), bars("TRADES", "1 min", "2 D"), bars("MIDPOINT", "5 mins", "2 D"), bars("TRADES", "1 day", "5 D"),
            ticks("BID_ASK", a0), ticks("BID_ASK", a0.replace(hour=15, minute=50)), ticks("TRADES", a0)]
    print(f"── سوقُ {k[0]:g}C لأجل اليوم أمس:")
    for r in await asyncio.gather(*jobs, return_exceptions=True):
        print("   ", r if isinstance(r, str) else f"✘ {type(r).__name__}")


async def main():
    ib = IB()
    ib.errorEvent += note
    await ib.connectAsync("127.0.0.1", 4002, clientId=95, timeout=20, readonly=True)
    now = dt.datetime.now(NY)
    today = now.strftime("%Y%m%d")
    x = Index("XSP", "CBOE", "USD")
    await ib.qualifyContractsAsync(x)
    b = await asyncio.wait_for(ib.reqHistoricalDataAsync(x, "", "1 D", "5 mins", "TRADES", True, 2), 40)
    spot = b[-1].close
    print("══ المؤشّر", spot, b[-1].date.astimezone(NY).strftime("%m-%d %H:%M"), "· الآن", now.strftime("%m-%d %H:%M"))
    ds = []
    for m in sorted({now.strftime("%Y%m"), (now + dt.timedelta(days=6)).strftime("%Y%m")}):
        try:
            ds += await asyncio.wait_for(ib.reqContractDetailsAsync(Contract(secType="OPT", symbol="XSPBW", exchange="CBOE", currency="USD", lastTradeDateOrContractMonth=m)), 60)
        except Exception as e:                                   # noqa: BLE001
            errs[(0, type(e).__name__)] += 1
    by = defaultdict(dict)
    for d in ds:
        by[d.contract.lastTradeDateOrContractMonth][(d.contract.strike, d.contract.right)] = d
    exps = [e for e in sorted(by) if e >= today]
    for e in exps:
        d = by[e][min(by[e], key=lambda k: (abs(k[0] - spot), k[1]))]
        print(f"── أجل {e} · عقود {len(by[e])} · المنصّات {d.validExchanges} · أصغرُ حركة {d.minTick} · آخرُ تداول {d.lastTradeTime}")
        print("   الساعات:", " ; ".join(str(d.tradingHours).split(";")[:4]))
        print("   السائلة:", " ; ".join(str(d.liquidHours).split(";")[:4]))
    await eve(ib, by.get(today) or {}, spot)
    await past(ib, by.get(today) or {}, spot, now)
    for e in [e for e in exps if e > today][:2]:
        ks = [float(round(spot * (1 + m))) for m in (-.012, -.008, -.006, -.004, -.002, 0, .003)]
        cs = {(k, "C"): by[e][(k, "C")].contract for k in ks if (k, "C") in by[e]}
        for kind, name in ((3, "متأخّر"),):
            q = await read(ib, cs, kind)
            print(f"   {e} · {name}: " + " · ".join(f"{k:g}C {s2(v[0])}/{s2(v[1])} حجم {v[2] if ok(v[2]) else '—'}/{v[3] if ok(v[3]) else '—'} آخر {s2(v[4])} إغلاق {s2(v[5])} [{v[6]}]" for (k, _), v in q.items()))
        opt = {}
        for k in range(int(spot) - 13, int(spot) + 3):
            opt[float(k)] = Option("XSP", e, float(k), "P", "CBOE", "100", "USD", tradingClass="XSP")
        await ib.qualifyContractsAsync(*opt.values())
        opt = {k: c for k, c in opt.items() if c.conId}
        q = await read(ib, opt, 3)
        print(f"   {e} · بوتُ XSP العاديّ (متأخّر): " + " · ".join(f"{k:g}P {s2(v[0])}/{s2(v[1])}" for k, v in q.items()))
        for w in (1, 2):
            line = []
            for k in sorted(q):
                a, z = q[k], q.get(k - w)
                if z and all(ok(x) for x in (a[0], a[1], z[0], z[1])):
                    line.append(f"{k:g} ({(k / spot - 1) * 100:+.2f}%): {(a[0] + a[1] - z[0] - z[1]) / 2:.3f} ← {a[0] - z[1]:.2f}")
            print(f"   بيعُ K وشراءُ K−{w} (الوسط ← فوراً): ", " · ".join(line) or "—")
    print("أخطاء:", dict(list(errs.items())[:8]))
    ib.disconnect()


asyncio.run(main())

"""فرضيّةُ H066 (المالك 2026-12-22: «أريد نتائج يومية وأسبوعية على الأقل») — معايرةٌ للقراءة وحدها بأسعار IBKR الحقيقية:
كم يسعّر السوقُ فارقَ بيعٍ محدَّد الخسارة على XSP، وما ميلُ التقلّب، وكم فارقُ الطلب والعرض — للعقود القائمة في كلّ يومٍ من الشهر الماضي.

IBKR تعطي تاريخَ العقود القائمة وحدها (‏D1095)، فيُقرأ لكلّ أجلٍ قريبٍ شموعُ نصف الساعة (‏BID_ASK: الافتتاحُ متوسّطُ الطلب والإغلاقُ متوسّطُ العرض)،
وتُؤخذ آخرُ نصف ساعةٍ من كلّ جلسة. يُشغَّل داخل حاوية البوّابة بعميلٍ مستقلٍّ للقراءة وحدها، ولا يطبع إلا خلاصةَ المعايرة.
"""
import asyncio
import datetime as dt
import math
import statistics as stt
from zoneinfo import ZoneInfo

import numpy as np
from ib_async import IB, Index, Option, Stock

NY = ZoneInfo("America/New_York")
HOL = {"2026-11-26", "2026-12-25", "2027-01-01", "2027-01-18"}
errs: list = []


def note(reqId, code, msg, contract=None):
    if code not in (2104, 2106, 2107, 2108, 2158):
        errs.append((code, str(msg)[:120]))


def N(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def put(F, K, s):
    d1 = math.log(F / K) / s + s / 2
    return K * N(s - d1) - F * N(-d1)


def iv(px, F, K):
    lo, hi = 1e-4, 1.0
    if not (put(F, K, lo) < px < put(F, K, hi)):
        return None
    for _ in range(50):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if put(F, K, m) < px else (lo, m)
    return (lo + hi) / 2


def sess(a, b):
    return sum(1 for i in range(1, (b - a).days + 1) if (a + dt.timedelta(days=i)).weekday() < 5 and (a + dt.timedelta(days=i)).isoformat() not in HOL)


async def hist(ib, c, dur, size, what):
    errs.clear()
    try:
        return await asyncio.wait_for(ib.reqHistoricalDataAsync(c, "", dur, size, what, True, 2), 60) or []
    except Exception:                                             # noqa: BLE001
        return []


async def main():
    ib = IB()
    ib.errorEvent += note
    await ib.connectAsync("127.0.0.1", 4002, clientId=94, timeout=20, readonly=True)
    last = lambda bs: {b.date.astimezone(NY).date(): b for b in bs if b.date.astimezone(NY).strftime("%H:%M") == "15:30"}  # noqa: E731
    xsp = Index("XSP", "CBOE", "USD")
    await ib.qualifyContractsAsync(xsp)
    S = {d: (b.open + b.close) / 2 for d, b in last(await hist(ib, xsp, "1 M", "30 mins", "TRADES")).items()}
    src = "XSP"
    if not S:
        print("  مؤشّرُ XSP بلا شموع:", errs[:2])
        spx = Index("SPX", "CBOE", "USD")
        await ib.qualifyContractsAsync(spx)
        S = {d: (b.open + b.close) / 20 for d, b in last(await hist(ib, spx, "1 M", "30 mins", "TRADES")).items()}
        src = "SPX/10"
    if not S:
        print("  ولا SPX:", errs[:2])
    vix = {}
    for v in ("VIX9D", "VIX", "VIX1D"):
        c = Index(v, "CBOE", "USD")
        await ib.qualifyContractsAsync(c)
        vix[v] = {d: (b.open + b.close) / 2 for d, b in last(await hist(ib, c, "1 M", "30 mins", "TRADES")).items()}
        print(f"  {v}: أيّام {len(vix[v])}", errs[:1] if not vix[v] else f"آخرُه {list(vix[v].values())[-1]:.2f}")
    if not S:
        spy = Stock("SPY", "SMART", "USD")
        await ib.qualifyContractsAsync(spy)
        S = {d: (b.open + b.close) / 2 for d, b in last(await hist(ib, spy, "1 M", "30 mins", "TRADES")).items()}
        src = "SPY (يُضبط الأماميُّ من التكافؤ)"
    print(f"══ المصدر {src} · أيّام {len(S)} · المدى {min(S.values()):.1f}–{max(S.values()):.1f}" if S else "✘ لا سعرَ للأصل")
    chains = await asyncio.wait_for(ib.reqSecDefOptParamsAsync("XSP", "", "IND", xsp.conId), 60)
    ch = next((c for c in chains if c.tradingClass == "XSP" and c.exchange in ("SMART", "CBOE")), None)
    if not ch or not S:
        print("✘ لا سلسلةَ لـXSP", [(c.exchange, c.tradingClass, len(c.expirations)) for c in chains][:5])
        ib.disconnect()
        return
    today = dt.datetime.now(NY).date()
    exps = sorted(e for e in ch.expirations if 1 <= sess(today - dt.timedelta(days=1), dt.date(int(e[:4]), int(e[4:6]), int(e[6:]))) <= 16)
    exps = exps[1:9]
    lo, hi = min(S.values()) * 0.965, max(S.values()) * 1.004
    ks = [k for k in sorted(ch.strikes) if lo <= k <= hi and float(k).is_integer() and int(k) % 4 == 0]
    print(f"  الآجال {exps} · أسعارُ التنفيذ {len(ks)}: {ks[0]:g}–{ks[-1]:g}")
    sem, book, n = asyncio.Semaphore(6), {}, 0

    async def one(e, k):
        nonlocal n
        async with sem:
            o = Option("XSP", e, k, "P", "SMART", tradingClass="XSP")
            if not await ib.qualifyContractsAsync(o):
                return
            bs = await hist(ib, o, "1 M", "30 mins", "BID_ASK")
            n += 1
            for d, b in last(bs).items():
                if b.open > 0.04 and b.close > b.open:
                    book.setdefault((d, e), {})[k] = (b.open, b.close)
    await asyncio.gather(*(one(e, k) for e in exps for k in ks))
    ib.disconnect()
    print(f"  الطلبات {n} · أيّامٌ×آجال {len(book)} · أخطاء {errs[:2]}")
    rows = []
    for (d, e), B in sorted(book.items()):
        if d not in S or len(B) < 5:
            continue
        h = sess(d, dt.date(int(e[:4]), int(e[4:6]), int(e[6:])))
        if h < 1:
            continue
        F = S[d] * math.exp(0.026 * h / 252)
        p = [(k, iv((a + b) / 2, F, k), b - a) for k, (a, b) in sorted(B.items())]
        p = [x for x in p if x[1]]
        near = [x for x in p if abs(math.log(x[0] / F)) < 0.02]
        if len(p) < 5 or not near:
            continue
        atm = float(np.interp(F, [x[0] for x in p], [x[1] for x in p]))
        m = np.array([(math.log(x[0] / F) / atm, x[1] / atm) for x in p])
        m = m[(m[:, 0] <= 0.35) & (m[:, 0] >= -1.8)]
        if len(m) < 4 or m[:, 0].min() > -0.4:
            continue
        c = np.polyfit(m[:, 0], m[:, 1], 2)
        w = [x[2] for x in p if -1.3 <= math.log(x[0] / F) / atm <= 0.3]
        rows.append({"d": d, "h": h, "atm": atm * math.sqrt(252 / h) * 100, "slope": c[1], "curv": c[0], "w": stt.median(w) if w else None})
    print("  الجلساتُ حتى الانتهاء · العدد · التقلّبُ عند السعر ÷ VIX9D · ÷ VIX · ÷ VIX1D · الميل · الانحناء · عرضُ (طلب–عرض) للعقد $")
    for a, b in ((1, 1), (2, 2), (3, 3), (4, 5), (6, 7), (8, 10), (11, 16)):
        g = [r for r in rows if a <= r["h"] <= b]
        if not g:
            continue
        med = lambda xs: stt.median(xs) if xs else float("nan")  # noqa: E731
        rt = lambda v: med([r["atm"] / vix[v][r["d"]] for r in g if r["d"] in vix[v]])  # noqa: E731
        print(f"  {a}–{b}: {len(g):3d} · {rt('VIX9D'):.3f} · {rt('VIX'):.3f} · {rt('VIX1D'):.3f} · {med([r['slope'] for r in g]):+.3f} · {med([r['curv'] for r in g]):+.3f} · {med([r['w'] for r in g if r['w']]):.3f}")
    print("  مثال آخر يوم:")
    if rows:
        D = max(r["d"] for r in rows)
        for r in [r for r in rows if r["d"] == D][:8]:
            print(f"   {D} h{r['h']} ATM {r['atm']:.2f} ميل {r['slope']:+.3f} انحناء {r['curv']:+.3f} عرض {r['w']}")


asyncio.run(main())

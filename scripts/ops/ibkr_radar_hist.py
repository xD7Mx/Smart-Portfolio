"""‏H205 — أسعارُ عقود الشركات بربع الساعة في نوفمبر وديسمبر 2026 من IBKR، للقراءة وحدها: امتحانُ قاعدة الرادار (‏H187) على أيّامٍ لم تدخل اختيارَها.

القاعدةُ اختيرت على تسعة أيّامٍ (14 إلى 24 ديسمبر) لأنّ الرادارَ بدأ فيها، وIBKR تحفظ تاريخَ العقود التي لم تنتهِ بعد — بصفقاتها وحجمها، وبعرضها وطلبها.
فلكلّ سهمٍ تحرّك 2٪ فأكثر عن إغلاق أمسه بين 10:15 و15:00 تُقرأ عقودُه خارجَ السعر في جهته، لأقرب أجلين قائمين، ثمّ العرضُ والطلب لِما تداول عليه مالٌ كثير.
يُشغَّل داخل حاوية البوّابة بعميلٍ مستقلٍّ للقراءة وحدها:
    docker exec -i sp_ibgw python - [test] < scripts/ops/ibkr_radar_hist.py > radar.csv.gz
المخرَج: النوعُ (‏S سهم · T صفقاتُ العقد · Q عرضُه وطلبُه: ‏o متوسّطُ الطلب وc متوسّطُ العرض)، والرمز، والأجل، والجهة، والحدّ، ووقتُ بداية الربع بالثواني، والأسعارُ الأربعة، والحجم.
"""
import asyncio
import datetime as dt
import gzip
import logging
import sys
import time
from zoneinfo import ZoneInfo

from ib_async import IB, Option, Stock

NY = ZoneInfo("America/New_York")
SYMS = ("AAPL NVDA TSLA AMD META MSFT AMZN GOOGL NFLX ORCL AVGO PLTR COIN MSTR SMCI MU INTC BABA NIO SOFI UBER SHOP CRM ADBE DIS BA JPM XOM SNOW ARM HOOD RIVN LULU COST WMT PYPL TSM "
        "QCOM MRVL DELL CRWD PANW APP RDDT RKLB ASTS IONQ QBTS RGTI OKLO IREN CRWV NBIS CVNA AFRM UPST DKNG GME LLY UNH NKE ROKU ENPH FSLR CLSK MARA RIOT LRCX AMAT HIMS SMR VST CEG GEV NOW NET DDOG "
        "TTD ABNB F BAC C GS CAT FCX TGT ZM LMND SOUN BBAI AI CELH TEM").split()
MOVE, FROM, TO, START, SEE = 2.0, 615, 900, "2026-11-09", 150_000.0
BUDGET = 44 * 60
errs: list = []
logging.getLogger("ib_async").setLevel(logging.CRITICAL)            # ‏D1173: رسائلُها عن تأخّر الردّ تحمل رقمَ الحساب


def log(*a):
    print(*a, file=sys.stderr, flush=True)


def note(reqId, code, msg, contract=None):
    if code not in (2104, 2106, 2107, 2108, 2158):
        errs.append((code, str(msg)[:110]))


def when(b):
    return b.date.astimezone(NY)


def round_first(ks):
    """الحدودُ المستديرة أوّلاً — فعليها يجتمع التداول."""
    return sorted(ks, key=lambda k: (-sum(abs(k / m - round(k / m)) < 1e-6 for m in (2.5, 5, 10, 25, 50, 100)), k))


async def main():
    t0, test = time.time(), "test" in sys.argv[1:]
    budget = 6 * 60 if test else BUDGET
    ib = IB()
    ib.errorEvent += note
    await ib.connectAsync("127.0.0.1", 4002, clientId=95, timeout=20, readonly=True)
    gate, rows, count = asyncio.Semaphore(6), ["kind,s,e,r,k,t,o,h,l,c,v"], {"ok": 0, "none": 0, "late": 0, "row": 0}

    async def hist(c, what, dur="2 M"):
        async with gate:
            if time.time() - t0 > budget or count["row"] >= 18:         # ثمانيةَ عشرَ طلباً متتالياً بلا ردّ: البوّابةُ معلّقة
                return []
            try:
                b = await asyncio.wait_for(ib.reqHistoricalDataAsync(c, "", dur, "15 mins", what, True, 2), 45) or []
                count["row"] = 0
            except Exception as e:                                # noqa: BLE001
                errs.append(("timeout", type(e).__name__))
                count["late"], count["row"], b = count["late"] + 1, count["row"] + 1, []
            count["ok" if b else "none"] += 1
            return b

    def keep(kind, c, bars):
        e, r, k = (c.lastTradeDateOrContractMonth, c.right, f"{c.strike:g}") if kind != "S" else ("", "", "")
        rows.extend(f"{kind},{c.symbol},{e},{r},{k},{int(b.date.timestamp())},{b.open:g},{b.high:g},{b.low:g},{b.close:g},{int(b.volume or 0) if kind != 'Q' else 0}" for b in bars)

    syms = SYMS[:4] if test else SYMS
    st = [Stock(s, "SMART", "USD") for s in syms]
    await ib.qualifyContractsAsync(*st)
    st = [c for c in st if c.conId]
    if not st or not await hist(st[0], "TRADES", "5 D"):
        log("✘ البوّابةُ لا تعطي التاريخَ الآن", errs[:3])
        sys.exit(1)
    log(f"أوّلُ ردٍّ بعد {time.time() - t0:.0f} ث")
    sb = dict(zip([c.symbol for c in st], await asyncio.gather(*(hist(c, "TRADES") for c in st))))
    for c in st:
        keep("S", c, sb[c.symbol])
    log(f"أسهم {sum(bool(b) for b in sb.values())} من {len(syms)} · {time.time() - t0:.0f} ث · أخطاء {errs[:2]}")
    ev = {}
    for s, bars in sb.items():
        days = {}
        for b in bars:
            days.setdefault(when(b).date().isoformat(), []).append(b)
        ds = sorted(days)
        for p, d in zip(ds, ds[1:]):
            if d < START:
                continue
            pc = days[p][-1].close
            for b in days[d]:
                m = when(b).hour * 60 + when(b).minute + 15
                if FROM <= m <= TO and abs(b.close / pc - 1) * 100 >= MOVE:
                    ev.setdefault(s, []).append((d, "C" if b.close > pc else "P", b.close))
                    break
    log(f"أيّامُ حركة {sum(map(len, ev.values()))} على {len(ev)} سهماً")

    async def chain(c):
        async with gate:
            try:
                return await asyncio.wait_for(ib.reqSecDefOptParamsAsync(c.symbol, "", "STK", c.conId), 40)
            except Exception:                                    # noqa: BLE001
                return []
    ask = [c for c in st if c.symbol in ev]
    want = []
    for c, ch in zip(ask, await asyncio.gather(*(chain(c) for c in ask))):
        q = next((x for x in ch if x.exchange == "SMART" and x.tradingClass == c.symbol), None) or next((x for x in ch if x.exchange == "SMART"), None)
        if not q:
            continue
        ex = [e for e in sorted(q.expirations) if "20261226" <= e <= "20270122"]
        ex = list(dict.fromkeys(ex[:1] + [e for e in ex if e in ("20270115",)]))[:2]
        need = set()
        for d, r, px in ev[c.symbol]:
            lo, hi = (px, 1.12 * px) if r == "C" else (.88 * px, px)
            ks = [k for k in q.strikes if lo <= k <= hi]
            near = sorted(ks, key=lambda k: abs(k - px))[:1]
            for k in list(dict.fromkeys(near + round_first(ks)[:3])):
                need.update((e, r, k) for e in ex)
        want += [Option(c.symbol, e, k, r, "SMART", currency="USD", tradingClass=q.tradingClass) for e, r, k in sorted(need)]
    log(f"عقود {len(want)} · {time.time() - t0:.0f} ث")
    hot, days_of = [], {s: {d for d, _, _ in v} for s, v in ev.items()}

    async def one(c):
        b = await hist(c, "TRADES")
        if not b:
            return
        by = {}
        for x in b:
            d = when(x).date().isoformat()
            if d in days_of[c.symbol] and when(x).hour * 60 + when(x).minute + 15 <= TO:
                by[d] = by.get(d, 0) + (x.volume or 0) * (x.average or x.close) * 100
        if by and max(by.values()) >= SEE:
            keep("T", c, b)
            hot.append((max(by.values()), c))
    for i in range(0, len(want), 120):
        await asyncio.gather(*(one(c) for c in want[i:i + 120]))
        log(f"  صفقاتُ {min(i + 120, len(want))} عقداً · عليها مالٌ {len(hot)} · {time.time() - t0:.0f} ث · {count} · {errs[-1:]}")
        if time.time() - t0 > budget * .75 or count["row"] >= 18:
            break
    hot.sort(key=lambda x: -x[0])
    for i in range(0, len(hot), 60):
        part = [c for _, c in hot[i:i + 60]]
        for c, b in zip(part, await asyncio.gather(*(hist(c, "BID_ASK") for c in part))):
            keep("Q", c, b)
    log(f"✔ عرضٌ وطلبٌ لـ{len(hot)} · {len(rows)} سطراً · {time.time() - t0:.0f} ث · {count}")
    ib.disconnect()
    sys.stdout.buffer.write(gzip.compress("\n".join(rows).encode()))


asyncio.run(main())

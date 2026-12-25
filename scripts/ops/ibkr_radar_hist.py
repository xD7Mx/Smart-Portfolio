"""‏H205 — أسعارُ عقود الشركات بربع الساعة في نوفمبر وديسمبر 2026 من IBKR، للقراءة وحدها: امتحانُ قاعدة الرادار (‏H187) على أيّامٍ لم تدخل اختيارَها.

القاعدةُ اختيرت على تسعة أيّامٍ (14 إلى 24 ديسمبر) لأنّ الرادارَ بدأ فيها، وIBKR تحفظ تاريخَ العقود التي لم تنتهِ بعد — بصفقاتها وحجمها، وبعرضها وطلبها.
فلكلّ سهمٍ تحرّك 2٪ فأكثر عن إغلاق أمسه بين 10:15 و15:00 تُقرأ عقودُه خارجَ السعر في جهته، لأقرب أجلين قائمين، ثمّ العرضُ والطلب لِما تداول عليه مالٌ كثير.
يُشغَّل داخل حاوية البوّابة بعميلٍ مستقلٍّ للقراءة وحدها:
    docker exec -i sp_ibgw python - [test | 1 | 2 | 3 | quotes | iv | iv-test] < scripts/ops/ibkr_radar_hist.py > radar-1.csv.gz
البوّابةُ تعطي نحو ستّةَ عشرَ تاريخاً في الدقيقة، فالصفقاتُ على ثلاث دفعات. والعرضُ والطلبُ أبطأُ منها بكثير، فلا يُقرآن إلا لما اختارته القاعدةُ (قائمتُه من المدخَل: ‏PICKS).
و‏iv: السهمُ وتقلّبُه المسعَّر في السوق كلَّ ساعةٍ ثلاثَ سنوات (‏I) — أيمضي السهمُ أكثرَ حين يتهافت الناسُ على عقوده؟
المخرَج: النوعُ (‏S سهم · T صفقاتُ العقد · Q عرضُه وطلبُه: ‏o متوسّطُ الطلب وc متوسّطُ العرض)، والرمز، والأجل، والجهة، والحدّ، ووقتُ بداية الربع بالثواني، والأسعارُ الأربعة، والحجم.
"""
import asyncio
import datetime as dt
import gzip
import logging
import math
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
PICKS = ""
logging.getLogger("ib_async").setLevel(logging.CRITICAL)            # ‏D1173: رسائلُها عن تأخّر الردّ تحمل رقمَ الحساب


def log(*a):
    print(*a, file=sys.stderr, flush=True)


def note(reqId, code, msg, contract=None):
    if code not in (2104, 2106, 2107, 2108, 2158):
        errs.append((code, str(msg)[:110]))


def when(b):
    return b.date.astimezone(NY)


def worth(s, k, days, v, right):
    """ثمنٌ تقريبيٌّ يُختار به ما يقع في سعر القاعدة (3.5$ فأقلّ) — لا يدخل في النتيجة."""
    w = v * (max(days, 1) / 365) ** .5
    d = math.log(s / k) / w + w / 2
    n = lambda x: .5 * (1 + math.erf(x / 2 ** .5))                        # noqa: E731
    p = s * n(d) - k * n(d - w)
    return p if right == "C" else p - s + k


def round_first(ks):
    """الحدودُ المستديرة أوّلاً — فعليها يجتمع التداول."""
    return sorted(ks, key=lambda k: (-sum(abs(k / m - round(k / m)) < 1e-6 for m in (2.5, 5, 10, 25, 50, 100)), k))


async def main():
    t0, mode = time.time(), (sys.argv[1:] or ["1"])[0]
    test = mode == "test"
    budget = 6 * 60 if test else BUDGET
    ib = IB()
    ib.errorEvent += note
    await ib.connectAsync("127.0.0.1", 4002, clientId=88, timeout=20, readonly=True)
    gate, rows, count = asyncio.Semaphore(4), ["kind,s,e,r,k,t,o,h,l,c,v"], {"ok": 0, "none": 0, "late": 0, "row": 0}

    async def hist(c, what, dur="2 M", wait=90, size="15 mins", end=""):
        async with gate:
            if time.time() - t0 > budget or count["row"] >= 18:         # ثمانيةَ عشرَ طلباً متتالياً بلا ردّ: البوّابةُ معلّقة
                return []
            try:
                b = await asyncio.wait_for(ib.reqHistoricalDataAsync(c, end, dur, size, what, True, 2), wait) or []
                count["row"] = 0
            except Exception as e:                                # noqa: BLE001
                errs.append(("timeout", type(e).__name__))
                count["late"], count["row"], b = count["late"] + 1, count["row"] + 1, []
            count["ok" if b else "none"] += 1
            return b

    def keep(kind, c, bars):
        e, r, k = (c.lastTradeDateOrContractMonth, c.right, f"{c.strike:g}") if kind != "S" else ("", "", "")
        rows.extend(f"{kind},{c.symbol},{e},{r},{k},{int(b.date.timestamp())},{b.open:g},{b.high:g},{b.low:g},{b.close:g},{int(b.volume or 0) if kind != 'Q' else 0}" for b in bars)

    if mode == "quotes":
        want = [Option(s, e, float(k), r, "SMART", currency="USD") for s, e, r, k in (x.split("|") for x in PICKS.split())]
        gate = asyncio.Semaphore(3)
        for c, b in zip(want, await asyncio.gather(*(hist(c, "BID_ASK", "7 W", 150) for c in want))):
            keep("Q", c, b)
        log(f"✔ عرضٌ وطلبٌ لـ{len({x.split(',', 5)[1:5].__str__() for x in rows[1:]})} من {len(want)} · {time.time() - t0:.0f} ث · {count} · {errs[-2:]}")
        ib.disconnect()
        sys.stdout.buffer.write(gzip.compress("\n".join(rows).encode()))
        return
    if mode.startswith("iv"):
        names = SYMS[:3] if mode == "iv-test" else SYMS
        cs = [Stock(s, "SMART", "USD") for s in names]
        await ib.qualifyContractsAsync(*cs)

        async def years(c, kind, what):
            end = ""
            for _ in range(1 if mode == "iv-test" else 3):
                b = await hist(c, what, "1 Y", 120, "1 hour", end)
                rows.extend(f"{kind},{c.symbol},,,,{int(x.date.timestamp())},{x.open:g},{x.high:g},{x.low:g},{x.close:g},0" for x in b)
                if not b:
                    return
                end = b[0].date
        for i in range(0, len(cs), 12):
            await asyncio.gather(*(years(c, k, w) for c in cs[i:i + 12] if c.conId for k, w in (("S", "TRADES"), ("I", "OPTION_IMPLIED_VOLATILITY"))))
            log(f"  {min(i + 12, len(cs))} سهماً · {len(rows)} سطراً · {time.time() - t0:.0f} ث · {count} · {errs[-1:]}")
        log(f"✔ {len(rows)} سطراً · {time.time() - t0:.0f} ث")
        ib.disconnect()
        sys.stdout.buffer.write(gzip.compress("\n".join(rows).encode()))
        return
    syms = ["AAPL", "COIN", "MU"] if test else SYMS[int(mode) - 1::3]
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
        ex = [e for e in sorted(q.expirations) if e in ("20261231", "20270115")]
        rt = [math.log(b.close / a.close) for a, b in zip(sb[c.symbol], sb[c.symbol][1:])]
        vol = 1.15 * (sum(x * x for x in rt) / len(rt) * 26 * 252) ** .5
        need = set()
        for d, r, px in ev[c.symbol]:
            for e in ex:
                left = (dt.date.fromisoformat(f"{e[:4]}-{e[4:6]}-{e[6:]}") - dt.date.fromisoformat(d)).days
                if e == "20261231" and d < "2026-12-01":                  # المالُ يومئذٍ في الشهريّ لا في الأسبوعيّ البعيد
                    continue
                ks = [k for k in q.strikes if (k >= px if r == "C" else k <= px) and .75 < k / px < 1.35 and .25 <= worth(px, k, left, vol, r) <= 4.2]
                need.update((e, r, k) for k in round_first(ks)[:2] + sorted(ks, key=lambda k: abs(k - px))[:1])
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
        if time.time() - t0 > budget * .97 or count["row"] >= 18:
            break
    log(f"✔ صفقاتُ {len(hot)} عقداً عليها مال · {len(rows)} سطراً · {time.time() - t0:.0f} ث · {count}")
    ib.disconnect()
    sys.stdout.buffer.write(gzip.compress("\n".join(rows).encode()))


asyncio.run(main())

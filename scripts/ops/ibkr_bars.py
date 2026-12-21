"""المالك 2026-12-21: «نعم ابدأ» (الخطّةُ المجّانية عبر IBKR) — شموعُ الخمس دقائق لسنواتٍ من بوّابة الحساب التجريبيّ، للقراءة وحدها.

يُشغَّل داخل حاوية البوّابة (‏sp_ibgw) بعميلٍ مستقلٍّ للقراءة وحدها (لا يمسّ الوسيطَ ولا الأوامر):
    docker exec -i sp_ibgw python - SPY 10 < scripts/ops/ibkr_bars.py > SPY.csv.gz
شهرٌ في كلّ طلبٍ رجوعاً من اليوم (أو من تاريخٍ ثالثٍ في الأمر: ‏SPY 10 2016-12-28)، وبين الطلبين أربعُ ثوانٍ (حدُّ الستّين طلباً في عشر دقائق لشموع الثواني وحدها)، وما يُرفض يُعاد بعد نصف دقيقة.
المخرَج CSV مضغوطٌ إلى المخرج القياسيّ: الزمنُ (ثوانٍ UTC لبداية الشمعة) والأسعارُ الأربعة والحجمُ ومتوسّطُ السعر المرجَّح بالحجم.
وتقدّمُه وأخطاؤه إلى مخرج الأخطاء. لا يُطبع رقمُ الحساب ولا شيءٌ من بيانات الدخول.
"""
import asyncio
import datetime as dt
import gzip
import sys

from ib_async import IB, Stock

SYM = sys.argv[1] if len(sys.argv) > 1 else "SPY"
YEARS = int(sys.argv[2]) if len(sys.argv) > 2 else 10
END = sys.argv[3] if len(sys.argv) > 3 else ""
errs: list = []


def note(reqId, code, msg, contract=None):
    if code not in (2104, 2106, 2107, 2108, 2158):
        errs.append((code, str(msg)[:120]))


def log(*a):
    print(*a, file=sys.stderr, flush=True)


async def main():
    ib = IB()
    ib.errorEvent += note
    await ib.connectAsync("127.0.0.1", 4002, clientId=92, timeout=20, readonly=True)
    c = Stock(SYM, "SMART", "USD")
    await ib.qualifyContractsAsync(c)
    end = dt.datetime.fromisoformat(END).replace(tzinfo=dt.timezone.utc) if END else dt.datetime.now(dt.timezone.utc)
    stop = end - dt.timedelta(days=365 * YEARS)
    rows: dict = {}
    n = 0
    while end > stop:
        b = None
        for _ in range(4):
            errs.clear()
            try:
                b = await asyncio.wait_for(ib.reqHistoricalDataAsync(c, end, "1 M", "5 mins", "TRADES", True, 2), 120)
            except Exception as e:                               # noqa: BLE001
                errs.append(("timeout", type(e).__name__))
            if b:
                break
            log("  أُعيد الطلب:", end.date(), errs[:2])
            await asyncio.sleep(30)
        if not b:
            log("✘ توقّف عند", end.date(), errs[:2])
            break
        for x in b:
            t = x.date if isinstance(x.date, dt.datetime) else dt.datetime.combine(x.date, dt.time(), dt.timezone.utc)
            rows[int(t.timestamp())] = (x.open, x.high, x.low, x.close, int(x.volume or 0), x.average)
        first = min(x.date for x in b)
        end = (first if isinstance(first, dt.datetime) else dt.datetime.combine(first, dt.time(), dt.timezone.utc)) - dt.timedelta(seconds=1)
        n += 1
        if n % 6 == 0:
            log(f"  {SYM}: {n} طلباً · {len(rows)} شمعة · حتى {end.date()}")
        await asyncio.sleep(4)
    ib.disconnect()
    body = "t,o,h,l,c,v,vwap\n" + "\n".join(f"{t},{o},{h},{l},{c},{v},{w}" for t, (o, h, l, c, v, w) in sorted(rows.items()))
    sys.stdout.buffer.write(gzip.compress(body.encode()))
    log(f"✔ {SYM}: {len(rows)} شمعة في {n} طلباً · من {dt.datetime.fromtimestamp(min(rows), dt.timezone.utc).date() if rows else '—'}")


asyncio.run(main())

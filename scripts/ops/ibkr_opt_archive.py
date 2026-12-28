"""المالك 2026-12-21: «نعم ابدأ» (الخطّةُ المجّانية، الخطوةُ الثانية) — أرشيفٌ يوميٌّ لأسعار العقود الحقيقية دقيقةً بدقيقة من بوّابة IBKR.

IBKR لا تعطي تاريخَ العقود المنتهية (قِيس 2026-12-21: «لا بيانات» لعقد الجمعة)، وتعطي العقودَ القائمة دقيقةً بدقيقة — فيُحفظ كلَّ يومٍ قبل
الإغلاق ما يُحتاج لضبط التسعير: لـSPY وQQQ وIWM، أجلُ اليوم والأجلُ التالي، كلُّ أسعار التنفيذ بين أدنى اليوم وأعلاه (±3)، الشراءُ والبيع،
شموعُ الدقيقة للمنتصف وللطلب والعرض. للقراءة وحدها بعميلٍ مستقلّ، ويُشغَّل داخل حاوية البوّابة:
    docker exec -i sp_ibgw python - < scripts/ops/ibkr_opt_archive.py > YYYY-MM-DD.csv.gz
‏D1105: ومعها عقدُ النطاق اليوميّ الثنائيّ على XSP (‏XSPBW) لأجل اليوم والذي يليه، طلباً وعرضاً، وليومين وبما بعد الإغلاق — ففيه الربعُ الذي
يُشترى فيه النطاق (16:00–16:15) من أمس.
‏D1146 (قِيس 2026-12-23): علق سلّمُ ‏XSPBW ساعةً حتى أُعيدت البوّابة، فضاع معه ما حُفظ من SPY وQQQ وIWM قبله — فلكلّ خطوةٍ وقتٌ لا تتجاوزه،
وخطؤها لا يُضيع ما سبقها. ومعها عقودُ XSP العاديّةُ لأجل الغد (‏H124): العقدان اللذان يشتريهما صقر فعلاً، بطلبهما وعرضهما.
‏D1210 (قِيس 2026-12-28): مرّةُ 15:52 تصل متأخّرةً ربعَ ساعة فينقصها ما بعد 15:42 — ومنه دقيقةُ تنفيذ الامتحان 15:55 — فمرّةٌ ثانيةٌ 16:22 تُكمل اليوم.
ويومُ عطلةٍ تردّ فيه البوّابةُ شموعَ الجلسة السابقة فتُحفظ باسمه — فلا يُحفظ يومٌ شموعُه ليست منه.
المخرَجُ CSV مضغوط: الرمز، الأجل، السعر، الجهة، النوع (‏MIDPOINT · BID_ASK)، الزمن (ثوانٍ UTC)، الأربعة. ولا يعمل خارج 15:30–16:00 بتوقيت نيويورك
إلا بالمعامل now (للتجربة). لا يُطبع رقمُ الحساب ولا شيءٌ من بيانات الدخول.
"""
import asyncio
import datetime as dt
import gzip
import sys
from zoneinfo import ZoneInfo

from ib_async import IB, Contract, Index, Option, Stock

NY = ZoneInfo("America/New_York")
errs: list = []


def note(reqId, code, msg, contract=None):
    if code not in (2104, 2106, 2107, 2108, 2158):
        errs.append((code, str(msg)[:100]))


def log(*a):
    print(*a, file=sys.stderr, flush=True)


STEP = 600          # ثوانٍ: أقصى ما يأخذه صندوقٌ واحد (‏SPY أطولُها نحو ستّ دقائق)
SIDE = 240          # وأقصى ما يأخذه عقدا XSP
BINS = 600          # وعقدُ الغد ‏XSPBW: 240 ثانيةً قطعته قبل عقود الغد نفسِها (قِيس 2026-12-28)
NEAR = .994         # موضعُ ما تشتريه الخطّةُ من السعر — فالأقربُ إليه أوّلاً


async def bounded(name, job, seconds):
    """خطوةٌ بوقتها: ما وصل منها يبقى، وما علق يُترك ويُقال."""
    try:
        await asyncio.wait_for(job, seconds)
    except Exception as e:                                       # noqa: BLE001
        log(f"✘ {name}: {'تجاوز ' + str(seconds) + ' ثانية' if isinstance(e, asyncio.TimeoutError) else type(e).__name__} {errs[:2]}")


async def twins(ib, out, today):
    """بوتاتُ XSP لأوّل أجلٍ بعد اليوم حول المؤشّر (‎−2٪ إلى ‎+0.5٪): شموعُ الدقيقة بالطلب والعرض."""
    x = Index("XSP", "CBOE", "USD")
    await ib.qualifyContractsAsync(x)
    day = await asyncio.wait_for(ib.reqHistoricalDataAsync(x, "", "1 D", "5 mins", "TRADES", True, 2), 60)
    chains = await asyncio.wait_for(ib.reqSecDefOptParamsAsync("XSP", "", "IND", x.conId), 60)
    ch = [c for c in chains if c.tradingClass == "XSP"]
    exps = sorted(e for c in ch for e in c.expirations if e > today)
    if not day or not exps:
        log(f"✘ XSP: لا سلسلة {errs[:2]}"); return
    spot, n0 = day[-1].close, len(out)
    ks = sorted({k for c in ch for k in c.strikes if -.02 <= k / spot - 1 <= .005 and float(k).is_integer()}, reverse=True)
    for k in ks:
        o = Option("XSP", exps[0], k, "P", "SMART", tradingClass="XSP")
        if not await ib.qualifyContractsAsync(o):
            continue
        for b in await asyncio.wait_for(ib.reqHistoricalDataAsync(o, "", "1 D", "1 min", "BID_ASK", True, 2), 60) or []:
            out.append(f"XSP,{exps[0]},{k:g},P,BID_ASK,{int(b.date.timestamp())},{b.open},{b.high},{b.low},{b.close}")
        await asyncio.sleep(0.4)
    log(f"  XSP: أجل {exps[0]} · أسعارُ التنفيذ {len(ks)} · الشموع {len(out) - n0}")


async def binaries(ib, out, today):
    """سلّمُ ‏XSPBW حول المؤشّر (±1.5٪، درجةٌ كلَّ نقطة) — ما لا يصل منه يُترك، ولا يُضيع ما حُفظ قبله."""
    n0, n = len(out), 0
    try:
        x = Index("XSP", "CBOE", "USD")
        await ib.qualifyContractsAsync(x)
        day = await asyncio.wait_for(ib.reqHistoricalDataAsync(x, "", "2 D", "5 mins", "TRADES", True, 2), 60)
        for b in day or []:
            out.append(f"XSP,,,,TRADES,{int(b.date.timestamp())},{b.open},{b.high},{b.low},{b.close}")
        months = sorted({today[:6], (dt.datetime.strptime(today, "%Y%m%d") + dt.timedelta(days=5)).strftime("%Y%m")})
        ds = []
        for m in months:
            ds += await asyncio.wait_for(ib.reqContractDetailsAsync(Contract(secType="OPT", symbol="XSPBW", exchange="CBOE", currency="USD", lastTradeDateOrContractMonth=m)), 60)
        cs = [d.contract for d in ds if d.contract.lastTradeDateOrContractMonth >= today]
        exps, spot = sorted({c.lastTradeDateOrContractMonth for c in cs})[:2], day[-1].close
        for c in sorted((c for c in cs if c.lastTradeDateOrContractMonth in exps and abs(c.strike / spot - 1) <= .015 and float(c.strike).is_integer()),
                        key=lambda c: (c.lastTradeDateOrContractMonth == today, c.right != "C", abs(c.strike / spot - NEAR))):   # ‏D1210: عقودُ الغد التي نشتريها قبل غيرها
            try:
                bs = await asyncio.wait_for(ib.reqHistoricalDataAsync(c, "", "2 D", "1 min", "BID_ASK", False, 2), 60)
            except Exception:                                    # noqa: BLE001
                bs = None
            n += 1
            for b in bs or []:
                out.append(f"XSPBW,{c.lastTradeDateOrContractMonth},{c.strike:g},{c.right},BID_ASK,{int(b.date.timestamp())},{b.open},{b.high},{b.low},{b.close}")
            await asyncio.sleep(0.4)
        log(f"  XSPBW: الآجال {exps} · العقود {n} · الشموع {len(out) - n0}")
    except Exception as e:                                       # noqa: BLE001
        log(f"✘ XSPBW: {type(e).__name__} {errs[:2]}")


async def fund(ib, out, today, sym):
    """عقودُ صندوقٍ واحد لأجل اليوم والذي يليه: كولٌ وبوتٌ بين أدنى اليوم وأعلاه (±3)، بالمنتصف وبالطلب والعرض."""
    nreq = 0
    u = Stock(sym, "SMART", "USD")
    await ib.qualifyContractsAsync(u)
    day = await asyncio.wait_for(ib.reqHistoricalDataAsync(u, "", "1 D", "5 mins", "TRADES", True, 2), 60)
    if not day:
        log(f"✘ {sym}: لا شموعَ لليوم {errs[:2]}"); return
    lo, hi = min(b.low for b in day), max(b.high for b in day)
    chains = await asyncio.wait_for(ib.reqSecDefOptParamsAsync(sym, "", "STK", u.conId), 60)
    ch = next((c for c in chains if c.exchange == "SMART" and c.tradingClass == sym), None)
    if not ch:
        log(f"✘ {sym}: لا سلسلة"); return
    exps = sorted(e for e in ch.expirations if e >= today)[:2]
    ks = sorted(k for k in ch.strikes if round(lo) - 3 <= k <= round(hi) + 3 and float(k).is_integer())
    for exp in exps:
        for k in ks:
            for right in ("C", "P"):
                o = Option(sym, exp, k, right, "SMART", tradingClass=sym)
                if not await ib.qualifyContractsAsync(o):
                    continue
                for what in ("MIDPOINT", "BID_ASK"):
                    errs.clear()
                    try:
                        bs = await asyncio.wait_for(ib.reqHistoricalDataAsync(o, "", "1 D", "1 min", what, True, 2), 60)
                    except Exception:                        # noqa: BLE001
                        bs = None
                    nreq += 1
                    for b in bs or []:
                        out.append(f"{sym},{exp},{k:g},{right},{what},{int(b.date.timestamp())},{b.open},{b.high},{b.low},{b.close}")
                    await asyncio.sleep(0.6)
    log(f"  {sym}: الآجال {exps} · أسعارُ التنفيذ {len(ks)} ({ks[0] if ks else '—'}–{ks[-1] if ks else '—'}) · الطلبات {nreq}")


def due(now) -> bool:
    """مرّتان في يوم العمل: قبل الإغلاق (تحفظ اليومَ إن تعذّر ما بعده)، وبعده بعشرين دقيقةً (تُكمله)."""
    m = now.hour * 60 + now.minute
    return now.weekday() < 5 and (930 <= m < 960 or 980 <= m < 1010)


async def traded(ib, day) -> bool:
    """أشموعُ البوّابة من هذا اليوم؟ — في العطلة تردّ شموعَ الجلسة السابقة."""
    x = Stock("SPY", "SMART", "USD")
    await ib.qualifyContractsAsync(x)
    b = await asyncio.wait_for(ib.reqHistoricalDataAsync(x, "", "1 D", "5 mins", "TRADES", True, 2), 60)
    return bool(b) and b[-1].date.astimezone(NY).date() == day


async def main():
    now = dt.datetime.now(NY)
    if "now" not in sys.argv and not due(now):
        log("خارجَ النافذة (15:30–16:00 و16:20–16:50 بتوقيت نيويورك) — لا شيء"); return
    ib = IB()
    ib.errorEvent += note
    await ib.connectAsync("127.0.0.1", 4002, clientId=93, timeout=20, readonly=True)
    try:
        fresh = await traded(ib, now.date())
    except Exception as e:                                       # noqa: BLE001
        fresh = True
        log(f"✘ يومُ الشموع: {type(e).__name__} {errs[:2]}")      # تعذّرت القراءة: يُحفظ ما يصل كما كان
    if not fresh:
        ib.disconnect(); log("لا جلسةَ اليوم — لا يُحفظ شيء"); return
    out = ["sym,exp,strike,right,what,t,o,h,l,c"]
    today = now.strftime("%Y%m%d")
    for sym in ("SPY", "QQQ", "IWM"):
        await bounded(sym, fund(ib, out, today, sym), STEP)
    await bounded("XSP", twins(ib, out, today), SIDE)
    await bounded("XSPBW", binaries(ib, out, today), BINS)
    ib.disconnect()
    sys.stdout.buffer.write(gzip.compress("\n".join(out).encode()))
    log(f"✔ {len(out) - 1} شمعة")


asyncio.run(main())

"""المالك 2026-12-22: «معقول لم نجد طريقةً لعقود الشركات الأمريكية؟» — التقلّبُ الضمنيُّ اليوميُّ لثلاثين يوماً لكبرى الشركات من IBKR، للقراءة وحدها.

بلا أسعار عقودٍ تاريخيّةٍ لا يُقاس عقدُ شركةٍ إلا بتقديرٍ من مؤشّر الخوف، وهو يُخطئ في الشركات أكثرَ ممّا يُخطئ في المؤشّر. وIBKR تحفظ لكلّ سهمٍ
تقلّبَ عقوده الضمنيَّ يوماً بيوم — فمنه سعرُ العقد كما كان، ومنه يُعرف متى تُباع العقودُ غاليةً ومتى رخيصة، وكم يدفع السوقُ ثمناً لليلة الأرباح.
يُشغَّل داخل حاوية البوّابة بعميلٍ مستقلٍّ للقراءة وحدها:
    docker exec -i sp_ibgw python - < scripts/ops/ibkr_iv.py > iv30.csv.gz
طلبٌ واحدٌ لكلّ سهم (عشرون سنة، شمعةٌ يومية). والمخرَجُ CSV مضغوط: الرمزُ والتاريخُ والافتتاحُ والأعلى والأدنى والإغلاق. لا يُطبع شيءٌ من الحساب.
"""
import asyncio
import gzip
import sys

from ib_async import IB, Stock

FUNDS = "XLF XLE XLU XLP XLRE XLB EEM EFA FXI EWZ KWEB KRE GDX SLV TLT HYG XBI XLK XLY XLI XLV XLC SMH ARKK TQQQ SOXL IBIT USO GLD DIA RSP".split()     # ‏H084: صناديقُ رخيصةُ السعر عقودُها نشطة
STOCKS = ("AAPL ABBV ABT ACN ADBE ADP AIG AMAT AMD AMGN AMZN ARM AVGO AXP BA BABA BAC BK BKNG BLK BMY C CAT CHTR CL CMCSA COIN COP COST CRM CRWD CSCO CVS CVX DE DHR DIS DUK EMR F FDX "
          "GD GE GILD GM GOOGL GS HD HON HOOD IBM INTC INTU ISRG JNJ JPM KLAC KO LIN LLY LMT LOW LRCX LULU MA MCD MDLZ MDT MET META MMM MO MRK MS MSFT MSTR MU NEE NFLX NIO NKE NOW NVDA ORCL "
          "PANW PEP PFE PG PLTR PM PYPL QCOM RIVN RTX SBUX SCHW SHOP SMCI SNOW SO SOFI SPG T TGT TMO TSLA TSM TXN UBER UNH UNP UPS USB V VZ WFC WMT XOM SPY QQQ IWM").split()
# ‏H090: شركاتٌ لم تدخل أيّ قياسٍ سابق — امتحانُ القاعدة المجمَّدة على أسماءٍ جديدة
SET_B = ("AES BAX BCE BEN BP BSX CAG CNP CPB CTVA DOC DOW EPD ET EXC FE FITB GIS HBAN HPQ HRL HST INVH IP IVZ KDP KEY KHC KIM KMI LUV LYB MNST NI NNN NVO PCG PPL RF TAP TFC UDR VICI WY "   # الرخيصةُ أوّلاً: عقودُها وحدها في متناول 200$
         "AEP D XEL WEC ES EIX PEG CMS PCG AES EVRG LNT OGE ETR ED DTE AEE SRE KHC GIS CPB CAG HRL KDP KVUE MNST KR SYY ADM "
         "TSN TAP CHD KMB CLX O HST KIM VICI WPC WY INVH UDR VTR DOC NNN EQR KMI WMB OKE EPD ET MPLX ENB TRP HBAN KEY RF CFG TFC FITB PRU AFL TRV "
         "ALL L WRB HIG PFG BEN IVZ BAX BSX CAH CSX NSC WM RSG CARR OTIS MAS FAST JCI PCAR CTVA DOW LYB IP HPQ HPE GLW CTSH PAYX NVO GSK SNY UL BUD "
         "BP SHEL NGG BCE EBAY FOXA LUV DAL MARA RIOT IBIT ").split()
SET_B = list(dict.fromkeys(SET_B))
SYMS = {"stocks": STOCKS, "B": SET_B}.get((sys.argv[1:] or [""])[0]) or sys.argv[1:] or FUNDS
errs: list = []


def note(reqId, code, msg, contract=None):
    if code not in (2104, 2106, 2107, 2108, 2158):
        errs.append((code, str(msg)[:110]))


def log(*a):
    print(*a, file=sys.stderr, flush=True)


async def main():
    ib = IB()
    ib.errorEvent += note
    await ib.connectAsync("127.0.0.1", 4002, clientId=97, timeout=20, readonly=True)
    out, empty, run = ["s,d,o,h,l,c"], [], 0
    for i, s in enumerate(SYMS):
        c, b = Stock(s, "SMART", "USD"), None
        await ib.qualifyContractsAsync(c)
        for yrs in ("20 Y", "10 Y", "5 Y"):                       # سهمٌ حديثٌ يرفض المدّةَ الأطول
            errs.clear()
            try:
                b = await asyncio.wait_for(ib.reqHistoricalDataAsync(c, "", yrs, "1 day", "OPTION_IMPLIED_VOLATILITY", True, 1), 40)
            except Exception as e:                               # noqa: BLE001
                errs.append(("timeout", type(e).__name__))
            await asyncio.sleep(2.5)
            if b or any(k == "timeout" for k, _ in errs):       # مهلةٌ ليست رفضاً للمدّة: لا تُعاد بمدّةٍ أقصر
                break
        if not b:
            empty.append(s)
            run += 1
            log("  بلا بيانات:", s, errs[:2])
            if run >= 5:                                         # توقّف المصدر: يُسلَّم ما جُمع ولا يضيع
                log("✘ خمسةُ رموزٍ متتاليةٍ بلا بيانات — يُسلَّم ما جُمع")
                break
            continue
        run = 0
        out += [f"{s},{str(x.date)[:10]},{x.open:.5g},{x.high:.5g},{x.low:.5g},{x.close:.5g}" for x in b if x.close and x.close > 0]
        if i % 12 == 0:
            log(f"  {s}: {len(b)} يوماً من {b[0].date} إلى {b[-1].date} · آخرُه {b[-1].close:.3f}")
    ib.disconnect()
    if len(out) > 1:
        sys.stdout.buffer.write(gzip.compress("\n".join(out).encode()))
    log(f"✔ {len(SYMS) - len(empty)} رمزاً من {len(SYMS)} · {len(out) - 1} سطراً · بلا بيانات: {' '.join(empty) or 'لا شيء'}")


asyncio.run(main())

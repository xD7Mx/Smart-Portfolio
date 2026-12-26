#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها — مسارُ CVD D7M بعد نشره (‏D1160): لونُ كلّ جلسةٍ من شموع الخادم نفسِها، وأمرُ الأخضر لو جاء الآن، وحالُ الدفتر والوظيفة. لا يكتب شيئاً ولا يرسل أمراً."""
import asyncio
import datetime as dt
import sys
from zoneinfo import ZoneInfo

sys.path.insert(0, "/app")
from app.services import broker_cvd as CV                           # noqa: E402
from app.services import broker_flow as FL                          # noqa: E402
from app.services import broker_mirror as BM                        # noqa: E402
from app.services import saqr_range as RG                           # noqa: E402
from app.services.live_quote import must_quotes                     # noqa: E402
from app.services.market_data import market_service as M            # noqa: E402

NY = ZoneInfo("America/New_York")
SIDE = {1: "أخضر", -1: "أحمر", 0: "بلا لون"}
WEEK = {1: "صاعد", -1: "هابط", 0: "لا يُعرف"}                        # ‏D1161


async def main():
    now = dt.datetime.now(dt.timezone.utc)
    bars, nq = [await M.get_bars(x, "5m") or [] for x in (FL.SYM, CV.NQ)]
    D, N = FL.days(bars, now), FL.days(nq, now)
    ds = sorted(D)
    for sym, x in ((FL.SYM, D), (CV.NQ, N)):
        k = sorted(x)
        print(f"شموع {sym}: {len(k)} جلسة، منها كاملةٌ {sum(len(x[d]) >= CV.FULL for d in k)} · من {k[0]} إلى {k[-1]}" if k else f"شموع {sym}: لا شيء")
    n = 0
    for d in ds[-45:]:                                              # ‏D1182: ما كان الخادمُ سيفعله في كلّ جلسة
        at = dt.datetime(d.year, d.month, d.day, 14, 1, tzinfo=NY)
        if at > now:
            continue
        t, s, c, by, w, err = CV.first({k: v for k, v in D.items() if k <= d}, at, {k: v for k, v in N.items() if k <= d})
        if not t:
            print(f"  {d} ({len(D[d])} شمعة): {err or 'بلا شراء'} · اللون {SIDE[s]} · الأسبوع {WEEK[w]}")
            continue
        S, end, n = D[d][t][3], D[d][max(D[d])][3], n + (s > 0)
        got = 200 * min(max((end - (S - 2 * S / 740)) / (2 * S / 740), 0), 1)
        print(f"  {d}: {SIDE[s]} بإشارة {by} عند {t.astimezone(NY):%H:%M} · SPY {S:.2f} ثمّ الإغلاق {end:.2f} ({100 * (end / S - 1):+.2f}٪)" + (f" · يدفع العقدان نحو {got:.0f}$" if s > 0 else "") + f" · الأسبوع {WEEK[w]}")
    print("إشاراتٌ خضراء:", n)
    q = await must_quotes([FL.SYM, RG.IDX, RG.VOL]) or {}
    x, v = ((q.get(k) or {}).get("regularMarketPrice") for k in (RG.IDX, RG.VOL))
    print(f"المؤشّر {x} · خوفُ اليوم الواحد {v}")
    if x and v:
        for cash in (250.0, 120.0, 80.0):
            print(f"  لو جاءت الإشارةُ 10:30 والرصيدُ {cash:.0f}$: {CV.choose(float(x), float(v), 1.0, cash)}")
    print("الدفتر:", CV.view())
    from app.services import saqr_trader as T
    print("أوامرُ صقر مفعّلة:", BM.enabled(T.load(market="us")), "· الدقيقةُ الآن:", now.astimezone(NY).strftime("%Y-%m-%d %H:%M"), "نيويورك")


asyncio.run(main())

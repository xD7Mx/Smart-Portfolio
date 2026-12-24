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
    bars = await M.get_bars(FL.SYM, "5m") or []
    D = FL.days(bars, now)
    ds = sorted(D)
    print(f"شموع SPY: {len(ds)} جلسة، منها كاملةٌ {sum(len(D[d]) >= CV.FULL for d in ds)} · من {ds[0]} إلى {ds[-1]}")
    for d in ds[-14:]:
        at = dt.datetime(d.year, d.month, d.day, 14, 1, tzinfo=NY)
        if at > now:
            continue
        t, s, c, by, _, err = CV.first([b for b in bars if str(b["date"])[:10] <= d.isoformat()], at)
        end = D[d][max(D[d])][3]
        what = err or SIDE[s] + (" بلا شراء" if s and not t else " بالدايفرجنس" if by == "div" else "")
        print(f"  {d} ({len(D[d])} شمعة): {what}" + (f" عند {t.astimezone(NY):%H:%M} · SPY {c:.2f} ثمّ الإغلاق {end:.2f} ({100 * (end / c - 1):+.2f}٪)" if t else "") + f" · الأسبوع {WEEK[CV.week(bars, at)]}")
    q = await must_quotes([FL.SYM, RG.IDX, RG.VOL]) or {}
    x, v = ((q.get(k) or {}).get("regularMarketPrice") for k in (RG.IDX, RG.VOL))
    print(f"المؤشّر {x} · خوفُ اليوم الواحد {v}")
    if x and v:
        for cash in (250.0, 120.0, 80.0):
            print(f"  لو جاء الأخضرُ 10:30 والرصيدُ {cash:.0f}$: {CV.choose(float(x), float(v), 1.0, cash)}")
    print("الدفتر:", CV.view())
    from app.services import saqr_trader as T
    print("أوامرُ صقر مفعّلة:", BM.enabled(T.load(market="us")), "· الدقيقةُ الآن:", now.astimezone(NY).strftime("%Y-%m-%d %H:%M"), "نيويورك")


asyncio.run(main())

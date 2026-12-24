#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها — ‏D1154 · ‏D1156 بعد النشر: أتقرأ الدالّتان بياناتِ الخادم الحقيقيّة كما قِيستا؟ لا يرسل أمراً ولا يكتب دفتراً.

- شموعُ SPY من مزوّد التطبيق: آخرُها ووقتُها، وأوّلُ اتّفاقٍ على الهبوط في كلٍّ من آخر عشر جلسات.
- الخطّةُ السريعة: دفترُها، وما كانت تشتريه بقراءة السوق الآن — وسعرُها المحسوب مقابلَ ما نُفّذ به كلُّ أمرٍ في امتحان الليالي الماضية (الحسابُ التجريبيّ).
"""
import asyncio
import datetime as dt
import sys
from zoneinfo import ZoneInfo

sys.path.insert(0, "/app")
from app.services import broker_drill_idx as BX                     # noqa: E402
from app.services import broker_fast as FA                          # noqa: E402
from app.services import broker_flow as FL                          # noqa: E402
from app.services import saqr_range as RG                           # noqa: E402
from app.services import saqr_replay as RP                          # noqa: E402
from app.services import saqr_trader as T                           # noqa: E402

NY, UTC = ZoneInfo("America/New_York"), dt.timezone.utc


async def main():
    from app.services.market_data import market_service as M
    from app.services.saqr_rebound import _next_day
    b = await M.get_bars(FL.SYM, "5m") or []
    print(f"شموع {FL.SYM}: {len(b)} · الأولى {b[0]['date'] if b else '—'} · الأخيرة {b[-1]['date'] if b else '—'} · مفاتيحها {sorted(b[-1]) if b else '—'}")
    d = dt.datetime.now(NY).date()
    for _ in range(10):
        d = _next_day(d, -1)
        end = dt.datetime(d.year, d.month, d.day, 16, 0, tzinfo=NY).astimezone(UTC)
        t, c, err = FL.first(b, end)
        print(f"  {d} · " + (f"اتّفقت {t.astimezone(NY):%H:%M} عند {c:.2f}" if t else err or "لم تتّفق"))
    v, now = FA.view(), T._now()
    print("الخطّة:", v and {k: v[k] for k in ("n", "value", "left", "on", "why", "rows", "past")}, "· التدفّق:", FL.view())
    x, err = await RG.read(now)
    if x and x.get("seen") and x.get("vol"):
        for name, s in (("ليلة قوّة", True), ("غيرها", False)):
            print(f"  لو كان القرار الآن ({x['seen']:.2f} · VIX1D {x['vol']:.2f}) — {name}:", FA.pick(21, s, 250.0, 250.0, x["seen"], x["vol"]))
    else:
        # قبل الافتتاح «سعرُ الآن» عند المزوّد إغلاقُ أمس و«الإغلاقُ السابق» ما قبله — فالاختلافُ منه لا من التاريخ
        from app.services.live_quote import must_quotes
        q = await must_quotes([RG.IDX, RG.VOL]) or {}
        r, z = q.get(RG.IDX) or {}, q.get(RG.VOL) or {}
        px, at, vol = r.get("regularMarketPrice"), r.get("regularMarketTime"), z.get("regularMarketPrice")
        print("  القراءة:", err or "بلا VIX1D الآن", "· السعر", px, dt.datetime.fromtimestamp(at, NY) if at else "—", "· السابق", r.get("regularMarketPreviousClose"),
              "· التاريخ", [(str(x["date"])[:10], x["close"]) for x in (await M.get_bars(RG.IDX, "1d") or [])[-3:]], "· VIX1D", vol)
        if px and vol:
            for name, y in (("ليلة قوّة", True), ("غيرها", False)):
                print(f"  لو كان القرار بإغلاق أمس — {name}:", FA.pick(21, y, 250.0, 250.0, px, vol))
    for r in BX.load()["rows"][-16:]:
        if r.get("px") and r.get("spx") and r.get("vol"):
            print(f"  امتحان {r['date']} {r['k']}: المحسوب {RP.ask(r['spx'] / 10, r['k'], r['vol'], 'C', 1):.2f} · نُفّذ {r['px']:.2f} · العرض {r.get('bid')}–{r.get('ask')} · {r['state']}")


asyncio.run(main())

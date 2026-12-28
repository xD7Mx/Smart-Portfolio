#!/usr/bin/env python3
"""مسبارُ جودة الأخبار (D1207) — قراءةٌ فقط: كم خبراً من وسيلةٍ معتمدةٍ وكم من غيرها، وما العناوينُ التي ليست إلا سعراً.

لا يُطبع اسمُ شركةٍ منسوبةٍ إلى محفظة: العناوينُ المطبوعةُ من أخبار السوق العامّة وحدها (بلا رمزِ شركة).
"""
import asyncio
import collections
import re
import sys

sys.path.insert(0, "/app")
PRICE = re.compile(r"سهم|أسهم|سعر|أسعار|تاسي|المؤشر|مؤشر|نقطة|الذهب|الدولار|النفط|برنت|بيتكوين")


async def main():
    from sqlalchemy import select
    from app.core.database import AsyncSessionLocal
    from app.models.market import MarketNews
    from app.services import news_fetcher as NF
    from app.services.news_fetcher import TRUSTED_SOURCES
    judge = getattr(NF, "is_news", None)
    async with AsyncSessionLocal() as db:
        rows = (await db.execute(select(MarketNews.headline, MarketNews.provider, MarketNews.company_symbol, MarketNews.category)
                                 .order_by(MarketNews.published_at.desc()))).all()
    ok = lambda p: (p or "").strip() in TRUSTED_SOURCES
    print(f"المخزون {len(rows)} · من وسيلةٍ معتمدة {sum(ok(r[1]) for r in rows)} · منسوبٌ إلى شركةٍ من غيرها {sum(1 for r in rows if r[2] and not ok(r[1]))}")
    print("غيرُ المعتمدة:", " · ".join(f"{k} {v}" for k, v in collections.Counter((r[1] or "?") for r in rows if not ok(r[1])).most_common(25)))
    gen = [r for r in rows if not r[2] and ok(r[1])]
    price = [r for r in gen if PRICE.search(r[0] or "")]
    print(f"أخبارُ السوق العامّة {len(gen)} · فيها كلمةُ سعرٍ {len(price)}")
    if judge:
        out = [r for r in gen if not judge(r[0])]
        print(f"تُسقطها قاعدةُ «سعرٌ بلا خبر»: {len(out)} من {len(gen)}")
        for r in out[:60]:
            print("  ✖", (r[0] or "")[:150])
        price = [r for r in price if judge(r[0])]
    for r in price[:170]:
        print("  •", (r[0] or "")[:150])

asyncio.run(main())

#!/usr/bin/env python3
"""عيّنةُ المراجعة الأسبوعية: خمسُ شركاتٍ تتبدّل كلَّ أسبوع بسعرها وتوزيعاتها وتاريخ قوائمها كما يعرضها التطبيق، وما تغيّره بدايةُ السنة.

    docker exec sp_backend python /app/scripts/audit/weekly_sample_probe.py      (مهمّةُ ‏ops: ‏probe)

قارئٌ فقط، وبياناتُ سوقٍ عامّةٌ وحدَها: لا شيءَ من حساب أحد، والشركاتُ بقرعةٍ من السوق كلِّه.
"""
import asyncio
import collections
import datetime as dt
import random
import sys

sys.path.insert(0, "/app")
from app.services import argaam_results as AR  # noqa: E402
from app.services import content_engine as CE  # noqa: E402
from app.services import lastgood, tadawul_dividends as TD, tadawul_xbrl as TX  # noqa: E402
from app.services.market_screener import get_cached_screener  # noqa: E402

now = dt.datetime.now(dt.timezone.utc)
rows = {str(r["symbol"]).replace(".SR", ""): r for r in get_cached_screener() or []}
y, w, _ = now.isocalendar()
pick = random.Random(y * 100 + w).sample(sorted(rows), min(5, len(rows)))


async def main():
    print(f"١ العيّنة (الأسبوع {w} من {y}):")
    for s in pick:
        r, d, x = rows[s], await TD.read(s) or {}, TX.for_symbol(s) or {}
        h = (d.get("history") or [])[-3:]
        print(f"  {s} {str(r.get('name'))[:28]} · سعر {r.get('price')} ({r.get('change_pct')}%) · عائدُ التوزيع {r.get('dividend_yield')} ({r.get('dividend_yield_source')}) · التوزيعات {[(i['date'], i['amount']) for i in h]} · قوائم {r.get('stmt_asof')} · سنويّ {[p.get('as_of') for p in (x.get('annual') or [])][-1:]} · ربعيّ {[p.get('as_of') for p in (x.get('quarterly') or [])][-1:]}")
    rec = lastgood.load(AR.STORE_KEY) or {}
    print("٢ نتائجُ «أرقام» المحفوظة:", {"قُرئت": rec.get("at"), "السنة": rec.get("year"), "ربعيّ": len(rec.get("quarter") or {}), "سنويّ": len(rec.get("annual") or {})})
    for k in ("quarter", "annual"):
        v = list((rec.get(k) or {}).values())
        print("  ", k, "عناوين", collections.Counter((i.get("prev_label"), i.get("current_label")) for i in v).most_common(2), "· بلا رقمٍ حاليّ", sum(i.get("current") is None for i in v), "· تواريخ", sorted({str(i.get("date")) for i in v})[-3:])
    last = collections.Counter(max((p.get("year") or 0 for p in (TX.for_symbol(s) or {}).get("annual") or []), default=0) for s in rows)
    print("٣ آخرُ سنةٍ ماليةٍ مقروءة:", dict(sorted(last.items())), "· قُرئت آخرَ الأيام:", dict(sorted(collections.Counter(str((TX.for_symbol(s) or {}).get("as_of")) for s in rows).items())[-6:]))
    was = (now - dt.timedelta(days=now.timetuple().tm_yday)).date()
    titles = [str(e.get("title") or "") for e in CE._cal_load_store().values()]
    off = [t for t in titles if CE._headline_is_stale_period(t) and not CE._headline_is_stale_period(t, was)]
    print(f"٤ المفكرة: محفوظٌ {len(titles)} · يُرفض منذ بداية السنة وحدَها {len(off)}")
    for t in off[:12]:
        print("    ", t[:150])
    ev = await CE.market_wide_events() if titles else []          # مخزنٌ فارغٌ يبنيه النداءُ من الشبكة — فلا يُنادى
    print("   المعروضُ الآن:", len(ev), dict(collections.Counter(str(e.get("date_kind")) for e in ev)), "· آخرُها", sorted(str(e.get("date")) for e in ev if e.get("date"))[-3:])


asyncio.run(main())

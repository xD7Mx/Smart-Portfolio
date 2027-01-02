#!/usr/bin/env python3
"""ما تغيّره بدايةُ السنة في ثلاث قراءات: صفحةُ النتائج في «أرقام» (أيُّ فترةٍ تحمل كلُّ صفحة)، وبوّابةُ المفكرة، واستكمالُ القوائم من PDF — قارئٌ فقط.

    docker exec sp_backend python /app/scripts/audit/argaam_year_probe.py      (مهمّةُ ‏ops: ‏probe)

خمسةُ نداءاتٍ متباعدةٌ إلى «أرقام»، وقوائمُ شركةٍ واحدةٍ من «تداول». بياناتُ سوقٍ عامّةٌ وحدَها.
"""
import asyncio
import collections
import datetime as dt
import sys
import time

sys.path.insert(0, "/app")
from app.services import argaam_results as AR  # noqa: E402
from app.services import content_engine as CE  # noqa: E402
from app.services import tadawul_pdf as TP  # noqa: E402
from app.services.argaam_ids import build  # noqa: E402
from app.services.tadawul_http import fetch as http  # noqa: E402


async def main():
    ids, now = await build(), dt.datetime.now(dt.timezone.utc)
    year = now.year - (now.month <= 3)                            # سنةُ آخر ربعٍ منشور
    for last in (1, 2, 3, 4, 5):
        st, body = await http(f"{AR.BASE}/ar/company/financial-result/market/3/fptype/{AR.QUARTER}/{year}/{last}", referer=AR.BASE + "/ar")
        v = list(AR.parse(body or "", ids)[0].values())
        print("ربعيّ", year, f"/{last} ·", st, "· صفوف", len(v), collections.Counter((i["prev_label"], i["current_label"]) for i in v).most_common(1),
              "· بلا حاليّ", sum(i["current"] is None for i in v), "· الراجحي", {k: (AR.parse(body or "", ids)[0].get("1120") or {}).get(k) for k in ("date", "prev", "current")})
        await asyncio.sleep(3)
    ev = list(CE._cal_load_store().values())
    print("المفكرة بالمصدر والنوع:", dict(collections.Counter((str(e.get("source")), str(e.get("date_kind"))) for e in ev)))
    t = "إعلان شركة عن النتائج المالية السنوية المنتهية في {}-12-31"
    print("عنوانُ نتائج السنة الماضية منشوراً اليوم:", CE.calendar_entry(t.format(now.year - 1), now.isoformat()), "· وعنوانُ توزيعها:", CE.calendar_entry(f"شركة توزّع أرباحاً نقدية عن النصف الثاني {now.year - 1}", now.isoformat()))
    a = time.time()
    links, why = await TP.pdf_links("7020")
    due = [f for f in links[:16] if not f["filed"] or int(f["filed"][:4]) > now.year - 2]
    got = await TP.read_annuals("7020", after_year=now.year - 2, ref_shares=None)
    print(f"استكمالُ PDF لشركةٍ واحدة: ملفّاتٌ {len(due)} من {len(links)} ({why}) · {time.time() - a:.0f} ث · سنواتٌ جديدة {len(got)}")


asyncio.run(main())

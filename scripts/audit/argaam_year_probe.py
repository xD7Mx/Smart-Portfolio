#!/usr/bin/env python3
"""ما تغيّره بدايةُ السنة في قراءتين: صفحةُ النتائج في «أرقام» (أيُّ فترةٍ تحمل كلُّ صفحة)، وبوّابةُ المفكرة — قارئٌ فقط.

    docker exec sp_backend python /app/scripts/audit/argaam_year_probe.py      (مهمّةُ ‏ops: ‏probe)

أربعةُ نداءاتٍ متباعدةٌ إلى «أرقام». بياناتُ سوقٍ عامّةٌ وحدَها.
"""
import asyncio
import collections
import datetime as dt
import sys

sys.path.insert(0, "/app")
from app.services import argaam_results as AR  # noqa: E402
from app.services import content_engine as CE  # noqa: E402
from app.services import lastgood  # noqa: E402
from app.services.argaam_ids import build  # noqa: E402
from app.services.tadawul_http import fetch as http  # noqa: E402


async def main():
    ids, now = await build(), dt.datetime.now(dt.timezone.utc)
    old = (lastgood.load(AR.STORE_KEY) or {}).get("quarter") or {}
    for year, last in ((now.year - 2, 2), (now.year - 2, 4), (now.year - 2, 5), (now.year - 1, 4)):      # سنةٌ مكتملةٌ تُظهر معنى كلّ رقم
        st, body = await http(f"{AR.BASE}/ar/company/financial-result/market/3/fptype/{AR.QUARTER}/{year}/{last}", referer=AR.BASE + "/ar")
        got = AR.parse(body or "", ids)[0]
        v = list(got.values())
        flip = [s for s, i in got.items() if isinstance(i["change_pct"], (int, float)) and isinstance((old.get(s) or {}).get("change_pct"), (int, float)) and (i["change_pct"] >= 0) != (old[s]["change_pct"] >= 0)]
        print("ربعيّ", year, f"/{last} ·", st, "· صفوف", len(v), collections.Counter((i["prev_label"], i["current_label"]) for i in v).most_common(1),
              "· بلا حاليّ", sum(i["current"] is None for i in v), "· انقلب اتّجاهُ النموّ عن المحفوظ", len(flip))
        await asyncio.sleep(3)
    ev = list(CE._cal_load_store().values())
    print("المفكرة بالمصدر والنوع:", dict(collections.Counter((str(e.get("source")), str(e.get("date_kind"))) for e in ev)))
    t = "إعلان شركة عن النتائج المالية السنوية المنتهية في {}-12-31"
    print("عنوانُ نتائج السنة الماضية منشوراً اليوم:", CE.calendar_entry(t.format(now.year - 1), now.isoformat()), "· وعنوانُ توزيعها:", CE.calendar_entry(f"شركة توزّع أرباحاً نقدية عن النصف الثاني {now.year - 1}", now.isoformat()))


asyncio.run(main())

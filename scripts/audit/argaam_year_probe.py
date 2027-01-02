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
    new, syms, today = got, sorted(old), now.date()
    from app.services import saqr_sa as SA
    for day in (dt.date(now.year - 1, 12, 20), today):
        was = {x: SA.results_of(x, day)[0] for x in syms}
        keep, AR.for_symbol = AR.for_symbol, (lambda x, n=new: {"quarter": n.get(str(x).replace(".SR", ""))} if n.get(str(x).replace(".SR", "")) else {})
        now_ = {x: SA.results_of(x, day)[0] for x in syms}
        AR.for_symbol = keep
        print("حالُ النتائج بتاريخ", day, dict(collections.Counter(was.values())), "· وبالربع الأحدث", dict(collections.Counter(now_.values())), "· تبدّل الحكمُ في", sum(was[x] != now_[x] for x in syms))
    from app.services import statement_merge as SM, tadawul_xbrl as TX
    bad = []
    for x in syms:
        rows = TX.for_symbol(x, "annual")
        out = SM.complete(x, [dict(r) for r in rows], argaam=AR.for_symbol(x) or None) if rows else []
        if out and (out[-1].get("field_sources") or {}).get("net_income") == "أرقام: جدولُ النتائج":
            a = AR.for_symbol(x)
            bad.append((x, out[-1].get("year"), out[-1].get("net_income"), {k: {i: (a.get(k) or {}).get(i) for i in ("prev", "current")} for k in ("annual", "quarter")}))
    print("سنةٌ أُكمل ربحُها من جدول «أرقام»:", len(bad), bad[:12])
    ev = list(CE._cal_load_store().values())
    print("المفكرة بالمصدر والنوع:", dict(collections.Counter((str(e.get("source")), str(e.get("date_kind"))) for e in ev)))
    t = "إعلان شركة عن النتائج المالية السنوية المنتهية في {}-12-31"
    print("عنوانُ نتائج السنة الماضية منشوراً اليوم:", CE.calendar_entry(t.format(now.year - 1), now.isoformat()), "· وعنوانُ توزيعها:", CE.calendar_entry(f"شركة توزّع أرباحاً نقدية عن النصف الثاني {now.year - 1}", now.isoformat()))


asyncio.run(main())

#!/usr/bin/env python3
"""صفحةُ النتائج في «أرقام» بسنتين: أيُّ فترةٍ تحمل كلُّ صفحة وكم شركةً لها رقم — قارئٌ فقط، أربعةُ نداءاتٍ متباعدة.

    docker exec sp_backend python /app/scripts/audit/argaam_year_probe.py      (مهمّةُ ‏ops: ‏probe)
"""
import asyncio
import collections
import datetime as dt
import sys

sys.path.insert(0, "/app")
from app.services import argaam_results as AR  # noqa: E402
from app.services.argaam_ids import build  # noqa: E402


async def main():
    ids, year = await build(), dt.datetime.now(dt.timezone.utc).year
    print("معرِّفات:", len(ids))
    for name, fp in (("ربعيّ", AR.QUARTER), ("سنويّ", AR.ANNUAL)):
        for yy in (year - 1, year):
            body, why = await AR.fetch(fp, yy)
            if why:
                print(name, yy, "تعذّر:", why)
                continue
            rows, rep = AR.parse(body, ids)
            v = list(rows.values())
            print(name, yy, "· صفوف", len(v), "· عناوين", collections.Counter((i["prev_label"], i["current_label"]) for i in v).most_common(2),
                  "· بلا حاليّ", sum(i["current"] is None for i in v), "· بلا سابق", sum(i["prev"] is None for i in v), "· تواريخ", sorted({str(i["date"]) for i in v})[-2:], rep)
            for s in ("1120", "2222", "7010", "2080"):
                i = rows.get(s) or {}
                print("    ", s, {k: i.get(k) for k in ("date", "prev", "current", "change_pct")})
            await asyncio.sleep(4)


asyncio.run(main())

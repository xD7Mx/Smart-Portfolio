#!/usr/bin/env python3
"""كاشفُ تسليمٍ للقراءة وحدها: ‏D1106 كشفُ الحساب يُبنى ويُطبع (بلا حفظٍ ولا رقم) · ‏D1143 حدُّ العقدين · ‏D1144 هدفا الأسبوع والشهر · ‏D1145 أوامرُ الليلة. لا يكتب شيئاً."""
import asyncio
import inspect
import sys
from datetime import datetime, timezone

sys.path.insert(0, "/app")
from app.services import broker_drill_idx as DI                    # noqa: E402
from app.services import saqr_report as RP                         # noqa: E402
from app.services import saqr_spread as SS                         # noqa: E402
from app.services import saqr_statement as ST                      # noqa: E402
from app.services import saqr_trader as T                          # noqa: E402


async def main():
    st = T.load("us")
    print("D1143 حدُّ العقدين", SS.DOWN, "·", SS.HOT_DOWN, "| D1145 أوامرُ الليلة", DI.NIGHT, "وأقصاها", len(DI.WAYS), "· امتحانٌ", DI.load().get("clean"), "من", DI.NEED)
    g = T.goals(st)
    print("D1144", {k: (v if not isinstance(v, dict) else {x: v.get(x) for x in ("pct", "was", "next", "value", "left")}) for k, v in g.items() if k in ("week", "month", "all")})
    page = ST.render(ST.build(st), "PROBE", datetime.now(timezone.utc))
    pdf = RP.to_pdf(page)
    pdf = await pdf if inspect.isawaitable(pdf) else pdf
    print("D1106 صفحةُ الكشف", len(page), "حرفاً · الملفّ", len(pdf) if pdf else pdf, "بايتاً", (pdf or b"")[:5], "· ما صدر", len(ST.rows_of("us")))


asyncio.run(main())

#!/usr/bin/env python3
"""كاشفُ تسليمٍ للقراءة وحدها — ‏D1147: نتيجةُ آخر ستّين أمراً لليلة القوّة كما يقرؤها صقر على الخادم قبل الشراء، وحكمُه فيها، ومستوى الشراء القادم."""
import asyncio
import sys
from datetime import datetime, timezone

sys.path.insert(0, "/app")
from app.services import saqr_range as RG                          # noqa: E402
from app.services import saqr_replay as RP                         # noqa: E402
from app.services import saqr_trader as T                          # noqa: E402


async def main():
    now = datetime.now(timezone.utc)
    run = await RP.past(now)
    print("D1147 آخرُ الأوامر المحسوبة:", run, "· الحكم:", "لم تصل" if run is None else "توقّف" if RP.tired(run) else "يعمل")
    st = T.load("us")
    m = (st.get("rng_meta") or {}).get("next") or {}
    print("القرارُ يقرؤها:", "tired" in __import__("inspect").getsource(RG.decide), "· المسارُ مفعَّل:", RG.on(st), "· صقر يعمل:", bool(st.get("on")), "· الجلسةُ القادمة:", m.get("date"), m.get("at"), "عند", m.get("line"))

    print("D1148 ليلةُ 24 ديسمبر عطلةٌ طويلة:", RG.far("2026-12-24", "2026-12-28"), "· وليلةُ 28:", RG.far("2026-12-28", "2026-12-29"))
    src = __import__("inspect").getsource(RG.decide)
    print("D1149 يُقرأ ما لم يُسوَّ من أسهم الارتداد:", "unsettled(" in src, "· منه الليلة:", RG.unsettled(st, now.date().isoformat()))

asyncio.run(main())

#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها: هل يدخل صقرٌ الأمريكيُّ اليوم؟ — إعداداتُ المسارات، واتّجاهُ السوق، وأحداثُ الأسبوع عاليةُ الأثر وأوقاتُها،
وآخرُ دورةٍ وبواباتُها، وتنبيهاتُ الراصد الحيّة لآخر جلسة. لا يكتب شيئاً."""
import asyncio
import sys

sys.path.insert(0, "/app")


async def main() -> None:
    from app.services import saqr_trader as T
    from app.services import uoa as U
    st = T.load("us")
    c = T.cfg(st)
    print("المسارات:", {k: c.get(k) for k in ("trend", "fwd", "vol", "auto")}, "· النقد", st.get("cash"), "· يعمل", st.get("on"))
    print("آخرُ دورة:", st.get("last_cycle"), "· آخرُ مسح:", st.get("last_scan"), "· البوابات:", st.get("gates"))
    print("اتّجاهُ السوق الآن:", await U.regime_now())
    try:
        from app.services.econ_calendar import raw_week, shape
    except Exception:                                             # noqa: BLE001
        raw_week = shape = None
    if raw_week:
        try:
            ev = shape(await raw_week(), impacts=("High",))
            for e in ev[:20]:
                print("  حدث:", e.get("riyadh") or e.get("date"), e.get("title"), e.get("country") or "")
        except Exception as e:                                    # noqa: BLE001
            print("  تقويمُ الأحداث تعذّر:", type(e).__name__)
    for k in ("fwd_meta", "trend_meta", "vol_meta"):
        print(k, str(st.get(k))[:300])
    al = U.load().get("alerts") or []
    last = max((str(a.get("date") or "")[:10] for a in al), default="")
    print("تنبيهاتُ الراصد:", len(al), "· آخرُ جلسة", last, "·", sum(1 for a in al if str(a.get("date") or "")[:10] == last), "تنبيهاً")


asyncio.run(main())

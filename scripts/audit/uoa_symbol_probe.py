#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها: ما رصده راصدُ الصفقات غير الاعتيادية لرمزٍ بعينه (المالك 2026-12-15: «منافسُنا أطلع عقد آبل 327.5 بيع
بـ1.6 دولار») — كلُّ تنبيهٍ بوقته وحجمه واهتمامه المفتوح وسعر دخوله وذروته، ثمّ أعلى التنبيهات ذروةً في آخر جلسة. لا يكتب شيئاً."""
import os
import sys

sys.path.insert(0, "/app")
from app.services import uoa as U                   # noqa: E402

SYM = os.environ.get("SYM", "AAPL")
d = U.load()
al = d.get("alerts") or []
print(f"التنبيهات كلُّها {len(al)} · آخرُ تحديث {d.get('at')}")
mine = [a for a in al if a.get("symbol") == SYM]
print(f"══ {SYM}: {len(mine)} تنبيهاً")
for a in sorted(mine, key=lambda x: str(x.get("at")))[-25:]:
    print(" ", str(a.get("at"))[:16], a.get("type"), a.get("strike"), a.get("expiry"), "حجم", a.get("vol"), "اهتمام", a.get("oi"),
          "دخول", a.get("entry"), "ذروة", a.get("peak"), f"{a.get('peak_pct')}%", "الآن", a.get("cur"), "مصدر", a.get("src"), "حال", a.get("status"))
last = max((str(a.get("date") or a.get("at", ""))[:10] for a in al), default="")
day = [a for a in al if str(a.get("date") or a.get("at", ""))[:10] == last]
print(f"══ آخرُ جلسة {last}: {len(day)} تنبيهاً — أعلاها ذروةً:")
for a in sorted(day, key=lambda x: -(x.get("peak_pct") or 0))[:20]:
    print(" ", a.get("symbol"), a.get("type"), a.get("strike"), a.get("expiry"), "حجم", a.get("vol"), "اهتمام", a.get("oi"), "دخول", a.get("entry"),
          "ذروة", f"{a.get('peak_pct')}%")

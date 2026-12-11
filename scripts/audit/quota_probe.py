#!/usr/bin/env python3
"""‏D1017 كاشفٌ للقراءة وحدها: استهلاكُ حصّة ياهو اليوم (منذ منتصف الليل بتوقيت الرياض) بحسب الموضع الطالب — لتحجيم مسحٍ أوسع للصفقات
غير الاعتيادية بالأرقام لا بالتخمين. لا يكتب شيئاً."""
import json
import sys
from datetime import datetime

sys.path.insert(0, "/app")
from app.services import usage_tracker as UT  # noqa: E402

with open(UT._path(), encoding="utf-8") as f:
    d = json.load(f)
print("اليوم:", d.get("day"), "· الآن:", datetime.now().strftime("%H:%M"))
print("الحدود:", {k: UT.limit_for(k) for k in ("yahoo", "yahoo_live")})
print("العدّ:", d.get("counts"))
sites = d.get("sites") or {}
for prov, m in sites.items():
    if not str(prov).startswith("yahoo"):
        continue
    top = sorted(m.items(), key=lambda x: -x[1])[:25] if isinstance(m, dict) else m
    print(f"══ {prov}")
    for k, v in top:
        print(f"   {v:6d}  {k}")

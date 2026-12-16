#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها (‏D1071 · D1072): حصّةُ صقر وحصصُ المختبر في حساب IBKR التجريبيّ كما يعرضها تبويبُ «الوسيط» — الإرسالُ مفعّلٌ أم
موقوف وسببُه، ونتائجُ كلّ حصّة، ومراكزُ صقر بحالها عند IBKR. لا يكتب شيئاً."""
import sys

sys.path.insert(0, "/app")
from app.services import saqr_trader as T          # noqa: E402

st = T.load("us")
v = T.view("us")
print("الإرسال:", (v.get("sleeves") or {}).get("on"), "· موقوفٌ آليّاً:", (v.get("sleeves") or {}).get("paused"), "·", (v.get("sleeves") or {}).get("why"))
print("حصّةُ صقر:", (v.get("sleeves") or {}).get("main"))
for k, L in ((v.get("sleeves") or {}).get("labs") or {}).items():
    print("المختبر", k, L)
for p in st.get("positions") or []:
    print("  مركز", p.get("contract"), "· IBKR:", (p.get("bk") or {}).get("state"), (p.get("bk") or {}).get("why") or "")
print("آخرُ مطابقة:", (st.get("bk_meta") or {}).get("last_at"), "·", (st.get("bk_meta") or {}).get("last_err"))

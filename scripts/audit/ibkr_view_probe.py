#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها (‏D1067): ما تعرضه بطاقةُ «الوسيط» الآن من حساب IBKR التجريبيّ — الحالُ وربحُ اليوم والمحقّقُ وغيرُه، وعددُ المراكز
والأوامر والتنفيذات وسجلُّ الأوامر بأحواله. لا يطبع رقمَ حسابٍ كاملاً (الوسيطُ يقنّعه) ولا يكتب شيئاً."""
import asyncio
import sys

sys.path.insert(0, "/app")
from app.services import broker_ibkr as BK          # noqa: E402

v = asyncio.run(BK.view())
s = v.get("snapshot") or {}
print("مربوط:", v.get("linked"), "· متّصل:", v.get("connected"), "· الحساب:", s.get("account"), "· قراءةٌ فقط:", (v.get("health") or {}).get("readonly"))
print("ربحُ اليوم:", s.get("pnl"))
print("الملخّص:", {k: s.get("summary", {}).get(k) for k in ("NetLiquidation", "TotalCashValue", "UnrealizedPnL", "RealizedPnL")})
print("مراكز:", len(s.get("positions") or []), "· أوامرُ معلّقة:", len(s.get("orders") or []), "· تنفيذاتُ اليوم:", len(s.get("fills") or []),
      "· سجلُّ الأوامر:", "غائب" if "history" not in s else len(s["history"]))
for h in (s.get("history") or [])[:5]:
    print("   ", h.get("t"), h.get("side"), h.get("sym"), h.get("sec"), h.get("status"), h.get("filled"), "/", h.get("qty"), "·", h.get("avg"))
print("الخطأ:", v.get("err"))

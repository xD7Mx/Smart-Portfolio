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
      "· القائمةُ كاملة:", s.get("full"), "· سجلُّ الأوامر:", "غائب" if "history" not in s else len(s["history"]))
for h in (s.get("history") or [])[:5]:
    print("   ", h.get("t"), h.get("side"), h.get("sym"), h.get("sec"), h.get("status"), h.get("filled"), "/", h.get("qty"), "·", h.get("avg"))
print("الخطأ:", v.get("err"))
if s.get("paper") and str(s.get("account") or "").startswith("DU"):       # التجريبيُّ وحده: ما ينتظر من أوامره وما نُفّذ، وصيدُ اليوم بخروجه
    for o in s.get("orders") or []:
        print("  ينتظر:", o.get("ref"), o.get("side"), o.get("sym"), o.get("sec"), o.get("strike") or "", o.get("right") or "", o.get("expiry") or "", "·", o.get("type"), o.get("lmt"), "·", o.get("status"))
    for f in s.get("fills") or []:
        print("  نُفّذ:", f.get("t"), f.get("ref"), f.get("side"), f.get("qty"), f.get("sym"), f.get("sec"), f.get("strike") or "", f.get("right") or "", "·", f.get("px"), "· العمولة", f.get("fee"))
    for r in s.get("ended") or []:                                       # ‏D1211: ما انتهى بإغلاق يومه بما دفعه
        print("  انتهى:", r["expiry"], r["sym"], r["strike"], r["right"], "· العرض", r["w"], "· دفع", r["pay"], "من", r["of"], "· النتيجة", r["pl"])
    for p in s.get("positions") or []:
        print("  يملك:", p.get("qty"), p.get("sym"), p.get("sec"), p.get("strike") or "", p.get("right") or "", p.get("expiry") or "", "· الكلفة", p.get("avg"), "· السعر", p.get("px"))
    from app.services import broker_hunt as HU     # noqa: E402
    for r in HU.load()["rows"][-3:]:
        print("  صيد:", r["id"], r.get("strike"), r.get("type"), r.get("expiry"), {k: x for k, x in r["bk"].items() if k != "sleeve"})

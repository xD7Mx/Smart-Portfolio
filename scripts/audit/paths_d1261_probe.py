#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها (‏D1261): أيُّ مسارات محفظة صقر الأمريكية يعمل الآن، ومتى غُيّر مفتاحُه، وإعداداتُ إدارة المخاطر فيها. لا يكتب شيئاً، ولا يُطبع شيءٌ
متى كانت المحفظةُ على الحساب الأساسيّ."""
import sys

sys.path.insert(0, "/app")
from app.services import saqr_trader as T          # noqa: E402

st = T.load("us")
if T.main_book(st):
    print("المحفظةُ على الحساب الأساسيّ — لا يُقرأ منها شيء")
    sys.exit(0)
c = T.cfg(st)
print("يعمل:", [k for k in T.PATHS + ("auto", "back") if c.get(k)], "· بدأت", st.get("started"))
print("إدارة المخاطر:", {k: c.get(k) for k in ("guard", "size", "cut", "trail", "aim", "lots", "legs")})
print("المراكز:", [(p["symbol"], next((k for k in T.PATHS + ("day",) if p.get(k)), p.get("src"))) for p in st["positions"]])
for x in reversed(st.get("log") or []):
    if x["at"] >= "2026-12-29" and x["kind"] not in ("buy", "sell") and any(w in x["text"] for w in ("المضاربة اليومية", "مسارُ الارتداد", "النطاق اليومي", "الأرشيف", "محفظة جديدة")):
        print(x["at"][:16], x["kind"], "·", x["text"][:190])

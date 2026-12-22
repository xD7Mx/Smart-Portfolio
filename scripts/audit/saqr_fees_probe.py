#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها: العمولةُ التي خُصمت فعلاً على كلّ صفقةٍ في محفظة صقر الأمريكيّة وعلى كلّ تنفيذٍ في الحساب التجريبيّ —
بنوع الورقة وعددها. لا يكتب شيئاً، ولا يطبع رصيداً، ويمتنع عن حسابٍ غيرِ تجريبيّ."""
import asyncio
import sys

sys.path.insert(0, "/app")
from app.services import broker_ibkr as BK         # noqa: E402
from app.services import saqr_trader as T          # noqa: E402


async def main():
    st = T.load("us")
    for c in (st.get("closed") or []) + (st.get("positions") or []):
        b = c.get("bk") or {}
        print("صفقة:", c.get("kind"), "عدد", c.get("qty"), "· عمولةُ الدخول", c.get("fee_in"), "والخروج", c.get("fee_out"), "· عند IBKR", b.get("fee_in"), b.get("fee_out"))
    h = await BK.health()
    if h.get("paper") is not True:
        print("ليس حساباً تجريبيّاً أو لا اتّصال — لا يُقرأ منه شيء")
        return
    s = await BK.snapshot()
    d = s[0] if isinstance(s, tuple) else s
    fills = (d or {}).get("fills") or (d or {}).get("executions") or []
    by = {}
    for f in fills:
        k = (f.get("sec"), f.get("sym"), f.get("qty"), f.get("fee"))
        by[k] = by.get(k, 0) + 1
    for k, n in sorted(by.items(), key=str):
        print("تنفيذ:", *k, f"× {n}")
    print("عددُ التنفيذات المقروءة", len(fills))


asyncio.run(main())

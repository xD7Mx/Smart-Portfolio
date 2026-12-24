#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها — هل تتبدّل حالُ بطاقة الوسيط بلا سبب؟ (المالك 2026-12-24: «البطاقة البنفسجية كل شوي تتغير وتتحرك»)
يقرأ ما تقرؤه الشاشةُ (‏broker_ibkr.view) اثنتي عشرة مرّةً في نحو دقيقة: زمنُها، وأمتّصلةٌ، وما نقص من حقولها. ولا يطبع رصيداً ولا رقمَ حساب."""
import asyncio
import collections
import sys
import time

sys.path.insert(0, "/app")
from app.services import broker_ibkr as BK                          # noqa: E402

KEYS = ("NetLiquidation", "TotalCashValue", "BuyingPower", "UnrealizedPnL", "RealizedPnL")


async def main():
    seen, last = collections.Counter(), None
    for i in range(12):
        t = time.monotonic()
        v = await BK.view()
        s = v["snapshot"] or {}
        sm, pnl = s.get("summary") or {}, s.get("pnl") or {}
        shape = ("متّصل" if v["connected"] else "منقطع", tuple(k for k in KEYS if sm.get(k) is None), tuple(k for k in ("daily", "unreal", "real") if pnl.get(k) is None), len(s.get("positions") or []), (v["health"] or {}).get("readonly"))
        now = tuple(sm.get(k) for k in KEYS) + tuple(pnl.get(k) for k in ("daily", "unreal", "real"))
        print(f"  {i + 1:2} · {time.monotonic() - t:5.1f}ث · {shape} · تغيّرت الأرقام: {'—' if last is None else sum(a != b for a, b in zip(now, last))} · {v['err'] or ''}")
        seen[shape] += 1
        last = now
        await asyncio.sleep(3)
    print("الأحوال:", len(seen), dict(collections.Counter(k[0] for k in seen.elements())))


asyncio.run(main())

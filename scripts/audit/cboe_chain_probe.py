#!/usr/bin/env python3
"""‏D1017 كاشفٌ للقراءة وحدها: هل تعطي «سيبوي» (مصدرُ دليل الرموز القائم في التطبيق) السلسلةَ كاملةً لكلّ رمزٍ في طلبٍ واحد — بالحجم
والاهتمام المفتوح والعرض والطلب — فيتّسع مسحُ الصفقات غير الاعتيادية من أربعين رمزاً إلى السوق كلِّه دون حصّة ياهو؟ لا يكتب شيئاً."""
import asyncio
import json
import time

import httpx

URL = "https://cdn.cboe.com/api/global/delayed_quotes/options/{}.json"
SYMS = ["AAPL", "ORCL", "SPY", "_SPX", "SOFI", "RKLB", "HIMS", "IONQ", "OKLO", "CRWV", "APP", "ASTS", "UNH", "F", "PLUG", "NU", "LCID", "SMR",
        "BBAI", "MARA"]


async def main():
    async with httpx.AsyncClient(timeout=30, follow_redirects=True, headers={"User-Agent": "Mozilla/5.0"}) as c:
        t0 = time.time()
        tot_u = 0
        for s in SYMS:
            t = time.time()
            try:
                r = await c.get(URL.format(s))
            except Exception as e:                             # noqa: BLE001
                print(s, "تعذّر", type(e).__name__)
                continue
            dt = time.time() - t
            if r.status_code != 200:
                print(s, r.status_code, f"{dt:.2f}s", r.headers.get("location"), str(r.url)[:90])
                continue
            d = r.json().get("data") or {}
            ops = d.get("options") or []
            u = [o for o in ops if (o.get("volume") or 0) >= 500 and (o.get("volume") or 0) > 2 * max(o.get("open_interest") or 0, 1)
                 and (o.get("volume") or 0) * (o.get("last_trade_price") or 0) * 100 >= 50000 and (o.get("ask") or 0) >= 0.05]
            tot_u += len(u)
            print(f"{s}: {r.status_code} {len(r.content)//1024}KB {dt:.2f}s عقود {len(ops)} · غير اعتيادية {len(u)} · سعر {d.get('current_price')} · زمن {r.json().get('timestamp')}")
            if s == "AAPL" and ops:
                print("   حقول:", json.dumps({k: ops[0].get(k) for k in list(ops[0])[:22]}, ensure_ascii=False)[:600])
            for o in u[:3]:
                print("   ", o.get("option"), "vol", o.get("volume"), "oi", o.get("open_interest"), "last", o.get("last_trade_price"), "bid", o.get("bid"), "ask", o.get("ask"))
        print(f"══ {len(SYMS)} رمزاً في {time.time()-t0:.1f}s · غير اعتيادية {tot_u}")

asyncio.run(main())

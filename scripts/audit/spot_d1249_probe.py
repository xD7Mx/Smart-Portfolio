#!/usr/bin/env python3
"""كاشفُ ثمن العقد المحسوب (‏D1249) — قراءةٌ فقط، لا يرسل أمراً ولا يكتب.

    docker exec sp_backend python /app/scripts/audit/spot_d1249_probe.py

عقودُ الجلسة القادمة حول السعر على SPY وQQQ: عروضُها المتأخّرة، وسعرُ أصلها من تساوي الكول والبوت عند كلّ درجة، وثمنُها الذي يحسبه صقر الآن —
يُقابَل بعد ربع ساعةٍ بما تُداوِل به فعلاً في الدقيقة نفسِها.
"""
import asyncio
import os
import sys
import tempfile
from datetime import date

sys.path.insert(0, "/app")
os.environ.setdefault("LASTGOOD_PATH", os.path.join(tempfile.mkdtemp(), "lastgood.json"))
from app.services import market_side as MS  # noqa: E402
from app.services import saqr_day as DY  # noqa: E402
from app.services import saqr_trader as T  # noqa: E402
from app.services.broker_firm import implied  # noqa: E402
from app.services.saqr_range import _today  # noqa: E402
from app.services.saqr_rebound import _next_day  # noqa: E402


async def main() -> None:
    day = _next_day(date.fromisoformat(_today(T._now())), 1).isoformat()
    for sym in MS.FUNDS:
        base = await DY._chain(sym)
        e = next((x for x in base.get("expirations") or [] if x["date"] == day), None)
        ch = await DY._chain(sym, e["t"]) if e else {}
        if not ch:
            print(sym, "لم تصل السلسلة")
            continue
        S, got = ch["price"], implied(ch, 1)
        print(f"{sym} {day} · {T._now().strftime('%H:%M:%S')} · السعر {S} (الأولى {base.get('price')}) · من التساوي {got and round(got[0], 2)}")
        P = {r["strike"]: r for r in ch["puts"]}
        for c in ch["calls"]:
            p = P.get(c["strike"])
            if not p or abs(c["strike"] - S) > 6:
                continue
            m = lambda r: (r["bid"] + r["ask"]) / 2 if r.get("bid") and r.get("ask") else None      # noqa: E731
            a, b = m(c), m(p)
            q, z = DY.at_spot(ch, c, 1), DY.at_spot(ch, p, -1)
            print(f"  {c['strike']:g} · شراء {c['bid']}/{c['ask']} ⇐ {q and [round(x, 2) for x in q]} · بيع {p['bid']}/{p['ask']} ⇐ {z and [round(x, 2) for x in z]} · التساوي {a and b and round(c['strike'] + a - b, 2)} · آخرُ صفقة {(c.get('last_trade') or '')[11:16]} {(p.get('last_trade') or '')[11:16]}")


asyncio.run(main())

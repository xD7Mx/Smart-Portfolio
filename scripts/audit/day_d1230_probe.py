#!/usr/bin/env python3
"""كاشفُ عقد الراصد (‏D1230) — قراءةٌ فقط، لا يرسل أمراً ولا يكتب.

    docker exec sp_backend python /app/scripts/audit/day_d1230_probe.py

  ١ البوّابةُ والدفترُ ورصيدُه وآخرُ سببٍ لعدم الشراء
  ٢ جهةُ اليوم كما يقرؤها الراصد
  ٣ ما الذي كان سيُختار الآن في كلّ جهةٍ بأسعار السوق: الدرجةُ وثمنُها الآن وحدُّ أمرها، والعرضُ المتأخّرُ أمام ثمنه المحسوب على السعر الحيّ
"""
import asyncio
import os
import sys
import tempfile
from datetime import date

sys.path.insert(0, "/app")
os.environ.setdefault("LASTGOOD_PATH", os.path.join(tempfile.mkdtemp(), "lastgood.json"))
from app.services import broker_big as BG  # noqa: E402
from app.services import broker_day as DY  # noqa: E402
from app.services import plan_gate as PG  # noqa: E402
from app.services import saqr_trader as T  # noqa: E402
from app.services.broker_plans import purse  # noqa: E402
from app.services.options_chain import chain  # noqa: E402
from app.services.saqr_range import _today  # noqa: E402
from app.services.saqr_rebound import _next_day  # noqa: E402

now = T._now()
d = DY.load()
have = purse(d["rows"], DY.START)["value"]
print("١ البوّابة:", "مفتوحة" if PG.allowed(DY.KEY) else "مغلقة", PG.RECORD.get(DY.KEY), "· الدفتر", have, "· صفوف", len(d["rows"]), "· آخرُ قرار", d["day"] or "لا شيء", "·", d["why"] or "—")
for r in d["rows"][-3:]:
    b = r["bk"]
    print("  ", r["date"], r["type"], r["strike"], r["expiry"], b["state"], "حدّ", r["ask"], "نُفّذ", b.get("fill_px"), "أعلى", b.get("hi"), "خرج", b.get("exit_px"), "نتيجة", b.get("pl"))
x = DY.side(now)
print("٢ الجهة:", x.get("hit") or "لم تتّفق", "· قراءات", len(x.get("rows") or []), "· آخرُها", (x.get("rows") or [None])[-1])


async def look():
    end = _next_day(date.fromisoformat(_today(now)), 1).isoformat()
    with DY._live():
        base = await chain(DY.SYM) or {}
        e = next((z for z in base.get("expirations") or [] if z["date"] == end), None)
        ch = await chain(DY.SYM, e["t"]) if e else None
    if not ch:
        print("٣ لا سلسلةَ لعقود", end)
        return
    ch = {**ch, "price": base.get("price") or ch.get("price")}
    cash = BG.share(have) * have - T.FEE
    for g, nm in ((1, "شراء"), (-1, "بيع")):
        c = DY.choose(ch, g, cash)
        r = c and next(z for z in ch["calls" if g > 0 else "puts"] if z["contract"] == c["contract"])
        print("٣", nm, end, "· الصندوق", ch["price"], "·", f"درجة {c['strike']:g} ثمنُها الآن {c['px']} وأمرُها {c['lmt']} (والعرضُ المتأخّر {r['ask']})" if c else "لا عقدَ يتّسع له الرصيد", "· المتاح", round(cash, 1))
asyncio.run(look())

#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها — استنتاجُ المالك عن المنافس (2026-12-26): «اول 100 عقد يكون بربح 40% ثم اذا زاد يكون جني الارباح على دفعات».

على عقود رادارنا بأسعارها المسجَّلة أثناء الجلسة: نصفٌ يُباع عند ‎+40٪ والباقي دفعاتٌ، مقابل بيع الكلّ مرّةً واحدة.
الشراءُ فوق السعر بـ3٪ والبيعُ تحته 3٪، وعمولةُ كلّ أمرٍ على أربعة عقود. ولا يكتب شيئاً."""
import asyncio
import sys
from collections import defaultdict
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

sys.path.insert(0, "/app")
from app.services import uoa as U                                   # noqa: E402
from app.services.market_data import market_service as M           # noqa: E402

NY, COST, ORDER, LOT = ZoneInfo("America/New_York"), .03, 2.29, 4
RULES = {"الكلُّ عند +40٪": ([(1, 1.4)], 0), "الكلُّ عند ×2": ([(1, 2)], 0), "الكلُّ عند ×3": ([(1, 3)], 0), "بلا هدف": ([(1, None)], 0),
         "نصفٌ عند +40٪ والباقي ×2 و×3": ([(.5, 1.4), (.25, 2), (.25, 3)], 0), "نصفٌ عند +40٪ والباقي بلا هدف": ([(.5, 1.4), (.5, None)], 0),
         "نصفٌ عند +40٪ والباقي ×2 و×3 أو ثمنُه": ([(.5, 1.4), (.25, 2), (.25, 3)], 1), "رُبعٌ عند +40٪ ثمّ ×2 ×3 ×4": ([(.25, 1.4), (.25, 2), (.25, 3), (.25, 4)], 0)}


def when(a):
    t = datetime.fromisoformat(str(a["at"]).replace("Z", "+00:00"))
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def play(a, legs, safe):
    t0, e = when(a).strftime("%Y-%m-%dT%H:%M"), a["entry"]
    px = [p for t, p in a["ticks"] if t0 < t <= a["expiry"] + "T20:45"]
    if not px:
        return None
    got, first = 0.0, None
    for i, (w, m) in enumerate(legs):
        at = next((j for j, p in enumerate(px) if m and p >= m * e), None)
        if i == 0:
            first = at
        out = px[-1] if at is None else m * e                       # أمرُ بيعٍ محدَّدٌ عند الهدف
        if safe and i and first is not None:
            back = next((j for j, p in enumerate(px) if j > first and p <= e), None)
            if back is not None and (at is None or back < at):
                out = px[back]
        got += w * out
    return 100 * ((got * (1 - COST) - (1 + len(legs)) * ORDER / LOT / 100) / (e * (1 + COST)) - 1)


async def main():
    al = [a for a in U.history() if a.get("src", "live") == "live" and a.get("entry") and a.get("ticks") and a.get("S") and a["symbol"] not in U.ETFS and not a["symbol"].startswith("^")
          and a["entry"] <= 3.5 and (a.get("prem") or 0) >= 1e6 and (a["dte"] if a.get("dte") is not None else 99) <= 14]
    sem, day = asyncio.Semaphore(4), {}

    async def bars(s):
        async with sem:
            try:
                day[s] = [b for b in await asyncio.wait_for(M.get_bars(s, "1d"), 25) or [] if b.get("close")]
            except Exception:                                       # noqa: BLE001
                day[s] = []
    await asyncio.gather(*(bars(s) for s in sorted({a["symbol"] for a in al})))
    pool, rule, seen, once, had = [], [], defaultdict(set), [], set()
    for a in sorted(al, key=lambda a: (when(a), -a["prem"])):
        p, t = [b["close"] for b in day[a["symbol"]] if U._bdate(b) < a["date"]], when(a).astimezone(NY)
        if p and 615 <= t.hour * 60 + t.minute <= 900:
            pool.append((a, (a["S"] / p[-1] - 1) * 100 * (1 if a["type"] == "call" else -1)))
    for a, mv in pool:
        if mv >= 2 and len(seen[a["date"]]) < 3 and a["symbol"] not in seen[a["date"]]:
            seen[a["date"]].add(a["symbol"])
            rule.append(a)
        if mv >= .5 and (k := (a["date"], a["symbol"], a["type"])) not in had:
            had.add(k)
            once.append(a)
    for name, g in (("قاعدةُ الرادار (اختيرت من هذه الأيّام)", rule), ("الأوسع: كلُّ سهمٍ مرّةً في اليوم", once), ("كلُّ التنبيهات بلا شرط الاتّجاه", [a for a, _ in pool])):
        print(f"══ {name} · {len(g)} عقداً · أيّامُها {len({a['date'] for a in g})}")
        for r, (legs, safe) in RULES.items():
            w = [(a["date"], x) for a in g if (x := play(a, legs, safe)) is not None]
            v, late, by = sorted(x for _, x in w), [x for d, x in w if d > "2026-12-18"], defaultdict(float)
            for d, x in w:
                by[d] += x
            n = len(v)
            print(f"  {r}: نجح {100 * sum(x > 0 for x in v) / n:.0f}٪ · {sum(v) / n:+.0f}٪ · بلا أعلى عقدين {sum(v[:-2]) / (n - 2):+.0f} · بعد 18 ديسمبر {sum(late) / max(1, len(late)):+.0f} ({len(late)}) · أيّامٌ خضراء {sum(x > 0 for x in by.values())}/{len(by)}")


asyncio.run(main())

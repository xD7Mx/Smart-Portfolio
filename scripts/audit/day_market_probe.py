#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها — ‏D1258: أثمنُ الشراء والبيع في الحساب التجريبيّ ثمنٌ وقع في السوق فعلاً؟

يُقارن كلَّ صفقةِ مضاربةٍ بما تُداول من عقدها دقيقةً دقيقة: في دقيقة تنفيذها، وقبلها بربع ساعة (وهو سعرُ الوسيط التجريبيّ بلا اشتراك)،
ويحسب نتيجتَها بسعر السوق في الوقتين. لا يكتب شيئاً ولا يقرأ من الحساب إلا دفترَ المضاربة التجريبيّ.
"""
import asyncio
import datetime as dt
import sys
from zoneinfo import ZoneInfo

import httpx

sys.path.insert(0, "/app")
from app.services import saqr_day as DY                              # noqa: E402

NY = ZoneInfo("America/New_York")
LATE = 15 * 60


async def tape(c, contract: str, day: str) -> list[tuple]:
    """(الوقت، الأدنى، الأعلى، الحجم) لكلّ دقيقةٍ تُداول فيها العقد."""
    a = int(dt.datetime.fromisoformat(day).replace(hour=9, minute=30, tzinfo=NY).timestamp())
    z = await c.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{contract}?interval=1m&period1={a}&period2={a + 6 * 3600 + 1800}")
    if z.status_code != 200:
        return []
    r = (z.json()["chart"]["result"] or [{}])[0]
    q = (r.get("indicators", {}).get("quote") or [{}])[0]
    return [(t, lo, hi, v or 0) for t, lo, hi, v in zip(r.get("timestamp") or [], q.get("low") or [], q.get("high") or [], q.get("volume") or []) if lo and hi]


def around(rows: list[tuple], t: float) -> tuple[float, float, int, str] | None:
    """مدى ما تُداول في الدقيقة وجارتيها — وعقدٌ قليلُ التداول فبين آخر صفقةٍ قبلها وأوّل صفقةٍ بعدها في عشر دقائق، ويُقال وقتُهما."""
    got, far = [x for x in rows if abs(x[0] + 30 - t) <= 90], ""
    if not got:
        near = [x for x in rows if abs(x[0] + 30 - t) <= 660]
        got = [x for x in near if x[0] + 30 <= t][-1:] + [x for x in near if x[0] + 30 > t][:1]
        far = " (أقربُ تداول: " + " و".join(dt.datetime.fromtimestamp(x[0], NY).strftime("%H:%M") for x in got) + ")"
    return (min(x[1] for x in got), max(x[2] for x in got), sum(x[3] for x in got), far) if got else None


async def main() -> None:
    d = DY.load()
    rows = [r for r in d["rows"] if r["bk"].get("fill_px") and r["bk"].get("filled")][-5:]
    print("أسعارُ الوسيط:", d.get("feed") or "لم يُسأل بعد", "· صفقاتٌ منفَّذة:", len(rows))
    async with httpx.AsyncClient(timeout=20, headers={"User-Agent": "Mozilla/5.0"}) as c:
        for r in rows:
            b, seen = r["bk"], await tape(c, r["contract"], r["date"])
            print(f"\n══ {r['date']} · {r['symbol']} {r['type']} {r['strike']:g} · ينتهي {r['expiry']} · {'بتأخّر الوسيط' if r.get('late') else 'مباشر' if r.get('live') else 'قبل ‏D1258'} · خرج: {b.get('out')} · دقائقُ تداوله: {len(seen)}")
            mid: dict = {0: [], LATE: []}
            for word, px, at in (("شراء", b["fill_px"], b["filled"]), ("بيع", b.get("exit_px"), b.get("closed"))):
                if not px or not at:
                    continue
                t = dt.datetime.fromisoformat(at).timestamp()
                for back in (0, LATE):
                    m = around(seen, t - back)
                    mid[back].append((m[0] + m[1]) / 2 if m else None)
                    hm = dt.datetime.fromtimestamp(t - back, NY).strftime("%H:%M")
                    print(f"  {word} {px:g} · السوقُ {hm}{' (قبل ربع ساعة)' if back else ''}: " + (f"{m[0]:.2f}–{m[1]:.2f} بحجم {m[2]}{m[3]} · {'فيه' if m[0] - .02 <= px <= m[1] + .02 else 'خارجه'}" if m else "لا تداول"))
            fee = float(b.get("fee_in") or 0) + float(b.get("fee_out") or 0)
            for back, word in ((0, "بسعر السوق في وقته"), (LATE, "بسعر السوق قبل ربع ساعة")):
                x = mid[back]
                if len(x) == 2 and None not in x:
                    print(f"  النتيجةُ {word}: {(x[1] - x[0]) * 100 * int(b['fill_qty']) - fee:+.2f}$ · والمسجَّلة {b.get('pl')}$")
            await asyncio.sleep(1)


asyncio.run(main())

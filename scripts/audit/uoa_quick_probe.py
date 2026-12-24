#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها — فكرةُ المالك (2026-12-24): «اختيار عقود ولو بكامل مبلغ المحفظة ونستفيد من الربح السريع ولو كان بسيطاً».

  ١ عقودُ المنافس الخمسة بأسعارها المتداولة: متى بلغ كلٌّ منها ‎+10 و‎+20 و‎+30٪ بعد شرائه، وإلى أين نزل
  ٢ الفكرةُ على عقود الراصد الفعليّة: عقدٌ واحدٌ كلَّ يومٍ بكامل المبلغ من 250$، وبيعٌ عند هدفٍ صغير وإلا آخرَ اليوم
السعرُ عند المزوّد متأخّرٌ ربعَ ساعة، فالشراءُ بأوّل سعرٍ بعد ربع ساعةٍ من التنبيه. وفرقُ العرض والطلب 2٪ في كلّ جهة، والعمولةُ 2.29$ لكلّ أمر. لا يكتب شيئاً.
"""
import asyncio
import datetime as dt
import random
import sys
from collections import defaultdict
from zoneinfo import ZoneInfo

sys.path.insert(0, "/app")
from app.services import uoa as U                                   # noqa: E402

NY, FEE, HALF, START = ZoneInfo("America/New_York"), 2.29, .02, 250.0
RIVAL = [("MSTR270122C00080000", "2026-12-22", "15:45", 1.00), ("QCOM261231C00170000", "2026-12-22", "15:45", 1.40), ("COIN261231C00100000", "2026-12-22", "15:40", 2.10),
         ("MU270115C00900000", "2026-12-23", "09:44", 8.20), ("LRCX261231C00190000", "2026-12-23", "13:42", 1.45)]


async def chart(c, s, iv, rg):
    z = await c.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?range={rg}&interval={iv}")
    if z.status_code != 200:
        print("  تعذّر", s, z.status_code)
        return []
    r = (z.json()["chart"]["result"] or [{}])[0]
    q = (r.get("indicators", {}).get("quote") or [{}])[0]
    return [(dt.datetime.fromtimestamp(t, NY), o, h, lo, x) for t, o, h, lo, x in zip(r.get("timestamp") or [], q.get("open", []), q.get("high", []), q.get("low", []), q.get("close", [])) if None not in (o, h, lo, x)]


def when(a):
    t = dt.datetime.fromisoformat(str(a["at"]).replace("Z", "+00:00"))
    return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)


def play(a, tp, sl):
    """(الثمن، ربحُ العقد بالدولار قبل العمولة) في اليوم نفسِه: هدفٌ بأمرٍ محدَّد، أو وقفٌ، أو آخرُ سعر. والعمولةُ على الأمر لا على العقد."""
    t0, buy = when(a) + dt.timedelta(minutes=14), None
    val = last = None
    for t, px in a["ticks"]:
        x = dt.datetime.fromisoformat(t).replace(tzinfo=dt.timezone.utc)
        if x < t0 or x.astimezone(NY).date().isoformat() != a["date"]:
            continue
        if buy is None:
            buy = float(px) * (1 + HALF)
            continue
        sell = float(px) * (1 - HALF)
        last = sell
        if tp and sell >= buy * (1 + tp):
            val = buy * (1 + tp)
            break
        if sl and sell <= buy * (1 - sl):
            val = sell
            break
    if buy is None or last is None:
        return None
    if not 30 <= 100 * buy <= START - FEE:
        return None
    return 100 * buy, 100 * ((last if val is None else val) - buy)


def whole(m, r):
    """المبلغُ بعد صفقةٍ بكامله: أكبرُ عددٍ من العقود، وعمولةُ أمرين."""
    n = int((m - FEE) // r[0]) if m > FEE else 0
    return max(0.0, m + n * r[1] - 2 * FEE) if n else m


def rise(a):
    """صعودُ العقد بين التنبيه وأوّل سعرٍ بعد ربع ساعة — تأكيدُ الحركة قبل الشراء."""
    t0 = when(a) + dt.timedelta(minutes=14)
    px = next((float(p) for t, p in a["ticks"] if dt.datetime.fromisoformat(t).replace(tzinfo=dt.timezone.utc) >= t0), None)
    return px / a["entry"] - 1 if px else -1


async def main():
    import httpx
    async with httpx.AsyncClient(timeout=30, headers={"User-Agent": "Mozilla/5.0"}) as c:
        print("══ ١ عقودُ المنافس بعد شرائه")
        for s, d, at, px in RIVAL:
            b = [x for x in await chart(c, s, "5m", "5d") if x[0] >= dt.datetime.fromisoformat(f"{d}T{at}").replace(tzinfo=NY)]
            await asyncio.sleep(1.2)
            if not b:
                print(f"  {s} · لا أسعار")
                continue
            first = {t: next((f"{x[0]:%m-%d %H:%M}" for x in b if x[2] >= px * (1 + t)), "لم يبلغ") for t in (.1, .2, .3)}
            day = [x for x in b if x[0].date().isoformat() == d]
            print(f"  {s} بـ{px:.2f} · " + " · ".join(f"‎+{100 * t:.0f}٪: {v}" for t, v in first.items()) + f" · أدنى {100 * (min(x[3] for x in b) / px - 1):+.0f}٪ أعلى {100 * (max(x[2] for x in b) / px - 1):+.0f}٪ · آخرُ يومه {100 * (day[-1][4] / px - 1) if day else 0:+.0f}٪ · الآن {100 * (b[-1][4] / px - 1):+.0f}٪ ({b[-1][0]:%m-%d %H:%M})")
        spy = {x[0]: x for x in await chart(c, "SPY", "5m", "1mo")}
    lo, now = {}, {}
    for t in sorted(spy):
        d = t.date()
        lo[d] = min(lo.get(d, 9e9), spy[t][3])
        now[t] = spy[t][4] / lo[d] - 1
    ks = sorted(now)

    def turn(t):
        v = [now[k] for k in ks if k.date() == t.date() and k <= t]
        return v[-1] if v else 0.0
    al = [a for a in U.history() if a.get("src", "live") == "live" and a.get("entry") and a.get("ticks") and a.get("S") and a["entry"] <= 2.35 and a["entry"] >= .3]
    for a in al:
        t = when(a).astimezone(NY)
        a["ny"], a["turn"], a["etf"] = t.hour * 60 + t.minute, turn(t), a["symbol"] in U.ETFS or a["symbol"].startswith("^")
        a["call"], a["d"] = a["type"] == "call", a["dte"] if a.get("dte") is not None else 9
        a["rise"] = rise(a)
        a["otm"] = (a["strike"] / a["S"] - 1) * 100 * (1 if a["call"] else -1)
    F = {"كلُّ عقود الشركات": lambda a: not a["etf"], "كولُ الشركات": lambda a: not a["etf"] and a["call"], "بوتُ الشركات": lambda a: not a["etf"] and not a["call"],
         "كصفقات المنافس: كولُ شركةٍ خارجَ السعر 2–9٪ والسوقُ ارتدّ نصفَ نقطةٍ فأكثر": lambda a: not a["etf"] and a["call"] and 2 <= a["otm"] <= 9 and a["d"] >= 4 and a["turn"] >= .005,
         "ومنها بعد 13:00": lambda a: not a["etf"] and a["call"] and 2 <= a["otm"] <= 9 and a["d"] >= 4 and a["turn"] >= .005 and a["ny"] >= 780,
         "كولُ شركةٍ صعد 5٪ فأكثر بعد التنبيه": lambda a: not a["etf"] and a["call"] and a["rise"] >= .05,
         "وصعد والسوقُ مرتدّ": lambda a: not a["etf"] and a["call"] and a["rise"] >= .05 and a["turn"] >= .005,
         "بوتُ شركةٍ صعد 5٪ فأكثر بعد التنبيه": lambda a: not a["etf"] and not a["call"] and a["rise"] >= .05,
         "كولُ الصناديق والمؤشّرات": lambda a: a["etf"] and a["call"], "بوتُ الصناديق والمؤشّرات": lambda a: a["etf"] and not a["call"]}
    print(f"\n══ ٢ العقودُ بين 30 و240$: {len(al)} · الأيّام {len({a['date'] for a in al})}")
    rnd = random.Random(7)
    for nm, f in F.items():
        v = [a for a in al if f(a)]
        print(f"— {nm}: {len(v)} عقداً على {len({a['date'] for a in v})} أيّام")
        for tp, sl in ((.1, None), (.2, None), (.3, None), (.5, None), (.2, .2), (.3, .3), (None, None)):
            by = defaultdict(list)
            for a in v:
                r = play(a, tp, sl)
                if r:
                    by[a["date"]].append(r)
            z = [r for q in by.values() for r in q]
            if len(z) < 15:
                continue
            g = [100 * (whole(START, r) / START - 1) for r in z]
            dm = [sum(100 * (whole(START, r) / START - 1) for r in q) / len(q) for q in by.values()]
            end = []
            for _ in range(2000):                                                      # عقدٌ عشوائيٌّ كلَّ يومٍ بكامل المبلغ
                m = START
                for d in sorted(by):
                    m = whole(m, rnd.choice(by[d]))
                end.append(m)
            end.sort()
            print(f"    هدف {'بلا' if tp is None else f'{100 * tp:.0f}٪'} وقف {'بلا' if sl is None else f'{100 * sl:.0f}٪'}: نجح {100 * sum(x > 0 for x in g) / len(g):.0f}٪ · للمبلغ {sum(g) / len(g):+.1f}٪ · أيّامٌ رابحة {sum(x > 0 for x in dm)} من {len(dm)} · "
                  f"250$ بعدها: وسيط {end[1000]:.0f}$ عُشرٌ أدنى {end[200]:.0f}$ أعلى {end[1800]:.0f}$")


asyncio.run(main())

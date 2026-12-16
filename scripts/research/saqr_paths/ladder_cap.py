"""كم تستغرق المحفظةُ الصغيرة حتى تتفعّل المساراتُ الثلاثة (المالك 2026-12-16): مسارُ التدفّق وحده بقواعده المنشورة —
بيعٌ لأجل اليوم والسوقُ هابط، ×4، عقدٌ في اليوم لكلّ 2,000$ (1–6)، والعقدُ ≤ الأقلّ من 200$ وربعِ المحفظة —
من 200$ و250$، وبداياتٌ كلَّ شهر 2006–2021 (خمسُ سنواتٍ أمام كلٍّ منها): متى تبلغ 1,000$ (يتفعّل الزخم) و1,500$ و2,000$ و5,000$."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "flow22.py")).read().split('print("\\n══ ٢')[0])
import datetime as dt
TH = (1000, 1500, 2000, 5000)


def path(cap, d0, years=5):
    d1 = (dt.date.fromisoformat(d0) + dt.timedelta(days=365 * years)).isoformat()
    cash, hit = cap, {}
    for d in alld:
        if d < d0:
            continue
        if d >= d1:
            break
        per = min(6, max(1, int(cash // 2000)))
        lim = min(200.0, cash * 0.25)
        k = 0
        for r in sorted(by_day.get(d, []), key=lambda r: (r[1] != "SPY", r[1], r[2])):
            if k >= per:
                break
            c = r[4] + FEE
            if c > lim or c > cash:
                continue
            cash += r[4] * r[6] - 2 * FEE; k += 1
        for t in TH:
            if t not in hit and cash >= t:
                hit[t] = (dt.date.fromisoformat(d) - dt.date.fromisoformat(d0)).days / 30.4
    return cash, hit


starts = [f"{y}-{m:02d}-01" for y in range(2006, 2022) for m in range(1, 13)]
for cap in (200, 250):
    res = [path(cap, s) for s in starts]
    print(f"\n══ من {cap}$ · {len(starts)} بداية")
    for t in TH:
        ms = [h[t] for _, h in res if t in h]
        within = lambda y: 100 * sum(1 for m in ms if m <= 12 * y) / len(res)
        print(f"  {t:>5,}$: بلغتها {100 * len(ms) / len(res):.0f}% خلال خمس سنوات · خلال سنة {within(1):.0f}% · سنتين {within(2):.0f}% · ثلاث {within(3):.0f}%"
              f" · وسيطُ المدّة لمن بلغها {np.median(ms) if ms else float('nan'):.0f} شهراً")
    ends = np.array([e for e, _ in res])
    print(f"  بعد خمس سنوات: الوسيط {np.median(ends):,.0f}$ · لم تتجاوز 50$ {100 * (ends < 50).mean():.0f}%")

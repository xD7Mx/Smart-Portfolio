import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "flow22.py")).read().split('print("\\n══ ٢')[0])
import datetime as dt
starts = [f"{y}-{m:02d}-01" for y in range(2006, 2026) for m in range(1, 13)]
end_of = lambda s: (dt.date.fromisoformat(s) + dt.timedelta(days=365)).isoformat()


def win(cap, d0, d1, unit):
    cash, peak, mdd = cap, cap, 0.0
    for d in alld:
        if d < d0:
            continue
        if d >= d1:
            break
        per = min(6, max(1, int(cash // unit))) if unit else 6
        k = 0
        for r in sorted(by_day.get(d, []), key=lambda r: (r[1] != "SPY", r[1], r[2])):
            if k >= per:
                break
            q = int(min(200.0, cash) // (r[4] + FEE))
            if q < 1:
                continue
            cash += q * (r[4] * r[6] - 2 * FEE); k += 1
        peak = max(peak, cash); mdd = max(mdd, 1 - cash / peak if peak else 0)
    return cash, mdd


print("══ صفقاتُ اليوم بقدر رأس المال: عقدٌ لكلّ U$ من قيمة المحفظة (1–6) · 200$ للعقد")
for unit in (None, 1000, 1500, 2000):
    for cap in (1500, 3000, 5000, 10000):
        res = [win(cap, s, end_of(s), unit) for s in starts]
        e = np.array([x[0] for x in res]) / cap; dd = np.array([x[1] for x in res])
        h1 = np.array([x[0] for x, s in zip(res, starts) if s < "2016"]) / cap; h2 = np.array([x[0] for x, s in zip(res, starts) if s >= "2016"]) / cap
        print(f"  {'الحاليّ (ستّة)' if unit is None else f'عقدٌ لكلّ {unit:,}$'} · {cap:>6,}$: رابحةٌ {(e > 1).mean() * 100:.0f}% · الوسيط ×{np.median(e):.2f}"
              f" · أسوأُ عُشر ×{np.percentile(e, 10):.2f} · فقدُ 80٪ {(e < 0.2).mean() * 100:.0f}% · تراجع {np.median(dd) * 100:.0f}% · النصفان {(h1 > 1).mean() * 100:.0f}% / {(h2 > 1).mean() * 100:.0f}%")

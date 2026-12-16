import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "flow22.py")).read().split('print("\\n══ ٢')[0])
import datetime as dt
starts = [f"{y}-{m:02d}-01" for y in range(2006, 2026) for m in range(1, 13)]
end_of = lambda s: (dt.date.fromisoformat(s) + dt.timedelta(days=365)).isoformat()


def run(cap, d0, d1):
    cash, first, n, dead = cap, None, 0, None
    for d in alld:
        if d < d0:
            continue
        if d >= d1:
            break
        k = 0
        for r in sorted(by_day.get(d, []), key=lambda r: (r[1] != "SPY", r[1], r[2])):
            if k >= 6:
                break
            q = int(min(200.0, cash) // (r[4] + FEE))
            if q < 1:
                continue
            pl = q * (r[4] * r[6] - 2 * FEE)
            if first is None:
                first = (pl > 0, round(r[4]), round(pl))
            cash += pl; k += 1; n += 1
        if dead is None and n and cash < min((r[4] for r in rows if r[0] >= d0), default=1) + FEE:
            dead = n
    return cash, first, n, dead


res = [run(200.0, s, end_of(s)) for s in starts]
won = [x for x in res if x[1] and x[1][0]]; lost = [x for x in res if x[1] and not x[1][0]]
print(f"200$ · 240 نافذة: الصفقةُ الأولى رابحة في {len(won)} ({100 * len(won) / len(res):.0f}%) وخاسرة في {len(lost)} ({100 * len(lost) / len(res):.0f}%)")
print(f"  بعد أولى رابحة: السنةُ رابحة {100 * np.mean([x[0] > 200 for x in won]):.0f}% · وسيطُ النهاية {np.median([x[0] for x in won]):,.0f}$")
print(f"  بعد أولى خاسرة: السنةُ رابحة {100 * np.mean([x[0] > 200 for x in lost]):.0f}% · وسيطُ النهاية {np.median([x[0] for x in lost]):,.0f}$ · وسيطُ ما بقي بعدها {np.median([200 + x[1][2] for x in lost]):,.0f}$")
print(f"  وسيطُ كلفة العقد الأوّل {np.median([x[1][1] for x in res if x[1]]):,.0f}$")

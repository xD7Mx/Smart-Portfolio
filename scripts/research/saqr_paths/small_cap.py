"""رأسُ مالٍ صغير تحت الضغط (المالك 2026-12-16: «شخصٌ يريد أن يبدأ بـ200 و300 و500 دولار… أكلُ العنب حبّةً حبّة»):
عقدٌ في اليوم، والعقدُ ≤ نسبةٍ من قيمة المحفظة (احتياطٌ لمحاولةٍ ثانية) مقابل ≤ 200$ — الأقربُ إلى السعر ممّا يتّسع له الحدّ."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "flow22.py")).read().split('print("\\n══ ٢')[0])
import datetime as dt
starts = [f"{y}-{m:02d}-01" for y in range(2006, 2026) for m in range(1, 13)]
end_of = lambda s: (dt.date.fromisoformat(s) + dt.timedelta(days=365)).isoformat()


def win(cap, d0, d1, frac):
    cash = cap
    for d in alld:
        if d < d0:
            continue
        if d >= d1:
            break
        per = max(1, int(cash // 2000))
        lim = min(200.0, cash * frac) if frac else min(200.0, cash)
        k = 0
        for r in sorted(by_day.get(d, []), key=lambda r: (r[1] != "SPY", r[1], r[2])):
            if k >= per:
                break
            c = r[4] + FEE
            if c > lim or c > cash:
                continue
            cash += r[4] * r[6] - 2 * FEE; k += 1
    return cash


for frac, lab in ((None, "العقدُ ≤ 200$ (الحاليّ)"), (0.5, "العقدُ ≤ نصفِ المحفظة"), (0.35, "≤ ثلثِها"), (0.25, "≤ ربعِها")):
    for cap in (200, 300, 500, 1000):
        e = np.array([win(cap, s, end_of(s), frac) for s in starts]) / cap
        h1 = e[[s < "2016" for s in starts]]; h2 = e[[s >= "2016" for s in starts]]
        print(f"  {lab} · {cap:>5,}$: رابحةٌ {(e > 1).mean() * 100:.0f}% · الوسيط ×{np.median(e):.2f} · فقدُ 80٪ {(e < 0.2).mean() * 100:.0f}% · النصفان {(h1 > 1).mean() * 100:.0f}% / {(h2 > 1).mean() * 100:.0f}%")

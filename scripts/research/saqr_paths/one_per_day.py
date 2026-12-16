import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "flow22.py")).read().split('print("\\n══ ٢')[0])
import datetime as dt
starts = [f"{y}-{m:02d}-01" for y in range(2006, 2026) for m in range(1, 13)]
end_of = lambda s: (dt.date.fromisoformat(s) + dt.timedelta(days=365)).isoformat()
print("══ عقدٌ واحدٌ في اليوم (لا رهانَ مكرّرٌ في اليوم نفسِه) — 240 نافذةَ سنة")
for cap in (200, 400, 600, 1000, 1500, 2000, 3000):
    res = [window(cap, s, end_of(s), per_day=1) for s in starts]
    e = np.array([x[0] for x in res]) / cap; dd = np.array([x[1] for x in res])
    h1 = np.array([x[0] for x, s in zip(res, starts) if s < "2016"]) / cap; h2 = np.array([x[0] for x, s in zip(res, starts) if s >= "2016"]) / cap
    print(f"  {cap:>5,}$: رابحةٌ {(e > 1).mean() * 100:.0f}% · الوسيط ×{np.median(e):.2f} · أسوأُ عُشر ×{np.percentile(e, 10):.2f} · فقدُ 80٪ {(e < 0.2).mean() * 100:.0f}%"
          f" · النصفان {(h1 > 1).mean() * 100:.0f}% / {(h2 > 1).mean() * 100:.0f}%")

import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from deep import rep, run
for uni in ("etf",):
    for mny in (0.0, -0.03, -0.05, -0.08):
        for hold in (20, 40):
            rep(f"[{uni} · شراءٌ في صاعد · 45ي · {'خارجَ المال ' + str(int(-mny*100)) + '٪' if mny < 0 else 'عند السعر'} · احتفاظ {hold}]", run(45, mny, hold, None, None, "calls_with", uni))

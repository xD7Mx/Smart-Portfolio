"""‏H213 — ليالٍ جديدةٌ من المؤشّرات الأخرى: شرطُ ليلة الإشارة نفسُه بحركة QQQ وIWM هما، في الليالي التي لا إشارةَ فيها على S&P 500 — بالعرض والطلب الحقيقيّين.

    python own_signal.py <مجلّد المصفوفات>

المصدر: ‏Philipp D. Dubach، Historic Options Dataset، رخصة MIT (‏real_shapes.py build). والشرطُ من ‏range_daily.py بلا تعديل، يُحسب على إغلاقات كلّ صندوقٍ وحدَه."""
import json
import sys
from pathlib import Path

OUT = sys.argv[1]
sys.argv = ["x", OUT]
import datetime as T  # noqa: E402

import numpy as np  # noqa: E402
import real_ladder as L  # noqa: E402
import real_shapes as R  # noqa: E402

DD, n, HERE = R.DD, R.n, Path(__file__).parent / "data/daily"
SIG = R.G.sig
far = np.r_[np.diff(DD) >= 5, False]


def closes(s):
    j = json.loads((HERE / f"{s}.json").read_text())["chart"]["result"][0]
    m = {(T.datetime.fromtimestamp(t + j["meta"]["gmtoffset"], T.timezone.utc).date() - T.date(1970, 1, 1)).days: c for t, c in zip(j["timestamp"], j["indicators"]["quote"][0]["close"]) if c}
    return np.array([m.get(int(d), np.nan) for d in DD])


def own(s):
    c = closes(s)
    hi = np.array([np.nan] * 199 + [np.nanmax(c[i - 199:i + 1]) for i in range(199, n)])
    ma = np.array([np.nan] * 199 + [np.nanmean(c[i - 199:i + 1]) for i in range(199, n)])
    return c, hi, ma


def st(x):
    x = x[np.isfinite(x)]
    return f"{len(x):3d} ليلة نجح {100 * (x > 0).mean():3.0f}٪ {x.mean():+6.1f}$ t {x.mean() / x.std() * len(x) ** .5:+.1f}" if len(x) > 7 else f"{len(x)} قليل"


if __name__ == "__main__":
    for s in ("SPY", "QQQ", "IWM"):
        X, sg, C = R.load(OUT, s)
        c, hi, ma = own(s)
        rules = {"أعلى إغلاقٍ في 200 جلسة": c >= hi, "إشارةُ S&P نفسُها": SIG}
        rules["إشارتُه هو بلا إشارة S&P"] = (c >= hi) & ~SIG
        rules["فوق متوسّطه وأعلى 5 جلسات، بلا إشارةٍ منهما"] = (c > ma) & (c < hi) & ~SIG & np.r_[np.zeros(4, bool), [c[i] >= np.nanmax(c[i - 4:i + 1]) for i in range(4, n)]]
        for nm, m in rules.items():
            for z in (-.5, -.75, -1.0):
                j = R.NAMES.index(f"صاعد {z:+} عرض 3")
                p = X[:, j] * C[:, j] - (C[:, j] - L.FEE0) - 2.4
                p[~(m & ~far & np.isfinite(sg))] = np.nan
                print(f"{s} · {nm} · {z}: " + " | ".join(st(p[(DD >= a) & (DD < b)]) for a, b in ((0, 16800), (16800, R.CUT), (R.CUT, 99999))))

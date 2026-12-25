"""‏H216 بالشمعة اليوميّة منذ 1990: كلُّ يومٍ لامس فيه المؤشّرُ إغلاقَ أمس ناقصاً جزءاً من حركته المتوقَّعة — أين أغلق من ذلك الحدّ؟ بعد ليلة إشارةٍ وفي سائر الأيّام.

    python dip_daily.py [GSPC SPY QQQ …]
الدخولُ عند الحدّ نفسِه، أو عند الافتتاح إن فتح دونه. ولا يُعرف من الشمعة اليوميّة متى لامسه، فاللمسُ المتأخّرُ داخلٌ في العدّ ويُضعف الأثرَ ولا يصنعه."""
import datetime as dt
import json
import sys

import numpy as np


def load(s):
    r = json.load(open(f"data/daily/{s}.json"))["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    d = np.array([dt.date.fromtimestamp(t).toordinal() for t in r["timestamp"]])
    X = np.array([[np.nan if v is None else v for v in q[k]] for k in ("open", "high", "low", "close")], float).T
    ok = np.isfinite(X).all(1)
    return d[ok], X[ok]


def main():
    vd, vx = load("VIX")
    V = dict(zip(vd.tolist(), vx[:, 3]))
    t = lambda a: a.mean() / a.std() * len(a) ** .5 if len(a) > 3 else 0                          # noqa: E731
    for s in sys.argv[1:] or ["GSPC", "SPY"]:
        d, X = load(s)
        c, n = X[:, 3], len(d)
        ma = np.convolve(c, np.ones(200) / 200)[:n]
        hi = np.array([c[max(0, i - 199):i + 1].max() for i in range(n)])
        ok = np.arange(n) >= 200
        sig, up = ok & (c >= hi) & (c > ma), ok & (c > ma)
        sd = np.array([V.get(int(x), np.nan) for x in d]) / 100 / 252 ** .5 * .75
        yr = np.array([dt.date.fromordinal(int(x)).year for x in d])
        print(f"══ {s} {dt.date.fromordinal(int(d[0]))} ← {dt.date.fromordinal(int(d[-1]))}")
        for q in (.5, .75, 1.0):
            lv = c[:-1] * np.exp(-q * sd[:-1])
            en = np.minimum(lv, X[1:, 0])
            hit = (X[1:, 2] <= lv) & np.isfinite(lv)
            z = np.log(c[1:] / en) / sd[:-1]
            for a, b in ((1990, 2000), (2000, 2007), (2007, 2017), (2017, 2027)):
                m = hit & (yr[1:] >= a) & (yr[1:] < b)
                w1, w2, w3 = m & sig[:-1], m & ~sig[:-1] & up[:-1], m & ~up[:-1]
                f = lambda w: f"{w.sum():>3} · فوقه {100 * (z[w] > 0).mean():.0f}٪ {z[w].mean():+.2f} (‏t {t(z[w]):+.1f})" if w.sum() else "—"      # noqa: E731
                print(f"  {q} · {a}–{b - 1}: بعد الإشارة {f(w1)} | فوق 200 {f(w2)} | تحته {f(w3)}")


if __name__ == "__main__":
    main()

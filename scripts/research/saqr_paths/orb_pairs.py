"""‏H240 — كسرُ نطاق الافتتاح ببيع العقدين لا بشراء العقد: أوّلُ إغلاقِ خمس دقائق فوق قمّة أوّل ساعةٍ يُباع بوتٌ تحت قاعها ويُشترى الذي تحته، ودون القاع يُباع كولٌ فوق قمّتها؛ ويُمسكان إلى الإغلاق.

القاعدةُ منشورةٌ عند Option Alpha بأرقامه (نجاح 88.8٪). والثمنُ هنا محسوبٌ من مؤشّر اليوم الواحد أو الخوف ومضروبٌ بما يسعّره السوقُ فعلاً (‏H196)، وفوقه سنتان للفارق وعمولةُ أمرٍ واحد.
    BARS=<مجلّد الشموع> python3 orb_pairs.py [SPY QQQ IWM]
"""
import sys

WHO = sys.argv[1:] or ["SPY", "QQQ"]
sys.argv = ["x", "SPY"]
import numpy as np                              # noqa: E402

import both_sides as B                          # noqa: E402
import cvd_pair as V                            # noqa: E402

FEE = 2.29


def orders(s, m, wd, dear, real, up, last=54, small=0.0, big=9.0, far=0.0):
    """كلُّ يومٍ أمرٌ واحدٌ على الأكثر: (اليوم، لحظةُ الكسر، الكلفة، الصافي)."""
    A, n = s.A, s.n
    hi, lo = A[:, :m, 1].max(1), A[:, :m, 2].min(1)
    C = A[:, :, 3]
    br = (C > hi[:, None]) if up else (C < lo[:, None])
    ot = (C < lo[:, None]) if up else (C > hi[:, None])
    br, ot = br.copy(), ot.copy()
    for z in (br, ot):
        z[:, :m] = z[:, last:] = False
    f, g = np.where(br.any(1), br.argmax(1), 99), np.where(ot.any(1), ot.argmax(1), 99)
    w = hi / lo - 1
    i = np.where((f < 99) & (f < g) & (w >= small) & (w < big))[0]                         # أوّلُ كسرٍ في اليوم وحدَه
    k = f[i]
    sg = (s.v1 if real else s.sg)[i, k] * dear
    ok = np.isfinite(sg) & (sg > 0)
    i, k, sg = i[ok], k[ok], sg[ok]
    u = s.L / A[i, k + 1, 0]                                                                # الدخولُ بافتتاح الشمعة التالية
    e = s.L * A[i, 77, 3] / A[i, k + 1, 0]
    S = np.full(len(i), float(s.L))
    if up:
        K = np.floor(lo[i] * u - far * sg * s.L)
        cr = V.opt(S, K, sg, False) - V.opt(S, K - wd, sg, False)
        lose = np.clip(K - e, 0, wd)
    else:
        K = np.ceil(hi[i] * u + far * sg * s.L)
        cr = V.opt(S, K, sg, True) - V.opt(S, K + wd, sg, True)
        lose = np.clip(e - K, 0, wd)
    cr = np.maximum(cr - .02, 0)
    cost = 100 * (wd - cr) + FEE
    return i, k, cost, 100 * (wd - lose) - cost, cr


def line(s, i, cost, p):
    o, y = [], s.yr[i]
    for a, b in ((2016, 2019), (2020, 2022), (2023, 2024), (2025, 2099)):
        m = (y >= a) & (y <= b)
        r = p[m] / cost[m]
        o.append(f"{m.sum()}" if m.sum() < 20 else f"{m.sum()} {100 * (p[m] > 0).mean():.0f}٪ {p[m].mean():+.1f}$ t{r.mean() / r.std() * len(r) ** .5:+.1f}")
    return " | ".join(o)


if __name__ == "__main__":
    for sym in WHO:
        s = B.Fund(sym)
        print(f"══ {sym} · {s.ds[0]} ← {s.ds[-1]} · الأعمدة حتى 2019 | 2020–22 | 2023–24 | منذ 2025")
        for m, nm in ((3, "15 دقيقة"), (6, "30 دقيقة"), (12, "60 دقيقة")):
            for up in (True, False):
                for real, dear in ((False, 1.0), (False, .92), (True, .92)):
                    i, k, c, p, cr = orders(s, m, 3, dear, real, up)
                    if len(i) < 40:
                        continue
                    print(f"  {nm} · {'كسرٌ صاعد' if up else 'كسرٌ هابط'} · {'مؤشّرُ اليوم' if real else 'مؤشّرُ الخوف'} ×{dear} · قبضُه {100 * np.median(cr):.0f}$ من 300: {line(s, i, c, p)}", flush=True)

"""‏H238 (د) — هل يقوّي شرطٌ من شروط الوكيل ليلةَ إشارتنا بشكلها المعتمد (الحدُّ عند ‎−0.5 من الحركة المتوقَّعة)؟ مع الشرط وبدونه، لا مع الشرط وحده.

محسوباً منذ 1993 (جدولُ الميزان) على حجم SPY وشموع المؤشّر، وبأسعار SPY وQQQ المسجَّلة منذ 2010 (المصدرُ في aim40.py).
    python3 vol_night.py <مجلّد المصفوفات>
"""
import sys

ETF = sys.argv[1]
sys.argv = ["x", ETF]
import contextlib  # noqa: E402
import io  # noqa: E402
import os  # noqa: E402

import numpy as np  # noqa: E402

with contextlib.redirect_stdout(io.StringIO()):
    import aim40 as A
G, P, n, yr = A.G, A.P, A.n, A.yr
L = A.layers(P.feats(P.bars(os.path.join(P.HERE, "data", "SPY.json"))))[1]
sg = np.asarray(G.sig, bool)


def one(r, m, a, b):
    v = r[m & np.isfinite(r) & (yr >= a) & (yr < b)]
    return f"{len(v)}" if len(v) < 15 else f"{len(v)} {100 * (v > 0).mean():.0f}٪ {100 * v.mean():+.0f}٪ t{v.mean() / v.std() * len(v) ** .5:+.1f}"


calc = (G.W[:, 1] - G.C[:, 1] - 2.29) / (G.C[:, 1] + 2.29)
T = [("محسوب", calc, ((1993, 2000), (2000, 2010), (2010, 2016), (2016, 2022.83), (2022.83, 2030)))]
for s in ("SPY", "QQQ"):
    X = np.load(f"{ETF}/{s}.npz")["X"]
    z = list(A.Z).index(-.5) * len(A.WD)
    r = X[:, z + 2]
    r = np.where(np.isfinite(r), r, X[:, z + 1]) - 1
    T.append((f"{s} مسجَّل", r, A.ERA))
for nm, r, E in T:
    print(f"══ {nm} · ليلةُ الإشارة ·", " | ".join(f"{a:.0f}" for a, _ in E))
    print("  كلُّها:", " | ".join(one(r, sg, *e) for e in E))
    for k in ("الحجم", "‏RSI", "‏MACD", "‏VWAP", "لم تُستنفد", "اختراقٌ أو إعادتُه"):
        print(f"  مع {k}:", " | ".join(one(r, sg & L[k], *e) for e in E))
        print(f"  بلا {k}:", " | ".join(one(r, sg & ~L[k], *e) for e in E))

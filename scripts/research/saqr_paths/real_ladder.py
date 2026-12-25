"""‏H197 — أيُّ حدٍّ وأيُّ حصّةٍ لليلة القوّة يعطيان أسرعَ نموٍّ من 250$ بعقودٍ صحيحة؟ بأسعار SPY الحقيقيّة وحدَها (‏real_shapes.py build أوّلاً).

    python real_ladder.py <مجلّد المصفوفات>

ليالي القوّة منذ 2010 بترتيبها، وكلُّ بدايةٍ ثلاثةُ أشهرٍ من 16 ليلة (‏62 ليلةً في السنة). العرضُ من 5 نقاطٍ إلى نقطةٍ بما يتّسع له المال، والعمولةُ 2.4$ للأمر، وأقصاها ستّة أزواج."""
import sys

OUT = sys.argv[1]
sys.argv = ["x"]
import numpy as np  # noqa: E402

import real_shapes as R  # noqa: E402

X, sg, C = R.load(OUT, "SPY")
far = np.r_[np.diff(R.DD) >= 5, False]
night = R.G.sig & ~far & np.isfinite(sg)
FEE0 = 100 * R.FEE                                                   # كلفةُ الجدول فيها عمولةٌ موزَّعة: تُنزع وتُدفع للأمر كلِّه


def legs(z):
    c, w = {}, {}
    for k in (1, 2, 3, 5):
        j = R.NAMES.index(f"صاعد {z:+} عرض {k}")
        c[k], w[k] = C[:, j] - FEE0 * k / 3, X[:, j] * C[:, j]
    return c, w


def run(z, f, start, days, wide=(5, 3, 2, 1)):
    c, w = T[z]
    b = start
    path = [b]
    for i in days:
        for k in wide:
            one = c[k][i] + 2.4
            if not np.isfinite(c[k][i]) or not np.isfinite(w[k][i]):
                continue
            q = min(int(f * b / one + .5) if k > 1 else max(1, int(f * b / one)), int((.98 * b - 2.4) / max(c[k][i], 1)), 6)
            if q > 0:
                b += q * (w[k][i] - c[k][i]) - 2.4
                break
        path.append(b)
    return np.array(path)


T = {z: legs(z) for z in (-.25, -.5, -.75, -1.0, -1.25)}
if __name__ == "__main__":
    I = np.where(night)[0]
    print(f"{len(I)} ليلة قوّةٍ بأسعارٍ حقيقيّة، {R.D.d[I[0]]} ⇐ {R.D.d[I[-1]]}")
    for z in T:
        c, w = T[z]
        o = []
        for k in (1, 2, 3, 5):
            p = w[k][I] - c[k][I] - 2.4
            p = p[np.isfinite(p)]
            o.append(f"عرض {k}: {np.nanmedian(c[k][I]):.0f}$ نجح {100 * (p > 0).mean():.0f}٪ {p.mean():+.1f}$ t {p.mean() / p.std() * len(p) ** .5:+.1f}")
        print(f"الحدُّ {z}: " + " · ".join(o))
    for lab, J in (("2010 ⇐ 10/2022", I[R.DD[I] < R.CUT]), ("11/2022 ⇐ 12/2025", I[R.DD[I] >= R.CUT])):
        for start in (250, 1000, 5000):
            out = []
            for z in (-.25, -.5, -.75, -1.0):
                for f in (.2, .35, .5, .7, .9):
                    P = np.array([run(z, f, start, J[a:a + 16]) for a in range(0, len(J) - 16, 2)])
                    g = 100 * ((np.median(P[:, -1]) / start) ** (1 / 13) - 1)
                    out.append((g, z, f, 100 * (np.percentile(P[:, -1], 10) / start - 1), 100 * np.mean(P[:, -1] > start), 100 * np.mean(P.min(1) < .5 * start)))
            print(f"— {lab} من {start}$، الأفضلُ بالوسيط: " + " | ".join(f"حدُّ {z} حصّةُ {100 * f:.0f}٪ ⇐ {g:+.1f}٪ في الأسبوع (أسوأُ عُشرٍ {lo:+.0f}٪ في ثلاثة أشهر، ربح {w:.0f}٪ من البدايات، نزل نصفُه {h:.0f}٪)" for g, z, f, lo, w, h in sorted(out, reverse=True)[:4]))
            q = [x for x in out if x[1] == -.5 and x[2] in (.2, .35)]
            print("      القاعدةُ العاملة تقريباً: " + " | ".join(f"حصّةُ {100 * f:.0f}٪ ⇐ {g:+.1f}٪ (أسوأُ عُشر {lo:+.0f}٪، ربح {w:.0f}٪)" for g, z, f, lo, w, h in q))

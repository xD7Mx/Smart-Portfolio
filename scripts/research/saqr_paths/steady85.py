"""‏H264 — مقياسُ المالك (2026-12-29): عقودٌ تنجح 85٪ فأكثر وبانتظام (كلَّ يومٍ أو نصفَ الأسبوع على الأقلّ)، وربحُ الصفقة مرن.

كلُّ حالٍ للسوق × كلُّ شكلٍ × كلُّ أجل، بأسعار العرض والطلب المسجَّلة (‏real_shapes.py build): يُعرض ما نجح 85٪ فأكثر وربح في كلّ عهد،
ومعه العددُ نفسُه بحالاتٍ مُزاحةٍ في الزمن — فما لا يفوقه مصادفة.
    PYTHONPATH=<duckdb> python steady85.py <مجلّد المصفوفات> [SPY,QQQ,IWM] [1,2,3,5,10] [أدنى نجاح 85]
"""
import sys

ARG = sys.argv[1:]
sys.argv = ["x"]
import numpy as np                              # noqa: E402
import real_shapes as R                         # noqa: E402

DD, CUT, NAMES = R.DD, R.CUT, R.NAMES
OUT = ARG[0]
SY = (ARG[1] if len(ARG) > 1 else "SPY,QQQ,IWM").split(",")
HS = [int(x) for x in (ARG[2] if len(ARG) > 2 else "1,2,3,5,10").split(",")]
WIN = float(ARG[3]) if len(ARG) > 3 else 85.
ERA = [(DD < 16800), (DD >= 16800) & (DD < CUT), (DD >= CUT)]
rng = np.random.default_rng(7)


def cells(X, m):
    """لكلّ شكل: في كلّ عهدٍ العددُ والنجاحُ والمتوسّط."""
    o = []
    for e in ERA:
        x = X[m & e] - 1
        ok = np.isfinite(x)
        n = ok.sum(0)
        with np.errstate(all="ignore"):
            o.append((n, 100 * np.where(ok, x > 0, 0).sum(0) / n, 100 * np.nansum(x, 0) / n))
    return o


def passes(X, m, need=30):
    c = cells(X, m)
    n = np.array([q[0] for q in c])
    w = np.array([q[1] for q in c])
    a = np.array([q[2] for q in c])
    big = n >= need
    good = np.where(big, (w >= WIN) & (a > 0), True).all(0) & big[1] & big[2]
    return good, c


if __name__ == "__main__":
    for s in SY:
        for H in HS:
            X, sg, C = R.load(OUT, f"{s}{H if H > 1 else ''}")
            S = R.states(sg)
            hit, null = [], []
            for nm, m in S.items():
                g, c = passes(X, m)
                for j in np.where(g)[0]:
                    hit.append((nm, j, c))
            for _ in range(12):
                k = int(rng.integers(70, len(DD) - 70))
                null.append(sum(int(passes(X, np.roll(m, k))[0].sum()) for nm, m in S.items() if nm not in ("كلُّ ليلة",)))
            have = np.isfinite(sg)
            print(f"══ {s} بعد {H} جلسة · نجح {len(hit)} وجهاً · والمُزاحُ في الزمن {np.mean(null):.0f} (أقصاه {max(null)})")
            by = {}
            for nm, j, c in hit:
                by.setdefault(nm, []).append((min(c[1][2][j], c[2][2][j]), j, c))
            for nm, L in sorted(by.items(), key=lambda x: -len(x[1]))[:14]:
                t, j, c = max(L, key=lambda x: x[0])
                yr = lambda e: (S[nm] & have & e).sum() / max((DD[have & e].max() - DD[have & e].min()) / 365.25, .1) if (have & e).any() else 0     # noqa: E731
                print(f"   {nm} ({len(L)} شكلاً · {yr(ERA[1]):.0f} ثمّ {yr(ERA[2]):.0f} ليلةً في السنة) أفضلُها {NAMES[j]} ({np.nanmean(C[S[nm], j]):.0f}$): "
                      + " ‖ ".join(f"{c[e][0][j]}: {c[e][1][j]:.0f}٪ {c[e][2][j]:+.1f}٪" if c[e][0][j] >= 10 else "—" for e in range(3)))

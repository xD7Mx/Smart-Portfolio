"""‏H161 (تتمّة) — كلُّ ما عندنا معاً بأفضل حصصه: كم يبلغ نموُّ الأسبوع؟ ليلةُ القوّة · الليلةُ بعد ثلاثة هبوط (‏H151) · التدفّقُ المؤكَّد بعقدين على SPY وQQQ.

الحصصُ تُختار على النصف الأوّل وتُقاس على الثاني (وبالعكس) — ثمّ على العهد كلِّه وقد عُرفت نتائجُه (سقفٌ لا يُبلَغ). بلا قيد أصغر عقد، فالحقيقةُ من 250$ أدنى.

    python3 total_growth.py
"""
import contextlib
import io
import sys

sys.argv = ["x", "300", "250"]
import numpy as np                          # noqa: E402

with contextlib.redirect_stdout(io.StringIO()):
    import streak_down as T
    import steady as S
    sys.argv = ["x"]
    import flow_spread as FS
import flow_agree as F                       # noqa: E402

n, yr, ds = S.n, S.yr, [str(x) for x in S.P.D.d]
ix = {d: i for i, d in enumerate(ds)}
R = {}
C, W = S.tab(.5, .4)
R["ليلة القوّة"] = np.where(S.sig & np.isfinite(C[:, 3]), (W[:, 3] - C[:, 3] - 2.29) / (C[:, 3] + 2.29), 0)
c, w = T.pair(-.5, 3)
R["بعد ثلاثة هبوط"] = np.where(T.night & np.isfinite(c), (w - c - 2.29) / (c + 2.29), 0)
for sym, m, wd in (("SPY", -.2, 5), ("QQQ", -.8, 5)):
    d_, A, sg = FS.sigma(sym)
    tot = -F.D * F.agree(A).sum(2)
    a = np.zeros(n)
    for i in range(60, len(d_)):
        k = next((k for k in range(5, 54) if tot[i, k] <= -7), None)
        if k is not None and not np.isnan(sg[i, k]) and str(d_[i]) in ix:
            x, v = FS.trades(d_, A, sg, np.array([i]), np.array([k]), m, wd)
            a[ix[str(d_[i])]] = v[0] / x[0] - 1
    R["تدفّق " + sym] = a
nm, X = list(R), np.nan_to_num(np.stack(list(R.values()), 1))
grid = np.arange(0, .81, .05)


def best(I, cols):
    f, top = np.zeros(X.shape[1]), 0.0                                      # تحسينٌ إحداثيّ: كلُّ حصّةٍ بدورها حتى يثبت
    for _ in range(6):
        for j in cols:
            g = []
            for v in grid:
                h = f.copy()
                h[j] = v
                g.append(-9 if h[1:].sum() + h[0] > .95 else np.log1p(X[I] @ h).mean())
            f[j] = grid[int(np.argmax(g))]
    return f


wk = lambda f, I: 100 * (np.exp(np.log1p(X[I] @ f).mean() * 252 / 52) - 1)   # noqa: E731
P1, P2 = np.where((yr >= 2017) & (yr < 2022))[0], np.where(yr >= 2022)[0]
ALL = np.r_[P1, P2]
for cols in ([0], [0, 1], [0, 1, 2, 3]):
    f1, f2, fa = best(P1, cols), best(P2, cols), best(ALL, cols)
    x = X[ALL] @ fa
    weeks = np.add.reduceat(np.log1p(x), np.arange(0, len(x), 5))
    print(" + ".join(nm[j] for j in cols), f"· بحصص النصف الآخر: {wk(f2, P1):+.1f}٪ ثمّ {wk(f1, P2):+.1f}٪ · بحصصٍ عُرفت نتائجُها {wk(fa, ALL):+.1f}٪ {np.round(fa, 2).tolist()} · الأسبوع: ربح {100 * (weeks > 0).mean():.0f}٪ خسر {100 * (weeks < 0).mean():.0f}٪ بلغ ‎+20٪ {100 * (weeks > np.log(1.2)).mean():.0f}٪")
for j, k in enumerate(nm):
    v = X[ALL, j]
    v = v[v != 0]
    print(f"  {k}: {len(v) / len(ALL) * 252:.0f} في السنة · نجح {100 * (v > 0).mean():.0f}٪ · متوسّط {100 * v.mean():+.1f}٪ · الجودة {v.mean() / v.std() * (len(v) / len(ALL) * 252) ** .5:.2f}")
q = [X[ALL, j].mean() / X[ALL, j].std() * 252 ** .5 for j in range(4)]
print(f"مجموعُ مربّعات الجودة {sum(v * v for v in q):.1f} — و‎20٪ في الأسبوع يلزمها {2 * 52 * np.log(1.2):.1f}")

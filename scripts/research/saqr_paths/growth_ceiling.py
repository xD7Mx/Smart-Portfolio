"""‏H157 — سقفُ النموّ: أفضلُ حصّةٍ لليلة القوّة بلا قيدِ أصغر عقد، وكم ليلةً مستقلّةً مثلَها في السنة يحتاجها 20٪ أسبوعيّاً؛ ثمّ (‏H154) الليلةُ بعقودٍ من دولارٍ واحد.

    python growth_ceiling.py"""
import sys, io, contextlib
sys.path.insert(0, "."); sys.argv = ["x", "300", "250"]
import numpy as np
with contextlib.redirect_stdout(io.StringIO()): import steady as S
yr, n = S.yr, S.n; C, W = S.tab(.5, .4)
for lab, lo, hi in (("2002–2012", 2002, 2013), ("2013–2026", 2013, 2027), ("2020–2026", 2020, 2027)):
    i = np.where((yr >= lo) & (yr < hi) & S.sig & np.isfinite(C[:, 3]))[0]; Y = ((yr >= lo) & (yr < hi)).sum() / 252
    for d, fee, nm in ((0, 2.29, "كما هو"), (0, .7, "بأوامر كبيرة")):
        c = C[i, 3] + d + fee; r = (W[i, 3] - c) / c; fs = np.linspace(0, .95, 96); g = np.array([np.log1p(f * r).mean() for f in fs]); k = int(np.argmax(g)); nn = len(i) / Y
        dd = np.cumsum(np.log1p(fs[k] * r)); dd = 100 * (np.exp((dd - np.maximum.accumulate(dd)).min()) - 1); h = max(1, k // 2)
        wk = lambda a: 100 * (np.exp(a * nn / 52) - 1)
        print(f"{lab} {nm}: {nn:.0f} ليلة/سنة · نجح {100*(r>0).mean():.0f}% · عائدُ الليلة {100*r.mean():+.1f}% (قوّتُها {r.mean()/r.std():.2f}) · أعلى نموٍّ ممكن {wk(g[k]):+.1f}% أسبوعيّاً بحصّة {100*fs[k]:.0f}% وأعمقُ هبوط {dd:.0f}% · بنصفها {wk(g[h]):+.1f}% · ليالٍ مستقلّةٌ لـ20%: {np.log(1.2)*52/g[k]:.0f} في السنة")


G = S.G
def odds(a, b):
    k = np.floor(G.F * np.exp(np.where(G.hot, -b, -a) * .9 * G.u) + 1e-9); p = np.full(n, np.nan); w = np.full(n, np.nan)
    i = np.where(S.sig & (k >= 703) & (k <= 760))[0]; kk = k[i].astype(int)
    p[i] = 1 - (G.P[i, kk - 700 + 1] - G.P[i, kk - 700 - 1]) / 2; w[i] = G.E[i] >= kk; return p, w
def run(p, w, extra, f, lo, hi, B0=250.):
    A = np.where((yr >= lo) & (yr < hi))[0]; A = A[A < n - 253][::7]; c = np.minimum(np.ceil(p * 100 - 1e-9) / 100 + extra / 100, .99) + .01
    X = np.full((len(A), 253), B0)
    for j in range(252):
        i = A + j; cash = X[:, j]; ok = np.isfinite(c[i]); q = np.where(ok, np.floor(f * cash / np.where(ok, c[i], 1)), 0); X[:, j + 1] = cash + np.where(ok, q * (w[i] - c[i]), 0)
    med = lambda d: 100 * ((np.median(X[:, d]) / B0) ** (5 / d) - 1); wk = 100 * (np.exp(np.log(np.maximum(X[:, 252], 1) / B0).mean() / 50.4) - 1)
    dd = np.median((X / np.maximum.accumulate(X, 1)).min(1) - 1) * 100
    return f"{med(21):+.1f}|{med(63):+.1f}|{med(252):+.1f} مركّب {wk:+.1f} رابح {100*(X[:,21]>B0).mean():.0f}|{100*(X[:,63]>B0).mean():.0f}|{100*(X[:,252]>B0).mean():.0f}% هبوط {dd:.0f}%"
for z, h in ((.5, .4), (.8, .7), (.2, .1)):
    p, w = odds(z, h); m = np.isfinite(p) & (yr >= 2013); print(f"── حدُّ ‎−{z}: نجح {100*w[m].mean():.0f}% وثمنُه {100*p[m].mean():.0f} سنتاً من {m.sum()} ليلة")
    for ex in (0, 1, 2, 3, 5):
        print(f"   أغلى من العدل بـ{ex} سنت · " + " · ".join(f"حصّة {int(100*f)}%: {run(p, w, ex, f, 2013, 2027)}" for f in (.2, .35)))

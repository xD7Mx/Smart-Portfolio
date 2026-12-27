"""‏H242 — نموذجٌ يتعلّم من كلّ الليالي منذ 1990 أيُّها يربح فيها عقدا الصعود (أو الهبوط أو الجهتان)، ويُمتحن كلَّ سنةٍ بما قبلها على أسعار SPY وQQQ المسجَّلة 2010–2025.

السؤال: أيجد ليالي جديدةً خارج ليالي إشارتنا بجودتها؟ وأيُحسّن الاختيارَ بينها؟
الأسعار: ‏Philipp D. Dubach، Historic Options Dataset، رخصة MIT (عبر github.com/anahatsingh-ui/options-dataset-hist وgithub.com/Darthh/Nasdaq-QQQ-Options-Data).
    PYTHONPATH=<sklearn>:. python3 learn_night.py <مجلّد المصفوفات>
"""
import contextlib
import io
import sys

ETF = sys.argv[1]
sys.argv = ["x", ETF]
import numpy as np                              # noqa: E402
import pandas as pd                             # noqa: E402
from sklearn.ensemble import HistGradientBoostingRegressor as HGB  # noqa: E402

with contextlib.redirect_stdout(io.StringIO()):
    import aim40 as M
G, D, n, DD = M.G, M.D, M.n, M.DD
yr = np.array([int(d[:4]) for d in D.d])
c, h, l, o, vix = (np.asarray(getattr(D, k), float) for k in ("c", "h", "l", "o", "vix"))
S = lambda x: pd.Series(x)                      # noqa: E731
r = S(np.log(c)).diff()
vol = r.rolling(20).std()


def rsi(k):
    u, d = r.clip(lower=0).ewm(alpha=1 / k).mean(), (-r).clip(lower=0).ewm(alpha=1 / k).mean()
    return 100 * u / (u + d)


F = {"r1": r / vol, "r2": r.rolling(2).sum() / vol, "r5": r.rolling(5).sum() / vol, "r20": r.rolling(20).sum() / vol, "rsi2": rsi(2), "rsi14": rsi(14),
     "h20": np.log(S(c) / S(c).rolling(20).max()) / vol, "l20": np.log(S(c) / S(c).rolling(20).min()) / vol, "h252": np.log(S(c) / S(c).rolling(252).max()), "m200": np.log(S(c) / S(c).rolling(200).mean()),
     "m50": np.log(S(c) / S(c).rolling(50).mean()) / vol, "vix": S(vix), "dv1": S(vix).pct_change(), "dv5": S(vix).pct_change(5), "vz": S(vix) / S(vix).rolling(60).mean(), "wd": S([pd.Timestamp(d).weekday() for d in D.d]),
     "gap": S(np.r_[np.diff(DD), 1]), "dom": S([int(d[8:]) for d in D.d]), "mon": S([int(d[5:7]) for d in D.d]), "rng": np.log(S(h) / S(l)) / vol, "loc": (S(c) - S(l)) / (S(h) - S(l)).clip(lower=1e-9), "og": np.log(S(o) / S(c).shift()) / vol,
     "v3": S(np.asarray(D.v3, float)) / vix, "v9": S(np.asarray(D.v9, float)) / vix, "v1": S(np.asarray(D.v1, float)) / vix, "up": (r > 0).astype(int).groupby((r <= 0).cumsum()).cumsum(), "sig": S(np.asarray(G.sig, float))}
for k in (3, 5, 10, 20, 60):
    F[f"iv{k}"] = np.log(S(vix) / 100 / 252 ** .5 / r.rolling(k).std().clip(lower=1e-4))
F = pd.DataFrame({k: np.asarray(v, float) for k, v in F.items()}).replace([np.inf, -np.inf], np.nan)
nx = np.r_[np.log(c[1:] / c[:-1]), np.nan]
u = np.asarray(G.u, float)                                                                     # الحركةُ المتوقَّعة لليلة
z = nx / u
P1 = {"صعود": np.clip((-.5 - z) / .6, 0, 1), "هبوط": np.clip((z - .5) / .6, 0, 1)}               # ما يُخسر من عرضٍ نحوُه 0.6 من الحركة
X = {s: np.load(f"{ETF}/{s}.npz")["X"] for s in ("SPY", "QQQ")}
zi, nz, nw = list(M.Z).index, len(M.Z), len(M.WD)


def real(s, up):
    j = zi(-.5) * nw if up else nz * nw + zi(.5) * nw
    a = X[s][:, j + 2]
    return np.where(np.isfinite(a), a, X[s][:, j + 1]) - 1


pred = {k: np.full(n, np.nan) for k in P1}
ok = np.isfinite(z) & (np.arange(n) > 260)
for Y in range(2010, 2026):
    a, b = ok & (yr < Y), yr == Y
    for k, y in P1.items():
        p = 0
        for sd in range(4):
            p = p + HGB(max_iter=80, max_depth=3, min_samples_leaf=150, learning_rate=.05, l2_regularization=20, max_features=.4, random_state=sd).fit(F[a], y[a]).predict(F[b]) / 4
        pred[k][b] = p
sig = np.asarray(G.sig, bool)


def cell(v):
    return f"{len(v)}" if len(v) < 15 else f"{len(v)} نجح{100 * (v > 0).mean():.0f}٪ {100 * v.mean():+.0f}٪ t{v.mean() / v.std() * len(v) ** .5:+.1f}"


print("ليالي الأسعار الفعليّة · الأعمدة 2010–15 | 2016–10/22 | منذ 11/22")
for s in ("SPY", "QQQ"):
    for k, up in (("صعود", True), ("هبوط", False)):
        R, q = real(s, up), pred[k]
        have = np.isfinite(R) & np.isfinite(q)
        print(f"══ {s} · {k} · ارتباطُ التقدير بالخسارة {np.corrcoef(q[have], -R[have])[0, 1]:+.3f}")
        for nm, m in (("كلُّ الليالي", have), ("ليالي الإشارة", have & sig), ("خارج الإشارة", have & ~sig)):
            rk = np.full(n, np.nan)
            for i in np.where(m)[0]:                                                             # الرتبةُ بين ما سبق وحده
                w = q[max(0, i - 500):i][m[max(0, i - 500):i]]
                rk[i] = (w > q[i]).mean() if len(w) > 60 else np.nan
            for t, f in (("كلُّها", m), ("أفضلُ خُمس", m & (rk >= .8)), ("أفضلُ عُشر", m & (rk >= .9)), ("أسوأُ خُمس", m & (rk <= .2))):
                print(f"  {nm} · {t}: " + " | ".join(cell(R[f & (M.yr >= a) & (M.yr < b)]) for a, b in M.ERA))

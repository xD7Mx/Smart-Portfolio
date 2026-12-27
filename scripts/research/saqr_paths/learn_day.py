"""‏H241 — نموذجٌ يتعلّم جهةَ ما بقي من اليوم على SPY وQQQ من شموع خمس الدقائق، ويُمتحن كلَّ سنةٍ بما تعلّمه من السنوات قبلها وحدها.

كلَّ نصف ساعةٍ من 10:00 إلى 14:30 تُقرأ 30 صفةً (الفجوة، وما مضى من اليوم، ومكانُ السعر من مداه وVWAP ونطاقِ الافتتاح، ودلتا الحجم، والأيّامُ السابقة، والخوف، والصندوقان الآخران).
والهدفُ ما بقي إلى الإغلاق مقسوماً على حركته المتوقَّعة، فلا يُحسب للنموذج إلا الاتّجاه. وليلةُ إشارتنا بالمقياس نفسِه للمقارنة.
    BARS=<مجلّد الشموع> PYTHONPATH=<sklearn>:. python3 learn_day.py
"""
import os
import pickle
import sys

OUT = sys.argv[1] if len(sys.argv) > 1 else None
sys.argv = ["x", "SPY"]
import numpy as np                              # noqa: E402
import pandas as pd                             # noqa: E402
from sklearn.ensemble import HistGradientBoostingRegressor as HGB  # noqa: E402

import both_sides as B                          # noqa: E402

KS = [5, 11, 17, 23, 29, 35, 41, 47, 53]                                                        # آخرُ شمعةٍ مكتملةٍ قبل القرار
F3 = {s: B.Fund(s) for s in ("SPY", "QQQ", "IWM")}
ds = sorted(set(F3["SPY"].ds) & set(F3["QQQ"].ds) & set(F3["IWM"].ds))
ix = {s: np.array([{d: i for i, d in enumerate(f.ds)}[d] for d in ds]) for s, f in F3.items()}
A = {s: f.A[ix[s]] for s, f in F3.items()}
n = len(ds)
yr = np.array([d.year for d in ds])


def roll(x, w, f=np.mean):
    return pd.Series(x).rolling(w).agg(f).shift(1).to_numpy()


def feats(s):
    a, o = A[s], [z for z in ("SPY", "QQQ", "IWM") if z != s]
    C, H, L, V = a[:, :, 3], a[:, :, 1], a[:, :, 2], a[:, :, 4]
    day = np.r_[np.nan, np.log(C[1:, 77] / C[:-1, 77])]
    pc = np.r_[np.nan, C[:-1, 77]]
    # التقسيمُ لا يغيّر عائدَ يومٍ واحدٍ إلا يومَه: يُترك ما فوق 20٪
    day[np.abs(day) > .2] = 0
    lv = np.cumsum(np.nan_to_num(day))
    sd = roll(day, 20, np.std)
    m200, m20, h20 = lv - pd.Series(lv).rolling(200).mean().to_numpy(), lv - pd.Series(lv).rolling(20).mean().to_numpy(), lv - pd.Series(lv).rolling(20).max().to_numpy()
    dn = np.sign(C - a[:, :, 0]) * V
    vw = np.cumsum((H + L + C) / 3 * V, 1) / np.maximum(np.cumsum(V, 1), 1)
    av = pd.DataFrame(np.cumsum(V, 1)).rolling(20).mean().shift(1).to_numpy()
    rows = []
    for k in KS:
        hi, lo, c = H[:, :k + 1].max(1), L[:, :k + 1].min(1), C[:, k]
        r5 = np.diff(np.log(C[:, :k + 1]), axis=1)
        X = {"k": np.full(n, k), "gap": np.log(a[:, 0, 0] / pc) / sd, "open": np.log(c / a[:, 0, 0]) / sd, "day": np.log(c / pc) / sd, "l6": np.log(c / C[:, k - 5]) / sd, "l12": np.log(c / C[:, max(0, k - 11)]) / sd,
             "l3": np.log(c / C[:, k - 2]) / sd, "pos": (c - lo) / np.maximum(hi - lo, 1e-9), "rng": np.log(hi / lo) / sd, "vw": np.log(c / vw[:, k]) / sd, "or": np.log(c / H[:, :6].max(1)) / sd, "orl": np.log(c / L[:, :6].min(1)) / sd,
             "cvd": np.cumsum(dn, 1)[:, k] / np.maximum(np.cumsum(V, 1)[:, k], 1), "cv6": dn[:, k - 5:k + 1].sum(1) / np.maximum(V[:, k - 5:k + 1].sum(1), 1), "vr": np.cumsum(V, 1)[:, k] / av[:, k],
             "rv": r5.std(1) * 78 ** .5 / sd, "d1": np.r_[np.nan, day[:-1]] / sd, "d5": np.r_[np.nan, (lv - np.r_[[np.nan] * 5, lv[:-5]])[:-1]] / sd, "m200": np.r_[np.nan, m200[:-1]], "m20": np.r_[np.nan, m20[:-1]], "h20": np.r_[np.nan, h20[:-1]],
             "late": np.r_[np.nan, np.log(C[:-1, 77] / C[:-1, 65])] / sd, "sd": sd, "wd": np.array([d.weekday() for d in ds]), "mon": np.array([d.day for d in ds])}
        for z in o:
            X["x" + z] = (np.log(A[z][:, k, 3] / A[z][:, 0, 0]) - np.log(c / a[:, 0, 0])) / sd
            X["g" + z] = np.log(A[z][:, k, 3] / np.r_[np.nan, A[z][:-1, 77, 3]]) / sd
        X = pd.DataFrame(X)
        rem = np.log(C[:, 77] / a[:, k + 1, 0])
        X["y"], X["i"], X["rem"] = rem, np.arange(n), rem
        X["vix"] = F3[s].sg[ix[s], k]                                                           # حركةُ ما بقي من مؤشّر الخوف
        X["v1"] = F3[s].v1[ix[s], k]
        rows.append(X)
    T = pd.concat(rows, ignore_index=True)
    T["s"] = s
    return T


T = pd.concat([feats(s) for s in ("SPY", "QQQ")], ignore_index=True)
T = T[(T.i >= 220) & np.isfinite(T.vix) & (T.rem.abs() < .15)].reset_index(drop=True)
T["yr"] = yr[T.i]
cols = [c for c in T.columns if c not in ("y", "i", "rem", "v1", "s", "yr")]
T["q"] = T.s.eq("QQQ").astype(float)
cols.append("q")
T["w"], T["p"] = np.nan, np.nan
for Y in range(2019, 2027):
    a, b = T.yr < Y, T.yr == Y
    # حركةٌ متوقَّعةٌ تعرف هدوءَ اليوم: تُتعلَّم من الماضي كي لا يُحسب التقلّبُ اتّجاهاً
    g = HGB(loss="absolute_error", max_iter=120, max_depth=4, min_samples_leaf=300, learning_rate=.06).fit(T.loc[a, cols], np.log(T.rem[a].abs().clip(1e-5) / T.vix[a]))
    wa, wb = np.exp(g.predict(T.loc[a, cols])) * T.vix[a], np.exp(g.predict(T.loc[b, cols])) * T.vix[b]
    f = np.sqrt((T.rem[a] ** 2).mean() / (wa ** 2).mean())
    ya = (T.rem[a] / (wa * f)).clip(-3, 3)
    T.loc[b, "w"] = wb * f
    p = np.zeros(b.sum())
    for sd in range(4):
        p += HGB(max_iter=90, max_depth=4, min_samples_leaf=400, learning_rate=.04, l2_regularization=20, max_features=.5, random_state=sd).fit(T.loc[a, cols], ya).predict(T.loc[b, cols]) / 4
    T.loc[b, "p"] = p
T = T[T.p.notna()].copy()
T["z"] = (T.rem / T.w).clip(-4, 4)
if OUT:
    pickle.dump((T, ds), open(OUT, "wb"))
print(f"{len(T)} لحظة في {T.i.nunique()} يوماً · 2019–2026 · ارتباطُ التقدير بالواقع {np.corrcoef(T.p, T.z)[0, 1]:+.3f}")


def show(nm, v):
    d = v.groupby("i").z.mean()
    o = [f"{len(d)} يوماً: {d.mean():+.2f} من الحركة (t {d.mean() / d.std() * len(d) ** .5:+.1f}) والجهةُ صحيحةٌ {100 * (v.z > 0).mean():.0f}٪"]
    for a, b in ((2019, 2020), (2021, 2022), (2023, 2024), (2025, 2026)):
        e = v[(v.yr >= a) & (v.yr <= b)].groupby("i").z.mean()
        o.append("—" if len(e) < 10 else f"{e.mean():+.2f}")
    print(f"  {nm}: " + " · ".join(o))


show("كلُّ اللحظات", T)
for q in (.9, .95, .98, .99):
    show(f"أعلى {100 - 100 * q:.0f}٪ صعوداً", T[T.p >= T.p.quantile(q)])
    show(f"أعلى {100 - 100 * q:.0f}٪ هبوطاً", T[T.p <= T.p.quantile(1 - q)].assign(z=lambda x: -x.z))

"""نمطُ عقود المنافس على ثلاث سنوات (‏H306): كولُ سهمٍ نزل عن إغلاق أمسه ثمّ عاد فوق متوسّط يومه، يُمسك حتى ثلاث جلسات بهدف.

    BARS=<مجلّدُ شموع نصف الساعة لكلّ شركة: t,o,h,l,c,v> python scripts/research/saqr_paths/rebound_hold.py

37 شركةً من IBKR، فبراير 2024 → ديسمبر 2026. كلُّ جلسةٍ صوتٌ واحد. والعقدُ **محسوبٌ لا مسجَّل**: درجتُه فوق السعر بحركة يومٍ، وينتهي بعد سبع جلسات، وتقلّبُه 1.15 من
تقلّب السهم في عشرين يوماً، وفارقُه 2٪ في كلّ جهة، وعمولتاه 3.5٪ من ثمنه — فالمقارنةُ بين الشروط هي الحكم، لا الرقمُ وحدَه.
"""
import datetime as dt
import glob
import gzip
import os
from math import sqrt
from zoneinfo import ZoneInfo

import numpy as np
from scipy.stats import norm

NY, BARS = ZoneInfo("America/New_York"), os.environ["BARS"]
AIMS, HOLD, COST = (.2, .4), 3, .035


def table(p):
    a = np.loadtxt(gzip.open(p, "rt"), delimiter=",", skiprows=1, usecols=range(6))
    u, off = (a[:, 0] // 86400).astype(int), {}
    for x in np.unique(u):
        off[x] = int(dt.datetime.fromtimestamp(int(x) * 86400 + 54000, dt.timezone.utc).astimezone(NY).utcoffset().total_seconds())
    t = a[:, 0].astype(int) + np.array([off[x] for x in u])
    return a, t // 86400, (t % 86400) // 60 - 570


def bs(S, K, s, t):
    q = s * np.sqrt(np.maximum(t, 1e-6))
    x = np.log(S / K) / q + q / 2
    return S * norm.cdf(x) - K * norm.cdf(x - q)


_, d, m = table(os.path.join(BARS, "NVDA.csv.gz"))
ds, c = np.unique(d[(m >= 0) & (m < 390)], return_counts=True)
D = ds[c >= 13]
ND, G = len(D), []
for p in sorted(glob.glob(os.path.join(BARS, "*.csv.gz"))):
    a, d, m = table(p)
    g, i = np.full((ND, 13, 5), np.nan), np.searchsorted(D, d)
    ok = (i < ND) & (m >= 0) & (m < 390)
    ok[ok] = D[i[ok]] == d[ok]
    g[i[ok], m[ok] // 30] = a[ok, 1:6]
    for k in range(1, 13):
        b = np.isnan(g[:, k, 3])
        g[b, k, :4], g[b, k, 4] = g[b, k - 1, 3:4], 0
    G.append(g)
G = np.stack(G)
YR = np.array([(dt.date(1970, 1, 1) + dt.timedelta(int(x))).year for x in D])
CL, DC, V = G[:, :, :, 3], G[:, :, 12, 3], G[:, :, :, 4]
MEAN = np.cumsum(G[:, :, :, 1:4].mean(3) * V, 2) / np.maximum(np.cumsum(V, 2), 1)
RET, SG = np.diff(np.log(DC), axis=1), np.full(DC.shape, np.nan)
for i in range(21, ND):
    SG[:, i] = np.nanstd(RET[:, i - 21:i - 1], axis=1)
IN = slice(1, ND - HOLD)
ROWS = []
for k in range(1, 12):                                                   # قراءةُ 10:30 … 15:30
    px, s = CL[:, IN, k], SG[:, IN]
    iv, t0 = s * 1.15, 7 + (12 - k) / 13
    K = px * (1 + iv)
    c0, res, last = bs(px, K, iv, t0) * 1.02, {x: np.full(px.shape, np.nan) for x in AIMS}, None
    for q in range(HOLD):
        for j in range(k + 1 if q == 0 else 0, 13):
            at, t = slice(1 + q, ND - HOLD + q), t0 - (q + (j - k) / 13)
            top = bs(G[:, at, j, 1], K, iv, t) * .98
            for x in AIMS:
                res[x][np.isnan(res[x]) & (top >= c0 * (1 + x))] = x
            last = bs(G[:, at, j, 3], K, iv, t) * .98
    for x in AIMS:
        z = np.isnan(res[x])
        res[x][z] = (last / c0 - 1)[z]
        res[x] -= COST
    ROWS.append((k, px / DC[:, :ND - HOLD - 1] - 1, px / MEAN[:, IN, k] - 1, s, np.log(DC[:, HOLD:ND - 1] / px) / s, *res.values()))
DAY = np.broadcast_to(np.arange(1, ND - HOLD), ROWS[0][1].shape)


def tell(name, f):
    acc = {}
    for k, pr, w, s, fw, a, b in ROWS:
        z = f(pr, w, s) & ~np.isnan(fw) & ~np.isnan(b)
        for i, *x in zip(DAY[z], fw[z], a[z], b[z]):
            acc.setdefault(i, []).append(x)
    A, W, y = np.array([np.mean(x, 0) for x in acc.values()]), np.concatenate([np.array(x) for x in acc.values()]), YR[list(acc)]
    t = A.mean(0) / A.std(0) * sqrt(len(A) / HOLD)                       # النوافذُ متداخلةٌ ثلاثَ جلسات
    print(f"{name}: {len(W)} في {len(A)} يوماً · السهمُ {A[:, 0].mean():+.2f} من حركة يومه (t {t[0]:+.1f}) · " + " · ".join(
        f"هدف {100 * x:.0f}٪ نجح {100 * (W[:, 1 + i] > 0).mean():.0f}٪ {100 * A[:, 1 + i].mean():+.1f}٪" for i, x in enumerate(AIMS)) + " · " + " ".join(f"{x}:{100 * A[y == x, 2].mean():+.0f}٪" for x in np.unique(y)))


tell("كلُّ سهمٍ وكلُّ لحظة", lambda pr, w, s: pr > -9)
tell("دون أمسه 0.3–4٪", lambda pr, w, s: (pr < -.003) & (pr > -.04))
tell("دون أمسه وعاد فوق متوسّط يومه", lambda pr, w, s: (pr < -.003) & (pr > -.04) & (w > 0))
tell("دون أمسه وتحت متوسّط يومه", lambda pr, w, s: (pr < -.003) & (pr > -.04) & (w < 0))
tell("فوق أمسه 1٪ وفوق متوسّط يومه", lambda pr, w, s: (pr > .01) & (w > 0))
tell("نزل أكثرَ من حركةٍ ونصف", lambda pr, w, s: pr < -1.5 * s)

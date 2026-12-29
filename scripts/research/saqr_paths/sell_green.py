"""‏H261 — سؤالُ المالك 2026-12-29 «كان رابح واخضر لماذا لم يبيع»: عقدا ليلة الإشارة يُباعان في يومهما متى بلغ ربحُهما قدراً، بدل انتظار الحسم.

    BARS=<مجلّد شموع IBKR> PYTHONPATH=<duckdb> python sell_green.py <مجلّد المصفوفات> <0|1 العهد>

الدخولُ بعرض SPY الحقيقيّ (‏Philipp D. Dubach، Historic Options Dataset، رخصة MIT، عبر github.com/anahatsingh-ui/options-dataset-hist)، وحركةُ الغد بشموع خمس دقائق،
وثمنُ البيع محسوبٌ بتقلّب العقد نفسِه وما بقي من تباين اليوم (‏cut_loss.py)، ينقصه نصفُ فرق السعر وعمولةٌ ثانية. وما بيع قبل الإغلاق يُشترى بثمنه في ليلته نفسِها.
"""
import math
import sys

era = int(sys.argv[2])
sys.argv = ["x", sys.argv[1]]
import numpy as np  # noqa: E402

import cut_loss as C  # noqa: E402

B, L, R, SS, n, DD, N = C.B, C.L, C.R, C.SS, C.n, C.DD, C.N
HALF = .02                                                       # نصفُ فرق العقدين على XSP: 1.7 إلى 2.1 سنت (‏12/28) و2.3 إلى 3.7 (‏12/24)


def paths(z):
    """لكلّ ليلةٍ وعرض: صافي ما يُقبض لو بيع العقدان بعد كلّ شمعة (بعد العمولة الثانية)."""
    out = {}
    for i in np.where(N)[0]:
        if i + 1 >= n or int(DD[i]) not in C.BAR or int(DD[i + 1]) not in C.BAR:
            continue
        s0, b = C.BAR[int(DD[i])][-1, 3], C.BAR[int(DD[i + 1])]
        left = C.LEFT if len(b) == 78 else np.interp(np.linspace(0, 1, len(b)), np.linspace(0, 1, 78), C.LEFT)
        hi = math.exp(z * L.sg[i])
        for w in B.W:
            out[i, w] = np.array([100 * (w * C.pair(b[j, 3] / s0, hi, hi - w / 733, max(L.sg[i] * math.sqrt(max(left[j], 0)), 1e-6)) - HALF) - SS.FEE for j in range(len(b) - 3)])
    return out


def early(z, P, g):
    """يُباع عند أوّل شمعةٍ يبلغ فيها الصافي ‏g من أقصى ربحه."""
    c, pay = B.LEG[z]
    out, sold = {w: pay[w].copy() for w in B.W}, {w: np.zeros(n, bool) for w in B.W}
    for (i, w), v in P.items():
        ck = c[w][i]
        if not np.isfinite(ck + pay[w][i]):
            continue
        h = np.flatnonzero(v - ck - SS.FEE >= max(g * (100 * w - ck - SS.FEE), .01))
        if len(h):
            out[w][i], sold[w][i] = v[h[0]], True
    return c, out, sold


def life(z, f, leg, ix):
    c, v, sold = leg
    cash, back, now, g, p = 250., 0., False, [], [250.]
    for i in ix:
        all_ = cash + back
        free, cash, back = all_ if now else cash, all_, 0.
        now = False
        if N[i]:
            for w in B.W:
                ck, vk, e = c[w][i], v[w][i], B.EST[z][w][i]
                if not np.isfinite(ck + vk + e):
                    continue
                cap = min(w - .01, round(e + SS.REACH * w, 2))
                q = min(int(f * all_ / (100 * (e + .02 * w) + SS.FEE) + 1e-9), int(free / (100 * cap + SS.FEE) + 1e-9), 6)
                if not q and w == 1 and free >= 100 * cap + SS.FEE:
                    q = 1
                if q:
                    if ck <= 100 * cap + 1e-6:
                        cash -= q * (ck + SS.FEE)
                        back, now = q * vk, bool(sold[w][i])
                        g.append(q * (vk - ck - SS.FEE))
                    break
        p.append(cash + back)
    return p, g


last = np.where(np.isfinite(L.sg))[0][-1] - 2
lab, lo, hi = (("11/2016 ⇐ 10/2022", C.keys[0], R.CUT), ("11/2022 ⇐ 12/2025", R.CUT, 99999))[era]
S = np.where((DD >= lo) & (DD < hi) & (np.arange(n) < last))[0]
rng = np.random.default_rng(7)
IX = (rng.choice(S[:-21], size=(500, 3))[:, :, None] + np.arange(21)).reshape(500, 63)
for z in (-.5, -.75):
    P = paths(z)
    for g in (None, 0., .25, .5, .75, .9):
        leg = (*B.LEG[z], {w: np.zeros(n, bool) for w in B.W}) if g is None else early(z, P, g)
        for w in (1, 3):
            I = [i for i in S if (i, w) in P and np.isfinite(leg[0][w][i] + leg[1][w][i])]
            x = np.array([leg[1][w][i] - leg[0][w][i] - SS.FEE for i in I])
            s = np.array([leg[2][w][i] for i in I])
            full = np.array([B.LEG[z][1][w][i] >= 100 * w - 1 for i in I])
            if w == 1:
                A = [life(z, .85, leg, ix) for ix in IX]
                Q = np.array([a[0] for a in A])
                grow = f"الأسبوع {100 * ((np.median(Q[:, 63]) / 250) ** (5 / 63) - 1):+.1f}٪ · دون النصف {100 * (Q.min(1) < 125).mean():.0f}٪"
            print(f"{lab} · {z} · عرض {w} · {'حتى الإغلاق' if g is None else f'يُباع عند {g:.0%}'}: {len(x)} ليلة · بيع {s.sum()} (منها كان سيدفع كاملاً {(s & full).sum()}) · نجح {100 * (x > 0).mean():.0f}٪ · الأمر {x.mean():+.1f}$ · {grow}", flush=True)

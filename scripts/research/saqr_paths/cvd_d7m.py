"""طريقةُ المالك (2026-12-24): «مؤشر cvd d7m لو كان اخضر يقدم الكول على البوت او العكس والاهداف على البيفوت او مستويات الفيبو التلقائية… مع الدخول الكثير لصفقات».

البوصلةُ بنصّ مؤشّره في التطبيق (‏frontend/src/lib/indicators.ts · ‏cvdD7M): دلتا الشمعة من فتائلها وجسمها، تراكميّةٌ بهايكن آشي، ومتوسّطُها الأسّيُّ 200. والفيبو بنصّ ‏autoFib
(زجزاجُ ATR(10) × 3 وعمقُ 7 على فريم 30 دقيقة). الدخولُ من 10:10 إلى 15:00 كلّما اخضرّت (كول) أو احمرّت (بوت) الإشارة، بافتتاح الشمعة التالية، والخروجُ بالهدف أو بانقلاب اللون أو 15:55، ثمّ يُعاد الدخول.
والعقدُ لأجل الغد خارجَ السعر 0.5٪ (نحو 110$ على SPY)، بسعرٍ محسوبٍ من مؤشّر الخوف، وفرقُ 1٪ في كلّ جهة، وعمولةُ 2.29$ لكلّ أمر.
    BARS=<مجلّد الشموع> python cvd_d7m.py SPY        (وعلى الخادم: مهمّة ibkr_measure)
"""
import os
import sys

NAMES = [x for x in sys.argv[1:] if not x.startswith("-")] or ["SPY-old", "QQQ-old", "SPY", "QQQ"]
import numpy as np                              # noqa: E402

import both_old as O                            # noqa: E402

LV = [0, .5, .618, -.5, 1.5, 1, -1, -.618, 1.618, -.1, 1.1, 2, 2.1, -1.1]
FEE, OTM = 4.58, .005


def ema(x, n):
    a, y = 2 / (n + 1), np.empty(len(x))
    y[0] = x[0]
    for i in range(1, len(x)):
        y[i] = y[i - 1] + a * (x[i] - y[i - 1])
    return y


def ha_open(o, hc):
    ho = np.empty(len(hc))
    ho[0] = (o[0] + hc[0]) / 2
    for i in range(1, len(hc)):
        ho[i] = (ho[i - 1] + hc[i - 1]) / 2
    return ho


def bars(A, m):
    """شموعُ m من شموع الخمس دقائق، وآخرُ شمعةٍ مكتملةٍ منها عند كلّ خمس دقائق."""
    n = len(A)
    g = 78 // m
    B = A[:, :g * m].reshape(n, g, m, 5)
    X = np.stack([B[:, :, 0, 0], B[:, :, :, 1].max(2), B[:, :, :, 2].min(2), B[:, :, -1, 3], B[:, :, :, 4].sum(2)], 2).reshape(n * g, 5)
    last = np.arange(n)[:, None] * g + (np.arange(78)[None] + 1) // m - 1
    return X, np.maximum(last, 0)


def cvd(X, reset=0):
    o, h, l, c, v = X.T
    tw, bw, body = h - np.maximum(o, c), np.minimum(o, c) - l, np.abs(c - o)
    with np.errstate(all="ignore"):
        r = .5 * (tw + bw + 2 * body) / (tw + bw + body)
    r = np.where(np.isfinite(r) & (r != 0), r, .5)
    d = np.where(c >= o, v * r, -v * r)
    if reset:
        return np.cumsum(d.reshape(-1, reset), 1).ravel()
    return np.cumsum(d)


def color(X):
    cum = cvd(X)
    op = np.r_[cum[0], cum[:-1]]
    hc = (op + cum) / 2
    return np.sign(hc - ha_open(op, hc)), np.sign(hc - ema(hc, 200))


def candles(X):
    hc = X[:, :4].mean(1)
    return np.sign(hc - ha_open(X[:, 0], hc))


def fibs(X, mult=3, depth=7):
    """خطوطُ الفيبو التلقائيّ عند إغلاق كلّ شمعة، بما ظهر من المحاور حتى حينها."""
    n, L = len(X), depth // 2
    h, l, c = X[:, 1], X[:, 2], X[:, 3]
    tr = np.r_[h[0] - l[0], np.maximum(h[1:] - l[1:], np.maximum(abs(h[1:] - c[:-1]), abs(l[1:] - c[:-1])))]
    a = np.empty(n)
    a[:10] = tr[:10].mean()
    for i in range(10, n):
        a[i] = (a[i - 1] * 9 + tr[i]) / 10
    F, p = np.full((n, len(LV)), np.nan), []
    lv = np.array(LV)
    for t in range(2 * L, n):
        dev = a[t] / c[t] * 100 * mult
        for hi in (True, False):
            s = h if hi else -l
            q = s[t - L]
            if s[t - L + 1:t + 1].max() > q or s[t - 2 * L:t - L].max() >= q:
                continue
            q = abs(q)
            if not p:
                p.append((q, hi))
            elif p[-1][1] == hi:
                if (q > p[-1][0]) if hi else (q < p[-1][0]):
                    p[-1] = (q, hi)
            else:
                d = 100 * (q - p[-1][0]) / p[-1][0]
                if (not p[-1][1] and d >= dev) or (p[-1][1] and d <= -dev):
                    p.append((q, hi))
        if len(p) > 1:
            F[t] = p[-1][0] + (p[-2][0] - p[-1][0]) * lv
    return F


def main(name):
    V = O.vix()
    keys = sorted(V)
    ds, A = O.load(name)
    n, C, Op, Hi, Lo = len(ds), A[:, :, 3], A[:, :, 0], A[:, :, 1], A[:, :, 2]
    pv, j = np.full(n, np.nan), 0
    for i, d in enumerate(ds):
        while j < len(keys) and keys[j] < d:
            j += 1
        pv[i] = V[keys[j - 1]] if j else np.nan
    pc = np.r_[np.nan, C[:-1, 77]]
    ph, pl = np.r_[np.nan, Hi.max(1)[:-1]], np.r_[np.nan, Lo.min(1)[:-1]]
    pp = (ph + pl + pc) / 3
    PIV = np.stack([pp, 2 * pp - pl, 2 * pp - ph, pp + ph - pl, pp - ph + pl, ph + 2 * (pp - pl), pl - 2 * (ph - pp)], 1)
    col, comp, can = {}, {}, {}
    for m in (1, 3, 6):
        X, last = bars(A, m)
        a, b = color(X)
        col[m], comp[m], can[m] = a[last], b[last], candles(X)[last]
        if m == 6:
            FB = fibs(X)[last]
    day = np.cumsum(cvd(A.reshape(-1, 5), 0).reshape(n, 78)[:, :1] * 0, 1) + cvd(A.reshape(-1, 5), 78).reshape(n, 78)
    vw = np.cumsum(A[:, :, 1:4].mean(2) * A[:, :, 4], 1) / np.maximum(np.cumsum(A[:, :, 4], 1), 1)
    both = lambda *x: np.where(np.all([np.sign(y) == np.sign(x[0]) for y in x], 0), np.sign(x[0]), 0)      # noqa: E731
    S = {"لونُ CVD على 15 دقيقة": col[3], "لونُ CVD على 30 دقيقة": col[6], "بوصلةُ CVD ومتوسّط 200 (5د)": comp[1], "CVD اليوم من 9:30": np.sign(day),
         "البوصلةُ واللونُ 15د": both(comp[1], col[3]), "البوصلةُ واللونان 15 و30د": both(comp[1], col[3], col[6]),
         "ومعها هايكن آشي السعر": both(comp[1], col[3], col[6], can[3], can[6]), "ومعها المحورُ وVWAP": both(comp[1], col[3], col[6], can[3], C - PIV[:, :1], C - vw)}
    sd = pv[:, None] * np.exp(-O.BETA * np.log(C / pc[:, None])) / 100 / 252 ** .5 * .86
    px, yr = O.PX.get(name[:3], 735.0), np.array([d.year for d in ds])
    mid = yr[n // 2]

    def price(x, K, s, k, call):
        return O.opt(x, K, np.maximum(s * np.sqrt(1 + .7 * (77 - k) / 78), 1e-5), call)
    print(f"══ {name} · {ds[60]} ← {ds[-1]}")
    for nm, sg in S.items():
        T = []
        for i in range(60, n):
            row, k = sg[i], 7
            while k < 66:
                s = row[k]
                if s == 0 or (k > 7 and row[k - 1] == s and not (T and T[-1][0] == i and T[-1][5])):
                    k += 1
                    continue
                e = k + 1                                                       # الشراءُ بافتتاح التالية
                f = np.where(row[e:76] != s)[0]
                x = e + f[0] if len(f) else 75
                T.append((i, k, e, x, s, False))
                k = max(x, e)
        i, k, e, x, s = (np.array(z) for z in list(zip(*T))[:5])
        i, k, e, x = i.astype(int), k.astype(int), e.astype(int), x.astype(int)
        P0 = Op[i, e]
        g, call = px / P0, s > 0
        K = np.round(px * (1 + OTM * s))
        buy = np.where(call, price(px, K, sd[i, k], e, True), price(px, K, sd[i, k], e, False)) * 1.01 + .005
        for tn, lines in (("بلا هدف", None), ("هدفُ البيفوت", PIV[i]), ("هدفُ الفيبو", FB[i, k])):
            xt, ex = np.full(len(i), np.nan), np.minimum(x + 1, 77)
            out = np.where(x < 75, Op[i, ex], C[i, 76])
            xk = np.where(x < 75, ex, 76)
            if lines is not None:
                z = np.where(s[:, None] > 0, lines, -lines)
                q = np.where(s > 0, P0, -P0)[:, None]
                xt = np.where(z > q * (1 + np.sign(q) * .001), z, np.inf).min(1)   # أقربُ مستوىً يبعد عُشرَ نقطةٍ فأكثر
                for a in range(len(i)):
                    w = Hi[i[a], e[a]:xk[a]] if s[a] > 0 else -Lo[i[a], e[a]:xk[a]]
                    t = np.where(w >= xt[a])[0]
                    if len(t):
                        out[a], xk[a] = abs(xt[a]), e[a] + t[0]
            r = s * (out / P0 - 1)
            sx = sd[i, xk]
            val = np.where(call, price(g * out, K, sx, xk, True), price(g * out, K, sx, xk, False)) * .99 - .005
            pl = 100 * (val - buy) - FEE
            D = np.zeros(n)
            np.add.at(D, i, pl)
            dd = D[np.unique(i)]
            u = np.zeros(n)
            np.add.at(u, i, r)
            uu = u[np.unique(i)]
            y = yr[np.unique(i)]
            print(f"  {nm} · {tn}: {len(i) / len(dd):.1f}/يوم · السهمُ لليوم {100 * uu.mean():+.3f}٪ (t {uu.mean() / uu.std() * len(uu) ** .5:+.1f}) نصفان {100 * uu[y < mid].mean():+.3f} {100 * uu[y >= mid].mean():+.3f} · صفقاتٌ رابحة {100 * (pl > 0).mean():.0f}٪ · أيّامٌ رابحة {100 * (dd > 0).mean():.0f}٪ · "
                  f"الربحُ÷الخسارة {dd[dd > 0].sum() / -dd[dd < 0].sum():.2f} · للصفقة {pl.mean():+.1f}$ من {100 * np.median(buy):.0f}$ · قبل العمولة {pl.mean() + FEE:+.1f}$")


if __name__ == "__main__":
    for nm in NAMES:
        if os.path.exists(os.path.join(O.BARS, nm + ".csv.gz")):
            main(nm)

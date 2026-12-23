"""‏D1128 — حكمُ الأسعار الحقيقيّة على فكرةِ عقدٍ: يُشترى بسعر العرض ويُباع بسعر الطلب بعد العمولة، على أرشيف العقود (‏contracts.py).

    python real_prices.py cheap            العقدُ الرخيص (30 إلى 210$) على كلّ شركةٍ وصندوق: كولٌ وبوت، بعد جلسةٍ وثلاثٍ وخمس، وبهدف ‎+30٪ ووقف ‎−40٪
    python real_prices.py dip SPY,DIA      كولُ الأسبوعين والشهرين على الصندوق في كلّ يوم، وبعد هبوطه في الصعود

المصدرُ يعرض عقوداً مختلفةً من يومٍ إلى يوم؛ فما لم يظهر سعرُ تنفيذه لاحقاً يُسعَّر من عروض ذلك اليوم نفسِه على الأجل نفسِه (بين أقرب سعرَي
تنفيذ)، وتبقى نسبةُ سعر الطلب إلى الوسيط كما كانت عند جاريه. والحكمُ على كلّ عهدٍ وحدَه، وعلى متوسّط اليوم لا العقد.
"""
import concurrent.futures as cf
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import contracts as K  # noqa: E402

np.seterr(all="ignore")
ERAS = (("2019-01-01", "2021-07-01"), ("2021-07-01", "2024-01-01"), ("2024-01-01", "2099-01-01"))
FEE = 1.3                                                            # عمولةُ الشراء والبيع معاً للعقد بالدولار


def ncdf(x):
    a = np.abs(x)
    t = 1 / (1 + .2316419 * a)
    p = .3989422804 * np.exp(-a * a / 2) * t * (.319381530 + t * (-.356563782 + t * (1.781477937 + t * (-1.821255978 + t * 1.330274429))))
    return np.where(x >= 0, 1 - p, p)


def bs(F, k, s, call):                                               # ‏s: التقلّبُ × جذرُ المدّة
    s = np.maximum(s, 1e-6)
    d = np.log(F / k) / s + s / 2
    x = F * ncdf(d) - k * ncdf(d - s)
    return np.where(call, x, x - F + k)


def implied(p, F, k, call):
    lo, hi = np.full(p.shape, 1e-4), np.full(p.shape, 4.)
    for _ in range(26):
        m = (lo + hi) / 2
        u = bs(F, k, m, call) > p
        hi, lo = np.where(u, m, hi), np.where(u, lo, m)
    return (lo + hi) / 2


def _between(key, val, s0, s1, g, k):                                # بين الجارين داخل المجموعة، وثابتٌ عند الأطراف
    q = g * 1e6 + k
    p, a, b = np.searchsorted(key, q), s0[g], s1[g]
    r = np.minimum(np.clip(p, a, np.maximum(b - 1, a)), len(key) - 1)
    lf = np.minimum(np.clip(p - 1, a, np.maximum(b - 1, a)), len(key) - 1)
    w = np.where(key[r] > key[lf], np.clip((q - key[lf]) / np.where(key[r] > key[lf], key[r] - key[lf], 1), 0, 1), 0)
    return np.where(b > a, val[lf] * (1 - w) + val[r] * w, np.nan)


class Surface:
    """عروضُ شركةٍ واحدةٍ في كلّ أيّامها: ‏day أيّامُ الأرشيف مرتَّبة، و‏d رقمُ اليوم فيها."""

    def __init__(o, day, d, e, k, c, b, a):
        o.day = day
        o.gk, gi = np.unique(d.astype(np.int64) * 1000000 + e.astype(np.int64), return_inverse=True)
        o.gd, o.ge, o.n = o.gk // 1000000, o.gk % 1000000, len(o.gk)
        rk, ri = np.unique(gi * 1e6 + k, return_inverse=True)
        o.rk, o.g = rk, np.floor(rk / 1e6 + 1e-9).astype(np.int64)
        o.k = rk - o.g * 1e6
        o.b, o.a = np.full((2, len(rk)), np.nan), np.full((2, len(rk)), np.nan)      # الصفُّ صفر للبوت وواحدٌ للكول
        o.b[c.astype(int), ri], o.a[c.astype(int), ri] = b, a
        o.m = (o.b + o.a) / 2
        df = o.m[1] - o.m[0]
        ok = np.where(~np.isnan(df))[0]
        w = (o.a - o.b).sum(0)
        od = ok[np.lexsort((np.abs(df[ok]) + w[ok], o.g[ok]))]
        g = o.g[od]
        st = np.r_[0, np.where(np.diff(g))[0] + 1] if len(g) else np.zeros(0, int)
        near = np.arange(len(g)) - np.repeat(st, np.diff(np.r_[st, len(g)])) < 3
        o.F = np.bincount(g[near], (o.k + df)[od][near], o.n) / np.bincount(g[near], minlength=o.n)
        o.T = np.maximum((o.ge - day[o.gd]) / 365, .5 / 365)
        call = o.k >= o.F[o.g]
        m, bd = np.where(call, o.m[1], o.m[0]), np.where(call, o.b[1], o.b[0])
        i = np.where((m > .02) & (bd > 0) & ~np.isnan(o.F[o.g]))[0]
        s = implied(m[i], o.F[o.g][i], o.k[i], call[i]) / np.sqrt(o.T[o.g[i]])
        z = (s > .03) & (s < 3.9)
        i, o.sv = i[z], s[z]
        o.sk = o.rk[i]
        o.s0, o.s1 = (np.searchsorted(o.g[i], np.arange(o.n), side=x) for x in ("left", "right"))
        o.ratio = []
        for c_ in (0, 1):
            j = np.where((o.m[c_] > .02) & ~np.isnan(o.b[c_]))[0]
            o.ratio.append((o.rk[j], np.clip(o.b[c_][j] / o.m[c_][j], 0, 1), np.searchsorted(o.g[j], np.arange(o.n)), np.searchsorted(o.g[j], np.arange(o.n), side="right")))

    def vol(o, g, k):
        return _between(o.sk, o.sv, o.s0, o.s1, g, k)

    def delta(o):
        s = o.vol(o.g, o.k) * np.sqrt(o.T[o.g])
        return ncdf(np.log(o.F[o.g] / o.k) / s + s / 2)

    def bid(o, d, e, k, call):
        """سعرُ الطلب لعقودٍ (‏e وk وcall) في أيّامٍ (‏d): المقروءُ إن وُجد، وإلا فمن عروض اليوم نفسِه."""
        q = d.astype(np.int64) * 1000000 + e.astype(np.int64)
        p = np.searchsorted(o.gk, q)
        p1 = np.minimum(p, o.n - 1)
        same = o.gk[p1] == q
        L, R = np.where(same, p1, p - 1), np.where(same, p1, p)
        okl, okr = (L >= 0) & (o.gd[np.clip(L, 0, o.n - 1)] == d), (R < o.n) & (o.gd[np.clip(R, 0, o.n - 1)] == d)
        L, R = np.where(okl, L, R), np.where(okr, R, L)
        L, R = np.clip(L, 0, o.n - 1), np.clip(R, 0, o.n - 1)
        T = np.maximum((e - o.day[d]) / 365, .2 / 365)
        w = np.clip(np.where(R > L, (T - o.T[L]) / np.where(R > L, o.T[R] - o.T[L], 1), 0), 0, 1)
        F = o.F[L] * (1 - w) + o.F[R] * w
        x = np.log(k / F) / np.sqrt(T)
        vl = o.vol(L, np.where(same, k, o.F[L] * np.exp(x * np.sqrt(o.T[L]))))
        vr = o.vol(R, np.where(same, k, o.F[R] * np.exp(x * np.sqrt(o.T[R]))))
        v = np.where(R > L, np.sqrt(np.maximum((vl ** 2 * o.T[L] * (1 - w) + vr ** 2 * o.T[R] * w) / np.maximum(T, 1e-9), 1e-6)), vl)
        mid = bs(F, k, v * np.sqrt(T), call)
        near = np.where(w < .5, L, R)
        r = np.where(call, _between(*o.ratio[1], near, k), _between(*o.ratio[0], near, k))
        out = np.minimum(mid * r, mid - .01)
        j = np.minimum(np.searchsorted(o.rk, L * 1e6 + k), len(o.rk) - 1)
        rb = np.where(call, o.b[1][j], o.b[0][j])
        out = np.where(same & (np.abs(o.rk[j] - (L * 1e6 + k)) < 1e-3) & ~np.isnan(rb), rb, out)
        return np.where(okl | okr, np.maximum(out, 0), np.nan)


def days():
    return np.unique(np.concatenate([np.unique(K.load(["SPY", "AAPL", "MSFT"], f"{y}-01-01", f"{y}-12-31")["d"]) for y in range(2019, int(K.today()[:4]) + 1)])).astype(float)


def buy(S, lo, hi, want, targets, side, cap=(0, 1e9), spread=.10):
    """عقدٌ لكلّ يومٍ وهدفِ بُعد: الأجلُ الأقرب إلى ‏want بين ‏lo وhi، والدلتا الأقرب إلى الهدف — ⇐ d·e·k·b·a."""
    dte = S.ge - S.day[S.gd]
    ok = (dte >= lo) & (dte <= hi)
    od = np.lexsort((np.where(ok, np.abs(dte - want), 1e9), S.gd))
    _, ix = np.unique(S.gd[od], return_index=True)
    best = np.zeros(S.n, bool)
    best[od[ix]] = True
    best &= ok
    dl = S.delta()
    dl = dl if side else 1 - dl
    b, a = S.b[int(side)], S.a[int(side)]
    out = []
    for t in targets:
        z = np.where(best[S.g] & (np.abs(dl - t) < .1) & (b > 0) & (a >= cap[0]) & (a <= cap[1]) & (a - b <= spread * (a + b) / 2))[0]
        z = z[np.lexsort((np.abs(dl[z] - t), S.g[z]))]
        _, i = np.unique(S.g[z], return_index=True)
        z = z[i]
        out.append(np.c_[S.gd[S.g[z]], S.ge[S.g[z]], S.k[z], b[z], a[z], np.full(len(z), t)])
    return np.concatenate(out)


def follow(S, x, side, n):
    """سعرُ الطلب للعقود نفسِها في اللقطات ‏n التالية (وبعد انتهائها قيمتُها الأخيرة)."""
    d, e = x[:, 0].astype(int), x[:, 1]
    last = np.searchsorted(S.day, e, side="right") - 1
    B = np.full((len(x), n), np.nan)
    for h in range(1, n + 1):
        v = d + h < len(S.day)
        B[v, h - 1] = S.bid(np.minimum(d + h, last)[v], e[v], x[v, 2], np.full(v.sum(), bool(side)))
    return B


def by_day(r, d, n=1):                                               # متوسّطُ اليوم ثمّ ثباتُه (‏t) بتداخل ‏n لقطات
    z = ~np.isnan(r)
    u, i = np.unique(d[z], return_inverse=True)
    if len(u) < 8:
        return np.nan, np.nan
    m = np.bincount(i, r[z]) / np.bincount(i)
    return np.mean(r[z]), m.mean() / m.std() * np.sqrt(len(m) / n)


def surfaces(names, day, workers=None):
    """سطحُ كلّ اسمٍ من قراءةٍ واحدةٍ للأرشيف."""
    q = K.load(names, workers=workers)
    od = np.argsort(q["s"], kind="stable")
    at = np.searchsorted(q["s"][od], np.arange(len(q["syms"]) + 1))
    for i, s in enumerate(q["syms"]):
        j = od[at[i]:at[i + 1]]
        if len(j) >= 2000:
            yield s, Surface(day, np.searchsorted(day, q["d"][j]), q["e"][j].astype(float), np.round(q["k"][j], 2), q["c"][j], q["b"][j], q["a"][j])


def _cheap(a):
    names, day = a
    out = [np.zeros((0, 12))]
    for _, S in surfaces(names, day, 1):
        for side in (1, 0) if len(S.sk) > 300 else ():
            x = buy(S, 5, 45, 21, (.2, .35, .5), side, (.3, 2.1))
            if len(x):
                out.append(np.c_[x, np.full(len(x), side), follow(S, x, side, 5)])
    return np.concatenate(out)


def era(day, d, lo, hi):
    return (day[d] >= K.num(lo)) & (day[d] < K.num(hi))


def cheap():
    day = days()
    with open(os.path.join(K.DIR, K.files()[-1]), "rb") as g:
        names = K.head(g.read())[0]["syms"]
    with cf.ProcessPoolExecutor(min(4, os.cpu_count() or 1)) as ex:
        x = np.concatenate(list(ex.map(_cheap, [(names[i::12], day) for i in range(12)])))
    d, a, side = x[:, 0].astype(int), x[:, 4], x[:, 6]
    r = x[:, 7:] / a[:, None] - 1 - FEE / 100 / a[:, None]
    hit = (r >= .3) | (r <= -.4)
    rule = r[np.arange(len(r)), np.where(hit.any(1), hit.argmax(1), 4)]
    print(f"العقود {len(x):,} على {len(names)} اسماً")
    for c, nm in ((1, "كول"), (0, "بوت")):
        for lo, hi in ERAS:
            z = (side == c) & era(day, d, lo, hi)
            u = [f"{t} {np.nanmean(v[z] > 0) * 100:.0f}% {m * 100:+.1f}% (t {s:+.1f})" for t, v, n in (("بعد لقطة", r[:, 0], 1), ("ثلاث", r[:, 2], 3), ("خمس", r[:, 4], 5), ("هدف 30 ووقف 40", rule, 5)) for m, s in (by_day(v[z], d[z], n),)]
            print(nm, lo[:7], f"{z.sum():,}:", " · ".join(u))


def dip(names):
    day = days()
    for s, S in surfaces(names, day):
        px = np.full(len(day), np.nan)
        dt = S.ge - day[S.gd]
        for g in np.lexsort((np.abs(dt - 30), S.gd))[::-1]:
            px[S.gd[g]] = S.F[g]
        ma = [np.array([np.nanmean(px[(day > day[i] - n) & (day <= day[i])]) for i in range(len(day))]) for n in (290, 28)]
        state = {"كلَّ يوم": np.ones(len(day), bool), "هبوطٌ في صعود": (px > ma[0]) & (px < ma[1])}
        for lo, hi, want, n, nm in ((8, 24, 14, 4, "أسبوعان"), (36, 75, 56, 20, "شهران")):
            x = buy(S, lo, hi, want, (.5, .65, .8), 1, spread=.06)
            B = follow(S, x, 1, n)
            r = B / x[:, 4:5] - 1 - FEE / 100 / x[:, 4:5]
            d = x[:, 0].astype(int)
            for t in (.5, .65, .8):
                for lab, z0 in state.items():
                    u = []
                    for a, b in ERAS:
                        z = (x[:, 5] == t) & z0[d] & era(day, d, a, b)
                        if z.sum() < 12:
                            u.append("قليل")
                            continue
                        c = []
                        for tp in (.1, .2, .3):
                            hit = r[z] >= tp
                            v = np.where(hit.any(1), tp, r[z][:, -1])
                            c.append(f"+{tp * 100:.0f}: {np.nanmean(v > 0) * 100:.0f}% {np.nanmean(v) * 100:+.1f}%")
                        u.append(f"{z.sum()} (ثمنه {np.median(x[z, 4]) * 100:.0f}$) " + " · ".join(c))
                    print(s, nm, f"δ{t}", lab, "‖", " ‖ ".join(u))


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "cheap"
    if mode == "cheap":
        cheap()
    elif mode == "dip":
        dip((sys.argv[2] if len(sys.argv) > 2 else "SPY,DIA").split(","))

"""‏H215 — قطعُ الخسارة نهاراً: عقدا ليلة الإشارة يُباعان متى نزل المؤشّرُ إلى حدٍّ قبل الإغلاق، بدل انتظار الحسم وخسارة الثمن كلِّه.

    BARS=<مجلّد شموع IBKR> PYTHONPATH=<duckdb> python cut_loss.py <مجلّد المصفوفات>

الدخولُ بعرض SPY الحقيقيّ (‏Philipp D. Dubach، Historic Options Dataset، رخصة MIT، عبر github.com/anahatsingh-ui/options-dataset-hist)، وحركةُ الغد بشموع خمس دقائق، وثمنُ البيع محسوبٌ
بتقلّب العقد نفسِه ليلتَه مضروباً في ‏RISE لأنّ التقلّب يرتفع مع الهبوط، ينقصه فرقُ السعر والعمولة. والنموُّ من مساراتٍ مركَّبةٍ بالقرعة من مقاطع التاريخ، فلا يتعلّق بترتيبٍ واحد."""
import gzip
import math
import os
import sys

sys.path.insert(0, ".")
sys.argv = ["x", sys.argv[1]]
import numpy as np  # noqa: E402

import big_rule as B  # noqa: E402

L, R, SS = B.L, B.R, B.SS
n, DD, N = R.n, R.DD, L.night
RISE, SLIP = 1.25, (.03, .03)
a = np.genfromtxt(gzip.open(os.path.join(os.environ["BARS"], "SPY.csv.gz"), "rt"), delimiter=",", skip_header=1, usecols=(0, 1, 3, 4))
ny = a[:, 0] - 5 * 3600                                                               # يكفي لليوم؛ وترتيبُ الشموع يكفي لِما بقي منه
day = (ny // 86400).astype(int)
cut = np.flatnonzero(np.diff(day)) + 1
BAR = {int(day[s]): a[s:e] for s, e in zip(np.r_[0, cut], np.r_[cut, len(a)]) if e - s > 30}
keys = sorted(BAR)
full = [BAR[k] for k in keys if len(BAR[k]) == 78]
rr = np.array([np.diff(np.log(b[:, 3])) for b in full]) ** 2
gap = np.mean([math.log(BAR[q][0, 1] / BAR[p][-1, 3]) ** 2 for p, q in zip(keys, keys[1:])])
v = np.r_[np.mean([math.log(b[0, 3] / b[0, 1]) ** 2 for b in full]), rr.mean(0)]
LEFT = 1 - (gap + np.cumsum(v)) / (gap + v.sum())                                       # ما بقي من تباين الليلة واليوم بعد كلّ شمعة


def cdf(x):
    return .5 * (1 + math.erf(x / math.sqrt(2)))


def worth(s, k, sd):
    """احتمالُ أن يغلق فوق الحدّ — ثمنُ عقدٍ يدفع دولاراً."""
    return cdf((math.log(s / k) - sd * sd / 2) / sd) if sd > 1e-6 else float(s >= k)


def pair(s, hi, lo, sd):
    x = np.linspace(lo, hi, 7)
    return float(np.mean([worth(s, k, sd) for k in x]))


def stopped(z, m):
    """ناتجُ عقدَي كلّ ليلة بمقياس الكلفة نفسِه إن بيعا عند نزول المؤشّر إلى ‏m من عرض العقدين تحت الحدّ الأعلى (سالبٌ = فوقه)."""
    c, pay = B.LEG[z]
    out, hits = {w: pay[w].copy() for w in B.W}, {w: {} for w in B.W}
    for i in np.where(N)[0]:
        if i + 1 >= n or int(DD[i]) not in BAR or int(DD[i + 1]) not in BAR:
            continue
        s0, b = BAR[int(DD[i])][-1, 3], BAR[int(DD[i + 1])]
        left = LEFT if len(b) == 78 else np.interp(np.linspace(0, 1, len(b)), np.linspace(0, 1, 78), LEFT)
        for w in B.W:
            hi = math.exp(z * L.sg[i])
            lo = hi - w / 733
            lv = hi - m * w / 733
            h = np.flatnonzero(b[:-2, 3] / s0 <= lv)
            if len(h) and np.isfinite(pay[w][i]):
                j = h[0]
                val = pair(b[j, 3] / s0, hi, lo, max(L.sg[i] * RISE * math.sqrt(max(left[j], 0)), 1e-6))
                out[w][i] = max(0, 100 * (w * val - SLIP[0] * w - SLIP[1]) - SS.FEE)
                hits[w][i] = pay[w][i]
    return c, out, hits


def life(z, f, leg, ix):
    c, v = leg
    cash, back, g, p = 250., 0., [], [250.]
    for i in ix:
        free, all_ = cash, cash + back
        cash, back = all_, 0.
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
                        back = q * vk
                        g.append(q * (vk - ck - SS.FEE))
                    break
        p.append(cash + back)
    return p, g


if __name__ == "__main__":
    last = np.where(np.isfinite(L.sg))[0][-1] - 2
    lo0 = keys[0]
    print("ما بقي من التباين بعد أوّل شمعةٍ ونصف اليوم:", np.round(LEFT[[0, 38, 70]], 2), "· فجوةُ الليل", round(gap / (gap + v.sum()), 2))
    for lab, lo, hi in (("11/2016 ⇐ 10/2022", lo0, R.CUT), ("11/2022 ⇐ 12/2025", R.CUT, 99999)):
        S = np.where((DD >= lo) & (DD < hi) & (np.arange(n) < last))[0]
        rng = np.random.default_rng(7)
        IX = (rng.choice(S[:-21], size=(1000, 3))[:, :, None] + np.arange(21)).reshape(1000, 63)
        for z in (-.5, -.75):
            for m in (None, 1., .5, 0., -.5, -1.):
                leg = B.LEG[z] if m is None else stopped(z, m)
                A = [life(z, .85, leg[:2], ix) for ix in IX]
                P, t = np.array([x[0] for x in A]), np.concatenate([x[1] for x in A])
                e = P[:, 63]
                x = np.array([leg[1][2][i] - leg[0][2][i] - SS.FEE for i in S if N[i] and np.isfinite(leg[1][2][i] - leg[0][2][i])])
                h = {} if m is None else {i: q for i, q in leg[2][2].items() if lo <= DD[i] < hi}
                print(f"{lab} · {z} · {'بلا قطع' if m is None else f'قطعٌ عند {m:+}'}: قُطع {len(h)} (منها كان سيدفع كاملاً {sum(q >= 199 for q in h.values())}) · ليلةُ عرض نقطتين {x.mean():+.1f}$ (‏t {x.mean() / x.std() * len(x) ** .5:.1f}) أسوأُها {x.min():.0f} · نجح {100 * (t > 0).mean():.0f}٪ · "
                      f"الأسبوع {100 * ((np.median(e) / 250) ** (5 / 63) - 1):+.1f}٪ · المتوسّط {e.mean():.0f}$ · دون النصف {100 * (P.min(1) < 125).mean():.0f}٪", flush=True)

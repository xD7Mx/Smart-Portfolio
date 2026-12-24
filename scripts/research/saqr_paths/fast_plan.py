"""‏D1154 · ‏H159 — الخطّةُ السريعة كما ينفّذها الوسيط: من 250$ إلى 1,000$ في 21 جلسة، بحدود الأمر الفعليّة وعمولةٍ لكلّ عقدَين.

    python fast_plan.py [السعرُ أعلى في التعلّم 1] [وفي الامتحان 0,1,2] [ملفُّ الجدول]

كلَّ ليلةٍ يُباع بوتٌ على XSP ويُشترى الذي تحته بنقطةٍ إلى ثلاث، من واحدٍ إلى ستّة. والخطّةُ جدولٌ: الجلساتُ الباقية × قوّةُ الليلة × المبلغ ⇐ كم يضاعف العقدان، وعرضُهما، وعددُهما.
تتعلّم من 1990–2012 وتُمتحن على 2013–2026 من كلّ يومٍ بداية. وليلةُ العطلة الطويلة (‏D1148) تُترك. السعرُ محسوبٌ لا منفَّذ."""
import contextlib
import io
import json
import os
import sys

XT = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0
XE = [float(a) for a in sys.argv[2].split(",")] if len(sys.argv) > 2 else [0., 1., 2.]
OUT = sys.argv[3] if len(sys.argv) > 3 else None
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = ["x", "300", "250"]
import numpy as np  # noqa: E402

with contextlib.redirect_stdout(io.StringIO()):
    import steady as S
GOAL, N, B0, FEE, STEP = 1000., 21, 250., 2.4, 10
yr, n, P, E, far = S.yr, S.n, S.G.P, S.G.E, S.P.far
M, WIDE, QTY = (1.12, 1.25, 1.5, 2., 3., 4., 6.), (1, 2, 3), (1, 2, 3, 4, 5, 6)
AC = [(m, w, q) for m in range(len(M)) for w in WIDE for q in QTY]
OPEN = np.isfinite(P[:, 5]) & ~far
K = np.arange(704, 700 + P.shape[1])


def table(x):
    """لكلّ مضاعفةٍ وعرض: ثمنُ العقدين وما يدفعانه وهل وُجد حدُّهما."""
    t = {}
    for w in WIDE:
        c = 100 * w - 100 * (P[:, K - 700] - P[:, K - 700 - w]) + (1.2 if w > 1 else .8) + x * w
        pay = 100 * w - 100 * np.clip(K[None, :] - E[:, None], 0, w)
        for m, v in enumerate(M):
            d = np.where(np.isfinite(c), np.abs(c / (100 * w) - 1 / v), 9e9)
            j = d.argmin(1)
            t[m, w] = c[np.arange(n), j], pay[np.arange(n), j], (d.min(1) < .06) & OPEN
    return t


def learn(t):
    grid, tr, rng = np.arange(0, GOAL + 1, STEP), yr < 2013, np.random.default_rng(1)
    top, Z = len(grid) - 1, {}
    for k, on in ((0, S.sig & OPEN), (1, OPEN & ~S.sig)):
        for a, (m, w, q) in enumerate(AC):
            c, pay, ok = t[m, w]
            i = np.where(on & tr & ok)[0]
            i = i if len(i) <= 500 else rng.choice(i, 500, False)
            z = np.clip((grid[:, None] + q * (pay[i] - c[i] - FEE)[None, :]) / STEP, 0, top)
            lo = z.astype(np.int32)
            Z[k, a] = lo, np.minimum(lo + 1, top), (z - lo).astype(np.float32), grid >= q * (np.quantile(c[i], .9) + FEE)
    ps, v, pol = (S.sig & OPEN)[(yr >= 1990) & tr].mean(), (grid >= GOAL * .985).astype(float), {}
    for h in range(1, N + 1):
        vs = []
        for k in (0, 1):
            best, act = v.copy(), np.full(top + 1, -1)
            for a in range(len(AC)):
                lo, hi, f, can = Z[k, a]
                e = np.where(can, (v[lo] * (1 - f) + v[hi] * f).mean(1), -1)
                u = e > best + 1e-6
                best[u], act[u] = e[u], a
            vs.append(best)
            pol[k, h] = act
        v = ps * vs[0] + (1 - ps) * vs[1]
    return pol, v[int(B0 / STEP)]


def test(pol, t, lo, hi):
    A = np.where((yr >= lo) & (yr < hi))[0]
    A = A[A < n - N - 1]
    x, hit, nt = np.full(len(A), B0), np.zeros(len(A), bool), np.zeros(len(A))
    for h in range(N, 0, -1):
        i, g = A + N - h, np.clip((x / STEP).astype(int), 0, int(GOAL / STEP))
        a = np.where(S.sig[i], pol[0, h][g], pol[1, h][g])
        a[hit | ~OPEN[i]] = -1
        y = x.copy()
        for b in np.unique(a[a >= 0]):
            m, w, q = AC[b]
            c, pay, ok = t[m, w]
            u = np.where((a == b) & ok[i])[0]
            u = u[q * (c[i[u]] + FEE) <= x[u]]
            y[u] = x[u] + q * (pay[i[u]] - c[i[u]] - FEE)
            nt[u] += 1
        x = y
        hit |= x >= GOAL * .985
    return f"بلغ 1,000$ {100 * hit.mean():.0f}% · دون 95$ {100 * (x < 95).mean():.0f}% · المتوسّط {x.mean():.0f}$ · صفقات {nt.mean():.0f}"


if __name__ == "__main__":
    pol, p = learn(table(XT))
    print(f"── تعلّمت بسعرٍ أعلى {XT:g} سنت للنقطة · تتوقّع {100 * p:.0f}%")
    for x in XE:
        t = table(x)
        print(f"   سعرٌ أعلى {x:g}: 2013–2019 {test(pol, t, 2013, 2020)} ‖ 2020–2026 {test(pol, t, 2020, 2027)}")
    if OUT:
        json.dump({"goal": GOAL, "start": B0, "days": N, "step": STEP, "times": M, "acts": AC, "strong": [pol[0, h].tolist() for h in range(1, N + 1)], "plain": [pol[1, h].tolist() for h in range(1, N + 1)]}, open(OUT, "w"), separators=(",", ":"))

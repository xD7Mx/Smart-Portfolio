"""‏H159 — «اوجد استراتيجية تجعل 250$ تصير 1000$ اخر الاسبوع او الشهر» (المالك 2026-12-24): أعلى احتمالٍ لبلوغ مبلغٍ في مدّة.

    python goal_run.py [الهدف 1000] [الجلسات 21] [سنتاتٌ فوق السعر المحسوب 0]

عقدا XSP للغد (يُباع بوتٌ ويُشترى الذي تحته بنقطة)، والخطّةُ تختار كلَّ ليلةٍ كم يضاعف العقدان المالَ وكم من النقد يدخل، بحسب المبلغ والجلسات الباقية وهل الليلةُ
ليلةُ قوّة. تتعلّم من 1990–2012 وتُمتحن على 2013–2026 من كلّ يومٍ بداية. السعرُ محسوبٌ لا منفَّذ، والعمولةُ 2.29$ للأمر.

عيبُه (‏D1154): يشتري الليلةَ بما دخل البارحة قبل أن يعود من الوسيط، فنِسبُه أعلى من الحقّ — والمعتمدُ ‏fast_plan.py."""
import contextlib
import io
import os
import sys

GOAL, N, X = (float(sys.argv[i]) if len(sys.argv) > i else d for i, d in ((1, 1000), (2, 21), (3, 0)))
N, B0 = int(N), 250.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = ["x", "300", "250"]
import numpy as np  # noqa: E402

with contextlib.redirect_stdout(io.StringIO()):
    import steady as S
yr, n, P, E = S.yr, S.n, S.G.P, S.G.E
ks = np.arange(701, 700 + P.shape[1])
C = 100 - 100 * (P[:, 1:] - P[:, :-1]) + .8 + X                       # ثمنُ العقدين عند كلّ حدّ
W = 100 - 100 * np.clip(ks[None, :] - E[:, None], 0, 1)               # وما يدفعانه
GOOD = np.isfinite(C) & (C > 4) & (C < 99)
M, F = (1.12, 1.25, 1.5, 2., 3., 4., 6.), (.34, .67, 1.)
AC = [(m, f) for m in range(len(M)) for f in F]


def pick(m):
    d = np.where(GOOD, np.abs(C - 100 / m), 9e9)
    j = d.argmin(1)
    return C[np.arange(n), j], W[np.arange(n), j], d.min(1) < 6


T = [pick(m) for m in M]


def after(x, m, f, i):
    c, w = T[m][0][i], T[m][1][i]
    q = np.maximum(np.floor((f * x - 2.29) / c), 0)
    return x + q * (w - c) - np.where(q > 0, 2.29, 0)


def plan():
    grid, tr, rng = np.arange(0, GOAL + 1, 10.), yr < 2013, np.random.default_rng(1)
    top, Z = len(grid) - 1, {}
    for k, on in ((0, S.sig), (1, np.isfinite(P[:, 5]) & ~S.sig)):
        for m in range(len(M)):
            i = np.where(on & tr & T[m][2])[0]
            i = i if len(i) <= 600 else rng.choice(i, 600, False)
            for f in F:
                Z[k, m, f] = np.array([np.clip(after(x, m, f, i) / 10, 0, top) for x in grid])
    ps, v, pol = S.sig[(yr >= 1990) & tr].mean(), (grid >= GOAL * .985).astype(float), {}
    for h in range(1, N + 1):
        vs = []
        for k in (0, 1):
            best, act = v.copy(), np.full(top + 1, -1)
            for a, (m, f) in enumerate(AC):
                z = Z[k, m, f]
                lo = z.astype(int)
                e = (v[lo] * (1 - z + lo) + v[np.minimum(lo + 1, top)] * (z - lo)).mean(1)
                u = e > best + 1e-6
                best[u], act[u] = e[u], a
            vs.append(best)
            pol[k, h] = act
        v = ps * vs[0] + (1 - ps) * vs[1]
    return pol, v[int(B0 / 10)], top


if __name__ == "__main__":
    pol, p, top = plan()
    print(f"── 250$ ⇐ {GOAL:.0f}$ في {N} جلسة · ثمنٌ أعلى {X:g} سنت · ما تتوقّعه الخطّة {100 * p:.0f}%")
    for lab, lo, hi in (("2013–2019", 2013, 2020), ("2020–2026", 2020, 2027)):
        A = np.where((yr >= lo) & (yr < hi))[0]
        A = A[A < n - N - 1]
        x, hit = np.full(len(A), B0), np.zeros(len(A), bool)
        for h in range(N, 0, -1):
            i, g = A + N - h, np.clip((x / 10).astype(int), 0, top)
            a = np.where(S.sig[i], pol[0, h][g], pol[1, h][g])
            a[hit | ~np.isfinite(P[i, 5])] = -1
            y = x.copy()
            for b in np.unique(a[a >= 0]):
                m, f = AC[b]
                u = np.where((a == b) & T[m][2][i])[0]
                y[u] = after(x[u], m, f, i[u])
            x = y
            hit |= x >= GOAL * .985
        print(f"   {lab}: بلغ الهدف {100 * hit.mean():.0f}% · انتهى دون 95$ {100 * (x < 95).mean():.0f}% · المتوسّط {x.mean():.0f}$")

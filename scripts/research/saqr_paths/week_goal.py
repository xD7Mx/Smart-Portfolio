"""‏H135 · ‏D1144 — «لنجعل المعيار 20% اسبوعي من راس مال المحفظة المتحرك ونسبة النجاح 80 واكثر» (المالك 2026-12-23): متى يتحقّق، وما ثمنُه؟

    python week_goal.py          # من 250$ كلَّ بدايةٍ منذ 2013: القاعدةُ الهادئة، وحصّةٌ أكبر تتوقّف متى بلغ الأسبوعُ ‎+20٪، حتى 350 أو 500 أو 1,000$ ثمّ الهادئة

السعرُ محسوب، وعمولةُ الأمر 2.29$. والهادئةُ قاعدةُ الخادم: خُمسُ المحفظة (‏30٪ ليلةَ ينزل VIX ‏5٪) وأمرٌ واحدٌ على الأقلّ."""
import sys

sys.argv = ["x", "none"]
import numpy as np  # noqa: E402
import put_spread as Q  # noqa: E402

F, D, u, E, P, yr, n, COM = Q.F, Q.D, Q.u, Q.E, Q.P, Q.D.yr, Q.D.n, 2.29
sig, hot = Q.N["القوّة"], np.r_[np.nan, D.vix[1:] / D.vix[:-1] - 1] <= -.05
k = np.floor(F * np.exp(np.where(hot, -.4, -.5) * .9 * u) + 1e-9)
C, W = np.full((n, 6), np.nan), np.full((n, 6), np.nan)
for w in (1, 2, 3, 4, 5):
    i = np.where(sig & (k >= 701 + w) & (k <= 740))[0]
    kk = k[i].astype(int)
    C[i, w] = 100 * w - 100 * (P[i, kk - 700] - P[i, kk - 700 - w]) + (1.2 if w > 1 else .8)
    W[i, w] = 100 * w - 100 * np.clip(kk - E[i], 0, w)


def calm(c, j):
    for w in (3, 2, 1):
        one = C[j, w] + 2.4
        b = (.3 if hot[j] else .2) * c
        q = min(int(b / one + .5) if w > 1 else max(1, int(b / one)), int(.98 * c / one), 6)
        if q > 0:
            return q, w
    return 0, 0


def full(c, j, f):
    best = (0, 0)
    for w in (5, 4, 3, 2, 1):
        q = int(min(6, max(0, f * c - COM) // C[j, w]))
        if q * w > best[0] * best[1]:
            best = (q, w)
    return best


def walk(f, upto, s, H=252, cap=250.0):
    c, path, weeks = cap, np.empty(H), []
    for h in range(H):
        if h % 5 == 0:
            if h and traded:
                weeks.append(done)
            start, done, traded = c, False, False
        j = s + h
        if sig[j] and not np.isnan(C[j, 1]) and not (c < upto and done):
            q, w = full(c, j, f) if c < upto else calm(c, j)
            if q:
                c, traded = c + q * (W[j, w] - C[j, w]) - COM, True
        done, path[h] = done or c >= start * 1.2, c
    return path, weeks


for era, st in (("منذ 2013", np.where(yr >= 2013)[0]), ("2000–2012", np.where((yr >= 2000) & (yr < 2013))[0])):
    st = st[st < n - 253][::6]
    print(f"══ {era} · {len(st)} بداية")
    for nm, f, upto in (("الهادئة", 0, 0), ("كلُّ المحفظة حتى 350$", .99, 350), ("كلُّ المحفظة حتى 500$", .99, 500), ("كلُّ المحفظة حتى 1,000$", .99, 1000), ("كلُّ المحفظة دائماً", .99, 1e9)):
        A = [walk(f, upto, s) for s in st]
        Z = np.array([a[0] for a in A])
        by = lambda g, h: 100 * np.mean((Z[:, :h] >= g).any(1))     # noqa: E731
        first = [a[1][0] for a in A if a[1]]
        print(f"  {nm}: أوّلُ أسبوعٍ فيه صفقةٌ بلغ ‎+20٪ {100 * np.mean(first):.0f}% · 300$ في شهر {by(300, 21):.0f}% وثلاثةٍ {by(300, 63):.0f}% · 500$ {by(500, 21):.0f}% و{by(500, 63):.0f}% وسنةٍ {by(500, 252):.0f}% · دون 95$ في ثلاثة أشهرٍ {100 * np.mean((Z[:, :63] < 95).any(1)):.0f}% وسنةٍ {100 * np.mean((Z < 95).any(1)):.0f}% · وسيطُ السنة {np.median(Z[:, -1]):.0f}$")

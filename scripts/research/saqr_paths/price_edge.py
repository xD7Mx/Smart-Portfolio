"""كم يحتمل نموُّ محفظة 250$ من فرق السعر؟ قاعدةُ صقر المعتمدة من مئات البدايات، والمدفوعُ فوق المحسوب بسنتٍ لكلّ نقطة فأكثر (تتمّةُ ‏trade_audit.py).

    python3 price_edge.py
"""
import contextlib
import io
import sys

sys.argv = ["x"]
import numpy as np                              # noqa: E402

with contextlib.redirect_stdout(io.StringIO()):
    import both_paths as BP

yr, n, C0 = BP.yr, BP.n, BP.G.C.copy()
for lab, lo, hi in (("2013–2019", 2013, 2020), ("2020–2026", 2020, 2027)):
    A = np.where((yr >= lo) & (yr < hi))[0]
    A = A[A < n - 253][::9]
    print(f"══ {lab} · {len(A)} بداية من 250$")
    for o in (0, 1, 2, 3, 4):
        BP.G.C = C0 + o * np.arange(C0.shape[1])
        Z = np.array([BP.walk(a, 252, 0, BP.B, 1)[0] for a in A])
        X = np.c_[np.full(len(Z), 250.), Z]
        g = lambda k: 100 * ((np.median(X[:, k]) / 250) ** (5 / k) - 1)      # noqa: E731
        print(f"  فوق المحسوب {o} سنت: نموُّ الأسبوع (الوسيط) {g(63):+.1f}٪ في 3 أشهر و{g(252):+.1f}٪ في سنة · بعد سنةٍ {np.median(X[:, 252]):,.0f}$ (أسوأُ عُشر {np.percentile(X[:, 252], 10):,.0f}$) · نزلت دون 95$ {100 * (X.min(1) < 95).mean():.0f}٪ من البدايات · أكبرُ تراجع (الوسيط) {-100 * np.median((X / np.maximum.accumulate(X, 1)).min(1) - 1):.0f}٪", flush=True)

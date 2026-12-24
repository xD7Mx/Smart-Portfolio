"""‏H142 · ‏D1147 — سنواتٌ خسرت فيها ليلةُ القوّة (2003–2007): أيكشفها ما مضى من أوامرها قبل أن تأكل المحفظة؟

    python tired.py          # من 250$ كلَّ بدايةٍ في كلّ عصر: بلا حدّ، وبالتوقّف متى خسرت آخرُ 45 أو 60 أو 80 أو 100 أمر

لا يدخل المجموعَ إلا أمرٌ حُسم قبل يوم القرار. والمجموعُ من كلّ ليالي القوّة ولو كان المالُ في الارتداد — كما في ‏saqr_replay.lately. السعرُ محسوب."""
import contextlib
import datetime as dt
import io
import sys

sys.argv = ["x", "none"]
import numpy as np  # noqa: E402
import range_daily as R  # noqa: E402

with contextlib.redirect_stdout(io.StringIO()):
    import week_goal as G  # noqa: E402
D, reb, busy = R.with_rebound()
reb, busy, n, C, W, yr, FEE = np.nan_to_num(np.asarray(reb, float)), np.asarray(busy, bool), G.n, G.C, G.W, G.yr, 2.29
day = [dt.date.fromisoformat(a) for a in D.d]
far = np.array([(b - a).days >= 4 for a, b in zip(day, day[1:])] + [False])       # ‏D1148: ليلةُ العطلة الطويلة تُترك
sig = G.sig & ~far
I = np.where(sig & ~np.isnan(C[:, 1]))[0]
x = W[I, 1] - C[I, 1] - FEE
cs, known = np.r_[0, np.cumsum(x)], np.searchsorted(I + 1, I, side="left")      # ما حُسم قبل اليوم


def gate(L):
    a = np.ones(n, bool)
    if L:
        a[I] = (cs[known] - cs[np.maximum(known - L, 0)] > 0) | (known < L)
    return a


def walk(a, ok, cap=250.0, H=252):
    c, path = cap, np.empty(H)
    for h in range(H):
        j = a + h
        if reb[j] != 0:
            c += c * reb[j] - (.7 if not reb[j - 1] else 0) - (.35 if j + 1 < n and not reb[j + 1] else 0)
        elif sig[j] and not busy[j] and ok[j] and not np.isnan(C[j, 1]):
            q, w = G.calm(c, j)
            if q:
                c += q * (W[j, w] - C[j, w]) - FEE
        path[h] = c
    return path


for nm, a, b in (("1996–2002", 1996, 2003), ("2003–2007", 2003, 2008), ("2008–2012", 2008, 2013), ("2013–2026", 2013, 2027)):
    A = np.where((yr >= a) & (yr < b))[0]
    A, m = A[A < n - 255][::7], (yr[I] >= a) & (yr[I] < b)
    print(f"══ {nm}: {len(A)} بداية · الأمرُ نجح {100 * np.mean(x[m] > 0):.0f}% وربحُه {x[m].mean():+.1f}$")
    for L in (0, 45, 60, 80, 100):
        ok = gate(L)
        P = np.array([walk(z, ok) for z in A])
        f = lambda h: f"{np.median(P[:, h]):.0f}$ (رابح {100 * np.mean(P[:, h] > 250):.0f}% · أدنى عُشر {np.quantile(P[:, h], .1):.0f}$)"   # noqa: E731
        print(f"  {'بلا حدّ' if not L else f'آخرُ {L}'}: شهر {f(20)} · نصف سنة {f(125)} · نزل دون 95$ {100 * np.mean(P.min(1) < 95):.0f}% · عمل في {100 * np.mean(ok[I][m]):.0f}% من لياليه")

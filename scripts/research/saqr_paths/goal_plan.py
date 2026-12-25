"""‏H200 — خطّةُ الأهداف (المالك 2026-12-25: «أبغى أربح حسب بنك أهداف التطبيق»): هدفُ الشهر يقود الشراء، مقابل القاعدة المعتادة (‎−0.5 بخُمس الرصيد).

    python goal_plan.py <مجلّد المصفوفات> real      بأسعار SPY الحقيقيّة 2016–2025
    python goal_plan.py <مجلّد المصفوفات> calc      بالكلفة المحسوبة وسنتين لكلّ نقطة، من 1990

ليلةَ الإشارة وحدَها: يُشترى أبعدُ حدٍّ يكفي ربحُه لِما بقي من هدف الشهر بنصف الرصيد على الأكثر، وبعد خسارةٍ يُطلب ‎+8٪ ممّا بقي لا ما نقص، ومتى بُلغ وقف حتى الشهر التالي.
كلُّ يوم بدايةٌ (كلّ ثالث يوم) من 250$ لأربعٍ وستّين جلسة، والشهرُ إحدى وعشرون جلسة. والقاعدةُ نفسُها في الخادم: ‏app/services/broker_goal.py، ويُطابقها الحارس goal_d1171.py."""
import sys

OUT, REAL = sys.argv[1], sys.argv[2] == "real"
sys.argv = ["x", OUT]
import numpy as np  # noqa: E402

import goal_bank as G  # noqa: E402

R, FEE = G.R, G.FEE
Z, N = (-1.25, -1.0, -.75, -.5), R.n
if REAL:
    TAB, NIGHT = G.TAB, G.L.night
else:
    M = R.G
    TAB, NIGHT = {}, M.sig & ~np.r_[np.diff(R.DD) >= 5, False]
    for z in Z:
        k, C, W = np.floor(M.F * np.exp(z * .9 * M.u) + 1e-9), {}, {}
        for w in (1, 2, 3):
            C[w], W[w] = np.full(N, np.nan), np.full(N, np.nan)
            i = np.where(np.isfinite(k) & (k >= 700 + w) & (k <= 740) & np.isfinite(M.E))[0]
            j = k[i].astype(int)
            C[w][i] = 100 * w - 100 * (M.P[i, j - 700] - M.P[i, j - 700 - w]) + 2.0 * w
            W[w][i] = 100 * w - 100 * np.clip(j - M.E[i], 0, w)
        TAB[z] = (C, W)


def usual(i, b, base):
    """القاعدةُ المعتادة: حدُّ ‎−0.5، أعرضُ عقدين يتّسع لهما خُمسُ الرصيد، وإلا فأصغرُ أمر."""
    c, w = TAB[-.5]
    for k in (3, 2, 1):
        if np.isfinite(c[k][i]) and np.isfinite(w[k][i]):
            q = min(int(.2 * b / (c[k][i] + FEE) + 1e-9), 6) or int(k == 1 and .98 * b >= c[k][i] + FEE)
            if q:
                return q * (w[k][i] - c[k][i] - FEE)
    return 0.0


def goal(target, share):
    def go(i, b, base):
        gap = base * (1 + target) - b if b >= base else target * b
        if gap <= .01:
            return 0.0
        best = None
        for z in Z:
            c, w = TAB[z]
            for k in (1, 2, 3):
                ck, wk = c[k][i], w[k][i]
                if not np.isfinite(ck) or not np.isfinite(wk) or 100 * k - ck - FEE <= 0:
                    continue
                win, m = 100 * k - ck - FEE, min(int(share * b / (ck + FEE) + 1e-9), 6)
                if m < 1:
                    continue
                q = min(m, int(np.ceil(gap / win - 1e-9)))
                enough = q * win >= gap - 1e-9
                key = (enough, -z if enough else q * win, -q * (ck + FEE))
                if best is None or key > best[0]:
                    best = key, q * (wk - ck - FEE)
        if best:
            return best[1]
        c, w = TAB[-.5]
        return w[1][i] - c[1][i] - FEE if np.isfinite(c[1][i]) and np.isfinite(w[1][i]) and .98 * b >= c[1][i] + FEE else 0.0
    return go


def life(go, s, month):
    b = base = 250.0
    p = [b]
    for j, i in enumerate(range(s, s + 63)):
        if month and j % month == 0:
            base = b
        if NIGHT[i]:
            b += go(i, b, base)
        p.append(b)
    return p


if __name__ == "__main__":
    RULES = [("القاعدةُ المعتادة", usual, 0)] + [(f"هدفُ الشهر +{100 * t:.0f}٪ بـ{100 * s:.0f}٪ من الرصيد", goal(t, s), 21) for t, s in ((.08, .5), (.08, .4), (.08, .6), (.10, .5), (.15, .5))] \
        + [(f"هدفُ الأسبوع +{100 * t:.0f}٪ بـ{100 * s:.0f}٪ من الرصيد", goal(t, s), 5) for t, s in ((.06, .5), (.06, .35), (.10, .5))]
    Y, last = R.D.yr, (G.LAST if REAL else N - 1) - 64
    ERAS = [("2016–10/2022", (R.DD >= 16800) & (R.DD < R.CUT)), ("11/2022–2025", R.DD >= R.CUT)] if REAL else [(f"{a}–{b}", (Y >= a) & (Y < b)) for a, b in ((1990, 2000), (2000, 2008), (2008, 2013), (2013, 2020), (2020, 2027))]
    S = [(n, np.where(m & (np.arange(N) < last) & (np.arange(N) > 252))[0][::3]) for n, m in ERAS]
    print("العهود:", " · ".join(f"{n} ({len(s)} بداية)" for n, s in S), "\nلكلّ عهد: بلغ الشهرُ +8٪ | خسر الشهر — من الأشهر ذات الصفقة · وسيطُ ثلاثة أشهر · هبط الرصيدُ إلى نصفه")
    for name, go, month in RULES:
        o, A = [], []
        for _, s in S:
            P = np.array([life(go, i, month) for i in s])
            a, t = P[:, 21] / 250, np.array([(np.diff(p[:22]) != 0).any() for p in P])
            x = 100 * (a[t] >= 1.0799).mean(), 100 * (a[t] < .999).mean(), np.median(P[:, 63]), 100 * (P.min(1) < 125).mean()
            A.append(x)
            o.append("%.0f٪ | %.0f٪ · %.0f$ · %.0f٪" % x)
        print(f"{name}: المتوسّط " + "%.0f٪ | %.0f٪ · %.0f$ · %.0f٪" % tuple(np.mean(A, 0)) + " ⇐ " + "  ‖  ".join(o))

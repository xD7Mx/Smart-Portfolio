"""‏D1154 · ‏H159 — الخطّةُ السريعة كما ينفّذها الوسيط: من 250$ إلى 1,000$ في 21 جلسة، بحدود الأمر الفعليّة وعمولةٍ لكلّ عقدَين، وبمالٍ لا يُستعمل قبل عودته.

    python fast_plan.py [السعرُ أعلى في التعلّم 1] [وفي الامتحان 0,1,2] [ملفُّ الجدول] [الجلسات 21] [الهدف 1000]

كلَّ ليلةٍ يُباع بوتٌ على XSP ويُشترى الذي تحته بنقطةٍ إلى ثلاث، من واحدٍ إلى ستّة. وما دخل الليلةَ يُحسم بإغلاق الغد، بعد دقائق شراء الغد — فلا يُشترى به إلا بعد غد (كان القياسُ
الأوّلُ يستعمله في ليلته، وصُحّح قبل البناء). والخطّةُ جدولٌ: الجلساتُ الباقية × قوّةُ الليلة × المبلغ ⇐ الأوامرُ مرتّبةً، يُختار أوّلُ ما يكفيه النقد: كم يضاعف العقدان، وعرضُهما، وعددُهما.
تتعلّم من 1990–2012 وتُمتحن على 2013–2026 من كلّ يومٍ بداية. وليلةُ العطلة الطويلة (‏D1148) تُترك. السعرُ محسوبٌ لا منفَّذ."""
import contextlib
import io
import json
import os
import sys

A_ = sys.argv[1:]
XT = float(A_[0]) if A_ else 1.0
XE = [float(a) for a in A_[1].split(",")] if len(A_) > 1 else [0., 1., 2.]
OUT = A_[2] if len(A_) > 2 and A_[2] != "-" else None
N, GOAL = int(A_[3]) if len(A_) > 3 else 21, float(A_[4]) if len(A_) > 4 else 1000.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = ["x", "300", "250"]
import numpy as np  # noqa: E402

with contextlib.redirect_stdout(io.StringIO()):
    import steady as S
B0, FEE, STEP = 250., 2.4, 10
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
    """‏V[المبلغ، النقدُ المتاح]: الصفقةُ تنقل إلى (المبلغ − كلفتها + ما تدفعه، والمتاحُ المبلغ − كلفتها)، والتركُ إلى (المبلغ، المبلغ)."""
    top = int(GOAL / STEP)
    grid, tr, rng, Z = np.arange(top + 1) * float(STEP), yr < 2013, np.random.default_rng(1), {}
    for k, on in ((0, S.sig & OPEN), (1, OPEN & ~S.sig)):
        for a, (m, w, q) in enumerate(AC):
            c, pay, ok = t[m, w]
            i = np.where(on & tr & ok)[0]
            i = i if len(i) <= 400 else rng.choice(i, 400, False)
            cost = q * (c[i] + FEE)
            u = np.clip((grid[:, None] - cost[None, :]) / STEP, 0, top)
            x = np.clip((grid[:, None] - cost[None, :] + q * pay[i][None, :]) / STEP, 0, top)
            ul, xl = u.astype(np.int32), x.astype(np.int32)
            Z[k, a] = xl, np.minimum(xl + 1, top), (x - xl).astype(np.float32), ul, np.minimum(ul + 1, top), (u - ul).astype(np.float32), float(np.quantile(cost, .9))
    need = {k: np.array([Z[k, a][6] for a in range(len(AC))]) for k in (0, 1)}
    ps = (S.sig & OPEN)[(yr >= 1990) & tr].mean()
    V, pol = np.repeat((grid >= GOAL * .985).astype(float)[:, None], top + 1, 1), {}
    for h in range(1, N + 1):
        skip, new = V[np.arange(top + 1), np.arange(top + 1)], []
        for k in (0, 1):
            ev = np.empty((top + 1, len(AC)))
            for a in range(len(AC)):
                xl, xh, fx, ul, uh, fu, _ = Z[k, a]
                ev[:, a] = ((V[xl, ul] * (1 - fu) + V[xl, uh] * fu) * (1 - fx) + (V[xh, ul] * (1 - fu) + V[xh, uh] * fu) * fx).mean(1)
            v, cell = np.repeat(skip[:, None], top + 1, 1), []
            for x in range(top + 1):
                best, row = need[k][:].max() + 1e9, []
                for a in np.argsort(-ev[x]):
                    if ev[x, a] <= skip[x] + 1e-6 or x * STEP >= GOAL * .985:
                        break
                    if need[k][a] < best and need[k][a] <= x * STEP:
                        row.append(int(a))
                        lo, hi = int(np.ceil(need[k][a] / STEP)), int(np.ceil(min(best, GOAL + STEP) / STEP))
                        v[x, lo:min(hi, top + 1)] = ev[x, a]
                        best = need[k][a]
                cell.append(row)
            new.append(v)
            pol[k, h] = cell
        V = ps * new[0] + (1 - ps) * new[1]
    b = int(B0 / STEP)
    return pol, V[b, b]


def test(pol, t, lo, hi):
    A = np.where((yr >= lo) & (yr < hi))[0]
    fin, nt = [], []
    for a0 in A[A < n - N - 1]:
        x = u = B0
        k_ = 0
        for h in range(N, 0, -1):
            i = a0 + N - h
            free = x
            if OPEN[i] and x < GOAL * .985:
                for a in pol[0 if S.sig[i] else 1, h][min(int(x / STEP), int(GOAL / STEP))]:
                    m, w, q = AC[a]
                    c, pay, ok = t[m, w]
                    if ok[i] and q * (c[i] + FEE) <= u:
                        free = x - q * (c[i] + FEE)
                        x = free + q * pay[i]
                        k_ += 1
                        break
            u = free
        fin.append(x)
        nt.append(k_)
    x = np.array(fin)
    return f"بلغ الهدف {100 * (x >= GOAL * .985).mean():.0f}% · دون 95$ {100 * (x < 95).mean():.0f}% · المتوسّط {x.mean():.0f}$ · صفقات {np.mean(nt):.0f}"


if __name__ == "__main__":
    pol, p = learn(table(XT))
    print(f"── 250$ ⇐ {GOAL:.0f}$ في {N} جلسة · تعلّمت بسعرٍ أعلى {XT:g} سنت للنقطة · تتوقّع {100 * p:.0f}%")
    for x in XE:
        t = table(x)
        print(f"   سعرٌ أعلى {x:g}: 2013–2019 {test(pol, t, 2013, 2020)} ‖ 2020–2026 {test(pol, t, 2020, 2027)}")
    if OUT:
        json.dump({"goal": GOAL, "start": B0, "days": N, "step": STEP, "times": M, "acts": AC, "strong": [pol[0, h] for h in range(1, N + 1)], "plain": [pol[1, h] for h in range(1, N + 1)]}, open(OUT, "w"), separators=(",", ":"))

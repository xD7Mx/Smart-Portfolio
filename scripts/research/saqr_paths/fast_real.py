"""‏H198 — الخطّةُ السريعة (‏D1154) بأسعار SPY الحقيقيّة منذ نوفمبر 2022: كم بلغت الهدف، وما أثرُ الليالي العاديّة فيها؟

    PYTHONPATH=<duckdb> python fast_real.py <e.db>

الجدولُ نفسُه الذي يعمل به الخادم (‏backend/app/data/fast_plan.json)، والحدُّ يُختار بالسعر المحسوب كما في الخادم، ثمّ يُدفع السعرُ الحقيقيّ."""
import contextlib
import io
import json
import os
import sys

DB = sys.argv[1]
sys.argv = ["x"]
import duckdb  # noqa: E402
import numpy as np  # noqa: E402

with contextlib.redirect_stdout(io.StringIO()):
    import real_shapes as R
PL = json.load(open(os.path.join(R.G.Q.R.HERE, "..", "..", "..", "backend", "app", "data", "fast_plan.json")))
TM, ACT, STEP, GOAL = PL["times"], PL["acts"], PL["step"], PL["goal"]
G, DD, n = R.G, R.DD, R.n
con = duckdb.connect(DB, read_only=True)
px = dict(con.execute("select dd, c from p where s = 'SPY'").fetchall())
con.execute("create temp table nx(d int, e int)")
con.executemany("insert into nx values (?, ?)", [(int(a), int(b)) for a, b in zip(DD, DD[1:]) if a >= R.CUT])
B = {}
for d, k, b, a in con.execute("select dd, k, b, a from e join nx on dd = d and ee = nx.e where s = 'SPY' and not c and a > 0").fetchall():
    B.setdefault(d, {})[float(k)] = (b, a)
far = np.r_[np.diff(DD) >= 5, False]
Q = {}                                                               # ‏(يوم، مضاعفة، عرض) ⇐ (كلفةٌ محسوبة، حقيقيّة بالسوق، وبالوسط، ما يُدفع)
for i in np.where(DD >= R.CUT)[0][:-1]:
    d, e = int(DD[i]), int(DD[i + 1])
    if d not in B or d not in px or e not in px or far[i]:
        continue
    s0, s1, f = px[d], px[e], px[d] / 733.0
    P, g = G.P[i], np.arange(G.P.shape[1]) + 700
    K = sorted(k for k in B[d] if 704 <= k / f <= 740)
    for w in (1, 2, 3):
        c = []
        for k in K:
            lo = min(B[d], key=lambda x: abs(x - (k - w * f)))
            h = k - lo
            if h <= 0 or abs(h - w * f) > 1:
                continue
            calc = 1 - (np.interp(k / f, g, P) - np.interp(k / f - w, g, P)) / w
            (b1, a1), (b2, a2) = B[d][k], B[d][lo]
            c.append((calc, 1 - (b1 - a2) / h, 1 - ((b1 + a1) / 2 - (b2 + a2) / 2) / h, 1 - (max(k - s1, 0) - max(lo - s1, 0)) / h))
        if not c:
            continue
        c = np.array(c)
        for m, t in enumerate(TM):
            j = np.abs(c[:, 0] - 1 / t).argmin()
            if abs(c[j, 0] - 1 / t) < .06 and 0 < c[j, 1] < 1.02:
                Q[i, m, w] = 100 * w * c[j]
D = [i for i in np.where(DD >= R.CUT)[0][:-1] if (i, 1, 1) in Q or (i, 2, 1) in Q or (i, 3, 1) in Q or far[i]]


def go(kind, only, start=250.0, H=21):
    """كلُّ يومٍ بداية: المالُ المتاحُ ما لم يكن في عقدٍ لم يُحسم."""
    end, ever, lost = [], [], []
    for a in range(0, len(D) - H):
        x = u = start
        won = False
        for h in range(H, 0, -1):
            i = D[a + H - h]
            strong = bool(G.sig[i])
            pay = 0.0
            if not won and not (only and not strong):
                for act in PL["strong" if strong else "plain"][h - 1][max(0, min(int(x / STEP), int(GOAL / STEP)))]:
                    m, w, q = ACT[act]
                    z = Q.get((i, m, w))
                    if z is None:
                        continue
                    cost = q * (z[kind] + 2.4)
                    if cost <= u:
                        pay = q * z[3]
                        x, u = x - cost, x - cost
                        break
                else:
                    u = x
            else:
                u = x
            x += pay
            won |= x >= .985 * GOAL
        end.append(x)
        ever.append(won)
    e = np.array(end)
    return f"بلغ الهدف {100 * np.mean(ever):.0f}٪ · فوق 250$ {100 * (e > start).mean():.0f}٪ · دون 100$ {100 * (e < 100).mean():.0f}٪ · المتوسّط {e.mean():.0f}$ والوسيط {np.median(e):.0f}$"


if __name__ == "__main__":
    print(f"{len(D)} جلسة · {len(D) - 21} بداية")
    for only in (False, True):
        for nm, k in (("المحسوب", 0), ("الحقيقيّ بالسوق", 1), ("الحقيقيّ بالوسط", 2)):
            print(f"{'ليالي القوّة وحدَها' if only else 'الجدولُ كما هو'} · {nm}: {go(k, only)}")

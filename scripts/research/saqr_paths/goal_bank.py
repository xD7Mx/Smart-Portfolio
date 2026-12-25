"""‏H200 — بنكُ أهداف التطبيق (المالك 2026-12-25: «أبغى أربح حسب بنك أهداف التطبيق سواء للصفقة أو اليومي أو الأسبوعي أو الشهري»): كم مرّةً يُبلغ كلُّ هدفٍ من 250$ بأسعار SPY الحقيقيّة؟

    python goal_bank.py <مجلّد المصفوفات> [المبلغ 250]

الأهدافُ كما في الخادم (‏saqr_trader.goals): الصفقةُ ‎+30٪، والأسبوعُ ‎+6 ثمّ ‎+20٪، والشهرُ ‎+8 ثمّ ‎+15 ثمّ ‎+30٪. لكلّ فترةٍ يُشترى ما يكفي ربحُه لِما بقي من هدفها بأبعد حدٍّ ممكن، ومتى بُلغ وقف الشراءُ حتى الفترة التالية."""
import sys

OUT, B0 = sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 250.0
sys.argv = ["x", OUT]
import datetime as T  # noqa: E402

import numpy as np  # noqa: E402

import real_ladder as L  # noqa: E402
import real_shapes as R  # noqa: E402

FEE = 2.4
Z = (-1.5, -1.25, -1.0, -.75, -.5, -.25, 0.0, .25, .5)
TAB = {z: L.legs(z) for z in Z}
DAY = [T.date.fromisoformat(d) for d in R.D.d]
LAST = np.where(np.isfinite(L.sg))[0][-1]


def pick(i, b, gap, cap, how):
    """ما يُشترى الليلة: ربحُه كاملاً ≥ ما بقي من الهدف، وكلفتُه ≤ الحصّة. safe: أبعدُ حدّ · cheap: أقلُّ مالٍ في الخطر. وإن لم يكفِ شيءٌ فأكبرُ ربحٍ بأبعد حدٍّ متاح."""
    best = None
    for z in Z:
        c, w = TAB[z]
        for k in (1, 2, 3, 5):
            ck, wk = c[k][i], w[k][i]
            if not np.isfinite(ck) or not np.isfinite(wk) or 100 * k - ck - FEE <= 0:
                continue
            m = min(int(cap * b / (ck + FEE) + 1e-9), 6)
            if m < 1:
                continue
            win = 100 * k - ck - FEE
            q = min(m, int(np.ceil(gap / win - 1e-9)))
            ok, cost, g = q * win >= gap - 1e-9, q * (ck + FEE), q * win
            key = (ok, (-z, -cost) if how == "safe" else (-cost,)) if ok else (ok, (g, -cost))
            if best is None or key > best[0]:
                best = (key, q, ck, wk)
    return best


def period(I, target, cap, how, b0):
    """فترةٌ واحدة: تُشترى لياليها بترتيبها حتى يُبلغ الهدف. يعيد (الرصيد، عددُ الصفقات، أبُلغ)."""
    b, n = b0, 0
    for i in I:
        gap = b0 * (1 + target) - b
        if gap <= .01:
            break
        p = pick(i, b, gap, cap, how)
        if p is None:
            continue
        b += p[1] * (p[3] - p[2] - FEE)
        n += 1
    return b, n, b >= b0 * (1 + target) - .01


def groups(lo, hi, key):
    g = {}
    for i in range(R.n):
        if lo <= R.DD[i] < hi and i <= LAST:
            g.setdefault(key(DAY[i]), []).append(i)
    return [[i for i in v if L.night[i]] for v in g.values()]


wk = lambda d: d - T.timedelta(days=d.weekday())                          # noqa: E731
mo = lambda d: (d.year, d.month)                                          # noqa: E731
if __name__ == "__main__":
    ERAS = (("2016 ⇐ 10/2022", 16800, R.CUT), ("11/2022 ⇐ 12/2025", R.CUT, 99999))
    print("══ الصفقةُ ‎+30٪: زوجٌ واحدٌ ليلةَ الإشارة، كم مرّةً ربح ‎30٪ فأكثر من ثمنه؟")
    I = np.where(L.night)[0]
    for z in Z:
        for k in (2, 3):
            c, w = TAB[z]
            o = []
            for lab, lo, hi in ERAS:
                J = I[(R.DD[I] >= lo) & (R.DD[I] < hi) & np.isfinite(c[k][I]) & np.isfinite(w[k][I])]
                r = (w[k][J] - c[k][J] - FEE) / (c[k][J] + FEE)
                o.append(f"{lab}: {len(J)} ليلة، ثمنُه {np.median(c[k][J]):.0f}$، ربح {100 * (r > 0).mean():.0f}٪، بلغ ‎+30٪ {100 * (r >= .3).mean():.0f}٪، متوسّطُه {100 * r.mean():+.1f}٪")
            print(f"  حدُّ {z:+} عرضُ {k}: " + " | ".join(o))
    for nm, key, goals in (("الأسبوع", wk, (.06, .1, .2, .3)), ("الشهر", mo, (.08, .15, .3, .5))):
        for tg in goals:
            for cap in (.5, .75, .98):
                for how in ("safe", "cheap"):
                    o = []
                    for lab, lo, hi in ERAS:
                        G = groups(lo, hi, key)
                        r = [period(g, tg, cap, how, B0) for g in G]
                        a = np.array([x[0] for x in r])
                        t = np.array([x[1] > 0 for x in r])
                        h = np.array([x[2] for x in r])
                        lose = a[t & (a < B0 - .01)]
                        m = 1.0
                        path = [1.0]
                        for x in a:
                            m *= x / B0
                            path.append(m)
                        pk = np.maximum.accumulate(path)
                        o.append(f"{len(G)} فترةً منها {100 * t.mean():.0f}٪ فيها صفقة: بُلغ {100 * h[t].mean():.0f}٪ منها، والخاسرُ {100 * (a[t] < B0 - .01).mean():.0f}٪ ومتوسّطُ خسارته {100 * (lose.mean() / B0 - 1) if len(lose) else 0:.0f}٪، "
                                 f"متوسّطُ الفترة {100 * (a.mean() / B0 - 1):+.1f}٪، والمركّبُ ×{path[-1]:.2f} وأعمقُ هبوطٍ {100 * (1 - np.min(np.array(path) / pk)):.0f}٪")
                    print(f"{nm} {100 * tg:+.0f}٪ حصّةُ {100 * cap:.0f}٪ {how}: " + "\n        ".join(o))

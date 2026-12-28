"""‏H254 — أمرُ النهار (‏H233) بشراء عقد اليوم نفسِه (‏XSPBW: يدفع 100$ إن أغلق المؤشّرُ اليومَ عند حدّه فأعلى) بدل عقدَي الشراء والبيع.

    BARS=<مجلّد الشموع> python binary_day.py                                   الصفقاتُ وحدَها
    PART=port BARS=… PYTHONPATH=<duckdb>:. python binary_day.py <e.db> <مجلّد المصفوفات>   مع خطّة الليل في رصيدٍ واحدٍ من 250$

الحسابُ الأساسيُّ يرفض بيعَ عقد؛ وهذا يُشترى وحده. الإشارةُ إشارةُ الخادم (لونُ CVD، قبل 12:00، ولا ليلةَ للخطّة في خمس جلسات). والثمنُ احتمالُ
الإغلاق فوق الحدّ = فرقُ كولين حوله نصفَ نقطةٍ من كلّ جهة — بتقلّبٍ يسعّره السوقُ وقتَ الإشارة (‏D.DEAR) وبتقلّبٍ كاملٍ معاً، والحكمُ لأسوئهما؛
ويُدفع فوق الوسط ثلاثةُ سنتات، ولكلّ عقدٍ 2.29$.
"""
import os
import sys

ARGS = sys.argv[1:]
import rival_mix as R9                          # noqa: E402 — يضبط ‏argv
import numpy as np                              # noqa: E402

X, D = R9.X, R9.D
PX, OVER, FEE = 738.0, .03, 2.29


def digital(T, i, k, off, dear):
    """(ما يُدفع، الصافي) للعقد الواحد — الحدُّ على نقطةٍ صحيحةٍ أو نصفها."""
    w = np.maximum(T["sg"][i, k], 1e-5) * dear
    K, S = np.floor(2 * PX * np.exp(-off * w)) / 2, np.full(len(i), PX)
    p = X.opt(S, K - .5, w, True) - X.opt(S, K + .5, w, True)
    c = np.ceil(100 * np.clip(p + OVER, .01, .99) - 1e-6)
    end = np.round(PX / T["A"][i, k + 1, 0] * T["C"][i, 77], 2)
    return c + FEE, 100.0 * (end >= K) - c - FEE


def main():
    for tail in ("-old", ""):
        if not os.path.exists(os.path.join(X.O.BARS, "SPY" + tail + ".csv.gz")):
            continue
        T = R9.table(tail)
        E, n = T["E"], T["n"]
        z = R9.pick(T, E["لونُ CVD"] & E["قبل 12:00"] & ~E["ليلةُ الخطّة خلال أسبوع"])
        i, k = T["i"][z], T["k"][z]
        print(f"══ S&P {T['ds'][205]} ← {T['ds'][-1]}، والنصفان عند {T['ds'][n // 2]} · {len(z)} إشارة · العقدان الآن: {R9.say(T, z)}")
        for off in (-.25, 0, .25, .5, .75, 1.0):
            for dear in (D.DEAR, 1.0):
                c, p = digital(T, i, k, off, dear)
                o = []
                for u in (i < n // 2, i >= n // 2):
                    g = p[u] / c[u]
                    o.append(f"{u.sum()}ص ثمنُه {np.median(c[u]):.0f}$ نجح {100 * (p[u] > 0).mean():.0f}٪ {p[u].mean():+.1f}$ ({100 * g.mean():+.0f}٪) t{X.t(g):+.1f}")
                print(f"  الحدُّ {off:+} حركة · تقلّبٌ ×{dear}: " + " | ".join(o))


def port(paths=500, seed=11):
    """ليلةُ الإشارة بعقد الغد كما في الخادم (‏binary_night.served)، وأمرُ النهار بعقد اليوم — ومالُ كلٍّ منهما محجوزٌ إلى ما بعد حسمه."""
    import datetime as dt
    import math
    sys.argv = ["x", *ARGS]
    import binary_night as B
    from app.services.broker_big import share
    R, N, T = B.R, B.N, R9.table()
    E = T["E"]
    z = R9.pick(T, E["لونُ CVD"] & E["قبل 12:00"] & ~E["ليلةُ الخطّة خلال أسبوع"])
    at = {(dt.date(1970, 1, 1) + dt.timedelta(int(d))).isoformat(): j for j, d in enumerate(R.DD)}
    here = np.array([at.get(str(T["ds"][j]), -1) for j in T["i"][z]])

    def life(ix, day, ds, over=.015):
        cash, back, p, g = B.B.B0, 0., [B.B.B0], []
        for i in ix:
            free, cash = cash, cash + back
            back, worth = 0., cash
            if day is not None and np.isfinite(day[0][i]):
                c = day[0][i]
                q = min(int(min(ds, share(worth)) * worth / c + 1e-9), int(free / c + 1e-9), 6) or int(free >= c)
                if q:
                    cash, free, back = cash - q * c, free - q * c, back + q * (c + day[1][i])
                    g.append(q * day[1][i])
            e = B.EST[i]
            if N[i] and np.isfinite(e + B.PR[-1.0][i]):
                cap = min(B.TOP, round(e + B.ROOM, 2))
                q = 0 if cap < e else min(int(share(worth) * worth / (100 * e + FEE) + 1e-9), int(free / (100 * cap + FEE) + 1e-9), 6) or int(free >= 100 * cap + FEE)
                c = min(.99, math.ceil(100 * (B.PR[-1.0][i] + over) - 1e-6) / 100)
                if q and c <= cap + 1e-9:
                    cash -= q * (100 * c + FEE)
                    back += 100. * q * B.WIN[-1.0][i]
                    g.append(100. * q * B.WIN[-1.0][i] - q * (100 * c + FEE))
            p.append(cash + back)
        return p, g

    last = np.where(np.isfinite(B.L.sg))[0][-1] - 2
    for lab, lo, hi in (("10/2017 ⇐ 10/2022", 17450, R.CUT), ("11/2022 ⇐ 12/2025", R.CUT, 99999)):
        S = np.where((R.DD >= lo) & (R.DD < hi) & (np.arange(R.n) < last))[0]
        IX = []
        for bl in (9, 21, 63):
            a = np.random.default_rng(seed + bl).choice(S[:-bl], size=(paths, 63 // bl))
            IX.append((a[:, :, None] + np.arange(bl)).reshape(paths, 63))
        IX = np.concatenate(IX)
        plans = [("الليلُ وحدَه", None, 0)]
        for off in (0, .25, .5):
            c, p = min((digital(T, T["i"][z], T["k"][z], off, d) for d in (D.DEAR, 1.0)), key=lambda x: x[1].mean())
            a, b = np.full(R.n, np.nan), np.full(R.n, np.nan)
            u = here >= 0
            a[here[u]], b[here[u]] = c[u], p[u]
            plans += [(f"ومعه النهارُ عند {off} بـ{100 * f:.0f}٪", (a, b), f) for f in ((.6, .85) if off == .25 else (.6,))]
        for nm, day, f in plans:
            A = [life(i, day, f) for i in IX]
            P, t = np.array([x[0] for x in A]), np.array([x for y in A for x in y[1]])
            wk = P[:, 5::5] / P[:, :-5:5][:, :P[:, 5::5].shape[1]] - 1
            act = np.abs(wk) > 1e-9
            m = np.median(P[:, 63])
            print(f"{lab} · {nm}: الأسبوع {100 * ((m / B.B.B0) ** (5 / 63) - 1):+.1f}٪ · نجح {100 * (t > 0).mean():.0f}٪ · صفقاتٌ {len(t) / len(P):.1f} · 250$ ⇒ {m:.0f}$ · أسابيعُ الشراء: رابحٌ {100 * (wk[act] > 0).mean():.0f}٪ وبلغ ‎+10٪ {100 * (wk[act] >= .1).mean():.0f}٪ · أسابيعُ بلا شراء {100 * (~act).mean():.0f}٪ · دون نصفه {100 * (P.min(1) < .5 * B.B.B0).mean():.0f}٪", flush=True)


if __name__ == "__main__":
    port() if os.environ.get("PART") == "port" else main()

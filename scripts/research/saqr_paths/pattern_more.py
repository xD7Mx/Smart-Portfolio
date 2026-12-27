"""‏H243 — تكثيرُ صفقات نمط النهار (‏H229 و‏H233): الإشارةُ من SPY وQQQ وIWM، وعلى أطرٍ من ربع ساعةٍ إلى 65 دقيقة، والصفقةُ واحدة: عقدا S&P 500 لليوم نفسِه عند السعر بنقطتين.

القاعدةُ مجمَّدةٌ كما هي (متوسّطُ شمعتين فوق 42 ثمّ تجاوزُ قمّة شمعة القطع، ولونُ CVD أخضر على 30 دقيقة، قبل 12:00). والسؤالُ: أيُّ مصدرٍ يزيد صفقاتٍ رابحةً لا تتكرّر؟
    BARS=<مجلّد الشموع> python3 pattern_more.py
"""
import os
import sys

sys.argv = ["x", "none"]
import numpy as np                              # noqa: E402

import rival_day as D                           # noqa: E402

X = D.X
SRC = [(s, m) for s in ("SPY", "QQQ", "IWM") for m in (3, 6, 13)]


def load(tail):
    V = X.O.vix()
    keys = sorted(V)
    ds, A, C, tot, sg, pv = X.Q.model("SPY" + tail, V, keys)
    n, ix, cl = len(ds), {str(d): j for j, d in enumerate(ds)}, C[:, 77]
    ma = np.array([np.nan if i < 199 else cl[i - 199:i + 1].mean() for i in range(n)])
    own = np.array([i >= 200 and cl[i] >= cl[i - 19:i + 1].max() and cl[i] > ma[i] for i in range(n)])
    fresh = np.array([not own[max(0, i - 5):i].any() for i in range(n)])
    S = {}
    for nm in ("SPY", "QQQ", "IWM"):
        if not os.path.exists(os.path.join(X.O.BARS, nm + tail + ".csv.gz")):
            continue
        qs, T = (ds, A) if nm == "SPY" else X.Q.model(nm + tail, V, keys)[:2]
        Z, la = X.M.bars(T, 6)
        col = X.M.color(Z)[0][la]
        for m in (3, 6, 13):
            g = np.zeros((n, 78), bool)
            for a, b, _ in D.alerts(T, m=m, step=D.STEP[nm]):
                a, b = int(a), int(b)
                j = ix.get(str(qs[a]))
                if j is not None and j >= 205 and D.LO <= b < 30 and col[a, b] > 0 and np.isfinite(sg[j, b]):
                    g[j, b] = True
            S[nm, m] = g
    return dict(ds=ds, A=A, C=C, sg=sg, n=n, S=S, fresh=fresh)


def line(W, g, dear=D.DEAR, more=3.0, wd=2, off=0.0):
    i = np.where(g.any(1))[0]
    k = g[i].argmax(1)
    c, p = X.pair(W["A"], W["C"], W["sg"], i, k, 738.0, wd, off, dear)
    c, p = c + more, p - more
    o = []
    for u in (i < W["n"] // 2, i >= W["n"] // 2):
        o.append(f"{u.sum()}" if u.sum() < 15 else f"{u.sum()} نجح{100 * (p[u] > 0).mean():.0f}٪ {p[u].mean():+.1f}$ t{X.t((p / c)[u]):+.1f}")
    return f"{len(i) / (W['n'] - 205) * 252:.0f}/سنة بنحو {c.mean():.0f}$ · " + " | ".join(o)


def main():
    for tail in ("-old", ""):
        if not os.path.exists(os.path.join(X.O.BARS, "SPY" + tail + ".csv.gz")):
            continue
        W = load(tail)
        S, fr = W["S"], W["fresh"][:, None]
        print(f"══ {W['ds'][205]} ← {W['ds'][-1]} والنصفان عند {W['ds'][W['n'] // 2]} · السوقُ يسعّر {D.DEAR} من حركة نموذجنا وفوقه 3$")
        base = np.zeros((W["n"], 78), bool)
        for q in (("SPY", 6), ("QQQ", 6)):
            base |= S.get(q, False)
        first = base & fr
        print("  المعمولُ به (نصفُ ساعةٍ من SPY أو QQQ، ولا ليلةَ إشارةٍ في خمس جلسات):", line(W, first))
        used = first.any(1)[:, None]
        for q, g in S.items():
            print(f"  {q[0]} على {5 * q[1]} دقيقة: كلُّها {line(W, g)}")
            print(f"      في أيّامٍ جديدةٍ بلا ليلة إشارة: {line(W, g & fr & ~used)}")
        al = np.zeros_like(base)
        for g in S.values():
            al |= g
        for d in (D.DEAR, .86, 1.0):
            print(f"  الكلُّ معاً بلا ليلة إشارة، والسوقُ يسعّر {d}: {line(W, al & fr, d)}")
        rnd = np.random.default_rng(0)
        k = np.where(first.any(1))[0]
        kk = first[k].argmax(1)
        z = [np.mean(X.pair(W["A"], W["C"], W["sg"], j := np.sort(rnd.choice(np.where(W["fresh"] & (np.arange(W["n"]) >= 205) & np.isfinite(W["sg"][:, 15]))[0], len(k), False)), rnd.choice(kk, len(k)), 738.0, 2, 0, D.DEAR)[1]) - 3 for _ in range(300)]
        print(f"  أيّامٌ عشوائيّةٌ بالعدد نفسِه وبالثمن نفسِه: {np.nanmean(z):+.1f}$ للصفقة")


if __name__ == "__main__":
    main()

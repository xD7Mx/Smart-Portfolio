"""‏H236 — كم يدخل في الصفقة كلّما كبر المال؟ (المالك 2026-12-26: «250 ما نقدر ندخل ب5% فقط… لو وصلناه إلى 5000 ننظر إلى 5%… نقلل النسبة كل ما ارتفع رأس المال، علشان نكون مستمرين في السوق»)

    PYTHONPATH=<duckdb> python share_ladder.py <مجلّد المصفوفات> [المبلغ 250]

ليالي القاعدة الأكبر بحجم الخادم وحدّ أمره (‏aim10.py) سنةً كاملةً على ترتيباتٍ مخلوطة: عهدان بعرض SPY الحقيقيّ (‏Philipp D. Dubach، Historic Options Dataset، رخصة MIT)، وثلاثةٌ منذ 1990 بالكلفة
المحسوبة. والسلّمُ حدودٌ من الرصيد وحصّةُ كلٍّ منها؛ وما دون أوّل حدٍّ 85٪ كما كان. ويُقاس: ما تصير إليه 250$، وكم مرّةً تعود دون 500$ بعد أن بلغت 1,000$."""
import sys

import numpy as np

import aim10 as A

# ‏«درجات»: حصّةٌ تنزل عند كلّ حدّ — ومن نزل عن الحدّ بخسارةٍ كبر أمرُه، فسقطت. و‏«مبلغ»: نقاطٌ من (الرصيد، مبلغ الصفقة) وبينها خطٌّ مستقيم، والمبلغُ لا يكبر بعد خسارةٍ أبداً، وحدُّه 85٪ من الرصيد
LADDERS = {"ثابتةٌ 85٪": (), "درجات 500⇐60 · 1000⇐40 · 2500⇐20 · 5000⇐5": ((500, .6), (1000, .4), (2500, .2), (5000, .05)),
           "مبلغ 300@500 · 400@1000 · 500@2500 · 500@10000": [(500, 300), (1000, 400), (2500, 500), (10000, 500)],
           "مبلغ 300@500 · 400@1000 · 750@2500 · 1000@5000 · 1000@10000": [(500, 300), (1000, 400), (2500, 750), (5000, 1000), (10000, 1000)],
           "مبلغ 425@500 · 500@1000 · 750@2500 · 1000@5000 · 1000@10000": [(500, 425), (1000, 500), (2500, 750), (5000, 1000), (10000, 1000)]}
YEAR = 252


def share(lad, worth):
    if isinstance(lad, list):
        return min(.85, float(np.interp(worth, *zip(*lad))) / worth) if worth > 0 else .85
    return next((f for lim, f in reversed(lad) if worth >= lim), .85)


def life(lad, T, N, ix):
    cash, back, p, got = A.B.B0, 0., [A.B.B0], []
    for i in ix:
        free, cash, back = cash, cash + back, 0.
        o = A.fixed(T, i, cash, free, share(lad, cash), -.75) if N[i] else None
        if o:
            z, w, q, cap = o
            ck, vk = T[z][0][w][i], T[z][1][w][i]
            if ck <= 100 * cap + 1e-6:
                cash -= q * (ck + A.SS.FEE)
                back = q * vk
                got.append(vk > ck + A.SS.FEE)
        p.append(cash + back)
    return p, got


def main(paths=250, seed=5):
    last = np.where(np.isfinite(A.L.sg))[0][-1] - 2
    sig = A.G.sig & ~A.FAR
    eras = [("1990–1999 محسوب", A.MODEL, sig, (A.YR < 2000)), ("2000–2009 محسوب", A.MODEL, sig, (A.YR >= 2000) & (A.YR < 2010)), ("2010–2015 محسوب", A.MODEL, sig, (A.YR >= 2010) & (A.YR < 2016)),
            ("2016–10/2022 حقيقيّ", A.REAL, A.L.night & ~A.FAR, (A.YR >= 2016) & (A.R.DD < A.R.CUT)), ("11/2022–2025 حقيقيّ", A.REAL, A.L.night & ~A.FAR, (A.R.DD >= A.R.CUT) & (np.arange(A.n) < last))]
    for lab, T, N, m in eras:
        S = np.where(m & (np.arange(A.n) >= 260))[0]
        print("══", lab, flush=True)
        for nm, lad in LADDERS.items():
            P, g = [], []
            for bl in (21, 63):
                a = np.random.default_rng(seed + bl).choice(S[:-bl], size=(paths, YEAR // bl))
                for ix in (a[:, :, None] + np.arange(bl)).reshape(paths, YEAR):
                    p, x = life(lad, T, N, ix)
                    P.append(p)
                    g += x
            P = np.array(P)
            pk = np.maximum.accumulate(P, 1)
            top = [q for q in P if q.max() >= 1000]
            fell = np.mean([q[np.argmax(q >= 1000):].min() < 500 for q in top]) * 100 if len(top) >= 20 else np.nan
            print(f"  {nm}: نجح {100 * np.mean(g):.0f}٪ · 3 أشهر {np.median(P[:, 63]):.0f} · 6 {np.median(P[:, 126]):.0f} · سنة {np.median(P[:, -1]):.0f} (عُشر {np.quantile(P[:, -1], .1):.0f} · تسعةُ أعشار {np.quantile(P[:, -1], .9):.0f})"
                  f" · بلغ 1000 {100 * len(top) / len(P):.0f}٪ و5000 {100 * (pk[:, -1] >= 5000).mean():.0f}٪ · عاد دون 500 بعد الألف {fell:.0f}٪ · أعمقُ نزول {100 * np.median((1 - P / pk).max(1)):.0f}٪", flush=True)


if __name__ == "__main__":
    main(int(sys.argv[3]) if len(sys.argv) > 3 else 250)

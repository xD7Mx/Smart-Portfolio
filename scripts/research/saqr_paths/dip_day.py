"""‏H216 — شراءُ النزول في اليوم التالي لليلة الإشارة: يرتدّ المؤشّرُ إلى الإغلاق أكثر ممّا يرتدّ في سائر الأيّام؟

وُلدت من ‏cut_loss.py: قطعُ خسارة عقدَي الليلة نهاراً يضرّ، لأنّ أكثر ما قُطع دفع كاملاً عند الإغلاق. فالقاعدةُ المجمَّدةُ قبل امتحانها على 2007–2016:
أوّلُ شمعةٍ (خمس دقائق) قبل 14:00 يغلق فيها المؤشّرُ دون إغلاق أمس بثلاثة أرباع حركته المتوقَّعة، وأمسِ ليلةُ إشارة ⇐ عقدان معاً لليوم نفسِه، يُباع بوتٌ عند السعر ويُشترى الذي تحته، إلى الإغلاق.
السعرُ محسوبٌ كما في ‏cvd_pair.py، وفوقه سنتان للعقدين وعمولةُ 2.29$. والضابطُ: النزولُ نفسُه في سائر الأيّام.
    BARS=<مجلّد الشموع> python dip_day.py        (وعلى الخادم: مهمّة ibkr_measure)
"""
import os
import sys

sys.argv = ["x", "none"]
import numpy as np                              # noqa: E402

import both_old as O                            # noqa: E402
import cvd_pair as P                            # noqa: E402
import quick as Q                               # noqa: E402

FEE, WIDTH = 2.29, 2


def days(name, V, keys):
    ds, A, C, _, sg, pv = Q.model(name, V, keys)
    c, n = C[:, 77], len(ds)
    sig = np.array([i >= 200 and c[i] >= c[i - 199:i + 1].max() and c[i] > c[i - 199:i + 1].mean() for i in range(n)])
    up = np.array([i >= 200 and c[i] > c[i - 199:i + 1].mean() for i in range(n)])
    return ds, A, C, sg, pv, sig, up


def line(nm, x, r, z):
    if len(x) < 6:
        return print(f"    {nm}: {len(x)} يوماً فقط")
    t = lambda a: a.mean() / a.std() * len(a) ** .5                                            # noqa: E731
    print(f"    {nm}: {len(x)} · أغلق فوق سعر الشراء {100 * (z > 0).mean():.0f}٪ (‏t {t(z):+.1f}) · العقدان نجح {100 * (x > 0).mean():.0f}٪ {x.mean():+.1f}$ على {np.median(r):.0f}$ (‏t {t(x):+.1f}) · وأغلى بعشرة سنتات {x.mean() - 10:+.1f}$")


def main():
    V = O.vix()
    keys = sorted(V)
    for name in ("SPY-old", "QQQ-old", "SPY", "QQQ", "IWM", "DIA"):
        if not os.path.exists(os.path.join(O.BARS, name + ".csv.gz")):
            continue
        ds, A, C, sg, pv, sig, up = days(name, V, keys)
        if len(ds) < 400:
            continue
        px, n, yr = {"QQQ": 670.0, "IWM": 266.0, "DIA": 480.0}.get(name[:3], 738.0), len(ds), np.array([d.year for d in ds])
        was, bull = np.r_[False, sig[:-1]], np.r_[False, up[:-1]]
        r = np.log(C / np.r_[np.nan, C[:-1, 77]][:, None]) / (.75 * pv[:, None])                # إلى حركة اليوم المتوقَّعة: ثلاثةُ أرباع مؤشّر الخوف
        ok = np.arange(n) >= 200
        print(f"══ {name} · {ds[200]} ← {ds[-1]} · أيّامٌ بعد إشارة {was[200:].sum()}")
        for q in (.5, .75, 1.0):
            m = r <= -q
            m[:, 0], m[:, 54:] = False, False
            i = np.where(m.any(1) & ok)[0]
            k = m[i].argmax(1)
            z = np.log(C[i, 77] / A[i, k + 1, 0]) / sg[i, k]
            g = px / A[i, k + 1, 0]
            K = np.full(len(i), round(px))
            cost = 100 * (P.opt(np.full(len(i), px), K - WIDTH, sg[i, k], True) - P.opt(np.full(len(i), px), K, sg[i, k], True) + .02) + FEE
            pay = 100 * np.clip(g * C[i, 77] - K + WIDTH, 0, WIDTH)
            print(f"  نزولٌ {q} من حركة اليوم")
            for nm, w in (("بعد ليلة إشارة", was[i]), ("فوق متوسّط 200 بلا إشارة", ~was[i] & bull[i]), ("تحته", ~was[i] & ~bull[i])):
                line(nm, (pay - cost)[w], cost[w], z[w])
            if q == .75:
                w = was[i]
                print("    بالسنة " + " ".join(f"{y}:{(pay - cost)[w & (yr[i] == y)].mean():+.0f}$({(w & (yr[i] == y)).sum()})" for y in np.unique(yr[i][w])))


if __name__ == "__main__":
    main()

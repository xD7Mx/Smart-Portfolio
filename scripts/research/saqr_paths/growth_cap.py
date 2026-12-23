"""‏H108: أعلى نموٍّ ممكنٍ من كلّ عقود S&P 500 لليوم التالي معاً (17 مسافةً للكول ومثلُها للبوت) في ليالي القوّة.

أوزانٌ مثلى للنموّ (كوفر): مرّةً بنتائجَ معروفةٍ مسبقاً — فهي سقفٌ لا يُجاوَز — ومرّةً ممّا سبق كلَّ سنةٍ وحدَه.
وبعده جدولُ الحصّة: نموُّ عقد الصعود وحده عند ‎−0.8 وأعمقُ هبوطه لكلّ حصّةٍ من المحفظة.
التشغيل: python growth_cap.py [زيادةُ ثمن العقد بالدولار]   (بيانات data/daily كما في range_daily)
"""
import sys

import numpy as np

import range_daily as R

F, FEE, SKEW, LAMBDA = 740.0, 0.18, 0.9, -0.10
Z = np.round(np.arange(-1.6, 1.61, 0.2), 1)


def best(x, steps=1500):
    w = np.full(x.shape[1], 1 / x.shape[1])
    for _ in range(steps):
        w = w * (x / (x @ w)[:, None]).mean(0)
        w /= w.sum()
    return w


def main(add=0.0):
    d = R.Days()
    day = np.array([str(x) for x in d.d])
    ix = np.where((day >= "2012") & ~np.isnan(d.x1) & ~np.isnan(d.v1) & d.sig)[0]
    x = np.ones((len(ix), 1 + 2 * len(Z)))
    for a, i in enumerate(ix):
        sg = d.v1[i] / 100 / 252 ** 0.5
        s = F * np.exp(d.x1[i])
        for b, z in enumerate(Z):
            k = round(F * np.exp(z * sg) * 2) / 2
            for o, r in ((1, "C"), (1 + len(Z), "P")):
                c = R.ask(F, k, SKEW * sg, LAMBDA, r) * 100
                x[a, o + b] = (100.0 if (s >= k) == (r == "C") else 0.0) / (c + FEE + add) if 2 < c < 98 else 0.0
    yr = np.array([int(day[i][:4]) for i in ix])
    weekly = lambda g, years: np.exp(np.log(np.maximum(g, 1e-9)).sum() / years / 52) - 1
    top = weekly(x @ best(x), 14.97)
    seen = [x[yr == y] @ best(x[yr < y]) for y in range(2016, 2027)]
    past = weekly(np.concatenate(seen), 10.97)
    print(f"ليالي القوّة {len(ix)} · زيادةُ الثمن {add:+.0f}$ · سقفٌ بنتائجَ معروفة {top:+.1%} في الأسبوع · بما سبق وحدَه (2016–2026) {past:+.1%}")
    sizes(x[:, 1 + list(Z).index(-0.8)] - 1, np.array([str(R.dt.date.fromisoformat(day[i]).isocalendar()[:2]) for i in ix]))


def sizes(r, week, weeks=782):
    for f in (.1, .2, .3, .43, .5, .7):
        g = np.cumprod(1 + f * r)
        w = np.array([np.prod(1 + f * r[week == k]) - 1 for k in sorted(set(week))])
        print(f"حصّة {f:.0%}: {g[-1] ** (1 / weeks) - 1:+.1%} في الأسبوع · أعمقُ هبوط {(1 - g / np.maximum.accumulate(g)).max():.0%} · أفضلُ أسبوع {w.max():+.0%} وأسوأُه {w.min():+.0%} · بلغ ‎+30٪ {(w >= .3).sum()} من {weeks}")


if __name__ == "__main__":
    main(float(sys.argv[1]) if len(sys.argv) > 1 else 0.0)

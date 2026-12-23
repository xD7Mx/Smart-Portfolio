"""‏H124 — فارقُ البوت على XSP لأجل الغد (بيعُ K وشراءُ K−w): ربحُه بعد العمولة الحقيقية في كلّ نوع ليالٍ، 1990–2012 و2013–2026.

    python put_spread.py          # كلُّ الليالي بأنواعها، عرضُ نقطةٍ ونقطتين وخمس
    python put_spread.py fit      # ليالي القوّة وحدها: أيُّ بُعدٍ وعرضٍ أفضل، بعمولتَي 2.2$ و4.58$
    python put_spread.py condor   # ‏H132: ومعه عقدا كولٍ فوق السعر على الضمان نفسِه — بميلَين لتقلّب الكول، لأنّ ثمنَه لم يُقس بعد
    python put_spread.py rule     # ‏D1139 · ‏D1143 · ‏H133: ليلةُ القوّة بحدودٍ من −0.8 إلى −0.3 بوحدة الخادم، والثاني ليلةَ ينزل VIX ‏5٪

السعرُ محسوبٌ من VIX1D بانحرافٍ قيس على أسعار الوسيط (2026-12-21 إلى 2026-12-23)، وفوقه 1.2 سنت: ما بين العرض المقروء والوسط."""
import math
import sys

import numpy as np
import range_daily as R

cdf = np.vectorize(lambda x: 0.5 * (1 + math.erf(x / math.sqrt(2))), otypes=[float])
D = R.Days(); n = D.n; F = 733.0
u = D.v1 / 100 / math.sqrt(252); s0 = .9 * u; slope = -.10
Ks = np.arange(700, 741).astype(float)
m = np.clip(np.log(Ks[None, :] / F) / s0[:, None], -2.5, 2.5); s = s0[:, None] * np.maximum(1 + slope * m, .3)
d = np.log(F / Ks[None, :]) / s + s / 2
P = Ks[None, :] * cdf(s - d) - F * cdf(-d)               # بوتُ كلّ حدّ
E = F * np.exp(D.x1)
sm = lambda x, k: np.r_[np.full(k - 1, np.nan), np.convolve(x, np.ones(k) / k, "valid")]
c = D.c; ret = np.r_[np.nan, np.log(c[1:] / c[:-1])]; z1 = ret / np.r_[np.nan, u[:-1]]
up = np.r_[0, np.maximum(np.diff(c), 0)]; dn = np.r_[0, np.maximum(-np.diff(c), 0)]
def ema(x, a):
    y = np.zeros(len(x)); y[0] = x[0]
    for i in range(1, len(x)): y[i] = y[i - 1] + a * (x[i] - y[i - 1])
    return y
rsi2 = 100 * ema(up, .5) / np.maximum(ema(up, .5) + ema(dn, .5), 1e-9)
ma = D.ma; ok = D.base & ~np.isnan(D.x1); ab = c > ma
lo5 = R.roll(c, 5, np.min); hi20 = R.roll(c, 20, np.max); hi5 = R.roll(c, 5, np.max)
term = D.v1 / D.v9; t2 = D.v9 / D.vix
pos = (c - D.l) / np.maximum(D.h - D.l, 1e-9)
dd = c / hi20 - 1
N = {"كلّ الليالي": ok, "القوّة": ok & D.sig, "هبوطُ اليوم ≥1 وحدة فوق 200": ok & ab & (z1 <= -1), "هبوطُ اليوم ≥1.5 فوق 200": ok & ab & (z1 <= -1.5), "هبوطُ اليوم ≥1 تحت 200": ok & ~ab & (z1 <= -1),
     "‏RSI2 < 10 فوق 200": ok & ab & (rsi2 < 10), "‏RSI2 < 5 فوق 200": ok & ab & (rsi2 < 5), "أدنى إغلاقٍ في 5 فوق 200": ok & ab & (c <= lo5), "بعد 20 جلسة: هبوط 3٪+ فوق 200": ok & ab & (dd <= -.03),
     "خوفُ الغد فوق خوف الأسبوع (v1>v9)": ok & (term > 1), "وفوق 200": ok & ab & (term > 1), "خوفُ الأسبوع فوق الشهر (v9>vix)": ok & ab & (t2 > 1), "إغلاقٌ عند القاع بعد هبوط": ok & ab & (z1 < -.5) & (pos < .15),
     "صعودٌ ≥1 وحدة فوق 200": ok & ab & (z1 >= 1), "صعودٌ ≥1 تحت 200": ok & ~ab & (z1 >= 1), "أعلى 5 لا أعلى 200": ok & ab & (c >= hi5) & ~D.sig, "تحت 200 كلّها": ok & ~ab}
def run(day, z, w, cost=.012):
    k = np.floor(F * np.exp(z * u) + 1e-9); i = np.where(day & (k >= 701 + w) & (k <= 740))[0]; kk = k[i].astype(int)
    cr = P[i, kk - 700] - P[i, kk - 700 - w] - cost; loss = np.clip(kk - E[i], 0, w)
    return i, 100 * cr, 100 * (cr - loss), loss


def fit():
    sig = N["القوّة"]
    for com in (2.2, 4.58):
        print(f"══ العمولة {com}$ للصفقة")
        for w in (1, 2, 3, 5):
            for z in (-.5, -.6, -.7, -.8, -.9, -1.0):
                i, cr, pl, _ = run(sig, z, w, cost=.015 - .007 * min(w, 1.5))
                pl, new, risk = pl - com, D.yr[i] >= 2013, (100 * w - cr + com).mean()
                f = lambda a: a.mean() / a.std(ddof=1) * len(a) ** .5   # noqa: E731
                print(f"  عرض {w} بُعد {z}: نجاح {np.mean(pl > 0) * 100:.0f}|{np.mean(pl[new] > 0) * 100:.0f}% · مخاطرة {risk:.0f}$ · ربح {pl.mean():+.1f}|{pl[new].mean():+.1f}$ (t {f(pl):.1f}|{f(pl[new]):.1f})")


def rule():
    """بوحدة الخادم: ‏0.9×VIX1D (‏saqr_range.VOL_K) — وكان القياسُ قبل ‏D1143 بـVIX1D كاملاً، فكُتب في الشاشة نجاحُ حدٍّ أبعدَ ممّا يشتريه صقر (92٪ بدل 91٪)."""
    sig, hot = N["القوّة"], np.r_[np.nan, D.vix[1:] / D.vix[:-1] - 1] <= -.05
    for a, b in ((.8, .7), (.6, .5), (.5, .4), (.4, .3), (.3, .2)):
        for com, w in ((2.4, 1), (2.4, 3), (2.29, 1)):
            k = np.floor(F * np.exp(np.where(hot, -b, -a) * s0) + 1e-9); i = np.where(sig & (k >= 701 + w) & (k <= 740))[0]; kk = k[i].astype(int)
            cost = 100 * w - 100 * (P[i, kk - 700] - P[i, kk - 700 - w]) + (1.2 if w > 1 else .8) + com
            pl = 100 * w - cost - 100 * np.clip(kk - E[i], 0, w)
            for nm, g in (("منذ 1991", D.yr[i] > 0), ("قبل 2013", D.yr[i] < 2013), ("منذ 2013", D.yr[i] >= 2013), ("منذ 2023", D.yr[i] >= 2023)):
                x = pl[g]
                print(f"−{a}/−{b} عمولة {com}$ عرض {w} {nm}: {len(x)} ليلة، نجح {100 * np.mean(x > 0):.1f}%، الكلفة {cost[g].mean():.0f}$، الربح {x.mean():+.2f}$ ({100 * x.sum() / cost[g].sum():+.1f}%، ‏t {x.mean() / x.std(ddof=1) * len(x) ** .5:.1f}) · الرابحة {x[x > 0].mean():+.1f}$ والخاسرة {x[x <= 0].mean():+.1f}$")


def condor(w=3, com=2.4, half=1.2):
    hot = np.r_[np.nan, D.vix[1:] / D.vix[:-1] - 1] <= -.05
    X = np.arange(690, 790).astype(float); q = np.clip(np.log(X[None, :] / F) / s0[:, None], -2.5, 2.5)
    for nm, day, zd in (("القوّة", N["القوّة"], np.where(hot, -.7, -.8)), ("سائرُ الليالي", ok & ~N["القوّة"], np.full(n, -.8))):
        for up_slope in (-.10, -.25):
            v = s0[:, None] * np.maximum(1 + np.where(q < 0, slope, up_slope) * q, .3); e = np.log(F / X[None, :]) / v + v / 2
            put = X[None, :] * cdf(v - e) - F * cdf(-e); call = put + F - X[None, :]
            a, o = np.floor(F * np.exp(zd * u) + 1e-9), []
            for zu in (None, .8, 1.0, 1.2, 1.5, 1.8):
                b = np.ceil(F * np.exp((zu or 1) * u) - 1e-9); i = np.where(day & (a >= 691 + w) & (a <= 770) & (b <= 788 - w))[0]; ka, kb = a[i].astype(int) - 690, b[i].astype(int) - 690
                cr = 100 * (put[i, ka] - put[i, ka - w]) - half - com; loss = 100 * np.clip(a[i] - E[i], 0, w)
                if zu:
                    cr = cr + 100 * (call[i, kb] - call[i, kb + w]) - half - com; loss = loss + 100 * np.clip(E[i] - b[i], 0, w)
                pl, g = cr - loss, D.yr[i] >= 2013
                o.append(f"{'بوتٌ وحده' if zu is None else zu}: {100 * np.mean(pl[g] > 0):.0f}% {pl[~g].mean():+.1f}|{pl[g].mean():+.1f}$ (لكلّ مئةٍ {100 * pl[g].sum() / (100 * w - cr[g]).sum():+.1f}$)")
            print(f"{nm} · ميلُ الكول {up_slope}: " + " · ".join(o))


if sys.argv[1:] == ["condor"]:
    condor()
elif sys.argv[1:] == ["fit"]:
    fit()
elif sys.argv[1:] == ["rule"]:
    rule()
elif __name__ == "__main__":
    for w, com in ((1, 2.2), (2, 2.2), (5, 2.2)):
        print(f"══ عرضٌ {w} نقطة · العمولة {com}$ وفوقها 1.2$ فوق الوسط")
        for nm, day in N.items():
            o = []
            for z in (-.5, -.8, -1.1):
                i, cr, pl, loss = run(day, z, w); pl = pl - com
                e = [pl[(D.yr[i] >= a) & (D.yr[i] <= b)] for a, b in ((1990, 2012), (2013, 2026))]
                t = [x.mean() / x.std(ddof=1) * len(x) ** .5 if len(x) > 20 else float("nan") for x in e]
                risk = (100 * w - cr).mean()
                o.append(f"{z}: فوز {np.mean(pl>0)*100:.0f}% من {risk:.0f}$ {e[0].mean():+.1f}|{e[1].mean():+.1f}$ (t {t[0]:.1f}|{t[1]:.1f})")
            print(f"  {nm} ({int(day.sum())} · {int((day&(D.yr>=2013)).sum()/14)}/سنة)", " · ".join(o))

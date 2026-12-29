"""‏H277 — كم مرّةً يشتري النمطُ في السنة والأسبوع إن جُمعت ليلةُ الإشارة وما بعد الهبوط الثالث والارتدادُ بالأسهم، وكم ينجح كلٌّ منها؟

    BARS=<مجلّد الشموع> python regular.py [weak]        weak: ليلةُ التراجع بقوّة السوق دون 30 (‏H288) بدل ثالث إغلاقٍ هابط؛ ومعه DOLT وPYTHONPATH كما في company_flow/pullback_company.py

إغلاقاتُ المؤشّر اليوميّة ومستوى الحدّ مقدَّرٌ من ‏VIX، والارتدادُ بقاعدته كما تعمل (‏rebound_daily.sim). ونسبُ ليالي العقد من إغلاق المؤشّر لا من ثمن العقد — وثمنُه في ‏steady_nights.py."""
import datetime as dt
import math
import os
import sys

import numpy as np

import rebound_daily as R

day = dt.date.fromisoformat
d, c, _ = R.load("GSPC")
n, ma = len(d), R.sma(c, 200)
vix = dict(zip(*R.load("VIX")[:2]))
move = np.array([.9 * .9 * vix.get(x, np.nan) / 100 / math.sqrt(252) for x in d])
far = np.r_[[(day(b) - day(a)).days >= 4 for a, b in zip(d, d[1:])], False]
high = np.array([i >= 19 and c[i] >= c[i - 19:i + 1].max() for i in range(n)])
run = np.zeros(n, int)
for i in range(1, n):
    run[i] = run[i - 1] + 1 if c[i] < c[i - 1] else 0
SIG = high & (c > ma) & ~far
DIP = (run >= 3) & (c > ma) & ~SIG & ~far
if "weak" in sys.argv:
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "company_flow"))
    import pullback_company as PC
    st = PC.nights()
    DIP = np.array([st.get((day(x) - dt.date(1970, 1, 1)).days, 99.) < 30 for x in d]) & (c > ma) & ~SIG & ~far
nxt = np.r_[np.log(c[1:] / c[:-1]), np.nan]
Q, S = R.prep("QQQ"), R.prep("SPY")
week = [day(x).isocalendar()[:2] for x in d]
ok = lambda m: 100 * np.mean(nxt[m] > -move[m])                       # noqa: E731

for a, b in (("2016-10", "2022-11"), ("2022-11", "2026"), ("2026", "2027")):
    k = np.array([a <= x < b for x in d]) & np.isfinite(move) & np.isfinite(nxt)
    yr, T = k.sum() / 252, R.sim(867, [(Q, 54.), (S, 123.)], a, b)[1]           # صفقةُ الارتداد: يومُ البيع أوّلاً والربحُ ثالثاً ويومُ الشراء رابعاً
    on = {x for t in T for x in d if t[3] <= x <= t[0]}
    ix = np.where(k)[0]
    all_w = {week[i] for i in ix}
    share = lambda f: 100 * len({week[i] for i in ix if f(i)}) / len(all_w)      # noqa: E731
    got = {t[3] for t in T}
    buy = SIG | DIP
    open_ = buy | np.r_[False, buy[:-1]]                                         # عقدُ الليلة مركزٌ مفتوحٌ إلى إغلاق الغد
    print(f"{a} إلى {b}: في السنة — إشارة {(k & SIG).sum() / yr:.0f} (فوق الحدّ {ok(k & SIG):.0f}٪) · بعد الهبوط الثالث {(k & DIP).sum() / yr:.0f} ({ok(k & DIP):.0f}٪) · ارتداد {len(T) / yr:.0f} (رابحٌ {100 * np.mean([t[2] > 0 for t in T]):.0f}٪ بمتوسّط {100 * np.mean([t[2] for t in T]):+.1f}٪) · الكلّ {((k & (SIG | DIP)).sum() + len(T)) / yr:.0f}")
    print(f"    أسابيعُ فيها شراء: الإشارة {share(lambda i: SIG[i]):.0f}٪ · ومعها الهبوطُ الثالث {share(lambda i: SIG[i] or DIP[i]):.0f}٪ · ومعهما الارتداد {share(lambda i: SIG[i] or DIP[i] or d[i] in got):.0f}٪ · أيّامٌ فيها شراءٌ أو مركزٌ مفتوح {100 * np.mean([bool(open_[i] or d[i] in on) for i in ix]):.0f}٪، وبالعقود وحدها {100 * open_[ix].mean():.0f}٪ (والإشارةُ وحدها {100 * (SIG | np.r_[False, SIG[:-1]])[ix].mean():.0f}٪)")

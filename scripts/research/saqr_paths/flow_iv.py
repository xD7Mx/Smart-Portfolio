"""‏H206 — حين يتحرّك السهمُ 2٪ فأكثر ويتهافت الناسُ على عقوده (يرتفع تقلّبُه المسعَّر لحظتَها)، أيربح شراءُ عقده؟ ثلاثُ سنواتٍ بالساعة.

شرطُ الرادار هو المالُ الداخلُ في العقد، ولا تاريخَ له إلا أيّاماً. وأثرُه في السوق له تاريخ: التهافتُ على العقود يرفع تقلّبَ السهم المسعَّر. فيُقاس به على سنين.
البيانات من ‏scripts/ops/ibkr_radar_hist.py iv: السهمُ (‏S) وتقلّبُه المسعَّر لثلاثين يوماً (‏I) كلَّ ساعة. الدخولُ عند نهاية أوّل ساعةٍ يبلغ فيها السهمُ الحركة، بين
10:30 و15:00. والعقدُ محسوبٌ بالتقلّب المسعَّر في ساعته دخولاً وخروجاً، بنصف فرقٍ 2.5٪ وعمولة 2.29$ لكلّ أمر، ولا يعلو ثمنُه 3.5$.

    python flow_iv.py [ملفّ ivh.csv.gz]
"""
import collections
import datetime as dt
import gzip
import math
import os
import sys
from array import array
from zoneinfo import ZoneInfo

import numpy as np

NY, HALF, FEE = ZoneInfo("America/New_York"), .025, .0229
P = next(p for p in (sys.argv[1:] + ["/d/ivh.csv.gz", "/d/ivh-try.csv.gz"]) if os.path.exists(p))
raw = {"S": {}, "I": {}}
for i, ln in enumerate(gzip.open(P, "rt")):
    if i:
        k, s, _, _, _, t, o, h, l, c, _ = ln.rstrip("\n").split(",")
        raw[k].setdefault(s, array("d")).extend((float(t), float(o), float(h), float(l), float(c)))


def N(x):
    x = np.asarray(x, float)
    return .5 * (1 + np.vectorize(math.erf, otypes=[float])(x / 2 ** .5))


def price(S, K, T, v, call):
    w = v * np.sqrt(np.maximum(T, 1e-6))
    d = np.log(S / K) / w + w / 2
    p = S * N(d) - K * N(d - w)
    return p if call else p - S + K


DAY0 = dt.date(1970, 1, 1)
EV, D = [], {}
for s, a in raw["S"].items():
    if s not in raw["I"]:
        continue
    x = np.frombuffer(a).reshape(-1, 5)
    x = x[np.unique(x[:, 0], return_index=True)[1]]
    y = np.frombuffer(raw["I"][s]).reshape(-1, 5)
    y = y[np.unique(y[:, 0], return_index=True)[1]]
    _, i, j = np.intersect1d(x[:, 0], y[:, 0], return_indices=True)
    x, v = x[i], y[j][:, 4]
    z = [dt.datetime.fromtimestamp(t, NY) for t in x[:, 0]]
    day = np.array([(q.date() - DAY0).days for q in z])
    at = np.array([q.hour * 60 + q.minute for q in z])
    end = np.r_[np.where(day[1:] == day[:-1], at[1:], 960), 960]             # نهايةُ الساعة بدايةُ التي تليها، وآخرُها الإغلاق
    c2 = x[:, 1:5].mean(1)
    ho = np.empty(len(x))
    ho[0] = (x[0, 1] + x[0, 4]) / 2
    for n in range(1, len(x)):
        ho[n] = (ho[n - 1] + c2[n - 1]) / 2
    D[s] = (day, end, x[:, 4], v, np.sign(c2 - ho))
    first = np.r_[True, day[1:] != day[:-1]]
    pc, pv = np.full(len(x), np.nan), np.full(len(x), np.nan)
    last = None
    for n in range(len(x)):
        if first[n] and n:
            last = n - 1
        if last is not None:
            pc[n], pv[n] = x[last, 4], v[last]
    seen = set()
    for n in np.where((end >= 630) & (end <= 900) & (np.abs(x[:, 4] / pc - 1) >= .02) & (v > .05) & (pv > .05))[0]:
        if day[n] not in seen:
            seen.add(day[n])
            EV.append((day[n], end[n], s, n, 100 * (x[n, 4] / pc[n] - 1), 100 * (v[n] / pv[n] - 1)))
EV.sort()
print(f"{os.path.basename(P)} · أسهم {len(D)} · حركاتٌ {len(EV)} من {DAY0 + dt.timedelta(int(EV[0][0]))} إلى {DAY0 + dt.timedelta(int(EV[-1][0]))}")
q = np.array([e[5] for e in EV])
print("تغيّرُ التقلّب المسعَّر لحظةَ الحركة (٪): " + " · ".join(f"{p}٪ {np.percentile(q, p):+.1f}" for p in (5, 25, 50, 75, 95)))


def trade(e, off, least):
    """عوائدُ (‏run · x2 · إغلاقُ اليوم · الغد) من الثمن، وحركةُ السهم في الجهة إلى إغلاق اليوم والغد وثلاث."""
    d0, _, s, n, mv, _ = e
    day, end, px, v, ha = D[s]
    sg = 1 if mv > 0 else -1
    K = px[n] * (1 + sg * off)
    ex = d0 + (1 - d0) % 7                                         # الجمعةُ القادمة (‏1970-01-02 جمعة)
    while ex - d0 < least:
        ex += 7
    m = np.searchsorted(day, ex, side="right")
    if day[-1] < ex:
        return None
    w = slice(n, m)
    T = np.maximum(ex - day[w] + (960 - end[w]) / 1440, 0) / 365
    p = price(px[w], K, T, v[w], sg > 0)
    if not .15 <= p[0] <= 3.5:
        return None
    h = np.maximum(.015, HALF * p)
    buy, bid = p[0] + h[0] + FEE, np.maximum(p - h, 0) - FEE
    run, r = False, max(bid[-1], 0)
    for i in range(1, len(p) - 1):
        run = run or p[i] >= 1.5 * p[0]
        if run and ha[w][i] * sg < 0:
            r = bid[i + 1]
            break
    hit = np.where(p[1:] - h[1:] >= 2 * buy)[0]
    x2 = bid[1 + hit[0]] if len(hit) else max(bid[-1], 0)
    dd = day[w]
    u = np.unique(dd)
    at = [np.where(dd == u[min(k, len(u) - 1)])[0][-1] for k in (0, 1, 3)]
    return [r / buy - 1, x2 / buy - 1, bid[at[0]] / buy - 1, bid[at[1]] / buy - 1] + [100 * sg * (px[w][a] / px[n] - 1) for a in at]


NAMES = ("run", "x2", "day", "d1")


def table(nm, ok, n=3, off=.03, least=3, side=0):
    out, d, k = [], None, 0
    for e in EV:
        if e[0] != d:
            d, k = e[0], 0
        if k >= n or not ok(e) or side * e[4] < 0:
            continue
        x = trade(e, off, least)
        if x is not None:
            k += 1
            out.append([e[0]] + x)
    if len(out) < 20:
        print(f"  {nm}: {len(out)} عقداً")
        return
    a = np.array(out)
    yr = np.array([(DAY0 + dt.timedelta(int(x))).year for x in a[:, 0]])
    o = []
    for y in np.unique(yr):
        z = a[yr == y]
        o.append(f"{y} ({len(z)}): " + " ".join(f"{m} {100 * (z[:, i + 1] > 0).mean():.0f}/{100 * z[:, i + 1].mean():+.0f}" for i, m in enumerate(NAMES)))
    ts = []
    for i in range(7):
        by = collections.defaultdict(list)
        for x in a:
            by[x[0]].append(x[i + 1])
        g = np.array([np.mean(b) for b in by.values()])
        ts.append(g.mean() / g.std() * len(g) ** .5)
    print(f"  {nm}: " + " | ".join(o) + " | t " + " ".join(f"{t:+.1f}" for t in ts[:4]) + f" | السهمُ {a[:, 5].mean():+.2f} {a[:, 6].mean():+.2f} {a[:, 7].mean():+.2f}٪ (t " + " ".join(f"{t:+.1f}" for t in ts[4:]) + ")")


print("لكلّ سنة (عددُ العقود): المخرجُ نجاح/متوسّط٪ — ثمّ t بالأيّام للمخارج الأربعة، وحركةُ السهم في الجهة إلى إغلاق اليوم والغد وثلاث")
CUTS = np.percentile(q, (20, 50, 80, 95))
for side, w in ((0, "الجهتان"), (1, "كول"), (-1, "بوت")):
    print("—", w)
    qs = np.array([e[5] for e in EV if side * e[4] >= 0])
    lo, mid, hi, top = np.percentile(qs, (20, 50, 80, 95))
    table("كلُّ حركة، أوّلُ ثلاث", lambda e: True, side=side)
    table("تقلّبٌ هابط (أدنى خُمس)", lambda e: e[5] <= lo, 99, side=side)
    table("وسط", lambda e: lo < e[5] < hi, 99, side=side)
    table("تهافت (أعلى خُمس)", lambda e: e[5] >= hi, 99, side=side)
    table("تهافتٌ شديد (أعلى 5٪)", lambda e: e[5] >= top, 99, side=side)
    table("تهافتٌ وحركةٌ دون 4٪", lambda e: e[5] >= hi and abs(e[4]) < 4, 99, side=side)
    table("تهافت، أوّلُ ثلاث، أبعد 6٪", lambda e: e[5] >= hi, 3, .06, side=side)
    table("تهافت، أسبوعان", lambda e: e[5] >= hi, 3, .03, 8, side=side)

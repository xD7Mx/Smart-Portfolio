"""‏D1098 · محرّكا QQQ في حسابٍ واحدٍ بأسعارهما الحقيقيّة داخل اليوم (2017–2026) — القاعدتان منشورتان ومجمَّدتان:

  «الارتداد» (‏TPS، ‏Connors & Alvarez، «High Probability ETF Trading»، 2009): QQQ فوق متوسّط 200 يوم وRSI(2) دون 25 يومين متتاليين ⇐ شراءُ
     10٪ من الخطّة، ثمّ 20٪ ثمّ 30٪ ثمّ 40٪ كلّما أغلق دون آخر شراء، والخروجُ كلُّه متى صار RSI(2) فوق 70. يُقرَّر بسعر 15:50 ويُنفَّذ 15:55 بـTQQQ.
  «الزخم اليوميّ» (‏noise_live.py، ‏Zarattini · Aziz · Barbon، 2024): بما بقي من الرصيد، بـTQQQ وSQQQ، ولا مبيت.
عمولةُ IBKR بحدّها الأدنى لكلّ أمر، ونصفُ الفارق جزءٌ من عشرة آلاف، والتنفيذُ متأخّرٌ خمسَ دقائق. يُشغَّل على الخادم: ‏ibkr_measure two_engines.py
"""
import csv
import datetime as dt
import gzip
import os
from zoneinfo import ZoneInfo

import numpy as np

DIR, NY, W, HALF = os.environ.get("DATA", "/d"), ZoneInfo("America/New_York"), (.1, .2, .3, .4), 1e-4


def load(sym):
    out = {}
    with gzip.open(os.path.join(DIR, f"{sym}.csv.gz"), "rt") as f:
        for r in csv.DictReader(f):
            t = dt.datetime.fromtimestamp(int(r["t"]), dt.timezone.utc).astimezone(NY); m = t.hour * 60 + t.minute
            if 570 <= m < 960:
                out.setdefault(t.date().isoformat(), []).append((m, float(r["o"]), float(r["h"]), float(r["l"]), float(r["c"]), float(r["v"]), float(r["vwap"] or r["c"])))
    return {d: np.array(sorted(v)) for d, v in out.items()}


def tstat(a):
    a = np.asarray(a, float); return a.mean() / (a.std(ddof=1) / np.sqrt(len(a))) if len(a) > 2 and a.std() > 0 else float("nan")


Q, L, S = load("QQQ"), load("TQQQ"), load("SQQQ")
DS = [d for d in sorted(Q) if d in L and d in S]
CL = np.array([Q[d][-1, 4] for d in DS])
G = np.zeros(len(DS)); D_ = np.zeros(len(DS))
for i in range(1, len(DS)):
    ch = CL[i] - CL[i - 1]; G[i], D_[i] = (G[i - 1] + max(ch, 0)) / 2, (D_[i - 1] + max(-ch, 0)) / 2
R2 = np.where(D_ > 0, 100 - 100 / (1 + G / np.where(D_ > 0, D_, 1)), 100.0)


def at(B, m):
    k = np.where(B[:, 0] == m - 5)[0]
    return B[k[0], 4] if len(k) else None


def noise_trades(i, hist):
    """صفقاتُ الزخم لليوم ‏i: [(عائدُ الصندوق بعد نصف الفارق)] — القرارُ من QQQ والتنفيذُ بعد خمس دقائق."""
    d = DS[i]; B = Q[d]
    if len(B) < 70 or i <= 14:
        return []
    ko = {int(m) + 5: k for k, m in enumerate(B[:, 0])}; op, pc = B[0, 1], CL[i - 1]
    vw = np.cumsum(B[:, 6] * B[:, 5]) / np.maximum(np.cumsum(B[:, 5]), 1); prev = [x for x in range(i - 1, max(i - 22, -1), -1) if len(Q[DS[x]]) >= 70][:14]
    pos, ent, tr = 0, 0, []
    for m in range(600, 960, 30):
        k = ko.get(m); s = [hist[x][m] for x in prev if m in hist[x]]
        if k is None or len(s) < 12:
            continue
        sg, p = float(np.mean(s)), B[k, 4]; up, lo = max(op, pc) * (1 + sg), min(op, pc) * (1 - sg)
        if (pos > 0 and p < max(up, vw[k])) or (pos < 0 and p > min(lo, vw[k])):
            tr.append((ent, m, pos)); pos = 0
        if pos == 0:
            pos, ent = (1 if p > up else -1 if p < lo else 0), m
    if pos:
        tr.append((ent, 960, pos))
    out = []
    for a, z, side in tr:
        E = L[d] if side > 0 else S[d]; x, y = at(E, min(a + 5, 960)), (E[-1, 4] if z == 960 else at(E, min(z + 5, 960)))
        if x and y:
            out.append(y / x * (1 - HALF) / (1 + HALF) - 1)
    return out


HIST = [{int(m) + 5: abs(c / Q[d][0, 1] - 1) for m, c in zip(Q[d][:, 0], Q[d][:, 4])} for d in DS]
NT = [noise_trades(i, HIST) for i in range(len(DS))]


def sim(bal0, fee, dip=True, mom=True, plan=1.0, share=1.0, one=False):
    """‏share حصّةُ الزخم من الرصيد الحرّ · ‏one صفقةُ زخمٍ واحدةٌ في اليوم (حسابٌ نقديّ)."""
    cash, u, n, last, cost, target = float(bal0), 0.0, 0, 0.0, 0.0, 0.0; E, D, deals, mt, paid = [], [], [], [], 0.0
    c_ = lambda v: max(fee, 0.0035 * v / 60)                          # noqa: E731
    for i in range(205, len(DS)):
        d = DS[i]; T = L[d]
        if mom:
            for r in (NT[i][:1] if one else NT[i]):
                x = cash * share
                if x < 60:
                    break
                k = 2 * c_(x); cash += x * r - k; paid += k; mt.append(x * r - k)
        px, p50, p55 = T[-1, 4], at(Q[d], 950), at(T, 955)
        if dip and p50 and p55:
            ch = p50 - CL[i - 1]; g, l = (G[i - 1] + max(ch, 0)) / 2, (D_[i - 1] + max(-ch, 0)) / 2; r = 100.0 if l == 0 else 100 - 100 / (1 + g / l)
            up = p50 > (CL[i - 199:i].sum() + p50) / 200
            if n and r > 70:
                v = u * p55 * (1 - HALF); k = c_(v); cash += v - k; paid += k; deals.append((d, v - k - cost)); u, n, cost = 0.0, 0, 0.0
            elif (n == 0 and up and r < 25 and R2[i - 1] < 25) or (0 < n < 4 and p50 < last):
                if n == 0:
                    target = (cash + u * p55) * plan
                v = min(target * W[n], cash - fee)
                if v >= 50:
                    k = c_(v); cash -= v + k; paid += k; u += v * (1 - HALF) / p55; cost += v + k
                n += 1; last = p50
        E.append(cash + u * px); D.append(d)
        if E[-1] < bal0 * 0.1:
            break
    return np.array(D), np.array(E), deals, mt, paid


def say(name, bal0, res):
    D, E, deals, mt, paid = res; r = np.diff(np.insert(E, 0, bal0)) / np.insert(E, 0, bal0)[:-1]; y = len(E) / 252; dd = (E / np.maximum.accumulate(E) - 1).min(); mo, q, yr = {}, {}, {}
    for d, x in zip(D, r):
        mo.setdefault(d[:7], []).append(x); yr.setdefault(d[:4], []).append(x); q.setdefault(d[:4] + str((int(d[5:7]) - 1) // 3), []).append(x)
    pr = lambda z: np.array([np.prod(1 + np.array(v)) - 1 for v in z.values()])          # noqa: E731
    m, qq, yy = pr(mo), pr(q), pr(yr); ok = np.mean([p > 0 for _, p in deals]) * 100 if deals else float("nan")
    print(f"  {name:40s} {bal0:>6,.0f}$ → {E[-1]:>9,.0f}$ · {(E[-1] / bal0) ** (1 / y) * 100 - 100:+5.1f}% سنويّاً · t {tstat(r):+.1f} · أعمقُ هبوط {dd * 100:.0f}% · نجاحُ الارتداد {ok:.0f}% من {len(deals)} · نجاحُ الزخم"
          f" {np.mean(np.array(mt) > 0) * 100 if mt else float('nan'):.0f}% من {len(mt)} · أخضر: أشهر {np.mean(m > 0) * 100:.0f}% أرباع {np.mean(qq > 0) * 100:.0f}% سنوات {np.sum(yy > 0)}/{len(yy)} · أسوأُ شهر {m.min() * 100:+.0f}% · عمولات {paid:,.0f}$")
    return D, r, yr


if __name__ == "__main__":
    print(f"أيّام {len(DS)} · القياسُ من {DS[205]} إلى {DS[-1]}")
    for bal0, fee in ((1000, .35), (2000, .35), (5000, .35), (5000, 1.0), (25000, .35)):
        print(f"══ {bal0:,}$ · أدنى عمولة {fee}$")
        _, a, _ = say("الارتدادُ وحده", bal0, sim(bal0, fee, mom=False)); _, b, _ = say("الزخمُ وحده", bal0, sim(bal0, fee, dip=False))
        D, r, yr = say("المحرّكان معاً", bal0, sim(bal0, fee)); say("المحرّكان · زخمٌ واحدٌ في اليوم", bal0, sim(bal0, fee, one=True)); say("المحرّكان · الزخمُ بنصف الرصيد الحرّ", bal0, sim(bal0, fee, share=.5))
        n = min(len(a), len(b)); print(f"     ارتباطُ المحرّكين {np.corrcoef(a[:n], b[:n])[0, 1]:+.2f} · سنةً بسنة: " + " ".join(f"{k}:{(np.prod(1 + np.array(v)) - 1) * 100:+.0f}%" for k, v in yr.items()))

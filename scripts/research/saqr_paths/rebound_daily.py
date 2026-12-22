"""‏D1098 — أصلُ مسار الارتداد على الإغلاقات اليوميّة 2000–2026: هل يُجزي شراءُ الهبوط الحادّ في الحالين؟ ثمّ ما جُرّب حوله ورُفض.

  edge   الحركةُ على المؤشّر وحده (بلا رافعةٍ ولا حجم) لكلّ حقبة، مقابل أيّامٍ في الحال نفسِها بلا إشارة
  world  السوقُ الهابط على عشرين مؤشّراً لم تُنظر قبل تثبيت القاعدة
  small  محفظةٌ بأسهمٍ صحيحةٍ وعمولة IBKR المتدرّجة، من 200$ و867$ — والتفاوضُ على الأوزان والمؤشّرات وحجم الشراء في الهابط

الإشارةُ والتنفيذُ عند الإغلاق. والحكمُ الأخيرُ بأسعار الخمس دقائق في ‏rebound_close.py: القرارُ 15:50 والتنفيذُ في المزاد.
البياناتُ (ياهو، خارج المستودع): ‏data/daily/<الرمز>.json
    python rebound_daily.py [edge|world|small]
"""
import datetime as dt
import json
import os
import sys

import numpy as np

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "daily")
ERAS = (("2000-01-10", "2009-07"), ("2009-07", "2017"), ("2017", "2027"), ("2000-01-10", "2027"))
CUM = (.10, .30, .60, 1.0)
WORLD = "GDAXI FTSE N225 FCHI STOXX50E HSI AXJO KS11 GSPTSE SSMI BVSP TWII IBEX AEX BSESN MXX NDX RUT MID SOX".split()
RF = {1999: 4.6, 2000: 5.8, 2001: 3.4, 2002: 1.6, 2003: 1.0, 2004: 1.4, 2005: 3.1, 2006: 4.7, 2007: 4.4, 2008: 1.4, 2016: .3, 2017: .9, 2018: 1.9, 2019: 2.1, 2020: .4, 2021: .05, 2022: 2.0,
      2023: 5.1, 2024: 5.0, 2025: 4.2, 2026: 3.7}                 # فائدةُ الأذون لكلّ سنة ٪ — كلفةُ تمويل الصندوق الثلاثيّ


def t(a):
    a = np.asarray(a, float)
    return a.mean() / (a.std(ddof=1) / len(a) ** .5) if len(a) > 5 and a.std() > 0 else float("nan")


def load(s):
    """(الأيّام، الإغلاقُ كما يُعرض، الإغلاقُ بالتوزيعات)"""
    r = json.load(open(os.path.join(D, s + ".json")))["chart"]["result"][0]
    q = r["indicators"]["quote"][0]["close"]
    a = (r["indicators"].get("adjclose") or [{}])[0].get("adjclose") or q
    o = {dt.datetime.fromtimestamp(x, dt.timezone.utc).date().isoformat(): (q[i], a[i]) for i, x in enumerate(r["timestamp"]) if q[i] and a[i]}
    d = sorted(o)
    return d, np.array([o[x][0] for x in d], float), np.array([o[x][1] for x in d], float)


def sma(x, n):
    c = np.cumsum(np.insert(x, 0, 0.0))
    o = np.full(len(x), np.nan)
    o[n - 1:] = (c[n:] - c[:-n]) / n
    return o


def rsi2(c):
    g = l_ = 0.0
    o = np.full(len(c), np.nan)
    for i in range(1, len(c)):
        ch = c[i] - c[i - 1]
        g, l_ = (g + max(ch, 0)) / 2, (l_ + max(-ch, 0)) / 2
        o[i] = 100 if l_ == 0 else 100 - 100 / (1 + g / l_)
    return o


def prep(s):
    d, c, tr = load(s)
    r1 = np.insert(tr[1:] / tr[:-1] - 1, 0, 0)
    fin = np.array([RF.get(int(x[:4]), .1 if "2009" <= x[:4] <= "2015" else 5.0) / 100 for x in d])
    return {"d": d, "c": c, "m": sma(c, 200), "r": rsi2(c), "r3": np.maximum(3 * r1 - (2 * (fin + .004) + .0095) / 252, -.95)}


# ══ على المؤشّر وحده ══

def edge(P, a, b, md, cost=0.0):
    """صفقاتُ الحال ‏md على المؤشّر: (العوائد، الاحتفاظ، أيّامُ الدخول)، وعائدُ أيّام الحال نفسِها بلا إشارةٍ بالمدّة نفسِها."""
    c, m, r, d = P["c"], P["m"], P["r"], P["d"]
    R, H, E, i, n = [], [], [], 210, len(c)
    while i < n - 1:
        up = c[i] > m[i]
        if a <= d[i] < b and ((up and r[i] < 25 and r[i - 1] < 25) if md == "calm" else (not up and r[i] < 10)):
            j = i + 1
            while j < n - 1 and not ((c[j] / c[i] - 1 > cost or j - i >= 10) if md == "panic" else r[j] > 70):
                j += 1
            R.append(c[j] / c[i] - 1 - cost)
            H.append(j - i)
            E.append(d[i])
            i = j
        i += 1
    h = max(1, int(round(np.mean(H)))) if H else 1
    z = [c[k + h] / c[k] - 1 for k in range(210, n - h) if a <= d[k] < b and (c[k] > m[k]) == (md == "calm")]
    return R, H, E, z


def show_edge():
    for s in ("QQQ", "SPY"):
        P = prep(s)
        for md in ("calm", "panic"):
            for a, b in ERAS:
                R, H, _, z = edge(P, a, b, md)
                print(f"{s} {'صاعد' if md == 'calm' else 'هابط'} {a[:4]}–{b[:4]}: {len(R)} صفقة · نجح {np.mean(np.array(R) > 0) * 100:.0f}% · {np.mean(R) * 100:+.2f}% (t {t(R):+.1f}) · أسوأ {min(R) * 100:+.0f}% · {np.mean(H):.1f} جلسة · بلا إشارة {np.mean(z) * 100:+.2f}%")


def show_world():
    by, al = {}, []
    for s in WORLD:
        R, _, E, z = edge(prep(s), "2000", "2027", "panic", cost=1e-3)
        al += R
        for x, v in zip(E, R):
            by.setdefault(x, []).append(v)
        print(f"  {s:9s} {len(R):4d} صفقة · نجح {np.mean(np.array(R) > 0) * 100:.0f}% · {np.mean(R) * 100:+.2f}% (t {t(R):+.1f}) · بلا إشارة {np.mean(z) * 100:+.2f}%")
    v = np.array([np.mean(x) for x in by.values()])
    print(f"العشرون معاً: {len(al)} صفقة · نجح {np.mean(np.array(al) > 0) * 100:.0f}% · {np.mean(al) * 100:+.2f}% · بمتوسّط اليوم {v.mean() * 100:+.2f}% (t {t(v):+.1f}) · "
          + " · ".join(f"{a[:4]}–{b[:4]} {np.mean([np.mean(by[x]) for x in by if a <= x < b]) * 100:+.2f}%" for a, b in ERAS[:3]))


# ══ محفظةٌ صغيرة ══

def fee(sh, v, mn):
    return min(max(mn, .0035 * sh), .01 * v) + .0032 * sh if sh > 0 else 0.0


def sim(b0, U, a, b, size=.5, mn=.35, cum=CUM, lo=10, mx=10):
    """‏U = [(المؤشّر، سعرُ سهم صندوقه)] بترتيب التفضيل — مركزٌ واحد، وأسهمٌ صحيحة، والتنفيذُ عند الإغلاق."""
    ds = [x for x in U[0][0]["d"] if a <= x < b]
    ix = [{x: i for i, x in enumerate(P["d"])} for P, _ in U]
    cash, pos, E, T = float(b0), None, [], []
    for x in ds:
        i = None
        if pos:
            P, pr = U[pos["k"]]
            i = ix[pos["k"]].get(x)
            if i is not None:
                pos["v"] *= 1 + P["r3"][i]
                pos["age"] += 1
        E.append(cash + (pos["v"] if pos else 0))
        done = False
        if pos and i is not None:
            c, m, r = P["c"][i], P["m"][i], P["r"][i]
            net = pos["v"] * (1 - 2e-4) - fee(pos["v"] / pr, pos["v"], mn)
            if pos["md"] == "calm":
                pos["broke"] |= c < m
                out = r > 70 and (pos["broke"] or net > pos["cost"])
            else:
                out = net > pos["cost"] or pos["age"] >= mx
            if out:
                cash += net
                T.append((x, pos["md"], net / pos["cost"] - 1, pos["in"]))
                pos, done = None, True
            elif pos["md"] == "calm" and pos["n"] < len(cum) and c < pos["last"]:
                q = max(0, min(int((cum[pos["n"]] * pos["plan"] - pos["spent"]) / (pr * 1.002)), int((cash - .5) / (pr * 1.002))))
                if q:
                    v = q * pr
                    k = fee(q, v, mn)
                    cash -= v + k
                    pos["v"] += v * (1 - 2e-4)
                    pos["cost"] += v + k
                    pos["spent"] += v
                pos["n"] += 1
                pos["last"] = c
        if not pos and not done:
            for k, (P, pr) in enumerate(U):
                i = ix[k].get(x)
                if i is None or i < 210:
                    continue
                c, m, r = P["c"][i], P["m"][i], P["r"][i]
                if c > m and r < 25 and P["r"][i - 1] < 25:
                    q, md = max(1, int(cum[0] * cash / (pr * 1.002))), "calm"
                elif c <= m and r < lo and size:
                    q, md = max(1, round(size * cash / (pr * 1.002))), "panic"
                else:
                    continue
                q = min(q, int((cash - .5) / (pr * 1.002)))
                if q < 1:
                    continue
                v = q * pr
                f = fee(q, v, mn)
                pos = dict(k=k, md=md, v=v * (1 - 2e-4), cost=v + f, n=1, plan=cash, spent=v, last=c, broke=False, age=0, **{"in": x})
                cash -= v + f
                break
    return np.array(E), T, ds


def say(nm, b0, res):
    E, T, ds = res
    r = np.diff(np.insert(E, 0, b0)) / np.insert(E, 0, b0)[:-1]
    yr = {}
    for d, x in zip(ds, r):
        yr.setdefault(d[:4], []).append(x)
    Y = [np.prod(1 + np.array(v)) - 1 for v in yr.values()]
    print(f"  {nm:34s} {b0:5,.0f}$ ⇐ {E[-1]:9,.0f}$ ({(E[-1] / b0) ** (252 / len(E)) * 100 - 100:+.1f}% في السنة) · أعمقُ هبوط {((E / np.maximum.accumulate(E)) - 1).min() * 100:.0f}% · "
          f"نجح {np.mean([x[2] > 0 for x in T]) * 100:.0f}% من {len(T)} · سنواتٌ رابحة {sum(y > 0 for y in Y)}/{len(Y)}، أسوأها {min(Y) * 100:+.0f}%")


def show_small():
    Q, S, I, W = prep("QQQ"), prep("SPY"), prep("DIA"), prep("IWM")
    two = [(Q, 54.0), (S, 123.0)]
    for a, b in ERAS:
        print(f"== {a[:4]}–{b[:4]}")
        for b0 in (200, 867):
            say("القاعدة (QQQ ثمّ SPY)", b0, sim(b0, two, a, b))
    a, b = ERAS[-1]
    print("== ما جُرّب ورُفض — 867$ · 2000–2026")
    for nm, kw in (("الصاعدُ وحده", dict(size=0)), ("الهابطُ بثلاثة أرباع النقد", dict(size=.75)), ("الهابطُ بكامل النقد", dict(size=1.0)), ("أرباعٌ متساوية", dict(cum=(.25, .5, .75, 1.0))),
                   ("نصفان", dict(cum=(.5, 1.0))), ("دفعةٌ واحدة", dict(cum=(1.0,))), ("RSI(2) دون 5 في الهابط", dict(lo=5)), ("RSI(2) دون 20 في الهابط", dict(lo=20)),
                   ("خمسُ جلساتٍ على الأكثر", dict(mx=5)), ("عشرون جلسةً على الأكثر", dict(mx=20)), ("عمولةٌ أدناها 1$", dict(mn=1.0))):
        say(nm, 867, sim(867, two, a, b, **kw))
    say("QQQ وحده", 867, sim(867, two[:1], a, b))
    say("أربعةُ مؤشّرات (مع DIA وIWM)", 867, sim(867, [*two, (I, 60.0), (W, 50.0)], a, b))


if __name__ == "__main__":
    for x in sys.argv[1:] or ["edge", "world", "small"]:
        {"edge": show_edge, "world": show_world, "small": show_small}[x]()

"""‏H070 · H071 · H073 — أصلُ «النطاق اليوميّ» (‏D1105): عقدان ثنائيّان على S&P 500 يُحسمان غداً، يُشتريان في أيّام القوّة.

  fetch   يجلب ما ينقص من الإغلاقات اليوميّة (ياهو) إلى ‏data/daily/ — خارج المستودع
  rule    القاعدةُ كما في التطبيق (تُقرأ منه دالّتا ‏plan و‏sets): الكلفةُ والربحُ والخسارةُ ونسبةُ الفوز في كلّ عهد، وبسعرٍ أغلى، وبخطأٍ في VIX1D
  search  كلُّ حالٍ وكلُّ زوج: الفرزُ على 1990–2012 ثمّ الامتحانُ على 2013–2026 وبالسعر الأغلى، ومعه ثلاثُ خلطاتٍ للأيّام
  port    محفظةٌ مع مسار الارتداد: سنةٌ تبدأ من كلّ شهر، بالحجم الذي يحسبه التطبيق
  launch  ‏D1115 (‏H079): الانطلاقُ من 200$ بدالّة التطبيق ‏choose — ومعه الوقوفُ حين لا يكفي النقد، والأسبوعُ الأوّلُ الذي يبدأ بيوم قوّة

السعرُ تقديرٌ لا سجلّ: من منحنى تقلّبٍ عويِر على سلّم أسعار IBKR الحقيقيّ عند إغلاق 2026-12-21 (خطؤه 0.8 سنت)، ومعه نصفُ الفارق والعمولة.
و‏VIX1D حقيقيٌّ منذ 2022، وما قبله من علاقته بـVIX9D، وما قبل 2011 من علاقة VIX9D بـVIX.
    python range_daily.py fetch|rule|search|port|launch
"""
import datetime as dt
import importlib.util
import itertools
import json
import math
import os
import sys
import time
import urllib.request

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rebound_daily as RD  # noqa: E402

_s = importlib.util.spec_from_file_location("saqr_range", os.path.join(HERE, "..", "..", "..", "backend", "app", "services", "saqr_range.py"))
AR = importlib.util.module_from_spec(_s)
_s.loader.exec_module(AR)                                        # القاعدةُ من التطبيق نفسِه لا نسخةٌ منها

LEVEL, HALF = 7400.0, .0118                                      # مستوى المؤشّر الذي تُقرَّب عنده الدرجات · نصفُ الفارق ومعه العمولة لكلّ دولار
CURVE = {"كما عويِر": (.90, -.10), "أغلى 5٪": (.85, -.10), "أغلى 10٪": (.80, -.10)}   # نسبةُ التقلّب إلى VIX1D وميلُه
YAHOO = {"GSPC": "%5EGSPC", "VIX": "%5EVIX", "VIX9D": "%5EVIX9D", "VIX1D": "%5EVIX1D", "VIX3M": "%5EVIX3M", "QQQ": "QQQ", "SPY": "SPY"}


def fetch():
    os.makedirs(RD.D, exist_ok=True)
    for name, sym in YAHOO.items():
        p = os.path.join(RD.D, name + ".json")
        if os.path.exists(p):
            continue
        u = f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?period1=0&period2={int(time.time())}&interval=1d&events=div%7Csplit"
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=40) as r:
            body = r.read()
        json.loads(body)["chart"]["result"][0]["timestamp"]
        open(p, "wb").write(body)
        print("جُلب", name, len(body))
        time.sleep(1.5)


def ohlc(s):
    r = json.load(open(os.path.join(RD.D, s + ".json")))["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    return {dt.datetime.fromtimestamp(x, dt.timezone.utc).date().isoformat(): (q["open"][i], q["high"][i], q["low"][i], q["close"][i])
            for i, x in enumerate(r["timestamp"]) if q["close"][i]}


class Days:
    """أيّامُ المؤشّر منذ 1990 ومؤشّراتُ خوفه، وما بعد كلّ يومٍ بوحدة حركته المتوقَّعة."""

    def __init__(q):
        g, v, v9, v1, v3 = (ohlc(s) for s in ("GSPC", "VIX", "VIX9D", "VIX1D", "VIX3M"))
        q.d = sorted(x for x in g if x >= "1990-01-02" and x in v)
        q.o, q.h, q.l, q.c = (np.array([g[x][k] or g[x][3] for x in q.d], float) for k in range(4))
        q.vix = np.array([v[x][3] for x in q.d], float)
        pick = lambda m: np.array([m[x][3] if x in m else np.nan for x in q.d], float)   # noqa: E731
        a, b, q.v3 = pick(v9), pick(v1), pick(v3)
        fill = lambda y, x: np.where(np.isnan(y), np.exp(np.polyval(np.polyfit(np.log(x[~np.isnan(y)]), np.log(y[~np.isnan(y)]), 1), np.log(x))), y)   # noqa: E731
        q.v9 = fill(a, q.vix)
        q.v1, q.real = fill(b, q.v9), ~np.isnan(b)
        q.n, q.yr = len(q.d), np.array([int(x[:4]) for x in q.d])
        q.x1 = np.append(np.log(q.c[1:] / q.c[:-1]), np.nan)       # حركةُ الجلسة التالية
        q.ma = RD.sma(q.c, AR.SMA_N)
        q.top = roll(q.c, AR.HIGH_N, np.max)
        q.base = np.arange(q.n) >= 252
        q.sig = q.base & (q.c > q.ma) & (q.c >= q.top)
        q.eras = {"1990–2012": q.yr < 2013, "2013–2026": q.yr >= 2013, "وVIX1D حقيقيّ": q.real}


def roll(x, k, f):
    q = np.full(len(x), np.nan)
    q[k - 1:] = f(np.lib.stride_tricks.sliding_window_view(x, k), axis=1)
    return q


def _n(x):
    return .5 * (1 + math.erf(x / math.sqrt(2)))


def opt(F, K, s0, slope, call):
    m = max(-2.5, min(2.5, math.log(K / F) / s0))
    s = s0 * max(1 + slope * m, .3)
    d = math.log(F / K) / s + s / 2
    return F * _n(d) - K * _n(d - s) if call else K * _n(s - d) - F * _n(-d)


def ask(F, K, s0, slope, right):
    """سعرُ شراء العقد الثنائيّ لكلّ دولار: ‏C يدفع عند K فأعلى و‏P يدفع دونه — من ميل سعر الخيار، ومعه نصفُ الفارق والعمولة."""
    e = .05
    v = (opt(F, K + e, s0, slope, right == "P") - opt(F, K - e, s0, slope, right == "P")) / (2 * e)
    return (1 + v if right == "P" else 1 - v) + HALF


def sets(D, days, curve, vol_err=0.0):
    """لكلّ يومِ إشارة: (اليوم، الكلفة، المدفوع، الحدّان) بقاعدة التطبيق — والعقدُ الذي يزيد سعرُه على حدّه لا يُشترى."""
    k1, slope = curve
    out = []
    for i in days:
        p = AR.plan(LEVEL, D.v1[i] * (1 + vol_err))
        if p is None or np.isnan(D.x1[i]):
            continue
        F, s0 = LEVEL / 10, k1 * D.v1[i] / 100 / math.sqrt(252)
        end, cost, pay, got = F * math.exp(D.x1[i]), 0.0, 0.0, 0
        for K, lim, right in ((p["lo"], p["cl"], "C"), (p["hi"], p["ch"], "P")):
            a = ask(F, K, s0, slope, right)
            if a - AR.FEE / 100 <= lim:
                cost, got = cost + a, got + 1
                pay += (end >= K) if right == "C" else (end < K)
        if got:
            out.append((i, cost, pay, p["cl"], p["ch"]))
    return out


def show_rule():
    D = Days()
    days = np.where(D.sig)[0]
    print(f"أيّامُ القوّة {len(days)} في {len(set(D.yr[D.base]))} سنة ({len(days) / (D.base.sum() / 252):.0f} في السنة)")
    for nm, curve, err in [(k, v, 0.0) for k, v in CURVE.items()] + [("‏VIX1D أعلى 20٪ من حقيقته", CURVE["كما عويِر"], .2), ("‏VIX1D أدنى 20٪", CURVE["كما عويِر"], -.2)]:
        L = sets(D, days, curve, err)
        i, cost, pay = (np.array([x[k] for x in L], float) for k in range(3))
        pl, i = (pay - cost) * 100, i.astype(int)
        print(f"── {nm}: كلفةُ النطاق {cost.mean() * 100:.0f}$")
        for era, m in D.eras.items():
            z = pl[m[i]]
            print(f"   {era:16} {len(z):4d} صفقة · فاز {np.mean(z > 0) * 100:.0f}% · {z.mean():+.1f}$ للصفقة (t {RD.t(z):+.1f}) · الرابحةُ {z[z > 0].mean():+.0f}$ والخاسرةُ {z[z < 0].mean():+.0f}$")
        if nm == "كما عويِر":
            by = {y: pl[D.yr[i] == y].sum() for y in sorted(set(D.yr[i]))}
            print("   سنواتٌ خاسرة:", {y: round(v) for y, v in by.items() if v < 0} or "لا شيء", "· بلا إشارة:", [y for y in range(1991, 2027) if y not in by])


# ══ البحث ══

def states(D):
    c, n = D.c, D.n
    r = np.append(0, np.diff(np.log(c)))
    ma = {k: RD.sma(c, k) for k in (20, 50, 200)}
    r2, ibs, rg = RD.rsi2(c), (c - D.l) / np.maximum(D.h - D.l, 1e-9), (D.h - D.l) / c

    def rsi(k):
        u = w = 0.0
        o = np.full(n, 50.0)
        for i in range(1, n):
            x = c[i] - c[i - 1]
            u, w = (u * (k - 1) + max(x, 0)) / k, (w * (k - 1) + max(-x, 0)) / k
            o[i] = 100 - 100 / (1 + u / w) if w > 0 else 100
        return o
    r14, sd = rsi(14), np.sqrt(RD.sma(r * r, 20))
    z, atr = r / np.append(np.nan, sd[:-1]), RD.sma(rg, 20)
    up, dn = np.zeros(n, int), np.zeros(n, int)
    for i in range(1, n):
        up[i], dn[i] = (up[i - 1] + 1, 0) if c[i] > c[i - 1] else (0, dn[i - 1] + 1) if c[i] < c[i - 1] else (0, 0)
    wd, mon = np.array([dt.date.fromisoformat(x).weekday() for x in D.d]), np.array([x[:7] for x in D.d])
    last = np.append(mon[1:] != mon[:-1], False)
    gap, dv, t3 = np.append(0, D.o[1:] / c[:-1] - 1), np.append(0, D.v9[1:] / D.v9[:-1] - 1), D.vix / D.v3
    S = {}
    for nm, x, cuts in (("RSI2", r2, (0, 5, 10, 25, 50, 75, 90, 95, 101)), ("RSI14", r14, (0, 35, 45, 55, 65, 101)), ("IBS", ibs, (0, .1, .2, .5, .8, .9, 1.01)),
                        ("حركةُ اليوم σ", z, (-9, -1.5, -.75, 0, .75, 1.5, 9)), ("VIX9D", D.v9, (0, 12, 16, 20, 28, 200))):
        for a, b in zip(cuts, cuts[1:]):
            S[f"{nm} {a}–{b}"] = (x >= a) & (x < b)
    for k in range(1, 6):
        S[f"صعودٌ {k}+"], S[f"هبوطٌ {k}+"] = up >= k, dn >= k
    for k, m in ma.items():
        S[f"فوق م{k}"], S[f"تحت م{k}"] = c > m, c < m
    for k in (5, 20, 60, 252):
        S[f"أعلى إغلاق {k}"], S[f"أدنى إغلاق {k}"] = c >= roll(c, k, np.max), c <= roll(c, k, np.min)
    S.update({"أضيقُ مدىً في 7": rg <= roll(rg, 7, np.min), "مدىً واسع": rg > 1.5 * atr, "مدىً ضيّق": rg < .6 * atr, "فجوةٌ صاعدة": gap > .003, "فجوةٌ هابطة": gap < -.003,
              "الخوفُ يهبط 5٪": dv < -.05, "الخوفُ يرتفع 5٪": dv > .05, "منحنى الخوف مقلوب": t3 > 1, "منحنى الخوف حادّ": t3 < .88,
              "آخرُ يومٍ في الشهر": last, "أوّلُ يومٍ في الشهر": np.append(False, last[:-1])})
    for k, nm in enumerate(("الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة")):
        S[nm] = wd == k
    return {k: np.asarray(v, bool) & D.base for k, v in S.items()}


def scan(D, S, Q, E, perm=None):
    names = list(S)
    M = np.array([S[k] for k in names])
    rows = [(i, i) for i in range(len(names))] + list(itertools.combinations(range(len(names)), 2))
    MM = M[[a for a, _ in rows]] & M[[b for _, b in rows]]
    old, new = D.yr < 2013, D.yr >= 2013
    tried, first, kept = 0, 0, []
    for rn, z0 in Q.items():
        ok = ~np.isnan(z0)
        z, ze = np.nan_to_num(z0), np.nan_to_num(E[rn])
        if perm is not None:
            z, ze, ok = z[perm], ze[perm], ok[perm]
        A = (MM & old & ok).astype(np.float32)
        cnt = A.sum(1)
        mu = A @ z.astype(np.float32) / np.maximum(cnt, 1)
        sg = np.sqrt(np.maximum(A @ (z * z).astype(np.float32) / np.maximum(cnt, 1) - mu * mu, 1e-6))
        tried += int((cnt >= 60).sum())
        for j in np.where((cnt >= 60) & (mu / sg * np.sqrt(cnt) >= 4) & (mu >= .02))[0]:
            m = MM[j] & new & ok
            if m.sum() < 25:
                continue
            first += 1
            y, w = z[m], z[MM[j] & D.real & ok]
            if y.mean() > 0 and RD.t(y) >= 3 and len(w) and w.mean() > 0 and ze[MM[j] & old & ok].mean() > 0 and ze[m].mean() > 0:
                kept.append((min(mu[j] / sg[j] * cnt[j] ** .5, RD.t(y)), rn, " + ".join(dict.fromkeys(names[k] for k in rows[j])), int(cnt[j]), mu[j], len(y), y.mean()))
    return tried, first, sorted(kept, reverse=True)


def show_search():
    D = Days()
    S = states(D)
    kinds = {"من −0.64 إلى +0.47": (-.64, .47), "من −1 إلى +1": (-1., 1.), "من −0.31 إلى +0.47": (-.31, .47)}

    def book(curve):
        k1, slope = curve
        F, out = LEVEL / 10, {k: np.full(D.n, np.nan) for k in kinds}
        for i in np.where(D.base & ~np.isnan(D.x1))[0]:
            s, s0, end = AR.VOL_K * D.v1[i] / 100 / math.sqrt(252), k1 * D.v1[i] / 100 / math.sqrt(252), F * math.exp(D.x1[i])
            for k, (a, b) in kinds.items():
                lo, hi = round(F * math.exp(a * s)), round(F * math.exp(b * s))
                out[k][i] = ((end >= lo) + (end < hi)) / (ask(F, lo, s0, slope, "C") + ask(F, hi, s0, slope, "P")) - 1
        return out
    Q, E = book(CURVE["كما عويِر"]), book(CURVE["أغلى 5٪"])
    tried, first, kept = scan(D, S, Q, E)
    print(f"جُرّب {tried} · اجتاز 1990–2012: {first} · وبقي بالشروط كلّها: {len(kept)}")
    for t_, rn, nm, n1, e1, n2, e2 in kept[:12]:
        print(f"  {rn:20} {nm:46} {n1:4d} يوماً {e1 * 100:+.1f}% · {n2:4d} يوماً {e2 * 100:+.1f}% · أدنى t {t_:.1f}")
    rng = np.random.default_rng(23)
    for i in range(3):
        b = np.array_split(np.arange(D.n), D.n // 20)
        tr, f, k = scan(D, S, Q, E, np.concatenate([b[j] for j in rng.permutation(len(b))]))
        print(f"  مخلوطٌ {i + 1}: اجتاز {f} وبقي {len(k)}")


# ══ المحفظة ══

def with_rebound():
    """أيّامُ المؤشّر ومعها عائدُ مسار الارتداد اليوميّ وأيّامُ مركزه."""
    D = Days()
    ix = {x: i for i, x in enumerate(D.d)}
    E, T, ds = RD.sim(50000.0, [(RD.prep("QQQ"), 54.0), (RD.prep("SPY"), 123.0)], "2000-01-10", "2027")
    reb, busy, pv = np.zeros(D.n), np.zeros(D.n, bool), 50000.0
    for x, e in zip(ds, E):
        if x in ix:
            reb[ix[x]] = e / pv - 1
        pv = e
    for t in T:
        a, b = ix.get(t[3]), ix.get(t[0])
        if a is not None and b is not None:
            busy[a:b + 1] = True
    return D, reb, busy


def show_port():
    D, reb, busy = with_rebound()
    s0, cut = (int(np.searchsorted(D.d, x)) for x in ("2000-01-10", "2013-01-01"))
    for nm, curve in CURVE.items():
        L = {x[0]: x for x in sets(D, np.where(D.sig & ~busy)[0], curve)}
        print("──", nm)
        for cap in (200, 500, 867):
            res = {0: [], 1: []}
            for a in range(s0, D.n - 252, 21):
                eq, top, dd, won, k, x = float(cap), float(cap), 0.0, [], 0, None
                for i in range(a, a + 252):
                    if k:
                        won.append(k * 100 * (x[2] - x[1]))
                        eq, k = eq + won[-1], 0
                    eq *= 1 + reb[i]
                    top = max(top, eq)
                    dd = min(dd, eq / top - 1)
                    x = L.get(i)
                    k = AR.sets(eq, eq, x[3], x[4]) if x else 0
                res[int(a >= cut)].append((eq / cap - 1, dd, len(won), sum(w > 0 for w in won)))
            say = []
            for era, z in (("2000–2012", res[0]), ("2013–2026", res[1])):
                y = np.array(z)
                say.append(f"{era}: وسيطُ السنة {np.median(y[:, 0]) * 100:+.0f}% · العُشرُ الأسوأ {np.percentile(y[:, 0], 10) * 100:+.0f}% · رابحة {np.mean(y[:, 0] > 0) * 100:.0f}% · هبوطٌ {np.median(y[:, 1]) * 100:.0f}/{y[:, 1].min() * 100:.0f}% · "
                           f"{y[:, 2].mean():.0f} نطاقاً فاز {y[:, 3].sum() / max(1, y[:, 2].sum()) * 100:.0f}%")
            print(f"  {cap}$ | " + " | ".join(say))


def show_launch(cap=200.0, goal=400.0):
    D, reb, busy = with_rebound()
    s0, cut = (int(np.searchsorted(D.d, x)) for x in ("2000-01-10", "2013-01-01"))
    days = [i for i in np.where(D.sig & ~busy)[0] if not np.isnan(D.x1[i])]

    def buy(i, eq, curve, back):
        """ما يشتريه التطبيقُ بهذا المبلغ في هذا اليوم: (الكلفةُ، والمدفوعُ غداً) — و‏back=False يقف حين لا يكفي النقدُ لنطاق."""
        k = AR.plan(LEVEL, D.v1[i])
        n, legs = AR.choose(eq, eq, k, LEVEL, D.v1[i]) if k else (0, [])
        if not n or not back and len(legs) < 2:
            return 0.0, 0.0
        F, s, end = LEVEL / 10, curve[0] * D.v1[i] / 100 / math.sqrt(252), LEVEL / 10 * math.exp(D.x1[i])
        got = [(a, right, K) for right, K, lim in legs if (a := ask(F, K, s, curve[1], right)) - AR.FEE / 100 <= lim]
        return n * 100 * sum(a for a, _, _ in got), n * 100.0 * sum(end >= K if r == "C" else end < K for _, r, K in got)

    def walk(a, m, eq, curve, back, rebound):
        path, pend, won = [], (0.0, 0.0), []
        for i in range(a, a + m):
            if pend[0]:
                eq += pend[1] - pend[0]
                won.append(pend[1] > pend[0])
            eq *= 1 + (reb[i] if rebound else 0)
            path.append(eq)
            pend = buy(i, eq, curve, back) if i in sig else (0.0, 0.0)
        return path, won
    sig = set(days)
    for nm in ("كما عويِر", "أغلى 5٪"):
        print("──", nm)
        for lab, back in (("يقف حين لا يكفي النقد", False), ("وعقدٌ واحدٌ حين لا يكفي", True)):
            res = {0: [], 1: []}
            for a in range(s0, D.n - 252, 21):
                path, won = walk(a, 252, cap, CURVE[nm], back, True)
                hit = next((j for j, e in enumerate(path) if e >= goal), 9999)
                res[int(a >= cut)].append((hit, path[-1], len(won), sum(won)))
            print(f"  {lab:24}", " | ".join(
                f"{era}: بلغ {goal:.0f}$ في 6 أشهر {np.mean(y[:, 0] < 126) * 100:.0f}% وفي سنة {np.mean(y[:, 0] < 252) * 100:.0f}% · وسيطُ السنة {np.median(y[:, 1]):.0f}$ · العُشرُ الأسوأ {np.percentile(y[:, 1], 10):.0f}$ · "
                f"رابحة {np.mean(y[:, 1] > cap) * 100:.0f}% · {y[:, 2].mean():.0f} صفقةً فاز {y[:, 3].sum() / y[:, 2].sum() * 100:.0f}%" for era, y in (("2000–2012", np.array(res[0])), ("2013–2026", np.array(res[1])))))
        w = {0: [], 1: []}
        for a in days:
            if a + 6 < D.n:
                path, _ = walk(a, 6, cap, CURVE[nm], True, False)
                w[int(a >= cut)].append((path[-1] / cap - 1, max(path) / cap - 1))
        print("  الأسبوعُ الذي يبدأ بيوم قوّة:", " | ".join(
            f"{era}: {len(y)} · رابح {np.mean(y[:, 0] > 0) * 100:.0f}% · وسيطُه {np.median(y[:, 0]) * 100:+.0f}% ومتوسّطُه {y[:, 0].mean() * 100:+.0f}% · أُغلق عند ‏+30٪ فأكثر {np.mean(y[:, 0] >= .3) * 100:.0f}% (وبلغها في أثنائه {np.mean(y[:, 1] >= .3) * 100:.0f}%) · "
            f"العُشرُ الأسوأ {np.percentile(y[:, 0], 10) * 100:+.0f}% والأفضل {np.percentile(y[:, 0], 90) * 100:+.0f}%" for era, y in (("حتى 2012", np.array(w[0])), ("منذ 2013", np.array(w[1])))))
    weeks = [D.sig[a:a + 5].any() for a in range(0, D.n - 5, 5) if D.base[a]]
    print(f"أسابيعُ فيها يومُ قوّة: {np.mean(weeks) * 100:.0f}% من كلّ الأسابيع")


if __name__ == "__main__":
    for a in sys.argv[1:] or ["rule"]:
        {"fetch": fetch, "rule": show_rule, "search": show_search, "port": show_port, "launch": show_launch}[a]()

"""‏H070 · H071 · H073 — أصلُ «النطاق اليوميّ» (‏D1105): عقدان ثنائيّان على S&P 500 يُحسمان غداً، يُشتريان في أيّام القوّة.

  fetch   يجلب ما ينقص من الإغلاقات اليوميّة (ياهو) إلى ‏data/daily/ — خارج المستودع
  rule    القاعدةُ كما في التطبيق (تُقرأ منه دالّتا ‏plan و‏sets): الكلفةُ والربحُ والخسارةُ ونسبةُ الفوز في كلّ عهد، وبسعرٍ أغلى، وبخطأٍ في VIX1D
  search  كلُّ حالٍ وكلُّ زوج: الفرزُ على 1990–2012 ثمّ الامتحانُ على 2013–2026 وبالسعر الأغلى، ومعه ثلاثُ خلطاتٍ للأيّام
  port    محفظةٌ مع مسار الارتداد: سنةٌ تبدأ من كلّ شهر، بالحجم الذي يحسبه التطبيق — والنطاقُ وحده، وحجمٌ أكبر
  launch  ‏D1116 (‏H087): الانطلاقُ من 200$ بدالّة التطبيق ‏choose مقابلَ النطاق من البداية (‏H079) — والأسبوعُ الأوّلُ الذي يبدأ بيوم قوّة

ومالُ العقد يعود في اليوم التالي: يُحسم 16:20 بعد قرار اليوم (15:55)، وهو كذلك في الحساب النقديّ — فلا يُشترى به في يومه.

السعرُ تقديرٌ لا سجلّ: من منحنى تقلّبٍ عويِر على سلّم أسعار IBKR الحقيقيّ عند إغلاق 2026-12-21 (خطؤه 0.8 سنت)، ومعه نصفُ الفارق والعمولة.
و‏VIX1D حقيقيٌّ منذ 2022، وما قبله من علاقته بـVIX9D، وما قبل 2011 من علاقة VIX9D بـVIX.
  rate    ‏D1135: نجاحُ العقد وحده والنطاق بثوابت التطبيق العاملة، ومتوسطُ الصفقة من كلفتها — وهو ما يُكتب في شاشة المسارات

    python range_daily.py fetch|rule|search|port|launch|rate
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
        q.hot = np.append(False, q.vix[1:] / q.vix[:-1] - 1 <= AR.FALL)   # ‏D1118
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


def alone(D, i, curve, vol_err=0.0):
    """عقدُ الحدّ الأدنى وحده (‏AR.one): (اليوم، الكلفة، المدفوع) — أو None متى زاد سعرُه على حدّه."""
    o = AR.one(LEVEL, D.v1[i] * (1 + vol_err))
    if o is None or np.isnan(D.x1[i]):
        return None
    a = ask(LEVEL / 10, o["k"], curve[0] * D.v1[i] / 100 / math.sqrt(252), curve[1], "C")
    return (i, a, float(LEVEL / 10 * math.exp(D.x1[i]) >= o["k"])) if a - AR.FEE / 100 <= o["cap"] else None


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
        L = [x for x in (alone(D, i, curve, err) for i in days) if x]
        i, cost, pay = (np.array([x[k] for x in L], float) for k in range(3))
        z = (pay - cost) * 100
        print(f"   عقدُ الحدّ الأدنى وحده (−{AR.ONE_DOWN}): كلفتُه {cost.mean() * 100:.0f}$ · " + " · ".join(
            f"{era} {len(y)} فاز {np.mean(y > 0) * 100:.0f}% {y.mean():+.1f}$ (t {RD.t(y):+.1f})" for era, y in [(e, z[m[i.astype(int)]]) for e, m in D.eras.items()]))
        i = np.array([x[0] for x in sets(D, days, curve, err)], int)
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


def before(eq, cash, k, px, vol, best=False):
    """ما كان قبل ‏D1116: النطاقُ وحده بحجمه، ودون 400$ نطاقٌ واحدٌ ما كفى النقد وإلا فعقدٌ واحد (‏D1115 · ‏H079)."""
    two = lambda n: [{"right": "C", "k": k["lo"], "cap": k["cl"], "qty": n}, {"right": "P", "k": k["hi"], "cap": k["ch"], "qty": n}]   # noqa: E731
    n = AR.sets(eq, cash, k["cl"], k["ch"])
    if n or eq >= 400:
        return two(n) if n else []
    if 100 * (k["cl"] + k["ch"]) <= AR.SPEND * cash:
        return two(1)
    o = AR.one(px, vol)
    return [{"right": "C", "k": o["k"], "cap": o["cap"], "qty": 1}] if o and 100 * o["cap"] <= AR.SPEND * cash else []


class Book:
    """محفظةٌ تمشي يوماً بيوم: مالُ عقد أمس في اليد، ثمّ عائدُ الارتداد، ثمّ قرارُ الليلة بنقدها — ومالُ عقد الليلة غداً."""

    def __init__(q, D, reb, days, curve, rule):
        q.D, q.reb, q.sig, q.curve, q.rule, q.memo = D, reb, set(days), curve, rule, {}

    def _leg(q, i, right, K):
        if (i, right, K) not in q.memo:
            F = LEVEL / 10
            end = F * math.exp(q.D.x1[i])
            q.memo[i, right, K] = ask(F, K, q.curve[0] * q.D.v1[i] / 100 / math.sqrt(252), q.curve[1], right), float(end >= K if right == "C" else end < K)
        return q.memo[i, right, K]

    def buy(q, i, eq, cash):
        k = AR.plan(LEVEL, q.D.v1[i])
        cost = pay = 0.0
        for g in q.rule(eq, cash, k, LEVEL, q.D.v1[i], bool(q.D.hot[i])) if k else []:
            a, w = q._leg(i, g["right"], g["k"])
            if a - AR.FEE / 100 <= g["cap"]:
                cost, pay = cost + 100 * g["qty"] * a, pay + 100 * g["qty"] * w
        return cost, pay

    def walk(q, a, m, eq, rebound=True):
        cash, due, had, path, won = eq, 0.0, None, [], []
        for i in range(a, a + m):
            cash, due = cash + due, 0.0
            if had:
                due, had = had[1], won.append(had[1] > had[0])
            cash *= 1 + (q.reb[i] if rebound else 0)
            path.append(cash + due)
            if i in q.sig:
                cost, pay = q.buy(i, cash + due, cash)
                if cost:
                    cash, had = cash - cost, (cost, pay)
        return np.array(path), won


ERAS = ("2000–2012", "2000-01-10", "2013-01-01"), ("2013–2021", "2013-01-01", "2022-01-01"), ("2022–2026", "2022-01-01", "2027")


def _eras(D, m):
    for era, a, b in ERAS:
        yield era, int(np.searchsorted(D.d, a)), min(int(np.searchsorted(D.d, b)), D.n - m)


def _with(rule=None, **k):
    """دالّةُ التطبيق بثوابتَ أخرى — للمقارنة وحدها."""
    def f(*a):
        old = {x: getattr(AR, x) for x in k}
        for x, v in k.items():
            setattr(AR, x, v)
        try:
            return (rule or AR.choose)(*a)
        finally:
            for x, v in old.items():
                setattr(AR, x, v)
    return f


def show_port():
    D, reb, busy = with_rebound()
    days = [i for i in np.where(D.sig & ~busy)[0] if not np.isnan(D.x1[i])]
    for nm, curve in CURVE.items():
        print("──", nm)
        for lab, rule in (("النطاقُ وحده", _with(CALLS=0.0)), ("القاعدة", AR.choose), ("وخسارةُ الليلة 15%", _with(RISK=.15)), ("العقدُ وحده بربع المحفظة", None)):
            bk = Book(D, reb, days, curve, rule or (lambda eq, cash, k, px, vol, best=False: [{"right": "C", "k": o["k"], "cap": o["cap"], "qty": min(int(.25 * eq / (100 * o["cap"])), int(AR.SPEND * cash / (100 * o["cap"])))}] if (o := AR.one(px, vol)) else []))
            say = []
            for era, a, b in _eras(D, 252):
                y, dd, w, n = [], [], 0, 0
                for s in range(a, b, 21):
                    p, won = bk.walk(s, 252, 1000.0)
                    y.append(p[-1])
                    dd.append((p / np.maximum.accumulate(p) - 1).min())
                    w, n = w + sum(won), n + len(won)
                wk = np.array([bk.walk(s, 6, 1000.0, False)[0][-1] / 1000 - 1 for s in days if a <= s < b])
                y = np.array(y)
                say.append(f"{era}: السنة {np.median(y):.0f}$ وأدنى عُشرٍ {np.quantile(y, .1):.0f}$ · رابحة {np.mean(y > 1000) * 100:.0f}% · هبوطٌ {np.median(dd) * 100:.0f}% · ليالٍ رابحة {w / max(n, 1) * 100:.0f}% · أسبوعُ القوّة {wk.mean() * 100:+.1f}% رابحٌ {np.mean(wk > 0) * 100:.0f}%")
            print(f"  1,000$ {lab:24} | " + " | ".join(say))


def show_launch(cap=200.0, goal=400.0):
    D, reb, busy = with_rebound()
    days = [i for i in np.where(D.sig & ~busy)[0] if not np.isnan(D.x1[i])]
    for nm, curve in CURVE.items():
        print("──", nm)
        for lab, rule in (("القاعدة: عقدٌ إلى 400$ ثمّ النطاق", AR.choose), ("النطاقُ من البداية (‏H079)", before)):
            bk, say = Book(D, reb, days, curve, rule), []
            for era, a, b in _eras(D, 252):
                y = []
                for s in range(a, b, 21):
                    p, won = bk.walk(s, 252, cap)
                    y.append((next((j for j, e in enumerate(p) if e >= goal), 9999), p[-1], len(won), sum(won)))
                y, w, f3 = np.array(y), [], []
                for s in [x for x in days if a <= x < b and x + 23 < D.n]:
                    p, won = bk.walk(s, 22, cap, False)
                    w.append((p[5] / cap - 1, p[:6].max() / cap - 1))
                    f3 += [all(won[:3])] if len(won) >= 3 else []
                w = np.array(w)
                say.append(f"{era}: ليالٍ رابحة {y[:, 3].sum() / y[:, 2].sum() * 100:.0f}% · {goal:.0f}$ في 6 أشهر {np.mean(y[:, 0] < 126) * 100:.0f}% وسنة {np.mean(y[:, 0] < 252) * 100:.0f}% · السنة {np.median(y[:, 1]):.0f}$ وأدنى عُشرٍ {np.quantile(y[:, 1], .1):.0f}$ · "
                           f"رابحة {np.mean(y[:, 1] > cap) * 100:.0f}% · الأسبوعُ الأوّل رابحٌ {np.mean(w[:, 0] > 0) * 100:.0f}% ووسيطُه {np.median(w[:, 0]) * 100:+.0f}% وبلغ ‏+30٪ {np.mean(w[:, 1] >= .3) * 100:.0f}% · أوّلُ ثلاثٍ خضراء {np.mean(f3) * 100:.0f}%")
            print(f"  {lab:32}\n     " + "\n     ".join(say))
    weeks = [D.sig[a:a + 5].any() for a in range(0, D.n - 5, 5) if D.base[a]]
    print(f"أسابيعُ فيها يومُ قوّة: {np.mean(weeks) * 100:.0f}% من كلّ الأسابيع")


def show_rate():
    D = Days()
    days = [i for i in np.where(D.sig)[0] if not np.isnan(D.x1[i])]
    era = lambda x, w: " · ".join(f"{nm} {np.mean([v for i, v in zip(x, w) if m[i]]) * 100:.1f}%" for nm, m in D.eras.items())   # noqa: E731
    for nm, curve in CURVE.items():
        one = [r for r in (alone(D, i, curve) for i in days) if r]
        two = [r for r in sets(D, days, curve) if r[1] > 1.2]
        for lab, rows, full in (("العقد", one, 1), ("النطاق", two, 2)):
            x, w = [r[0] for r in rows], [float(r[2] >= full) for r in rows]
            print(f"{nm:10} {lab:7} {len(rows)} يوماً منذ {D.d[x[0]][:4]}: ربح {np.mean(w) * 100:.1f}% ({era(x, w)}) · متوسطُ الصفقة {np.mean([r[2] / r[1] - 1 for r in rows]) * 100:+.1f}% من كلفتها")


if __name__ == "__main__":
    for a in sys.argv[1:] or ["rule"]:
        {"fetch": fetch, "rule": show_rule, "search": show_search, "port": show_port, "launch": show_launch, "rate": show_rate}[a]()

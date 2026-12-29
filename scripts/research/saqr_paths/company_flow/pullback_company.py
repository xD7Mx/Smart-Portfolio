"""‏H281 — كولُ شركةٍ واحدةٍ بعد تراجعٍ في سوقٍ صاعد (المالك 2026-12-29: «انفيديا توجد لها عقود، و تسلا، ميتا، مايكروسوفت … وتناسب رأس مال المحفظة»).

الليلة: «قوّةُ التراجع» في ‏frames_call دون 30 عند الإغلاق. الشركة: من أكبر أربعين تداولاً بالدولار ليلتَها (بلا صناديق)، أعلى مجموع رتبٍ من ثلاث:
أقوى صعودٍ في ستّة أشهر، وأرخصُ عقدٍ نسبةً إلى حركة سهمه، وأعلى ارتباطٍ بـQQQ. العقد: درجتُه دون السعر بحركة يوم، وثمنُه يومَها ‏≤245$، وينتهي أوّلَ جمعةٍ بعد يومين فأكثر —
وهو ما كان متاحاً للشركات فعلاً — ولا إعلانَ أرباحٍ في عمره. الخروج: أمرُ ‎+10٪، وإلا آخرُ جلسةٍ من ثلاث.
التقلّبُ من عروض ‏post-no-preference/options على DoltHub (‏https://www.dolthub.com/repositories/post-no-preference/options، ‏CC BY-SA 4.0) ليلتَها، والسعرُ
داخل عمر العقد محسوبٌ منه: «قاسٍ» بفارق 4٪ وتقلّبٍ أغلى 3٪، و«مقيس» بفارق 2.5٪. وقبل 2019 لا عروض: التقلّبُ من حركة السهم بنسبتها المقيسة بعدها.

    BARS=<شموع الصندوقين> DOLT=<مجلّد q.db وevents.json> python3 pullback_company.py            (‏--old للسنوات 2007–2018، و‏--purse دفترٌ من 250$ لسنةٍ من كلّ بداية)
"""
import glob
import json
import math
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import frames_call as FC                                                      # noqa: E402

DATA, DOLT, CAP, FEE = os.path.join(os.path.dirname(HERE), "data"), os.environ.get("DOLT", "."), 245.0, 2.29
FUNDS = {"SPY", "QQQ", "IWM", "DIA", "XLK", "XLF", "XLE", "XLV", "XLI", "XLY", "XLP", "XLU", "SMH", "GLD", "SLV", "TLT"}
MODES = {"قاسٍ": dict(sp=.04, mk=1.03, fade=.03), "مقيس": dict(sp=.025, mk=1.0, fade=.025)}
N_ = np.vectorize(lambda x: .5 * (1 + math.erf(x / 2 ** .5)), otypes=[float])


def daily(path):
    j = json.load(open(path))["chart"]["result"][0]
    q, ix = j["indicators"]["quote"][0], (np.array(j["timestamp"]) // 86400).astype(int)
    adj = j["indicators"].get("adjclose", [{}])[0].get("adjclose", q["close"])
    d = pd.DataFrame({k: q[k] for k in ("open", "high", "low", "close", "volume")}, index=ix, dtype=float)
    f = np.array(adj, float) / d.close
    for k in ("open", "high", "low", "close"):
        d[k] *= f
    return d[~d.index.duplicated()].dropna()


def nights():
    """قوّةُ التراجع لكلّ يوم (الإغلاق)، وهي غيرُ معرَّفةٍ متى كان أحدُ الصندوقين دون متوسّط 200 يوم."""
    out = {}
    for old in ("-old", ""):
        try:
            (da, A), (db, B) = FC.load("SPY" + old), FC.load("QQQ" + old)
        except FileNotFoundError:
            continue
        (sa, ua), (sb, ub) = FC.strength(A, 77), FC.strength(B, 77)
        q = {d: (s, u) for d, s, u in zip(db, sb, ub)}
        for d, s, u in zip(da, sa, ua):
            if d in q and u and q[d][1]:
                out[(d - pd.Timestamp("1970-01-01").date()).days] = (s + q[d][0]) / 2
    if not any(d < 17000 for d in out):                                       # شموعُ 2006–2016 على الخادم وحده، ولياليها محفوظةٌ هنا
        for x in " ".join(ln for ln in open(os.path.join(os.path.dirname(HERE), "pullback_nights.txt"), encoding="utf-8") if ln[:1] != "#").split():
            out[(pd.Timestamp("20" + x[:6]) - pd.Timestamp("1970-01-01")).days] = float(x[7:])
    return out


def table(st):
    qr, P, F = np.log(daily(DATA + "/daily/QQQ.json").close).diff(), {}, []
    for f in sorted(glob.glob(DATA + "/*.json")):
        s = os.path.basename(f)[:-5]
        if s in FUNDS:
            continue
        try:
            P[s] = d = daily(f)
        except (KeyError, TypeError):                                         # ملفٌّ بلا شموع
            continue
        c, r = d.close, np.log(d.close).diff()
        z = pd.concat([r, qr], axis=1, keys="ab")
        F.append(pd.DataFrame({"s": s, "dd": d.index, "sd": r.rolling(20).std(), "s10": r.rolling(10).std(), "s60": r.rolling(60).std(), "m6": np.log(c.shift(5) / c.shift(126)),
                               "corr": z.a.rolling(60).corr(z.b).reindex(d.index), "dv": (c * d.volume).rolling(60).mean()}))
    T = pd.concat(F)
    T["st"] = T.dd.map(st)
    T = T[(T.st < 30) & (T.sd > 0) & T.m6.notna()].copy()
    T["dr"], T["mix"] = T.groupby("dd").dv.rank(ascending=False), ((T.s10 ** 2 + T.sd ** 2 + T.s60 ** 2) / 3) ** .5
    return P, T


def priced(T):
    """تقلّبُ العقد ليلتَها من أقرب انتهاء: الدرجةُ التي يتساوى عندها الكولُ والبوت، وسعرُ السهم منهما (بلا أثر تجزئةٍ لاحقة)."""
    import duckdb
    c = duckdb.connect(DOLT + "/q.db", read_only=True)
    c.execute("set threads=2")
    w = T[T.dd >= 17930][["s", "dd"]]
    c.register("w", w)
    R = c.execute("select q.s,q.dd,q.ee,q.k,q.c,(q.b+q.a)/2 m from q join w on q.s=w.s and q.dd=w.dd where q.dd in (%s) and q.s in (%s) and q.ee-q.dd between 5 and 40 and q.b>0 and q.a<q.b*1.6"
                  % (",".join(map(str, sorted(w.dd.unique()))), ",".join(f"'{x}'" for x in sorted(w.s.unique())))).df()
    R["t"] = np.where(R.c, "C", "P")
    Q = R.pivot_table(index=["s", "dd", "ee", "k"], columns="t", values="m", aggfunc="first").reset_index().dropna()
    Q["df"] = (Q.C - Q.P).abs()
    Q = Q.sort_values(["s", "dd", "ee", "df"]).drop_duplicates(["s", "dd", "ee"])
    Q["S"] = Q.k + Q.C - Q.P
    Q = Q[Q.df / Q.S < .03]
    n = [max(np.busday_count(np.datetime64(int(a), "D"), np.datetime64(int(b), "D")), 1) for a, b in zip(Q.dd, Q.ee)]
    Q["iv"] = (Q.C + Q.P) / Q.S / .7979 / np.sqrt(n)
    return T.merge(Q.sort_values("ee").drop_duplicates(["s", "dd"])[["s", "dd", "S", "iv"]], on=["s", "dd"])


def bs(S, K, s):
    s = max(s, 1e-5)
    d = math.log(S / K) / s + s / 2
    return float(S * N_(d) - K * N_(d - s))


def cost(val, itm, sp):
    """نصفُ الفارق: كاملٌ على القيمة الزمنيّة، وثلثُه تقريباً على ما هو داخل الربح."""
    return sp / 2 * (max(val - itm, 0) + .35 * itm)


def trade(d, x, v, ev, sp, mk, fade, deep=1.0, beta=-2.0, g=.10, H=3):
    """(ما دُفع، الربح، العائد، الجلسات) لعقدٍ واحدٍ درجتُه دون السعر بـ‏deep من حركة اليوم، بسعر السهم اليوم — أو لا شيء متى وقع إعلانٌ في عمره أو لم تكتمل أيّامُه."""
    ix = d.index.values
    i, e = np.searchsorted(ix, x), x + 2
    while (e + 3) % 7 != 4:                                                   # الجمعة
        e += 1
    if i >= len(ix) - 8 or ix[i] != x or any(x <= t <= e + 2 for t in ev):
        return None
    n = int(((ix > x) & (ix <= e)).sum())
    if n < 1:
        return None
    O, Hh, C = d.open.values, d.high.values, d.close.values
    S, v, m = C[i], v * mk, min(H, n)
    K = S * (1 - deep * v)
    vol = lambda p, k: v * math.exp(beta * math.log(p / S)) * (1 - fade * (k > 0))      # noqa: E731
    net = lambda val, p: val - cost(val, max(p - K, 0), sp)                              # noqa: E731
    a, out = bs(S, K, vol(S, 0) * n ** .5), None
    a += cost(a, S - K, sp)
    for j in range(1, m + 1):
        o = net(bs(O[i + j], K, vol(O[i + j], j) * (n - j + .76) ** .5), O[i + j])
        h = net(bs(Hh[i + j], K, vol(Hh[i + j], j) * max(n - j + .3, 1e-3) ** .5), Hh[i + j])
        if max(o, h) >= a * (1 + g):
            out = max(o, a * (1 + g))
            break
    if out is None:
        out = net(max(C[i + j] - K, 0) if j == n else bs(C[i + j], K, vol(C[i + j], j) * (n - j) ** .5), C[i + j])
    f = 100 * C[-1] / S
    p = (out - a) * f - FEE - (FEE if out * f > 2 else 0)
    return a * f, p, p / (a * f + FEE), j


def pick(z, parts):
    z = z.assign(sc=sum(z.groupby("dd")[p].rank(pct=True, ascending=a) for p, a in parts))
    return z.sort_values(["dd", "sc"]).groupby("dd").head(1)


def book(z, P, EV, mode, cap=None, deep=1.0, g=.10):
    r = [(t.s, t.dd, *w) for t in z.itertuples() if (w := trade(P[t.s], t.dd, t.iv, EV.get(t.s, ()), deep=deep, g=g, **MODES[mode]))]
    y = pd.DataFrame(r, columns=["s", "dd", "a", "p", "q", "j"]).merge(z, on=["s", "dd"])
    return y[[a * S / P[s].close.iloc[-1] <= cap for a, S, s in zip(y.a, y.S, y.s)]] if cap else y


def alone(z, P):
    """صفقةٌ واحدةٌ مفتوحةٌ في كلّ وقت."""
    o, busy = [], -1
    for r in z.sort_values("dd").itertuples():
        if r.dd >= busy:
            o.append(r.Index)
            ix = P[r.s].index.values
            busy = ix[np.searchsorted(ix, r.dd) + r.j]
    return z.loc[o]


def purse(z, P, parts, days=365, cash=250.0):
    """(الرصيدُ الأخير، أدناه) لدفترٍ يبدأ كلَّ خمسة عشر يوماً: كلَّ ليلةٍ أوّلُ ما يكفيه الرصيدُ في الترتيب، وصفقةٌ واحدةٌ مفتوحة."""
    now = [S / P[s].close.iloc[-1] for S, s in zip(z.S, z.s)]                             # ثمنُه وربحُه بدولار ليلته
    z = z.assign(cost=z.a * now, pl=z.p * now)
    G, out = {d: x for d, x in z.groupby("dd")}, []
    for start in range(int(min(G)), int(max(G)) - days, 15):
        v, low, busy = cash, cash, -1
        for d in sorted(x for x in G if start <= x <= start + days):
            x = G[d][G[d].cost <= min(CAP, v - FEE)] if d >= busy else ()
            if len(x):
                r = x.loc[sum(x[p].rank(pct=True, ascending=a) for p, a in parts).sort_values(kind="stable").index[0]]
                v, ix = v + r.pl, P[r.s].index.values
                low, busy = min(low, v), ix[np.searchsorted(ix, d) + int(r.j)]
        out.append((v, low))
    return np.array(out)


def say(z, eras):
    y = (1970 + z.dd / 365.2425).astype(int)
    f = lambda g: "—" if len(g) < 4 else f"{len(g)} {100 * (g.q > 0).mean():.0f}٪{100 * g.q.mean():+.0f}"      # noqa: E731
    return f"{f(z)} t{z.q.mean() / z.q.std() * len(z) ** .5:+.1f} [" + " | ".join(f(z[(y >= a) & (y <= b)]) for a, b in eras) + f"] ثمنُه {z.a.median():.0f}$"


if __name__ == "__main__":
    P, T = table(nights())
    EV = {s: [(pd.Timestamp(str(x if isinstance(x, str) else x[0])[:10]) - pd.Timestamp("1970-01-01")).days for x in v or []] for s, v in json.load(open(DOLT + "/events.json")).items()}
    if "--old" in sys.argv:
        U = T[(T.dr <= 40) & (T.dd < 17930)].copy()
        U["iv"], U["S"] = U.mix * 1.01, 1.0
        for nm, parts in (("قوّةٌ وارتباط", (("m6", False), ("corr", False))), ("عكسُهما", (("m6", True), ("corr", True)))):
            print(nm, "·".join(f" {m}: {say(alone(book(pick(U, parts), P, EV, m), P), ((2007, 2009), (2010, 2012), (2013, 2015), (2016, 2019)))}" for m in MODES), flush=True)
    else:
        U = priced(T[T.dr <= 110])
        U["cheap"], U["dr"] = U.iv / U.sd, U.groupby("dd").dv.rank(ascending=False)
        U, best = U[U.dr <= 40], (("m6", False), ("cheap", True), ("corr", False))
        for g, deep in ((.50, 0), (.10, 1.0)) if "--purse" in sys.argv else ():
            for m in MODES:
                a = purse(book(U, P, EV, m, None, deep, g), P, best)
                print(f"دفترُ 250$ سنةً بهدف {g:+.0%} {m}: {len(a)} بداية · وسيطُ نهايته {np.median(a[:, 0]):.0f}$ (ربعُها الأدنى {np.quantile(a[:, 0], .25):.0f} والأعلى {np.quantile(a[:, 0], .75):.0f}) · فوق البداية {np.mean(a[:, 0] > 250):.0%} · نزل دون 100$ {np.mean(a[:, 1] < 100):.0%}", flush=True)
        for m, deep in ((m, x) for m in MODES for x in (0, 1.0) if "--purse" not in sys.argv):
            z = alone(pick(book(U, P, EV, m, CAP, deep), best), P)
            print(m, f"داخل السعر بـ{deep:g} من حركة اليوم", say(z, ((2019, 2020), (2021, 2022), (2023, 2024), (2025, 2026))), "العهدان", say(z, ((2019, 2021), (2022, 2026))), dict(list(z.s.value_counts().items())[:6]), flush=True)

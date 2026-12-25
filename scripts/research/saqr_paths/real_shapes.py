"""‏H195 — أفضلُ شكلٍ لعقود «اليوم التالي» بأسعارٍ حقيقيّة: كلُّ فارقٍ صاعدٍ وهابطٍ وكلُّ كولٍ وبوتٍ منفرد، في ليالي القوّة وفي كلّ حالٍ أخرى للسوق.

المصدر كما في real_night.py (‏Dubach، رخصة MIT). يُشترى بالعرض ويُباع بالطلب عند الإغلاق، ويُحسم بإغلاق يوم الانتهاء، والعمولةُ 2.29$ على ثلاثة عقود.

    PYTHONPATH=<duckdb> python real_shapes.py build <e.db> <مجلّد الحفظ> [بعد كم جلسةٍ ينتهي 1]      مرّةً واحدة: مصفوفةُ العائد لكلّ شكلٍ وليلة
    python real_shapes.py cap <مجلّد الحفظ>                                   ليالي القوّة: أعلى نموٍّ لأيّ خلطة، ثمّ ما اختير من عهدٍ يُمتحن على الآخر
    python real_shapes.py scan <مجلّد الحفظ> [SPY|QQQ|IWM]                    كلُّ حالٍ × كلُّ شكل: لا يُعرض إلا ما ربح في العهدين معاً
"""
import contextlib
import io
import sys

ARG = sys.argv[1:]
sys.argv = ["x", "none"]
import numpy as np  # noqa: E402

with contextlib.redirect_stdout(io.StringIO()):
    import week_goal as G
D, Q, n = G.D, G.Q, G.n
import datetime as T  # noqa: E402

DD = np.array([(T.date.fromisoformat(d) - T.date(1970, 1, 1)).days for d in D.d])
Z = np.round(np.arange(-2, 2.01, .25), 2)
WD = (1, 2, 3, 5, 10)
FEE = 2.29 / 300
CUT = (T.date(2022, 11, 1) - T.date(1970, 1, 1)).days
NAMES = [f"صاعد {z:+} عرض {w}" for z in Z for w in WD] + [f"هابط {z:+} عرض {w}" for z in Z for w in WD] + [f"كول {z:+}" for z in Z] + [f"بوت {z:+}" for z in Z]


def build(db, out, H=1):
    import duckdb
    con = duckdb.connect(db, read_only=True)
    con.execute("set threads=3")
    for s in ("SPY", "QQQ", "IWM"):
        px = dict(con.execute("select dd, c from p where s = ?", [s]).fetchall())
        con.execute("create or replace temp table nx(d int, e int)")
        con.executemany("insert into nx values (?, ?)", [(int(a), int(b)) for a, b in zip(DD, DD[H:]) if a >= 14600])
        B = {}
        for d, k, c, b, a in con.execute("select dd, k, c, b, a from e join nx on dd = d and ee = nx.e where s = ? and a > 0 and b >= 0 and a >= b", [s]).fetchall():
            B.setdefault(d, ({}, {}))[0 if c else 1][round(float(k), 2)] = (b, a)
        X, sg = np.full((n, len(NAMES)), np.nan), np.full(n, np.nan)
        COST = np.full((n, len(NAMES)), np.nan)
        for i in range(n - H):
            d = int(DD[i])
            if d not in B or d not in px or int(DD[i + H]) not in px:
                continue
            C, P = B[d]
            K = np.array(sorted(set(C) & set(P)))
            if len(K) < 8:
                continue
            s0, s1 = px[d], px[int(DD[i + H])]
            j = np.argmin(np.abs([(C[k][0] + C[k][1] - P[k][0] - P[k][1]) / 2 for k in K]))
            k = K[j]
            F = k + (C[k][0] + C[k][1] - P[k][0] - P[k][1]) / 2
            if abs(F / s0 - 1) > .004:                                       # لقطةٌ لا توافق الإغلاق
                continue
            v = (C[k][0] + C[k][1] + P[k][0] + P[k][1]) / 2 / s0 * 1.2533
            sg[i] = v
            f = s0 / 733.0
            near = lambda x: K[np.argmin(np.abs(K - x))]                      # noqa: E731
            r, cc = [], []
            for up in (True, False):
                for z in Z:
                    a = near(s0 * np.exp(z * v))
                    if abs(np.log(a / s0) - z * v) > .3 * v + 1.0 / s0:
                        a = None
                    for w in WD:
                        b = near(a - w * f if up else a + w * f) if a is not None else None
                        if b is None or b == a or abs(abs(a - b) - w * f) > max(.51, .35 * w * f):
                            r.append(np.nan)
                            cc.append(np.nan)
                            continue
                        h = abs(a - b)
                        if up:                                                # يربح كلَّه فوق ‏a
                            cost = min(h - (P[a][0] - P[b][1]), C[b][1] - C[a][0])
                            pay = min(max(s1 - b, 0), h)
                        else:                                                 # يربح كلَّه تحت ‏a
                            cost = min(h - (C[a][0] - C[b][1]), P[b][1] - P[a][0])
                            pay = min(max(b - s1, 0), h)
                        cost += FEE * h / (3 * f) * f
                        r.append(pay / cost if cost > .02 * h else np.nan)
                        cc.append(cost / h * w * 100)                          # بمقياس مؤشّرٍ عند 7,330: عرضُ ‏w نقاطٍ من XSP
            for call in (True, False):
                for z in Z:
                    a = near(s0 * np.exp(z * v))
                    q = (C if call else P)[a]
                    cost = q[1] + FEE * f
                    pay = max(s1 - a, 0) if call else max(a - s1, 0)
                    good = q[1] >= .03 and abs(np.log(a / s0) - z * v) <= .3 * v + 1.0 / s0
                    r.append(pay / cost if good else np.nan)
                    cc.append(cost / f * 100)
            X[i], COST[i] = r, cc
        np.savez_compressed(f"{out}/{s}{H if H > 1 else ''}.npz", X=X, sg=sg, C=COST)
        print(s, np.isfinite(sg).sum(), "ليلة")


def load(out, s):
    z = np.load(f"{out}/{s}.npz")
    return z["X"], z["sg"], z["C"]


def best(x, steps=3000):
    w = np.full(x.shape[1], 1 / x.shape[1])
    for _ in range(steps):
        w = w * (x / (x @ w)[:, None]).mean(0)
        w /= w.sum()
    return w


def stat(r, yrs):
    q = r.mean() / r.std()
    return f"{len(r)} ليلة نجح {100 * (r > 0).mean():.0f}٪ {100 * r.mean():+.1f}٪ t {q * len(r) ** .5:+.1f}"


if __name__ == "__main__" and ARG:
    if ARG[0] == "build":
        build(ARG[1], ARG[2], int(ARG[3]) if len(ARG) > 3 else 1)
    if ARG[0] == "cap":
        X, sg, C = load(ARG[1], "SPY")
        S = np.where(G.sig & np.isfinite(sg) & (DD >= 16800))[0]
        ok = np.isfinite(X[S]).mean(0) > .97
        A = np.c_[np.ones(len(S)), np.where(np.isfinite(X[S][:, ok]), X[S][:, ok], 1.0)]
        nm = ["نقد"] + [a for a, b in zip(NAMES, ok) if b]
        old = DD[S] < CUT
        yrs = [(DD[S][m].max() - DD[S][m].min()) / 365.25 for m in (old, ~old)]
        wk = lambda g, y, full: 100 * (np.exp(np.log(g).mean() * full / 52) - 1)     # noqa: E731
        full = 62                                                            # ليالي القوّة في السنة منذ 2023 بعقدٍ كلَّ يوم
        for lab, a, b in (("من القديم إلى الحديث", old, ~old), ("من الحديث إلى القديم", ~old, old)):
            w = best(A[a])
            top = np.argsort(-w)[:5]
            print(f"{lab}: سقفُ العهد نفسِه {wk(A[a] @ w, 0, full):+.1f}٪ في الأسبوع · وعلى العهد الآخر {wk(np.maximum(A[b] @ w, 1e-3), 0, full):+.1f}٪ · الخلطة: " + " · ".join(f"{nm[j]} {100 * w[j]:.0f}٪" for j in top if w[j] > .02))
            for f in (.2, .35, .5):
                j = nm.index("صاعد -0.5 عرض 3")
                print(f"    القاعدةُ الحالية بحصّة {f}: {wk(1 + f * (A[a][:, j] - 1), 0, full):+.1f}٪ ثمّ {wk(1 + f * (A[b][:, j] - 1), 0, full):+.1f}٪")
        print("كلُّ شكلٍ وحدَه (t العهدين معاً):")
        r = [(min(((A[m][:, j] - 1).mean() / (A[m][:, j] - 1).std() * m.sum() ** .5) for m in (old, ~old)), j) for j in range(1, A.shape[1])]
        for t, j in sorted(r, reverse=True)[:14]:
            x = A[:, j] - 1
            print(f"   {nm[j]}: قديم {stat(x[old], 0)} · حديث {stat(x[~old], 0)} · أفضلُ نموٍّ {max(wk(np.maximum(1 + f * x, 1e-3), 0, full) for f in np.arange(.02, 1, .02)):+.1f}٪")


def states(sg):
    """أحوالُ السوق عند الإغلاق، كلُّها ممّا يُعرف قبله؛ وثمنُ عقد الغد نفسُه (غالٍ أو رخيص) منها."""
    c, z1, v = D.c, Q.z1, D.vix
    rs, ab, run = Q.rsi2, D.c > D.ma, np.zeros(n)
    for j in range(1, n):
        run[j] = (run[j - 1] + 1 if run[j - 1] > 0 else 1) if c[j] > c[j - 1] else (run[j - 1] - 1 if run[j - 1] < 0 else -1)
    r1 = np.r_[np.nan, np.diff(np.log(c))]
    rv = lambda k: np.r_[np.full(k, np.nan), [r1[i - k + 1:i + 1].std() for i in range(k, n)]]     # noqa: E731
    dv = np.r_[np.nan, v[1:] / v[:-1] - 1]
    wd = np.array([T.date.fromisoformat(d).weekday() for d in D.d])
    dm = np.array([int(d[8:10]) for d in D.d])
    gap = np.r_[np.diff(DD), 1]
    rich = sg / rv(10)
    rvx = sg / (v / 100 / 252 ** .5)
    med = lambda x, k=120: np.array([np.nan if i < 30 else np.nanmedian(x[max(0, i - k):i]) for i in range(n)])     # noqa: E731
    no = ~G.sig
    S = {"كلُّ ليلة": np.ones(n, bool), "القوّة": G.sig, "سائرُ الليالي": no, "فوق 200 بلا قوّة": no & ab, "تحت 200": ~ab,
         "ثلاثةٌ هابطة فوق 200": ab & (run <= -3), "هابطان فوق 200": ab & (run == -2), "هابطٌ واحد فوق 200": ab & (run == -1), "ثلاثةٌ صاعدة": run >= 3, "خمسةٌ صاعدة": run >= 5,
         "RSI2 دون 10 فوق 200": ab & (rs < 10), "RSI2 دون 10 تحت 200": ~ab & (rs < 10), "RSI2 فوق 95": rs > 95, "RSI2 فوق 90 تحت 200": ~ab & (rs > 90), "RSI2 بين 40 و70 فوق 200": ab & (rs > 40) & (rs < 70),
         "هبوطُ اليوم وحدةٌ فأكثر": z1 <= -1, "هبوطُ اليوم وحدةٌ ونصف": z1 <= -1.5, "صعودُ اليوم وحدةٌ فأكثر": z1 >= 1, "صعودُ وحدةٍ بلا قوّة": no & (z1 >= 1), "يومٌ ساكن": np.abs(z1) < .2,
         "الخوفُ يقفز 10٪": dv >= .1, "الخوفُ ينزل 5٪": dv <= -.05, "ينزل 5٪ بلا قوّة": no & (dv <= -.05), "الخوفُ فوق 25": v >= 25, "الخوفُ دون 14": v < 14, "دون 14 بلا قوّة": no & (v < 14),
         "عقدُ الغد رخيص": rvx < .85 * med(rvx), "عقدُ الغد غالٍ": rvx > 1.2 * med(rvx), "أرخصُ من تذبذب عشرة": rich < .7, "أغلى من تذبذب عشرة": rich > 1.6, "غالٍ وفوق 200": ab & no & (rvx > 1.2 * med(rvx)),
         "إغلاقٌ عند القاع": no & (Q.pos < .1), "إغلاقٌ عند القمّة بلا قوّة": no & (Q.pos > .9), "قبل عطلةٍ أو نهاية أسبوع": gap >= 3, "وسطَ الأسبوع": gap == 1,
         "أوّلُ الشهر وآخرُه": (dm >= 28) | (dm <= 3), "أسبوعُ الاستحقاق": (dm >= 14) & (dm <= 20)}
    for k, nm in enumerate(("الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة")):
        S["ليلةُ " + nm] = wd == k
        S[f"ليلةُ {nm} بلا قوّة"] = no & (wd == k)
    return {k: np.nan_to_num(m).astype(bool) for k, m in S.items()}


def scan(out, s, need=2.0):
    X, sg, C = load(out, s)
    old, new, early = (DD >= 16800) & (DD < CUT), DD >= CUT, DD < 16800
    S, hits, tried = states(sg), [], 0
    ol = (int("".join(z for z in s if z.isdigit()) or 1)) ** .5                                  # الصفقاتُ المتداخلة تُنقص ‏t
    tv = lambda x: x.mean() / x.std() * len(x) ** .5 / ol if len(x) > 3 and x.std() > 0 and (x < -.3).sum() >= 2 else 0       # noqa: E731  ما لم يخسر قطُّ لا يُحكم عليه
    for nm, m in S.items():
        for j in range(X.shape[1]):
            g = m & np.isfinite(X[:, j])
            a, b, e = X[g & old, j] - 1, X[g & new, j] - 1, X[g & early, j] - 1
            if len(a) < 30 or len(b) < 30:
                continue
            tried += 1
            if min(tv(a), tv(b)) >= need:
                hits.append((min(tv(a), tv(b)), nm, NAMES[j], a, b, e, np.nanmean(C[g, j])))
    print(f"══ {s}: {tried} تجربة، ربح منها في العهدين {len(hits)}")
    seen = {}
    for t, nm, sh, a, b, e, c in sorted(hits, key=lambda x: -x[0]):
        seen[nm] = seen.get(nm, 0) + 1
        if seen[nm] <= 3:
            print(f"  {nm} · {sh} ({c:.0f}$): قديم {stat(a, 0)} · حديث {stat(b, 0)}" + (f" · 2010–2015 {stat(e, 0)}" if len(e) >= 20 else ""))
    print("   عددُ الأشكال الناجحة لكلّ حال: " + " · ".join(f"{k} {v}" for k, v in sorted(seen.items(), key=lambda x: -x[1])))


if __name__ == "__main__" and ARG and ARG[0] == "scan":
    scan(ARG[1], ARG[2] if len(ARG) > 2 else "SPY", float(ARG[3]) if len(ARG) > 3 else 2.0)

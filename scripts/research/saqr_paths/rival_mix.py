"""‏H233 — نمطُ المنافس ومعه ما عندنا (المالك 2026-12-26: «خلينا نركب معه خططنا الناجحة ماكتشفناه او استنتجناه او الارشيف او المسارات او الخطط او مؤشرات التطبيق حتى نصل لنمط قوي»).

كلُّ إشارةٍ من ‏rival_day.py (شارتُ نصف الساعة لـSPY أو QQQ) بصفقة S&P نفسِها: عقدان لليوم نفسِه عند السعر الحالي بنقطتين إلى الإغلاق، بثمن السوق (‏0.71) وفوقه 3$ والعمولة.
وعندها كلُّ قراءةٍ معروفةٍ قبل الشراء: ليلةُ الإشارة والارتداد وخطوطُ اليوم والأسبوع، والقراءاتُ السبع، وCVD، وRSI والدايفرجنس، والأطرُ الأخرى، والخوف، والوقتُ والحركة.
يُختار على 2017–2026 وحدَها، ثمّ يُجمَّد ويُمتحن على 2007–2016 من الخادم.

    BARS=<مجلّد الشموع> python rival_mix.py           كلُّ قراءةٍ وحدَها ثمّ كلُّ اثنتين، أمام قراءاتٍ مزاحةٍ عشوائيّاً (وعلى الخادم: مهمّة ibkr_measure)
"""
import os
import sys

sys.argv = ["x", "none"]
import numpy as np                              # noqa: E402

import rival_day as D                           # noqa: E402
import rsi_trend as RT                          # noqa: E402

X, M, O = D.X, D.X.M, D.X.O


def wave(A, m):
    """موجةُ المتوسّطين (2 فوق 42) المفتوحةُ عند كلّ خمس دقائق، من آخر شمعةٍ مكتملة على إطار ‏5×m."""
    Z, last = M.bars(A, m)
    o, h, lo, c = Z[:, 0], Z[:, 1], Z[:, 2], Z[:, 3]
    k = (o + h + lo + c) / 4
    f = M.ha_open(o, k)
    k = (f + np.maximum(h, np.maximum(f, k)) + np.minimum(lo, np.minimum(f, k)) + k) / 4
    return (D.ema(k, 2) > D.ema(k, 42))[last]


def table(tail=""):
    V = O.vix()
    keys = sorted(V)
    ds, A, C, tot, sg, pv = X.Q.model("SPY" + tail, V, keys)
    n, ix = len(ds), {str(d): j for j, d in enumerate(ds)}
    qs, QA = X.Q.model("QQQ" + tail, V, keys)[:2]
    H, L, cl, op = np.nanmax(A[:, :, 1], 1), np.nanmin(A[:, :, 2], 1), C[:, 77], A[:, 0, 0]
    prev = lambda v: np.r_[np.nan, np.asarray(v, float)[:-1]]                                      # noqa: E731
    top = lambda k: np.array([np.nan if i < k else cl[i - k + 1:i + 1].max() for i in range(n)])  # noqa: E731
    day, F = X.chart(ds, A, C, pv), {}                                                             # معروفٌ من أمس
    for k, v in day.items():
        F[k] = np.repeat((v > 0)[:, None], 78, 1)
    full = lambda v: np.repeat(np.asarray(v, bool)[:, None], 78, 1)                                # noqa: E731
    ma = np.array([np.nan if i < 199 else cl[i - 199:i + 1].mean() for i in range(n)])
    high = (cl >= top(200)) & (cl > ma)
    F["أمس ليلةُ إشارة"] = full(prev(high) == 1)
    F["ليلةُ إشارةٍ خلال أسبوع"] = full([high[max(0, i - 5):i].any() for i in range(n)])
    own = (cl >= top(20)) & (cl > ma)                                                              # إشارةُ الخطّة نفسِها (‏saqr_range.strong)
    F["ليلةُ الخطّة خلال أسبوع"] = full([own[max(0, i - 5):i].any() for i in range(n)])
    F["أمس أعلى إغلاق 20"] = full(prev(cl >= top(20)) == 1)
    r2 = RT.rsi(cl, 2)
    F["ارتداد: RSI(2) دون 20"] = full(prev(r2) < 20)
    F["ارتداد: أدنى إغلاق خمسة"] = full(prev([i >= 5 and cl[i] <= cl[i - 4:i + 1].min() for i in range(n)]) == 1)
    F["أمس هبط 1٪"] = full(prev(np.r_[0, cl[1:] / cl[:-1] - 1]) < -.01)
    F["RSI اليوم فوق 50"] = full(prev(RT.rsi(cl, 14)) > 50)
    v10 = np.array([np.nan if i < 9 else pv[i - 9:i + 1].mean() for i in range(n)])
    F["الخوفُ دون معدّله"], F["الخوفُ دون 15"], F["الخوفُ نزل أمس"] = full(pv < v10), full(pv * 100 * 252 ** .5 < 15), full(np.r_[False, pv[1:] < pv[:-1]])
    F["موجةُ اليوم مفتوحة"] = full(prev(D.ema((H + L + cl + op) / 4, 2) > D.ema((H + L + cl + op) / 4, 42)) == 1)
    G = O.F.agree(A)
    for z, nm in enumerate(("فوق المحور", "فوق VWAP", "فوق الافتتاح", "فوق متوسّط الساعات", "فوق متوسّط 15 دقيقة", "أمس فوق متوسّط الأيّام", "صاعدٌ في آخر ساعة")):
        F[nm] = G[:, :, z] > 0
    for q in (3, 5, 7):
        F[f"القراءاتُ السبع ≥{q}"] = tot >= q
    F["CVD القويّ اليوم"] = np.maximum.accumulate(X.signal(A, tot, back=40) > 0, 1)
    d1 = M.cvd(A.reshape(-1, 5), 78).reshape(n, 78)
    F["دلتا اليوم موجبة"] = d1 > 0
    for m, nm in ((1, "5"), (3, "15"), (6, "30"), (13, "65")):
        Z, last = M.bars(A, m)
        F[f"CVD أخضر على {nm}"], F[f"RSI فوق 50 على {nm}"] = M.color(Z)[0][last] > 0, (RT.rsi(Z[:, 3], 14) > 50)[last]
        if m != 6:
            F[f"الموجةُ مفتوحةٌ على {nm}"] = wave(A, m)
    Z, last = M.bars(A, 1)
    R = RT.read(Z[:, 1], Z[:, 2], Z[:, 3], np.sign(Z[:, 3] - RT.ema(Z[:, 3], 200)), L=3, keep=1)[0]
    F["دايفرجنسٌ خفيٌّ اليوم"], F["دايفرجنسٌ معتادٌ اليوم"] = (np.maximum.accumulate(R[k].reshape(n, 78) > 0, 1) for k in ("DH2", "DR"))
    F["فوق متوسّط 200 على 5"] = (Z[:, 3] > RT.ema(Z[:, 3], 200)).reshape(n, 78)
    F["فوق قمّة أمس"] = C > prev(H)[:, None]
    F["فوق قمّة أوّل نصف ساعة"] = C > A[:, :6, 1].max(1)[:, None]
    full_day = pv[:, None]
    F["صعد أكثرَ من نصف حركته"], F["اليومُ أحمر حتى الآن"] = np.log(C / op[:, None]) > .5 * full_day, C < prev(cl)[:, None]
    vol = np.cumsum(A[:, :, 4], 1)
    F["حجمٌ فوق المعتاد"] = np.stack([vol[i] > np.median(vol[max(0, i - 20):i], 0) if i else vol[i] < 0 for i in range(n)])
    qx = {str(d): j for j, d in enumerate(qs)}
    rel = np.zeros((n, 78), bool)
    for i, d in enumerate(ds):
        if (j := qx.get(str(d))) and i:
            rel[i] = QA[j, :, 3] / QA[j - 1, 77, 3] > C[i] / cl[i - 1]
    F["QQQ أقوى من SPY"] = rel
    F["قبل 12:00"], F["قبل 11:00"] = (np.repeat((np.arange(78) < k)[None], n, 0) for k in (30, 18))
    for w, nm in enumerate(("الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة")):
        F[nm] = full([d.weekday() == w for d in ds])
    # الإشارات
    S = []
    for nm in ("SPY", "QQQ"):
        T = A if nm == "SPY" else QA
        Z, last = M.bars(T, 6)
        col = M.color(Z)[0][last]
        for a, b, end in D.alerts(T, step=D.STEP[nm]):
            a, b = int(a), int(b)
            j = a if nm == "SPY" else ix.get(str(qs[a]))
            if j is not None and j >= 205 and D.LO <= b < D.HI and np.isfinite(sg[j, b]):
                S.append((j, b, nm == "QQQ", col[a, b] > 0, T[a, b, 3] / end - 1 < 1.5 * pv[j]))
    S.sort()
    i, k = np.array([s[0] for s in S]), np.array([s[1] for s in S])
    c, p = X.pair(A, C, sg, i, k, 738.0, 2, 0, D.DEAR)
    E = {nm: v[i, k] for nm, v in F.items()}
    E.update({"من QQQ": np.array([s[2] for s in S]), "لونُ CVD": np.array([s[3] for s in S]), "الإلغاءُ قريب": np.array([s[4] for s in S])})
    cq = np.full(n, np.nan)
    for j, d in enumerate(ds):
        if (z := qx.get(str(d))) is not None:
            cq[j] = QA[z, 77, 3]
    return dict(n=n, ds=ds, i=i, k=k, c=c + 3, p=p - 3, E=E, A=A, C=C, sg=sg, tot=tot, red=X.signal(A, tot, back=40) < 0, week=day["هايكن آشي الأسبوع"], cq=cq)


def bounce(c, up3=3.0):
    """الارتداد (‏D1098) على إغلاقات المؤشّر: نصيبُ الرصيد الداخلِ عند إغلاق كلّ يوم، وعائدُ صندوقه الثلاثيّ إلى الإغلاق التالي."""
    n, r = len(c), RT.rsi(c, 2)
    ma = np.array([np.nan if i < 199 else c[i - 199:i + 1].mean() for i in range(n)])
    f, w, pos = np.zeros(n), np.r_[up3 * (c[1:] / c[:-1] - 1), 0.0], None
    for i in range(205, n - 1):
        up = c[i] > ma[i]
        if pos:
            pos["age"] += 1
            pos["v"] += pos["f"] * w[i - 1]
            pos["broke"] |= not up
            out = (r[i] > 70 and (pos["v"] > .004 or pos["broke"])) if pos["calm"] else (pos["v"] > .004 or pos["age"] >= 10)
            if out:
                pos = None
                continue
            if pos["calm"] and pos["n"] < 4 and c[i] < pos["last"]:
                pos["f"], pos["n"], pos["last"] = (.1, .3, .6, 1.0)[pos["n"]], pos["n"] + 1, c[i]
        elif up and r[i] < 25 and r[i - 1] < 25:
            pos = dict(calm=True, f=.1, n=1, last=c[i], v=0., age=0, broke=False)
        elif not up and r[i] < 10:
            pos = dict(calm=False, f=.5, n=9, last=c[i], v=0., age=0, broke=False)
        if pos:
            f[i] = pos["f"]
    return f, w


def puts(T, sel, otm=.0025, dear=1.16):
    """بوتٌ واحدٌ على S&P عند أوّل لحظةٍ يصحّ فيها الشرط (10:10 إلى 12:00) يُباع 15:55، بثمنٍ أغلى 16٪ كما يسعّره السوقُ وقتَ الهبوط (‏H196)."""
    b = sel.copy()
    b[:205], b[:, :7], b[:, 30:] = False, False, False
    b &= np.isfinite(T["sg"])
    i = np.where(b.any(1))[0]
    k, S = b[i].argmax(1), np.full(len(i), 738.0)
    g, K = 738.0 / T["A"][i, k + 1, 0], np.round(S * (1 - otm))
    c = 100 * (X.opt(S, K, T["sg"][i, k] * dear, False) * 1.01 + .005) + X.FEE
    e = 100 * np.maximum(X.opt(g * T["C"][i, 76], K, T["sg"][i, 76] * dear, False) * .99 - .005, 0)
    return i, c, e - np.where(e > X.FEE, X.FEE, 0)


def pick(T, u):
    """أوّلُ إشارةٍ في اليوم من التي تحقّق الشرط."""
    z = np.where(u)[0]
    return z[np.unique(T["i"][z], return_index=True)[1]]


def say(T, z):
    h, out = T["n"] // 2, []
    for u in (T["i"][z] < h, T["i"][z] >= h):
        p, c = T["p"][z][u], T["c"][z][u]
        out.append(f"{len(p)}ص {100 * (p > 0).mean():.0f}٪ {p.mean():+.1f}$ t{X.t(p / c):+.1f}" if len(p) > 9 else f"{len(p)}ص")
    return " | ".join(out)


def score(T, z):
    h, r = T["n"] // 2, []
    for u in (T["i"][z] < h, T["i"][z] >= h):
        q = (T["p"][z] / T["c"][z])[u]
        r.append((X.t(q) if len(q) >= 25 else -9, q.mean() if len(q) else -9, len(q)))
    return r


def main():
    for tail in ("-old", ""):
        if not os.path.exists(os.path.join(O.BARS, "SPY" + tail + ".csv.gz")):
            continue
        T = table(tail)
        E, on = T["E"], T["E"]["لونُ CVD"]
        base = {"المعمولُ به (لونُ CVD قبل 12:00)": on & E["قبل 12:00"], "كلُّ الإشارات بلا شرط": np.ones(len(on), bool)}
        print(f"══ S&P {T['ds'][205]} ← {T['ds'][-1]}، والنصفان عند {T['ds'][T['n'] // 2]}")
        for bn, b in base.items():
            print(f"── {bn}: {say(T, pick(T, b))}")
            rows = []
            for nm, v in E.items():
                y, x = pick(T, b & v), pick(T, b & ~v)
                if min(len(y), len(x)) < 25:
                    continue
                a, z = score(T, y), score(T, x)
                rows.append((min(a[0][1] - z[0][1], a[1][1] - z[1][1]), max(a[0][1] - z[0][1], a[1][1] - z[1][1]), nm, say(T, y), say(T, x)))
            for lo, hi, nm, y, x in sorted(rows, key=lambda r: -(r[0] + r[1])):
                if lo > 0 or hi < 0:
                    print(f"  {nm}: {y}  ‖ وبعكسه: {x}")


POINTS = ("لونُ CVD", "قبل 12:00", "CVD أخضر على 15", "RSI فوق 50 على 65", "فوق قمّة أوّل نصف ساعة", "QQQ أقوى من SPY", "القراءاتُ السبع ≥7", "الخوفُ دون معدّله", "هايكن آشي اليوم")


def points():
    """كم قراءةً من التسع (اختيرت على 2017–2026 وحدَها) توافق النمط؟ عددُها بلا أوزان، ثمّ بأشكال العقد."""
    for tail in ("-old", ""):
        if not os.path.exists(os.path.join(O.BARS, "SPY" + tail + ".csv.gz")):
            continue
        T = table(tail)
        n, E, q = T["n"], T["E"], sum(T["E"][k].astype(int) for k in POINTS)
        print(f"══ S&P {T['ds'][205]} ← {T['ds'][-1]}، والنصفان عند {T['ds'][n // 2]}")
        for lo, hi in ((0, 3), (4, 4), (5, 5), (6, 6), (7, 7), (8, 9)):
            print(f"  {lo} إلى {hi} من تسع: {say(T, pick(T, (q >= lo) & (q <= hi)))}")
        on = T["E"]["لونُ CVD"]
        for nm, u in (("المعمولُ به", on & E["قبل 12:00"]), ("ستٌّ فأكثر", q >= 6), ("سبعٌ فأكثر", q >= 7), ("ثمانٍ فأكثر", q >= 8), ("كما في الخادم: ثمانٍ ومنها اللونُ وقبلُ الظهر", (q >= 8) & on & E["قبل 12:00"]), ("ستٌّ فأكثر قبل 12:00", (q >= 6) & E["قبل 12:00"]), ("سبعٌ فأكثر قبل 12:00", (q >= 7) & E["قبل 12:00"]),
                      ("المعمولُ به ومعه RSI الساعة", on & E["قبل 12:00"] & E["RSI فوق 50 على 65"]), ("المعمولُ به وفوق قمّة نصف الساعة", on & E["قبل 12:00"] & E["فوق قمّة أوّل نصف ساعة"]),
                      ("المعمولُ به ومعه الاثنان", on & E["قبل 12:00"] & E["RSI فوق 50 على 65"] & E["فوق قمّة أوّل نصف ساعة"]),
                      ("المعمولُ به بلا ليلة إشارةٍ خلال أسبوع", on & E["قبل 12:00"] & ~E["ليلةُ إشارةٍ خلال أسبوع"]),
                      ("كما في الخادم: بلا ليلةٍ للخطّة خلال أسبوع", on & E["قبل 12:00"] & ~E["ليلةُ الخطّة خلال أسبوع"]), ("والباقي: بعد ليلةٍ للخطّة", on & E["قبل 12:00"] & E["ليلةُ الخطّة خلال أسبوع"])):
            z = pick(T, u)
            print(f"  {nm}: {len(z) / (n - 205) * 252:.0f}/سنة · {say(T, z)} · {X.scale(n, T['i'][z], T['c'][z], T['p'][z])}")
            if nm in ("المعمولُ به", "ستٌّ فأكثر", "سبعٌ فأكثر", "المعمولُ به ومعه الاثنان") or nm.startswith("كما في الخادم"):
                i, k, old = T["i"][z], T["k"][z], (T["c"], T["p"])
                for off, wd in ((0, 3), (0, 1), (.25, 2), (.5, 2), (.5, 3), (-.25, 2), (-.5, 2), (-.5, 3), (-1, 3)):
                    r = []
                    for dear in (D.DEAR, 1.0):                                    # وما بَعُد فوق السعر يُحكم بأغلى الثمنين
                        c, p = X.pair(T["A"], T["C"], T["sg"], i, k, 738.0, wd, off, dear)
                        r.append((c + 3, p - 3))
                    c, p = min(r, key=lambda x: x[1].mean())
                    T["c"], T["p"] = old[0].copy(), old[1].copy()
                    T["c"][z], T["p"][z] = c, p
                    print(f"      حدٌّ {off} عرض {wd} (نحو {c.mean():.0f}$): {say(T, z)}")
                T["c"], T["p"] = old


def port():
    """محفظةٌ واحدةٌ من 250$: النمطُ صباحاً وليلةُ الإشارة مساءً، بمالٍ واحدٍ يُحجز حتى الحسم، ومساراتُ ثلاثة أشهرٍ مخلوطةٌ كما في ‏big_boot.py."""
    import datetime as dt
    sys.argv = ["x", os.environ["ETF"]]
    import big_boot as BB                                        # noqa: E402 — أسعارُ SPY الحقيقيّة لليلة الإشارة
    B, R = BB.B, BB.R
    T = table()
    E = T["E"]
    q9 = sum(E[k].astype(int) for k in POINTS)
    on = E["لونُ CVD"] & E["قبل 12:00"]
    PICK = {"المعمولُ به": on, "المعمولُ به ومعه الاثنان": on & E["RSI فوق 50 على 65"] & E["فوق قمّة أوّل نصف ساعة"], "ستٌّ فأكثر قبل 12:00": (q9 >= 6) & E["قبل 12:00"], "ثمانٍ فأكثر": q9 >= 8}
    at = {(dt.date(1970, 1, 1) + dt.timedelta(int(d))).isoformat(): j for j, d in enumerate(R.DD)}
    day = {}
    for nm, u in PICK.items():
        c, w = np.full(R.n, np.nan), np.full(R.n, np.nan)
        for z in pick(T, u):
            if (j := at.get(str(T["ds"][T["i"][z]]))) is not None:
                c[j], w[j] = T["c"][z], T["c"][z] + T["p"][z]
        day[nm] = (c, w)
    none = (np.full(R.n, np.nan),) * 2
    here = np.array([at.get(str(d), -1) for d in T["ds"]])
    PUT = {"بوتُ الأحمر في أسبوعٍ هابط": T["red"] & (T["week"] < 0)[:, None], "بوتُ التدفق": T["tot"] <= -7}
    for nm, sel in PUT.items():
        i, c, w = puts(T, sel)
        a, b = np.full(R.n, np.nan), np.full(R.n, np.nan)
        a[here[i]], b[here[i]] = c, w
        PUT[nm] = (a, b)
        for lab, m in (("قبل 11/2022", i < np.searchsorted(here, np.searchsorted(R.DD, R.CUT))), ("بعده", i >= np.searchsorted(here, np.searchsorted(R.DD, R.CUT)))):
            print(f"{nm} {lab}: {m.sum()}ص نجح {100 * (w > c)[m].mean():.0f}٪ {(w - c)[m].mean():+.1f}$ من {c[m].mean():.0f}$")
    BO = [np.zeros(R.n), np.zeros(R.n)]
    fq, wq = bounce(np.nan_to_num(T["cq"], nan=np.nanmean(T["cq"])))
    fs, ws = bounce(T["C"][:, 77])
    for j in range(len(here)):
        if here[j] >= 0:
            BO[0][here[j]], BO[1][here[j]] = (fq[j], wq[j]) if fq[j] else (fs[j], ws[j])

    def life(night, pat, fd, ix, red=None, bo=False):
        cash, held, p, g = B.B0, 0., [B.B0], []
        for i in ix:
            cp, wp = pat[0][i], pat[1][i]
            worth, got = cash + held, 0.
            if np.isfinite(cp) and (q := min(max(1, int(fd * worth / cp)), int(cash / cp), 6)) > 0:
                cash -= q * cp
                got = q * wp
                g.append(q * (wp - cp))
            if red and np.isfinite(red[0][i]) and cash >= red[0][i]:
                cash -= red[0][i]
                got += red[1][i]
                g.append(red[1][i] - red[0][i])
            new = 0.
            if night and BB.N[i]:
                z, f = night
                c, v = B.LEG[z]
                for w in B.W:
                    ck, vk, e = c[w][i], v[w][i], B.EST[z][w][i]
                    if not np.isfinite(ck + vk + e):
                        continue
                    cap = min(w - .01, round(e + BB.SS.REACH * w, 2))
                    q = min(int(f * worth / (100 * (e + .02 * w) + BB.SS.FEE) + 1e-9), int(cash / (100 * cap + BB.SS.FEE) + 1e-9), 6)
                    if not q and w == 1 and cash >= 100 * cap + BB.SS.FEE:
                        q = 1
                    if q:
                        if ck <= 100 * cap + 1e-6:
                            cash -= q * (ck + BB.SS.FEE)
                            new = q * vk
                            g.append(q * (vk - ck - BB.SS.FEE))
                        break
            if bo and BO[0][i]:
                q = min(BO[0][i] * worth, cash)
                cash -= q
                new += q * (1 + BO[1][i])
            cash += held + got                                  # يُحسم بعد الإغلاق ما اشتُري أمس وما اشتُري صباحاً
            held = new
            p.append(cash + held)
        return p, g

    last = min(np.where(np.isfinite(BB.L.sg))[0][-1] - 2, R.n - 2)
    N = (-.75, .85)
    for lab, lo, hi in (("10/2017 ⇐ 10/2022", 17450, R.CUT), ("11/2022 ⇐ 12/2025", R.CUT, 99999)):
        S = np.where((R.DD >= lo) & (R.DD < hi) & (np.arange(R.n) < last))[0]
        print(f"══ {lab}: {len(S)} جلسة · ليالي الإشارة {BB.N[S].sum()}")
        on = day["المعمولُ به"]
        PLAN = [("ليلةُ الإشارة وحدَها", N, none, 0, None, False), ("الارتدادُ وحدَه", None, none, 0, None, True), ("الليلةُ والارتداد", N, none, 0, None, True), ("الليلةُ والنمط", N, on, 0, None, False)]
        PLAN += [("الليلةُ والنمطُ والارتداد", N, on, 0, None, True)] + [(f"الليلةُ والنمطُ والارتدادُ و{k}", N, on, 0, v, True) for k, v in PUT.items()]
        PLAN += [(f"الليلةُ و{k} والارتداد", N, day[k], 0, None, True) for k in list(PICK)[1:]] + [(f"الحصّةُ {100 * h:.0f}٪ للّيلة، والنمطُ والارتداد", (-.75, h), on, 0, None, True) for h in (.5, .65)]
        PLAN += [("الحدُّ ‎−0.5 و85٪ والنمطُ والارتداد", (-.5, .85), on, 0, None, True)]
        for nm, night, pat, fd, red, bo in PLAN:
            P, t = [], []
            for bl in (9, 21, 63):
                rng = np.random.default_rng(11 + bl)
                a = rng.choice(S[:-bl], size=(400, 63 // bl))
                for ix in (a[:, :, None] + np.arange(bl)).reshape(400, 63):
                    p, g = life(night, pat, fd, ix, red, bo)
                    P.append(p)
                    t += g
            P, t = np.array(P), np.array(t)
            wk = P[:, 5::5] / P[:, :-5:5][:, :P[:, 5::5].shape[1]] - 1
            m = P[:, 63]
            print(f"  {nm}: الأسبوع {100 * ((np.median(m) / B.B0) ** (5 / 63) - 1):+.1f}٪ · نجح {100 * (t > 0).mean():.0f}٪ · صفقاتٌ {len(t) / len(P):.1f} · شهر {np.median(P[:, 21]):.0f}$ · "
                  f"ثلاثةُ أشهر {np.median(m):.0f}$ (العُشرُ الأدنى {np.quantile(m, .1):.0f}$) · رابحٌ {100 * (m > B.B0).mean():.0f}٪ · أسابيعُ خضراء {100 * (wk > .001).mean():.0f}٪ وحمراء {100 * (wk < -.001).mean():.0f}٪ وبلغت ‎+10٪ {100 * (wk >= .1).mean():.0f}٪ · "
                  f"دون نصفه {100 * (P.min(1) < .5 * B.B0).mean():.0f}٪", flush=True)


if __name__ == "__main__":
    {"points": points, "port": port, "main": main}.get(os.environ.get("PART"), lambda: (points(), main()))()

"""‏H178 — قاعدةُ المالك مجمَّدةً قبل امتحانها على 2007–2016: لونُ مؤشّره CVD D7M يختار الجهة، ولكلّ جهةٍ عقدُها.

الإشارة: أوّلُ شمعةٍ بين 10:10 و12:00 يجتمع فيها لونُ CVD D7M على 30 دقيقة، ودلتا اليوم من 9:30 في الجهة نفسِها وقوّتُها (من حجم اليوم) مثلُ ونصفُ وسيطها لآخر 250 يوماً، وخمسٌ على الأقلّ
من القراءات السبع (المحور والأطر). أخضر ⇐ عقدان معاً لليوم نفسِه تحت السعر بنصف الحركة المتوقَّعة (بوتٌ يُباع وآخرُ تحته يُشترى)، إلى الإغلاق بلا وقف. أحمر ⇐ بوتٌ واحدٌ دون السعر 0.25٪ إلى الإغلاق.
السعرُ محسوبٌ كما في ‏both_old.py، وزيادةُ سنتين للعقدين، وعمولةُ 2.29$ لكلّ أمر. وعمودُ «كلُّ يوم» يقول كم من الربح من التسعير لا من الإشارة.
    BARS=<مجلّد الشموع> python cvd_pair.py        (وعلى الخادم: مهمّة ibkr_measure)
"""
import os
import sys

sys.argv = ["x", "none"]
import numpy as np                              # noqa: E402

import both_old as O                            # noqa: E402
import cvd_d7m as M                             # noqa: E402
import quick as Q                               # noqa: E402

FEE, LO, HI = 2.29, 7, 30


def signal(A, tot, need=5, times=1.5, back=250, start=130):
    n = len(A)
    X, last = M.bars(A, 6)
    c30, d1 = M.color(X)[0][last], M.cvd(A.reshape(-1, 5), 78).reshape(n, 78)
    z, med = d1 / np.maximum(np.cumsum(A[:, :, 4], 1), 1), np.full((n, 78), np.nan)
    for i in range(start, n):
        med[i] = np.median(np.abs(z[max(0, i - back):i]), 0)
    s = np.sign(c30)
    return np.where((np.sign(d1) == s) & (s * tot >= need) & (np.abs(z) >= times * med), s, 0)


def first(m):
    m = m.copy()
    m[:, :LO] = m[:, HI:] = False
    m[:130] = False
    i = np.where(m.any(1))[0]
    return i, m[i].argmax(1)


def opt(S, K, w, call):
    w = np.maximum(w, 1e-5)
    return O.opt(S, K, w * (1 - .08 * np.clip(np.log(K / S) / w, -2.5, 2.5)), call)


def t(a):
    return a.mean() / a.std() * len(a) ** .5


def pair(A, C, sg, i, k, px, wd, off=.5, dear=1.0):
    """عقدا الصعود: (الكلفة، الصافي) بالدولار."""
    w = np.maximum(sg[i, k], 1e-5) * dear
    K = np.round(px * np.exp(-off * w))
    S, e = np.full(len(i), px), px / A[i, k + 1, 0] * C[i, 77]
    buy = 100 * (opt(S, K - wd, w, True) - opt(S, K, w, True) + .02) + FEE
    return buy, 100 * np.clip(e - K + wd, 0, wd) - buy


def scale(n, i, c, p):
    """ميزانُ المالك: أيّامُ الربح تغطّي الخسارةَ وتزيد؟ ومن 250$ بأمرٍ واحدٍ متى اتّسع المال، ثلاثةُ أشهرٍ من كلّ ثالث يوم."""
    d, k = np.zeros(n), np.full(n, 1e9)
    d[i], k[i] = p, c
    a, end = d[130:], []
    w, m = (np.add.reduceat(a, np.arange(0, len(a), x)) for x in (5, 21))
    for s in range(130, n - 63, 3):
        v = 250.0
        for j in range(s, s + 63):
            v += d[j] if v >= k[j] else 0
        end.append(v)
    q = np.quantile(end, [.1, .5, .9])
    return (f"الربحُ÷الخسارة {a[a > 0].sum() / -a[a < 0].sum():.2f} · أسابيعُ رابحة {100 * (w[w != 0] > 0).mean():.0f}٪ · أشهرٌ {100 * (m > 0).mean():.0f}٪ · 250$ بعد ثلاثة أشهر: وسيط {q[1]:.0f}$ (عُشرٌ أدنى {q[0]:.0f}$ وأعلى {q[2]:.0f}$)"
            f" · فوق 250$ {100 * np.mean(np.array(end) > 250):.0f}٪")


def ha(X):
    hc = X.mean(1)
    return hc, M.ha_open(X[:, 0], hc)


def chart(ds, A, C, pv):
    """شروطُ المالك على شارت المؤشّر نفسِه (2026-12-24)، كلُّها من إغلاق أمس وما قبله: ‎+1 صاعدٌ و‏−1 هابط."""
    n = len(ds)
    D = np.stack([A[:, 0, 0], np.nanmax(A[:, :, 1], 1), np.nanmin(A[:, :, 2], 1), C[:, 77], np.nansum(A[:, :, 4], 1)], 1)
    c, cum, wk = D[:, 3], M.cvd(D), np.array([(d.toordinal() - 1) // 7 for d in ds])
    q = np.stack([np.r_[cum[0], cum[:-1]], cum], 1)
    q = np.stack([q[:, 0], q.max(1), q.min(1), q[:, 1]], 1)

    def week(X):
        out, ho, cur = np.zeros(n), None, None
        for i in range(n):
            if i == 0 or wk[i] != wk[i - 1]:
                if cur is not None:
                    ho = ((cur[0] + cur[3]) / 2 if ho is None else ho) / 2 + sum(cur) / 8
                cur = list(X[i])
            else:
                cur = [cur[0], max(cur[1], X[i, 1]), min(cur[2], X[i, 2]), X[i, 3]]
            out[i] = 0 if ho is None else np.sign(sum(cur) / 4 - ho)
        return out

    mv = lambda k: np.array([np.nan if i < k - 1 else c[i - k + 1:i + 1].mean() for i in range(n)])      # noqa: E731
    (a, b), (e, f) = ha(D[:, :4]), ha(q)
    F = {"خطُّ 200": np.sign(c - mv(200)), "خطُّ 50": np.sign(c - mv(50)), "خطُّ 20": np.sign(c - mv(20)), "50 فوق 200": np.sign(mv(50) - mv(200)), "هايكن آشي الأسبوع": week(D[:, :4]), "CVD الأسبوع": week(q),
         "هايكن آشي اليوم": np.sign(a - b), "CVD اليوم": np.sign(e - f), "أمس صاعد": np.sign(np.r_[0, np.diff(c)]), "خمسةُ أيّامٍ صاعدة": np.sign(c - np.r_[c[:5], c[:-5]])}
    F = {k: np.r_[0, np.nan_to_num(v)[:-1]] for k, v in F.items()}                                        # يُعرف صباحاً: إغلاقُ أمس
    F["الخوفُ دون 20"] = np.where(pv * 100 * 252 ** .5 < 20, 1, -1)
    F["فتح فوق إغلاق أمس"] = np.r_[0, np.sign(D[1:, 0] - c[:-1])]
    return F


def lines():
    """كلُّ شرطٍ مع الأخضر (العقدان) ومع الأحمر (البوت)، وبعكسه؛ وبلا مؤشّر المالك في ساعته نفسِها. البحثُ على 2017–2026 لصندوقين، والحكمُ على ما لم يدخله."""
    V = O.vix()
    keys, R = sorted(V), {}
    names = [x for x in ("SPY", "QQQ", "SPY-old", "QQQ-old", "IWM", "DIA") if os.path.exists(os.path.join(O.BARS, x + ".csv.gz"))]
    for name in names:
        ds, A, C, tot, sg, pv = Q.model(name, V, keys)
        if len(ds) < 400:
            continue
        px, sig, n = {"QQQ": 670.0, "IWM": 266.0, "DIA": 480.0}.get(name[:3], 738.0), signal(A, tot, back=40), len(ds)
        F = chart(ds, A, C, pv)
        ok = np.arange(n) >= 200
        for side, base in (("أخضر", sig > 0), ("أحمر", sig < 0), ("كلُّ يوم ⇐ عقدان", np.ones((n, 78), bool)), ("كلُّ يوم ⇐ بوت", np.ones((n, 78), bool))):
            i, k = first(base)
            i, k = i[ok[i]], k[ok[i]]
            if side in ("أخضر", "كلُّ يوم ⇐ عقدان"):
                c, p = pair(A, C, sg, i, k, px, 2)
                q = p / c
            else:
                g, K = px / A[i, k + 1, 0], round(px * .9975)
                c = 100 * (opt(np.full(len(i), px), np.full(len(i), float(K)), sg[i, k], False) * 1.01 + .005) + FEE
                e = 100 * np.maximum(opt(g * C[i, 76], np.full(len(i), float(K)), sg[i, 76], False) * .99 - .005, 0)
                p = e - np.where(e > FEE, FEE, 0) - c
                q = p / c
            for nm, m in [("بلا شرط", None)] + [(f"{x} {w}", F[x][i] == v) for x in F for v, w in ((1, "↑"), (-1, "↓"))]:
                u = np.ones(len(i), bool) if m is None else m
                R.setdefault((side, nm), {})[name] = q[u]
    say = lambda a: "—" if a is None or len(a) < 25 else f"{len(a)}ي {100 * (a > 0).mean():.0f}٪ {100 * a.mean():+.1f}٪ (t {t(a):+.1f})"      # noqa: E731
    print("══ شروطُ الشارت على المؤشّر · الأعمدة: " + " | ".join(names))
    for (side, nm), v in R.items():
        print(f"  {side} · {nm}: " + " | ".join(say(v.get(x)) for x in names))


def put(A, C, sg, i, k, px, dear=1.0):
    """بوتُ الأحمر كما في الخادم (‏D1160): سنترُه 0.25٪ تحت السعر، يُباع 15:55. ‏(الكلفة، العائد)."""
    g, K = px / A[i, k + 1, 0], np.full(len(i), float(round(px * .9975)))
    c = 100 * (opt(np.full(len(i), px), K, sg[i, k] * dear, False) * 1.01 + .005) + FEE
    e = 100 * np.maximum(opt(g * C[i, 76], K, sg[i, 76] * dear, False) * .99 - .005, 0)
    return c, (e - np.where(e > FEE, FEE, 0) - c) / c


def weekly():
    """امتحانُ ما ظهر: الأحمرُ والأسبوعُ هابط ⇐ بوت. أين ذهب المؤشّرُ نفسُه، وهل يبقى الربحُ لو كان العقدُ أغلى بقدر حركة تلك الأيّام فعلاً، وفي كلّ نصفٍ وسنة؟"""
    V = O.vix()
    keys = sorted(V)
    for name in ("SPY-old", "QQQ-old", "SPY", "QQQ", "IWM", "DIA"):
        if not os.path.exists(os.path.join(O.BARS, name + ".csv.gz")):
            continue
        ds, A, C, tot, sg, pv = Q.model(name, V, keys)
        if len(ds) < 400:
            continue
        px, sig, n = {"QQQ": 670.0, "IWM": 266.0, "DIA": 480.0}.get(name[:3], 738.0), signal(A, tot, back=40), len(ds)
        F, yr = chart(ds, A, C, pv), np.array([d.year for d in ds])
        ok, wk = np.arange(n) >= 200, F["هايكن آشي الأسبوع"]
        mid = np.median(yr[200:])
        print(f"══ {name} · {ds[200]} ← {ds[-1]} · الأسبوعُ هابطٌ {100 * (wk[200:] < 0).mean():.0f}٪ من الأيّام")
        for nm, base, m in (("أحمر والأسبوعُ هابط", sig < 0, wk < 0), ("أحمر والأسبوعُ هابطٌ ودون خطّ 20", sig < 0, (wk < 0) & (F["خطُّ 20"] < 0)), ("أحمر والأسبوعُ هابطٌ ودون خطّ 200", sig < 0, (wk < 0) & (F["خطُّ 200"] < 0)), ("أحمر والأسبوعُ صاعد", sig < 0, wk > 0),
                            ("بلا مؤشّرٍ والأسبوعُ هابط", np.ones((n, 78), bool), wk < 0), ("أخضر والأسبوعُ هابط", sig > 0, wk < 0), ("أخضر والأسبوعُ صاعد", sig > 0, wk > 0)):
            i, k = first(base)
            u = ok[i] & m[i]
            i, k = i[u], k[u]
            if len(i) < 25:
                print(f"  {nm}: {len(i)} يوماً (قليل)")
                continue
            r = C[i, 77] / A[i, k + 1, 0] - 1
            fair = np.abs(r).mean() / (sg[i, k] * (2 / np.pi) ** .5).mean()                 # كم تحرّك فعلاً مقابل ما سُعّر به
            h = yr[i] < mid
            c, q = put(A, C, sg, i, k, px)
            c2, q2 = put(A, C, sg, i, k, px, max(fair, 1))
            _, q1 = put(A, C, sg, i, k, px, 1.1)                                             # السوقُ يزيد ثمنَ العقود ‎9٪ في الأسابيع الهابطة (أسعارُ SPY الفعليّة)
            _, q3 = put(A, C, sg, i, k, px, 1.3)
            print(f"  {nm}: {len(i)} يوماً · المؤشّرُ إلى الإغلاق {100 * r.mean():+.3f}٪ (t {t(r):+.1f}) · تحرّكُه ÷ المُسعَّر {fair:.2f}")
            print(f"     بوت {np.median(c):.0f}$: نجح {100 * (q > 0).mean():.0f}٪ {100 * q.mean():+.0f}٪ (t {t(q):+.1f}) النصفان {100 * q[h].mean():+.0f} {100 * q[~h].mean():+.0f} · أغلى بـ10٪ {100 * q1.mean():+.0f}٪ (t {t(q1):+.1f}) بلا أفضل خمسة {100 * np.sort(q1)[:-5].mean():+.0f}٪ · بثمن الحركة الفعليّة {100 * q2.mean():+.0f}٪ (t {t(q2):+.1f}) · أغلى بـ30٪ {100 * q3.mean():+.0f}٪ (t {t(q3):+.1f})")
            if nm == "أحمر والأسبوعُ هابط":
                print("     كلُّ سنةٍ (أغلى بـ10٪): " + " · ".join(f"{y} {100 * q1[yr[i] == y].mean():+.0f}٪ ({(yr[i] == y).sum()})" for y in sorted(set(yr[i]))))
            if nm != "بلا مؤشّرٍ والأسبوعُ هابط":
                cc, p = pair(A, C, sg, i, k, px, 2)
                x = p / cc
                print(f"     وعقدا الصعود: نجح {100 * (x > 0).mean():.0f}٪ {100 * x.mean():+.1f}٪ (t {t(x):+.1f})")


def bear(A, C, sg, i, k, px, wd, off=.5, dear=1.0):
    """عقدا الهبوط — صورةُ عقدَي الصعود: يربحان ما لم يصعد المؤشّرُ نصفَ حركته. ‏(الكلفة، الصافي) بالدولار."""
    w = np.maximum(sg[i, k], 1e-5) * dear
    K = np.round(px * np.exp(off * w))
    S, e = np.full(len(i), px), px / A[i, k + 1, 0] * C[i, 77]
    buy = 100 * (opt(S, K + wd, w, False) - opt(S, K, w, False) + .02) + FEE
    return buy, 100 * np.clip(K + wd - e, 0, wd) - buy


def trend():
    """دخولٌ كلَّ يومٍ في جهة الشارت وحدَه عند 10:10: فوق الخطّ عقدا الصعود، وتحته عقدا الهبوط — والسعرُ متحفّظ (عقدا البيع أرخصُ بـ7٪ في الأسبوع الصاعد، وخمسةُ سنتاتٍ فوق السعر)."""
    V = O.vix()
    keys, R = sorted(V), {}
    names = [x for x in ("SPY", "QQQ", "SPY-old", "QQQ-old", "IWM", "DIA") if os.path.exists(os.path.join(O.BARS, x + ".csv.gz"))]
    G = {}
    for name in names:
        ds, A, C, tot, sg, pv = Q.model(name, V, keys)
        if len(ds) < 400:
            continue
        px, sig, n = {"QQQ": 670.0, "IWM": 266.0, "DIA": 480.0}.get(name[:3], 738.0), signal(A, tot, back=40), len(ds)
        F, yr = chart(ds, A, C, pv), np.array([d.year for d in ds])
        f = {"200": F["خطُّ 200"], "50": F["خطُّ 50"], "20": F["خطُّ 20"], "أسبوع": F["هايكن آشي الأسبوع"], "يوم": F["هايكن آشي اليوم"]}
        every = np.ones((n, 78), bool)
        for sd, W in ((1, "صعود"), (-1, "هبوط")):
            c = np.where(sig == sd, True, False)
            late = np.zeros((n, 78), bool)
            late[:, HI - 1] = ~(sig[:, LO:HI] == -sd).any(1)                # 12:00، وما ظهر عكسُه حتى حينها — لا بقيّةَ اليوم
            for nm, ks in (("50+أسبوع", ("50", "أسبوع")), ("50+أسبوع+يوم", ("50", "أسبوع", "يوم")), ("بلا شرط", ())):
                m = np.logical_and.reduce([f[x] == sd for x in ks]) if ks else np.ones(n, bool)
                for ent, b, out in (("كلَّ يوم", every, 0), ("كلَّ يوم، ويُغلق متى انقلب اللون", every, 1), ("12:00 ما لم يعاكسه لون", late, 0), ("بلونه", c, 0), ("بلونه، ويُغلق متى انقلب", c, 1)):
                    i, k = first(b)
                    u = m[i] & (i >= 200)
                    i, k = i[u], k[u]
                    cc, p = (pair(A, C, sg, i, k, px, 2, dear=.93) if sd > 0 else bear(A, C, sg, i, k, px, 2))
                    cc, p = cc + 3, p - 3
                    if out:                                                  # أوّلُ شمعةٍ بعد الدخول يصير فيها اللونُ عكسَه حتى 15:50: يُباع بافتتاح التالية، بخمسة سنتاتٍ دون السعر وعمولة
                        x = np.array([next((j for j in range(q + 1, 76) if sig[d, j] == -sd), 0) for d, q in zip(i, k)])
                        w0, g = np.maximum(sg[i, k], 1e-5) * (.93 if sd > 0 else 1), px / A[i, k + 1, 0]
                        K, w = np.round(px * np.exp(-sd * .5 * w0)), np.maximum(sg[i, x], 1e-5)
                        S = g * A[i, np.minimum(x + 1, 77), 0]
                        v = opt(S, K - 2, w, True) - opt(S, K, w, True) if sd > 0 else opt(S, K + 2, w, False) - opt(S, K, w, False)
                        p = np.where(x > 0, 100 * np.clip(v - .05, 0, 2) - FEE - cc, p)
                    R.setdefault((W, nm, ent), {})[name] = (p / cc, len(i) / (n - 200) * 252, p)
                    if sd > 0 and nm != "بلا شرط":
                        G[nm, ent, name] = scale(n, i, cc, p)
    print("══ عقدان في جهة الشارت · بسعرٍ متحفّظ · الأعمدة: " + " | ".join(names))
    for k, v in R.items():
        print(f"  {' · '.join(k)}: " + " | ".join(f"{v[x][1]:.0f}/سنة {100 * (v[x][0] > 0).mean():.0f}٪ {v[x][2].mean():+.1f}$ {100 * v[x][0].mean():+.1f}٪ (t {t(v[x][0]):+.1f})" if x in v and len(v[x][0]) > 24 else "—" for x in names))
    for k, v in G.items():
        print("  " + " · ".join(k) + ": " + v)


def flow():
    """والشرطُ الأسبوعيُّ على مسار التدفّق المؤكَّد (‏D1156): السبعةُ كلُّها على الهبوط بين 10:00 و14:00 ⇐ بوت."""
    V = O.vix()
    keys = sorted(V)
    for name in ("SPY-old", "QQQ-old", "SPY", "QQQ", "IWM", "DIA"):
        if not os.path.exists(os.path.join(O.BARS, name + ".csv.gz")):
            continue
        ds, A, C, tot, sg, pv = Q.model(name, V, keys)
        if len(ds) < 400:
            continue
        px, n, F = {"QQQ": 670.0, "IWM": 266.0, "DIA": 480.0}.get(name[:3], 738.0), len(ds), chart(ds, A, C, pv)
        m = tot <= -7
        m[:, :5] = m[:, 54:] = False
        i = np.where(m.any(1) & (np.arange(n) >= 200))[0]
        k = m[i].argmax(1)
        for nm in ("هايكن آشي الأسبوع", "خطُّ 200", "خطُّ 50", "هايكن آشي اليوم"):
            out = []
            for w, lb in ((-1, "هابط"), (1, "صاعد")):
                u = F[nm][i] == w
                q, q1 = put(A, C, sg, i[u], k[u], px)[1], put(A, C, sg, i[u], k[u], px, 1.1)[1]
                out.append(f"{lb} {u.sum()}ي {100 * (q > 0).mean():.0f}٪ {100 * q.mean():+.0f}٪ (t {t(q):+.1f}) أغلى بـ10٪ {100 * q1.mean():+.0f}٪")
            print(f"  التدفّق · {name} · {nm}: " + " | ".join(out))


def rsis():
    """‏RSI المدمجُ مع الترند والدايفرجنس (المالك 2026-12-24) على المؤشّر: يوميّاً يُقرأ من إغلاق أمس، ولحظيّاً على 30 و15 و5 دقائق من 10:10 إلى 14:00.
    أخضر ⇐ عقدا الصعود، أحمر ⇐ بوت؛ وحدَه، ومع أسبوع المؤشّر في جهته، ومع لون CVD D7M."""
    import rsi_trend as RT
    V = O.vix()
    keys, R = sorted(V), {}
    names = [x for x in ("SPY", "QQQ", "SPY-old", "QQQ-old", "IWM") if os.path.exists(os.path.join(O.BARS, x + ".csv.gz"))]
    for name in names:
        ds, A, C, tot, sg, pv = Q.model(name, V, keys)
        if len(ds) < 400:
            continue
        px, sig, n = {"QQQ": 670.0, "IWM": 266.0}.get(name[:3], 738.0), signal(A, tot, back=40), len(ds)
        wk = chart(ds, A, C, pv)["هايكن آشي الأسبوع"]
        H, L, c = np.nanmax(A[:, :, 1], 1), np.nanmin(A[:, :, 2], 1), C[:, 77]
        mv = np.array([np.nan if i < 49 else c[i - 49:i + 1].mean() for i in range(n)])
        F, _ = RT.read(H, L, c, np.nan_to_num(np.sign(c - mv)))
        G = {("اليوم", k): np.repeat(np.r_[0, v[:-1]][:, None], 78, 1) for k, v in F.items()}
        for m in (6, 3, 1):
            X, last = M.bars(A, m)
            tr = np.sign(X[:, 3] - RT.ema(X[:, 3], 200))
            F, _ = RT.read(X[:, 1], X[:, 2], X[:, 3], tr, keep=1 if m > 1 else 2)
            G.update({(f"{5 * m} د", k): v[last] for k, v in F.items()})
        for (fr, k), g in G.items():
            for sd in (1, -1):
                for wn, base in (("وحدَه", g == sd), ("والأسبوع", (g == sd) & (wk == sd)[:, None]), ("ولون CVD", (g == sd) & (sig == sd))):
                    b = base.copy()
                    b[:, :LO] = b[:, 53:] = False
                    i = np.where(b.any(1) & (np.arange(n) >= 200))[0]
                    if len(i) < 25:
                        continue
                    j = b[i].argmax(1)
                    r = sd * (C[i, 77] / A[i, j + 1, 0] - 1)
                    if sd > 0:
                        cc, p = pair(A, C, sg, i, j, px, 2, dear=.97)
                        q = (p - 3) / (cc + 3)
                    else:
                        q = put(A, C, sg, i, j, px, 1.1)[1]
                    R.setdefault((sd, fr, k, wn), {})[name] = (r, q, len(i) / (n - 200) * 252)
    print("══ RSI والترند والدايفرجنس · السعرُ متحفّظ · الأعمدة: " + " | ".join(names))
    for (sd, fr, k, wn), v in R.items():
        z = [v.get(x) for x in names]
        good = sum(1 for y in z if y and y[1].mean() > 0)
        print(f"  {good}/{sum(1 for y in z if y)} {'أخضر' if sd > 0 else 'أحمر'} · {fr} · {RT.NAMES[k]} · {wn}: " + " | ".join("—" if not y else f"{y[2]:.0f}/سنة {100 * y[0].mean():+.3f}٪ ({t(y[0]):+.1f}) ⇒ {100 * (y[1] > 0).mean():.0f}٪ {100 * y[1].mean():+.0f}٪ ({t(y[1]):+.1f})" for y in z))


def hidden():
    """أقوى ما في rsis(): دايفرجنس خفيّ صاعد مع الترند على 5 دقائق والأسبوعُ أخضر ⇐ عقدا الصعود. هل يزيد على شراءٍ بلا إشارةٍ في الساعة نفسِها؟ وهل يثبت بغير هذه الأرقام؟ وكم يوماً يزيد على مسار CVD؟"""
    import rsi_trend as RT
    V = O.vix()
    keys, out, yr = sorted(V), {}, {}
    names = [x for x in ("SPY", "QQQ", "SPY-old", "QQQ-old", "IWM") if os.path.exists(os.path.join(O.BARS, x + ".csv.gz"))]
    grid = [(5, 2, 14, 200, 1), (3, 2, 14, 200, 1), (8, 2, 14, 200, 1), (5, 3, 14, 200, 1), (5, 2, 9, 200, 1), (5, 2, 21, 200, 1), (5, 2, 14, 100, 1), (5, 2, 14, 400, 1), (5, 2, 14, 200, 3)]
    for name in names:
        ds, A, C, tot, sg, pv = Q.model(name, V, keys)
        if len(ds) < 400:
            continue
        px, sig, n = {"QQQ": 670.0, "IWM": 266.0}.get(name[:3], 738.0), signal(A, tot, back=40), len(ds)
        wk = chart(ds, A, C, pv)["هايكن آشي الأسبوع"]
        X, last = M.bars(A, 1)
        day = np.arange(n) >= 200
        base = {}
        for j in range(LO, 53):                                                 # الشراءُ في الدقيقة نفسِها كلَّ يومٍ أسبوعُه أخضر
            i = np.where(day & (wk > 0))[0]
            cc, p = pair(A, C, sg, i, np.full(len(i), j), px, 2, dear=.97)
            base[j] = ((p - 3) / (cc + 3)).mean()
        for g in grid:
            L, R, q, e, kp = g
            F, _ = RT.read(X[:, 1], X[:, 2], X[:, 3], np.sign(X[:, 3] - RT.ema(X[:, 3], e)), p=q, L=L, R=R, keep=kp)
            b = (F["DH2"][last] > 0) & (wk > 0)[:, None]
            b[:, :LO] = b[:, 53:] = False
            i = np.where(b.any(1) & day)[0]
            j = b[i].argmax(1)
            for dear in (.97, .93):
                cc, p = pair(A, C, sg, i, j, px, 2, dear=dear)
                x = (p - 3) / (cc + 3)
                out.setdefault((g, dear), {})[name] = x
                if dear == .97:
                    out.setdefault((g, "زيادة"), {})[name] = x - np.array([base[k] for k in j])
                    if g == grid[0]:
                        green = np.array([(sig[a, LO:53] > 0).any() for a in i])
                        out[("في غير يوم CVD الأخضر", .97)] = {**out.get(("في غير يوم CVD الأخضر", .97), {}), name: x[~green]}
                        out[("في يوم CVD الأخضر", .97)] = {**out.get(("في يوم CVD الأخضر", .97), {}), name: x[green]}
                        for a, z in zip(i, x):
                            yr.setdefault(str(ds[a])[:4], []).append(z)
    print("══ الأعمدة: " + " | ".join(names) + " · (قاعٌ قبله، بعده، RSI، متوسّطُ الترند، بقاءُ الإشارة) ثمّ السعر")
    for k, v in out.items():
        print(f"  {k}: " + " | ".join(f"{len(x)} {100 * (x > 0).mean():.0f}٪ {100 * x.mean():+.1f}٪ ({t(x):+.1f})" for x in v.values()))
    print("══ كلُّ سنةٍ في كلّ العيّنات: " + " · ".join(f"{y} {len(x)}ع {100 * (np.array(x) > 0).mean():.0f}٪ {100 * np.mean(x):+.0f}٪" for y, x in sorted(yr.items())))


def mix():
    """الجهةُ الخضراء: أوّلُ ما يظهر في اليوم من لون CVD أو الدايفرجنس الخفيّ مع الترند (والأسبوعُ أخضر) ⇐ عقدا الصعود، أمرٌ واحدٌ في اليوم. وبالدولار للأمر على ثمنه."""
    import rsi_trend as RT
    V = O.vix()
    keys, out = sorted(V), {}
    names = [x for x in ("SPY", "QQQ", "SPY-old", "QQQ-old", "IWM") if os.path.exists(os.path.join(O.BARS, x + ".csv.gz"))]
    for name in names:
        ds, A, C, tot, sg, pv = Q.model(name, V, keys)
        if len(ds) < 400:
            continue
        px, sig, n = {"QQQ": 670.0, "IWM": 266.0}.get(name[:3], 738.0), signal(A, tot, back=40), len(ds)
        wk = chart(ds, A, C, pv)["هايكن آشي الأسبوع"]
        X, last = M.bars(A, 1)
        F, _ = RT.read(X[:, 1], X[:, 2], X[:, 3], np.sign(X[:, 3] - RT.ema(X[:, 3], 200)), L=3, keep=1)
        dv, green, up = F["DH2"][last] > 0, sig > 0, (wk > 0)[:, None]
        for k, b in (("CVD وحدَه", green), ("CVD والأسبوع", green & up), ("الدايفرجنس والأسبوع", dv & up), ("أيُّهما أوّلاً، والأسبوعُ للدايفرجنس", green | dv & up), ("أيُّهما أوّلاً والأسبوعُ لهما", (green | dv) & up), ("كلاهما في لحظة", green & dv)):
            b = b.copy()
            b[:, :LO] = b[:, 53:] = False
            i = np.where(b.any(1) & (np.arange(n) >= 200))[0]
            if len(i) < 25:
                continue
            for dear in (.97, .93):
                cc, p = pair(A, C, sg, i, b[i].argmax(1), px, 2, dear=dear)
                q = (p - 3) / (cc + 3)
                out.setdefault((k, dear), []).append(f"{len(i) / (n - 200) * 252:.0f}/سنة {100 * (q > 0).mean():.0f}٪ {100 * q.mean():+.1f}٪ {(p - 3).mean():+.1f}$ ({t(q):+.1f}) خسارةٌ متتالية {max(map(len, ''.join('x' if v < 0 else ' ' for v in q).split()))}")
    print("══ الجهةُ الخضراء · الأعمدة: " + " | ".join(names))
    for k, v in out.items():
        print(f"  {k}: " + " | ".join(v))


def points():
    """«خلطة موزونة»: لكلّ شمعةٍ من 10:10 إلى 14:00 عددُ القراءات الخضراء من ثمانٍ معروفةٍ في الرسم؛ كم ينجح عقدا الصعود عند كلّ عدد؟ والأوزانُ تُتعلَّم من نصف السنين وتُمتحن على النصف الآخر."""
    import rsi_trend as RT
    V = O.vix()
    keys = sorted(V)
    names = [x for x in ("SPY", "QQQ", "SPY-old", "QQQ-old", "IWM") if os.path.exists(os.path.join(O.BARS, x + ".csv.gz"))]
    nm = ["لونُ CVD", "دايفرجنس خفيّ", "الأسبوع", "RSI فوق 50", "RSI فوق متوسّطه", "فوق خطّ 200", "فوق المحور", "فوق إغلاق أمس"]
    for name in names:
        ds, A, C, tot, sg, pv = Q.model(name, V, keys)
        if len(ds) < 400:
            continue
        px, sig, n = {"QQQ": 670.0, "IWM": 266.0}.get(name[:3], 738.0), signal(A, tot, back=40), len(ds)
        wk = chart(ds, A, C, pv)["هايكن آشي الأسبوع"]
        X, last = M.bars(A, 1)
        tr = np.sign(X[:, 3] - RT.ema(X[:, 3], 200))
        F, _ = RT.read(X[:, 1], X[:, 2], X[:, 3], tr, L=3, keep=3)
        y = np.r_[np.nan, C[:-1, 77]][:, None]
        Z = np.stack([sig > 0, F["DH2"][last] > 0, np.repeat((wk > 0)[:, None], 78, 1), F["R50"][last] > 0, F["RT"][last] > 0, tr[last] > 0, C[:, :78] > np.asarray(pv)[:, None], C[:, :78] > y], 2).astype(float)
        day = np.where(np.arange(n) >= 200)[0]
        S = Z.sum(2)
        o = []
        for k in range(3, 9):
            b = S[day] >= k
            b[:, :LO] = b[:, 53:] = False
            g = b.any(1)
            i = day[g]
            if len(i) < 25:
                continue
            cc, p = pair(A, C, sg, i, b[g].argmax(1), px, 2, dear=.97)
            q = (p - 3) / (cc + 3)
            o.append(f"≥{k}: {len(i) / len(day) * 252:.0f}/سنة {100 * (q > 0).mean():.0f}٪ {100 * q.mean():+.1f}٪ ({t(q):+.1f})")
        print(f"══ {name} · عددُ القراءات الخضراء من 8: " + " · ".join(o))
        rows = []                                                             # نقطةٌ كلَّ نصف ساعة ⇐ انحدارٌ على النصف الأوّل ثمّ الثاني
        for j in range(LO, 53, 6):
            cc, p = pair(A, C, sg, day, np.full(len(day), j), px, 2, dear=.97)
            rows.append(np.c_[day, np.full(len(day), j), Z[day, j], (p - 3) / (cc + 3)])
        R = np.vstack(rows)
        half = np.median(day)
        for tag, tr_, te in (("يتعلّم من الأولى ويُمتحن على الثانية", R[:, 0] < half, R[:, 0] >= half), ("والعكس", R[:, 0] >= half, R[:, 0] < half)):
            G = np.c_[np.ones(len(R)), R[:, 2:10]]
            w = np.linalg.solve(G[tr_].T @ G[tr_] + 50 * np.diag([0] + [1] * 8), G[tr_].T @ R[tr_, 10])
            z = G @ w
            cut = np.quantile(z[tr_], .85)
            T = R[te & (z >= cut)]
            T = T[np.lexsort((T[:, 1], T[:, 0]))]
            f = T[np.unique(T[:, 0], return_index=True)[1]]
            print(f"   {tag}: {len(f)} يوماً {100 * (f[:, 10] > 0).mean():.0f}٪ {100 * f[:, 10].mean():+.1f}٪ ({t(f[:, 10]):+.1f}) · الأوزان " + " ".join(f"{a} {100 * b:+.0f}" for a, b in zip(nm, w[1:])))


def deploy():
    """كما يعمل المسارُ على الخادم: أوّلُ إشارةٍ في اليوم وحدَها (أحمرُ CVD يُنهي اليوم)، والمحفظةُ من 250$ بأمرٍ واحد. هل يزيدها الدايفرجنس؟ وإلى أيّ ساعة؟"""
    import rsi_trend as RT
    V = O.vix()
    keys = sorted(V)
    for name in ("SPY-old", "QQQ-old", "SPY", "QQQ", "IWM"):
        if not os.path.exists(os.path.join(O.BARS, name + ".csv.gz")):
            continue
        ds, A, C, tot, sg, pv = Q.model(name, V, keys)
        if len(ds) < 400:
            continue
        px, sig, n = {"QQQ": 670.0, "IWM": 266.0}.get(name[:3], 738.0), signal(A, tot, back=40), len(ds)
        wk = chart(ds, A, C, pv)["هايكن آشي الأسبوع"]
        X, last = M.bars(A, 1)
        F, _ = RT.read(X[:, 1], X[:, 2], X[:, 3], np.sign(X[:, 3] - RT.ema(X[:, 3], 200)), L=3, keep=1)
        dv, up = (F["DH2"][last] > 0) & (wk > 0)[:, None], (wk > 0)[:, None]
        print(f"══ {name}")
        for nm, g, hi in (("الحالُ الآن", sig > 0, 30), ("ومعه الدايفرجنس", (sig > 0) | dv, 30), ("ومعه الدايفرجنس إلى 13:55", (sig > 0) | dv, 53), ("CVD وحدَه إلى 13:55", sig > 0, 53), ("الدايفرجنس وحدَه إلى 13:55", dv, 53)):
            e = np.where(g, 1, np.where(sig < 0, -1, 0)) if nm[:4] != "الدا" else g.astype(int)
            e[:, :LO] = e[:, hi:] = 0
            i = np.where((e != 0).any(1) & (np.arange(n) >= 200))[0]
            j = (e[i] != 0).argmax(1)
            u = e[i, j] > 0
            i, j = i[u], j[u]
            c, p = pair(A, C, sg, i, j, px, 2, dear=.97)
            x = "".join("x" if v < 0 else " " for v in p).split()
            print(f"  {nm}: {len(i) / (n - 200) * 252:.0f}/سنة · نجح {100 * (p > 0).mean():.0f}٪ {p.mean():+.1f}$ للأمر (t {t(p / c):+.1f}) · أطولُ خسائر {max(map(len, x), default=0)} · {scale(n, i, c, p)}")
            if nm.startswith("ومعه الدايفرجنس إلى"):                              # الحصّةُ بقوّة الإشارة: نقطةٌ واحدة، ونقطتان متى اجتمع اللونُ والدايفرجنس في آخر نصف ساعة
                z = np.array([(sig[a, max(0, b - 6):b + 1] > 0).any() and dv[a, max(0, b - 6):b + 1].any() for a, b in zip(i, j)])
                c1, p1 = pair(A, C, sg, i, j, px, 1, dear=.97)
                print(f"     معاً {z.sum()}: نجح {100 * (p[z] > 0).mean():.0f}٪ {p[z].mean():+.1f}$ (t {t(p[z] / c[z]):+.1f}) · إحداهما {(~z).sum()}: {100 * (p[~z] > 0).mean():.0f}٪ {p[~z].mean():+.1f}$ (t {t(p[~z] / c[~z]):+.1f})")
                print(f"     بنقطةٍ واحدة: {p1.mean():+.1f}$ · {scale(n, i, c1, p1)}")
                print(f"     نقطةٌ، ونقطتان متى اجتمعتا: {np.where(z, p, p1).mean():+.1f}$ · {scale(n, i, np.where(z, c, c1), np.where(z, p, p1))}")


def path():
    """‏D1162 — المسارُ كما يُبنى: لونُ CVD إلى 12:00، ودايفرجنسٌ خفيٌّ وأسبوعٌ أخضر إلى 13:55، وأوّلُ أخضرَ منهما يشتري؛ والأحمرُ يشتري في أسبوعٍ هابطٍ ويُنهي اليوم، وفي الصاعد لا يمنع ما بعده."""
    import rsi_trend as RT
    V = O.vix()
    keys = sorted(V)
    for name in ("SPY-old", "QQQ-old", "SPY", "QQQ", "IWM"):
        if not os.path.exists(os.path.join(O.BARS, name + ".csv.gz")):
            continue
        ds, A, C, tot, sg, pv = Q.model(name, V, keys)
        if len(ds) < 400:
            continue
        px, sig, n = {"QQQ": 670.0, "IWM": 266.0}.get(name[:3], 738.0), signal(A, tot, back=40), len(ds)
        wk = chart(ds, A, C, pv)["هايكن آشي الأسبوع"]
        X, last = M.bars(A, 1)
        F, _ = RT.read(X[:, 1], X[:, 2], X[:, 3], np.sign(X[:, 3] - RT.ema(X[:, 3], 200)), L=3, keep=1)
        dv = (F["DH2"][last] > 0) & (wk > 0)[:, None]
        g, r = sig > 0, (sig < 0) & (wk < 0)[:, None]
        g[:, 30:] = r[:, 30:] = dv[:, 53:] = False
        print(f"══ {name}")
        for nm, up in (("لونُ CVD وحدَه", g), ("ومعه الدايفرجنس", g | dv)):
            e = np.where(up, 1, np.where(r, -1, 0))
            e[:, :LO] = 0
            i = np.where((e != 0).any(1) & (np.arange(n) >= 200))[0]
            j = (e[i] != 0).argmax(1)
            u = e[i, j] > 0
            i, j = i[u], j[u]
            for wide in (2, 1):
                c, p = pair(A, C, sg, i, j, px, wide, dear=.97)
                h = i < np.median(i)
                x = "".join("x" if v < 0 else " " for v in p).split()
                print(f"  {nm} · عرض {wide}: {len(i) / (n - 200) * 252:.0f}/سنة · نجح {100 * (p > 0).mean():.0f}٪ {p.mean():+.1f}$ (t {t(p / c):+.1f}) · النصفان {p[h].mean():+.1f} {p[~h].mean():+.1f} · أطولُ خسائر {max(map(len, x), default=0)} · {scale(n, i, c, p)}")


def main():
    V = O.vix()
    keys = sorted(V)
    for name in ("SPY-old", "QQQ-old", "SPY", "QQQ", "IWM", "DIA"):
        if not os.path.exists(os.path.join(O.BARS, name + ".csv.gz")) or len(O.load(name)[0]) < 400:
            continue
        ds, A, C, tot, sg, _ = Q.model(name, V, keys)
        px, sig, n = {"QQQ": 670.0, "IWM": 266.0, "DIA": 480.0}.get(name[:3], 738.0), signal(A, tot), len(ds)
        yr = np.array([d.year for d in ds])
        mid = np.median(yr[130:])
        print(f"══ {name} · {ds[130]} ← {ds[-1]}")
        s40 = signal(A, tot, back=40)                            # ‏D1160: ما يراه الخادم — مزوّدُ الشموع يعطي ستّين يوماً
        for nm, m in (("أخضر", sig > 0), ("أخضر بوسيط 40 يوماً", s40 > 0), ("كلُّ يوم", np.ones((n, 78), bool)), ("أحمر", sig < 0), ("أحمر بوسيط 40 يوماً", s40 < 0)):
            i, k = first(m)
            h, s = yr[i] < mid, -1 if nm[:4] == "أحمر" else 1
            r = s * (C[i, 77] / A[i, k + 1, 0] - 1)
            print(f"  {nm}: {len(i)} يوماً ({len(i) / (n - 130) * 252:.0f} في السنة) · الصندوقُ إلى الإغلاق {100 * r.mean():+.3f}٪ (t {t(r):+.1f}) النصفان {100 * r[h].mean():+.3f} {100 * r[~h].mean():+.3f}")
            if s > 0:
                for wd in (1, 2, 3):
                    c, p = pair(A, C, sg, i, k, px, wd)
                    q = p / c
                    c2, p2 = pair(A, C, sg, i, k, px, wd, dear=.85)
                    print(f"     العقدان بعرض {wd}: {np.median(c):.0f}$ نجح {100 * (p > 0).mean():.0f}٪ {p.mean():+.1f}$ {100 * q.mean():+.1f}٪ (t {t(q):+.1f}) النصفان {100 * q[h].mean():+.1f} {100 * q[~h].mean():+.1f} · ولو كان التقلّبُ المسعَّرُ أدنى 15٪: نجح {100 * (p2 > 0).mean():.0f}٪ {p2.mean():+.1f}$ {100 * (p2 / c2).mean():+.1f}٪")
                    if nm[:4] == "أخضر":
                        print("         " + scale(n, i, c, p))
            else:
                g, K = px / A[i, k + 1, 0], round(px * .9975)
                c = 100 * (opt(np.full(len(i), px), np.full(len(i), float(K)), sg[i, k], False) * 1.01 + .005) + FEE
                e55 = 100 * np.maximum(opt(g * C[i, 76], np.full(len(i), float(K)), sg[i, 76], False) * .99 - .005, 0)
                q = (e55 - np.where(e55 > FEE, FEE, 0)) / c - 1
                print(f"     بوت يُباع 15:55: نجح {100 * (q > 0).mean():.0f}٪ {100 * q.mean():+.0f}٪ (t {t(q):+.1f}) النصفان {100 * q[h].mean():+.0f} {100 * q[~h].mean():+.0f}")
                v = 100 * np.maximum(K - g * C[i, 77], 0)
                q = (v - np.where(v > 0, FEE, 0)) / c - 1
                print(f"     بوت: {np.median(c):.0f}$ نجح {100 * (q > 0).mean():.0f}٪ {100 * q.mean():+.0f}٪ (t {t(q):+.1f}) النصفان {100 * q[h].mean():+.0f} {100 * q[~h].mean():+.0f}")


if __name__ == "__main__":
    {"weekly": weekly, "main": main, "lines": lines, "trend": trend, "flow": flow, "rsis": rsis, "hidden": hidden, "mix": mix, "points": points, "deploy": deploy, "path": path}.get(os.environ.get("PART"), path)()

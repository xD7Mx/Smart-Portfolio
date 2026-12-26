"""‏H229 — نمطُ المنافس المكشوف (‏H228) على المؤشّر داخل اليوم، والعقدُ عقدان لليوم نفسه بدل كولٍ واحد (المالك 2026-12-26: «بامكاننا تقويته بانفسنا سواء سعره او وقته او بيعه»).

الإشارة: على شموع هايكن آشي نصفِ ساعةٍ متّصلةٍ عبر الأيّام يقطع متوسّطُ شمعتين متوسّطَ 42 صعوداً، ثمّ يتجاوز السعرُ قمّةَ شمعة القطع خلال عشرين شمعةً قبل أن يكسر قاعَها.
والشراء: افتتاحُ الدقائق الخمس التالية للتجاوز بين 10:00 و14:30، أوّلَ مرّةٍ في اليوم: يُباع بوتٌ دون السعر بنصف الحركة الباقية ويُشترى الذي تحته بدولارين، إلى الإغلاق.
السعرُ محسوبٌ كما في ‏cvd_pair.py وعمولةُ الأمر 2.29$؛ و«الزيادة» ما فوق كلّ الأيّام في الدقيقة نفسها.

    BARS=<مجلّد الشموع> python rival_day.py              وقتُ الشراء والبيع والحدُّ والعرض (وعلى الخادم بشموع 2007–2016: مهمّة ibkr_measure)
    PART=paths …    المسارُ القائم ومعه النمط · PART=rule …    القاعدةُ وحدَها بكلّ حدٍّ وجهة
"""
import os
import sys

sys.argv = ["x", "none"]
import numpy as np                              # noqa: E402

import cvd_pair as X                            # noqa: E402

DEAR = .71                                       # ما يسعّره السوقُ من الحركة الباقية بعد الإشارة ÷ ما يحسبه نموذجُنا (17 لحظةً في 15 يوماً بعروض QQQ الفعليّة، ‏both_opra.py)
STEP, LO, HI = {"SPY": .00214, "QQQ": .0025, "IWM": .003}, 6, 60


def ema(x, s):
    y, a = np.empty(len(x)), 2 / (s + 1)
    y[0] = x[0]
    for i in range(1, len(x)):
        y[i] = y[i - 1] + a * (x[i] - y[i - 1])
    return y


def candles(A, m, ha=True):
    n = len(A)
    B = A.reshape(n, 78 // m, m, 5)
    o, h, lo, c = B[:, :, 0, 0].ravel(), B[:, :, :, 1].max(2).ravel(), B[:, :, :, 2].min(2).ravel(), B[:, :, -1, 3].ravel()
    if not ha:
        return o, h, lo, c
    k, f = (o + h + lo + c) / 4, np.empty(len(o))
    f[0] = (o[0] + c[0]) / 2
    for i in range(1, len(k)):
        f[i] = (f[i - 1] + k[i - 1]) / 2
    return f, np.maximum(h, np.maximum(f, k)), np.minimum(lo, np.minimum(f, k)), k


def alerts(A, m=6, s=1, fast=2, slow=42, ha=True, step=.0025, late=20, delay=0):
    """كلُّ تنبيه: (اليوم، الخانةُ التي اكتمل فيها التجاوز، حدُّ الإلغاء)."""
    o, h, lo, c = candles(A, m, ha)
    k, N = (o + h + lo + c) / 4, 78 // m
    v = (ema(k, fast) - ema(k, slow)) * s > 0
    H, L, out = A[:, :, 1].ravel(), A[:, :, 2].ravel(), []
    for i in np.where(v[1:] & ~v[:-1])[0] + 1 + delay:
        if i < slow or i >= len(k):
            continue
        top, end = (h[i], lo[i] * (1 - step)) if s > 0 else (lo[i], h[i] * (1 + step))
        at = (i // N) * 78 + (i % N + 1) * m                            # أوّلُ خمس دقائق بعد اكتمال شمعة القطع
        for j in range(at, min(len(H), at + late * m)):
            if (L[j] <= end) if s > 0 else (H[j] >= end):
                break
            if (H[j] > top) if s > 0 else (L[j] < top):
                out.append((j // 78, j % 78, end))
                break
    return np.array(sorted(out), float).reshape(-1, 3)


def first(a, lo=LO, hi=HI, start=130):
    seen, i, k = set(), [], []
    for d, b, _ in a:
        if d >= start and lo <= b < hi and d not in seen:
            seen.add(d)
            i.append(int(d))
            k.append(int(b))
    return np.array(i, int), np.array(k, int)


def show(nm, r, half, dollars=None):
    say = lambda a, d: f"{len(a)}ص {100 * (a > 0).mean():.0f}٪ {100 * a.mean():+.1f}٪ {d.mean():+.1f}$ t{X.t(a):+.1f}" if len(a) > 19 else f"{len(a)}ص"     # noqa: E731
    print(f"  {nm}: " + " | ".join(say(r[u], dollars[u]) for u in (~half, half)))


def legs(A, C, sg, i, k, px, wd, off, dear, up=True, out=None):
    """عقدا الصعود (أو الهبوط) والحدُّ عند السعر حين ‏off صفر؛ و‏out خانةُ البيع قبل الإغلاق بسنتين للعقد."""
    if out is None:
        return (X.pair if up else X.bear)(A, C, sg, i, k, px, wd, off, dear)
    w = np.maximum(sg[i, k], 1e-5) * dear
    K, S = np.round(px * np.exp(-off * w)), np.full(len(i), px)
    c = 100 * (X.opt(S, K - wd, w, True) - X.opt(S, K, w, True) + .02) + X.FEE
    e, z = px / A[i, k + 1, 0] * C[i, out], np.maximum(sg[i, out], 1e-5) * dear
    return c, 100 * np.clip(X.opt(e, K - wd, z, True) - X.opt(e, K, z, True) - .04, 0, wd) - X.FEE - c


def main():
    V, F, S = X.O.vix(), {}, {}
    keys = sorted(V)
    for name in ("SPY", "QQQ", "SPY-old", "QQQ-old"):
        if os.path.exists(os.path.join(X.O.BARS, name + ".csv.gz")):
            ds, A, C, tot, sg, _ = X.Q.model(name, V, keys)
            Z, last = X.M.bars(A, 6)
            c30 = np.sign(X.M.color(Z)[0][last])
            F[name] = ([str(d) for d in ds], A, C, sg, 670.0 if name[:3] == "QQQ" else 738.0)
            for s in (1, -1):
                a = alerts(A, s=s, step=STEP[name[:3]])
                i, k = first(a)
                g = c30[i, k] == s
                S[name, s, "وحدها"], S[name, s, "ومعها CVD"] = (i, k), (i[g], k[g])
            print(f"══ {name} {ds[0]} ← {ds[-1]} ({len(ds)} يوماً، والنصفان عند {ds[len(ds) // 2]})")
    for name in F:
        for s in (1, -1):
            for lab in ("وحدها", "ومعها CVD"):
                i, k = S[name, s, lab]
                targets = [name] + [x for x in F if s > 0 and name[:3] == "QQQ" and x[:3] == "SPY" and x[3:] == name[3:]]
                for tg in targets:
                    d0, (days, A, C, sg, px) = F[name][0], F[tg]
                    ix = {d: j for j, d in enumerate(days)}
                    m = np.array([d0[a] in ix for a in i], bool)
                    ii, kk = np.array([ix[d0[a]] for a in i[m]], int), k[m]
                    ok = np.isfinite(sg[ii, kk])
                    ii, kk = ii[ok], kk[ok]
                    hf = ii >= len(days) // 2
                    for nm, off, wd, dear, out in (("عند السعر", 0, 2, DEAR, None), ("عند السعر والثمنُ كالمحسوب", 0, 2, 1.0, None), ("عند السعر يُباع 15:50", 0, 2, DEAR, 75), ("عرضُ دولار", 0, 1, DEAR, None),
                                                   ("عرضُ ثلاثة", 0, 3, DEAR, None), ("نصفُ الحركة", .5, 2, DEAR, None)):
                        if s < 0 and out:
                            continue
                        c, p = legs(A, C, sg, ii, kk, px, wd, off, dear, s > 0, out)
                        show(f"{'كول' if s > 0 else 'بوت'} {name} {lab} ⇐ {tg} · {nm} (نحو {np.mean(c):.0f}$)", p / c, hf, p)
                if s > 0:                                                  # الشاهد: كلُّ يومٍ في الدقيقة نفسِها بالثمن نفسِه
                    _, A, C, sg, px = F[name]
                    hf, d = np.arange(len(A)) >= len(A) // 2, []
                    for b in range(LO, HI):
                        z = np.where((np.arange(len(A)) >= 130) & np.isfinite(sg[:, b]))[0]
                        c, p = legs(A, C, sg, z, np.full(len(z), b), px, 2, 0, DEAR)
                        d.append([np.mean((p / c)[hf[z] == q]) for q in (False, True)])
                    d = np.array(d)
                    i = i[np.isfinite(sg[i, k])]
                    print("    كلُّ يومٍ في تلك الدقائق: " + " | ".join(f"{100 * np.mean(d[S[name, s, lab][1] - LO, q]):+.1f}٪" for q in (0, 1)))


def paths():
    """المسارُ القائم على الحساب التجريبيّ (لونُ CVD أو الدايفرجنس، ‏D1160 و‏D1162) ومعه النمط: أيُّ إشارةٍ وأيُّ حدٍّ لعقدَي S&P، بثمن السوق وثلاثة دولاراتٍ فوقه."""
    import rsi_trend as RT
    V = X.O.vix()
    keys = sorted(V)
    for tail in ("-old", ""):
        if not os.path.exists(os.path.join(X.O.BARS, "SPY" + tail + ".csv.gz")):
            continue
        ds, A, C, tot, sg, pv = X.Q.model("SPY" + tail, V, keys)
        n, ix, T = len(ds), {str(d): j for j, d in enumerate(ds)}, {}
        F0 = X.chart(ds, A, C, pv)
        wk, l200 = F0["هايكن آشي الأسبوع"], F0["خطُّ 200"]
        g = X.signal(A, tot, back=40) > 0
        B, last = X.M.bars(A, 1)
        R, _ = RT.read(B[:, 1], B[:, 2], B[:, 3], np.sign(B[:, 3] - RT.ema(B[:, 3], 200)), L=3, keep=1)
        dv = (R["DH2"][last] > 0) & (wk > 0)[:, None]
        g[:, :LO + 1] = g[:, 30:] = dv[:, :LO + 1] = dv[:, 53:] = False
        T["لون CVD"], T["دايفرجنس"] = g, dv
        for nm in ("SPY", "QQQ"):
            qs, QA = (ds, A) if nm == "SPY" else X.Q.model(nm + tail, V, keys)[:2]
            Z, la = X.M.bars(QA, 6)
            col, m = np.sign(X.M.color(Z)[0][la]), np.zeros((n, 78), bool)
            for a, b, _ in alerts(QA, step=STEP[nm]):
                a, b = int(a), int(b)
                j = ix.get(str(qs[a]))
                if j is not None and LO <= b < HI and col[a, b] > 0:
                    m[j, b] = True
            T["نمط " + nm] = m
        cut, ok = n // 2, np.arange(n) >= 200
        print(f"══ S&P {ds[200]} ← {ds[-1]}، والنصفان عند {ds[cut]}")

        def go(nm, m, off=0.0, wd=2, dear=DEAR, more=3.0, need=None):
            i = np.where(m.any(1) & ok)[0]
            k = m[i].argmax(1)
            z = np.isfinite(sg[i, k]) if need is None else np.isfinite(sg[i, k]) & need(i, k)
            i, k = i[z], k[z]
            c, p = X.pair(A, C, sg, i, k, 738.0, wd, off, dear)
            c, p = c + more, p - more
            say = lambda u: f"{100 * (p[u] > 0).mean():.0f}٪ {p[u].mean():+.1f}$ t{X.t((p / c)[u]):+.1f}" if u.sum() > 19 else f"{u.sum()}"     # noqa: E731
            print(f"  {nm} · بُعد {off} عرض {wd} (‎×{dear}): {len(i) / (n - 200) * 252:.0f}/سنة بنحو {c.mean():.0f}$ · {say(i < cut)} | {say(i >= cut)} · {X.scale(n, i, c, p)}")
        old, pat = T["لون CVD"] | T["دايفرجنس"], T["نمط SPY"] | T["نمط QQQ"]
        for off in (.5, .25, 0.0):
            for dear in (DEAR, .86):
                go("القائم", old, off, dear=dear)
        for nm in T:
            go(nm, T[nm])
        go("النمطُ من أيّهما", pat)
        go("النمطُ من أيّهما", pat, wd=1)
        go("النمطُ من أيّهما", pat, off=.25)
        go("النمطُ من أيّهما", pat, off=.5)
        go("النمطُ أو الدايفرجنس", pat | T["دايفرجنس"])
        go("الكلّ", pat | old)
        go("الكلّ", pat | old, wd=1)
        near = {q: np.cumsum(T[q], 1) > 0 for q in T}
        num = sum(v.astype(int) for v in near.values())
        go("النمطُ من الصندوقين معاً", near["نمط SPY"] & near["نمط QQQ"] & (T["نمط SPY"] | T["نمط QQQ"]))
        go("الثانيةُ من أربع إشارات", (num >= 2) & (T["نمط SPY"] | T["نمط QQQ"] | T["لون CVD"] | T["دايفرجنس"]))
        go("النمطُ والأسبوعُ صاعد", pat, need=lambda i, k: wk[i] > 0)
        go("النمطُ والأسبوعُ هابط", pat, need=lambda i, k: wk[i] < 0)
        go("النمطُ فوق خطّ 200", pat, need=lambda i, k: l200[i] > 0)
        go("النمطُ تحت خطّ 200", pat, need=lambda i, k: l200[i] < 0)
        go("النمطُ قبل 12:00", pat, need=lambda i, k: k < 30)
        go("النمطُ بعد 12:00", pat, need=lambda i, k: k >= 30)


def sale():
    """متى يُباع؟ النمطُ من أيّ الصندوقين ومعه لونُ CVD: إلى الإغلاق، أو عند كسر حدّ الإلغاء، أو عند بلوغ أكثر الربح، أو عند انقلاب اللون — وآخرُ وقتٍ للشراء والحدُّ والعرض."""
    V = X.O.vix()
    keys = sorted(V)
    for tail in ("-old", ""):
        if not os.path.exists(os.path.join(X.O.BARS, "SPY" + tail + ".csv.gz")):
            continue
        ds, A, C, _, sg, _ = X.Q.model("SPY" + tail, V, keys)
        n, ix, px, G, red = len(ds), {str(d): j for j, d in enumerate(ds)}, 738.0, [], None
        for nm in ("SPY", "QQQ"):
            qs, QA = (ds, A) if nm == "SPY" else X.Q.model(nm + tail, V, keys)[:2]
            Z, la = X.M.bars(QA, 6)
            col = np.sign(X.M.color(Z)[0][la])
            red = col < 0 if nm == "SPY" else red
            for a, b, end in alerts(QA, step=STEP[nm]):
                a, b = int(a), int(b)
                j = ix.get(str(qs[a]))
                if j is not None and j >= 200 and LO <= b < HI and np.isfinite(sg[j, b]):
                    G.append((j, b, end / QA[a, b, 3], col[a, b] > 0))
        G.sort()
        print(f"══ S&P {ds[200]} ← {ds[-1]}، والنصفان عند {ds[n // 2]}")

        def go(nm, hi=30, off=0.0, wd=2, how=None, green=True, lo=LO, dear=DEAR):
            seen, T = set(), []
            for j, b, end, g in G:
                if j not in seen and lo <= b < hi and (g or not green):
                    seen.add(j)
                    T.append((j, b, end))
            i, k, end = (np.array(x) for x in zip(*T))
            c, p = X.pair(A, C, sg, i, k, px, wd, off, dear)
            c, p = c + 3, p - 3
            if how:
                K = np.round(px * np.exp(-off * np.maximum(sg[i, k], 1e-5) * dear))
                done = np.zeros(len(i), bool)
                for b in range(k.min() + 1, 76):
                    e, z = px / A[i, k + 1, 0] * C[i, b], np.maximum(sg[i, b], 1e-5) * dear
                    v = X.opt(e, K - wd, z, True) - X.opt(e, K, z, True) - .04
                    hit = {"كسر": C[i, b] < end * C[i, k], "لون": red[i, b], "90٪": v >= .9 * wd, "80٪": v >= .8 * wd, "نصف": v <= .5 * c / 100}[how]
                    u = ~done & (b > k) & hit
                    p[u] = (100 * np.clip(v, 0, wd) - X.FEE - c)[u]
                    done |= u
            say = lambda u: f"{100 * (p[u] > 0).mean():.0f}٪ {p[u].mean():+.1f}$ t{X.t((p / c)[u]):+.1f}" if u.sum() > 19 else f"{u.sum()}"     # noqa: E731
            print(f"  {nm}: {len(i) / (n - 200) * 252:.0f}/سنة بنحو {c.mean():.0f}$ · {say(i < n // 2)} | {say(i >= n // 2)} · {X.scale(n, i, c, p)}")
        go("قبل 12:00 إلى الإغلاق")
        for h, nm in (("كسر", "والبيعُ عند كسر حدّ الإلغاء"), ("لون", "والبيعُ عند احمرار CVD"), ("90٪", "والبيعُ عند تسعة أعشار العرض"), ("80٪", "وعند ثمانية أعشاره"), ("نصف", "والبيعُ عند نصف الثمن")):
            go(nm, how=h)
        for hi, nm in ((18, "الشراءُ حتى 11:00"), (24, "حتى 11:30"), (36, "حتى 12:30"), (42, "حتى 13:00")):
            go(nm, hi=hi)
        go("بلا لون CVD", green=False)
        for off, wd in ((0, 1), (0, 3), (.25, 1), (.25, 2), (.25, 3), (.5, 2), (.5, 3), (-.25, 2)):
            go(f"الحدُّ عند {off} والعرضُ {wd}", off=off, wd=wd)
        for d in (.6, .85, 1.0):
            go(f"والسوقُ يسعّر {d} من حركتنا", dear=d)


if __name__ == "__main__":
    {"rule": main, "paths": paths}.get(os.environ.get("PART"), sale)()

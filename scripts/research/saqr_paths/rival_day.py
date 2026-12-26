"""‏H229 — نمطُ المنافس المكشوف (‏H228) على المؤشّر داخل اليوم، والعقدُ عقدان لليوم نفسه بدل كولٍ واحد (المالك 2026-12-26: «بامكاننا تقويته بانفسنا سواء سعره او وقته او بيعه»).

الإشارة: على شموع هايكن آشي نصفِ ساعةٍ متّصلةٍ عبر الأيّام يقطع متوسّطُ شمعتين متوسّطَ 42 صعوداً، ثمّ يتجاوز السعرُ قمّةَ شمعة القطع خلال عشرين شمعةً قبل أن يكسر قاعَها.
والشراء: افتتاحُ الدقائق الخمس التالية للتجاوز بين 10:00 و14:30، أوّلَ مرّةٍ في اليوم: يُباع بوتٌ دون السعر بنصف الحركة الباقية ويُشترى الذي تحته بدولارين، إلى الإغلاق.
السعرُ محسوبٌ كما في ‏cvd_pair.py وعمولةُ الأمر 2.29$؛ و«الزيادة» ما فوق كلّ الأيّام في الدقيقة نفسها.

    BARS=<مجلّد الشموع> python rival_day.py        (وعلى الخادم بشموع 2007–2016: مهمّة ibkr_measure)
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


if __name__ == "__main__":
    main()

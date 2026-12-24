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
    main()

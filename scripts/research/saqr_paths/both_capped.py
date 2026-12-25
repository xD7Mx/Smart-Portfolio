"""‏H191 — «العقدان معاً» (‏H164) بثمنٍ يناسب 250$: كلُّ عقدٍ يُشترى ويُباع أبعدُ منه بنقاطٍ قليلة، فينزل الثمنُ وتُحدّ أعلى نتيجة.

الإشارةُ كما في ‏both_sides.py بلا تغيير: أوّلُ شمعةٍ تتّفق فيها القراءاتُ السبع على الهبوط بين 10:00 و14:00، والإمساكُ إلى الإغلاق (‏XSP يُحسم نقداً).
العقدُ المبيعُ يُسعَّر بمعامل المشترى نفسِه لا بمعامل الأبعد (وهو أعلى)، فلا يُحسب له ما لم يُقرأ. وفوق كلّ عقدٍ سنتٌ أو 1٪، والعمولةُ 1.15$ لكلّ عقد.

    BARS=<مجلّد الشموع> python both_capped.py
"""
import sys
sys.argv = sys.argv[:1]
import numpy as np                               # noqa: E402

import both_sides as B                           # noqa: E402


def capped(s, f, w, off=.0025, real=True, dear=1.0, legs=(True, False), old=None):
    i = np.where(f >= 0)[0]
    k = f[i]
    sg = (s.v1 if real else s.sg)[i, k]
    ok = ~np.isnan(sg) & (k + 1 < 77)
    i, k, sg = i[ok], k[ok], sg[ok] * dear
    if real:
        sg = sg * np.interp((k + 1) / 12, B.HH, B.FIX.get(off, B.FIX[.005]))
    S1, c, v = s.L / s.A[i, k + 1, 0] * s.A[i, 77, 3], np.zeros(len(i)), np.zeros(len(i))
    for call in legs:
        a = 1 if call else -1
        K = np.round(s.L * (1 + a * off))
        for KK, sign in ((K, 1),) if w is None else ((K, 1), (K + a * w, -1)):
            s2 = sg if real else sg * (1 - .08 * np.clip(np.log(KK / s.L) / sg, -2.5, 2.5))
            p = B.opt(s.L, KK, s2, call)
            c += sign * p + np.maximum(.01, .01 * p)
            v += sign * np.maximum(S1 - KK if call else KK - S1, 0)
    n = len(legs) * (1 if w is None else 2)
    return i, 100 * c + 1.15 * n, 100 * (v - c) - 1.15 * n


def main():
    for sym in ("SPY", "QQQ"):
        s = B.Fund(sym)
        f = s.first()
        yrs = (s.ds[-1] - s.ds[60]).days / 365.25
        for real, nm in ((True, "بمؤشّر اليوم الواحد"), (False, "بمؤشّر الخوف")):
            print(f"══ {sym} · {nm}")
            for w in (None, 1, 2, 3, 4, 5, 6, 8):
                for dear in (1.0, 1.1):
                    t = capped(s, f, w, real=real, dear=dear)
                    r = t[2] / t[1]
                    y = (s.ds[-1] - s.ds[t[0][0]]).days / 365.25
                    q = r.mean() / r.std() * (len(r) / y) ** .5
                    h = np.linspace(0, .9, 91)
                    g = np.array([np.log(np.maximum(1 + x * r, 1e-9)).sum() / y / 52 for x in h])
                    print(s.line(f"{'بلا سقف' if w is None else f'سقفُ {w}'}{'' if dear == 1 else ' أغلى 10٪'}", t), f"· الجودة {q:.2f} · أفضلُ نموٍّ في الأسبوع {100 * (np.exp(g.max()) - 1):.2f}٪ بحصّة {h[g.argmax()]:.2f}")


if __name__ == "__main__":
    main()

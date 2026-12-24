"""فكرةُ المالك (2026-12-24): ربحٌ سريعٌ ولو كان بسيطاً — على SPY وQQQ بشموع الخمس دقائق، وبإشارةٍ كإشارة المنافس على المؤشّر: قاعٌ ثمّ ارتداد.

الإشارات (كولٌ لليوم نفسِه على بُعد 0.25٪، وعكسُها بوت): ‏«ارتداد»: قاعُ اليوم دون افتتاحه بنصف انحرافٍ فأكثر، ثمّ صعد السعرُ عنه نصفَ انحراف — أوّلُ مرّةٍ بين 10:00 و15:00.
«المحور والأطر»: أوّلُ اتّفاقٍ للقراءات السبع في الجهة. «10:30»: كلُّ يومٍ بلا إشارة. والبيعُ عند هدفٍ صغيرٍ أو عند 15:55. الثمنُ كما في ‏both_old.py.
    BARS=<مجلّد الشموع> python quick.py        (وعلى الخادم: مهمّة ibkr_measure)
"""
import os

import numpy as np

import both_old as O


def model(name, V, keys):
    ds, A = O.load(name)
    n, C, tot = len(ds), A[:, :, 3], O.F.agree(A).sum(2)
    pv, j = np.full(n, np.nan), 0
    for i, d in enumerate(ds):
        while j < len(keys) and keys[j] < d:
            j += 1
        pv[i] = V[keys[j - 1]] if j else np.nan
    pc = np.r_[np.nan, C[:-1, 77]]
    base = pv[:, None] * np.exp(-O.BETA * np.log(C / pc[:, None])) / 100 / 252 ** .5
    q = np.abs(np.log(C[:, 77:] / C)) / (base * (2 / np.pi) ** .5)
    cs = np.nancumsum(np.where(np.isnan(q), 0, q), 0)
    sg = np.full((n, 78), np.nan)
    for i in range(120, n):
        a = max(1, i - O.BACK)
        sg[i] = base[i] * (cs[i - 1] - cs[a - 1]) / (i - a) * O.PREM
    return ds, A, C, tot, sg, pv / 100 / 252 ** .5


def first(m, lo=5, hi=66):
    m = m.copy()
    m[:, :lo] = m[:, hi:] = False
    f = np.where(m.any(1), m.argmax(1), -1)
    f[:120] = -1
    return f


def play(A, C, sg, f, px, call, tp):
    i = np.where(f >= 0)[0]
    k = f[i]
    g, K = px / A[i, k + 1, 0], np.full(len(i), round(px * (1.0025 if call else .9975)))

    def val(S, s):
        s = np.maximum(s, 1e-5)
        return O.opt(S, K, s * (1 - .08 * np.clip(np.log(K / S) / s, -2.5, 2.5)), call)
    p = val(np.full(len(i), px), sg[i, k])
    c, out = p + np.maximum(.01, .01 * p), np.full(len(i), np.nan)
    for j in range(int(k.min()) + 1, 77):
        on = np.isnan(out) & (j > k)
        v = val(g * C[i, j], sg[i, j])
        v = v - np.maximum(.01, .01 * v)
        if tp:
            out = np.where(on & (v >= c * (1 + tp)), c * (1 + tp), out)
        if j == 76:
            out = np.where(np.isnan(out), np.maximum(v, 0), out)
    return i, 100 * c, 100 * (out - c) - 4.58


def main():
    V = O.vix()
    keys = sorted(V)
    for name in ("SPY-old", "QQQ-old", "SPY", "QQQ"):
        if not os.path.exists(os.path.join(O.BARS, name + ".csv.gz")):
            continue
        ds, A, C, tot, sg, sd = model(name, V, keys)
        px, Op = O.PX.get(name[:3], 735.0), A[:, :1, 0]
        lo, hi = np.minimum.accumulate(A[:, :, 2], 1), np.maximum.accumulate(A[:, :, 1], 1)
        h = .5 * sd[:, None]
        S = {"ارتداد": (first((lo <= Op * (1 - h)) & (C >= lo * (1 + h))), first((hi >= Op * (1 + h)) & (C <= hi * (1 - h)))),
             "المحور والأطر": (first(tot >= 7), first(tot <= -7)), "10:30": (first(np.ones_like(tot, bool), 11),) * 2}
        print(f"══ {name} · {ds[120]} ← {ds[-1]}")
        for nm, ff in S.items():
            for call, f in zip((True, False), ff):
                row = []
                for tp in (.1, .2, .3, .5, None):
                    i, c, p = play(A, C, sg, f, px, call, tp)
                    r = p / c
                    row.append(f"{'بلا هدف' if tp is None else f'‎+{100 * tp:.0f}٪'}: نجح {100 * (p > 0).mean():.0f}٪ {100 * r.mean():+.1f}٪ (t {r.mean() / r.std() * len(r) ** .5:+.1f})")
                print(f"  {nm} {'كول' if call else 'بوت'} · {len(i)} · ثمن {np.median(c):.0f}$ · " + " · ".join(row))


if __name__ == "__main__":
    main()

"""‏H263 — ليلتا إشارةٍ متتاليتان: يُباع عقدُ أمس قبل إغلاق يومه بعشر دقائق ليُشترى بماله عقدُ الليلة، بدل أن يُحبس إلى الحسم فتفوت الثانية.

    BARS=<مجلّد شموع IBKR> PYTHONPATH=<duckdb>:. python free_money.py <e.db> <مجلّد المصفوفات>

نصفُ ليالي الإشارة منذ 2022 يتبع أختَه مباشرة (‏H199)، والبيعُ عند أوّل ربحٍ كلَّ مرّةٍ لا ينفع (‏H261) لأنّ العمولةَ تُدفع كلَّ مرّة؛ وهذا بيعٌ مشروط: ليلةُ
إشارةٍ أخرى، والنقدُ لا يكفيها. وثمنُ البيع محسوبٌ من سعر المؤشّر 15:50 بتقلّب العقد وما بقي من يومه، ينقصه نصفُ فرق السعر وعمولةٌ ثانية.
والدخولُ بعروض SPY المسجَّلة (‏Philipp D. Dubach، Historic Options Dataset، رخصة MIT). ويلزمه حسابُ هامش: الحسابُ النقديُّ لا يعيد ثمنَ البيع قبل يوم.
"""
import math
import sys

sys.argv = [sys.argv[0], *sys.argv[1:3], "250"]
import numpy as np                                          # noqa: E402

import binary_night as X                                    # noqa: E402
sys.argv = ["x", X.OUT]
import cut_loss as C                                        # noqa: E402
from app.services.broker_big import share                   # noqa: E402

B, L, R, SS, N, n, DD = X.B, X.L, X.R, X.SS, X.N, X.R.n, X.R.DD


def at_1550(i, z, w):
    """قيمةُ العقد يومَه 15:50 من عشرة سنتاتٍ إلى دولار (‏w صفرٌ للعقد اليوميّ)."""
    if i + 1 >= n or int(DD[i]) not in C.BAR or int(DD[i + 1]) not in C.BAR:
        return np.nan
    s0, b = C.BAR[int(DD[i])][-1, 3], C.BAR[int(DD[i + 1])]
    left = C.LEFT if len(b) == 78 else np.interp(np.linspace(0, 1, len(b)), np.linspace(0, 1, 78), C.LEFT)
    s, sd, hi = b[-3, 3] / s0, max(L.sg[i] * math.sqrt(max(left[-3], 0)), 1e-6), math.exp(z * L.sg[i])
    return w * C.pair(s, hi, hi - w / 733, sd) if w else C.worth(s, hi, sd)


SALE = {(z, w): np.array([at_1550(i, z, w) if N[i] else np.nan for i in range(n)]) for z, w in ((-.75, 1), (-.75, 2), (-.75, 3), (-1.0, 0))}


def run(kind, ix, sell, fee, half, over=.015):
    """(الرصيدُ ليلةً ليلة، ربحُ كلّ أمر، كم مرّةً بيع، كم ليلةَ إشارةٍ بلا شراء)."""
    cash, held, p, g, sold, miss = B.B0, None, [B.B0], [], 0, 0
    for i in ix:
        back = held[0] * held[2] if held else 0.
        worth, free = cash + back, cash
        j, bought = held[3] if held else -1, None
        if N[i]:
            opts = []
            if kind == "pair":
                c, v = B.LEG[-.75]
                for w in B.W:
                    e = B.EST[-.75][w][i]
                    if np.isfinite(c[w][i] + v[w][i] + e):
                        opts.append((w, e + .02 * w, min(w - .01, round(e + SS.REACH * w, 2)), c[w][i] / 100, v[w][i]))
            elif np.isfinite(X.EST[i] + X.PR[-1.][i]):
                e = X.EST[i]
                opts.append((0, e, min(X.TOP, round(e + X.ROOM, 2)), min(.99, math.ceil(100 * (X.PR[-1.][i] + over) - 1e-6) / 100), 100. * X.WIN[-1.][i]))
            f = share(worth)
            for go in ((False, True) if sell and held and j == i - 1 and np.isfinite(held[1]) else (False,)):
                have = free + (held[0] * (100 * (held[1] - half) - fee) if go else 0.)
                for w, e, cap, px, pay in opts:
                    want = int(f * worth / (100 * e + fee) + 1e-9)
                    q = min(want, int(have / (100 * cap + fee) + 1e-9), 6)
                    if not q and w <= 1 and have >= 100 * cap + fee:
                        q = 1
                    if q and px <= cap + 1e-9:
                        bought = (q, w, px, pay, min(max(want, 1), 6))
                        break
                if go and bought:                                  # بيع عقدُ أمس فدخل ثمنُه النقدَ مكانَ حسمه
                    cash += have - free
                    back, sold = 0., sold + 1
                if bought and bought[0] >= bought[4]:              # كفى ما في اليد ⇐ لا يُباع شيء
                    break
            miss += bool(opts) and not bought
        cash += back
        held = None
        if bought:
            q, w, px, pay, _ = bought
            cash -= q * (100 * px + fee)
            assert cash - back > -1e-6, (cash, back)              # لا يُشترى بأكثرَ من النقد الحاضر
            held = (q, SALE[(-.75, w) if kind == "pair" else (-1., 0)][i], pay, i)
            g.append(q * (pay - 100 * px - fee))
        p.append(cash + (held[0] * held[2] if held else 0.))
    return p, g, sold, miss


if __name__ == "__main__":
    last = np.where(np.isfinite(L.sg))[0][-1] - 2
    for lab, lo, hi in (("11/2016–10/2022", C.keys[0], R.CUT), ("11/2022–12/2025", R.CUT, 99999)):
        S = np.where((DD >= lo) & (DD < hi) & (np.arange(n) < last))[0]
        nn = N[S].sum()
        print(f"{lab}: {nn} ليلةَ إشارة، منها بعد أختها مباشرةً {sum(N[i] and N[i - 1] for i in S)}")
        IX = []
        for bl in (9, 21, 63):
            a = np.random.default_rng(3 + bl).choice(S[:-bl], size=(200, 63 // bl))
            IX.append((a[:, :, None] + np.arange(bl)).reshape(200, 63))
        IX = np.concatenate(IX)
        for kind, fee, half in (("pair", SS.FEE, .02), ("pair", SS.FEE, .04), ("day", 2.29, .015), ("day", .25, .015), ("day", .25, .03)):
            for sell in (False, True):
                A = [run(kind, i, sell, fee, half) for i in IX]
                P, t = np.array([a[0] for a in A]), np.array([x for a in A for x in a[1]])
                print(f"{lab} · {'عقدان ‎−0.75' if kind == 'pair' else 'عقدُ الغد'} · {fee}$ · ينقص البيعَ {100 * half:.1f} سنت · {'يُباع أمسُ متى لزم' if sell else 'حتى الحسم'}: الأسبوع "
                      f"{100 * ((np.median(P[:, 63]) / 250) ** (5 / 63) - 1):+.1f}٪ · العُشرُ الأدنى {np.quantile(P[:, 63], .1):.0f}$ · دون النصف {100 * (P.min(1) < 125).mean():.0f}٪ · خاسرة {100 * (P[:, 63] < 250).mean():.0f}٪ · "
                      f"نجح {100 * (t > 0).mean():.0f}٪ · أوامرُ {len(t) / len(A):.1f} · بيع {np.mean([a[2] for a in A]):.1f} · فاتت {np.mean([a[3] for a in A]):.1f}")

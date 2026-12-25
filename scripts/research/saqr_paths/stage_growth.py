"""‏H192 — نموُّ الأسبوع بحسب مبلغ المحفظة: ليلةُ القوّة ومعها «العقدان معاً» (‏H164) نهاراً على QQQ وSPY، بعقودٍ صحيحةٍ لا كسورَ فيها.

المالك 2026-12-25: «أكمل البحث عن طريقة ترفع النمو الأسبوعي إلى 20%». النهارُ والليلُ لا يتزاحمان على النقد: العقدان يُباعان 15:55 فيعود مالُهما قبل شراء الليلة.
الحصّةُ لكلّ مصدرٍ تُختار على نصفٍ وتُقاس على الآخر، ثمّ محاكاةٌ من مبالغَ مختلفةٍ بعقودٍ صحيحةٍ وعمولة 2.29$ للأمر.

    BARS=<مجلّد الشموع> python stage_growth.py [1.0 معاملُ غلاء العقدين نهاراً]
"""
import contextlib
import io
import sys

DEAR = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0
sys.argv = ["x", "300", "250"]
import numpy as np                               # noqa: E402

with contextlib.redirect_stdout(io.StringIO()):
    import streak_down as T
    import steady as S
    sys.argv = ["x"]
    import both_sides as B

n, yr, ds = S.n, S.yr, [str(x) for x in S.P.D.d]
ix = {d: i for i, d in enumerate(ds)}
NC, NW = S.tab(.5, .4)
night = S.sig & np.isfinite(NC[:, 3])
c3, w3 = T.pair(-.5, 3)
C, W = NC[:, 1:4].copy(), NW[:, 1:4].copy()                       # ليلةُ القوّة بعرض 1 و2 و3
three = T.night & np.isfinite(c3) & ~night
for w in (1, 2, 3):
    a, b = T.pair(-.5, w)
    C[three, w - 1], W[three, w - 1] = a[three], b[three]
DAY = {}
for sym in ("QQQ", "SPY"):
    s = B.Fund(sym)
    f = s.first()
    for real, nm in ((True, "يوم"), (False, "خوف")):
        cost, back = np.full(n, np.nan), np.full(n, np.nan)
        i, c, p = s.trade(f, real=real, ex=76, dear=DEAR)
        for a, x, y in zip(i, c, p):
            if str(s.ds[a]) in ix:
                cost[ix[str(s.ds[a])]], back[ix[str(s.ds[a])]] = x, y       # الثمنُ وصافي الربح بعد العمولة
        DAY[sym, nm] = (cost, back)

era = {"2017–2021": (yr >= 2017) & (yr < 2022), "2022–2026": yr >= 2022, "منذ 3/2024": np.array([d >= "2024-03-04" for d in ds])}
grid = np.arange(0, .96, .025)


def rets(nm):
    r = {"ليلة القوّة": np.where(night, (W[:, 2] - C[:, 2] - 2.29) / (C[:, 2] + 2.29), 0), "بعد ثلاثة هبوط": np.where(three, (W[:, 2] - C[:, 2] - 2.29) / (C[:, 2] + 2.29), 0)}
    for sym in ("QQQ", "SPY"):
        c, p = DAY[sym, nm]
        r["العقدان " + sym] = np.nan_to_num(p / c)
    return r


for nm in ("خوف", "يوم"):
    R = rets(nm)
    print(f"══ ثمنُ العقدين نهاراً بمؤشّر {'الخوف' if nm == 'خوف' else 'اليوم الواحد'}، أغلى بـ{100 * DEAR - 100:.0f}٪")
    for e, m in era.items():
        if nm == "يوم" and e != "منذ 3/2024":
            continue
        o = []
        for k, r in R.items():
            v = r[m]
            v = v[v != 0]
            if len(v) < 15:
                continue
            g = [np.log1p(np.maximum(x * v, -.999)).sum() / m.sum() * 252 / 52 for x in grid]
            j = int(np.argmax(g))
            o.append(f"{k}: {len(v) / m.sum() * 252:.0f} في السنة، نجح {100 * (v > 0).mean():.0f}٪، {100 * v.mean():+.0f}٪، الجودة {v.mean() / v.std() * (len(v) / m.sum() * 252) ** .5:.2f}، أعلاه {100 * (np.exp(g[j]) - 1):.1f}٪ بحصّة {grid[j]:.2f}")
        print(e + "\n   " + "\n   ".join(o))

SH = {"القوّة": .35, "ثلاثة": .2, "نهار": .12}


def walk(B0, a, N, nm, use, sh=SH):
    """محفظةٌ واحدة: نهاراً العقدان (‏QQQ أوّلاً) متى اتّسعت لهما الحصّة، ثمّ ليلاً أوسعُ أمرٍ تتّسع له."""
    v, o = B0, []
    for j in range(a, a + N):
        if use:
            free = v
            for sym in ("QQQ", "SPY"):
                c, p = DAY[sym, nm][0][j], DAY[sym, nm][1][j]
                if np.isfinite(c):
                    q = min(int(sh["نهار"] * v / (c + 4.6) + .5), int(free / (c + 4.6)), 6)
                    if q > 0 and q * (c + 4.6) <= .3 * v:
                        free -= q * c
                        o_ = q * p + (q - 1) * 4 * 2.29 * .5                   # العمولةُ للأمر: لا تتكرّر كلّها مع العدد
                        v += o_
        k = sh["القوّة"] if night[j] else sh["ثلاثة"] if three[j] else 0
        if k:
            for w in (3, 2, 1):
                one = C[j, w - 1] + 2.29
                if not np.isfinite(one):
                    continue
                q = min(int(k * v / one + .5), int(.98 * v / one), 30)
                if q:
                    v += q * (W[j, w - 1] - C[j, w - 1]) - 2.29
                    break
        v = max(v, 0)
        o.append(v)
    return np.array(o)


for nm, lo in (("خوف", 2017), ("خوف", 2022), ("يوم", 2024)):
    A = np.where((yr >= lo) if lo != 2024 else era["منذ 3/2024"])[0]
    print(f"══ من كلّ يومٍ خامسٍ منذ {lo}، {'بمؤشّر الخوف' if nm == 'خوف' else 'بمؤشّر اليوم الواحد'}")
    for B0 in (250, 1000, 2500, 5000, 10000):
        o = []
        for use in (False, True):
            X = np.array([walk(B0, a, 63, nm, use) for a in A[A < n - 64][::5]])
            e = X[:, -1] / B0
            dd = (1 - (X / np.maximum.accumulate(np.c_[np.full(len(X), B0), X], 1)[:, 1:])).max(1)
            wk = e ** (1 / 12.6) - 1
            o.append(f"{'ومعها النهار' if use else 'الليلُ وحده'}: وسيطُ الأسبوع {100 * np.median(wk):+.1f}٪، رابحٌ بعد 3 أشهر {100 * (e > 1).mean():.0f}٪، وسيطُ أعمق هبوط {100 * np.median(dd):.0f}٪، تضاعف {100 * (e >= 2).mean():.0f}٪")
        print(f"  {B0}$ — " + " · ".join(o))

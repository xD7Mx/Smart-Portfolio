"""تدقيقُ سجلّ الاختبار (طلبٌ وصل من المالك 2026-12-24): لكلّ طريقةٍ عددُ صفقاتها وربحُها وخسارتُها بالدولار ونسبةُ الربح إلى الخسارة وأكبرُ تراجعٍ
والكلفةُ وكلُّ سنةٍ وحدها ونصيبُ أفضل خمس صفقات — وكم سنتاً يزيد السعرُ قبل أن يذهب الربح. أمرٌ واحدٌ في كلّ مرّة؛ ثمّ محفظةُ 250$ بقاعدة الخادم.

    python3 trade_audit.py [سنتاتٌ لكلّ نقطةٍ فوق المحسوب، 0]
"""
import contextlib
import io
import math
import sys

OVER = float(sys.argv[1]) if len(sys.argv) > 1 else 0.0                       # سنتاتٌ لكلّ نقطةٍ فوق المحسوب (ما زاده التنفيذُ الفعليّ)
sys.argv = ["x"]
import numpy as np                              # noqa: E402

with contextlib.redirect_stdout(io.StringIO()):
    import both_paths as BP
    sys.argv = ["x", "300", "250"]
    import streak_down as T
    import steady as S
    sys.argv = ["x"]
    import flow_spread as FS
import flow_agree as F                          # noqa: E402

yr, n = S.yr, S.n
rng = np.random.default_rng(7)


def tell(nm, y, cost, pl, fee, per=None, yrs=None):
    w, lo = pl[pl > 0], pl[pl <= 0]
    e = np.cumsum(pl)
    dd = (np.maximum.accumulate(np.r_[0, e]) - np.r_[0, e]).max()
    run = best = 0
    for v in pl:
        run = run + 1 if v <= 0 else 0
        best = max(best, run)
    bs = np.sort(rng.choice(pl, (4000, len(pl))).mean(1))
    top = np.sort(pl)[::-1][:5].sum()
    print(f"══ {nm}\n  {len(pl)} صفقة ({len(pl) / (yrs or len(set(y))):.0f} في السنة) · كلفةُ الأمر {np.median(cost):.0f}$ · نجح {100 * (pl > 0).mean():.0f}٪ · متوسّطُ الرابحة {w.mean():+.1f}$ والخاسرة {lo.mean():+.1f}$ · الربحُ إلى الخسارة {w.sum() / -lo.sum():.2f}")
    print(f"  الصفقةُ {pl.mean():+.2f}$ (‏95٪: {bs[100]:+.2f} إلى {bs[-101]:+.2f}، ‏t {pl.mean() / pl.std() * len(pl) ** .5:.1f}) · أكبرُ تراجع {dd:.0f}$ = {dd / np.median(cost):.1f} أمر · أطولُ خسائرَ متتالية {best} · أفضلُ خمسٍ {100 * top / pl.sum():.0f}٪ من الربح · العمولةُ والفارقُ {fee:.1f}$"
          + (f" · يذهب الربحُ متى زاد السعرُ {pl.mean() / per:.1f} سنتاً لكلّ نقطة" if per else ""))
    print("  بالسنة: " + " ".join(f"{int(a) % 100:02d}:{pl[y == a].sum():+.0f}" for a in np.unique(y)))


C, W = S.tab(.5, .4)
for lo in (1990, 2013):
    for w in (1, 3):
        i = np.where((yr >= lo) & S.sig & ~S.P.far & np.isfinite(C[:, w]))[0]
        c = C[i, w] + 2.29 + OVER * w
        tell(f"ليلةُ القوّة بعقدَي XSP، عرض {w}، منذ {lo}", yr[i], c, W[i, w] - c, 2.29 + (.8 if w == 1 else 1.2), w)
c, v = T.pair(-.5, 1)
i = np.where((yr >= 2013) & T.night & np.isfinite(c))[0]
c = c + OVER
tell("بعد ثلاثة هبوط (‏H151)، عرض 1، منذ 2013", yr[i], c[i] + 2.29, v[i] - c[i] - 2.29, 3.1, 1)

ds, A, sg = FS.sigma("SPY")
tot, Z = -F.D * F.agree(A).sum(2), []
for d in range(60, len(ds)):
    k = next((k for k in range(5, 54) if tot[d, k] <= -7), None)
    if k is None or np.isnan(sg[d, k]):
        continue
    L, s = 735.0, sg[d, k]
    g, K = L / A[d, k, 3], float(round(L * (1 - F.FAR)))
    p = F.put(L, K, s) + .015
    hit = any(F.put(g * A[d, j, 2], K, s * math.sqrt((77.5 - j) / (77.5 - k))) >= 4 * p for j in range(k + 1, 75))
    x = 4 * p if hit else max(F.put(g * A[d, 74, 3], K, s * math.sqrt(3.5 / (77.5 - k))) - .015, 0)
    Z.append((ds[d].year, 100 * p + 2.29, 100 * x - (2.29 if x else 0)))
Z = np.array(Z)
tell("بوتُ التدفّق المؤكَّد على SPY بعمولة 2.29$ للأمر (‏D1156)", Z[:, 0], Z[:, 1], Z[:, 2] - Z[:, 1], 4.58 + 3, 1, len(ds) / 252)

print(f"══ فوق المحسوب {OVER:g} سنت لكلّ نقطة · محفظةُ 250$ بقاعدة صقر المعتمدة (ليلةُ القوّة والارتداد)، من أوّل كلّ عهدٍ إلى آخره")
BP.G.C = BP.G.C + OVER * np.arange(BP.G.C.shape[1])
for lo, hi in ((2002, 2013), (2013, 2020), (2020, 2027)):
    I = np.where((yr >= lo) & (yr < hi))[0]
    I = I[I < n - 1]
    e, act, tr, sp, _ = BP.walk(I[0], len(I), 0, BP.B, 1)
    e, tr, sp = np.r_[250., e], np.array(tr), np.array(sp)
    dd = 1 - e / np.maximum.accumulate(e)
    ye = " ".join(f"{y % 100:02d}:{100 * (e[1:][yr[I] == y][-1] / e[:-1][yr[I] == y][0] - 1):+.0f}٪" for y in range(lo, hi))
    print(f"  {lo}–{hi - 1}: 250$ ⇐ {e[-1]:,.0f}$ · أكبرُ تراجع {100 * dd.max():.0f}٪ · أدنى رصيد {e.min():.0f}$ · القوّة {len(sp)} أمراً نجح {100 * (sp > 0).mean():.0f}٪ · الارتداد {len(tr)} صفقة نجح {100 * (tr > 0).mean():.0f}٪ متوسّط {100 * tr.mean():+.1f}٪ وأسوؤها {100 * tr.min():+.0f}٪\n    {ye}")

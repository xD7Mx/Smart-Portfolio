"""‏D1158 — مادّةُ المراجعة المستقلّة قبل المال الحقيقيّ (المالك 2026-12-24: «مراجعة مستقلة لمخاطر التراجع وحجم العقد بالنسبة إلى رأس المال البالغ 250 دولاراً»).

    python3 exam_review.py [انحرافاتُ الامتحان بالسنت مفصولةٌ بفاصلة، 0] [العمولة 2.29] [المبلغ 250]

ما يفعله الحسابُ الأساسيُّ حرفيّاً: أمرٌ واحدٌ بعرض نقطةٍ كلَّ ليلة قوّة (‏saqr_spread.careful) — على لياليه منذ 2013، من كلّ خامس جلسةٍ بداية.
وثمنُ كلّ ليلةٍ = محسوبُ التطبيق + انحرافٌ يُسحب عشوائيّاً من انحرافات الامتحان المقيسة كلِّها، لا متوسّطُها. ويقف الشراءُ متى لم يكفِ المالُ أمراً.
"""
import contextlib
import io
import sys

DEV = [float(x) for x in sys.argv[1].split(",")] if len(sys.argv) > 1 else [0.0]
FEE = float(sys.argv[2]) if len(sys.argv) > 2 else 2.29
B0 = float(sys.argv[3]) if len(sys.argv) > 3 else 250.0
sys.argv = ["x"]
import numpy as np                              # noqa: E402

with contextlib.redirect_stdout(io.StringIO()):
    import steady as S

APP = 0.7                                       # محسوبُ التطبيق (سنتٌ فوق العادل ثمّ السنتُ الأعلى) فوق محسوب الجدول (0.8 سنت) في المتوسّط
rng = np.random.default_rng(11)
C, W = S.tab(.5, .4)
yr, n = S.yr, S.n
I = np.where(~np.isnan(C[:, 1]) & (yr >= 2013))[0]
cost, due = C[I, 1] + APP, W[I, 1]
print(f"{len(I)} ليلة منذ 2013 · ثمنُ الأمر الوسيط {np.median(cost):.0f}$ = {100 * np.median(cost) / B0:.0f}٪ من {B0:.0f}$ · والخسارةُ القصوى للأمر ثمنُه كلُّه وعمولتُه · الانحرافُ {DEV}")
R = 200
D = rng.choice(DEV, (R, len(I)))
pl = due - cost - D - FEE
m = pl.mean(1)
bs = np.array([rng.choice(pl[r % R], len(I)).mean() for r in range(3000)])
print(f"الأمرُ الواحد: ربح {100 * (pl > 0).mean():.0f}٪ · متوسّطُه {m.mean():+.2f}$ (‏95٪: {np.percentile(bs, 2.5):+.2f} إلى {np.percentile(bs, 97.5):+.2f}) · احتمالُ أن يكون بلا ربح {100 * (bs <= 0).mean():.1f}٪")
for a, b in ((2013, 2017), (2017, 2020), (2020, 2023), (2023, 2027)):
    z = pl[:, (yr[I] >= a) & (yr[I] < b)]
    print(f"  {a}–{b - 1}: {z.shape[1]} ليلة · {100 * (z > 0).mean():.0f}٪ · {z.mean():+.2f}$")
at = np.searchsorted(I, np.arange(n))
starts = np.arange(np.where(yr >= 2013)[0][0], n - 252, 5)
for nm, span in (("شهر", 21), ("ثلاثة أشهر", 63), ("سنة", 252)):
    end, low, dd, stop, run = [], [], [], [], []
    for s in starts:
        r = rng.integers(R)
        x = cash = B0
        top, worst, lo, halt, k, best = B0, 0.0, B0, False, 0, 0
        for j in range(at[s], at[min(s + span, n - 1)]):
            if cash < cost[j] + D[r, j] + FEE:
                halt = True
                break
            cash += pl[r, j]
            k = k + 1 if pl[r, j] <= 0 else 0
            best, top, lo = max(best, k), max(top, cash), min(lo, cash)
            worst = max(worst, 1 - cash / top)
        end.append(cash); low.append(lo); dd.append(worst); stop.append(halt); run.append(best)
    e, d_ = np.array(end), 100 * np.array(dd)
    print(f"{nm}: الوسيط {np.median(e):.0f}$ · أسوأُ عُشر {np.percentile(e, 10):.0f}$ · انتهت خاسرةً {100 * (e < B0).mean():.0f}٪ · أكبرُ تراجع: الوسيط {np.median(d_):.0f}٪ وأسوأُ عُشر {np.percentile(d_, 90):.0f}٪"
          f" · توقّف لأنّ المالَ لا يكفي أمراً {100 * np.mean(stop):.0f}٪ · أطولُ خسائرَ متتالية {max(run)}")

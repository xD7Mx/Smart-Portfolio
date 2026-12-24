"""شكلُ صفقات المنافس: السوقُ نزل عن قاعٍ ثمّ ارتدّ نصفَ نقطةٍ فأكثر — أيُكمل الصعودَ إلى الإغلاق؟ (‏H177، شموعُ الخمس دقائق)

أوّلُ شمعةٍ يتحقّق فيها الشرطُ بين 10:00 و15:00، والشراءُ بافتتاح التالية، والقياسُ إلى 15:55. ويُقاس كذلك كولٌ لثمانية أيّامٍ خارجَ السعر على صندوقٍ يتحرّك ضعفَ المؤشّر (كسهمٍ نشط)، بفرق 2٪ في كلّ جهةٍ وعمولة 4.58$ على 230$.
    BARS=<مجلّد الشموع> python quick_turn.py
"""
import os

import numpy as np

import both_old as O


def main():
    V = O.vix()
    keys = sorted(V)
    for name in ("SPY-old", "QQQ-old", "SPY", "QQQ"):
        if not os.path.exists(os.path.join(O.BARS, name + ".csv.gz")):
            continue
        ds, A = O.load(name)
        n, C, Op = len(ds), A[:, :, 3], A[:, :, 0]
        pv, j = np.full(n, np.nan), 0
        for i, d in enumerate(ds):
            while j < len(keys) and keys[j] < d:
                j += 1
            pv[i] = V[keys[j - 1]] if j else np.nan
        lo, hi, op, pc = np.minimum.accumulate(A[:, :, 2], 1), np.maximum.accumulate(A[:, :, 1], 1), Op[:, :1], np.r_[np.nan, C[:-1, 77]][:, None]
        up, dn, tot = C / lo - 1, C / hi - 1, O.F.agree(A).sum(2)
        yr = np.array([d.year for d in ds])
        ma = np.array([np.nan if i < 200 else C[i - 1, 77] / C[i - 200:i, 77].mean() - 1 for i in range(n)])[:, None]
        S = {"كلُّ يومٍ 10:30": np.ones_like(C, bool), "ارتدّ 0.5٪": up >= .005, "ارتدّ 1٪": up >= .01, "نزل 0.5٪ عن أمس ثمّ ارتدّ 0.5٪": (lo / pc <= .995) & (up >= .005), "نزل 1٪ عن أمس ثمّ ارتدّ 0.5٪": (lo / pc <= .99) & (up >= .005),
             "نزل 0.5٪ ثمّ عاد فوق أمس": (lo / pc <= .995) & (C > pc), "نزل 0.5٪ ثمّ عاد فوق الافتتاح والقراءاتُ السبع صاعدة": (lo / pc <= .995) & (C > op) & (tot >= 7), "ارتدّ 0.5٪ وفوق متوسّط 200": (up >= .005) & (ma > 0),
             "عكسُه للبوت: هبط 0.5٪ من قمّته": dn <= -.005, "عكسُه: صعد 0.5٪ عن أمس ثمّ هبط 0.5٪": (hi / pc >= 1.005) & (dn <= -.005)}
        print(f"══ {name} · {ds[200]} ← {ds[-1]}")
        for nm, m in S.items():
            m = m.copy()
            m[:, :11 if "10:30" in nm else 5] = m[:, 66:] = False
            m[:200] = False
            i = np.where(m.any(1))[0]
            k = m[i].argmax(1)
            sg = -1 if "عكسُه" in nm else 1
            r = sg * (C[i, 76] / Op[i, k + 1] - 1)
            w = np.array([(sg * (C[a, b + 1:77] / Op[a, b + 1] - 1)).max() for a, b in zip(i, k)])
            s = pv[i] / 100 * 2.0                                              # تقلّبُ السهم النشط
            T, L, K = 8 / 252, 100.0, 104.0 if sg > 0 else 96.0

            def val(x, t):
                q = np.maximum(s * np.sqrt(t), 1e-4)
                return O.opt(L * (1 + 2 * x), K, q, sg > 0)
            left = (77 - k - 1) / 78 / 252
            c = val(np.zeros(len(i)), np.full(len(i), T)) * 1.02
            e = val(sg * r, T - left) * .98 / c - 1
            t3 = val(sg * w, T - left / 2) * .98 / c - 1
            q = np.where(t3 >= .3, .3, e) - 4.58 / 230
            f = lambda x: f"{100 * x.mean():+.1f}٪ (t {x.mean() / x.std() * len(x) ** .5:+.1f})"
            h = yr[i] < np.median(yr[i])
            print(f"  {nm}: {len(i)} يوماً · المؤشّرُ إلى الإغلاق {100 * r.mean():+.3f}٪ (t {r.mean() / r.std() * len(r) ** .5:+.1f}) صاب {100 * (r > 0).mean():.0f}٪ · النصفان {100 * r[h].mean():+.3f} و{100 * r[~h].mean():+.3f} · العقدُ بهدف 30٪: نجح {100 * (q > 0).mean():.0f}٪ {f(q)} · بلا هدف {f(e - 4.58 / 230)}")


if __name__ == "__main__":
    main()

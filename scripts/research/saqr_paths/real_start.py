"""‏H199 — من 250$ بليلة القوّة وحدَها وبأسعار SPY الحقيقيّة: زوجٌ واحدٌ ضيّق كما يعمل صقرُ الآن، أم زوجٌ أعرضُ أبعدُ حدّاً؟

    python real_start.py <مجلّد المصفوفات> [المبلغ 250]

كلُّ جلسةٍ بداية، بالتقويم الحقيقيّ (منذ 11/2022 لكلّ يومٍ عقدٌ لغده؛ وقبله ثلاثُ ليالٍ في الأسبوع). والعمولةُ 2.4$ لكلّ زوج."""
import sys

OUT, B0 = sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 250.0
sys.argv = ["x", OUT]
import numpy as np  # noqa: E402

import real_ladder as L  # noqa: E402
import real_shapes as R  # noqa: E402

TAB = {z: L.legs(z) for z in (-.25, -.5, -.75, -1.0)}


def one(z, f, wide, start, H):
    c, w = TAB[z]
    b, p = B0, [B0]
    for i in range(start, start + H):
        if L.night[i]:
            for k in wide:
                if not np.isfinite(c[k][i]) or not np.isfinite(w[k][i]):
                    continue
                q = min(int(f * b / (c[k][i] + 2.4) + 1e-9), 6)
                if not q and k == min(wide) and .98 * b >= c[k][i] + 2.4:
                    q = 1
                if q:
                    b += q * (w[k][i] - c[k][i] - 2.4)
                    break
        p.append(b)
    return p


RULES = [("صقرُ الآن: حدُّ ‎−0.5، خُمسُ المال وزوجٌ على الأقلّ", -.5, .2, (3, 2, 1)), ("حدُّ ‎−0.5 وثلثُ المال", -.5, .35, (3, 2, 1)),
         ("حدُّ ‎−0.5 وثلاثةُ أرباع المال", -.5, .75, (3, 2, 1)), ("حدُّ ‎−0.75 وثلاثةُ أرباع", -.75, .75, (3, 2, 1)), ("حدُّ ‎−0.75 ونصفُ المال", -.75, .5, (3, 2, 1)),
         ("حدُّ ‎−1 وثلاثةُ أرباع", -1.0, .75, (3, 2, 1)), ("حدُّ ‎−0.25 وثلاثةُ أرباع", -.25, .75, (3, 2, 1))]
for lab, lo, hi in (("2016 ⇐ 10/2022", 16800, R.CUT), ("11/2022 ⇐ 12/2025", R.CUT, 99999)):
    S = np.where((R.DD >= lo) & (R.DD < hi) & (np.arange(R.n) < np.where(np.isfinite(L.sg))[0][-1] - 64))[0]
    print(f"══ {lab} · {len(S)} بداية من {B0:.0f}$")
    for nm, z, f, wide in RULES:
        P = np.array([one(z, f, wide, s, 63) for s in S])
        d = np.diff(P, axis=1)
        t = d[d != 0]
        o = [f"نجح {100 * (t > 0).mean():.0f}٪ من الليالي"]
        for h, w in ((5, "أسبوع"), (21, "شهر"), (63, "ثلاثة أشهر")):
            e = P[:, h]
            o.append(f"{w}: الوسيط {np.median(e):.0f}$ (المتوسّط {e.mean():.0f}$)، رابحٌ {100 * (e > B0 + .01).mean():.0f}٪ وخاسرٌ {100 * (e < B0 - .01).mean():.0f}٪")
        g = 100 * ((np.median(P[:, 63]) / B0) ** (5 / 63) - 1)
        o.append(f"بلغ ضعفَه في ثلاثة أشهر {100 * (P.max(1) >= 2 * B0).mean():.0f}٪ · ونزل دون نصفه {100 * (P.min(1) < .5 * B0).mean():.0f}٪ · الأسبوعُ بالوسيط {g:+.1f}٪")
        print(f"  {nm}: " + " · ".join(o))

"""‏D1179 — كم يبلغ 250$ بعد أسبوعٍ واحد؟ (المالك 2026-12-25: «ما هو أقصى مبلغٍ نستطيع وضعه كهدف نهاية الأسبوع من محفظةٍ بـ250$»)

    PYTHONPATH=<duckdb> python week_aim.py <مجلّد المصفوفات>

القاعدةُ المعتمدةُ بحجم الخادم وحدّ أمره ومالِ الليلة محجوزاً (‏big_boot.life)، من كلّ جلسةٍ في التاريخ: مشترياتُ أربع ليالٍ تُحسم كلُّها قبل نهاية الجلسة الخامسة. والبداياتُ متداخلةٌ
فالأسابيعُ المستقلّةُ نحو خُمسها. المصدر: ‏Philipp D. Dubach، Historic Options Dataset، رخصة MIT (‏real_shapes.py build)."""
import numpy as np

import big_boot as O
import big_rule as B

R, L, N = B.R, B.L, B.L.night
AIMS = (265, 275, 281, 285, 300)
last = np.where(np.isfinite(L.sg))[0][-1] - 7
for lab, lo, hi in (("2016 ⇐ 10/2022", 16800, R.CUT), ("11/2022 ⇐ 12/2025", R.CUT, 99999)):
    S = np.where((R.DD >= lo) & (R.DD < hi) & (np.arange(R.n) < last))[0]
    A = [O.life(-.75, .85, range(s, s + 4)) for s in S]
    e, k = np.array([a[0][-1] for a in A]), np.array([len(a[1]) for a in A])
    for nm, u in (("كلُّ الأسابيع", k >= 0), ("أسبوعٌ فيه شراء", k > 0), ("وإشارتُه ليلتَه الأولى", N[S])):
        x = e[u]
        print(f"{lab} · {nm} {len(x)} ({100 * u.mean():.0f}٪): الوسيط {np.median(x):.0f}$ وأعلاه {x.max():.0f}$ · " + " · ".join(f"‏{g}$ في {100 * (x >= g).mean():.0f}٪" for g in AIMS)
              + f" · خسر {100 * (x < B.B0 - .01).mean():.0f}٪ ودون 150$ {100 * (x <= 150).mean():.0f}٪")

"""نوافذُ ثلاثة أشهر من 1,000$ (المالك 2026-12-17: «نستطيع الوصولَ إلى 100,000$ خلال ثلاثة أشهرٍ أو أقلّ لأنّ الربحَ في بعض الصفقات أكثرُ من
ألفٍ بالمئة»): كلُّ 63 يومَ تداولٍ تبدأ كلَّ شهرٍ من 2006 إلى 2026، بالمنظومة كما تعمل (‏DAYB · 3٪) وبهدف ×4 المعتمد و×11 (+1,000٪).
    IVM=1.45 python3 scripts/research/saqr_paths/windows.py
"""
import os
import sys

import numpy as np

os.environ.setdefault("DAYB", "1"); os.environ.setdefault("FRAC", "0.03")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import system as S           # noqa: E402

for tgt in (4.0, 11.0):
    S.TGT = tgt
    ends, best_trade = [], 0.0
    for i in range(260, len(S.days) - 63, 21):
        pts, _ = S.simulate(S.days[i], S.days[i + 62])
        if pts:
            ends.append(pts[-1][1])
    a = np.array(ends)
    print(f"×{tgt:g}: نوافذ {len(a)} · وسيطُ النهاية {np.median(a):,.0f}$ · أفضلُ 10٪ ≥ {np.percentile(a, 90):,.0f}$ · الأفضل {a.max():,.0f}$"
          f" · بلغت 10,000$: {int((a >= 10000).sum())} · بلغت 100,000$: {int((a >= 100000).sum())} · خاسرة {np.mean(a < 1000) * 100:.0f}%")

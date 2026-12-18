"""عتابُ المالك 2026-12-18: «لماذا اختار اليومَ عقدَ بيعٍ والسوقُ صاعد؟» — اشترى التدفّقُ SPY 717P عند 10:10 والسوقُ «هابطٌ» بالمتوسّطين، ثمّ صعد
SPY ‏+1.35٪ وانقلب الاتّجاهُ «متذبذباً»؛ وهي ثالثُ صفقة بيعٍ خاسرةٍ في ثلاثة أيّامٍ صعد فيها SPY من 696 إلى 726. المتوسّطان يتأخّران عند
الانعطاف — فهل يُعرف الانعطافُ من حركة الأيّام الأخيرة؟

  ١ مسارُ التدفّق (بيعٌ والسوقُ هابط) مقسوماً بحركة SPY في اليومين الأخيرين (إغلاقُ الأمس إلى إغلاق ما قبله بيومين): صاعدٌ ≥ 1٪ · ≥ 2٪ · غيرُه
  ٢ عقدُ شراءٍ لأجل اليوم في السوق «الهابط» بعد ارتدادٍ (اليومان الأخيران ≥ +2٪) — هل هو مسارُ الصعود المطلوب؟
‏SPY · QQQ · IWM، بنموذج ‏system.py (بلاك-شولز · ‏IVM · فارقٌ 3٪ · ×4 وإلا الإغلاق)، في النصفين.

    IVM=1.45 python3 scripts/research/saqr_paths/rebound.py
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import system as S           # noqa: E402

rows = []
for d in S.days[260:]:
    dp = S.prev.get(d)
    if not dp or S.reg.get(dp) != "down":
        continue
    i = S.days.index(dp)
    if i < 2:
        continue
    d2 = S.days[i - 2]
    mv2 = S.B["SPY"][dp]["close"] / S.B["SPY"][d2]["close"] - 1
    gap = S.B["SPY"][d]["open"] / S.B["SPY"][dp]["close"] - 1
    for sym in ("SPY", "QQQ", "IWM"):
        for call in (False, True):
            o = S.option(sym, d, call, 1.0)
            if o:
                rows.append((d, sym, call, mv2, gap, o[1]))
mid = sorted({r[0] for r in rows})[len({r[0] for r in rows}) // 2]


def st(name, xs):
    if len(xs) < 20:
        print(f"  {name:52s} n={len(xs)}"); return
    v = np.array([x[5] for x in xs]); h1 = np.array([x[5] for x in xs if x[0] < mid]); h2 = np.array([x[5] for x in xs if x[0] >= mid])
    print(f"  {name:52s} n={len(v):5d} · {v.mean() * 100:+6.1f}% · فوز {(v > 0).mean() * 100:3.0f}% · النصفان {h1.mean() * 100:+6.1f}% / {h2.mean() * 100:+6.1f}%")


print(f"══ السوقُ هابطٌ بالمتوسّطين · ‏IVM={S.IVM}")
P = [r for r in rows if not r[2] and r[4] < 0.005]          # التدفّقُ كما يعمل (بلا يوم الفجوة الصاعدة)
st("١ التدفّق (بيع) كما يعمل", P)
st("   بعد يومين صاعدين ≥ +2٪", [r for r in P if r[3] >= 0.02])
st("   بعد يومين صاعدين +1…+2٪", [r for r in P if 0.01 <= r[3] < 0.02])
st("   غيرُ ذلك", [r for r in P if r[3] < 0.01])
st("   التدفّقُ بلا ما بعد ≥ +2٪", [r for r in P if r[3] < 0.02])
st("   التدفّقُ بلا ما بعد ≥ +1٪", [r for r in P if r[3] < 0.01])
C = [r for r in rows if r[2]]
st("٢ شراء · بعد يومين صاعدين ≥ +2٪ (والسوقُ هابط)", [r for r in C if r[3] >= 0.02])
st("   شراء · بعد يومين صاعدين ≥ +1٪", [r for r in C if r[3] >= 0.01])
st("   شراء · كلُّ أيّام السوق الهابط", C)

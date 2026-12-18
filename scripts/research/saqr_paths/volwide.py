"""زخمُ الحجم على كونٍ أوسع (لفرصةٍ كلَّ يوم دون التضحية بالجودة — المالك 2026-12-18): القاعدةُ نفسُها (‏H015: حجمٌ > 150٪ من متوسّطه
في يومٍ صاعد، والسوقُ صاعدٌ أو الخوفُ دون 16، عقدُ شراءٍ 6٪ فوق السعر لـ14 يوماً، ‏+50٪/−50٪ أو قبل الانتهاء بيومين) على:
  الكونِ المعتمد (37 سهماً) · وكبرى الأسهم الأمريكيّة الأخرى (81 سهماً لم تدخل القياس) — كلٌّ في نصفيه، وبحدّ 250$ بمستوى اليوم
  وشرطُ السوق موسَّعاً للأيّام المتذبذبة: الخوفُ دون 20
ومعه: كم يوماً صار فيه ترشيح.

    python3 scripts/research/saqr_paths/volwide.py
"""
import os
import sys
from collections import defaultdict

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths2 as p                       # noqa: E402
from sizing_vol import VOL_UNIV, trade   # noqa: E402

WIDE = ("ABBV ABT ACN AIG AMGN AXP BAC BK BKNG BLK BMY C CAT CHTR CL CMCSA COP CSCO CVS CVX DE DHR DUK EMR F FDX GD GE GILD GM GS HD HON IBM "
        "INTU ISRG JNJ KO LIN LLY LMT LOW MA MCD MDT MET MMM MO MRK MS NEE NKE PEP PFE PG PM QCOM RTX SBUX SCHW SO SPG T TGT TMO TXN UNH UNP UPS "
        "USB V VZ WFC AMAT LRCX KLAC PANW CRWD NOW ADP MDLZ").split()
mk = p.market()
D0 = "2006-01-01"
spy = p.load_sym("SPY", mk)
days = [d for d in spy["d"] if d >= D0]
mid = days[len(days) // 2]
R = defaultdict(list)
cover = defaultdict(set)
for grp, univ in (("core", VOL_UNIV), ("wide", WIDE)):
    for sym in univ:
        try:
            s = p.load_sym(sym, mk)
        except Exception:
            continue
        if len(s["c"]) < 300:
            continue
        c, v, now = s["c"], s["v"], s["c"][-1]
        for i in range(260, len(c)):
            d = s["d"][i]
            if d < D0 or not np.isfinite(s["iv"][i]):
                continue
            va = np.mean(v[i - 20:i])
            if not (v[i] > 1.5 * va and c[i] > c[i - 1] and c[i] * v[i] > 3e6):
                continue
            mreg, vx = s["mreg"][i], s["vix"][i]
            rule = "base" if (mreg == "up" or vx < 16) else ("mixed20" if (mreg == "mixed" and vx < 20) else None)
            if not rule:
                continue
            t = trade(s, i, 1.06, 14, True, 0.5, 0.5, 2)
            if not t or t[0] * 100 * now / c[i] > 250:
                continue
            R[(grp, rule)].append((d, t[2] - 1))
            cover[(grp, rule)].add(d)


def st(name, xs):
    if not xs:
        print(f"  {name:46s} —"); return
    v = np.array([x[1] for x in xs]); h1 = np.array([x[1] for x in xs if x[0] < mid]); h2 = np.array([x[1] for x in xs if x[0] >= mid])
    print(f"  {name:46s} n={len(v):6d} · أيّام {len({x[0] for x in xs}):5d} · {v.mean() * 100:+6.1f}% · فوز {(v > 0).mean() * 100:3.0f}%"
          f" · النصفان {h1.mean() * 100:+6.1f}% / {h2.mean() * 100:+6.1f}%")


print(f"══ زخمُ الحجم بحدّ 250$ · {len(days)} يومَ تداول")
st("الكونُ المعتمد (37) · الشرطُ المعتمد", R[("core", "base")])
st("الأسهمُ الأخرى (81) · الشرطُ المعتمد", R[("wide", "base")])
st("الكونُ المعتمد · متذبذبٌ والخوفُ دون 20", R[("core", "mixed20")])
st("الأسهمُ الأخرى · متذبذبٌ والخوفُ دون 20", R[("wide", "mixed20")])
b = cover[("core", "base")]
print(f"  أيّامٌ فيها ترشيح: المعتمد {len(b) / len(days) * 100:.0f}% · مع الأوسع {len(b | cover[('wide', 'base')]) / len(days) * 100:.0f}%"
      f" · ومع المتذبذب (‏<20) {len(b | cover[('wide', 'base')] | cover[('core', 'mixed20')] | cover[('wide', 'mixed20')]) / len(days) * 100:.0f}%")

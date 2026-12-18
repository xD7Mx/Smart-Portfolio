"""فرصةٌ جيّدةٌ كلَّ يوم تداول (المالك 2026-12-18: «لا أريد نظاماً يكتفي بإخباري بأنّ السوق هادئ — أريده يكتشف فرصةَ تداولٍ جيّدةً كلَّ
يوم، دون التضحية بجودة الاختيار»). على 2006–2026:
  ١ التغطية: كم يوماً فيه فرصةٌ من مسارٍ مقيسٍ بحدود محفظة 1,000$ (حدُّ اليوم 200$ · زخمُ الحجم 250$) — وبحسب اتّجاه السوق
  ٢ الجودة: عائدُ كلّ مسارٍ بهذه الحدود في النصفين — وقاعدةُ الاتّجاه بالصناديق الرخيصة وحدها (التي يتّسع لها 200$)
  ٣ الأيّامُ المتذبذبة (لا صاعدٌ ولا هابط): عقدُ شراءٍ لـ45 يوماً عند السعر على الصناديق والسوقُ فوق متوسّط 200 — وعقدُ بيعٍ تحته —
     مقابل الدخول نفسِه في كلّ الأيّام
الأسعارُ بمستوى اليوم (الكلفةُ مكبَّرةٌ بنسبة سعر الرمز اليوم إلى سعره يومَها)، وبلاك-شولز وتقلّبُ الأسهم كما في ‏paths2.

    python3 scripts/research/saqr_paths/coverage.py
"""
import os
import sys
from collections import defaultdict

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths2 as p                       # noqa: E402
from paths import bs                     # noqa: E402
from sizing_vol import TREND_ETF, VOL_UNIV, trade   # noqa: E402  (يحمّل البيانات ويطبع عدد الأيّام — مقبول)

mk = p.market()
vix, reg, a200, vsp = mk
D0 = "2006-01-01"
spy = p.load_sym("SPY", mk)
days = [d for d in spy["d"] if d >= D0]
mid = days[len(days) // 2]
gap = {}
for s in ("SPY", "QQQ", "IWM"):
    x = p.load_sym(s, mk)
    for i in range(1, len(x["d"])):
        gap.setdefault(x["d"][i], {})[s] = x["o"][i] / x["c"][i - 1] - 1
prevd = {spy["d"][i]: spy["d"][i - 1] for i in range(1, len(spy["d"]))}

opp = defaultdict(set)          # يوم ⇐ المساراتُ التي فيها فرصة
res = defaultdict(list)         # مسار ⇐ [(يوم, عائد)]
# التدفّق والفجوة: أيّامُها (والعقدُ المناسبُ متاحٌ بحدّ اليوم كما في ‏system.py)
for d in days:
    dp = prevd.get(d)
    g = gap.get(d, {})
    if dp and reg.get(dp) == "down" and g.get("SPY", 0) < 0.005:
        opp[d].add("fwd")
    if g and min(g.values()) <= -0.01:
        opp[d].add("gap")
# الاتّجاهُ والزخم: الترشيحاتُ بكلفتها بمستوى اليوم
last = {}
for sym in TREND_ETF + VOL_UNIV:
    try:
        s = p.load_sym(sym, mk)
    except Exception:
        continue
    if len(s["c"]) < 300:
        continue
    now = s["c"][-1]
    N = len(s["c"])
    ok = (np.arange(N) >= 252) & np.isfinite(s["iv"])
    for i in np.flatnonzero(ok):
        d = s["d"][i]
        if d < D0:
            continue
        if sym in TREND_ETF:
            if s["mreg"][i] != "up":
                continue
            if last.get(sym) and s["ord"][i] - last[sym] < 7:
                continue
            t = trade(s, i, 1.00, 45, True, None, None, 2)
            if not t:
                continue
            cost = t[0] * 100 * now / s["c"][i]
            res["trend_all"].append((d, t[2] - 1))
            if cost <= 200:
                res["trend_200"].append((d, t[2] - 1))
                opp[d].add("trend")
                last[sym] = s["ord"][i]
        else:
            c, v = s["c"], s["v"]
            if i < 21:
                continue
            va = np.mean(v[i - 20:i])
            if not (v[i] > 1.5 * va and c[i] > c[i - 1] and c[i] * v[i] > 3e6 and (s["mreg"][i] == "up" or s["vix"][i] < 16)):
                continue
            t = trade(s, i, 1.06, 14, True, 0.5, 0.5, 2)
            if not t:
                continue
            cost = t[0] * 100 * now / s["c"][i]
            res["vol_all"].append((d, t[2] - 1))
            if cost <= 250:
                res["vol_250"].append((d, t[2] - 1))
                opp[d].add("vol")


def st(name, xs):
    if not xs:
        print(f"  {name:44s} —"); return
    v = np.array([x[1] for x in xs]); h1 = np.array([x[1] for x in xs if x[0] < mid]); h2 = np.array([x[1] for x in xs if x[0] >= mid])
    print(f"  {name:44s} n={len(v):6d} · {v.mean() * 100:+6.1f}% · فوز {(v > 0).mean() * 100:3.0f}% · النصفان {h1.mean() * 100:+6.1f}% / {h2.mean() * 100:+6.1f}%")


print(f"\n══ ١ التغطية — {len(days)} يومَ تداول ({days[0]} ← {days[-1]})")
rg = {d: reg.get(prevd.get(d, ""), "") for d in days}
for r in ("down", "up", "mixed"):
    dd = [d for d in days if rg[d] == r]
    print(f"  السوقُ {({'down': 'هابط', 'up': 'صاعد', 'mixed': 'متذبذب'})[r]:6s}: {len(dd) / len(days) * 100:3.0f}% من الأيّام · فيها فرصة {np.mean([bool(opp[d]) for d in dd]) * 100:3.0f}%"
          + "".join(f" · {k} {np.mean([k in opp[d] for d in dd]) * 100:.0f}%" for k in ("fwd", "gap", "trend", "vol")))
print(f"  كلُّ الأيّام: فيها فرصةٌ من مسارٍ مقيس {np.mean([bool(opp[d]) for d in days]) * 100:.0f}%")

print("\n══ ٢ الجودة بحدود 1,000$")
st("الاتّجاه · كلُّ الصناديق", res["trend_all"])
st("الاتّجاه · الصناديقُ التي يتّسع لها 200$", res["trend_200"])
st("زخمُ الحجم · كلُّ الترشيحات", res["vol_all"])
st("زخمُ الحجم · ما يتّسع له 250$", res["vol_250"])

print("\n══ ٣ الأيّامُ المتذبذبة — عقودُ 45 يوماً عند السعر على الصناديق")
mx, base = defaultdict(list), defaultdict(list)
for sym in TREND_ETF:
    s = p.load_sym(sym, mk)
    N = len(s["c"])
    ok = (np.arange(N) >= 252) & np.isfinite(s["iv"])
    lastm = {}
    for i in np.flatnonzero(ok):
        d = s["d"][i]
        if d < D0 or (lastm.get(sym) and s["ord"][i] - lastm[sym] < 7):
            continue
        lastm[sym] = s["ord"][i]
        for call in (True, False):
            t = trade(s, i, 1.00, 45, call, None, None, 2)
            if not t:
                continue
            k = "call" if call else "put"
            base[k].append((d, t[2] - 1))
            if s["mreg"][i] == "mixed":
                mx[(k, bool(s["a200"][i]))].append((d, t[2] - 1))
st("شراءٌ · كلُّ الأيّام (العشوائيّ)", base["call"])
st("شراءٌ · متذبذبٌ وفوق متوسّط 200", mx[("call", True)])
st("شراءٌ · متذبذبٌ وتحت متوسّط 200", mx[("call", False)])
st("بيعٌ · كلُّ الأيّام (العشوائيّ)", base["put"])
st("بيعٌ · متذبذبٌ وتحت متوسّط 200", mx[("put", False)])
st("بيعٌ · متذبذبٌ وفوق متوسّط 200", mx[("put", True)])

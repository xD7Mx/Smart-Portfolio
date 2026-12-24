"""‏H143 · ‏D1148 — أتنجح ليلةُ القوّة قبل عطلةٍ طويلة (أربعةُ أيّامٍ فأكثر إلى الجلسة القادمة)؟

    python holiday.py          # أوامرُ ليالي القوّة بحسب بُعد الجلسة القادمة، ثمّ كسرُ الحدّ في كلّ الليالي منذ 1990 بلا أيّ سعر

السعرُ محسوب، وقبل 2023 لا يعرف العطلةَ (‏VIX1D مقدَّرٌ من VIX9D) — فالحكمُ على كسر الحدّ لا على الربح وحده."""
import contextlib
import datetime as dt
import io
import sys

sys.argv = ["x", "none"]
import numpy as np  # noqa: E402

with contextlib.redirect_stdout(io.StringIO()):
    import week_goal as G  # noqa: E402
D, n = G.D, G.n
day = [dt.date.fromisoformat(a) for a in D.d]
gap = np.array([(day[i + 1] - day[i]).days if i + 1 < n else 0 for i in range(n)])
u = D.v1 / 100 / np.sqrt(252)
z, new = D.x1 / u, D.yr >= 2013
I = np.where(G.sig & ~np.isnan(G.C[:, 1]))[0]
x = G.W[I, 1] - G.C[I, 1] - 2.29
kinds = (("غداً", gap == 1), ("بعد 3 أيّام", gap == 3), ("بعد 4 فأكثر", gap >= 4))
print("══ أوامرُ ليالي القوّة، عرضُ نقطةٍ بعمولة 2.29$")
for nm, m in kinds:
    q = m[I]
    f = lambda g: f"{100 * np.mean(x[g] > 0):.0f}٪ {x[g].mean():+.1f}$ ({g.sum()})"   # noqa: E731
    print(f"  {nm}: {f(q)} · قبل 2013 {f(q & ~new[I])} · منذ 2013 {f(q & new[I])}")
print("  يلزم نجاحٌ", round(float(np.mean(G.C[I, 1])) + 2.29, 1), "٪")
print("══ كلُّ الليالي: كُسر حدٌّ على ‏0.45 من الحركة المتوقَّعة تحت السعر")
ok, tot = ~np.isnan(z), {}
for nm, m in kinds:
    b = lambda g: f"{100 * np.mean(z[g] < -.45):.0f}٪ ({g.sum()})"   # noqa: E731
    tot[nm] = z[ok & m] < -.45
    print(f"  {nm}: {b(ok & m)} · قبل 2013 {b(ok & m & ~new)} · منذ 2013 {b(ok & m & new)}")
a, b = tot["بعد 4 فأكثر"], np.r_[tot["غداً"], tot["بعد 3 أيّام"]]
p = (a.sum() + b.sum()) / (len(a) + len(b))
print(f"  الفرقُ {100 * (a.mean() - b.mean()):+.1f} نقطة · z {(a.mean() - b.mean()) / (p * (1 - p) * (1 / len(a) + 1 / len(b))) ** .5:.1f}")

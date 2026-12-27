"""‏H252 — تدقيقُ ما ظهر في ‏H251: ليلةٌ تشتري فيها المؤسّساتُ (رتبةُ ‏DIX) وصانعُ السوق في وضعٍ يهدّئ الحركة (رتبةُ الجاما)، خارج ليالي الإشارة.

ثلاثةُ أسئلة: أيبقى عند الحدود المجاورة؟ أيبقى على صندوقٍ لم يُنظر إليه (‏IWM) وبعروضٍ أخرى؟ أيبقى في سنةٍ بلا أسعارٍ مسجَّلة عندنا (2026) بحركة المؤشّر نفسِها؟
الأسعارُ عرضٌ وطلبٌ مسجَّلان (‏Philipp D. Dubach، Historic Options Dataset، رخصة MIT)، والقراءتان من ‏squeezemetrics.com بيوم تأخير.
    python3 whale_maker_check.py <مجلّد المصفوفات>
"""
import contextlib
import csv
import io
import os
import sys

ETF = sys.argv[1]
sys.argv = ["x", ETF]
import numpy as np                              # noqa: E402
import pandas as pd                             # noqa: E402

with contextlib.redirect_stdout(io.StringIO()):
    import aim40 as M
G, D, n, yr = M.G, M.D, M.n, np.asarray(M.yr, float)
sig, c, u = np.asarray(G.sig, bool), np.asarray(D.c, float), np.asarray(G.u, float)
up = c > np.asarray(D.ma, float)
R = {r["date"]: r for r in csv.DictReader(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "DIX.csv"), encoding="utf-8"))}
col = lambda f: pd.Series([f(R[d]) if d in R else np.nan for d in D.d])                                                 # noqa: E731
rank = lambda s, w=252: s.rolling(w, min_periods=int(.8 * w)).rank(pct=True).shift().to_numpy()                          # noqa: E731
dx, gx = col(lambda r: float(r["dix"])), col(lambda r: float(r["gex"]) / float(r["price"]) ** 2)
dix, gex = rank(dx), rank(gx)
X = {s: np.load(f"{ETF}/{s}.npz")["X"] for s in ("SPY", "QQQ", "IWM")}


def ret(s, off, w=None):
    j = list(M.Z).index(off) * len(M.WD)
    if w is not None:
        return X[s][:, j + list(M.WD).index(w)] - 1
    return np.where(np.isfinite(X[s][:, j + 2]), X[s][:, j + 2], X[s][:, j + 1]) - 1


def line(r):
    r = r[np.isfinite(r)]
    return f"{len(r)} {100 * (r > 0).mean():.0f}٪ {100 * r.mean():+.1f}٪ t{r.mean() / r.std() * len(r) ** .5:+.1f}" if len(r) > 9 else f"{len(r)}"


base = (dix >= .6) & (gex >= .8) & ~sig
print("══ 1 · الحدودُ المجاورة (نجاحٌ وربحُ الصفقة، الحدّ −0.75 ثمّ −1) — صفٌّ لشراء المؤسّسات وعمودٌ للجاما .6 .7 .75 .8 .85 .9")
for s in ("SPY", "QQQ"):
    for off in (-.75, -1.0):
        r = ret(s, off)
        for a in (.0, .3, .5, .6, .7, .8):
            print(f"  {s} {off} شراءٌ ≥{a}: " + " · ".join(line(r[(dix >= a) & (gex >= b) & ~sig]) for b in (.6, .7, .75, .8, .85, .9)))
        print(f"  {s} {off} شراءٌ <0.5: " + " · ".join(line(r[(dix < .5) & (gex >= b) & ~sig]) for b in (.6, .7, .75, .8, .85, .9)))
print("══ 2 · صندوقٌ لم يُنظر إليه وعروضٌ أخرى، 2010–15 | 2016–10/22 | منذ 11/22")
for s in ("IWM", "SPY", "QQQ"):
    for off in (-.5, -.75, -1.0, -1.25, -1.5):
        print(f"  {s} الحدّ {off}: {M.cell(ret(s, off), base)}" + " · بعرض 1/2/5: " + " / ".join(line(ret(s, off, w)[base]) for w in (1, 2, 5)))
print("══ 3 · سنةً سنة (‏SPY وQQQ عند −1)")
for y in range(2012, 2027):
    m = base & (yr >= y) & (yr < y + 1)
    print(f"  {y}: ليالٍ {m.sum()} · SPY {line(ret('SPY', -1.0)[m])} · QQQ {line(ret('QQQ', -1.0)[m])}")
print("══ 4 · حركةُ المؤشّر نفسِه (كلُّ السنين حتى اليوم): كم ليلةً أغلق الغدُ فوق الحدّ")
nx = np.r_[c[1:] / c[:-1] - 1, np.nan]
k = np.nanmedian(u)
unit = u if k < .1 else u / 100
for nm, a, b in (("2012–2025", 2012, 2026), ("2026 وحدَها", 2026, 2027)):
    for t, m in (("الحالة", base), ("بقيّةُ الليالي خارج الإشارة", ~base & ~sig & np.isfinite(dix)), ("ليالي الإشارة", sig)):
        q = m & (yr >= a) & (yr < b) & np.isfinite(nx) & np.isfinite(unit)
        print(f"  {nm} · {t}: {q.sum()} ليلة · فوق −0.75: {100 * (nx[q] > -.75 * unit[q]).mean():.0f}٪ · فوق −1: {100 * (nx[q] > -unit[q]).mean():.0f}٪ · متوسّطُ الغد {100 * nx[q].mean():+.2f}٪")

"""‏H251 — الحيتانُ وصنّاعُ السوق معاً على عقدي المؤشّر لليلة: شراءُ المؤسّسات المخفيّ (‏DIX) مع تموضع صانع السوق (جاما)، ومع اتّساع شراء الحيتان بين الشركات من ملفّات ‏FINRA.

قراءةُ أمس وحدَها، فالملفّاتُ تُنشر مساءً (‏squeezemetrics.com و‏FINRA Reg SHO). والأسعارُ عرضٌ وطلبٌ مسجَّلان (‏Philipp D. Dubach، Historic Options Dataset، رخصة MIT).
والشاهدُ: الحالةُ نفسُها مزاحةً في الزمن مئتي مرّة، خارج ليالي الإشارة لأنّ المطلوب ليالٍ جديدة.
    python3 whale_maker.py <مجلّد المصفوفات> <ملفّ finra_get.py>
"""
import contextlib
import csv
import io
import os
import sys

ETF, FI = sys.argv[1:3]
sys.argv = ["x", ETF]
import numpy as np                              # noqa: E402
import pandas as pd                             # noqa: E402

with contextlib.redirect_stdout(io.StringIO()):
    import aim40 as M
G, D, n = M.G, M.D, M.n
sig, c, up = np.asarray(G.sig, bool), np.asarray(D.c, float), np.asarray(D.c, float) > np.asarray(D.ma, float)
R = {r["date"]: r for r in csv.DictReader(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "DIX.csv"), encoding="utf-8"))}
col = lambda f: pd.Series([f(R[d]) if d in R else np.nan for d in D.d])       # noqa: E731
f = pd.read_csv(FI, header=None, names=["d", "s", "sh", "tv"], dtype={"d": str}, keep_default_na=False)
f["x"] = f.sh / f.tv.clip(lower=1)
p = f.pivot_table(index="d", columns="s", values="x")
z = (p - p.shift().rolling(60, min_periods=40).mean()) / p.shift().rolling(60, min_periods=40).std()
z.index = [f"{d[:4]}-{d[4:6]}-{d[6:]}" for d in z.index]
co = [k for k in z if k not in ("SPY", "QQQ", "IWM", "DIA")]
at = lambda s: pd.Series([s.get(d, np.nan) for d in D.d])                     # noqa: E731
rank = lambda s: s.rolling(252, min_periods=200).rank(pct=True).shift().to_numpy()      # noqa: E731 — رتبةُ أمس بين سنته
dix, gex = rank(col(lambda r: float(r["dix"]))), rank(col(lambda r: float(r["gex"]) / float(r["price"]) ** 2))
neg = col(lambda r: float(r["gex"]) < 0).shift().fillna(0).to_numpy() > 0
wide, spy, qqq = rank(at((z[co] >= 1).mean(axis=1))), at(z["SPY"]).shift().to_numpy(), at(z["QQQ"]).shift().to_numpy()
ST = {"المؤسّساتُ تشتري والجاما منخفضة": (dix >= .8) & (gex <= .2), "تشتري والجاما سالبة": (dix >= .6) & neg, "تشتري والجاما مرتفعة": (dix >= .6) & (gex >= .8), "تشتري والجاما مرتفعةٌ فوق 200": (dix >= .5) & (gex >= .8) & up,
      "لا تشتري والجاما مرتفعة": (dix <= .4) & (gex >= .8), "لا تشتري والجاما في أعلى عُشر": (dix <= .5) & (gex >= .9), "تشتري فوق 200 والجاما فوق وسطها": (dix >= .7) & (gex >= .5) & up,
      "حيتانُ الشركات تشتري باتّساع": wide >= .9, "باتّساعٍ والجاما مرتفعة": (wide >= .6) & (gex >= .7), "باتّساعٍ فوق 200": (wide >= .8) & up, "حيتانٌ تشتري الصندوقين": (spy >= 1) & (qqq >= 1),
      "حيتانٌ تشتري الصندوقين فوق 200": (spy >= .5) & (qqq >= .5) & up, "تشتري الصندوقين والجاما مرتفعة": (spy >= 0) & (qqq >= 0) & (gex >= .7), "لا تشتري الصندوقين والجاما مرتفعة": (spy <= 0) & (qqq <= 0) & (gex >= .7)}
rng = np.random.default_rng(3)
for s in ("SPY", "QQQ"):
    X = np.load(f"{ETF}/{s}.npz")["X"]
    print(f"══ {s} · خارج ليالي الإشارة · الأعمدة 2010–15 | 2016–10/22 | منذ 11/22")
    for off in (-.5, -.75, -1.0):
        j = list(M.Z).index(off) * len(M.WD)
        r = np.where(np.isfinite(X[:, j + 2]), X[:, j + 2], X[:, j + 1]) - 1
        have = np.isfinite(r) & ~sig
        print(f"  الحدّ {off} · كلُّها: {M.cell(r, ~sig)}")
        for nm, m in ST.items():
            t = r[m & have]
            if len(t) < 20:
                print(f"     {nm}: {len(t)}")
                continue
            sh = [r[np.roll(m, rng.integers(60, n - 60)) & have] for _ in range(200)]
            sh = np.array([q.mean() if len(q) > 10 else np.nan for q in sh])
            print(f"     {nm}: {M.cell(r, m & ~sig)} · الكلُّ {100 * (t > 0).mean():.0f}٪ {100 * t.mean():+.1f}٪ t{t.mean() / t.std() * len(t) ** .5:+.1f} · يبلغه المُزاحُ في {100 * np.nanmean(sh >= t.mean()):.0f}٪")

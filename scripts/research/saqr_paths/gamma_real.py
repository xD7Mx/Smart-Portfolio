"""‏H245 — ليالي الجاما (‏H144) وليالي ما بعد ثلاثة إغلاقاتٍ هابطة (‏H151) بأسعارٍ حقيقيّة لأوّل مرّةٍ معاً: أتزيد الليالي الرابحةَ خارج ليالي الإشارة؟

الجاما: قراءةُ أمس المنشورة (‏squeezemetrics.com، ملفٌّ عامّ) بين آخر سنةٍ أو سنتين. والأسعارُ عرضٌ وطلبٌ مسجَّلان على SPY وQQQ 2011–2025
(‏Philipp D. Dubach، Historic Options Dataset، رخصة MIT). والشاهدُ: الحالةُ نفسُها مزاحةً في الزمن مئتي مرّة.
    python3 gamma_real.py <مجلّد المصفوفات>
"""
import contextlib
import csv
import io
import os
import sys

ETF = sys.argv[1]
sys.argv = ["x", ETF]
import numpy as np                              # noqa: E402

with contextlib.redirect_stdout(io.StringIO()):
    import aim40 as M
G, D, n, yr = M.G, M.D, M.n, M.yr
sig = np.asarray(G.sig, bool)
g = {r["date"]: float(r["gex"]) / float(r["price"]) ** 2 for r in csv.DictReader(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "DIX.csv"), encoding="utf-8"))}
v = np.array([g.get(d, np.nan) for d in D.d])


def rank(back, lag=1):
    o = np.full(n, np.nan)
    for i in range(back + lag, n):
        w = v[i - back - lag + 1:i + 1 - lag]
        w = w[np.isfinite(w)]
        if len(w) > .8 * back and np.isfinite(v[i - lag]):
            o[i] = (w < v[i - lag]).mean()
    return o


c = np.asarray(D.c, float)
dn = np.r_[False, c[1:] < c[:-1]]
three = np.array([i > 2 and dn[i] and dn[i - 1] and dn[i - 2] for i in range(n)]) & (c > np.asarray(D.ma, float))
r1, r2 = rank(252), rank(504)
ST = {"جاما أمس في أعلى عُشرٍ من سنة": r1 >= .9, "من سنتين": r2 >= .9, "أعلى خُمسٍ من سنة": r1 >= .8, "أعلى خُمسٍ من سنتين": r2 >= .8, "أعلى عُشرٍ والمؤشّرُ فوق متوسّط 200": (r2 >= .9) & (c > np.asarray(D.ma, float)), "ثلاثةُ إغلاقاتٍ هابطةٍ فوق 200": three}
rng = np.random.default_rng(1)
for s in ("SPY", "QQQ"):
    X = np.load(f"{ETF}/{s}.npz")["X"]
    print(f"══ {s} · خارج ليالي الإشارة · الأعمدة 2010–15 | 2016–10/22 | منذ 11/22")
    for off in (-.5, -.75, -1.0):
        z = list(M.Z).index(off) * len(M.WD)
        r = X[:, z + 2]
        r = np.where(np.isfinite(r), r, X[:, z + 1]) - 1
        have = np.isfinite(r) & ~sig
        for nm, m in ST.items():
            t = r[m & have]
            sh = []
            for _ in range(200):
                q = np.roll(m, rng.integers(60, n - 60)) & have
                sh.append(r[q].mean() if q.sum() > 10 else np.nan)
            print(f"  الحدّ {off} · {nm}: {M.cell(r, m & ~sig)} · الكلُّ {100 * t.mean():+.1f}٪ t{t.mean() / t.std() * len(t) ** .5:+.1f} · يبلغه المُزاحُ في {100 * np.nanmean(np.array(sh) >= t.mean()):.0f}٪")
        print(f"  الحدّ {off} · ليالي الإشارة للمقارنة: {M.cell(r, sig)}")

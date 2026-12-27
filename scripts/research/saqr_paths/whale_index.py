"""‏H247 — الحيتانُ وصنّاعُ السوق على المؤشّر: شراءُ المؤسّسات خارج المنصّات (‏DIX) وجدارُ البوت، على عقدَي الغد بأسعارٍ مسجَّلة.

‏DIX نصيبُ الشراء في تداول المؤسّسات المخفيّ (‏squeezemetrics.com، ملفٌّ عامٌّ منذ 2011) ويُقرأ بقيمة أمس لأنّه يُنشر بعد الإغلاق. والجدارُ سعرُ أكبر عقود بوتٍ قائمةٍ لأسبوعٍ فأقلّ من سلسلة SPY نفسِها.
الأسعارُ عرضٌ وطلب (‏Philipp D. Dubach، Historic Options Dataset، رخصة MIT). والشاهدُ: الحالةُ نفسُها مزاحةً في الزمن.
    python3 whale_index.py <مجلّد المصفوفات>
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
sig, c = np.asarray(G.sig, bool), np.asarray(D.c, float)
x = {r["date"]: float(r["dix"]) for r in csv.DictReader(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "DIX.csv"), encoding="utf-8"))}
v = np.array([x.get(d, np.nan) for d in D.d])
prev = lambda a: np.r_[np.nan, a[:-1]]                                        # noqa: E731
m5 = np.array([np.nan if i < 4 else np.nanmean(v[i - 4:i + 1]) if np.isfinite(v[i - 4:i + 1]).any() else np.nan for i in range(n)])


def rank(a, back=252):
    o = np.full(n, np.nan)
    for i in range(back, n):
        w = a[i - back:i]
        w = w[np.isfinite(w)]
        if len(w) > .8 * back and np.isfinite(a[i]):
            o[i] = (w < a[i]).mean()
    return o


r1, r5 = prev(rank(v)), prev(rank(m5))
fell = np.r_[np.zeros(5, bool), c[5:] < c[:-5]]
up = c > np.asarray(D.ma, float)
ST = {"المؤسّساتُ تشتري: أعلى عُشر": r1 >= .9, "أعلى خُمس": r1 >= .8, "متوسّطُ خمسةٍ في أعلى عُشر": r5 >= .9, "متوسّطُ خمسةٍ في أعلى خُمس": r5 >= .8, "فوق 45٪": prev(v) >= .45, "أعلى خُمسٍ والسوقُ هبط أسبوعاً": (r5 >= .8) & fell,
      "أعلى خُمسٍ فوق متوسّط 200": (r5 >= .8) & up, "تبيع: أدنى خُمس": r5 <= .2}
z = np.load(f"{ETF}/chain.npz")
ix = {d: i for i, d in enumerate(z["d"])}
W = np.full(n, np.nan)
for i, d in enumerate(D.d):
    if d in ix:
        W[i] = z["X"][ix[d]][list(z["nm"]).index("wallp")]
rng = np.random.default_rng(1)
u5 = lambda h: np.r_[c[h:] / c[:-h] - 1, np.full(h, np.nan)]                   # noqa: E731
print("══ S&P 500 نفسُه بعد الحالة: متوسّطُ ما يصعده أمام كلّ الأيّام منذ 2012 (‏t من كتلٍ لا تتداخل)")
for h in (1, 5, 20):
    f, b = u5(h), yr >= 2012.4
    o = []
    for nm, m in ST.items():
        q = np.where(m & b & np.isfinite(f))[0]
        k = [q[0]] if len(q) else []
        for j in q:
            if j >= k[-1] + h:
                k.append(j)
        a = f[k] - np.nanmean(f[b])
        o.append(f"{nm} {100 * np.nanmean(f[q]):+.2f}٪ (t{a.mean() / a.std() * len(a) ** .5:+.1f} من {len(k)})")
    print(f"  بعد {h} جلسة — كلُّ الأيّام {100 * np.nanmean(f[b]):+.2f}٪ · " + " · ".join(o))
for s in ("SPY", "QQQ"):
    X = np.load(f"{ETF}/{s}.npz")["X"]
    print(f"══ {s} · الأعمدة 2010–15 | 2016–10/22 | منذ 11/22")
    for off in (-.5, -.75):
        j = list(M.Z).index(off) * len(M.WD)
        r = np.where(np.isfinite(X[:, j + 2]), X[:, j + 2], X[:, j + 1]) - 1
        for part, base in (("خارج ليالي الإشارة", ~sig), ("ليالي الإشارة", sig)):
            print(f"  الحدّ {off} · {part} كلُّها: {M.cell(r, base)}")
            for nm, m in ST.items():
                have = np.isfinite(r) & base & np.isfinite(r1)
                t = r[m & have]
                if len(t) < 20:
                    continue
                sh = [r[np.roll(m, rng.integers(60, n - 60)) & have].mean() for _ in range(200)]
                print(f"     {nm}: {M.cell(r, m & base)} · الكلُّ {100 * t.mean():+.1f}٪ · يبلغه المُزاحُ في {100 * np.nanmean(np.array(sh) >= t.mean()):.0f}٪")
        if s == "SPY":
            px = np.where(np.nanmedian(c[-50:]) > 2000, c / 10, c)
            mv = np.asarray(G.u, float)
            k = px * np.exp(off * mv)
            for part, base in (("خارج ليالي الإشارة", ~sig), ("ليالي الإشارة", sig)):
                for nm, m in (("جدارُ البوت بين السعر والحدّ", (W < px) & (W >= k)), ("الجدارُ دون الحدّ", W < k), ("الجدارُ فوق السعر", W >= px)):
                    print(f"     {part} · {nm}: {M.cell(r, m & base)}")

"""‏H249 — منطقةُ الحيتان تحمي عقدَي المؤشّر؟ ليلةٌ تقع فيها منطقةُ شراءٍ (‏whale_zone.py) بين سعر SPY أو QQQ وحدّ العقدين، أو يلمسها السعرُ في يومه.

الأسعارُ مسجَّلة (‏Philipp D. Dubach، Historic Options Dataset، رخصة MIT)، والعقدان للجلسة التالية بعرض ثلاث نقاط.
    python3 whale_pair.py <مجلّد المصفوفات>
"""
import contextlib
import io
import sys

ETF = sys.argv[1]
sys.argv = ["x", ETF]
import numpy as np                              # noqa: E402

with contextlib.redirect_stdout(io.StringIO()):
    import aim40 as M
sys.argv = ["x", "none", "none"]
import whale_zone as Z                          # noqa: E402

n, sig, u = M.n, np.asarray(M.G.sig, bool), np.asarray(M.G.u, float)
rng = np.random.default_rng(2)
for s in ("SPY", "QQQ"):
    X = np.load(f"{ETF}/{s}.npz")["X"]
    d = Z.K.days(s)
    o, h, lo, c, v = (d[k].to_numpy(float) for k in ("open", "high", "low", "close", "volume"))
    at = {int(x): j for j, x in enumerate(d.dd)}
    T, near, touch, big = len(c), np.full(len(c), np.nan), np.zeros(len(c), bool), np.zeros(len(c), bool)
    for L in (5, 10, 20, 40):
        for i, k, z0, z1, q in Z.zones(o, h, lo, c, v, L):
            for t in range(k + 1, min(T, k + 250)):
                if c[t] < z0:
                    break
                g = c[t] / z1 - 1                                       # بُعدُ أعلى المنطقة تحت الإغلاق
                near[t] = g if not np.isfinite(near[t]) else min(near[t], g)
                big[t] |= q >= 1.3 and g < .02
                touch[t] |= lo[t] <= z1
    f = lambda a, e: np.array([a[at[int(x)]] if int(x) in at else e for x in M.DD])        # noqa: E731
    N, TC, BG = f(near, np.nan), f(touch, False), f(big, False)
    print(f"══ {s} · الأعمدة 2010–15 | 2016–10/22 | منذ 11/22")
    for off in (-.5, -.75):
        j = list(M.Z).index(off) * len(M.WD)
        r = np.where(np.isfinite(X[:, j + 2]), X[:, j + 2], X[:, j + 1]) - 1
        for part, base in (("خارج ليالي الإشارة", ~sig), ("ليالي الإشارة", sig)):
            print(f"  الحدّ {off} · {part} كلُّها: {M.cell(r, base)}")
            for nm, m in (("منطقةُ شراءٍ بين السعر والحدّ", (N >= 0) & (N < -off * u)), ("لا منطقةَ بينهما", ~((N >= 0) & (N < -off * u))), ("لمس المنطقةَ وأغلق فوقها", TC & (N >= 0)), ("منطقةٌ بحجمٍ كبيرٍ دون 2٪", BG)):
                t = r[m & base & np.isfinite(r)]
                sh = [r[np.roll(m, rng.integers(60, n - 60)) & base & np.isfinite(r)].mean() for _ in range(200)]
                print(f"     {nm}: {M.cell(r, m & base)} · يبلغه المُزاحُ في {100 * np.nanmean(np.array(sh) >= t.mean()):.0f}٪" if len(t) > 19 else f"     {nm}: {len(t)}")

"""‏H151 — ليلةٌ بعد ثلاثة إغلاقاتٍ هابطةٍ متتاليةٍ فأكثر، والمؤشّرُ فوق متوسّط 200 يوم، في غير ليالي القوّة: عقدا XSP للغد كعقدَي ليلة القوّة.

    python streak_down.py          # النجاحُ والربح في أربعة عهود، وبـVIX1D الحقيقيّ منذ 5/2022، ثمّ نموُّ المحفظة من 250$ بها وبدونها

بعرض ثلاث نقاطٍ وعمولة 2.4$. والسعرُ محسوبٌ من VIX1D. وفي المحفظة لا تُشترى إلا متى اتّسع لها خُمسُ الرصيد (نحو 390$ فأكثر)."""
import sys, io, contextlib
sys.argv = ["x", "300"]
import numpy as np
import steady as S
P, G, D, n, yr, sig, Q = S.P, S.G, S.D, S.n, S.yr, S.sig, S.G.Q
F, u, E = Q.F, .9 * Q.u, Q.E
K0 = np.arange(560, 900).astype(float)
s_ = Q.s0[:, None] * np.maximum(1 + Q.slope * np.clip(np.log(K0[None] / F) / Q.s0[:, None], -2.5, 2.5), .3)
d_ = np.log(F / K0[None]) / s_ + s_ / 2
PX = K0[None] * Q.cdf(s_ - d_) - F * Q.cdf(-d_)
def pair(z, w):
    k = np.floor(F * np.exp(z * u) + 1e-9); o = np.full(n, np.nan); c = np.full(n, np.nan)
    i = np.where(np.isfinite(k) & (k > 570) & (k < 890) & np.isfinite(E))[0]; a = k[i].astype(int) - 560
    cr = PX[i, a] - PX[i, a - w] - (.012 if w > 1 else .008)
    c[i] = 100 * (w - cr); o[i] = 100 * w - 100 * np.clip(k[i] - E[i], 0, w)
    return c, o
ab = D.c > D.ma; run = np.zeros(n, int)
for j in range(1, n): run[j] = run[j-1] + 1 if Q.z1[j] < 0 else 0
night = ab & (run >= 3) & ~P.far & ~sig
real = np.array([d >= "2022-05-16" for d in D.d])
f = np.r_[np.diff(np.log(D.c)), np.nan] / Q.u
print("عهدٌ عهد، بعرض ثلاث نقاط:")
for zz in (-.8, -.5):
    c, w = pair(zz, 3)
    for nm, z in (("ثلاثةٌ هابطة", night), ("يومٌ أو يومان", ab & (run > 0) & (run < 3) & ~sig & ~P.far)):
        o = []
        for lo, hi in ((1990, 2000), (2000, 2013), (2013, 2020), (2020, 2027), (1990, 2027)):
            i = np.where(z & (yr >= lo) & (yr < hi) & np.isfinite(c))[0]; p = w[i] - c[i] - 2.4
            o.append(f"{'الكلّ' if hi - lo > 30 else lo}: {len(i)} ليلة {100*np.mean(p>0):.0f}% {p.mean():+.1f}$ t{p.mean()/p.std()*len(p)**.5:+.1f}")
        print(f"  {zz} {nm}: " + " · ".join(o))
for lab, m in (("بـVIX1D الحقيقيّ منذ 5/2022", real), ("بالمقدَّر 2013–5/2022", ~real & (yr >= 2013))):
    for nm, z in (("ثلاثةٌ هابطة", night), ("سائرُ الليالي فوق 200", ab & ~night & ~sig & ~P.far), ("القوّة", sig)):
        i = np.where(m & z & np.isfinite(f))[0]; o = []
        for zz in (-.8, -.5):
            c, w = pair(zz, 3); p = w[i] - c[i] - 2.4; o.append(f"{zz}: {100*np.mean(p>0):.0f}% {p.mean():+.1f}$ t{p.mean()/p.std()*len(p)**.5:+.1f}")
        print(f"{lab} · {nm}: {len(i)} ليلة · الحركةُ ÷ المسعَّر {np.sqrt(np.mean(f[i]**2)):.2f} ومتوسّطُها {f[i].mean():+.2f} · " + " · ".join(o))
def tabs(z):
    C, W = np.full((n, 6), np.nan), np.full((n, 6), np.nan)
    for w in (1, 2, 3): C[:, w], W[:, w] = pair(z, w)
    return C, W
base = S.tab(.5, .4); ok0 = S.gate(*base)
def plan(z):
    C, W = base[0].copy(), base[1].copy()
    if z is None: return C, W, ok0, sig
    c, w = tabs(z); C[night], W[night] = c[night], w[night]
    return C, W, ok0 | night, sig | night
def make(C, ok, sh=.2):
    f, top = S.size(C, ok, .2, .3)

    def g(c, j):
        if not night[j]:
            return f(c, j)
        for w in (3, 2, 1):
            one = C[j, w] + 2.4
            q = min(int(sh * c / one + .5) if w > 1 else int(sh * c / one), int(.98 * c / one), 6)
            if q > 0:
                return q, w
        return 0, 0
    return g, top


for lab, lo, hi in (("2002–2012", 2001, 2013), ("2013–2019", 2013, 2020), ("2020–2026", 2020, 2027)):
    A = np.where((yr >= lo) & (yr < hi))[0]; A = A[A < n - 253][::8]; print("══", lab, len(A))
    C, W, ok, sg = plan(None); S.show("المعتمد", S.year(C, W, lambda: S.size(C, ok, .2, .3), A))
    for z in (-.8, -.5):
        C, W, ok, sg = plan(z); P.sig = sg
        S.show(f"ومعه ثلاثةٌ هابطة عند {z}", S.year(C, W, lambda: make(C, ok), A)); P.sig = sig

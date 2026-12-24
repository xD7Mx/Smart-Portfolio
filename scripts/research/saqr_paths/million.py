"""‏H150 — «بعد حقن ولو ملايين المعايير» (المالك 2026-12-24): كلُّ ثلاثِ قراءاتٍ معاً على كلّ ليلة، لكلّ عقدين على S&P 500 لليوم التالي — وتُختار من سنواتٍ وتُمتحن على سنواتٍ لم تُختر منها.

    python million.py [بذرةُ الخلط: 0 بلا خلط]

القراءات من strong_split.py مقسومةً أثلاثاً (الحدودُ من سنوات الاختيار وحدها). والعقدان: بيعُ بوتٍ أو كولٍ عند سبعة أبعادٍ (0.2 إلى 1.25 من الحركة المتوقَّعة) بعرض نقطة، أو شراؤهما، بعد العرض والعمولة (2.29$ على ثلاثة عقود).
الشرط: نجاحٌ ‎≥80٪، و80 ليلةً فأكثر، و‏t ‏≥3 في سنوات الاختيار، في غير ليالي القوّة. و(بذرةٌ غيرُ صفر) تخلط نتائجَ الليالي بينها، فتقول كم معياراً ينجح بالمصادفة وحدها."""
import sys, io, contextlib, itertools
SEED = int(sys.argv[1]) if len(sys.argv) > 1 else 0
import numpy as np
with contextlib.redirect_stdout(io.StringIO()):
    import strong_split as S
D, n, yr, G, Q = S.D, S.n, S.yr, S.G, S.Q
F0, u, E = Q.F, .9 * Q.u, Q.E
ok = Q.ok & ~S.P.far
FEE = 2.29 / 3                                             # للأمر، على ثلاثة عقود

K0 = np.arange(620, 861).astype(float)                      # كلُّ الحدود: ليالي الخوف العالي تُحسب أيضاً، بصيغة put_spread نفسِها
sd = Q.s0[:, None] * np.maximum(1 + Q.slope * np.clip(np.log(K0[None, :] / F0) / Q.s0[:, None], -2.5, 2.5), .3)
d1 = np.log(F0 / K0[None, :]) / sd + sd / 2
PX = K0[None, :] * Q.cdf(sd - d1) - F0 * Q.cdf(-d1)
pay, name = [], []
for z in (.2, .35, .5, .65, .8, 1.0, 1.25):
    for side in ("بوت", "كول"):
        k = np.floor(F0 * np.exp(-z * u) + 1e-9) if side == "بوت" else np.ceil(F0 * np.exp(z * u) - 1e-9)
        i = np.where(ok & np.isfinite(k) & (k > 622) & (k < 858))[0]
        cr, loss, a = np.full(n, np.nan), np.full(n, np.nan), k[i].astype(int) - 620
        if side == "بوت":
            cr[i], loss[i] = PX[i, a] - PX[i, a - 1], np.clip(k[i] - E[i], 0, 1)
        else:
            cr[i], loss[i] = 1 - (PX[i, a + 1] - PX[i, a]), np.clip(E[i] - k[i], 0, 1)
        pay += [100 * (cr - loss) - .8 - FEE, 100 * (loss - cr) - .8 - FEE]
        name += [f"بيعُ {side} عند {z}", f"شراءُ {side} عند {z}"]
Y = np.array(pay).T
good = ok & np.isfinite(Y).all(1) & ~G.sig
A, B = good & (yr >= 1990) & (yr < 2013), good & (yr >= 2013)
if len(sys.argv) > 2:                                      # ومعكوسةً: تُختار من الحديث وتُمتحن على القديم
    A, B = B, A
if SEED:
    r = np.random.default_rng(SEED)
    for m in (A, B):
        i = np.where(m)[0]
        Y[i] = Y[r.permutation(i)]
M, tag = [], []
for nm, x in S.F.items():
    if nm == "يومُ الشهر" or np.isfinite(x[A]).mean() < .6 or np.isfinite(x[B]).mean() < .6:
        continue
    a, b = np.nanquantile(x[A], [1 / 3, 2 / 3])
    if a == b:
        continue
    for t, m in (("منخفض", x <= a), ("وسط", (x > a) & (x < b)), ("مرتفع", x >= b)):
        M.append(m & np.isfinite(x)); tag.append((nm, t))
M = np.array(M); K = len(M)
pairs = [(i, j) for i, j in itertools.combinations(range(K), 2) if tag[i][0] != tag[j][0]]


def tally(sel):
    """عددٌ ومتوسّطٌ ومربّعٌ ونجاحٌ لكلّ (زوج × ثالث × عقدين)."""
    m = M[:, sel].astype(np.float32); y = Y[sel].astype(np.float32)
    P2 = np.array([m[i] * m[j] for i, j in pairs], np.float32)
    N = P2 @ m.T
    out = []
    for v in (y, y * y, (y > 0).astype(np.float32)):
        out.append(np.stack([P2 @ (m * v[:, q]).T for q in range(y.shape[1])], 2))
    return N, out


NA, (sa, qa, wa) = tally(np.where(A)[0])
NB, (sb, qb, wb) = tally(np.where(B)[0])
third = np.array([[tag[k][0] not in (tag[i][0], tag[j][0]) and k > j for k in range(K)] for i, j in pairs])


def stats(N, s, q, w):
    N = np.maximum(N, 1)[:, :, None]
    mu = s / N; sd = np.sqrt(np.maximum(q / N - mu * mu, 1e-9))
    return mu, mu / sd * np.sqrt(N), w / N


ma, ta, pa = stats(NA, sa, qa, wa); mb, tb, pb = stats(NB, sb, qb, wb)
live = third[:, :, None] & (NA[:, :, None] >= 80)
print(f"المعاييرُ المفحوصة {int((third.sum()) * Y.shape[1]):,} · منها بـ80 ليلةً فأكثر {int(live.sum()):,} · قراءات {K // 3} · ليالي الاختيار {A.sum()} والامتحان {B.sum()}{' · مخلوطة' if SEED else ''}")
hit = live & (pa >= .8) & (ta >= 3) & (NB[:, :, None] >= 40)
both = hit & (tb >= 3) & (pb >= .8) & (NB[:, :, None] >= 80)
print(f"واجتاز العهدين معاً بـ‏t ‏≥3 ونجاح ≥80٪: {int(both.sum()):,}")
print(f"اجتاز الاختيار (نجاح ≥80٪ و‏t ‏≥3): {int(hit.sum()):,} — ومنها ربح في الامتحان {100 * np.mean(mb[hit] > 0) if hit.any() else 0:.0f}% · وبنجاح ≥80٪ و‏t ‏≥2: {100 * np.mean((tb[hit] >= 2) & (pb[hit] >= .8)) if hit.any() else 0:.1f}% · متوسّطُ ربحها {ma[hit].mean() if hit.any() else 0:+.1f}$ ثمّ {mb[hit].mean() if hit.any() else 0:+.1f}$")
I = np.argwhere(hit)
for lab, key in (("الأقوى في سنوات الاختيار", ta), ("الأقوى في أضعف العهدين", np.minimum(ta, tb))):
    print("—", lab)
    for a, k, q in I[np.argsort(-key[hit])][:8]:
        i, j = pairs[a]
        print(f"   {name[q]} · {' + '.join(tag[z][0] + ' ' + tag[z][1] for z in (i, j, k))}: {int(NA[a, k])} ليلة نجح {100*pa[a,k,q]:.0f}% {ma[a,k,q]:+.1f}$ t {ta[a,k,q]:.1f} ثمّ {int(NB[a, k])} ليلة {100*pb[a,k,q]:.0f}% {mb[a,k,q]:+.1f}$ t {tb[a,k,q]:.1f}")

"""‏H194 — ليلةُ القوّة بأسعارٍ حقيقيّة: عقدا «اليوم التالي» على QQQ وSPY بالعرض والطلب المسجَّلين عند الإغلاق، بدل السعر المحسوب.

المصدر: ‏Philipp D. Dubach, Historic Options Dataset (SPY · IWM · QQQ، ‏2008–2025، رخصة MIT) عبر github.com/anahatsingh-ui/options-dataset-hist
وgithub.com/Darthh/Nasdaq-QQQ-Options-Data. لقطةُ الرابعة عصراً، والحسمُ بإغلاق اليوم التالي. قبل نوفمبر 2022 لم يكن لكلّ يومٍ عقدٌ ينتهي غداً، فالليالي أقلّ.

    PYTHONPATH=<duckdb> python real_night.py <مجلّد شهور العقود> <مجلّد أسعار الصندوق> [من سنة 2016]

كلُّ أمر: يُباع بوتٌ عند ‏−a من الحركة المتوقَّعة ويُشترى آخرُ دونه. «بالسوق» يدفع العرضَ ويأخذ الطلب، و«بالوسط» نصفُ الفرق. والعمولة 2.29$ على ثلاثة عقود."""
import contextlib
import datetime as T
import glob
import io
import sys

OPT, UND, Y0 = sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 2016
sys.argv = ["x", "none"]
import duckdb  # noqa: E402
import numpy as np  # noqa: E402

with contextlib.redirect_stdout(io.StringIO()):
    import week_goal as G
D, n, sig, u, hot = G.D, G.n, G.sig, G.u, G.hot
con = duckdb.connect()
con.execute("set threads=3")
px = dict(con.execute(f"select date, close from read_parquet('{UND}/**/*.parquet') order by date").fetchall())
nxt = {a: b for a, b in zip(D.d, D.d[1:])}
files = sorted(f for f in glob.glob(OPT + "/**/*.parquet", recursive=True))
con.execute("create table nx(d varchar, e varchar)")
con.executemany("insert into nx values (?, ?)", [(a, b) for a, b in nxt.items() if a >= str(Y0)])
q = con.execute("""select date, strike, type, bid, ask from read_parquet(?, union_by_name=true) o join nx on o.date = nx.d and o.expiration = nx.e where bid is not null and ask > 0""", [files]).fetchall()
B = {}
for d, k, t, b, a in q:
    B.setdefault(d, {})[(t[0].lower(), float(k))] = (b, a)
ix = {d: i for i, d in enumerate(D.d)}


def pair(d, a, wide):
    """(الكلفةُ بالسوق، بالوسط، المحسوبة، المدفوعُ آخرَ العقد، العرض) للسهم الواحد، أو None."""
    i, o = ix[d], B[d]
    s0, s1 = px.get(d), px.get(nxt[d])
    if not s0 or not s1:
        return None
    K = sorted(k for t, k in o if t == "p")
    lo = [k for k in K if k <= s0 * np.exp(-a * .9 * u[i]) + 1e-9]
    if not lo:
        return None
    k = lo[-1]
    dn = [x for x in K if x < k - 1e-9]
    if not dn:
        return None
    k2 = min(dn, key=lambda x: abs(x - (k - wide * s0)))
    (b1, a1), (b2, a2) = o[("p", k)], o[("p", k2)]
    w = k - k2
    if a1 <= 0 or a2 <= 0 or a1 < b1 or a2 < b2 or w > 3 * wide * s0 + 1.01:
        return None
    pay = w - max(k - s1, 0) + max(k2 - s1, 0)
    f = G.F / s0                                                   # المحسوبُ من جدول الميزان نفسِه، بنسبة البعد
    P = G.P[i]
    g = np.arange(P.shape[0]) + 700
    m = np.interp(k * f, g, P) - np.interp(k2 * f, g, P) if k * f <= g[-1] and k2 * f >= g[0] else np.nan
    return w - (b1 - a2), w - ((b1 + a1) / 2 - (b2 + a2) / 2), w - m / f, pay, w


def show(nm, days, a=.5, wide=3 / 733):
    R = [(d, r) for d in days if (r := pair(d, a, wide))]
    if len(R) < 15:
        return print(f"  {nm}: {len(R)} ليلة")
    A = np.array([r for _, r in R])
    c, m, x, p, w = A.T
    out = []
    for lab, z in (("بالسوق", c), ("بالوسط", m), ("المحسوب", x)):
        ok = np.isfinite(z) & (z > 0) & (z < w * 1.02)
        cost = z[ok] / w[ok] * 300
        g = p[ok] / w[ok] * 300 - cost - 2.29
        r = g / (cost + 2.29)
        out.append(f"{lab} {cost.mean():.0f}$ ⇐ نجح {100 * (g > 0).mean():.0f}٪ {g.mean():+.1f}$ ({100 * r.mean():+.1f}٪، t {r.mean() / r.std() * len(r) ** .5:+.1f}، الجودة {r.mean() / r.std() * (len(r) / max(1, len({d[:4] for d, _ in R}))) ** .5:.2f})")
    print(f"  {nm}: {len(R)} ليلة · " + " · ".join(out))


if __name__ == "__main__":
    have = [d for d in sorted(B) if d in ix and ix[d] < n - 1]
    err = [abs((o[("c", k)][0] + o[("c", k)][1] - o[("p", k)][0] - o[("p", k)][1]) / 2 + k - px[d]) / px[d] for d in have if d in px for o in [B[d]]
           for k in [min((k for t, k in o if t == "c" and ("p", k) in o), key=lambda z: abs(z - px[d]), default=None)] if k]
    print(f"{len(have)} يوماً له عقدٌ ينتهي غداً، {have[0]} ⇐ {have[-1]} · فرقُ سعر العقود عن الإغلاق: الوسيط {1e4 * np.median(err):.1f} والأقصى {1e4 * np.max(err):.0f} من عشرة آلاف")
    S = [d for d in have if sig[ix[d]]]
    N = [d for d in have if not sig[ix[d]]]
    for lab, X in (("ليالي القوّة", S), ("سائرُ الليالي", N)):
        print("══", lab)
        show("منذ البداية", X)
        show("حتى أكتوبر 2022", [d for d in X if d < "2022-11"])
        show("منذ نوفمبر 2022", [d for d in X if d >= "2022-11"])
    print("══ ليالي القوّة منذ نوفمبر 2022، بالبعد والعرض")
    Z = [d for d in S if d >= "2022-11"]
    for a in (0, .25, .5, .75, 1.0, 1.5):
        for w in (1, 3, 5, 10):
            show(f"البعدُ {a} والعرضُ {w}", Z, a, w / 733)

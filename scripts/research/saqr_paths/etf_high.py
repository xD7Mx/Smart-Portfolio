"""‏H244 — ليلةُ الإشارة على أصولٍ أخرى بأسعارٍ حقيقيّة: صندوقٌ يغلق عند أعلى إغلاقٍ له في عشرين جلسة وفوق متوسّط 200 يوم، فيُباع بوتٌ تحته ويُشترى الذي تحته لأقرب أجلٍ مسجَّل (4 إلى 16 يوماً)، ويُمسك إلى انتهائه.

ذهبٌ وفضّةٌ وسنداتٌ ونفطٌ وقطاعاتٌ ودولٌ وبيتكوين. شراءٌ بالعرض وبيعٌ بالطلب وعمولةُ أمرٍ واحد، والحسمُ بسعر الصندوق يومَ الانتهاء.
الأسعار من ‏post-no-preference/options على DoltHub، https://www.dolthub.com/repositories/post-no-preference/options (‏CC BY-SA 4.0).
    PYTHONPATH=<duckdb> python3 etf_high.py <q.db> <up.db>
"""
import sys

import duckdb
import numpy as np
import pandas as pd

FEE = 2.29
G = {"ذهبٌ وفضّة": "GLD IAU SLV GDX GDXJ SIL", "سندات": "TLT IEF LQD HYG AGG TBT JNK EMB", "نفطٌ وسلع": "USO UNG XOP OIH DBC XLE", "قطاعات": "XLF XLK XLV XLI XLP XLU XLY XLB XLRE XLC XBI IBB SMH SOXX KRE XHB XRT ITB KBE IYR VNQ",
     "دولٌ وعملات": "EEM EFA FXI EWZ EWJ EWG INDA KWEB MCHI EWT EWY EWW FXE FXY UUP VWO ASHR", "مؤشّرات": "SPY QQQ IWM DIA MDY RSP IJR VTI", "عملاتٌ رقميّة": "IBIT BITO ETHA GBTC FBTC"}
W = {s: g for g, v in G.items() for s in v.split()}
u = duckdb.connect(sys.argv[2], read_only=True)
px = u.execute("select s, dd, px from sp where px > 0 and s in (" + ",".join(f"'{s}'" for s in W) + ") order by s, dd").df()
u.close()
c = duckdb.connect(sys.argv[1], read_only=True)
c.execute("set threads=3; set memory_limit='6GB'; set enable_progress_bar=false")
rows = []
for s, p in px.groupby("s"):
    t, x = p.dd.to_numpy(), p.px.to_numpy()
    if len(t) < 260:
        continue
    # اللقطاتُ ليست كلَّ يوم: العشرون والمئتان بالأيّام التقويميّة
    hi = pd.Series(x, index=pd.to_datetime(t, unit="D")).rolling("29D").max().to_numpy()
    ma = pd.Series(x, index=pd.to_datetime(t, unit="D")).rolling("290D").mean().to_numpy()
    st = pd.DataFrame({"dd": t, "u": x, "sig": (x >= hi) & (x > ma) & (t - t[0] > 290)})
    q = c.execute("select dd, ee, k, b, a from q where s = ? and not c and ee - dd between 4 and 16 and a > 0", [s]).df().merge(st, on="dd")
    if not len(q):
        continue
    e = q.groupby("dd").ee.transform("min")
    q = q[(q.ee == e)]
    j = np.searchsorted(t, q.ee.to_numpy(), side="right") - 1
    q["x"], q["lag"] = x[j], q.ee - t[j]
    q = q[(q.lag <= 1) & (q.ee <= t[-1])]
    for (d, ee), z in q.groupby(["dd", "ee"]):
        z = z.sort_values("k")
        U = z.u.iloc[0]
        at = z.iloc[(z.k - U).abs().argmin()]
        mv = 1.25 * (at.a + at.b) / 2 / U                                                       # الحركةُ المسعَّرة من بوت السعر
        if not .002 < mv < .3:
            continue
        for off in (.5, 1.0):
            K = z.iloc[(z.k - U * (1 - off * mv)).abs().argmin()]
            lo = z[(z.k < K.k - .4) & (z.k >= K.k - 5.1)]
            if not len(lo) or abs(K.k / (U * (1 - off * mv)) - 1) > .6 * mv:
                continue
            L = lo.iloc[(K.k - lo.k - max(1, .4 * mv * U)).abs().argmin()]
            w, cr, md = K.k - L.k, K.b - L.a, (K.b + K.a - L.a - L.b) / 2
            los = np.clip(K.k - z.x.iloc[0], 0, w)
            rows.append((s, W[s], int(d), off, bool(z.sig.iloc[0]), 100 * (w - cr) + FEE, 100 * (cr - los) - FEE, 100 * (md - los) - FEE, 100 * (w - md) + FEE))
T = pd.DataFrame(rows, columns=["s", "g", "dd", "off", "sig", "cost", "p", "pm", "cm"])
T["y"] = 1970 + T.dd / 365.25


def cell(v, p="p", c="cost"):
    if len(v) < 25:
        return f"{len(v)}"
    d = (v[p] / v[c]).groupby(v.dd // 7).mean()
    return f"{len(v)} نجح{100 * (v[p] > 0).mean():.0f}٪ {100 * (v[p] / v[c]).mean():+.1f}٪ t{d.mean() / d.std() * len(d) ** .5:+.1f}"


print(f"{len(T)} أمراً على {T.s.nunique()} صندوقاً · الأعمدة 2019–22 | منذ 2023 · ثمّ بالسعر الأوسط")
for off in (.5, 1.0):
    print(f"══ الحدُّ عند {off} من الحركة المسعَّرة")
    for g in list(G) + ["الكلّ"]:
        a = T[(T.off == off) & ((T.g == g) if g != "الكلّ" else T.g.ne("مؤشّرات"))]
        for nm, z in (("عند القمّة", a[a.sig]), ("سائرُ الأيّام", a[~a.sig])):
            print(f"  {g} · {nm}: " + " | ".join(cell(z[f]) for f in (z.y < 2023, z.y >= 2023)) + "  ⟵ أوسط: " + " | ".join(cell(z[f], "pm", "cm") for f in (z.y < 2023, z.y >= 2023)))

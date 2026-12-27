"""‏H239 — إعلانُ الأرباح بعقدين بأجلين: يُباع الأجلُ الأوّلُ بعد الإعلان ويُشترى ما بعده بنحو شهرٍ على السعر نفسِه، يُدخل قبل الإعلان ويُغلق في اللقطة التالية له.

الطريقةُ منشورةٌ بأرقام أصحابها (نجاح 66٪ وربح 7.3٪ للصفقة): تقلّبُ الشهر المسعَّرُ على المقيس 1.25 فأكثر، وميلُ التقلّب بين الأجلين ‎−0.00406 في اليوم فأدنى.
الدخولُ والخروجُ بالعرض والطلب المسجَّلين (‏post-no-preference/options وearnings على DoltHub، https://www.dolthub.com/repositories/post-no-preference/options، ‏CC BY-SA 4.0)،
ومعه السعرُ الأوسطُ ليُعرف أهي الفكرةُ أم الفارق. والعمولةُ 2.29$ للأمر.
    PYTHONPATH=<duckdb> python3 earn_calendar.py build <q.db> <up.db> <earnings_calendar.csv> <خرج.pkl>
    python3 earn_calendar.py scan <خرج.pkl>
"""
import sys

import numpy as np
import pandas as pd

FEE = 2.29


def events(udb, cal):
    import duckdb
    k = pd.read_csv(cal).rename(columns={"act_symbol": "s"})
    k["d"] = (pd.to_datetime(k.date) - pd.Timestamp("1970-01-01")).dt.days
    px = duckdb.connect(udb, read_only=True).execute("select s, dd, px from sp where px > 0 order by s, dd").df()
    G, rows = {s: (x.dd.values, x.px.values) for s, x in px.groupby("s")}, []
    for s, z in k[k.s.isin(set(G))].sort_values(["s", "d"]).groupby("s"):
        t, p = G[s]
        for d, w in zip(z.d.values, z.when.astype(str).values):
            if w[:5] not in ("After", "Befor"):
                continue
            i = np.searchsorted(t, d if w[0] == "B" else d + 1) - 1
            j = i + 1
            if i < 22 or j >= len(t) or t[j] - t[i] > 4 or abs(p[j] / p[i] - 1) > .6:
                continue
            g = np.log(p[i - 21:i + 1])
            dt = np.diff(t[i - 21:i + 1])
            rows.append((s, int(t[i]), int(t[j]), p[i], p[j], float(np.sqrt((np.diff(g) ** 2).sum() / dt.sum() * 365))))
    return pd.DataFrame(rows, columns=["s", "d0", "d1", "p0", "p1", "rv"])


def build(qdb, udb, cal, out):
    import duckdb
    ev = events(udb, cal)
    c = duckdb.connect()
    c.execute(f"set threads=3; set memory_limit='7GB'; set enable_progress_bar=false; set preserve_insertion_order=false; attach '{qdb}' as z (read_only)")
    c.register("evp", ev)
    c.execute("create temp table ev as select * from evp")
    c.execute("""create temp table a as select e.s, e.d0, e.d1, e.p0, q.ee, q.k, q.c, q.b, q.a from z.q q join ev e on q.s = e.s and q.dd = e.d0
                 where q.ee > e.d1 and q.ee - e.d0 <= 75 and q.a >= q.b and q.b > 0 and abs(ln(q.k / e.p0)) < .06""")
    c.execute("create temp table b as select a.*, q.b b1, q.a a1 from a join z.q q on q.s = a.s and q.dd = a.d1 and q.ee = a.ee and q.k = a.k and q.c = a.c where q.a >= q.b")
    c.execute("""create temp table x as select x.s, x.d0, x.ee, x.k, x.p0, x.b cb, x.a ca, y.b pb, y.a pa, x.b1 cb1, x.a1 ca1, y.b1 pb1, y.a1 pa1
                 from b x join b y on x.s = y.s and x.d0 = y.d0 and x.ee = y.ee and x.k = y.k and x.c and not y.c""")
    d = c.execute("""select f.s, f.d0, f.ee e1, g.ee e2, f.k, f.cb cb1, f.ca ca1, f.pb pb1, f.pa pa1, f.cb1 xcb1, f.ca1 xca1, f.pb1 xpb1, f.pa1 xpa1,
                     g.cb cb2, g.ca ca2, g.pb pb2, g.pa pa2, g.cb1 xcb2, g.ca1 xca2, g.pb1 xpb2, g.pa1 xpa2 from x f join x g on f.s = g.s and f.d0 = g.d0 and f.k = g.k and g.ee - f.ee >= 14""").df()
    d = d.merge(ev, on=["s", "d0"])
    d["far"], d["off"] = (d.e2 - d.e1 - 30).abs(), np.log(d.k / d.p0).abs()
    d = d[d.e1 == d.groupby(["s", "d0"]).e1.transform("min")].sort_values(["off", "far"]).groupby(["s", "d0"], as_index=False).first()
    d.to_pickle(out)
    print(len(ev), "إعلاناً ·", len(d), "له العقدان مسجَّلين قبلَه وبعده")


def line(nm, r, d, w):
    if len(r) < 40:
        return f"  {nm}: {len(r)}"
    y = 1970 + d / 365.25
    o = []
    for a, b in ((2019, 2022), (2022, 2024), (2024, 2028)):
        v = r[(y >= a) & (y < b)]
        g = v.groupby(w[(y >= a) & (y < b)]).mean()                                       # الأسبوعُ عيّنةٌ واحدة
        o.append(f"{len(v)}" if len(g) < 12 else f"{len(v)} نجح{100 * (v > 0).mean():.0f}٪ {100 * v.mean():+.1f}٪ t{g.mean() / g.std() * len(g) ** .5:+.1f}")
    return f"  {nm}: " + " | ".join(o)


def scan(path):
    d = pd.read_pickle(path)
    T1, T2 = (d.e1 - d.d0) / 365, (d.e2 - d.d0) / 365
    d["v1"], d["v2"] = ((d.cb1 + d.ca1 + d.pb1 + d.pa1) / 2 / (.8 * d.p0 * np.sqrt(T1))), ((d.cb2 + d.ca2 + d.pb2 + d.pa2) / 2 / (.8 * d.p0 * np.sqrt(T2)))
    n1, n2 = d.e1 - d.d0, d.e2 - d.d0
    d["slope"] = (d.v2 - d.v1) / (n2 - n1)
    d["iv30"] = np.sqrt(np.where(n1 >= 30, d.v1 ** 2, (d.v1 ** 2 * n1 * (n2 - 30) + d.v2 ** 2 * n2 * (30 - n1)).clip(0) / (n2 - n1) / 30))
    d["wk"] = d.d0 // 7
    d["sp"] = ((d.ca1 - d.cb1) + (d.ca2 - d.cb2)) / (d.ca2 - d.cb1).clip(.01)
    print(f"{len(d)} إعلاناً · الأجلُ الأوّلُ بعد {n1.median():.0f} يوماً (وسيط) والثاني بعد {n2.median():.0f} · الأعمدة 2019–21 | 2022–23 | منذ 2024")
    hot, back = d.iv30 / d.rv >= 1.25, d.slope <= -.00406
    F = {"كلُّ الإعلانات": pd.Series(True, index=d.index), "التقلّبُ 1.25 فأكثر": hot, "الميلُ وحدَه": back, "الشرطان": hot & back, "الشرطان والأجلُ الأوّلُ دون 10 أيّام": hot & back & (n1 < 10),
         "الشرطان وأضيقُ خُمسٍ فارقاً": hot & back & (d.sp <= d.sp.quantile(.2)), "الشرطان وأشدُّ خُمسٍ ميلاً": hot & back & (d.slope <= d.slope.quantile(.2)), "أضيقُ خُمسٍ فارقاً": d.sp <= d.sp.quantile(.2)}
    for nm, buy, sell, mid0, mid1 in (("كولان", d.ca2 - d.cb1, d.xcb2 - d.xca1, (d.ca2 + d.cb2 - d.ca1 - d.cb1) / 2, (d.xca2 + d.xcb2 - d.xca1 - d.xcb1) / 2),
                                      ("بوتان", d.pa2 - d.pb1, d.xpb2 - d.xpa1, (d.pa2 + d.pb2 - d.pa1 - d.pb1) / 2, (d.xpa2 + d.xpb2 - d.xpa1 - d.xpb1) / 2)):
        ok = (buy > .05) & (mid0 > .05)
        r, m = (100 * sell.clip(lower=0) - FEE) / (100 * buy + FEE) - 1, mid1 / mid0 - 1
        r0 = (100 * mid1.clip(lower=0) - FEE) / (100 * mid0 + FEE) - 1
        print(f"══ {nm} · ثمنُه الوسيط {100 * buy[ok].median():.0f}$ · ما هو دون 245$ {100 * (100 * buy[ok] < 245).mean():.0f}٪")
        for k, f in F.items():
            f = f & ok
            print(line(k + " — بالعرض والطلب", r[f], d.d0[f], d.wk[f]))
            print(line("    والسعرُ الأوسطُ بعمولته", r0[f], d.d0[f], d.wk[f]))


if __name__ == "__main__":
    build(*sys.argv[2:]) if sys.argv[1] == "build" else scan(sys.argv[2])

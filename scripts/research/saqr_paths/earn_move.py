"""‏H208 — ليلةُ إعلان الأرباح: أيُشترى الكولُ والبوتُ معاً حين يسعّر السوقُ حركةً أصغرَ ممّا اعتاده السهم، أو يُباعان بخسارةٍ محدودةٍ حين يسعّرها أكبر؟

بالعرض والطلب الحقيقيّين لـ1,302 اسم (‏post-no-preference/options وearnings على DoltHub، ‏CC BY-SA 4.0): الدخولُ في آخر لقطةٍ قبل الإعلان والخروجُ في أوّل لقطةٍ بعده.

    PYTHONPATH=<duckdb> python earn_move.py build <q.db> <up.db> <earnings_calendar.csv> <em.pkl>
    PYTHONPATH=<duckdb> python earn_move.py scan <em.pkl>
"""
import sys

import numpy as np
import pandas as pd


def build(qdb, udb, cal, out):
    import duckdb
    c = duckdb.connect()
    c.execute("set threads=3; set memory_limit='7GB'; set enable_progress_bar=false; set preserve_insertion_order=false")
    c.execute(f"attach '{qdb}' as z (read_only); attach '{udb}' as u (read_only)")
    k = pd.read_csv(cal).rename(columns={"act_symbol": "s"})
    k["d"] = (pd.to_datetime(k.date) - pd.Timestamp("1970-01-01")).dt.days
    px = c.execute("select s, dd, px from u.sp where px > 0 order by s, dd").df()
    G = {s: (x.dd.values, x.px.values) for s, x in px.groupby("s")}
    rows = []
    for s, z in k[k.s.isin(set(G))].sort_values(["s", "d"]).groupby("s"):
        t, p = G[s]
        past = []
        for d, w in zip(z.d.values, z.when.astype(str).values):
            if w[:5] not in ("After", "Befor"):
                continue
            i = np.searchsorted(t, d if w[0] == "B" else d + 1) - 1
            j = i + 1
            if i < 5 or j >= len(t) or t[j] - t[i] > 4:
                continue
            r = p[j] / p[i] - 1
            if abs(r) > .6:
                continue
            rows.append((s, int(t[i]), int(t[j]), p[i], p[j], r, np.mean(np.abs(past[-8:])) if len(past) >= 4 else np.nan, int(t[i - 5])))
            past.append(r)
    ev = pd.DataFrame(rows, columns=["s", "d0", "d1", "p0", "p1", "r", "hist", "dm"])
    c.register("evp", ev)
    c.execute("create temp table ev as select * from evp")
    c.execute("create temp table a as select e.s, e.d0, e.d1, e.p0, q.ee, q.k, q.c, q.b, q.a from z.q q join ev e on q.s = e.s and q.dd = e.d0 where q.ee > e.d1 and q.ee - e.d0 <= 45 and q.a >= q.b and q.a > 0 and abs(ln(q.k / e.p0)) < .35")
    c.execute("create temp table a1 as select a.* from a join (select s, d0, min(ee) ee from a group by 1, 2) m using (s, d0, ee)")
    c.execute("create temp table b1 as select a1.*, q.b b1, q.a a1 from a1 join z.q q on q.s = a1.s and q.dd = a1.d1 and q.ee = a1.ee and q.k = a1.k and q.c = a1.c where q.a >= q.b")
    c.execute("""create temp table st as select x.s, x.d0, x.ee, x.k, x.a + y.a ask, x.b + y.b bid, x.b1 + y.b1 bid1, x.a1 + y.a1 ask1, x.a ca, y.a pa, x.b1 cb1, y.b1 pb1,
                 row_number() over (partition by x.s, x.d0 order by abs(x.k - x.p0)) n from b1 x join b1 y on x.s = y.s and x.d0 = y.d0 and x.k = y.k and x.c and not y.c where x.b > 0 and y.b > 0""")
    # جناحان على بُعد مثل ثمن الجهتين: للبيع بخسارةٍ محدودة
    c.execute("""create temp table w as select t.s, t.d0, b.c, b.k wk, b.a wa, b.b1 wb1, row_number() over (partition by t.s, t.d0, b.c order by abs(b.k - (t.k + (case when b.c then 1 else -1 end) * (t.ask + t.bid) / 2))) n
                 from st t join b1 b on b.s = t.s and b.d0 = t.d0 and t.n = 1 and ((b.c and b.k > t.k) or (not b.c and b.k < t.k))""")
    d = c.execute("""select e.*, t.ee, t.k, t.ask, t.bid, t.bid1, t.ask1, t.ca, t.pa, t.cb1, t.pb1, u.wk uk, u.wa ua, u.wb1 ub1, l.wk lk, l.wa la, l.wb1 lb1
                     from ev e join st t on t.s = e.s and t.d0 = e.d0 and t.n = 1 left join w u on u.s = e.s and u.d0 = e.d0 and u.c and u.n = 1 left join w l on l.s = e.s and l.d0 = e.d0 and not l.c and l.n = 1""").df()
    d.to_pickle(out)
    print(len(ev), len(d))


def scan(path):
    d = pd.read_pickle(path)
    d = d[abs(np.log(d.k / d.p0)) < .04].copy()
    d["im"] = (d.ask + d.bid) / 2 / d.p0                                                          # ما يسعّره السوق إلى الأجل
    d["dte"] = d.ee - d.d0
    d["spr"] = (d.ask - d.bid) / (d.ask + d.bid) * 2
    d["ratio"] = d["hist"] / d.im
    fee = 2.29 * 2 / 100
    d["buy"] = (d.bid1 - fee) / (d.ask + fee) - 1
    cr = d.bid - d.ua - d.la
    risk = np.maximum(d.uk - d.k, d.k - d.lk) - cr + 2 * fee
    d["sell"] = ((cr - (d.ask1 - d.ub1 - d.lb1)).clip(-np.maximum(d.uk - d.k, d.k - d.lk), None) - 2 * fee) / risk
    d.loc[(risk <= .05) | (cr <= 0), "sell"] = np.nan
    print(f"{len(d)} إعلاناً · الأجل الوسيط {d.dte.median():.0f} يوماً · الفارق الوسيط {100 * d.spr.median():.0f}٪")

    def line(nm, m):
        z = d[m]
        o = []
        for a, b in ((0, 18993), (18993, 19723), (19723, 99999)):
            y = z[(z.d0 >= a) & (z.d0 < b)]
            o.append(" ".join(f"{k} {y[k].notna().sum()} نجح {100 * (y[k].dropna() > 0).mean():.0f}٪ {100 * y[k].mean():+.1f}٪" for k in ("buy", "sell")) if len(y) >= 20 else "—")
        t = []
        for k in ("buy", "sell"):
            g = z[k].groupby(z.d0 // 7).mean().dropna()
            t.append(f"{g.mean() / g.std() * len(g) ** .5:+.1f}" if len(g) > 5 else "—")
        print(f"{nm}: " + " | ".join(o) + " | t " + " ".join(t))
    line("الكلّ", d.ask > 0)
    line("فارقٌ ≤ 6٪", d.spr <= .06)
    for cap, sp in ((99, .10), (99, .05), (4, .15)):
        m = (d.spr <= sp) & (d.ask <= cap)
        q = d[m].ratio.quantile([.1, .2, .5, .8, .9]).values
        print(f"— الثمن حتى {cap}$ والفارق حتى {sp:.0%} · نسبةُ المعتاد إلى المسعَّر {np.round(q, 2)}")
        line("  المعتادُ أعلى بكثير (أعلى عُشر)", m & (d.ratio >= q[4]))
        line("  أعلى خُمس", m & (d.ratio >= q[3]))
        line("  الوسط", m & (d.ratio > q[1]) & (d.ratio < q[3]))
        line("  أدنى خُمس", m & (d.ratio <= q[1]))
        line("  أدنى عُشر", m & (d.ratio <= q[0]))
        line("  أجلٌ ≤ 14 يوماً", m & (d.dte <= 14))
        line("  أجلٌ ≤ 14 وأعلى خُمس", m & (d.dte <= 14) & (d.ratio >= q[3]))


if __name__ == "__main__":
    build(*sys.argv[2:6]) if sys.argv[1] == "build" else scan(sys.argv[2])

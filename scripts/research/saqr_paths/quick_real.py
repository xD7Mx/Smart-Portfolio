"""فكرةُ المالك (2026-12-24) على أسعارٍ فعليّة منذ 2019: عقدُ شركةٍ بـ50 إلى 240$، خارجَ السعر 2–9٪، يُشترى بسعر العرض عند الإغلاق ويُباع بسعر الطلب بعد جلسةٍ أو اثنتين أو ثلاث.

الأيّام: كلُّها، أو أيّامُ ارتداد السوق كصفقات المنافس؛ ثمّ شرطُ ضيق الفرق، وشرطُ صعود السهم نفسِه. الأسعارُ من ‏post-no-preference/options على DoltHub (‏CC BY-SA 4.0).
    PYTHONPATH=<duckdb> python3 scripts/research/saqr_paths/quick_real.py <q.db>
"""
import datetime as dt
import json
import os
import sys

import duckdb
import numpy as np
import pandas as pd

HERE, FEE = os.path.dirname(os.path.abspath(__file__)), 4.58
SP = """select s,dd,arg_min(k+cm-pm,abs(cm-pm)) u from (select s,dd,ee,k,max(case when c then (a+b)/2 end) cm,max(case when not c then (a+b)/2 end) pm
 from z.q where a>0 and ee-dd between 5 and 40 group by 1,2,3,4 having cm is not null and pm is not null) group by 1,2"""
OTM = "(q.k/sp.u-1)*(case when q.c then 1 else -1 end)"


def main():
    r = json.load(open(os.path.join(HERE, "data", "daily", "SPY.json")))["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    d = pd.DataFrame(dict(dd=[(dt.datetime.fromtimestamp(t, dt.timezone.utc).date() - dt.date(1970, 1, 1)).days for t in r["timestamp"]], hi=q["high"], lo=q["low"], cl=q["close"])).dropna().reset_index(drop=True)
    d["i"], d["ch"], d["up"], d["dn"], d["ma"] = np.arange(len(d)), d.cl / d.cl.shift() - 1, d.cl / d.lo - 1, d.lo / d.cl.shift() - 1, d.cl / d.cl.rolling(200).mean() - 1
    c = duckdb.connect()
    c.execute(f"set threads=3; set memory_limit='6GB'; set enable_progress_bar=false; attach '{sys.argv[1]}' as z (read_only)")
    c.register("cal", d[["dd", "i"]])
    c.execute("create temp table sp as " + SP)
    c.execute(f"create temp table e as select q.s,q.dd,q.ee,q.k,q.c,q.a,q.b,sp.u from z.q q join sp using(s,dd) where q.a between .5 and 2.4 and q.b>=.8*q.a and q.ee-q.dd between 5 and 30 and {OTM} between .02 and .09")
    D = {"كلُّ يوم": lambda t: t.dd > 0, "ارتدّ السوقُ 0.5٪ من قاعه": lambda t: t.up >= .005, "انعكاسٌ صاعد (نزل 0.5٪ ثمّ أغلق رابحاً)": lambda t: (t.dn <= -.005) & (t.ch > 0), "صعد السوقُ 1٪": lambda t: t.ch >= .01, "هبط السوقُ 1٪": lambda t: t.ch <= -.01}
    X = {"": lambda t: t.dd > 0, " · فرقٌ ≤5٪": lambda t: t.b >= .95 * t.a, " · فرقٌ ≤5٪ والسهمُ تحرّك 2٪ مع العقد": lambda t: (t.b >= .95 * t.a) & (t.mv >= .02), " · فرقٌ ≤5٪ والسهمُ تحرّك 2٪ عكسَه": lambda t: (t.b >= .95 * t.a) & (t.mv <= -.02)}
    for h in (1, 2, 3):
        t = c.execute(f"""select e.*,x.b bx,p0.u u0 from e join cal a on a.dd=e.dd join cal b on b.i=a.i+{h} join z.q x on x.s=e.s and x.ee=e.ee and x.k=e.k and x.c=e.c and x.dd=b.dd
            join cal p on p.i=a.i-1 left join sp p0 on p0.s=e.s and p0.dd=p.dd""").df().merge(d, on="dd")
        t["r"] = (100 * (t.bx - t.a) - FEE) / (100 * t.a)
        t["mv"] = (t.u / t.u0 - 1).where(lambda v: v.abs() < .4) * np.where(t.c, 1, -1)
        for call in (True, False):
            print("══", "كول" if call else "بوت", f"· يُباع بعد {h} جلسة")
            for dn, f in D.items():
                for xn, g in X.items():
                    v = t[(t.c == call) & f(t) & g(t)]
                    w = v.groupby("dd").r.mean()
                    if len(w) < 30:
                        continue
                    y = 1970 + w.index / 365.25
                    print(f"  {dn}{xn}: {len(v)} على {len(w)} يوماً · نجح {100 * (v.r > 0).mean():.0f}% · بلغ +30٪ {100 * (v.r >= .3).mean():.0f}% · يوميّاً {100 * w.mean():+.1f}% (t {w.mean() / w.std() * len(w) ** .5:+.1f}) · قبل 2023 {100 * w[y < 2023].mean():+.0f} ومنذها {100 * w[y >= 2023].mean():+.0f}")


main()

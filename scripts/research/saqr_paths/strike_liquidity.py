"""‏H025 — سيولةُ العقود عند كلّ سعر (‏GEX، من شاشة منافسَين): هل تختار الجهة؟ وهل تقول متى لا يُشترى عقدٌ قصير؟

القراءة: (جاما الكول × عقودُه القائمة − جاما البوت × عقودُه القائمة) ÷ مجموعهما، لعقود 1–10 أيّامٍ ضمن 2.5٪ من السعر، عند إغلاق كلّ يوم.
المقياس: كولٌ وبوتٌ عند السعر لغدٍ بعرض البيع المسجَّل، يُحسمان بإغلاق الغد: ربحُ الاثنين معاً يقيس هل ثمنُ الحركة أغلى منها، أيّاً كانت الجهة.
البيانات: ‏Philipp D. Dubach، ‏Historic Options Dataset، رخصة MIT (نسخةُ github.com/anahatsingh-ui/options-dataset-hist) — لا تُحفظ في المستودع.

    HIST=<مجلّد البيانات> python3 strike_liquidity.py            (نحو دقيقة)
"""
import os

import duckdb
import numpy as np

D, c = os.environ["HIST"], duckdb.connect()
c.execute("set threads=2")
for s in ("spy", "qqq"):
    p = c.execute(f"select date[:10] d, close S from '{D}/{s}/underlying_prices.parquet' where date>='2016' order by 1").df().drop_duplicates("d")
    p["n"], p["Sn"] = p.d.shift(-1), p.S.shift(-1)
    c.register("p", p)
    c.execute(f"""create or replace temp table o as select date[:10] d, strike k, upper(type[:1]) t, expiration[:10] e, datediff('day',cast(date as date),cast(expiration as date)) m,
                  bid b, ask a, open_interest*gamma g from read_parquet('{D}/{s}/options_20*.parquet') where date[:4]>='2016' and datediff('day',cast(date as date),cast(expiration as date)) between 1 and 10""")
    q = c.execute("""select o.d,(sum(case when t='C' then g else 0 end)-sum(case when t='P' then g else 0 end))/sum(g) r from o join p on o.d=p.d where abs(k/S-1)<=.025 group by 1""").df()
    z = c.execute("""select o.d,p.S,p.Sn,k,max(case when t='C' then a end) ca,max(case when t='P' then a end) pa from o join p on o.d=p.d and o.e=p.n where abs(k/p.S-1)<.006 group by 1,2,3,4""").df().dropna()
    z = z[(z.ca > 0) & (z.pa > 0)]
    z["x"] = abs(z.k / z.S - 1)
    z = z.sort_values(["d", "x"]).drop_duplicates("d").merge(q, on="d")
    z["q"] = abs(z.Sn - z.k) / (z.ca + z.pa) - 1
    print(s.upper(), len(z), "يوماً")
    for lo, hi in ((-1, -.15), (-.15, .1), (.1, .3), (.3, 1.01)):
        o = []
        for w in (z.d < "2020", (z.d >= "2020") & (z.d < "2022-11"), z.d >= "2022-11"):
            y = z.q[w & (z.r >= lo) & (z.r < hi)]
            o.append(f"{len(y):3d} {100 * y.mean():+4.0f}٪ t{y.mean() / y.std() * np.sqrt(len(y)):+.1f} نجح {100 * (y > 0).mean():.0f}٪")
        print(f"  القراءة {lo:+.2f} إلى {min(hi, 1):+.2f}:  " + " | ".join(o))

"""‏H206 — السهمُ يتحرّك 2٪ فأكثر وتقلّبُه المسعَّر يهبط أو يصعد في يومه: أيربح شراءُ عقده في جهته؟ بالعرض والطلب الحقيقيّين لنحو 1,300 سهم منذ 2019.

ظهر على شموع الساعة لـ46 سهماً (‏flow_iv.py) أنّ الكولَ يربح في خمس سنواتٍ متى صعد السهمُ وهبط تقلّبُه، والعقدُ محسوبٌ والأسهمُ مختارةٌ من رابحات اليوم. فهنا كلُّ
الأسهم وكلُّ الأسعار مقروءة: سعرُ السهم من تساوي الكول والبوت في عقوده نفسِها، والعقدُ خارجَ السعر 3٪ لأقرب أجلٍ إلى شهر، شراءً بالعرض وبيعاً بالطلب بعد لقطةٍ
وثلاثٍ وخمس، أو عند الضعف. المصدر: ‏post-no-preference/options على DoltHub (‏CC BY-SA 4.0، https://www.dolthub.com/repositories/post-no-preference/options).

    python move_iv.py build <q.db> <up.db>   ·   python move_iv.py scan <up.db>
"""
import sys

import duckdb
import numpy as np

SET = "set threads=3; set memory_limit='7GB'; set enable_progress_bar=false; set preserve_insertion_order=false"


def build(src, out):
    c = duckdb.connect(out)
    c.execute(SET)
    c.execute(f"attach '{src}' as z (read_only)")
    c.execute("create or replace table sp(s varchar, dd integer, px float, gap float)")
    lo, hi = c.execute("select min(dd)//91, max(dd)//91 from z.q").fetchone()
    for g in range(lo, hi + 1):
        c.execute(f"""insert into sp
        with m as (select s,dd,ee,k,max(case when c then (a+b)/2 end) x,max(case when not c then (a+b)/2 end) y from z.q where dd>={g*91} and dd<{g*91+91} and a>0 and ee-dd between 10 and 70 group by 1,2,3,4),
        n as (select *, row_number() over (partition by s,dd order by abs(x-y), ee) r from m where x is not null and y is not null)
        select s,dd,median(k+x-y),max(abs(x-y)) from n where r<=3 group by 1,2""")
    c.execute("""create or replace table ev as
     with a as (select sp.s,sp.dd,px,(vc+vp)/2 v, lag(px) over w p0, lag(sp.dd) over w d0, lag((vc+vp)/2) over w v0, lag(px,5) over w p5, lead(px) over w n1, lead(px,3) over w n3, lead(sp.dd) over w dn1, lead(sp.dd,3) over w dn3
       from sp join z.cw using(s,dd) window w as (partition by sp.s order by sp.dd))
     select s,dd,px,v,px/p0-1 r, v/v0-1 dv, p0/p5-1 r5, dd-d0 gp, case when dn1-dd<=4 then n1/px-1 end f1, case when dn3-dd<=8 then n3/px-1 end f3 from a
     where dd-d0<=4 and px>5 and v>.05 and v0>.05 and abs(px/p0-1)<.35 and abs(px/p0-1)>=.0""")
    c.execute("create or replace table big as select * from ev where abs(r)>=.02")
    # العقد: خارجَ السعر 3٪ في الجهة، أقربُ أجلٍ إلى 30 يوماً (20 فأكثر)
    c.execute("""create or replace table op as
     with j as (select e.s,e.dd,e.r>0 c,q.ee,q.k,q.b,q.a, row_number() over (partition by e.s,e.dd order by abs(q.ee-e.dd-30), abs(q.k/(e.px*(1+.03*sign(e.r)))-1)) n
       from big e join z.q q on q.s=e.s and q.dd=e.dd and q.c=(e.r>0) where q.ee-e.dd between 20 and 50 and q.a>0 and abs(q.k/(e.px*(1+.03*sign(e.r)))-1)<.03)
     select * exclude n from j where n=1""")
    c.execute("""create or replace table pt as
     select o.s,o.dd,q.dd d2,q.b b2,q.a a2 from op o join z.q q on q.s=o.s and q.ee=o.ee and q.k=o.k and q.c=o.c and q.dd>o.dd and q.dd<=o.dd+18""")


c = duckdb.connect(sys.argv[2], read_only=True) if sys.argv[1] == "scan" else None
if sys.argv[1] == "build":
    build(*sys.argv[2:4])
    sys.exit()
c.execute("set threads=3")
d = c.execute("""with w as (select p.*, row_number() over (partition by s,dd order by d2) n from pt p),
 x as (select s,dd, max(case when n=1 then b2 end) b1, max(case when n=2 then b2 end) bb2, max(case when n=3 then b2 end) b3, max(case when n=5 then b2 end) b5, max(b2) mx, max_by(b2,d2) bl, min(d2) dn from w group by 1,2),
 h as (select p.s,p.dd,min(p.d2) dh, min_by(p.b2,p.d2) bh from pt p join op o using(s,dd) where p.b2>=2*o.a+.05 group by 1,2)
 select b.*, o.k,o.b,o.a,o.ee, x.b1,x.b3,x.b5,x.bl,x.dn,h.bh from big b join op o using(s,dd) join x using(s,dd) left join h using(s,dd) where o.b>0""").df()
d["sp"] = (d.a - d.b) / ((d.a + d.b) / 2)
FEE = .0229
HOT = set("AAPL NVDA TSLA AMD META MSFT AMZN GOOGL NFLX ORCL AVGO PLTR COIN MSTR SMCI MU INTC BABA NIO SOFI UBER SHOP CRM ADBE DIS BA JPM XOM SNOW ARM HOOD RIVN LULU COST WMT PYPL TSM  QCOM MRVL DELL CRWD PANW APP RDDT RKLB ASTS IONQ QBTS RGTI OKLO IREN CRWV NBIS CVNA AFRM UPST DKNG GME LLY UNH NKE ROKU ENPH FSLR CLSK MARA RIOT LRCX AMAT HIMS SMR VST CEG GEV NOW NET DDOG  TTD ABNB F BAC C GS CAT FCX TGT ZM LMND SOUN BBAI AI CELH TEM".split())


def rep(nm,m,ex=("b1","b3","b5","x2")):
    z=d[m]; o=[]
    for lab,a,b in (("19-21",0,18993),("22",18993,19358),("23",19358,19723),("24",19723,20089),("25",20089,20454),("26",20454,99999)):
        y=z[(z.dd>=a)&(z.dd<b)]
        if len(y)<30: continue
        r=[]
        for e in ex:
            v=(y.bh.fillna(y.bl) if e=="x2" else y[e]).clip(lower=0); q=((v-FEE)/(y.a+FEE)-1).clip(lower=-1); r.append(f"{100*q.mean():+.0f}")
        o.append(f"{lab}({len(y)}) "+"/".join(r))
    ts=[]
    for e in ex:
        v=(z.bh.fillna(z.bl) if e=="x2" else z[e]).clip(lower=0); q=((v-FEE)/(z.a+FEE)-1).clip(lower=-1); g=q.groupby(z.dd).mean().dropna(); ts.append(f"{g.mean()/g.std()*len(g)**.5:+.1f}")
    f=[z[k].groupby(z.dd).mean().dropna()*np.sign(z.r.iloc[0]) for k in ("f1","f3")]
    print(f"{nm}: "+" | ".join(o)+" | t "+" ".join(ts)+" | سهم "+" ".join(f"{100*g.mean():+.2f}%(t{g.mean()/g.std()*len(g)**.5:+.1f})" for g in f))
hot=d.s.isin(HOT)
for nm,m in (("كلُّ الأسهم ≤3.5$ فرق≤15٪",(d.a<=3.5)&(d.sp<=.15)&(d.a>=.3)),("أسهمُ الرادار ≤3.5$ فرق≤15٪",hot&(d.a<=3.5)&(d.sp<=.15)&(d.a>=.3)),("أسهمُ الرادار أيُّ سعر فرق≤6٪",hot&(d.sp<=.06)),("كلُّ الأسهم فرق≤5٪",(d.sp<=.05)),("كلُّ الأسهم فرق≤3٪",(d.sp<=.03))):
    for side,s in (("كول",d.r>0),("بوت",d.r<0)):
        b=m&s; q=np.nanpercentile(d[b].dv,(20,80))
        print("—",nm,side); rep("الكلّ",b); rep("تقلّبٌ هابط",b&(d.dv<=q[0])); rep("تقلّبٌ صاعد",b&(d.dv>=q[1]))
        for a,z in ((.04,.07),(.07,.35)): rep(f"هابط وحركةٌ {a:g}-{z:g}",b&(d.dv<=q[0])&(d.r.abs()>=a)&(d.r.abs()<z))

"""‏H165–H171 — أفكارُ الوكلاء على أسعار العقود الفعليّة (شراءٌ بالعرض وبيعٌ بالطلب، وإمساكٌ إلى الانتهاء): SPY والقطاعات، والشركات أيّامَ الذعر، وكلفةُ الاقتراض، وبيعُ البوت، والسهمُ الساكن.

الأسعارُ من ‏post-no-preference/options على DoltHub (‏CC BY-SA 4.0، 2019–2026) في قاعدةٍ محلّيّة. وتقسيمُ الأسهم غيرُ معدَّلٍ فيها، فالحكمُ بالنسبة لا بمتوسّط الدولار.

    PYTHONPATH=<duckdb> python3 scripts/research/saqr_paths/agents_real_prices.py <q.db> funds|panic|borrow
"""
import datetime as dt
import json
import os
import sys
import time

import duckdb
import numpy as np
import pandas as pd

HERE, DB, PART = os.path.dirname(os.path.abspath(__file__)), sys.argv[1], sys.argv[2]


def funds():
    import agents_short_calls as G
    yr, com, C, RS, V, up, hi20, r1, n = G.yr, G.com, G.C, G.RS, G.V, G.up, G.hi20, G.r1, G.n
    c=duckdb.connect(DB,read_only=True); c.execute("set threads=2; set memory_limit='2500MB'")
    E0=dt.date(1970,1,1); num=np.array([(d-E0).days for d in com]); ix={x:i for i,x in enumerate(num)}
    sy=("SPY","XLK","XLF","XLE","XLV","XLI","XLU","XLP","XLB","XLY","DIA","KRE")
    q=c.execute(f"""with m as (select s,dd,ee,k,max(case when c then (a+b)/2 end) cm,max(case when not c then (a+b)/2 end) pm from q where s in {sy} and a>0 group by 1,2,3,4 having cm is not null and pm is not null),
    sp as (select s,dd,arg_min(k+cm-pm,abs(cm-pm)+(ee-dd)*1e-6) u from m group by 1,2)
    select q.s,q.dd,q.ee,q.k,q.c,q.b,q.a,sp.u from q join sp using(s,dd) where q.s in {sy} and q.ee-q.dd between 9 and 20 and q.a>0""").df()
    sp=q.drop_duplicates(["s","dd"]).set_index(["s","dd"]).u.to_dict()
    q["ee0"]=q.ee; q["z"]=np.log(q.k/q.u)
    # إغلاقُ يوم الانتهاء: آخرُ يومٍ مقروءٍ حتى الانتهاء (والمصدرُ لا يحفظ كلَّ يوم) — ولـSPY إغلاقُه الفعليّ
    spy=dict(zip(num,C["SPY"]));
    def end(s,e):
        if s=="SPY":
            for j in range(4):
                if e-j in spy: return spy[e-j]
            return np.nan
        return next((sp[(s,e-j)] for j in range(3) if (s,e-j) in sp),np.nan)
    q["SE"]=[end(s,e) for s,e in zip(q.s,q.ee)]
    q["i"]=q.dd.map(ix); q=q[q.i.notna()&q.SE.notna()]; q["i"]=q.i.astype(int)
    q["r"]=np.where(q.c,q.SE-q.k,q.k-q.SE).clip(0); q["pl"]=100*q.r-100*q.a-2.29*(1+(q.r>0)); q["cost"]=100*q.a+2.29; q["ret"]=q.pl/q.cost
    def show(nm,days,call,off,syms,cap=1e9):
        t=q[q.i.isin(np.where(days)[0])&(q.c==call)&q.s.isin(syms)].copy(); t["g"]=(t.z-off if call else t.z+off).abs()
        t=t.sort_values("g").drop_duplicates(["s","dd"]); t=t[(t.g<.012)&(t.cost<=cap)]
        if len(t)<8: print(f"  {nm}: {len(t)} فقط"); return
        w=t.groupby("dd").ret.mean(); y=yr[t.i]
        print(f"  {nm}: {len(t)} على {len(w)} يوماً · ثمن {t.cost.median():.0f}$ · نجح {100*(t.pl>0).mean():.0f}% · {t.pl.mean():+.1f}$ · {100*t.ret.mean():+.0f}% (t الأيام {w.mean()/w.std()*len(w)**.5:+.1f}) · 19-22 {100*t.ret[y<2023].mean():+.0f}% 23-26 {100*t.ret[y>=2023].mean():+.0f}%")
    sec=[x for x in sy if x!="SPY"]; allv=np.ones(n,bool)
    two=(RS["QQQ"]<25)&(np.r_[99,RS["QQQ"][:-1]]<25); lo10=np.array([i>=9 and C["QQQ"][i]<=C["QQQ"][i-9:i+1].min()+1e-9 for i in range(n)]); strong=hi20["SPY"]&(up["SPY"]>0)
    dn=lambda s,k:np.array([i>=k and all(r1[s][i-j]<0 for j in range(k)) for i in range(n)])
    for nm,g,cap in (("SPY",["SPY"],1e9),("القطاعات بثمن ≤95$",sec,95)):
        print("══",nm)
        for t,d in (("كلُّ الأيام",allv),("ليلةُ قوّة",strong),("ليلةُ قوّة وVIX −5٪",strong&(np.r_[0,V[1:]/V[:-1]-1]<=-.05)),("ارتداد أ3",((up["QQQ"]>0)&two)|((up["QQQ"]<=0)&(RS["QQQ"]<10))),("ذعر ب1",(V>30)&lo10&(RS["QQQ"]<5)),("VIX>30 وRSI<10",(V>30)&(RS["QQQ"]<10)),("VIX>30",V>30),("ثلاثةُ هبوطٍ فوق 200",dn("SPY",3)&(up["SPY"]>0))):
            show("كول 1٪ "+t,d,True,.01,g,cap)
        show("بوت 2٪ بعد خميس/جمعة هابط",(np.array([x.weekday() for x in com])>=3)&(np.exp(r1["SPY"])-1<=-.015)&(up["SPY"]>0)&(V<25),False,.02,g,cap); show("بوت 2٪ كلُّ الأيام",allv,False,.02,g,cap)


def panic():
    t0=time.time(); H=os.path.join(HERE,"data","daily",""); E0=dt.date(1970,1,1)
    r=json.load(open(H+"VIX.json"))["chart"]["result"][0]
    vix=pd.DataFrame([((dt.datetime.utcfromtimestamp(t).date()-E0).days,x) for t,x in zip(r["timestamp"],r["indicators"]["quote"][0]["close"]) if x],columns=["dd","vix"])
    c=duckdb.connect(DB,read_only=True); c.execute("set threads=2; set memory_limit='4000MB'; set enable_progress_bar=false")
    c.register("vx",vix)
    Q="""with d as (select dd from vx where {cond} and dd between 17936 and 20809),
    m as (select q.s,q.dd,q.ee,q.k,max(case when c then (a+b)/2 end) cm,max(case when not c then (a+b)/2 end) pm from q join d using(dd) where a>0 and ee-dd between 9 and 20 group by 1,2,3,4 having cm is not null and pm is not null),
    sp as (select s,dd,arg_min(k+cm-pm,abs(cm-pm)) u from m group by 1,2)
    select q.s,q.dd,q.ee,q.k,q.a,q.b,sp.u from q join sp on q.s=sp.s and q.dd=sp.dd where q.c and q.ee-q.dd between 9 and 20 and q.a between .10 and .93 and q.b>0 and q.b>=.6*q.a and q.k/sp.u-1 between {lo} and {hi}"""
    END="""select s,dd,arg_min(k+cm-pm,abs(cm-pm)) u from (select s,dd,k,max(case when c then (a+b)/2 end) cm,max(case when not c then (a+b)/2 end) pm from q where a>0 and ee-dd<=45 group by 1,2,3,ee having cm is not null and pm is not null) group by 1,2"""
    c.execute("create temp table fin as "+END); print("fin",round(time.time()-t0))
    def show(nm,cond,lo,hi):
        t=c.execute(Q.format(cond=cond,lo=lo,hi=hi)).df()
        if not len(t): print(nm,"لا شيء"); return
        c.register("tt",t); u=c.execute("select tt.*,f.u ue,f.dd fd from tt join fin f on f.s=tt.s and f.dd between tt.ee-3 and tt.ee qualify row_number() over(partition by tt.s,tt.dd,tt.ee,tt.k order by f.dd desc)=1").df()
        miss=1-len(u)/len(t); u=u.sort_values("k").drop_duplicates(["s","dd"]); v=(u.ue-u.k).clip(lower=0); u["cost"]=100*u.a+2.29; u["pl"]=100*v-2.29*(v>0)-u.cost; u["ret"]=(u.pl/u.cost).clip(upper=20); u["y"]=(1970+u.dd/365.2425).astype(int)
        w=u.groupby("dd").ret.mean(); print(f"{nm}: {len(u)} عقداً على {len(w)} يوماً · ثمن {u.cost.median():.0f}$ · نجح {100*(u.pl>0).mean():.0f}% · {u.pl.mean():+.1f}$ · {100*u.ret.mean():+.0f}% · الأيامُ الرابحة {100*(w>0).mean():.0f}% · بالسنة "+" ".join(f"{y}:{100*g.ret.mean():+.0f}%({g.dd.nunique()}ي)" for y,g in u.groupby('y'))+f" · بلا سعر نهاية {100*miss:.0f}%")
    for lo,hi in ((-.01,.03),(.03,.08),(.08,.15)):
        show(f"كول {100*lo:.0f} إلى {100*hi:.0f}٪ · VIX>30","vix>30",lo,hi)
    show("كول 3–8٪ · VIX 25–30","vix between 25 and 30",.03,.08); show("كول 3–8٪ · VIX<20 (عيّنة: أيّامُ الثلاثاء)","vix<20 and dd%7=5 and dd%4=1",.03,.08)


def borrow():
    t0=time.time(); c=duckdb.connect(DB,read_only=True); c.execute("set threads=2; set memory_limit='4000MB'; set enable_progress_bar=false")
    c.execute("""create temp table m as select s,dd,ee,k,max(case when c then a end) ca,max(case when c then b end) cb,max(case when not c then a end) pa,max(case when not c then b end) pb from q where a>0 and ee-dd between 0 and 45 group by 1,2,3,4 having ca is not null and pa is not null""")
    c.execute("create temp table fin as select s,dd,arg_min(k+(ca+cb-pa-pb)/2,abs(ca+cb-pa-pb)+(ee-dd)*1e-4) u from m group by 1,2")
    # كلفةُ الاقتراض الضمنيّة: كم ينقص السعرُ الآجلُ عن الحاضر في السنة، من أجلين — الأقربُ والأبعد
    c.execute("""create temp table fw as select s,dd,ee,arg_min(k+(ca+cb-pa-pb)/2,abs(ca+cb-pa-pb)) f from m where ee-dd>=9 group by 1,2,3""")
    c.execute("""create temp table bo as select s,dd,-(ln(max_by(f,ee)/min_by(f,ee)))*365/(max(ee)-min(ee)) br from fw group by 1,2 having max(ee)-min(ee)>=7""")
    c.execute("""create temp table px as select f.s,f.dd,f.u,lag(f.u) over w u1,lag(f.dd) over w d1,avg(f.u) over (partition by f.s order by f.dd rows between 49 preceding and current row) m50,count(*) over (partition by f.s order by f.dd rows between 49 preceding and current row) n50,
     b.br,avg(b.br) over (partition by f.s order by f.dd rows between 5 preceding and 2 preceding) b0,lag(b.br) over w b1,
     stddev(ln(f.u)) over (partition by f.s order by f.dd rows between 3 preceding and current row) sdl from fin f left join bo b using(s,dd) window w as (partition by f.s order by f.dd)""")
    print("tables",round(time.time()-t0))
    def show(nm,cond,call,lo,hi,sell=False,cap=None,dt=(12,21)):
        a,b=("a","b"); x=f"""with e as (select * from px where {cond}), o as (select q.s,q.dd,q.ee,q.k,q.a,q.b,e.u from q join e on q.s=e.s and q.dd=e.dd where q.c={call} and q.ee-q.dd between {dt[0]} and {dt[1]} and q.b>0 and q.b>=.6*q.a and q.k/e.u-1 between {lo} and {hi} {'and q.a<='+str(cap) if cap else ''} qualify row_number() over(partition by q.s,q.dd order by abs(q.k/e.u-1-({(lo+hi)/2})))=1)
        select o.*,f.u ue from o join fin f on f.s=o.s and f.dd between o.ee-3 and o.ee qualify row_number() over(partition by o.s,o.dd order by f.dd desc)=1"""
        t=c.execute(x).df()
        if len(t)<15: print(f"{nm}: {len(t)} فقط"); return
        v=((t.ue-t.k) if call else (t.k-t.ue)).clip(lower=0); y=1970+t.dd/365.2425
        if sell: t["pl"]=100*t.b-100*v-2.29*(1+(v>0)); base=100*t.k; lab=f"قبض {100*t.b.median():.0f}$ وضمانُه {base.median():.0f}$"
        else: t["pl"]=100*v-100*t.a-2.29*(1+(v>0)); base=100*t.a+2.29; lab=f"ثمن {base.median():.0f}$"
        t["ret"]=t.pl/base; w=t.groupby("dd").ret.mean(); e=lambda m:f"{100*t.ret[m].mean():+.1f}%/{t.pl[m].mean():+.0f}$({int(m.sum())})"
        print(f"{nm}: {len(t)} على {len(w)} يوماً · {lab} · نجح {100*(t.pl>0).mean():.0f}% · {t.pl.mean():+.1f}$ أسوأُها {t.pl.min():.0f}$ · {100*t.ret.mean():+.1f}% (t الأيام {w.mean()/w.std()*len(w)**.5:+.1f}) · 19-22 {e(y<2023)} · 23-26 {e(y>=2023)}")
    ok="u>=5 and d1>=dd-4"
    print("── ب5");
    for lo,hi in ((.05,.20),(.03,.12)): show(f"كول 3٪ والاقتراضُ من دون {100*lo:.0f} إلى فوق {100*hi:.0f}٪ وفوق م50",ok+f" and b0<{lo} and br>{hi} and b1>{hi*.6} and u>m50",True,0,.06)
    show("   نفسُه بثمن ≤95$",ok+" and b0<.05 and br>.20 and b1>.12 and u>m50",True,0,.08,cap=.93); show("   اقتراضٌ فوق 20٪ أيّاً كان قبله",ok+" and br>.20 and b1>.12",True,0,.06); show("   والعكس: بوت",ok+" and br>.20 and b1>.12",False,-.06,0)
    print("── ب3"); d3=ok+" and u/u1-1 between -.12 and -.03 and u>m50"
    show("بيعُ بوت 8–14٪ دون السعر بعد هبوط 3٪",d3,False,-.14,-.06,True); show("   كلُّ الأيام",ok+" and u>m50 and dd%5=0",False,-.14,-.06,True)
    print("── ج3 (أقصرُ ما عندنا 9–14 يوماً)"); q3=ok+" and abs(ln(u/u1))<.002 and sdl<.004 and u>10"
    show("كول قرب السعر · سهمٌ ساكن فوق م50",q3+" and u>m50",True,-.02,.02,dt=(9,14)); show("بوت قرب السعر · سهمٌ ساكن دون م50",q3+" and u<m50",False,-.02,.02,dt=(9,14)); show("   كول ≤120$",q3+" and u>m50",True,-.02,.03,cap=1.17,dt=(9,14))


{"funds": funds, "panic": panic, "borrow": borrow}[PART]()

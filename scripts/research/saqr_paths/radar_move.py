"""‏H205 — نصفُ قاعدة الرادار وحدَه (حركةُ السهم 2٪ فأكثر قبل 15:00، بلا شرط المال الداخل في العقد) على ثلاث سنواتٍ من شموع الساعة، والعقدُ محسوبٌ بتقلّب شركته.

    python radar_move.py <مجلّد شموع الساعة> <q.db> [رموز]"""
import datetime as dt
import json
import os
import sys
import numpy as np, pandas as pd, duckdb
from zoneinfo import ZoneInfo
NY=ZoneInfo("America/New_York")
con=duckdb.connect(sys.argv[2],read_only=True)
iv=con.execute("select s,dd,(vc+vp)/2 v from cw where dd>=19700").df()
IV={s:(g.dd.values,g.v.values) for s,g in iv.sort_values("dd").groupby("s")}
from math import erf
def N(x): return .5*(1+np.vectorize(erf)(x/2**.5))
def bs(S,K,T,v,c):
    s=v*np.sqrt(np.maximum(T,1e-6)); d=np.log(S/K)/s+s/2
    p=S*N(d)-K*N(d-s)
    return p if c else p-S+K
E0=dt.date(1970,1,1)
ev=[]; B={}
names=[s for s in (sys.argv[3].split(",") if len(sys.argv) > 3 else sorted(x[:-5] for x in os.listdir(sys.argv[1]))) if os.path.exists(f"{sys.argv[1]}/{s}.json") and s in IV]
for s in names:
    r=json.load(open(f"{sys.argv[1]}/{s}.json"))["chart"]["result"][0]
    if not r.get("timestamp"): continue
    q=r["indicators"]["quote"][0]
    t=pd.to_datetime(r["timestamp"],unit="s",utc=True).tz_convert(NY)
    d=pd.DataFrame({"d":t.date,"m":t.hour*60+t.minute,"o":q["open"],"h":q["high"],"l":q["low"],"c":q["close"]}).dropna()
    d=d[(d.m>=570)&(d.m<960)].reset_index(drop=True)
    c2=(d.o+d.h+d.l+d.c)/4; ho=np.empty(len(d)); ho[0]=(d.o[0]+d.c[0])/2
    for i in range(1,len(d)): ho[i]=(ho[i-1]+c2[i-1])/2
    d["ha"]=np.sign(c2-ho); d["dd"]=[(x-E0).days for x in d.d]
    B[s]=d
    last=d.groupby("dd").c.last(); pc=last.shift(1)
    d["pc"]=d.dd.map(pc)
    d["mv"]=(d.c/d.pc-1)*100; d["end"]=d.m+60
    w=d[(d.end>=630)&(d.end<=900)&(d.mv.abs()>=2)].groupby("dd").head(1)
    for i,x in w.iterrows(): ev.append((x.dd,x.end,s,i,x.mv))
ev.sort()
def play(s,i,side,off,mind,mode):
    d=B[s]; dd=d.dd.values; c=d.c.values; end=d.end.values if "end" in d else None
    S=c[i]; day=dd[i]; a,b=IV[s]; j=np.searchsorted(a,day)-1
    if j<0 or day-a[j]>10: return None
    v=b[j]
    if not .1<v<3: return None
    wd=(day+3)%7   # 0=Mon
    e=day+((4-wd)%7); 
    while e-day<mind: e+=7
    K=S*(1+off/100*side)
    cut=np.searchsorted(dd,e,side="right")
    if cut>=len(dd) and dd[-1]<e: return None
    path=slice(i,cut); T=((e-dd[path])+(960-end[path])/1440)/365
    P=bs(c[path],K,T,v,side>0)
    if P[0]<.1 or P[0]>3.5: return None
    buy=P[0]*1.03+.0229; sell=P*.97-.0229
    if mode=="run":
        ha=d.ha.values[path]; run=False
        for k in range(1,len(P)):
            run=run or P[k]*.97>=1.5*P[0]*1.03
            if run and ha[k]*side<0: return sell[k]/buy-1
        return max(sell[-1],0)/buy-1
    if mode=="x2":
        k=np.where(P[1:]*.97>=2*P[0]*1.03)[0]
        return (sell[1+k[0]] if len(k) else max(sell[-1],0))/buy-1
    if mode=="day":
        k=np.where(dd[path]==day)[0][-1]; return sell[k]/buy-1
    if mode=="d1":
        u=dd[path]; n=u[u>day]
        if not len(n): return sell[-1]/buy-1
        k=np.where(u==n[0])[0][-1]; return sell[k]/buy-1
print(len(B),"سهماً",len(ev),"حدثاً")
def table(nm,flt,n,off=3,mind=3,sides=(1,-1)):
    out=[];day=None
    for dd,m,s,i,mv in ev:
        if dd!=day: day,k=dd,0
        sd=1 if mv>0 else -1
        if k>=n or sd not in sides or not flt(mv,s): continue
        r=[play(s,i,sd,off,mind,x) for x in ("run","x2","day","d1")]
        if r[0] is None: continue
        k+=1; out.append((dd,*r))
    a=np.array(out,float); o=[]
    for lab,m in (("2024",a[:,0]<20089),("2025",(a[:,0]>=20089)&(a[:,0]<20454)),("2026",a[:,0]>=20454)):
        z=a[m]
        o.append(lab+f" {len(z)}: "+" ".join(f"{x} {100*(z[:,j]>0).mean():.0f}%/{100*z[:,j].mean():+.0f}" for j,x in ((1,"run"),(2,"x2"),(3,"day"),(4,"d1"))))
    g=pd.Series(a[:,1]).groupby(a[:,0]).mean(); print(f"{nm}: "+" | ".join(o)+f" | t {g.mean()/g.std()*len(g)**.5:+.1f}")
table("أوّل ثلاثة ≥2٪", lambda m,s: True, 3)
table("كولُها وحدَه", lambda m,s: True, 3, sides=(1,))
table("بوتُها وحدَه", lambda m,s: True, 3, sides=(-1,))
for lo,hi in ((4,6),(6,8),(8,12),(12,99)):
    table(f"كول {lo}-{hi}",lambda m,s:lo<=abs(m)<hi,99,sides=(1,))
for lo,hi in ((4,6),(6,10),(10,99)):
    table(f"بوت {lo}-{hi}",lambda m,s:lo<=abs(m)<hi,99,sides=(-1,))
table("كول ≥6 أوّل 3",lambda m,s:abs(m)>=6,3,sides=(1,))
table("كول ≥6 أبعد 6٪",lambda m,s:abs(m)>=6,99,off=6,sides=(1,))
table("كول ≥6 أسبوعان",lambda m,s:abs(m)>=6,99,mind=8,sides=(1,))

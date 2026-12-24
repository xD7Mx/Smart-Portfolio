"""‏H169 — كولٌ على الشركة الداخلة إلى S&P 500: الشراءُ إغلاقَ أوّل جلسةٍ بعد الإعلان، بأسعارٍ فعليّة (‏post-no-preference/options على DoltHub، CC BY-SA 4.0).

والتواريخُ في ‏sp500_adds.json من جدول التغييرات في ويكيبيديا (https://en.wikipedia.org/wiki/Historical_components_of_the_S%26P_500، CC BY-SA 4.0): يومُ الدخول، وتاريخُ المرجع إعلاناً، بشكل [[الدخول، الداخلة، الخارجة، [الإعلان]]…].

    PYTHONPATH=<duckdb> python3 scripts/research/saqr_paths/index_adds.py <q.db> scripts/research/saqr_paths/sp500_adds.json
"""
import datetime as dt
import json
import sys

import duckdb
import numpy as np
import pandas as pd

E0=dt.date(1970,1,1); n=lambda s:(dt.date.fromisoformat(s)-E0).days
A=[(x[1].replace(".",""),n(x[3][0]),n(x[0])) for x in json.load(open(sys.argv[2])) if x[3] and 2<=(n(x[0])-n(x[3][0]))<=21]
c=duckdb.connect(sys.argv[1],read_only=True); c.execute("set threads=2; set enable_progress_bar=false")
a=pd.DataFrame(A,columns=["s","an","ef"]); c.register("a",a); q=c.execute("select q.*,a.an,a.ef from q join a using(s) where q.dd between a.an-10 and a.ef+45").df()
print("إضافات",len(a),"لها عقودٌ فعليّة",q.s.nunique())
out=[]; mv=[]
for (s,an,ef),g in q.groupby(["s","an","ef"]):
    sp={}
    for dd,h in g.groupby("dd"):
        w=h.pivot_table(index=["ee","k"],columns="c",values=["a","b"]).dropna()
        if len(w): m=(w["a"]+w["b"])/2; d=(m[True]-m[False]); j=d.abs().idxmin(); sp[dd]=j[1]+d[j]
    ds=sorted(sp); en=next((d for d in ds if an<d<=an+5 and d<ef),None)
    if en is None: continue
    pre=[d for d in ds if d<=an]; ex2=[d for d in ds if en<d<=ef-2]; ex1=[d for d in ds if ef<=d<=ef+4]
    if ex2: mv.append((an,sp[ex2[-1]]/sp[en]-1,(sp[en]/sp[pre[-1]]-1) if pre else np.nan))
    t=g[(g.dd==en)&g.c&(g.ee-en).between(17,60)&(g.b>0)].copy(); t["z"]=t.k/sp[en]-1; t=t[t.z.between(.0,.09)]
    if not len(t): continue
    t["g"]=(t.z-.04).abs()+(t.ee-en-32).abs()/400; r=t.sort_values("g").iloc[0]
    for nm,ex in (("قبل الدخول بيومين",ex2),("بعد الدخول",ex1)):
        for d in (ex[::-1] if nm[0]=="ق" else ex):
            z=g[(g.dd==d)&(g.ee==r.ee)&(g.k==r.k)&g.c]
            if len(z): out.append((nm,s,an,100*r.a,100*(z.b.iloc[0]-r.a)-4.58,sp[en])); break
    e=[d for d in ds if r.ee-3<=d<=r.ee]
    if e: out.append(("إلى الانتهاء",s,an,100*r.a,100*max(sp[e[-1]]-r.k,0)-100*r.a-4.58,sp[en]))
m=np.array(mv); y=1970+m[:,0]/365.25; print(f"السهمُ نفسُه: قفز عند الإعلان {100*np.nanmean(m[:,2]):+.1f}% ثمّ من أوّل إغلاقٍ بعده إلى قبل الدخول بيومين {100*m[:,1].mean():+.2f}% (t {m[:,1].mean()/m[:,1].std()*len(m)**.5:+.1f}، {len(m)} شركة) · قبل 2023 {100*m[y<2023,1].mean():+.1f} ومنذها {100*m[y>=2023,1].mean():+.1f}")
t=pd.DataFrame(out,columns="x s an c p u".split()); t["r"]=(t.p/(t.c+4.58)); t["y"]=1970+t.an/365.25
for nm,g in t.groupby("x"):
    for lab,h in (("كلُّها",g),("بـ100$ فأقلّ",g[g.c<=100]),("سهمٌ 10–60$",g[g.u.between(10,60)])):
        if len(h)>4: print(f"  {nm} · {lab}: {len(h)} · ثمن {h.c.median():.0f}$ · نجح {100*(h.p>0).mean():.0f}% · {h.p.mean():+.0f}$ · {100*h.r.mean():+.0f}% t {h.r.mean()/h.r.std()*len(h)**.5:+.1f} · قبل 2023 {100*h.r[h.y<2023].mean():+.0f}% ومنذها {100*h.r[h.y>=2023].mean():+.0f}%")

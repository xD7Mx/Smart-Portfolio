"""‏H185 — إشارةُ QQQ لصفقة S&P: هل تزيد الأيّام؟ وهل يصمد اجتماعُ الدايفرجنس ولون CVD لو تباعدا نصف ساعة؟ بالثمن المحسوب وبمؤشّر اليوم الواحد لحظتَها.

    BARS=<مجلّد الشموع> python divergence_two.py
"""
import sys

sys.argv = ["x", "none"]
import numpy as np
import cvd_pair as C, both_old as O, cvd_d7m as M, quick as Q, rsi_trend as RT, both_sides as B
V=O.vix(); keys=sorted(V); R={}
for name in ("SPY","QQQ"):
    ds,A,Cl,tot,sg,pv=Q.model(name,V,keys); wk=C.chart(ds,A,Cl,pv)["هايكن آشي الأسبوع"]
    X,last=M.bars(A,1); F,_=RT.read(X[:,1],X[:,2],X[:,3],np.sign(X[:,3]-RT.ema(X[:,3],200)),L=3,keep=1)
    R[name]=dict(ds=list(ds),A=A,C=Cl,sg=sg,sig=C.signal(A,tot,back=40)>0,dv=(F["DH2"][last]>0)&(wk>0)[:,None],wk=wk)
s,q=R["SPY"],R["QQQ"]; com=[d for d in s["ds"] if d in set(q["ds"])]
a=np.array([s["ds"].index(d) for d in com]); b=np.array([q["ds"].index(d) for d in com]); n=len(com)
f=B.Fund("SPY"); at={d:i for i,d in enumerate(f.ds)}
v1=np.full((n,78),np.nan)
for i,d in enumerate(com):
    if d in at: v1[i]=f.v1[at[d]]
v1=v1*np.interp((np.arange(78)+1)/12,B.HH,B.FIX[.0025])
A,Cl,sg=s["A"][a],s["C"][a],s["sg"][a]
S,Z,g,gq=s["dv"][a],q["dv"][b],s["sig"][a],q["sig"][b]
cum=lambda m:(np.cumsum(np.where(np.arange(78)>=C.LO,m,0),1)>0)
rec=lambda m,k=6: np.array([np.convolve(r,np.ones(k),"full")[:78]>0 for r in m.astype(float)])
yr=np.array([d.year for d in com])
def show(nm,m,hi=53):
    m=m.copy(); m[:,:C.LO]=False; m[:,hi:]=False
    i=np.where(m.any(1)&(np.arange(n)>=200))[0]; j=m[i].argmax(1)
    o=[f"{len(i)/(n-200)*252:.0f}/سنة"]
    c,p=C.pair(A,Cl,sg,i,j,738.0,2,dear=.97); o.append(f"محسوب {100*(p>0).mean():.0f}٪ {p.mean():+.1f}$ (t {C.t(p/c):+.1f})")
    ok=~np.isnan(v1[i,j]); i,j=i[ok],j[ok]
    for w in (1,2):
        c,p=C.pair(A,Cl,v1,i,j,738.0,w); o.append(f"VIX1D ع{w} {len(i)}: {100*(p>0).mean():.0f}٪ {p.mean():+.1f}$ (t {C.t(p/c):+.1f}) {np.median(c):.0f}$ لكل سنة {p.sum()/(len(set(com[x] for x in np.where(~np.isnan(v1).all(1))[0]))/252):+.0f}$")
    print(nm,"|"," | ".join(o))
show("دايفرجنس SPY",S); show("دايفرجنس QQQ",Z); show("أيُّهما",S|Z); show("كلاهما خلال نصف ساعة",rec(S)&rec(Z)); show("كلاهما في اليوم",cum(S)&cum(Z))
show("SPY مع CVD خلال نصف ساعة",rec(S)&rec(g)); show("SPY+CVD في اللحظة",S&g); show("أيُّ دايفرجنس مع أيّ CVD في اللحظة",(S|Z)&(g|gq)); show("أيُّ دايفرجنس مع CVD السهم في اليوم",(S|Z)&cum(g|gq)); show("دايفرجنس وقد اخضرّ CVD قبله اليوم",S&cum(g)); show("CVD SPY إلى 12",g,30); show("CVD الاثنين معاً إلى 12",g&gq,30)

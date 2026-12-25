"""‏H185 — الدايفرجنس الخفيّ ولونُ CVD بمؤشّر اليوم الواحد لحظةَ الشراء (منذ مارس 2024) بدل الثمن المحسوب من VIX.

    BARS=<مجلّد الشموع> python divergence_v1d.py
"""
import sys

sys.argv = ["x", "none"]
import numpy as np
import cvd_pair as C, both_old as O, cvd_d7m as M, quick as Q, rsi_trend as RT, both_sides as B
V=O.vix(); keys=sorted(V)
for name in ("SPY","QQQ"):
    ds,A,Cl,tot,sg,pv=Q.model(name,V,keys); n=len(ds)
    px={"QQQ":670.0}.get(name,738.0); sig=C.signal(A,tot,back=40); wk=C.chart(ds,A,Cl,pv)["هايكن آشي الأسبوع"]
    X,last=M.bars(A,1); F,_=RT.read(X[:,1],X[:,2],X[:,3],np.sign(X[:,3]-RT.ema(X[:,3],200)),L=3,keep=1)
    f=B.Fund(name); at={d:i for i,d in enumerate(f.ds)}
    v1=np.full((n,78),np.nan)
    for i,d in enumerate(ds):
        if d in at: v1[i]=f.v1[at[d]]
    hh=np.interp((np.arange(78)+1)/12,B.HH,B.FIX.get(.0025,B.FIX[.005]))
    dv=(F["DH2"][last]>0)&(wk>0)[:,None]; gr=sig>0
    for nm,b,hi in (("دايفرجنس",dv,53),("CVD",gr,30),("معاً",dv&gr,53),("كل يوم 10:30",np.ones((n,78),bool),53)):
        b=b.copy(); b[:,:C.LO if nm!="كل يوم 10:30" else 11]=False; b[:,hi:]=False
        i=np.where(b.any(1)&(np.arange(n)>=200))[0]; j=b[i].argmax(1)
        ok=~np.isnan(v1[i,j]); i,j=i[ok],j[ok]
        o=[]
        for lab,s in (("VIX المحسوب",sg*.97),("VIX1D الخام",v1),("VIX1D مضبوط",v1*hh),("وبما ظهر في OPRA ‏×0.86 (‏H196)",v1*hh*.86)):
            for wd in (1,2):
                c,p=C.pair(A,Cl,s,i,j,px,wd)
                o.append(f"{lab} ع{wd}: {np.median(c):.0f}$ {100*(p>0).mean():.0f}٪ {p.mean():+.1f}$ (t {C.t(p/c):+.1f})")
        print(name,nm,len(i),"|"," | ".join(o))

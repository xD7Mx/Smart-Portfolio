"""‏H202 — ليالٍ قريبةٌ من ليلة الإشارة: صعودٌ متّصلٌ حادٌّ على يومين (‏RSI2) خارج الإشارة، بالمحسوب منذ 1990 وبالأسعار الحقيقيّة منذ 2010.

    python near_night.py <مجلّد مصفوفات SPY>"""
import contextlib
import io
import sys

SRC = sys.argv[1]
sys.argv = ["x", "none"]
import numpy as np
with contextlib.redirect_stdout(io.StringIO()):
    import real_shapes as R, put_spread as Q
D,n,DD=R.D,R.n,R.DD
X,sg,C=R.load(SRC,"SPY")
X0=X
r2,sig,ab,ok,yr,v=Q.rsi2,Q.D.sig,Q.ab,Q.ok,D.yr,D.v1
base=np.isfinite(sg)&(DD>=14600)
sets={"الإشارة":sig,"RSI>90 خارجها":(r2>90)&~sig,"… فوق200":(r2>90)&~sig&ab,"… تحت200":(r2>90)&~sig&~ab,"RSI>85":(r2>85)&~sig,"RSI>95":(r2>95)&~sig,"RSI 80-90":(r2>80)&(r2<=90)&~sig,"الإشارة مع RSI>90":sig&(r2>90),"الإشارة مع RSI<=90":sig&(r2<=90)}
er=[(1990,2000),(2000,2013),(2013,2020),(2020,2027)]
print("محسوب: -0.5 عرض 3 ثم -0.8 عرض 3")
for k,m in sets.items():
    o=[]
    for z in (-.5,-.8):
        for a,b in er:
            i,cr,p,l=Q.run(ok&m&(yr>=a)&(yr<b),z,3); p=p-2.4
            o.append(f"{a}:{len(i)}/{100*np.mean(p>0):.0f}%/{p.mean():+.0f}$/t{p.mean()/p.std()*len(p)**.5:+.1f}")
    print(f"{k:20s}"," ".join(o))
J=[R.NAMES.index(x) for x in ("صاعد -0.75 عرض 3","صاعد -0.5 عرض 3","صاعد -0.5 عرض 10","صاعد +0.0 عرض 3","صاعد +0.0 عرض 10")]
print("حقيقي 2010-2015 | 2016-10/2022 | بعده")
for k,m in sets.items():
    o=[]
    for a,b in ((14600,16800),(16800,R.CUT),(R.CUT,99999)):
        e=base&m&(DD>=a)&(DD<b); x=X0[e][:,J]-1
        with np.errstate(all="ignore"):
            q=np.nanmean(x,0); t=q/np.nanstd(x,0)*np.isfinite(x).sum(0)**.5
        o.append(f"{e.sum()}: "+" ".join(f"{100*a_:+.0f}({b_:+.1f})" for a_,b_ in zip(q,t))+f" نجح {100*np.nanmean(x[:,1]>0):.0f}%")
    print(f"{k:20s}"," | ".join(o))

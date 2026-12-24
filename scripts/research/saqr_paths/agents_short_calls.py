"""‏H165–H168 — أفكارُ ثلاثة وكلاء أرسلها المالك (2026-12-24) على عقود المؤشّر القصيرة: ليلةُ القوّة، والارتداد، والذعر، والتحوّط.

شموعُ IBKR بالخمس دقائق منذ 2016، والثمنُ من ‏VIX9D وVIX1D مضبوطاً على 9–20 يوماً من عقود SPY الفعليّة (0.86 من ‏VIX9D، وانحرافُه بالحدّ في R)،
يُشترى فوق الوسط بـ1٪ أو سنتٍ ويُباع دونه، وعمولةُ 2.29$ لكلّ أمر. وتحت كلّ فكرةٍ شكلُها بلا وقفٍ ولا هدف، وكلُّ الأيّام للمقارنة.

    python3 scripts/research/saqr_paths/agents_short_calls.py
"""
import sys, math, json, datetime as dt, numpy as np
import os
A0=os.path.dirname(os.path.abspath(__file__)); sys.argv=["x"]
import flow_agree as F
NC=np.vectorize(lambda x:.5*(1+math.erf(x/2**.5)))
def day(s):
    r=json.load(open(A0+"/data/daily/"+s+".json"))["chart"]["result"][0]
    return {dt.datetime.fromtimestamp(t,F.NY).date():x for t,x in zip(r["timestamp"],r["indicators"]["quote"][0]["close"]) if x}
Z=np.array([-3,-2.5,-2,-1.5,-1,-.5,0,.5,1,1.5,2,2.5,3]); R=np.array([1.688,1.558,1.428,1.322,1.203,1.104,1,.89,.822,.808,.871,.992,1.139])
LV={"SPY":735.,"QQQ":675.}; FEE=2.29
D={}
for s in ("SPY","QQQ"):
    ds,A=F.load(s); D[s]=(ds,A)
com=sorted(set(D["SPY"][0])&set(D["QQQ"][0])); X={}
for s in D:
    ix={d:i for i,d in enumerate(D[s][0])}; X[s]=D[s][1][[ix[d] for d in com]]
n=len(com); C={s:X[s][:,77,3] for s in X}; yr=np.array([d.year for d in com])
def al(name):
    v=day(name); return np.array([v.get(d,np.nan) for d in com])
V,V9,V1=al("VIX"),al("VIX9D"),al("VIX1D")
def longma(s,k=200):
    v=day(s); ks=sorted(v); a=np.array([v[x] for x in ks]); c=np.cumsum(np.r_[0,a]); m={ks[i]:(c[i+1]-c[i+1-k])/k for i in range(k-1,len(ks))}; hi={ks[i]:a[max(0,i-19):i+1].max() for i in range(len(ks))}
    return np.array([v[d]/m[d]-1 if d in m and d in v else np.nan for d in com]), np.array([v.get(d,np.nan)>=hi.get(d,np.inf)-1e-9 for d in com])
up,hi20={},{}
for s,g in (("SPY","GSPC"),("QQQ","QQQ")): up[s],hi20[s]=longma(g)
r1={s:np.r_[np.nan,np.log(C[s][1:]/C[s][:-1])] for s in C}
def rsi2(c):
    u=d=0; o=np.full(len(c),50.)
    for i in range(1,len(c)):
        x=c[i]-c[i-1]; u=(u+max(x,0))/2; d=(d+max(-x,0))/2; o[i]=100*u/(u+d) if u+d else 50
    return o
RS={s:rsi2(C[s]) for s in C}
rv=lambda s,k:np.array([np.nan if i<k else r1[s][i-k+1:i+1].std()*252**.5 for i in range(n)])
ratio={"SPY":np.ones(n),"QQQ":np.clip(rv("QQQ",60)/rv("SPY",60),1.05,1.6)}
def atm(s,h):                                             # التقلّبُ السنويُّ لعقدٍ أجلُه h جلسة
    b=V9*.86/100
    if h==1: b=np.where(np.isnan(V1),V9*.80,V1*.92)/100
    return b*ratio[s]
def px(S,K,sg,sq,call):                                  # ‏sq جذرُ ما بقي بالسنوات
    w=np.maximum(sg*sq,1e-6); d=np.log(S/K)/w+w/2; v=S*NC(d)-K*NC(d-w); return v if call else v-S+K
def run(s,sig,call,h,off,hold=None,take=None,stop=None,k0=77,dearer=1.0,entry=None):
    """شراءٌ عند إغلاق الشمعة k0 يومَ الإشارة؛ ‏h جلساتٌ إلى الانتهاء؛ ‏hold (جلسات، شمعة) للخروج؛ ‏off بُعدُ الحدّ نسبةً."""
    out=[]; g=atm(s,h); L=LV[s]
    for i in np.where(sig)[0]:
        if i+h>=n or np.isnan(g[i]) or i<61: continue
        k=k0 if entry is None else entry[i]
        S0=X[s][i,k,3]; sc=L/S0; K=round(L*(1+off if call else 1-off)); z=math.log(K/L)/(g[i]*math.sqrt(h/252)); iv=g[i]*np.interp(z,Z,R)*dearer
        p=X[s][i:i+h+1,:,3].copy()*sc; hh,ll=X[s][i:i+h+1,:,1]*sc,X[s][i:i+h+1,:,2]*sc
        rem=h-(np.arange(h+1)[:,None]-1+.3+.7*(np.arange(78)[None]+1)/78); rem[0]=h+.7*(77-np.arange(78))/78
        o=px(p.ravel(),K,iv,np.sqrt(np.maximum(rem.ravel(),0)/252),call).reshape(p.shape)
        c=float(o[0,k]); hs=max(.01,.01*c); buy=round(c+hs+.005,2)
        if buy<.05: continue
        ex=(h,77) if hold is None else hold
        end=ex[0]*78+ex[1]; seq=o.ravel()[k+1:end+1]; val=None
        for j,v in enumerate(seq):
            sell=v-max(.01,.01*v)
            if take and sell>=buy*(1+take): val=buy*(1+take); break
            if stop and sell<=buy*(1-stop): val=sell; break
        if val is None:
            v=seq[-1]; fin=ex==(h,77); val=max(v,0) if fin else max(v-max(.01,.01*v),0); fee=FEE*(1 if fin else 2)
        else: fee=2*FEE
        out.append((i,100*buy,100*val-100*buy-fee))
    return np.array(out) if out else np.zeros((0,3))
def line(t,nm):
    if len(t)<8: print(f"{nm}: {len(t)} مرّات فقط"); return
    i=t[:,0].astype(int); y=yr[i]; r=t[:,2]/t[:,1]; d=t[:,2]; ys=n/252
    e=lambda m:f"{100*r[m].mean():+.0f}%({m.sum()})" if m.sum() else "—"
    print(f"{nm}: {len(t)} · {len(t)/ys:.0f}/سنة · ثمن {np.median(t[:,1]):.0f}$ (≤95$ في {100*(t[:,1]<=95).mean():.0f}%) · نجح {100*(d>0).mean():.0f}% · {d.mean():+.1f}$ · {100*r.mean():+.0f}% t {r.mean()/r.std()*len(r)**.5:+.1f} · 17-18 {e(y<2019)} 19-22 {e((y>=2019)&(y<2023))} 23-26 {e(y>=2023)}")


def main():
    S,Q="SPY","QQQ"; wd=np.array([d.weekday() for d in com]); allv=~np.isnan(V9)
    st3=lambda s:(r1[s]<0)&(np.r_[np.nan,r1[s][:-1]]<0)&(np.r_[np.nan,np.nan,r1[s][:-2]]<0)
    up3=(r1[S]>0)&(np.r_[np.nan,r1[S][:-1]]>0)&(np.r_[np.nan,np.nan,r1[S][:-2]]>0)
    dv=np.r_[np.nan,V[1:]/V[:-1]-1]; ma=lambda a,k:np.array([np.nan if i<k-1 else a[i-k+1:i+1].mean() for i in range(n)])
    strong=hi20[S]&(up[S]>0); lo10=np.array([i>=9 and C[Q][i]<=C[Q][i-9:i+1].min()+1e-9 for i in range(n)])
    two=lambda s,x:(RS[s]<x)&(np.r_[99,RS[s][:-1]]<x)
    print("عددُ الأيام",n,com[0],com[-1],"\n── وكيل 1")
    b2=strong&(np.exp(r1[Q])-np.exp(r1[S])<=-.005)&(V<ma(V,20))
    line(run(Q,b2,True,2,.008,(1,11),.8,.5),"أ2 كول QQQ بعد ليلة قوّةٍ وتخلّفه 0.5٪ · يومان"); line(run(Q,b2,True,2,.008),"   إلى الانتهاء"); line(run(Q,strong,True,2,.008,(1,11),.8,.5),"   كلُّ ليالي القوّة")
    b3=((up[Q]>0)&two(Q,25))|((up[Q]<=0)&(RS[Q]<10))
    line(run(Q,b3,True,5,.01,None,None,.5),"أ3 كول QQQ للارتداد · 7 أيام ووقف 50٪"); line(run(Q,b3,True,5,.01),"   بلا وقف"); line(run(Q,(up[Q]<=0)&(RS[Q]<10),True,5,.01),"   دون متوسّط 200 وحده"); line(run(Q,allv,True,5,.01),"   كلُّ الأيام")
    b4=(up[S]>0)&up3&(RS[S]>90)&(np.where(np.isnan(V1),V9*.87,V1)/100<.8*rv(S,5))
    line(run(S,b4,False,1,.0075,None,1.0,.5),"أ4 بوت بعد ثلاثة صعود وVIX1D منخفض"); line(run(S,b4,False,1,.0075),"   إلى الانتهاء"); line(run(S,(up[S]>0)&up3&(RS[S]>90),False,1,.0075),"   بلا شرط VIX1D"); line(run(S,allv,False,1,.0075),"   كلُّ الأيام")
    print("── وكيل 2")
    b1=(V>30)&lo10&(RS[Q]<5)
    line(run(Q,b1,True,5,.01,None,1.0),"ب1 كول QQQ في الذعر · هدف 100٪"); line(run(Q,b1,True,5,.01),"   إلى الانتهاء"); line(run(Q,(V>30)&(RS[Q]<10),True,5,.01),"   VIX>30 وRSI<10"); line(run(Q,(V>25)&lo10,True,5,.01),"   VIX>25 وقاعُ 10")
    b22=(wd>=3)&(np.exp(r1[S])-1<=-.015)&(up[S]>0)&(V<25)
    line(run(S,b22,False,3,.02,(1,65),.8),"ب2 بوت SPY بعد هبوط خميسٍ أو جمعة"); line(run(S,b22,False,3,.02),"   إلى الانتهاء"); line(run(S,(np.exp(r1[S])-1<=-.015)&(up[S]>0)&(V<25),False,3,.02),"   أيَّ يوم"); line(run(S,b22,True,3,.01),"   والعكس: كول")
    print("── وكيل 3")
    c1=strong&(dv<=-.05)
    line(run(S,c1,True,1,.002,None,.5,.5),"ج1 كول SPY ليلةَ قوّةٍ ينزل فيها VIX 5٪"); line(run(S,c1,True,1,.002),"   إلى الانتهاء"); line(run(Q,c1,True,3,.005,(1,77),.5,.5),"   QQQ ثلاثة أيام"); line(run(S,c1,True,5,.01),"   أسبوع")
    c2=st3(S)&(up[S]>0)
    line(run(S,c2,True,3,.005,(1,77),.6),"ج2 كول SPY بعد ثلاثة هبوط · 3 أيام"); line(run(S,c2,True,1,.002),"   يومٌ إلى الانتهاء"); line(run(S,c2,True,5,.01),"   أسبوعٌ إلى الانتهاء"); line(run(Q,st3(Q)&(up[Q]>0),True,3,.005),"   QQQ ثلاثة أيام إلى الانتهاء"); line(run(S,allv,True,3,.005),"   كلُّ الأيام")
    c4=(up[S]>0)&~strong&~st3(S)&(V>1.1*ma(V,10))&(r1[S]>0)
    line(run(S,c4,True,2,.007,(1,77)),"ج4 كول SPY وVIX فوق متوسّطه 10٪ ويومٌ صاعد"); line(run(S,c4,True,2,.007),"   إلى الانتهاء"); line(run(Q,c4,True,5,.01),"   QQQ أسبوع")


if __name__ == "__main__":
    main()

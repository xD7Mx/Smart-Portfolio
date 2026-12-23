"""‏H134 — معيارُ المالك (المحورُ ومتوسّطُ اليوم والافتتاحُ والأطرُ الثلاثةُ وآخرُ نصف ساعة) قبيل الإغلاق يختار جهةَ عقدَي الغد في غير ليالي القوّة.

    python agree_night.py BARS_DIR       # فيه SPY.csv.gz وQQQ.csv.gz: شموعُ خمس دقائق من ‏ibkr_bars (‏t,o,h,l,c,v,vwap)"""
import sys

BARS, sys.argv = sys.argv[1], ["x", "none"]
import csv,gzip,math,datetime as dt,numpy as np,put_spread as Q
from zoneinfo import ZoneInfo
NY=ZoneInfo("America/New_York")
def load(s):
    D={}; day0=None
    for r in csv.DictReader(gzip.open(f"{BARS}/{s}.csv.gz","rt")):
        t=dt.datetime.fromtimestamp(int(r["t"]),NY); k=(t.hour*60+t.minute-570)//5
        if 0<=k<78: D.setdefault(t.date(),{})[k]=[float(r[x]) for x in ("o","h","l","c","v","vwap")]
    ds=[d for d in sorted(D) if len(D[d])>=77 and 77 in D[d] and 0 in D[d]]; A=np.full((len(ds),78,6),np.nan)
    for i,d in enumerate(ds):
        for k,v in D[d].items(): A[i,k]=v
        for k in range(1,78):
            if np.isnan(A[i,k,0]): A[i,k]=A[i,k-1]; A[i,k,4]=0
    return ds,A
def ema(x,n):
    a=2/(n+1); y=np.empty_like(x); y[0]=x[0]
    for i in range(1,len(x)): y[i]=y[i-1]+a*(x[i]-y[i-1])
    return y
def score(s,k=76):
    ds,A=load(s); n=len(ds); C=A[:,:,3]; H,L,O=A[:,:,1].max(1),A[:,:,2].min(1),A[:,0,0]; cl=C[:,77]; f=C.ravel()
    e2,eh=ema(f,200).reshape(n,78),ema(f,240).reshape(n,78); v=np.cumsum(A[:,:,4],1); vw=np.cumsum(A[:,:,5]*A[:,:,4],1)/np.maximum(v,1)
    pv=np.r_[np.nan,((H+L+cl)/3)[:-1]]; ma=np.r_[np.full(20,np.nan),[cl[i-20:i].mean() for i in range(20,n)]]
    g=[C[:,k]-pv,C[:,k]-vw[:,k],C[:,k]-O,C[:,k]-e2[:,k],C[:,k]-eh[:,k],C[:,k]-ma,C[:,k]-C[:,k-6]]
    return {str(d):(sum(np.sign(x[i]) for x in g),np.sign(g[0][i])+np.sign(g[1][i])+np.sign(g[2][i]),np.sign(g[3][i])+np.sign(g[4][i])+np.sign(g[5][i]),np.sign(g[6][i])) for i,d in enumerate(ds)}
D,F,u=Q.D,Q.F,Q.u; dates=[str(x)[:10] for x in getattr(D,"d",getattr(D,"dates",[]))]
if not dates: print([a for a in dir(D) if not a.startswith("_")]); sys.exit()
S,B=score("SPY"),score("QQQ"); T=np.array([S.get(x,(np.nan,)*4) for x in dates],float); T2=np.array([B.get(x,(np.nan,)*4) for x in dates],float)
Ks=np.arange(640,830).astype(float); s0=Q.s0; m=np.clip(np.log(Ks[None,:]/F)/s0[:,None],-2.5,2.5); s=s0[:,None]*np.maximum(1-.10*m,.3); d=np.log(F/Ks[None,:])/s+s/2
P=Ks[None,:]*Q.cdf(s-d)-F*Q.cdf(-d); E=Q.E; has=~np.isnan(T[:,0])&~np.isnan(T2[:,0])&Q.ok; sig=Q.N["القوّة"]; yr=D.yr
def pair(day,z,w,side,com=2.29):
    i=np.where(day)[0]; k=(np.floor if side>0 else np.ceil)(F*np.exp(-side*z*s0[i])+(1e-9 if side>0 else -1e-9)).astype(int); j=k-640
    cr=P[i,j]-P[i,j-w] if side>0 else P[i,j]-P[i,j+w]+w
    loss=np.clip(k-E[i],0,w) if side>0 else np.clip(E[i]-k,0,w); cost=100*w-100*cr+(1.2 if w>1 else .8)+com
    return i,cost,100*w-cost-100*loss
t=lambda a:a.mean()/a.std(ddof=1)*len(a)**.5 if len(a)>9 else np.nan
print("أيّامٌ بالمؤشّرات",has.sum(),"منها قوّة",(has&sig).sum()); R=[]
G={"السبعةُ صاعدةٌ على SPY":(T[:,0]==7,1),"السبعةُ على SPY وQQQ":((T[:,0]==7)&(T2[:,0]==7),1),"خمسةٌ فأكثر":(T[:,0]>=5,1),"اليومُ صاعدٌ والأطرُ صاعدة":((T[:,1]==3)&(T[:,2]==3),1),"اليومُ هابطٌ والأطرُ صاعدة (تراجع)":((T[:,1]==-3)&(T[:,2]==3),1),"اليومُ صاعدٌ والأطرُ هابطة (ارتداد)":((T[:,1]==3)&(T[:,2]==-3),1),"السبعةُ هابطة ⇐ بوت":(T[:,0]==-7,-1),"السبعةُ هابطةٌ على الاثنين ⇐ بوت":((T[:,0]==-7)&(T2[:,0]==-7),-1),"السبعةُ هابطة ⇐ كول":(T[:,0]==-7,1),"اليومُ صاعدٌ والأطرُ هابطة ⇐ بوت":((T[:,1]==3)&(T[:,2]==-3),-1),"كلُّ غير القوّة ⇐ كول":(np.ones(len(yr),bool),1),"كلُّ غير القوّة ⇐ بوت":(np.ones(len(yr),bool),-1)}
for nm,(c,side) in G.items():
    day=has&~sig&c; q=[]
    for z in (.3,.5,.8):
        i,cost,p=pair(day,z,3,side); n=yr[i]>=2022
        if len(p)<30: q.append("قليل"); continue
        q.append(f"−{z}: {100*np.mean(p[~n]>0):.0f}|{100*np.mean(p[n]>0):.0f}% {p[~n].mean():+.1f}|{p[n].mean():+.1f}$ t{t(p):.1f}")
    print(f"{nm} ({day.sum()/10:.0f}/سنة): "+" · ".join(q))
i,cost,p=pair(has&sig,.5,3,1); print("للمقارنة ليلةُ القوّة −.5:",len(p),f"{100*np.mean(p>0):.0f}% {p.mean():+.1f}$ t{t(p):.1f}")
for nm,c in (("القوّةُ والسبعةُ صاعدة",T[:,0]==7),("القوّةُ والسبعةُ على الاثنين",(T[:,0]==7)&(T2[:,0]==7)),("القوّةُ وغيرُ ذلك",(T[:,0]<7)|(T2[:,0]<7))):
    i,cost,p=pair(has&sig&c,.5,3,1); print(nm,len(p),f"{100*np.mean(p>0):.0f}% {p.mean():+.1f}$ t{t(p):.1f}")

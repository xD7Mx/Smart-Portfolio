"""‏H144 — ليلةُ الجاما بقراءة الأمس مع المسارين من 250$ (منذ 2013): python gamma_port.py · ‏data/DIX.csv من squeezemetrics.com (ملفٌّ عامّ)."""
import sys,os,io,contextlib,csv,datetime as T; sys.argv=["x","none"]
import numpy as np, range_daily as R
with contextlib.redirect_stdout(io.StringIO()): import week_goal as G
Q=G.Q; D,reb,busy=R.with_rebound(); reb=np.nan_to_num(np.asarray(reb,float)); busy=np.asarray(busy,bool); n=G.n; yr=G.yr
g={r["date"]:float(r["gex"]) for r in csv.DictReader(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"data","DIX.csv")))}
X=np.array([g.get(d,np.nan) for d in D.d])/D.c**2; pr=np.full(n,np.nan)
for i in range(n):
    w=X[max(0,i-504):i]; w=w[~np.isnan(w)]
    if len(w)>=120 and not np.isnan(X[i]): pr[i]=np.mean(w<X[i])
lag=np.r_[np.nan,pr[:-1]]; dd=[T.date.fromisoformat(a) for a in D.d]; far=np.array([(b-a).days>=4 for a,b in zip(dd,dd[1:])]+[False]); ok=Q.N["كلّ الليالي"]
def tab(z):
    k=np.floor(G.F*np.exp(z*.9*G.u)+1e-9); C=np.full((n,4),np.nan); W=C.copy()
    for w in (1,2,3):
        i=np.where(ok&(k>=701+w)&(k<=740))[0]; kk=k[i].astype(int); C[i,w]=100*w-100*(G.P[i,kk-700]-G.P[i,kk-700-w])+(1.2 if w>1 else .8); W[i,w]=100*w-100*np.clip(kk-G.E[i],0,w)
    return C,W
def calm(C,c,j,sh):
    for w in (3,2,1):
        one=C[j,w]+2.4
        if np.isnan(one): continue
        b=sh*c; q=min(int(b/one+.5) if w>1 else max(1,int(b/one)),int(.98*c/one),6)
        if q>0: return q,w
    return 0,0
sig=G.sig&~far
def walk(a,N,gm=None,T_=None):
    c=250.; p=np.empty(N)
    for h in range(N):
        j=a+h
        if reb[j]!=0: c+=c*reb[j]-(.7 if not reb[j-1] else 0)-(.35 if j+1<n and not reb[j+1] else 0)
        elif sig[j] and not busy[j] and not np.isnan(G.C[j,1]):
            q,w=G.calm(c,j)
            if q: c+=q*(G.W[j,w]-G.C[j,w])-2.29
        elif gm is not None and gm[j] and not busy[j]:
            q,w=calm(T_[0],c,j,.2)
            if q: c+=q*(T_[1][j,w]-T_[0][j,w])-2.29
        p[h]=c
    return p
A=np.where(yr>=2013)[0]; A=A[A<n-130][::5]; gm=ok&(lag>=.9)&~sig&~far&~busy; yrs=14
print("ليالي الجاما الجديدة في السنة",round(gm[yr>=2013].sum()/yrs,1),"· القوّة",round((sig&~busy)[yr>=2013].sum()/yrs,1),"· أيّامُ الارتداد",round(((reb!=0)&(yr>=2013)).sum()/yrs))
print("آخرُ قراءة",D.d[-1],"ترتيبُها",np.round(pr[-3:],2),"· ليالي 2026:",int((gm&(yr==2026)).sum()))
for l,z in (("المساران",None),("ومعهما الجاما −0.8",-.8),("ومعهما الجاما −0.5",-.5)):
    P=np.array([walk(a,126,*((gm,tab(z)) if z else ())) for a in A]); f=lambda h:f"{np.median(P[:,h]):.0f}$ رابح {100*np.mean(P[:,h]>250):.0f}% عُشر {np.quantile(P[:,h],.1):.0f}"
    wk=(P[:,4::5]/np.c_[np.full(len(P),250.),P[:,4:-5:5]]-1); print(l,"· شهر",f(20),"· 3 أشهر",f(62),"· نصف سنة",f(125),f"· أسبوعٌ فيه حركة {100*np.mean(np.abs(wk)>.002):.0f}% ومنه رابحٌ {100*np.mean(wk[np.abs(wk)>.002]>0):.0f}% · وبلغ +20% {100*np.mean(wk>=.2):.0f}%")

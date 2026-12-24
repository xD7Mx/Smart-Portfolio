"""‏H146 · ‏D1149 — المساران المعتمدان معاً من مبلغٍ واحد: ليلةُ القوّة بعقدين من XSP بالنقد الباقي، والارتدادُ بأسهمٍ صحيحة — كم ينمو في أسبوعٍ وشهرٍ وثلاثةٍ ونصف سنةٍ وسنة.
python both_paths.py [عمولةُ أمر الأسهم 0.35] [المبلغ 250] · أسعارُ العقدين محسوبةٌ لا منفَّذة، والقرارُ بإغلاق اليوم. ‏both=0 القاعدةُ السابقة (لا يجتمعان)، و‏one=1 دخولٌ من يوم هبوطٍ واحد (‏H145، مرفوض)."""
import sys, io, contextlib; FEE=float(sys.argv[1]) if len(sys.argv)>1 else .35; B0=float(sys.argv[2]) if len(sys.argv)>2 else 250.; sys.argv=["x","none"]
import datetime as T, numpy as np, rebound_daily as RD
with contextlib.redirect_stdout(io.StringIO()): import week_goal as G
D=G.Q.D; n=G.n; yr=G.yr; dd=[T.date.fromisoformat(a) for a in D.d]; far=np.array([(b-a).days>=4 for a,b in zip(dd,dd[1:])]+[False]); sig=G.sig&~far      # ‏D1148: لا ليلةَ قبل عطلةٍ طويلة
def al(s,px):
    p=RD.prep(s); ix={x:i for i,x in enumerate(p["d"])}; o={k:np.full(n,np.nan) for k in "cmr"}; o["g"]=np.zeros(n)
    for a,x in enumerate(D.d):
        i=ix.get(x)
        if i is not None and i>=210: o["c"][a]=p["c"][i]; o["m"][a]=p["m"][i]; o["r"][a]=p["r"][i]; o["g"][a]=p["r3"][i]
    o["px"]=px; return o
U=[al("QQQ",54.),al("SPY",123.)]
def fee(q): return max(FEE,.0035*q)+.0032*q if q else 0.
def walk(a,N,one,cum,both,lo=25):
    cash=B0; pos=None; e=np.empty(N); act=0; T=[]; S=[]; ov=0
    for h in range(N):
        j=a+h; done=False; late=0.
        if pos:
            A=U[pos["k"]]; c,m,r=A["c"][j],A["m"][j],A["r"][j]; net=pos["v"]*.9998-fee(pos["q"])
            if pos["up"]: pos["b"]|=c<m; out=r>70 and (pos["b"] or net>pos["cost"])
            else: out=net>pos["cost"] or pos["age"]>=10
            if out: late=net; T.append(net/pos["cost"]-1); pos=None; done=True
            elif pos["up"] and pos["n"]<len(cum) and c<pos["last"]:
                q=max(0,min(int((cum[pos["n"]]*pos["plan"]-pos["sp"])/A["px"]),int((cash-fee(1)-.5)/A["px"])))
                if q: v=q*A["px"]; k=fee(q); cash-=v+k; pos["v"]+=v*.9998; pos["q"]+=q; pos["cost"]+=v+k; pos["sp"]+=v
                pos["n"]+=1; pos["last"]=c
        if not pos and not done:
            for k,A in enumerate(U):
                c,m,r,r0=A["c"][j],A["m"][j],A["r"][j],A["r"][j-1]
                if np.isnan(c): continue
                if c>m and r<lo and (one or r0<lo): q,up=max(1,int(cum[0]*cash/A["px"])),True
                elif c<=m and r<10: q,up=max(1,round(.5*cash/A["px"])),False
                else: continue
                q=min(q,int((cash-fee(1)-.5)/A["px"]))
                if q<1: continue
                v=q*A["px"]; f=fee(q); pos=dict(k=k,up=up,v=v*.9998,q=q,cost=v+f,n=1,plan=cash,sp=v,last=c,b=False,age=0); cash-=v+f; break
        if pos: act+=1
        g=0.
        if sig[j] and (both or (not pos and not done)) and not np.isnan(G.C[j,1]):
            q,w=G.calm(cash,j)
            if q: g=q*(G.W[j,w]-G.C[j,w])-2.29; S.append(g); act+=0 if pos else 1; ov+=bool(pos)
        cash+=late
        e[h]=cash+(pos["v"] if pos else 0)+g
        if h+1<N:
            cash+=g
            if pos: pos["v"]*=1+U[pos["k"]]["g"][j+1]; pos["age"]+=1
    return e,act/N,T,S,ov
B=(.10,.30,.60,1.); pct=lambda x:100*(x/B0-1)
E={}
for lab,lo,hi in (("2002–2012",2002,2013),("2013–2026",2013,2027)):
    A=np.where((yr>=lo)&(yr<hi))[0]; A=A[A<n-253][::7]
    W=np.array([walk(x,252,0,B,1)[0] for x in A]); E[lab]=(A,W)
    for nm,k in (("أسبوع",5),("شهر",21),("3 أشهر",63),("نصف سنة",126),("سنة",252)):
        g=pct(W[:,k-1]); i=int(np.argmax(g)); print(f"{lab} · أوّل {nm}: وسيط {np.median(g):+.0f}% · أفضلُ عُشر {np.percentile(g,90):+.0f}% · الأعلى {g.max():+.0f}% ({D.d[A[i]]}) · أسوأُ عُشر {np.percentile(g,10):+.0f}% · الأدنى {g.min():+.0f}% · رابح {100*(g>0).mean():.0f}% · خاسر {100*(g<0).mean():.0f}% · بلغ20% {100*(g>=20).mean():.0f}%")
    # أسابيعُ متتالية داخل السنة
    X=np.concatenate([np.full((len(W),1),B0),W],1)[:,::5]; r=100*(X[:,1:]/X[:,:-1]-1); nz=np.abs(r)>.05
    print(f"  كلُّ الأسابيع: رابح {100*(r>.05).mean():.0f}% · خاسر {100*(r<-.05).mean():.0f}% · بلا حركة {100*(~nz).mean():.0f}% · متوسّطُ الرابح {r[r>.05].mean():+.1f}% · متوسّطُ الخاسر {r[r<-.05].mean():+.1f}% · الأعلى {r.max():+.0f}% · بلغ20% {100*(r>=20).mean():.1f}%")

# مُختارٌ واحدٌ يرى كلَّ ما نملك عن الشركة: الاتّجاهُ والقوّةُ والتقلّبُ وحالُ السوق وتدفّقُ العقود (المقاصة) — يتعلّم ممّا مضى ويُحكم على الربع التالي
import sys; sys.path.insert(0,"/tmp/saqr_lab"); from flow_tab import *; import opt_eval as OE
from sklearn.ensemble import HistGradientBoostingClassifier as M
T,H,FLOW=float(sys.argv[1]),int(sys.argv[2]),sys.argv[3]=="1"; KIND=sys.argv[4] if len(sys.argv)>4 else "A"; MAXSP=float(sys.argv[5]) if len(sys.argv)>5 else .06
U,V,w=load()
if not FLOW:
    for k in w: w[k]=pd.DataFrame(1.,index=U.index,columns=U.columns)
F=feats(U,V,w); FL=("cp","zcp","zc","zp","zfc","zfp","fnet","fshare","cp5","vol5","tot")
if not FLOW: F={k:v for k,v in F.items() if k not in FL}
import json
f=pd.read_csv(f"{SP}/r36/finra/f.csv.gz",header=None,names=["d","s","sh","v"]); f=f[f.d>=20241101]; f["dd"]=(pd.to_datetime(f.d.astype(str))-pd.Timestamp("1970-01-01")).dt.days
sr=(f.sh/f.v).to_frame("x").assign(dd=f.dd,s=f.s).pivot_table(index="dd",columns="s",values="x").reindex(index=U.index,columns=U.columns); fv=np.log(f.assign(v=f.v+1).pivot_table(index="dd",columns="s",values="v").reindex(index=U.index,columns=U.columns))
z=lambda a,n:(a-a.shift().rolling(n,min_periods=int(n*.6)).mean())/a.shift().rolling(n,min_periods=int(n*.6)).std()
F["dark"]=z(sr,60); F["dark5"]=z(sr.rolling(5,min_periods=3).mean(),60); F["dvol"]=z(fv,20)
ev=json.load(open(f"{SP}/dolt/events.json")); dd=U.index.to_numpy(); nx=pd.DataFrame(np.nan,index=U.index,columns=U.columns); la=nx.copy()
for k,v in ev.items():
    if k in U.columns:
        e=np.sort([(pd.Timestamp(x)-pd.Timestamp("1970-01-01")).days for x in v]); i=np.searchsorted(e,dd,side="right"); nx[k]=np.where(i<len(e),e[np.minimum(i,len(e)-1)]-dd,np.nan); la[k]=np.where(i>0,dd-e[np.maximum(i-1,0)],np.nan)
F["next"]=nx.where(nx<=60); F["last"]=la.where(la<=95)
p=OE.outcomes(T,H); p=p[(p.kind==KIND)&(1-p.b/p.a<=MAXSP)&(p.dte>=1.4*H+9)]; print('الخروجُ المقدَّر',f'{100*p.est.mean():.0f}٪')
x=pd.concat({k:v.stack() for k,v in F.items()},axis=1).reset_index().rename(columns={"level_0":"dd","level_1":"s"}); x.columns=["dd","s",*F]
r1=F["r1"]; mk=pd.DataFrame({"m1":r1.mean(axis=1),"m5":F["r5"].mean(axis=1),"m20":F["r20"].mean(axis=1),"br":(F["a50"]>0).mean(axis=1),"miv":F["iv"].median(axis=1),"dmiv":F["iv"].median(axis=1).pct_change(5)}).reset_index().rename(columns={"index":"dd"})
p=p.merge(x,on=["s","dd"]).merge(mk,on="dd"); p["sp"]=1-p.b/p.a; p["em"]=p.m/(p.iv*np.sqrt(p.dte/365))
if FLOW: p=p[p.cp.notna()]
X=[k for k in F]+["m1","m5","m20","br","miv","dmiv","sp","em","dte","a"]
print("صفوف",len(p),"شركات",p.s.nunique(),"· أساسُ النجاح",f"{100*p.hit.mean():.0f}٪ {100*p.r.mean():+.1f}٪",flush=True)
Q=[(20270,20362),(20362,20454),(20454,20543),(20543,20635),(20635,20727),(20727,20820)]; res=[]
for a,b in Q:
    te=p[(p.dd>=a)&(p.dd<b)].copy(); 
    if len(te)<200: continue
    te["f"]=0.; te["fr"]=0.
    for side in (True,False):
        tr=p[(p.dd<a-16)&(p.c==side)]; j=te.c==side
        if len(tr)<2000 or not j.any(): continue
        s=0
        for seed in (0,1):
            m=M(max_iter=140,learning_rate=.05,max_leaf_nodes=15,min_samples_leaf=300,l2_regularization=5,random_state=seed,max_features=.4).fit(tr[X],tr.hit); s=s+m.predict_proba(te.loc[j,X])[:,1]/2
        te.loc[j,"f"]=s
    res.append(te)
r=pd.concat(res); r["q"]=pd.cut(r.dd,[q[0]-1 for q in Q]+[Q[-1][1]],labels=False)
def show(nm,z):
    d=z.groupby("dd").r.mean(); print(f"{nm}: {len(z)} عقداً في {z.dd.nunique()} يوماً ({z.s.nunique()} شركة) نجح {100*z.hit.mean():.0f}٪ متوسّط {100*z.r.mean():+.1f}٪ t{d.mean()/(d.std()/len(d)**.5+1e-9):+.1f} | "+" ".join(f"{len(g)}:{100*g.hit.mean():.0f}٪/{100*g.r.mean():+.0f}٪" for _,g in z.groupby("q")),flush=True)
show("الكلّ",r)
one=r.sort_values("f",ascending=False).drop_duplicates(["dd","s"])
show("أعلى واحدٍ كلَّ يوم",one.groupby("dd").head(1)); show("أعلى ثلاثةٍ كلَّ يوم",one.groupby("dd").head(3))
for qn in (.02,.005,.001): 
    c=one[one.f>=one.f.quantile(1-qn)]; show(f"أعلى {100*qn:.1f}٪ (احتمالُه ≥{c.f.min():.2f})",c)
for sd,nm in ((True,"كول"),(False,"بوت")): show("أعلى واحدٍ كلَّ يوم "+nm,one[one.c==sd].groupby("dd").head(1))
import os
if os.environ.get("DBG"):
    z=one[one.c].groupby("dd").head(1) if os.environ["DBG"]=="1" else one.groupby("dd").head(1)
    z.to_pickle(f"{SP}/pick_{T}_{H}_{int(FLOW)}_{KIND}.pkl")
    for e,g in z.groupby("est"): print("الخروجُ","محسوب" if e else "مقروء",len(g),f"نجح {100*g.hit.mean():.0f}٪ {100*g.r.mean():+.1f}٪")
    g=z.groupby("s").agg(n=("r","size"),hit=("hit","mean"),r=("r","mean"),e=("est","mean"),a=("a","mean"),dte=("dte","mean"),m=("m","mean"),iv=("iv","mean")).sort_values("n",ascending=False); print(g.head(16).round(2).to_string())

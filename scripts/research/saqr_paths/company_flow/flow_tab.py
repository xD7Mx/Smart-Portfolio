# جدولٌ واحد: كلُّ شركةٍ كلَّ يوم — حجمُ الكول والبوت من المقاصة، والسعرُ واتّجاهُه وتقلّبُه، وما جرى بعده
import glob,gzip,os,numpy as np,pandas as pd,warnings; warnings.filterwarnings("ignore")
SP="/tmp/saqr_lab"
def load():
    import duckdb; p=duckdb.sql(f"select * from read_parquet('{SP}/px.parquet')").df()
    day=np.sort(p.dd.unique()); n=p.groupby("dd").s.nunique(); day=day[n.reindex(day).to_numpy()>600]
    U=p.pivot(index="dd",columns="s",values="u").reindex(day); V=(p.assign(v=p.str/np.sqrt(p.dte/365)/.8).pivot(index="dd",columns="s",values="v").reindex(day))
    o=[]
    for f in sorted(glob.glob(f"{SP}/occ/day/*.csv.gz")):
        try: x=pd.read_csv(f,header=None,names=["s","t","p","q"],keep_default_na=False)
        except Exception: continue
        d=(pd.Timestamp(os.path.basename(f)[:8])-pd.Timestamp("1970-01-01")).days
        o.append(x[x.s.isin(U.columns)].assign(dd=d))
    o=pd.concat(o); w={(t,q):o[(o.t==t)&(o.p==q)].pivot_table(index="dd",columns="s",values="q",aggfunc="sum").reindex(index=day,columns=U.columns) for t in "CFM" for q in "CP"}
    return U,V,w
def feats(U,V,w):
    Z=lambda a,n=20:(a-a.shift().rolling(n,min_periods=12).mean())/a.shift().rolling(n,min_periods=12).std()
    L=lambda a:np.log(a.fillna(0)+1); has=w["C","C"].notna()
    c,p,fc,fp=(L(w[k]) for k in (("C","C"),("C","P"),("F","C"),("F","P")))
    r=U.pct_change(fill_method=None); r=r.where(r.abs()<.5); m=lambda n:U.rolling(n,min_periods=int(n*.8)).mean()
    tot=w["C","C"].fillna(0)+w["C","P"].fillna(0); ft=w["F","C"].fillna(0)+w["F","P"].fillna(0)
    F={"cp":(c-p),"zcp":Z(c-p),"zc":Z(c),"zp":Z(p),"zfc":Z(fc),"zfp":Z(fp),"fnet":(w["F","C"].fillna(0)-w["F","P"].fillna(0))/(tot+ft+1),"fshare":ft/(tot+ft+1),
       "cp5":Z((c-p).rolling(5,min_periods=4).mean(),40),"vol5":Z(np.log(tot.rolling(5,min_periods=4).mean()+1),40),"tot":np.log(tot+1),
       "r1":r,"r5":U/U.shift(5)-1,"r20":U/U.shift(20)-1,"r60":U/U.shift(60)-1,"a20":U/m(20)-1,"a50":U/m(50)-1,"a200":U/m(200)-1,"hi20":U/U.rolling(20,min_periods=16).max()-1,"lo20":U/U.rolling(20,min_periods=16).min()-1,
       "iv":V,"div":V/V.shift(5)-1,"rv":r.rolling(20,min_periods=15).std()*252**.5}
    F={k:v.where(has) for k,v in F.items()}; F["iv_rv"]=F["iv"]/F["rv"]
    return F
def fwd(U,H=(1,3,5,10),lag=0):
    o={}
    for h in H:
        f=U.shift(-h-lag)/U.shift(-lag)-1; o[h]=f.where(f.abs()<.6)
    return o

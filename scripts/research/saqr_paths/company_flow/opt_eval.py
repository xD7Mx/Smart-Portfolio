# كلُّ عقدٍ اختير يُحسب: ما قُرئ سعرُه بسعره، وما غاب عن اللقطة بقيمته من سعر السهم يومَها وتقلّبِه (ناقصاً فرقَه)، وما انتهى بقيمته الجوهريّة
import numpy as np,pandas as pd,duckdb
from scipy.special import ndtr
SP="/tmp/saqr_lab"
def table(cache=[None]):
    if cache[0] is not None: return cache[0]
    p=pd.concat([pd.read_pickle(f"{SP}/opt_all_{l}.pkl") for l in (20089,20449)],ignore_index=True)
    q=duckdb.sql(f"select * from read_parquet('{SP}/px.parquet')").df(); n=q.groupby("dd").s.nunique(); day=np.sort(n[n>600].index.to_numpy())
    U=q.pivot(index="dd",columns="s",values="u").reindex(day).ffill(limit=5); V=q.assign(v=q.str/np.sqrt(q.dte/365)/.8).pivot(index="dd",columns="s",values="v").reindex(day).ffill(limit=5)
    ui,vi=U.to_numpy(),V.to_numpy(); r=np.searchsorted(day,p.dd.to_numpy()); cc=U.columns.get_indexer(p.s); k=(p.u*(1+np.where(p.c,p.m,-p.m))).to_numpy(); sg=np.where(p.c,1,-1); sp=(1-p.b/p.a).to_numpy(); ex=(p.dd+p.dte).to_numpy()
    u0,mid,T0=p.u.to_numpy(float),((p.a+p.b)/2).to_numpy(float),p.dte.to_numpy()/365; lo,hi=np.full(len(p),.02),np.full(len(p),5.)
    def bsv(u,s): d=np.log(u/k)/s+s/2; return sg*(u*ndtr(sg*d)-k*ndtr(sg*(d-s)))
    for _ in range(40): x=(lo+hi)/2; f=bsv(u0,x*np.sqrt(T0))<mid; lo,hi=np.where(f,x,lo),np.where(f,hi,x)
    own=(lo+hi)/2; v0=np.clip(vi[r,cc],.05,4)                                   # تقلّبُ العقد نفسِه ساعةَ الشراء، ويتحرّك بحركة تقلّب سهمه
    B=p[[f"h{h}" for h in range(1,11)]].to_numpy(float); est=np.zeros_like(B,bool); fin=np.zeros_like(B,bool)
    for h in range(10):
        j=r+h+1; ok=j<len(day); jj=np.minimum(j,len(day)-1); u,v,t=ui[jj,cc],np.clip(own*np.clip(vi[jj,cc]/v0,.4,2.5),.03,5),(ex-day[jj])
        dead=t<=0; je=np.minimum(np.searchsorted(day,ex,side="right")-1,len(day)-1); u=np.where(dead,ui[je,cc],u)
        s=v*np.sqrt(np.maximum(t,.5)/365); d1=np.log(u/k)/s+s/2; bs=sg*(u*ndtr(sg*d1)-k*ndtr(sg*(d1-s))); it=np.maximum(sg*(u-k),0)
        val=np.where(dead,it,np.maximum(bs*(1-sp),it*.97)); miss=~np.isfinite(B[:,h]); B[:,h]=np.where(ok&miss,val,np.where(ok,B[:,h],np.nan)); est[:,h]=miss; fin[:,h]=dead
    cache[0]=(p,B,est); return cache[0]
def outcomes(T=.4,H=10,stop=None):
    p,B,est=table(); p=p.copy(); a=p.a.to_numpy(float); b=B[:,:H]; g=b>=(1+T)*a[:,None]-1e-9; first=np.where(g.any(1),g.argmax(1),H); 
    r=np.where(first<H,T,b[:,-1]/a-1); r=np.maximum(r,-1); at=np.minimum(first,H-1); p["hit"]=first<H; p["r"]=r; p["est"]=est[np.arange(len(p)),at]
    return p[np.isfinite(b).all(1)].drop(columns=[f"h{h}" for h in range(1,11)])
if __name__=="__main__":
    for H in (3,5,10):
        p=outcomes(.4,H); p=p[1-p.b/p.a<=.06]; g=p.groupby(["kind","c"]).agg(n=("r","size"),hit=("hit","mean"),r=("r","mean"),e=("est","mean"))
        print(H,"جلسات هدف 40٪ · فرقٌ ≤6٪:"," · ".join(f"{'محفظة' if k[0]=='A' else 'عند السعر'} {'كول' if k[1] else 'بوت'} {int(v.n)}: بلغ {100*v.hit:.0f}٪ متوسّط {100*v.r:+.1f}٪ مقدَّر {100*v.e:.0f}٪" for k,v in g.iterrows()))

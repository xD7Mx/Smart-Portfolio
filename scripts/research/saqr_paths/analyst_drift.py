"""‏H209 — خبرُ الشركة: أيمضي السهمُ في جهته بعد ظهوره بما يكفي ثمنَ عقد؟ تغيّرُ ترتيب المحلّلين، وتعديلُ تقديراتهم، وردُّ فعل السهم على أرباحه.

سعرُ السهم من تساوي الكول والبوت في عقوده (‏move_iv.py build). المصدر: ‏post-no-preference/earnings وoptions على DoltHub (‏CC BY-SA 4.0).
‏f العائدُ بعد كذا يوماً، و‏m ما زاد على SPY، و‏t على الأسابيع.

    PYTHONPATH=<duckdb> python analyst_drift.py <up.db> <مجلّد rank_score.csv وearnings_calendar.csv وeps_full.csv>
"""
import sys

import duckdb
import numpy as np
import pandas as pd

RAW = sys.argv[2]
c=duckdb.connect(); c.execute("set threads=3; set enable_progress_bar=false")
c.execute(f"attach '{sys.argv[1]}' as u (read_only)")
px=c.execute("select s,dd,px from u.sp where px>0 order by s,dd").df()
mk=px[px.s=="SPY"].set_index("dd").px


def fwd(ev,hs=(1,5,10,20)):
    # ev: s, d (يومُ المعرفة) — الدخولُ أوّلَ لقطةٍ بعده، والخروجُ أوّلَ لقطةٍ بعد h يوماً تقويميّاً
    out=[]
    g={s:(x.dd.values,x.px.values) for s,x in px.groupby("s")}
    for s,z in ev.groupby("s"):
        if s not in g: continue
        t,p=g[s]; i=np.searchsorted(t,z.d.values,side="right"); ok=(i<len(t)); z=z[ok]; i=i[ok]
        ok=(t[i]-z.d.values)<=4; z=z[ok].copy(); i=i[ok]
        z["e"]=t[i]; z["p0"]=p[i]
        for h in hs:
            j=np.searchsorted(t,t[i]+h); k=j<len(t); v=np.full(len(z),np.nan); jj=np.minimum(j,len(t)-1)
            good=k&(t[jj]-t[i]<=h+5); v[good]=p[jj[good]]/p[i[good]]-1; z[f"f{h}"]=v
        out.append(z)
    z=pd.concat(out)
    m0=mk.reindex(z.e.values).values
    for h in hs:
        i=np.searchsorted(mk.index.values,z.e.values+h); i=np.minimum(i,len(mk)-1); z[f"m{h}"]=z[f"f{h}"]-(mk.values[i]/m0-1)
    z=z[(z.f1.abs()<.6)|z.f1.isna()]
    return z
def show(nm,z,hs=(1,5,10,20)):
    a=[]
    for h in hs:
        for pre in "fm":
            x=z[f"{pre}{h}"].dropna().clip(-.6,1.5); g=x.groupby(z.loc[x.index].e//7).mean(); a.append(f"{pre}{h} {100*x.mean():+.2f}%(t{g.mean()/g.std()*len(g)**.5:+.1f})")
    print(nm,len(z)," ".join(a))

if __name__=="__main__":
    r=pd.read_csv(RAW+"/rank_score.csv",usecols=["date","act_symbol","rank"]); r["d"]=(pd.to_datetime(r.date)-pd.Timestamp("1970-01-01")).dt.days
    r=r[r.act_symbol.isin(set(px.s))].rename(columns={"act_symbol":"s"}).sort_values(["s","d"]).reset_index(drop=True); r["pr"]=r.groupby("s")["rank"].shift(); r["gap"]=r.d-r.groupby("s").d.shift()
    print(len(r),r.s.nunique(),r["rank"].value_counts().to_dict())
    r=r[(r.d>=17900)&(r.gap<=21)]
    for nm,m in (("صار شراءً قويّاً",(r["rank"]=="Strong Buy")&(r.pr!="Strong Buy")),("بقي شراءً قويّاً",(r["rank"]=="Strong Buy")&(r.pr=="Strong Buy")),("صار بيعاً قويّاً",(r["rank"]=="Strong Sell")&(r.pr!="Strong Sell")),("قفز درجتين",(r["rank"].isin(["Strong Buy"]))&(r.pr.isin(["Hold","Sell","Strong Sell"]))),("هبط درجتين",(r["rank"].isin(["Strong Sell"]))&(r.pr.isin(["Hold","Buy","Strong Buy"])))):
        z=fwd(r[m][["s","d"]]); show(nm,z); show("   منذ 11/2022",z[z.e>=19297])
    k=pd.read_csv(RAW+"/earnings_calendar.csv").rename(columns={"act_symbol":"s"}); k["d"]=(pd.to_datetime(k.date)-pd.Timestamp("1970-01-01")).dt.days
    k=k[k.s.isin(set(px.s))&(k.d<20810)]
    # ردُّ الفعل: آخرُ لقطةٍ قبل الإعلان إلى أوّل لقطةٍ بعده
    g={s:(x.dd.values,x.px.values) for s,x in px.groupby("s")}; rows=[]
    for s,z in k.groupby("s"):
        t,p=g[s]
        for d,w in zip(z.d.values,z.when.values):
            amc=str(w).startswith("After"); bmo=str(w).startswith("Before")
            if not(amc or bmo): continue
            i=np.searchsorted(t,d if bmo else d+1)-1; j=i+1   # i: آخرُ إغلاقٍ قبل الخبر
            if i<0 or j>=len(t) or t[j]-t[i]>4: continue
            rows.append((s,t[j],p[j]/p[i]-1))
    k=pd.DataFrame(rows,columns=["s","d","r"]); k=k[k.r.abs()<.6]; k["d"]-=1  # الدخولُ في لقطة ردِّ الفعل نفسِها (إغلاقُ يومه)
    k.to_pickle(RAW+"/../react.pkl"); print("إعلانات",len(k))
    z=fwd(k); 
    for lo,hi in ((-.6,-.1),(-.1,-.05),(-.05,-.02),(-.02,.02),(.02,.05),(.05,.1),(.1,.6)):
        m=(z.r>lo)&(z.r<=hi); show(f"ردُّ الفعل {lo:+.0%}..{hi:+.0%}",z[m]); show("   منذ 11/2022",z[m&(z.e>=19297)])
    # تعديلُ تقديرات السنة القادمة في أربعة أسابيع
    x=pd.read_csv(RAW+"/eps_full.csv",usecols=["date","act_symbol","period","period_end_date","consensus","count"],on_bad_lines="skip")
    x=x[(x.period=="Next Year")&x.act_symbol.isin(set(px.s))].dropna().rename(columns={"act_symbol":"s"})
    x["d"]=(pd.to_datetime(x.date,errors="coerce")-pd.Timestamp("1970-01-01")).dt.days; x=x.dropna().sort_values(["s","d"])
    x["d"]=x.d.astype(int); g=x.groupby(["s","period_end_date"]); x["p"]=g.consensus.shift(4); x["g"]=x.d-g.d.shift(4); x=x[(x.g<=45)&(x["count"]>=5)&(x.d>=17900)&(x.p.abs()>=.5)]
    x["v"]=(x.consensus-x.p)/x.p.abs(); x["q"]=x.groupby("d").v.rank(pct=True)
    print(len(x),x.d.min(),x.d.max())
    for nm,m in (("أعلى 2٪ رفعاً",x.q>.98),("أعلى عُشر",x.q>.9),("أدنى عُشر",x.q<=.1),("أدنى 2٪",x.q<=.02),("رفعٌ فوق 10٪",x.v>.1),("خفضٌ فوق 10٪",x.v<-.1)):
        z=fwd(x[m][["s","d"]]); show(nm,z); show("   منذ 11/2022",z[z.e>=19297])

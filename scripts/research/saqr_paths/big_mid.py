"""‏H214 — كم يرفع نموَّ القاعدة الأكبر أن يُشترى العقدان دون العرض، في الطريق إلى وسط العرض والطلب؟

    PYTHONPATH=<duckdb> python big_mid.py <مجلّد المصفوفات> <e.db>

المصدر: ‏Philipp D. Dubach، Historic Options Dataset، رخصة MIT (‏real_shapes.py build). وهو سقفٌ: لا يُعرف من التاريخ كم مرّةً يقبل السوقُ سعراً دون عرضه، ولا يُعرف إلا بأوامرَ حقيقيّة."""
import sys

OUT, DB = sys.argv[1], sys.argv[2]
sys.argv = ["x", OUT]
import duckdb  # noqa: E402
import numpy as np  # noqa: E402

import big_rule as B  # noqa: E402

L,R,SS,DD,n=B.L,B.R,B.SS,B.R.DD,B.R.n
con=duckdb.connect(DB,read_only=True); con.execute('set threads=1')
px=dict(con.execute("select dd,c from p where s='SPY'").fetchall())
con.execute("create or replace temp table nx(d int,x int)")
con.executemany("insert into nx values (?,?)",[(int(a),int(b)) for i,(a,b) in enumerate(zip(DD,DD[1:])) if L.night[i]])
Q={}
for d,k,c,b,a in con.execute("select d,k,c,b,a from e join nx on dd=d and ee=x where s='SPY' and a>0 and b>=0 and a>=b").fetchall(): Q.setdefault(d,({},{}))[0 if c else 1][round(float(k),2)]=(b,a)
M={z:{w:np.full(n,np.nan) for w in B.W} for z in (-.5,-.75)}
for i in np.where(L.night)[0]:
    d=int(DD[i])
    if d not in Q: continue
    C,P=Q[d]; K=np.array(sorted(set(C)&set(P)))
    if len(K)<8: continue
    s0,f=px[d],px[d]/733; near=lambda x:K[np.argmin(np.abs(K-x))]
    for z in M:
        a=near(s0*np.exp(z*L.sg[i]))
        for w in B.W:
            b=near(a-w*f)
            if b>=a: continue
            h=a-b; m=lambda D,k:sum(D[k])/2
            M[z][w][i]=min(h-(m(P,a)-m(P,b)),m(C,b)-m(C,a))/h*w*100
I=np.where(L.night)[0]
for z in M:
    c=B.LEG[z][0]; print(z,'فرقُ العرض عن الوسط بعرض 3:',np.round(np.nanmedian((c[3]-M[z][3])[I]),1),'بعرض 1',np.round(np.nanmedian((c[1]-M[z][1])[I]),1))
last=np.where(np.isfinite(L.sg))[0][-1]-64
base={z:B.LEG[z] for z in M}
for lab,lo,hi in (("2016-22",16800,R.CUT),("22-25",R.CUT,99999)):
    S=np.where((DD>=lo)&(DD<hi)&(np.arange(n)<last))[0]
    for z,f in ((-.75,.75),(-.5,.2)):
        for nm,t in (("بالعرض",0),("ثلثُ الطريق إلى الوسط",1/3),("نصفُه",.5),("بالوسط",1)):
            c0,v=base[z]; B.LEG[z]=({w:c0[w]-t*np.maximum(c0[w]-M[z][w],0) if w in B.W else c0[w] for w in c0},v)
            A=[B.life(z,f,s,63,True,True) for s in S]; X=np.array([a[0] for a in A]); e=X[:,63]
            print(lab,z,nm,f"ثلاثة {np.median(e):.0f}$ أسبوع {100*((np.median(e)/250)**(5/63)-1):+.1f}% مركب {100*(np.exp(np.log(np.maximum(e,1)/250).mean()*5/63)-1):+.2f}% أوامر {np.mean([len(a[1]) for a in A]):.1f}")
        B.LEG[z]=base[z]

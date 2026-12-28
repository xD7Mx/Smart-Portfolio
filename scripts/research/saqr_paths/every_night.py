"""كلُّ ليلة، من الجهتين، بسعر السوق المسجَّل: هل يربح عقدُ الغد (يدفع 100$) حين تكون عمولتُه كما ظهرت؟"""
import sys, math, duckdb, numpy as np
c=duckdb.connect(sys.argv[1],read_only=True); c.execute("set threads=1"); S=sys.argv[2] if len(sys.argv)>2 else "SPY"
px=c.execute("select dd,o,h,l,c from p where s=? order by dd",[S]).fetchall()
D=[int(r[0]) for r in px]; C=np.array([r[4] for r in px]); O=np.array([r[1] for r in px]); H=np.array([r[2] for r in px]); Lw=np.array([r[3] for r in px]); ix={d:i for i,d in enumerate(D)}
c.execute("create temp table n(dd integer, ee integer)"); c.executemany("insert into n values(?,?)",list(zip(D,D[1:])))
rows=c.execute("select e.dd,e.k,e.c,e.b,e.a from e join n on e.dd=n.dd and e.ee=n.ee where e.s=? and e.a>0 and e.b>=0 and e.a>=e.b order by e.dd,e.k",[S]).fetchall()
B={}
for d,k,cc,b,a in rows: B.setdefault(int(d),([],[]))[0 if cc else 1].append((float(k),(b+a)/2))
T=(.75,.80,.85,.90,.94)
R={(s,t):np.full((len(D),2),np.nan) for s in "ud" for t in T}          # u: يدفع إن أغلق فوق الحدّ · d: إن أغلق دونه
for d,(cl,pt) in B.items():
    i=ix[d]; s0=C[i]; w=s0/733
    for side,q in (("u",pt),("d",cl)):
        q=[x for x in q if (x[0]<=s0*1.01 if side=="u" else x[0]>=s0*.99)]
        if len(q)<8: continue
        k=np.array([x[0] for x in q]); m=np.array([x[1] for x in q])
        g=np.arange(k[0]+w,k[-1]-w,w*.5)
        if len(g)<4: continue
        dif=np.interp(g+w,k,m)-np.interp(g-w,k,m); pr=1-(dif if side=="u" else -dif)/(2*w)
        for t in T:
            j=int(np.argmin(abs(pr-t)))
            if abs(pr[j]-t)<.02: R[side,t][i]=pr[j],(C[i+1]>=g[j] if side=="u" else C[i+1]<g[j])
E3=((0,16800),(16800,19297),(19297,99999)); DD=np.array(D)
ma=lambda n:np.array([C[max(0,i-n+1):i+1].mean() for i in range(len(C))])
r=np.r_[0,C[1:]/C[:-1]-1]; m200,m50=ma(200),ma(50); hi20=np.array([C[max(0,i-19):i+1].max() for i in range(len(C))]); lo20=np.array([C[max(0,i-19):i+1].min() for i in range(len(C))])
sd=np.array([r[max(0,i-19):i+1].std() for i in range(len(C))])+1e-9
def rsi(n):
    o=np.full(len(C),50.); u=dn=0.
    for i in range(1,len(C)):
        x=C[i]-C[i-1]; u=(u*(n-1)+max(x,0))/n; dn=(dn*(n-1)+max(-x,0))/n; o[i]=100*u/(u+dn+1e-12)
    return o
r2=rsi(2); wd=np.array([(d+3)%7 for d in D]); rng=(C-Lw)/(H-Lw+1e-9); up=C>m200
sig=up&(C>=hi20-1e-9); al=np.ones(len(C),bool)
ST={"كلُّ الليالي":al,"ليلةُ الإشارة":sig,"غيرُ ليلة الإشارة":~sig,"فوق 200 بلا إشارة":up&~sig,"تحت 200":~up,"فوق 200 وفوق 50":up&(C>m50)&~sig,"فوق 200 ودون 50":up&(C<=m50),
 "يومٌ هابطٌ فوق 200":up&(r<0),"يومٌ صاعدٌ بلا إشارة فوق 200":up&(r>0)&~sig,"RSI2<10 فوق 200":up&(r2<10),"RSI2<10 تحت 200":~up&(r2<10),"RSI2>90 بلا إشارة":(r2>90)&~sig,"RSI2>90 تحت 200":(r2>90)&~up,
 "قاعُ 20":C<=lo20+1e-9,"هبوطٌ أكبرُ من حركةٍ ونصف":r<-1.5*sd,"صعودٌ أكبرُ من حركةٍ ونصف":r>1.5*sd,"إغلاقٌ عند قمّة اليوم بلا إشارة":(rng>.9)&~sig,"إغلاقٌ عند قاع اليوم":rng<.1,"تقلّبٌ هادئٌ بلا إشارة":(sd<.006)&~sig,"تقلّبٌ مرتفع":sd>.012,
 **{f"يومُ {n}":wd==v for v,n in enumerate(("الاثنين","الثلاثاء","الأربعاء","الخميس","الجمعة"))}}
def stat(a,m,fee,over=.015):
    o=[]
    for lo,h in E3:
        x=m&(DD>=lo)&(DD<h)&np.isfinite(a[:,0]); n=int(x.sum())
        if n<25: o.append(None); continue
        cst=100*np.minimum(.99,np.ceil(100*(a[x,0]+over)-1e-6)/100); g=100*a[x,1]-cst-fee; o.append((n,100*a[x,1].mean(),g.mean(),g.mean()/(g.std()/math.sqrt(n)+1e-9),cst.mean()))
    return o
if __name__=="__main__":
    f=lambda o:" ‖ ".join("—" if x is None else f"{x[0]}: {x[1]:.0f}٪ {x[2]:+.1f}$ (t {x[3]:+.1f})" for x in o)
    print(S,"ليالٍ لها عقدُ غد:",len(B))
    for side,nm in (("u","فوق الحدّ"),("d","دون الحدّ")):
        for t in T: print(nm,t,"| 0.25$:",f(stat(R[side,t],al,.25)),"| وفي 2.4$:"," ".join("—" if x is None else f"{x[2]:+.1f}" for x in stat(R[side,t],al,2.4)))
    print("\nما ربح في العهود الثلاثة بعمولة 0.25$ ونجح 80٪ فأكثر:")
    k=0
    for nm,m in ST.items():
        for side in "ud":
            for t in T:
                o=stat(R[side,t],m,.25); k+=1
                if all(x and x[2]>0 and x[1]>=80 for x in o): print(" ",nm,"فوق" if side=="u" else "دون",t,"|",f(o),"| 2.4$:"," ".join(f"{x[2]:+.1f}" for x in stat(R[side,t],m,2.4)))
    print("عددُ الأوجه",k)

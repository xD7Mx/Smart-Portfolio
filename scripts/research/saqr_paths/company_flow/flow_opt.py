# حالاتُ التدفّق كلُّها بعقودها الفعليّة: كولٌ مع الكول وبوتٌ مع البوت وعكسُهما — النجاحُ عند +40٪ ومتوسّطُ الصفقة في أربعة أنصاف سنة
import sys; sys.path.insert(0,"/tmp/saqr_lab"); from flow_tab import *; import opt_eval as OE
src=open("flow_test.py").read(); a=src.index("S={"); b=src.index("P=[("); U,V,w=load(); F=feats(U,V,w); big=F["tot"].rolling(20,min_periods=10).median().shift()>np.log(2000); exec(src[a:b])
P=[(20089,20270),(20270,20454),(20454,20635),(20635,20900)]; k=0; best=[]
M={(sn,cn,lag):(sv&cv&big).shift(lag).fillna(False).to_numpy(bool) for sn,sv in S.items() for cn,cv in C.items() for lag in (0,1)}
dd=U.index.to_numpy(); per=np.searchsorted([x[0] for x in P],dd,side="right")-1
for H in (5,10):
    q0=OE.outcomes(.4,H); q0=q0[1-q0.b/q0.a<=.06]
    for kind in "AC":
        for side in (True,False):
            q=q0[(q0.kind==kind)&(q0.c==side)]; R=np.full(U.shape,np.nan); T_=np.full(U.shape,np.nan); ri,ci=U.index.get_indexer(q.dd),U.columns.get_indexer(q.s); g=(ri>=0)&(ci>=0); R[ri[g],ci[g]]=q.r[g]-.02; T_[ri[g],ci[g]]=q.hit[g]   # وسنتان من المئة عمولةً
            seen=np.isfinite(R)
            for (sn,cn,lag),m in M.items():
                a,b=np.where(m&seen); k+=1
                if len(a)<80: continue
                r,t=R[a,b],T_[a,b]; n=np.bincount(a); d=(np.bincount(a,r)/np.maximum(n,1))[n>0]; pp=per[a]
                best.append((r.mean(),d.mean()/(d.std()/len(d)**.5+1e-9),t.mean(),len(a),f"{sn} · {cn} · {'كول' if side else 'بوت'} {kind} {H} جلسات · بعد {lag}"," ".join(f"{(pp==x).sum()}:{100*t[pp==x].mean():.0f}٪/{100*r[pp==x].mean():+.0f}٪" for x in range(4) if (pp==x).any())))
print("الأوجه",k,"· ما بلغ ثمانين عقداً",len(best),"· متوسّطُها",f"{100*np.mean([b[0] for b in best]):+.1f}٪")
print("الأعلى متوسّطاً"); [print(f"  {100*b[0]:+.1f}٪ t{b[1]:+.1f} نجح {100*b[2]:.0f}٪ ({b[3]}) {b[4]} | {b[5]}") for b in sorted(best,reverse=True)[:14]]
print("الأعلى نجاحاً"); [print(f"  نجح {100*b[2]:.0f}٪ {100*b[0]:+.1f}٪ ({b[3]}) {b[4]} | {b[5]}") for b in sorted(best,key=lambda b:-b[2])[:8]]

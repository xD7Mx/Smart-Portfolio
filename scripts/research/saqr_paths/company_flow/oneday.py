# هل أثرُ الكول والبوت غيرُ الارتداد المعتاد؟ ثمّ عقدٌ يُشترى عند الإغلاق ويُباع غداً، بأسعارٍ مقروءة، على الأسماء ضيّقة الفرق
import sys; sys.path.insert(0,"/tmp/saqr_lab"); from flow_tab import *; import opt_eval as OE
U,V,w=load(); F=feats(U,V,w); G=fwd(U); big=F["tot"].rolling(20,min_periods=10).median().shift()>np.log(2000); P=[20089,20270,20454,20635]
X=G[1].where(big); X=X.sub(X.mean(axis=1),axis=0)
def st(m):
    y=X.where(m&big).mean(axis=1).dropna(); q=np.searchsorted(P,y.index,side="right"); return f"{100*y.mean():+.2f}٪ t{y.mean()/(y.std()/len(y)**.5):+.1f} ["+" ".join(f"{100*y[q==i].mean():+.1f}" for i in (1,2,3,4))+f"] ({int((m&big).sum().sum())})"
red,gr=F["r1"]<-.01,F["r1"]>.01; hc,hp=F["cp"]>np.log(4),F["cp"]<-np.log(1.3)
for n,m in (("كلُّ يومٍ أحمر",red),("أحمرُ بلا أغلبيّة كول",red&~hc),("أحمرُ وأغلبُها كول",red&hc),("كلُّ يومٍ أخضر",gr),("أخضرُ بلا أغلبيّة بوت",gr&~hp),("أخضرُ وأغلبُها بوت",gr&hp),("أحمرُ دون −3٪ وأغلبُها كول",(F["r1"]<-.03)&hc),("أخضرُ فوق 3٪ وأغلبُها بوت",(F["r1"]>.03)&hp)): print(n,st(m))
p=pd.concat([pd.read_pickle(f"{SP}/opt_all_{l}.pkl") for l in (20089,20449)],ignore_index=True); p["sp"]=1-p.b/p.a
for nm,m,c in (("أحمرُ وأغلبُها كول ← كول",red&hc,True),("أخضرُ وأغلبُها بوت ← بوت",gr&hp,False),("كلُّ يومٍ أحمر ← كول",red,True),("كلُّ يومٍ أخضر ← بوت",gr,False)):
    M=(m&big).stack(); M=M[M].index; k=pd.MultiIndex.from_arrays([p.dd,p.s]).isin(M)&(p.c==c)
    for kind in "AC":
        for lo,hi in ((0,.02),(.02,.04),(.04,.08)):
            q=p[k&(p.kind==kind)&(p.sp>=lo)&(p.sp<hi)]; ok=q.h1.notna(); z=q[ok]
            if len(z)<60: continue
            r=z.h1/z.a-1; y=r.groupby(z.dd).mean(); per=np.searchsorted(P,z.dd,side="right")
            print(f"  {nm} · {'محفظة' if kind=='A' else 'عند السعر'} · فرق {100*lo:.0f}–{100*hi:.0f}٪: {len(z)} (مقروء {100*ok.mean():.0f}٪) بيعٌ غداً: رابح {100*(r>0).mean():.0f}٪ · ‎+30٪ {100*(r>=.3).mean():.0f}٪ · متوسّط {100*r.mean():+.1f}٪ t{y.mean()/(y.std()/len(y)**.5):+.1f} ["+" ".join(f"{100*r[per==i].mean():+.0f}" for i in (1,2,3,4))+"]")

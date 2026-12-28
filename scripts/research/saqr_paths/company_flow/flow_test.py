import sys; sys.path.insert(0,"/tmp/saqr_lab"); from flow_tab import *
U,V,w=load(); F=feats(U,V,w); LAG=int(sys.argv[1]) if len(sys.argv)>1 else 0
G=fwd(U,lag=LAG); big=F["tot"].rolling(20,min_periods=10).median().shift()>np.log(2000)          # شركاتٌ عقودُها متداولة
print("أيّام",int(F["cp"].notna().any(axis=1).sum()),"شركات",int(big.any().sum()),"شركة-يوم",int((big&F['cp'].notna()).sum().sum()),"· الدخولُ بعد",LAG)
S={"كفّةُ الكول تقفز (z>2)":F["zcp"]>2,"كفّةُ البوت تقفز (z<−2)":F["zcp"]<-2,"حجمُ الكول يقفز (z>2.5)":F["zc"]>2.5,"حجمُ البوت يقفز (z>2.5)":F["zp"]>2.5,
 "أسبوعُ كول (z>2)":F["cp5"]>2,"أسبوعُ بوت (z<−2)":F["cp5"]<-2,"مؤسّساتٌ كول (z>2.5)":F["zfc"]>2.5,"مؤسّساتٌ بوت (z>2.5)":F["zfp"]>2.5,"صافي المؤسّسات كول >5٪":F["fnet"]>.05,"صافي المؤسّسات بوت >5٪":F["fnet"]<-.05,
 "أغلبُها كول (4 إلى 1)":F["cp"]>np.log(4),"أغلبُها بوت (1.3 إلى 1)":F["cp"]<-np.log(1.3)}
C={"الكلّ":F["tot"]>0,"صاعد (فوق 50 و200)":(F["a50"]>0)&(F["a200"]>0),"هابط (دون 50 و200)":(F["a50"]<0)&(F["a200"]<0),"يومُها أخضر":F["r1"]>.01,"يومُها أحمر":F["r1"]<-.01,"قمّةُ 20 يوماً":F["hi20"]>=-1e-9,"قاعُ 20 يوماً":F["lo20"]<=1e-9}
P=[(20089,20270),(20270,20454),(20454,20635),(20635,20900)]
k=0
for sn,s in S.items():
    for cn,c in C.items():
        m=s&c&big; o=[]; k+=1
        for h in (1,5,10):
            x=G[h].where(big); x=x.sub(x.mean(axis=1),axis=0).where(m); y=x.mean(axis=1).dropna(); t=y.mean()/(y.std()/len(y)**.5+1e-12)*(1 if h==1 else h**-.5*1.0) if len(y)>10 else 0
            per=[y[(y.index>=a)&(y.index<b)].mean()*100 for a,b in P]
            o.append((h,100*y.mean(),t,per))
        if max(abs(a[2]) for a in o)>=float(sys.argv[2] if len(sys.argv)>2 else 2.2): print(f"{sn} · {cn} · {int(m.sum().sum())} | "+" | ".join(f"{h}: {a:+.2f}٪ t{t:+.1f} ["+" ".join(f"{q:+.1f}" for q in per)+"]" for h,a,t,per in o))
print("الأوجه",k)

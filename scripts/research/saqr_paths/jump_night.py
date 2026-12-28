"""‏H260 — عقدُ غدٍ أقربُ يربح نحو 30 أو 44٪ حين ينجح، في ليلة إشارةٍ نزل فيها مؤشّرُ الخوف: نجاحُه ونموُّ 250$ به أمام خطّة عقد الغد (المالك 2026-12-28).

    ERA=0 python3 jump_night.py <e.db> <مجلّد السلاسل>      (‏ERA=1 لما بعد 11/2022)
"""
import sys, json, math, datetime as dt, numpy as np
sys.argv=["binary_night.py",sys.argv[1],sys.argv[2],"250"]
import binary_night as X
from app.services.broker_big import share
R,B,L,N=X.R,X.B,X.L,X.N; last=np.where(np.isfinite(L.sg))[0][-1]-2
r=json.load(open("data/daily/VIX.json"))["chart"]["result"][0]; q=r["indicators"]["quote"][0]["close"]
V={dt.date.fromtimestamp(t).toordinal()-719163:v for t,v in zip(r["timestamp"],q) if v}
v=np.array([V.get(int(d),np.nan) for d in R.DD]); UP=np.r_[False,v[1:]>v[:-1]]
print("ليالي الإشارة: عدُّها",int(N.sum()),"· صعد فيها الخوف",int((N&UP).sum()))

import os
ES={}
for z in X.Z:
    a=np.full(R.n,np.nan)
    for i in np.where(N)[0]:
        vol=R.G.u[i]*100*math.sqrt(252)
        if 4<vol<100: a[i]=B.RP.ask(X.F,math.floor(X.F*math.exp(z*X.RG.VOL_K*vol/100/math.sqrt(252))+1e-9),vol,"C")
    ES[z]=a
def run(ix,dn,up,fee,over=.015):
    cash,back,p,g=B.B0,0.,[B.B0],[]
    for i in ix:
        free,cash=cash,cash+back; back,worth=0.,cash
        if N[i] and (w:=(up if UP[i] else dn)):
            z,m=w; e=ES[z][i]; pr=X.PR[z][i]
            if np.isfinite(e+pr):
                cap=min(X.TOP,round(e+X.ROOM,2)); s=min(.97,share(worth)*m)
                qn=0 if cap<e else min(int(s*worth/(100*e+fee)+1e-9),int(free/(100*cap+fee)+1e-9),6)
                if not qn and cap>=e and free>=100*cap+fee: qn=1
                c=min(.99,math.ceil(100*(pr+over)-1e-6)/100)
                if qn and c<=cap+1e-9:
                    cash-=qn*(100*c+fee); back=100.*qn*X.WIN[z][i]; g.append(back-qn*(100*c+fee))
        p.append(cash+back)
    return p,g
grow=lambda e:100*((np.median(e)/B.B0)**(5/63)-1)
lab,lo,hi=(("2016–10/2022",16800,R.CUT),("11/2022–12/2025",R.CUT,99999))[int(os.environ["ERA"])]
S=np.where((R.DD>=lo)&(R.DD<hi)&(np.arange(R.n)<last))[0]; IX=[]
for bl in (9,21,63):
    a=np.random.default_rng(3+bl).choice(S[:-bl],size=(130,63//bl)); IX.append((a[:,:,None]+np.arange(bl)).reshape(130,63))
IX=np.concatenate(IX)
T=[("خطّةُ الآن (بعيد، ونصفٌ حين يصعد)",(-1.,1),(-1.,.5))]+[(f"بُعد {z} بنصيب {m:.2f} حين ينزل · تُترك حين يصعد",(z,m),None) for z in (-.75,-.5,-.25) for m in (1,.6,.35)]+[(f"بُعد {z} بنصيب {m:.2f} حين ينزل · بعيدٌ بنصفٍ حين يصعد",(z,m),(-1.,.5)) for z in (-.5,) for m in (.6,.35)]
for z in (-1.,-.75,-.5,-.25):
    m=N&~UP&(R.DD>=lo)&(R.DD<hi)&np.isfinite(X.PR[z]); c=np.minimum(.99,np.ceil(100*(X.PR[z][m]+.015)-1e-6)/100); w=X.WIN[z][m]; print(lab,"· بُعد",z,"· الخوفُ نزل:",int(m.sum()),"ليلة · ثمنُه",f"{100*c.mean():.0f} · نجح {100*w.mean():.0f}٪ · يربح {100*(1/c.mean()-1):.0f}٪ حين ينجح · للصفقة {100*(((w-c)*100-2.29)/(100*c)).mean():+.1f}٪")
for fee in (2.29,):
    for nm,d,u in T:
        A=[run(i,d,u,fee) for i in IX]; P=np.array([a[0] for a in A]); t=np.array([x for a in A for x in a[1]])
        print(f"{lab} · {fee}$ · {nm}: الأسبوع {grow(P[:,63]):+.1f}٪ · نجح {100*(t>0).mean():.0f}٪ · 3 أشهر {np.median(P[:,63]):.0f}$ · العُشرُ الأدنى {np.quantile(P[:,63],.1):.0f}$ · دون النصف {100*(P.min(1)<125).mean():.0f}٪",flush=True)

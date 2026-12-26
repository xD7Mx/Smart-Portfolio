#!/usr/bin/env python3
"""‏H237 — نمطُ المالك القديم: عقدٌ واحدٌ رخيصٌ على المؤشّر كلَّ يوم، يُمسك إلى انتهائه (المالك 2026-12-26: «من يصمد في السوق لأطول وقت ممكن… صفقة واحدة ناجحة يعوض خسارته»).

عقدٌ بـ110 إلى 230$ قبيل الإغلاق بعمولته، على SPY وQQQ بأسعارهما الفعليّة (‏Philipp D. Dubach، رخصة MIT)، لجلسةٍ وجلستين وخمس، في سبع أحوالٍ وثلاثة عهود.
النتيجةُ: مرفوض — النجاحُ 20 إلى 33٪، والرابحُ الكبيرُ نادرٌ لا يغطّي ما قبله، إلا كولَ خمس جلساتٍ بعد نزولٍ فوق متوسّط 200 (‏t ≤ 1.4).

    python one_contract.py <مجلّد أسعار SPY وQQQ>
"""
import sys

ETF, sys.argv = sys.argv[1], ["x"]
import numpy as np                                                    # noqa: E402

import real_shapes as R                                               # noqa: E402

D=R.DD;G=R.G;n=R.n
c=np.array(G.D.c if hasattr(G.D,"c") else G.D.C,float)
ma=np.array([np.nan if i<199 else c[i-199:i+1].mean() for i in range(n)]);r1=np.r_[np.nan,c[1:]/c[:-1]-1]
hi20=np.array([i>=19 and c[i]>=c[i-19:i+1].max() for i in range(n)])
lo5=np.array([i>=4 and c[i]<=c[i-4:i+1].min() for i in range(n)])
up=c>ma
S={"كلّ يوم":np.ones(n,bool),"فوق متوسّط 200":up,"تحته":~up,"ليلةُ الإشارة":up&hi20,"يومٌ هابط >1٪":r1<-.01,"قاعُ خمسة فوق 200":lo5&up,"قاعُ خمسة تحت 200":lo5&~up}
ERA=((13500,16800),(16800,19297),(19297,99999))
iC=[i for i,x in enumerate(R.NAMES) if x.startswith("كول")];iP=[i for i,x in enumerate(R.NAMES) if x.startswith("بوت")]
def series(s,H,cols,lo,hi):
    X,sg,C=R.load(ETF,s+(str(H) if H>1 else ""))
    A=np.where(np.isfinite(X[:,cols])&(C[:,cols]>=lo)&(C[:,cols]<=hi),np.abs(C[:,cols]-(lo+hi)/2),np.inf)
    j=A.argmin(1);ok=np.isfinite(A[np.arange(n),j]);x=np.where(ok,X[np.arange(n),np.array(cols)[j]],np.nan);return x
for s in ("SPY","QQQ"):
  for H in (1,2,5):
    for nm,cols in (("كول",iC),("بوت",iP)):
        x=series(s,H,cols,110,230)
        for k,m in S.items():
            o=[]
            for a,b in ERA:
                y=x[m&(D>=a)&(D<b)];y=y[np.isfinite(y)]
                if len(y)<30:o.append(f"{len(y)}");continue
                e=y-1;o.append(f"{len(y)} نجح {100*(e>0).mean():.0f}٪ ×3 {100*(y>=3).mean():.0f}٪ ×5 {100*(y>=5).mean():.1f}٪ أعلى ×{y.max():.0f} وسط {100*e.mean():+.0f}٪ t{e.mean()/e.std()*len(y)**.5:+.1f}")
            print(s,H,nm,k,"|"," | ".join(o),flush=True)

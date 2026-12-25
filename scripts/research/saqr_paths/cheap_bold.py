"""‏H224 — ليلةَ الإشارة بشكلٍ جريءٍ رخيص: كلُّ شكلٍ من عقود SPY كلفتُه 110$ فأقلّ، بعد عمولةٍ كاملة، في العهدين. لا يُطبع إلا ما ربح فيهما معاً.

    PYTHONPATH=<duckdb> python cheap_bold.py <مجلّد المصفوفات>

الأسعار: ‏Philipp D. Dubach، Historic Options Dataset، رخصة MIT."""
import numpy as np

import aim10 as A

L, R, N = A.L, A.R, A.L.night
X,sg,C=L.X,L.sg,L.C
I=np.where(N&(R.DD>=16800))[0]
era=[("قديم",R.DD[I]<R.CUT),("حديث",R.DD[I]>=R.CUT)]
print("ليالي الإشارة: كلُّ شكلٍ بعد عمولةٍ كاملة 2.4$ (كلفتُه ≤ 110$)")
for j,nm in enumerate(R.NAMES):
    three=float(nm.split()[-1]) if "عرض" in nm else 1
    fee0=100*R.FEE*three/3 if "عرض" in nm else 100*R.FEE
    c=C[I,j]-fee0; fee=2.4 if "عرض" in nm else 1.2
    if not np.nanmedian(c)<=110: continue
    p=X[I,j]*C[I,j]-c-fee
    o=[]
    for lab,m in era:
        q=p[m&np.isfinite(p)]
        if len(q)<40: break
        o.append((q.mean()/q.std()*len(q)**.5,f"{lab} نجح {100*(q>0).mean():.0f}٪ {q.mean():+.1f}$ على {np.nanmedian(c[m]):.0f}$ t {q.mean()/q.std()*len(q)**.5:+.1f} أعلاه {q.max():.0f}$"))
    if len(o)==2 and min(o[0][0],o[1][0])>0.5: print(f"  {nm}: "+" · ".join(x[1] for x in o))

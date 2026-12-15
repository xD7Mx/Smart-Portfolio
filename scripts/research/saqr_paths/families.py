import os
import numpy as np, json
from collections import Counter
ax=json.load(open(f"p2_axes{os.environ.get('TAG', '')}.json")); rules=[tuple(r) for r in ax["rules"]]; U=ax["univ"]; M=ax["money"]; D=ax["dtes"]; E=ax["exits"]
z=np.load(f"edge_full{os.environ.get('TAG', '')}.npz")
R={k[2:]:z[k] for k in z.files if k.startswith("R_")}
sel=R["acc"]&(R["t_is"]>=2.5)&(R["t_oos"]>=2.5)&(R["frac"]>=0.6)
sel[:,4:]=False
ix=np.argwhere(sel)
rows=[]
for r,u,s,e in ix:
    rows.append(dict(sig=rules[r][0],flt=rules[r][1],univ=U[u],money=M[s//len(D)],dte=D[s%len(D)],exit=E[e],
      m_is=float(R["m_is"][r,u,s,e]),m_oos=float(R["m_oos"][r,u,s,e]),e_is=float(R["e_is"][r,u,s,e]),e_oos=float(R["e_oos"][r,u,s,e]),
      t_is=float(R["t_is"][r,u,s,e]),t_oos=float(R["t_oos"][r,u,s,e]),n=int(R["n_is"][r,u,s,e]+R["n_oos"][r,u,s,e]),frac=float(R["frac"][r,u,s,e])))
json.dump(rows,open(f"tier1{os.environ.get('TAG', '')}.json","w"),ensure_ascii=False)
print(len(rows))
for k in ("sig","flt","univ","money","dte","exit"):
    print(k, Counter(x[k] for x in rows).most_common(14))
fam=Counter((x["sig"],x["flt"],x["univ"]) for x in rows)
print("عائلاتُ (إشارة×مرشّح×رموز):",len(fam))
for f,c in fam.most_common(40): 
    xs=[x for x in rows if (x["sig"],x["flt"],x["univ"])==f]; b=max(xs,key=lambda x:x["t_oos"])
    print(f, c, f"أفضلها: {b['money']}/{b['dte']}/{b['exit']} داخل {b['m_is']:+.0%} خارج {b['m_oos']:+.0%} ميزة {b['e_oos']:+.0%} t={b['t_oos']:.1f} n={b['n']}")

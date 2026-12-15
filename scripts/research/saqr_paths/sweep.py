import os
import numpy as np, json, sys, os
sys.argv=["x"]
exec(open("edge.py").read().split("jp = judge(Sp, Cp)")[0])
def metr(S,C):
    j=judge(S,C); return {k:j[k] for k in ("acc","e_is","e_oos","t_is","t_oos","frac","n_is","n_oos","m_is","m_oos")}
P=metr(Sp,Cp); del Sp
Sr,Wr,Cr=load("real"); Rm=metr(Sr,Cr)
np.savez_compressed(f"edge_full{os.environ.get('TAG', '')}.npz", **{"R_"+k:v for k,v in Rm.items()}, **{"P_"+k:v for k,v in P.items()})
U=np.arange(len(UNIV))
for tmin in (1.5,2,2.5,3,3.5,4):
  for fr in (0.6,0.7,0.8):
    for grp_only in (False,True):
      def cnt(M):
        a=M["acc"]&(M["t_is"]>=tmin)&(M["t_oos"]>=tmin)&(M["frac"]>=fr)
        if grp_only: a=a[:,:4]
        return int(a.sum())
      r,p=cnt(Rm),cnt(P)
      print(f"t≥{tmin} سنين≥{fr} {'عائلات' if grp_only else 'الكل'}: حقيقية {r:,} · وهمية {p:,} · نسبةُ الحظّ {p/max(r,1):.0%}")

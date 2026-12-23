"""200$ بالنظام المثبَّت (‏D1116: الارتداد، ثمّ العقدُ إلى نحو 400$، ثمّ النطاق) في كلّ سنةٍ من 2022: نهايتُها وأدناها وأسابيعُها. المؤشّرُ والأسهمُ حقيقيّة، وسعرُ العقد محسوب."""
import sys; sys.dont_write_bytecode=True; sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
import numpy as np, range_daily as R
D,reb,busy=R.with_rebound(); days=[i for i in np.where(D.sig&~busy)[0] if not np.isnan(D.x1[i])]; bk=R.Book(D,reb,days,R.CURVE["كما عويِر"],R.AR.choose); bx=R.Book(D,reb,days,R.CURVE["أغلى 5٪"],R.AR.choose)
print("آخر يوم",D.d[-1])
for a,b in (("2022-05-16","2023-05-16"),("2023-01-03","2024-01-01"),("2024-01-02","2025-01-01"),("2025-01-02","2026-01-01"),("2026-01-02","2027"),("2026-07-01","2027"),("2026-10-01","2027"),("2026-11-16","2027")):
    i,e=int(np.searchsorted(D.d,a)),min(int(np.searchsorted(D.d,b)),D.n-1); p,w=bk.walk(i,e-i,200.0); p2,_=bx.walk(i,e-i,200.0)
    wk=[(p[min(k+5,len(p)-1)]/p[k]-1) for k in range(0,len(p)-1,5)]
    print(f"{a} → {D.d[e-1]}: 200$ → {p[-1]:.0f}$ (بأسعارٍ أغلى 5٪ {p2[-1]:.0f}$) أدنى {p.min():.0f} · ليالٍ {len(w)} ربحت {sum(w)} · أيّامُ ارتداد {int((reb[i:e]!=0).sum())} · أسابيع خضراء {sum(x>.001 for x in wk)} حمراء {sum(x<-.001 for x in wk)} ساكنة {sum(abs(x)<=.001 for x in wk)} · أفضلُ أسبوع {max(wk)*100:+.0f}%")
last=[i for i in days if D.d[i]>="2026-10-01"]
for i in last: 
    k=R.AR.one(R.LEVEL,D.v1[i]); a,w=bk._leg(i,"C",k["k"]); print("  ",D.d[i],"VIX1D",D.v1[i],"تكلفة",round(100*a,1),"ربح" if w else "خسارة",round(100*(w-a),1),"حركة الغد",f"{D.x1[i]*100:+.2f}%")

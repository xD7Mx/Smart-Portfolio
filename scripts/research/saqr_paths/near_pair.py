"""‏H133 · ‏D1143 — لو كفى نجاحُ 80٪ (المالك 2026-12-23: «لنتنازل قليلا ونقول ان النجاح يكون 80% واكثر هل سيساعد هذا التنازل بايجاد استراتيجية رابحة»).

    python near_pair.py nights           # عقدا XSP في كلّ نوع ليالٍ منذ 1990 بأبعادٍ وعروضٍ: ما نجح 80٪ فأكثر وربح في العهدين
    python near_pair.py walk [0.92]      # محفظةٌ من 866.7$ من 1,163 بدايةً كحالها اليوم: متى تبلغ 1,000$ وما تصير في سنة — والرقمُ لعلاوةٍ أقلَّ من المحسوب

الأبعادُ في ‏nights بـVIX1D كاملاً، وفي ‏walk بوحدة الخادم (‏0.9×VIX1D). والسعرُ محسوب: قيس على أسعارٍ حقيقيّةٍ في ثلاث جلساتٍ فكان الحقيقيُّ بين دون المحسوب بـ3 إلى 6$ وفوقه بـ4$."""
import sys

ARGS, sys.argv = sys.argv[1:], ["x", "none"]
import numpy as np  # noqa: E402
import put_spread as Q  # noqa: E402


def nights():
    F,D,u,E,N,P=Q.F,Q.D,Q.u,Q.E,Q.N,Q.P; yr=D.yr
    hot=np.r_[np.nan,D.vix[1:]/D.vix[:-1]-1]<=-.05; vd=np.r_[np.nan,D.vix[1:]/D.vix[:-1]-1]
    ab=D.c>D.ma; hi=Q.hi20; near=D.c/hi-1
    N=dict(N); ok=N["كلّ الليالي"]; sig=N["القوّة"]
    N["القوّة ويهبط VIX 5%"]=sig&hot; N["يهبط VIX 5% فوق 200 بلا قوّة"]=ok&ab&hot&~sig; N["يهبط VIX 5% تحت 200"]=ok&~ab&hot; N["دون القمّة بأقلّ من 0.5% فوق 200"]=ok&ab&~sig&(near>-.005); N["دون القمّة 0.5–1% فوق 200"]=ok&ab&~sig&(near<=-.005)&(near>-.01); N["فوق 200 كلّها بلا قوّة"]=ok&ab&~sig
    N["VIX1D رخيص (تحت 9D×.8) فوق 200"]=ok&ab&(Q.term<.8); N["VIX1D غالٍ (فوق 9D×.95) فوق 200"]=ok&ab&(Q.term>.95)
    t=lambda a:a.mean()/a.std(ddof=1)*len(a)**.5 if len(a)>20 else np.nan
    print("══ ليالي القوّة: نجاحٌ أقلّ مقابل ربحٍ أكبر (عرض 3، عمولة 2.4)")
    def one(day,z,w,com=2.4):
        k=np.floor(F*np.exp(z*u)+1e-9); i=np.where(day&(k>=701+w)&(k<=740))[0]; kk=k[i].astype(int)
        cost=100*w-100*(P[i,kk-700]-P[i,kk-700-w])+(1.2 if w>1 else .8)+com; return i,cost,100*w-cost-100*np.clip(kk-E[i],0,w)
    for nm in ("القوّة","القوّة ويهبط VIX 5%"):
        for z in (0.,-.1,-.2,-.3,-.4,-.5,-.6,-.8):
            i,c,p=one(N[nm],z,3); n=yr[i]>=2013; m=yr[i]>=2023; print(f"{nm} {z}: {n.sum()/14:.0f}/سنة نجح {100*np.mean(p[~n]>0):.0f}|{100*np.mean(p[n]>0):.0f}|{100*np.mean(p[m]>0):.0f}% كلفة {c[n].mean():.0f}$ ربح {p[~n].mean():+.1f}|{p[n].mean():+.1f}|{p[m].mean():+.1f}$ (t {t(p[~n]):.1f}|{t(p[n]):.1f}) عائد {100*p[n].sum()/c[n].sum():+.1f}% وسيط الرابحة {np.median(p[n][p[n]>0]):.0f}$")
    print("══ كلّ نوع ليالٍ × بُعد: ما نجح 80% فأكثر وربح في العهدين و t>2 في كليهما")
    hits=0;tot=0
    for nm,day in N.items():
        if "القوّة"==nm: continue
        for w in (1,3,5):
            for z in (0.,-.2,-.4,-.6,-.8,-1.0,-1.3,-1.6):
                i,c,p=one(day,z,w); n=yr[i]>=2013; tot+=1
                if n.sum()<40 or (~n).sum()<40: continue
                if np.mean(p[n]>0)>=.8 and np.mean(p[~n]>0)>=.8 and p[n].mean()>0 and p[~n].mean()>0:
                    hits+=1; print(f"  {nm} عرض {w} بُعد {z}: {n.sum()/14:.0f}/سنة نجح {100*np.mean(p[~n]>0):.0f}|{100*np.mean(p[n]>0):.0f}% ربح {p[~n].mean():+.1f}|{p[n].mean():+.1f}$ (t {t(p[~n]):.1f}|{t(p[n]):.1f}) كلفة {c[n].mean():.0f}$")
    print(hits,"من",tot)


def book():
    F,D,u,E,N,P=Q.F,Q.D,Q.u,Q.E,Q.N,Q.P; yr=D.yr; n=D.n
    hot=np.r_[np.nan,D.vix[1:]/D.vix[:-1]-1]<=-.05; sig=N["القوّة"]; near=D.c/Q.hi20-1; ab=D.c>D.ma
    cheap=float(ARGS[1]) if len(ARGS) > 1 else 1.0; COM=2.4      # ‏cheap: علاوةٌ أقلّ من المحسوب
    def arr(zc,zh):
        z=np.where(hot,zh,zc); k=np.floor(F*np.exp(z*u)+1e-9); C=np.full((n,6),np.nan); W=np.full((n,6),np.nan)
        for w in (1,2,3,4,5):
            i=np.where(sig&(k>=701+w)&(k<=740))[0]; kk=k[i].astype(int); cr=100*(P[i,kk-700]-P[i,kk-700-w])*cheap; C[i,w]=100*w-cr+(1.2 if w>1 else .8); W[i,w]=100*w-100*np.clip(kk-E[i],0,w)
        return C,W
    def walk(C,W,share,hs,cap,starts,H,goal=None):
        out=[];
        for s in starts:
            c=cap; lo=c; hit=None; g=[]; c5=c; won=tot=0
            for h in range(H):
                j=s+h
                if j<n and sig[j] and not np.isnan(C[j,1]):
                    b=c*(hs if hot[j] else share); best=None
                    for w in (5,4,3,2,1):
                        q=int(min(6,max(b-COM,0)//C[j,w])) if C[j,w]>0 else 0
                        if q>=1 and (best is None or q*w>best[0]*best[1]): best=(q,w)
                    if best is None and C[j,1]+COM<=c*.98 and c<450: best=(1,1)
                    if best:
                        q,w=best; pl=q*(W[j,w]-C[j,w])-COM; c+=pl; tot+=1; won+=pl>0
                lo=min(lo,c)
                if hit is None and goal and c>=goal: hit=h+1
                if (h+1)%5==0: g.append(c/c5-1 if c5>0 else 0); c5=c
            out.append((c,lo,hit or 9999,np.mean(g),won,tot,max(g)))
        return np.array(out,float)
    st=np.where((yr>=2013)&ab&(near<0)&(near>-.012))[0]; st=st[(st<n-260)]
    print(f"علاوة ×{cheap} عمولة {COM}: {len(st)} بداية كحال اليوم منذ 2013")
    for nm,zc,zh in (("الخادم الآن −.8/−.7",-.72,-.63),("الخادم −.5/−.4",-.45,-.36),("الخادم −.4/−.3",-.36,-.27)):
        C,W=arr(zc,zh)
        for sh,hs in ((.20,.30),(.30,.30)):
            a=walk(C,W,sh,hs,866.7,st,125,1000.); b=walk(C,W,sh,hs,866.7,st[::3],250)
            print(f"{nm} حصّة {sh}/{hs}: إلى 1,000$ خلال 3/5/10/20/40 جلسة "+"/".join(f"{100*np.mean(a[:,2]<=h):.0f}" for h in (3,5,10,20,40))+f"% · سنة: وسيط {100*(np.median(b[:,0])/866.7-1):+.0f}% أسوأ عُشر {100*(np.percentile(b[:,0],10)/866.7-1):+.0f}% نجاح {100*b[:,4].sum()/b[:,5].sum():.0f}% صفقات {b[:,5].mean():.0f} · أدنى رصيد وسيط {np.median(b[:,1]):.0f}$ أسوأ {b[:,1].min():.0f}$ · الأسبوع {100*b[:,3].mean():+.2f}% أفضلُه وسيطاً {100*np.median(b[:,6]):+.0f}%")


if __name__ == "__main__":
    book() if ARGS[:1] == ["walk"] else nights()

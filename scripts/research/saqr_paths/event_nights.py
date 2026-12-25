"""‏H223 — ليالٍ جديدةٌ من الأحداث والشموع: إحدى وسبعون حالة (قرارُ الفائدة والوظائفُ والتضخّمُ والاستحقاقُ وآخرُ الشهر والقممُ والقيعانُ والفجواتُ والشموعُ ومؤشّرُ الخوف) على كلّ شكلٍ من عقود SPY وQQQ بأسعارها الحقيقيّة.

    PYTHONPATH=<duckdb> python event_nights.py <مجلّد المصفوفات>

ثمّ الحالاتُ نفسُها مُزاحةً في الزمن: فما نجح في العهدين معاً يُقابَل بما ينجح بالصدفة. وقراراتُ الفائدة 2010–2022 مكتوبةٌ من المعلوم العامّ (وكلُّها جلسات)، والوظائفُ أوّلُ جمعة والتضخّمُ الأربعاءُ الثاني تقريباً.
الأسعار: ‏Philipp D. Dubach، Historic Options Dataset، رخصة MIT."""
import sys
ARG=sys.argv[1:]; sys.argv=["x"]
import datetime as T
import numpy as np, re, html
import real_shapes as R
G,D,Q,n,DD=R.G,R.D,R.Q,R.n,R.DD
F="""2010-01-27 2010-03-16 2010-04-28 2010-06-23 2010-08-10 2010-09-21 2010-11-03 2010-12-14 2011-01-26 2011-03-15 2011-04-27 2011-06-22 2011-08-09 2011-09-21 2011-11-02 2011-12-13 2012-01-25 2012-03-13 2012-04-25 2012-06-20 2012-08-01 2012-09-13 2012-10-24 2012-12-12 2013-01-30 2013-03-20 2013-05-01 2013-06-19 2013-07-31 2013-09-18 2013-10-30 2013-12-18 2014-01-29 2014-03-19 2014-04-30 2014-06-18 2014-07-30 2014-09-17 2014-10-29 2014-12-17 2015-01-28 2015-03-18 2015-04-29 2015-06-17 2015-07-29 2015-09-17 2015-10-28 2015-12-16
2016-01-27 2016-03-16 2016-04-27 2016-06-15 2016-07-27 2016-09-21 2016-11-02 2016-12-14 2017-02-01 2017-03-15 2017-05-03 2017-06-14 2017-07-26 2017-09-20 2017-11-01 2017-12-13 2018-01-31 2018-03-21 2018-05-02 2018-06-13 2018-08-01 2018-09-26 2018-11-08 2018-12-19 2019-01-30 2019-03-20 2019-05-01 2019-06-19 2019-07-31 2019-09-18 2019-10-30 2019-12-11 2020-01-29 2020-04-29 2020-06-10 2020-07-29 2020-09-16 2020-11-05 2020-12-16 2021-01-27 2021-03-17 2021-04-28 2021-06-16 2021-07-28 2021-09-22 2021-11-03 2021-12-15 2022-01-26 2022-03-16 2022-05-04 2022-06-15 2022-07-27 2022-09-21 2022-11-02 2022-12-14
2023-02-01 2023-03-22 2023-05-03 2023-06-14 2023-07-26 2023-09-20 2023-11-01 2023-12-13 2024-01-31 2024-03-20 2024-05-01 2024-06-12 2024-07-31 2024-09-18 2024-11-07 2024-12-18 2025-01-29 2025-03-19 2025-05-07 2025-06-18 2025-07-30 2025-09-17 2025-10-29 2025-12-10""".split()
ds=[T.date.fromisoformat(x) for x in D.d]; ix={d:i for i,d in enumerate(D.d)}
miss=[x for x in F if x not in ix]
def at(days,k=0):
    m=np.zeros(n,bool)
    for x in days:
        if x in ix and 0<=ix[x]+k<n: m[ix[x]+k]=True
    return m
nfp=[]
for y in range(2010,2027):
    for mo in range(1,13):
        f=T.date(y,mo,1); f+=T.timedelta((4-f.weekday())%7)
        if f.day<=3 and mo in (1,): f+=T.timedelta(7)
        nfp.append(f.isoformat())
opx=[]
for y in range(2010,2027):
    for mo in range(1,13):
        f=T.date(y,mo,1); f+=T.timedelta((4-f.weekday())%7+14); opx.append(f.isoformat())
wkf=[]
for y in range(2010,2027):
    for mo in range(1,13):
        f=T.date(y,mo,1); f+=T.timedelta((2-f.weekday())%7+7)      # الأربعاء الثاني: موعد التضخّم الغالب تقريباً
        wkf.append(f.isoformat())
c=D.c; o,h,l=(getattr(D,k,None) for k in "ohl")
def roll(x,k,f): return np.array([np.nan if i<k else f(x[i-k:i]) for i in range(n)])
mon=np.array([d.month for d in ds]); last=np.r_[mon[1:]!=mon[:-1],False]; first=np.r_[False,mon[1:]!=mon[:-1]]
near=lambda m,k: np.array([m[max(0,i-k):i].any() for i in range(n)])
ab=c>D.ma; sig=G.sig; v=D.vix
wkc=np.array([(d-4)//7 for d in DD]); 
prevf=np.r_[np.nan,c[:-1]]
def states(sg):
    S={}
    S["ليلةُ ما قبل قرار الفائدة"]=at(F,-1); S["ليلتان قبل القرار"]=at(F,-2); S["ليلةُ يوم القرار"]=at(F); S["الليلةُ بعد يوم القرار"]=at(F,1)
    up=np.r_[False,c[1:]>c[:-1]]
    S["يومُ القرار والسوقُ صاعد"]=at(F)&up; S["يومُ القرار والسوقُ هابط"]=at(F)&~up
    S["قبل الوظائف"]=at(nfp,-1); S["يومُ الوظائف"]=at(nfp); S["قبل التضخّم تقريباً"]=at(wkf,-1); S["يومُ التضخّم تقريباً"]=at(wkf)
    S["قبل الاستحقاق"]=at(opx,-1); S["يومُ الاستحقاق"]=at(opx); S["أوّلُ يومٍ بعد الاستحقاق"]=at(opx,1)
    S["آخرُ جلسةٍ في الشهر"]=last; S["قبل آخر جلسة"]=np.r_[last[1:],False]; S["آخرُ أربع جلسات"]=last|np.r_[last[1:],False]|np.r_[last[2:],[False]*2]|np.r_[last[3:],[False]*3]; S["أوّلُ ثلاث جلسات"]=first|np.r_[False,first[:-1]]|np.r_[[False]*2,first[:-2]]
    for k in (10,20,50,100):
        S[f"أعلى إغلاق {k} جلسةً بلا إشارة"]=~sig&(c>roll(c,k,np.max)); S[f"وفوق 200: أعلى {k} بلا إشارة"]=ab&~sig&(c>roll(c,k,np.max))
        S[f"أدنى إغلاق {k} جلسةً"]=c<roll(c,k,np.min); S[f"أدنى {k} وتحت 200"]=~ab&(c<roll(c,k,np.min)); S[f"أدنى {k} وفوق 200"]=ab&(c<roll(c,k,np.min))
    for k in (5,20,60): S[f"أوّلُ إشارةٍ بعد {k} جلسةً بلا إشارة"]=sig&~near(sig,k); S[f"إشارةٌ وسبقتها أخرى في {k}"]=sig&near(sig,k)
    S["بعد ليلة إشارةٍ هبط يومُها"]=np.r_[False,sig[:-1]]&~up; S["بعد ليلة إشارةٍ صعد يومُها بلا إشارة"]=np.r_[False,sig[:-1]]&up&~sig
    S["الخوفُ أدنى عشرين"]=v<roll(v,20,np.min); S["الخوفُ أدنى عشرين بلا إشارة"]=~sig&(v<roll(v,20,np.min)); S["الخوفُ أعلى عشرين"]=v>roll(v,20,np.max); S["الخوفُ فوق 20 ويومٌ صاعد"]=(v>20)&up; S["الخوفُ فوق 20 ويومٌ هابط"]=(v>20)&~up; S["الخوفُ 14 إلى 20 بلا إشارة"]=~sig&(v>=14)&(v<20)
    if h is not None and l is not None:
        rg=h-l; S["يومٌ داخل أمس"]=np.r_[False,(h[1:]<h[:-1])&(l[1:]>l[:-1])]; S["أضيقُ سبعة أيّام"]=rg<roll(rg,6,np.min); S["أوسعُ عشرين صاعد"]=(rg>roll(rg,20,np.max))&up; S["أوسعُ عشرين هابط"]=(rg>roll(rg,20,np.max))&~up
        S["ابتلاعٌ صاعد"]=np.r_[False,(l[1:]<l[:-1])&(c[1:]>h[:-1])]; S["ابتلاعٌ هابط"]=np.r_[False,(h[1:]>h[:-1])&(c[1:]<l[:-1])]
    if o is not None:
        g=o/prevf-1; S["فجوةٌ هابطةٌ ارتدّت"]=(g<-.003)&(c>prevf); S["فجوةٌ صاعدةٌ ذابت"]=(g>.003)&(c<prevf); S["فجوةٌ صاعدةٌ ثبتت"]=(g>.003)&(c>o); S["فجوةٌ هابطةٌ ثبتت"]=(g<-.003)&(c<o)
    for k,nm in enumerate(("الاثنين","الثلاثاء","الأربعاء","الخميس","الجمعة")):
        w=np.array([d.weekday() for d in ds])==k; S[f"{nm} صاعد بلا إشارة"]=w&up&~sig; S[f"{nm} هابط"]=w&~up
    base={k:np.nan_to_num(m).astype(bool) for k,m in S.items()}
    return base
if __name__=="__main__":
    import io,contextlib
    print("مواعيدُ قرارٍ ليست جلسات:",miss, "حالات:",len(states(None)), "مفتوحٌ/أعلى/أدنى:",o is not None,h is not None)
    base=states(None)
    for s in ("SPY","QQQ"):
        R.states=lambda sg: base
        R.scan(ARG[0],s)
        k=[]
        for sh in (173,331,487,641):
            R.states=lambda sg: {a:np.roll(m,sh) for a,m in base.items()}
            b=io.StringIO()
            with contextlib.redirect_stdout(b): R.scan(ARG[0],s)
            k.append(re.search(r"العهدين (\d+)",b.getvalue()).group(1))
        print("   بحالاتٍ مُزاحةٍ في الزمن:",k)

"""‏H155 · ‏H156 — متى يُدفع ربحُ ليلة القوّة: ليلاً أم نهاراً؟ وهل يربح الطرفُ الآخر (كولٌ وبوتٌ لليوم نفسِه) في سائر الأيّام؟

    python night_day.py        — العقدان يُشتريان 15:50 ويُقوَّمان صباحَ الغد ساعةً بساعة، ثمّ شراءُ العقدين 10:00 في كلّ حال
الثمنُ من ‏data/daily/VIX1D_1h.json (منذ مارس 2024) بنسبة ما بقي من اليوم، والشموعُ من ‏data/ibkr/SPY.csv.gz."""
import sys, io, contextlib, json, datetime as dt
from zoneinfo import ZoneInfo
sys.path.insert(0, "."); sys.argv = ["x", "300", "250"]
import numpy as np, pandas as pd
with contextlib.redirect_stdout(io.StringIO()): import steady as S
G, D, n, yr, sig = S.G, S.D, S.n, S.yr, S.sig; Q = G.Q; F = Q.F; NY = ZoneInfo("America/New_York")
ix = {d: i for i, d in enumerate(D.d)}
r = json.load(open("data/daily/VIX1D_1h.json"))["chart"]["result"][0]; q = r["indicators"]["quote"][0]; V = {}
for t, o, c in zip(r["timestamp"], q["open"], q["close"]):
    z = dt.datetime.fromtimestamp(t, NY)
    if o and z.minute == 30: V.setdefault(z.strftime("%Y-%m-%d"), {})[z.hour + .5] = o; V[z.strftime("%Y-%m-%d")][z.hour + 1.5 if z.hour < 15 else 16.] = c
b = pd.read_csv("data/ibkr/SPY.csv.gz"); ts = pd.to_datetime(b.t, unit="s", utc=True).dt.tz_convert("America/New_York")
b["d"], b["m"] = ts.dt.strftime("%Y-%m-%d"), ts.dt.hour * 60 + ts.dt.minute; b = b[(b.m >= 570) & (b.m < 960) & (b.d >= "2024-03-01")]
AT, RAT = [.25, .5, 1, 1.5, 2, 3, 4, 5], [.87, .83, .745, .655, .58, .46, .34, .25]
def put(K, f, s): d = np.log(f / K) / s + s / 2; return K * Q.cdf(s - d) - f * Q.cdf(-d)
def pair(K, w, f, s):
    a = [put(x, f, s * max(.3, 1 - .10 * np.clip(np.log(x / f) / s, -2.5, 2.5))) for x in (K, K - w)]; return a[0] - a[1]
P = {d: (x.m.values, x.c.values) for d, x in b.groupby("d") if len(x) >= 70}
ds = sorted(P); T = (585, 600, 630, 660, 720, 780, 840); R = []
for d, e in zip(ds, ds[1:]):
    i = ix.get(d); v, u = V.get(d), V.get(e)
    if i is None or ix.get(e) != i + 1 or not v or not u or len(u) < 5: continue
    m0, c0 = P[d]; m1, c1 = P[e]; p0 = c0[np.searchsorted(m0, 945)]; vi = np.interp(15.83, sorted(v), [v[a] for a in sorted(v)]) / 100 / 252**.5
    f0 = 740.; k = f0 / p0; row = dict(d=d, sig=bool(sig[i]), up=D.c[i] > np.mean(D.c[max(0,i-199):i+1]), v=vi, fin=k * c1[-1], far=(dt.date.fromisoformat(e) - dt.date.fromisoformat(d)).days)
    for t in T: row[f"p{t}"] = k * c1[np.searchsorted(m1, t - 5)]; row[f"s{t}"] = np.interp(t / 60, sorted(u), [u[a] for a in sorted(u)]) / 100 / 252**.5 * np.interp((t - 570) / 60, AT, RAT)
    R.append(row)
R = pd.DataFrame(R); print("ليالٍ", len(R), "قوّة", R.sig.sum(), R.d.min(), R.d.max())
print("══ الحركةُ التي حصلت ÷ المسعَّرة (بالتباين): ليلاً (15:50→10:00) ونهاراً (10:00→الإغلاق)")
for nm, m in (("كلُّ الليالي", R.v > 0), ("القوّة", R.sig), ("سائرُ الليالي", ~R.sig), ("فوق متوسّط 200", R.up), ("دونه", ~R.up)):
    x = R[m]; tot = (.9 * x.v)**2; day = (.93 * x.s600)**2; rn = np.log(x.p600 / 740)**2; rd = np.log(x.fin / x.p600)**2
    print(f"  {nm}: ليلٌ مسعَّر {1e4*np.sqrt((tot-day).mean()):.0f} حصل {1e4*np.sqrt(rn.mean()):.0f} (نسبة {rn.mean()/(tot-day).mean():.2f}) · نهارٌ مسعَّر {1e4*np.sqrt(day.mean()):.0f} حصل {1e4*np.sqrt(rd.mean()):.0f} (نسبة {rd.mean()/day.mean():.2f}) · نقطة أساس")
f = lambda q: f"{100*np.mean(q>0):.0f}% {q.mean():+.1f}$ ±{q.std():.0f} (t {q.mean()/q.std()*len(q)**.5:+.1f})"
for nm, m in (("القوّة", R.sig), ("سائرُ الليالي فوق متوسّط 200", ~R.sig & R.up), ("دونه", ~R.up)):
    for z, w in ((-.5, 3), (-.5, 5), (0., 5)):
        x = R[m & (R.far < 4)]; o = {t: [] for t in T}; h = []
        for a in x.itertuples():
            s = .9 * a.v; K = np.floor(740 * np.exp(z * s) + 1e-9); c = pair(K, w, 740., s)
            h.append(100 * (c - np.clip(K - a.fin, 0, w)) - 1.2 - 2.29)
            for t in T: o[t].append(100 * (c - pair(K, w, getattr(a, f"p{t}"), .93 * getattr(a, f"s{t}"))) - 2.7 - 4.58)
        print(f"{nm} {z}/{w} ({len(x)}) حتى الإغلاق {f(np.array(h))} | " + " | ".join(f"{t//60}:{t%60:02d} {f(np.array(o[t]))}" for t in T))
print("══ الطرفُ الآخر: كولٌ وبوتٌ لليوم نفسِه يُشتريان 10:00 ويُحسمان بالإغلاق")
def bs(k,f,s,cp): d=np.log(f/k)/s+s/2; return f*Q.cdf(d)-k*Q.cdf(d-s) if cp>0 else k*Q.cdf(s-d)-f*Q.cdf(-d)
R["on"]=np.abs(np.log(R.p600/740))/(np.sqrt(np.maximum((.9*R.v)**2-(.93*R.s600)**2,1e-9)))   # حركةُ الليل ÷ المسعَّر
R["lv"]=R.s600/ (R.s600.rolling(20).median().shift(1))
def rep(nm,m,t=600,rate=.93,off=0.):
    x=R[m]; f=x[f"p{t}"].values; s=rate*x[f"s{t}"].values; c=bs(f*np.exp(off*s),f,s*(1-.10*off*(1)),1)+bs(f*np.exp(-off*s),f,s*(1+.10*off),-1); e=x.fin.values
    pay=np.maximum(e-f*np.exp(off*s),0)+np.maximum(f*np.exp(-off*s)-e,0); cost=100*c+3; g=100*pay-cost-4.58*(1); r=g/cost; h=len(r)//2; k=np.sort(r)[:-max(3,len(r)//50)]
    return f"{nm} {t//60}:{t%60:02d} ×{rate} {'عند السعر' if off==0 else f'بُعد {off}'}: {len(r)} · ربح {100*(r>0).mean():.0f}% · {100*r.mean():+.0f}% (t {r.mean()/r.std()*len(r)**.5:+.1f}) · نصفان {100*r[:h].mean():+.0f}|{100*r[h:].mean():+.0f} · بلا أعلى 2% {100*k.mean():+.0f}% · ثمنُه {cost.mean():.0f}$"
A=R.v>0
C={"كلُّ الأيّام":A,"القوّة":R.sig,"غيرُ القوّة":~R.sig,"دون متوسّط 200":~R.up,"ليلةٌ تحرّكت فوق المسعَّر":R.on>1,"ليلةٌ تحرّكت مرّةً ونصفاً":R.on>1.5,"ليلةٌ هادئة":R.on<.5,"هبط ليلاً فوق المسعَّر":(R.on>1)&(R.p600<740),"صعد ليلاً فوق المسعَّر":(R.on>1)&(R.p600>740),"خوفٌ فوق معتاده 1.3":R.lv>1.3}
for nm,m in C.items():
    print(rep(nm,m)); print("     ",rep("",m,630), "|", rep("",m,600,1.05)); print("     ",rep("",m,600,.93,1.0))

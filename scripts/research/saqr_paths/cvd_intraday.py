"""مؤشّرُ المالك المركّب داخلَ الجلسة على أسهم الشركات نفسِها (المالك 2026-12-24: «صفقات من رادار مؤشري المركب سواء كان التحليل على السهم نفسه ثم العقد»).

أوّلُ لونٍ في اليوم عند 10:30 أو 11:30 أو 12:30 بشموع الساعة: لونُ CVD D7M بهايكن آشي، ودلتا اليوم في جهته وقوّتُها مثلُ ونصفُ وسيطها في الساعة نفسِها من أربعين يوماً،
وخمسٌ على الأقلّ من القراءات السبع — ثوابتُ القاعدة المجمَّدة كما هي (‏cvd_pair.signal)، والشمعةُ أخشنُ من شمعة الخمس دقائق التي قيست عليها. ثمّ: أين انتهى السهمُ عند الإغلاق وغداً؟
    python3 cvd_intraday.py <مجلّد شموع الساعة>
"""
import datetime as dt
import glob
import json
import os
import sys
from collections import defaultdict
from multiprocessing import Pool
from statistics import median
from zoneinfo import ZoneInfo

NY, H = ZoneInfo("America/New_York"), sys.argv[1]
SEEN = {os.path.basename(f)[:-5] for f in glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "*.json"))}
FUNDS = {"SPY", "QQQ", "IWM", "DIA", "IBIT"}


def delta(b):
    o, h, lo, c, v = b
    w, body = h - max(o, c) + min(o, c) - lo, abs(c - o)
    r = .5 * (w + 2 * body) / (w + body) if w + body > 0 else .5
    return v * (r or .5) * (1 if c >= o else -1)


sg = lambda x: (x > 0) - (x < 0)                                    # noqa: E731


def signals(D, need=5, times=1.5):
    ds = sorted(D)
    cum = ho = pc = None
    e1 = e2 = None
    past, out, last_c = defaultdict(list), [], None
    for i, d in enumerate(ds):
        b, a, vol, pv = D[d], 0.0, 0.0, 0.0
        y = D[ds[i - 1]] if i else None
        cl = [D[x][-1][3] for x in ds[max(0, i - 20):i]]
        hit = None
        for k, x in enumerate(b):
            o = cum or 0.0
            cum = o + delta(x)
            hc = (o + cum) / 2
            ho, pc = (hc if ho is None else (ho + pc) / 2), hc
            c = x[3]
            e1, e2 = (c, c) if e1 is None else (e1 + 2 / 18 * (c - e1), e2 + 2 / 21 * (c - e2))
            a, vol, pv = a + delta(x), vol + x[4], pv + (x[1] + x[2] + c) / 3 * x[4]
            z = a / max(vol, 1)
            if y and len(cl) == 20 and k < 3 and hit is None and len(past[k]) >= 20:
                s = sg(hc - ho)
                piv = (max(q[1] for q in y) + min(q[2] for q in y) + y[-1][3]) / 3
                n7 = sum(sg(c - q) for q in (piv, pv / max(vol, 1), b[0][0], e1, e2, last_c)) + sg(cl[-1] - sum(cl) / 20)
                st = abs(z) / max(median(past[k][-40:]), 1e-9)
                if s and s * z > 0 and s * n7 >= need and st >= times:
                    hit = (k, s, c, st)
            past[k].append(abs(z))
            last_c = c
        nx = D[ds[i + 1]] if i + 1 < len(ds) else None
        rest = {k: (b[-1][3] / b[k][3] - 1, (nx[-1][3] / b[k][3] - 1) if nx else None, max(q[1] for q in b[k + 1:]) / b[k][3] - 1, min(q[2] for q in b[k + 1:]) / b[k][3] - 1) for k in range(3)}
        out.append((d, hit, rest))
    return out


def tt(w):
    if len(w) < 20:
        return "قليل"
    m = sum(w) / len(w)
    sd = (sum((x - m) ** 2 for x in w) / (len(w) - 1)) ** .5
    return f"{100 * m:+.3f}٪ (t {m / sd * len(w) ** .5:+.1f})"


def load(n):
    r=json.load(open(f"{H}/{n}.json"))["chart"]["result"][0]; q=r["indicators"]["quote"][0]; D=defaultdict(list)
    for t,o,h,l,c,v in zip(r.get("timestamp") or [],*(q[k] for k in("open","high","low","close","volume"))):
        if None in (o,h,l,c): continue
        t=dt.datetime.fromtimestamp(t,NY)
        if 570<=t.hour*60+t.minute<960: D[t.date()].append((o,h,l,c,float(v or 0)))
    D={d:b for d,b in D.items() if len(b)==7}
    return n,signals(D) if len(D)>200 else None


if __name__=="__main__":
    names=sorted(os.path.basename(f)[:-5] for f in glob.glob(H+"/*.json"))
    names=[n for n in names if n not in FUNDS and not n.startswith("X")]
    with Pool(3) as p: S={n:v for n,v in p.map(load,names) if v}
    base={k:defaultdict(list) for k in range(3)}
    for v in S.values():
        for d,_,r in v:
            for k in range(3): base[k][d].append(r[k])
    M={k:{d:(sum(x[0] for x in z)/len(z)) for d,z in base[k].items()} for k in range(3)}
    M1={k:{d:(lambda y:sum(y)/len(y) if y else 0)([x[1] for x in z if x[1] is not None]) for d,z in base[k].items()} for k in range(3)}
    vol={n:sorted(abs(r[0][0]) for _,_,r in v)[len(v)//2] for n,v in S.items()}
    hot=sorted(vol.values())[-60]
    days=sorted(base[0]); mid=days[len(days)//2]
    f=lambda w,u=lambda d:True:[sum(z)/len(z) for d,z in w.items() if u(d)]
    print("شركات",len(S),"جلسات",len(days),days[0],days[-1])
    for side,nm in((1,"أخضر"),(-1,"أحمر")):
        for g,ok in(("كلُّها",lambda n:True),("لم تُرَ",lambda n:n not in SEEN),("الستّون الأكثرُ حركةً",lambda n:vol[n]>=hot)):
            raw,ex,nex,one=(defaultdict(list) for _ in range(4)); n_=w_=b_=0
            for n,v in S.items():
                if not ok(n): continue
                for d,h,r in v:
                    if h and h[1]==side:
                        k,x=h[0],r[h[0]]; raw[d].append(side*x[0]); ex[d].append(side*(x[0]-M[k][d])); one[d].append((h[3],side*x[0])); n_+=1; w_+=side*x[0]>0; b_+=(x[2] if side>0 else -x[3])>=.015
                        if x[1] is not None: nex[d].append(side*(x[1]-M1[k][d]))
            print(f"{nm} · {g}: {n_} إشارة في {len(raw)} يوماً · في جهتها {100*w_/n_:.0f}٪ · إلى الإغلاق {tt(f(raw))} · فوق البقيّة {tt(f(ex))} نصفان {tt(f(ex,lambda d:d<mid))} {tt(f(ex,lambda d:d>=mid))} · إلى إغلاق الغد فوق البقيّة {tt(f(nex))} · تحرّك 1.5٪ {100*b_/n_:.0f}٪ · أقوى إشارة {tt([max(z)[1] for z in one.values()])}")

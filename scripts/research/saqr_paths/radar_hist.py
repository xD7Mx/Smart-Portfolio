"""‏H205 — أتربح قاعدةُ الرادار (‏H187) في أيّامٍ لم تدخل اختيارَها؟ من 9 نوفمبر إلى 11 ديسمبر، ثمّ أيّامُها التسعة للمقارنة.

البيانات من ‏scripts/ops/ibkr_radar_hist.py: صفقاتُ العقد بربع الساعة وحجمُها لكلّ ما اختير، وعرضُه وطلبُه حيث قُرئا. الشراءُ في الربع التالي للتنبيه بمتوسّط
العرض، والبيعُ بمتوسّط الطلب، وعمولةُ 2.29$ لكلّ أمر. وحيث لا عرضَ ولا طلبَ يُؤخذ متوسّطُ صفقات الربع ويُزاد عليه نصفُ فرقٍ مقدَّر (‏HALF) شراءً ويُنقص بيعاً.
التنبيه: السهمُ في جهة العقد 2٪ فأكثر عن إغلاق أمسه، وما دُفع في العقد منذ الافتتاح بلغ الحدّ، بين 10:15 و15:00. ثلاثُ شركاتٍ في اليوم بترتيب وصولها.
والفرقُ عن الحيّ: العقودُ المنتهيةُ لا يُعرف تاريخُها، فأجلُ العقد هنا أطولُ من أسبوعين في الأيّام القديمة، والعقودُ القائمةُ لا تاريخَ لها فلا يُشترط أن يفوقها الحجم.
ولذلك يُقاس معها السهمُ نفسُه بعد التنبيه: أيمضي في جهته حين يدخل المالُ أكثرَ ممّا يمضي بلا مال؟

    python radar_hist.py [ملفّاتُ radar*.csv.gz]
"""
import collections
import glob
import datetime as dt
import gzip
import sys
from array import array
from zoneinfo import ZoneInfo

import numpy as np

NY, FEE = ZoneInfo("America/New_York"), .0229
HALF = .025                                                       # نصفُ الفرق من السعر حيث لا عرضَ ولا طلب، ولا يقلّ عن سنتٍ ونصف
P = sys.argv[1:] or sorted(glob.glob("/d/radar*.csv.gz"))
S, T, Q = {}, {}, {}
for f in P:
    for i, ln in enumerate(gzip.open(f, "rt")):                   # سطراً سطراً في مصفوفاتٍ مضغوطة: الخادمُ صغير
        if i:
            k, s, e, r, x, *v = ln.rstrip("\n").split(",")
            (S if k == "S" else T if k == "T" else Q).setdefault(s if k == "S" else (s, e, r, float(x)), array("d")).extend(map(float, v))
for d in (S, T, Q):
    for k in d:
        z = np.frombuffer(d[k]).reshape(-1, 6)
        d[k] = z[np.unique(z[:, 0], return_index=True)[1]]
REAL = set(Q)
gap = []
for key, a in T.items():
    av = (a[:, 2] + a[:, 3] + 2 * a[:, 4]) / 4
    if key in REAL:
        _, i, j = np.intersect1d(a[:, 0], Q[key][:, 0], return_indices=True)
        q = Q[key][j]
        gap += [(m, (z[4] - z[1]) / 2 / m, x / m - 1) for z, x in zip(q, av[i]) if (m := (z[1] + z[4]) / 2) >= .3]
        continue
    h = np.maximum(.015, HALF * av)
    Q[key] = np.c_[a[:, 0], np.maximum(av - h, 0), av, av, av + h, a[:, 5]]
loc = {}


def ny(t):
    t = int(t)
    if t not in loc:
        z = dt.datetime.fromtimestamp(t, NY)
        loc[t] = (z.date().isoformat(), z.hour * 60 + z.minute)
    return loc[t]


def prev_close(a):
    o, last, day = {}, None, None
    for x in a:
        d = ny(x[0])[0]
        if d != day:
            o[d], day = last, d
        last = x[4]
    return o


def ha_turn(a, sg):
    """أزمنةُ نهاية كلّ نصف ساعةٍ أُغلقت فيها شمعةُ هايكن آشي ضدّ الجهة."""
    g = collections.OrderedDict()
    for x in a:
        d, m = ny(x[0])
        g.setdefault((d, (m - 570) // 30), []).append(x)
    ho = hc = None
    out = set()
    for w in g.values():
        o, h, l, c = w[0][1], max(z[2] for z in w), min(z[3] for z in w), w[-1][4]
        c2 = (o + h + l + c) / 4
        ho = (o + c) / 2 if ho is None else (ho + hc) / 2
        hc = c2
        if (hc - ho) * sg < 0:
            out.add(w[-1][0] + 900)
    return out


PC = {s: prev_close(a) for s, a in S.items()}
SX = {s: {int(x[0]): x[4] for x in a} for s, a in S.items()}
TURN = {}
AL = []
for key, a in T.items():
    s, e, r, k = key
    if key not in Q:
        continue
    q = {int(x[0]): (x[1], x[4]) for x in Q[key]}
    ts = sorted(q)
    day, cum = None, 0
    for x in a:
        d, m = ny(x[0])
        if d != day:
            day, cum = d, 0
        cum += x[5] * (x[2] + x[3] + 2 * x[4]) / 4 * 100
        if not 600 <= m <= 885 or not PC[s].get(d) or int(x[0]) not in SX[s]:
            continue
        mv = (SX[s][int(x[0])] / PC[s][d] - 1) * 100 * (1 if r == "C" else -1)
        nx = [z for z in ts if z > x[0]]
        if not nx or ny(nx[0])[0] != d or q[nx[0]][1] <= 0:
            continue
        AL.append((d, int(x[0]) + 900, s, key, cum, mv, q[nx[0]][1], q[nx[0]][0], nx[0]))
AL.sort()
if gap:
    g = np.array(gap)
    print("نصفُ الفرق المقيس من السعر: " + " · ".join(f"{a:g}–{b:g}$: {100 * np.median(g[m, 1]):.1f}٪ (وصفقاتُه عن الوسط {100 * np.median(g[m, 2]):+.1f}٪)" for a, b in ((.3, 1), (1, 3.5), (3.5, 99)) if (m := (g[:, 0] >= a) & (g[:, 0] < b)).sum() > 20))
print(f"ملفّات {len(P)} · أسهم {len(S)} · عقودٌ بصفقاتها {len(T)} · ومعها العرضُ والطلب {len(REAL)} · أيّام {len({a[0] for a in AL})}")


def play(al, mode, fee=2 * FEE):
    """‏(العائدُ من الثمن، أيّامُه). الطلبُ وحدَه يُباع به."""
    d0, t0, s, key, _, _, buy, _, i0 = al
    sg = 1 if key[2] == "C" else -1
    b = Q[key]
    b = b[b[:, 0] >= i0]
    if mode == "day":
        w = [x for x in b if ny(x[0])[0] == d0]
        return (w[-1][1] - fee) / buy - 1
    if mode == "d1" or mode == "d3":
        ds = sorted({ny(x[0])[0] for x in b})
        lim = ds[min(len(ds) - 1, 1 if mode == "d1" else 3)]
        return ([x for x in b if ny(x[0])[0] <= lim][-1][1] - fee) / buy - 1
    if mode.startswith("x"):
        g = float(mode[1:])
        hit = [x for x in b[1:] if x[1] >= g * buy]
        return ((hit[0][1] if hit else b[-1][1]) - fee) / buy - 1
    if key not in TURN:
        TURN[key] = ha_turn(S[s], sg)
    run = False
    for i in range(1, len(b)):
        run = run or b[i][1] >= 1.5 * buy
        if run and int(b[i][0]) + 900 in TURN[key]:              # الشمعةُ اكتملت بنهاية هذا الربع، فالبيعُ في الذي يليه
            return (b[min(i + 1, len(b) - 1)][1] - fee) / buy - 1
    return (b[-1][1] - fee) / buy - 1


def pick(prem, mv, cap, n=3, side=None, lo=0.0, spread=.35):
    out, day, got = [], None, set()
    for a in AL:
        if a[0] != day:
            day, got = a[0], set()
        if len(got) < n and a[2] not in got and a[4] >= prem and a[5] >= mv and lo < a[6] <= cap and (side is None or a[3][2] == side) and (a[6] - a[7]) / a[6] <= spread:
            got.add(a[2])
            out.append(a)
    return out


def say(nm, w, modes=("run", "x2", "x1.3", "day", "d1", "d3")):
    if len(w) < 5:
        print(f"  {nm}: {len(w)} عقداً")
        return
    o = []
    for m in modes:
        r = np.array([play(a, m) for a in w])
        by = collections.defaultdict(list)
        for a, x in zip(w, r):
            by[a[0]].append(x)
        g = np.array([np.mean(v) for v in by.values()])
        o.append(f"{m} {100 * (r > 0).mean():.0f}٪/{100 * r.mean():+.0f}٪/t{g.mean() / g.std() * len(g) ** .5 if len(g) > 2 and g.std() > 0 else 0:+.1f}")
    print(f"  {nm}: {len(w)} عقداً في {len({a[0] for a in w})} يوماً · " + " · ".join(o))


OLD, NEW = (lambda a: a[0] < "2026-12-14"), (lambda a: a[0] >= "2026-12-14")
print("لكلّ مخرج: النجاح/المتوسّط/t بالأيّام — run ملاحقةُ الرابح (قاعدةُ الحساب) · x2 و x1.3 هدفٌ بلا وقف · day إغلاقُ يومه · d1 وd3 بعد جلسةٍ وثلاث")
for prem in (1e6, 5e5, 2.5e5):
    for side in (None, "C", "P"):
        w = pick(prem, 2.0, 3.5, 3, side)
        nm = f"مال ≥{prem / 1e6:g}م {'الجهتان' if side is None else 'كول' if side == 'C' else 'بوت'}"
        say(nm + " · لم تُرَ", [a for a in w if OLD(a)])
        say(nm + " · أيّامُ الاختيار", [a for a in w if NEW(a)])
print("حول القاعدة، ما لم يُرَ وحدَه:")
for mv in (1.0, 3.0, 4.0, 6.0):
    say(f"حركة ≥{mv:g}٪ مال ≥0.5م", [a for a in pick(5e5, mv, 3.5) if OLD(a)])
for cap in (2.0, 6.0, 12.0):
    say(f"سعرٌ ≤{cap:g}$ مال ≥0.5م", [a for a in pick(5e5, 2.0, cap) if OLD(a)])
for n in (1, 6, 99):
    say(f"{n} شركاتٍ في اليوم مال ≥0.5م", [a for a in pick(5e5, 2.0, 3.5, n) if OLD(a)])
say("بلا شرط المال", [a for a in pick(0, 2.0, 3.5) if OLD(a)])
w = [a for a in pick(5e5, 2.0, 3.5) if OLD(a)]
by = collections.defaultdict(list)
for a in w:
    by[a[0]].append(play(a, "run"))
print("يوماً يوماً (مال ≥0.5م): " + " · ".join(f"{d[5:]} {100 * np.mean(v):+.0f}٪×{len(v)}" for d, v in sorted(by.items())))
print("السهمُ نفسُه بعد التنبيه في جهته (٪، بلا كلفة):")


def after(ev):
    """‏(إلى إغلاق اليوم، وإغلاق الغد، وبعد ثلاث جلسات) لكلّ (يوم، سهم، جهة، وقت)."""
    out = []
    for d, s, sg, t in ev:
        a = S[s]
        cl = collections.OrderedDict((ny(x[0])[0], x[4]) for x in a)
        ds = list(cl)
        i, p = ds.index(d), a[np.searchsorted(a[:, 0], t) - 1, 4]
        out.append([d] + [100 * sg * (cl[ds[i + n]] / p - 1) if i + n < len(ds) else np.nan for n in (0, 1, 3)])
    return out


def tell(nm, ev):
    for lab, f in (("لم تُرَ", lambda d: d < "2026-12-14"), ("أيّامُ الاختيار", lambda d: d >= "2026-12-14")):
        z = [x for x in after(ev) if f(x[0])]
        if len(z) < 5:
            continue
        o = []
        for n, w in ((1, "إلى الإغلاق"), (2, "الغد"), (3, "ثلاثُ جلسات")):
            v = np.array([x[n] for x in z])
            by = collections.defaultdict(list)
            for x in z:
                if x[n] == x[n]:
                    by[x[0]].append(x[n])
            g = np.array([np.mean(q) for q in by.values()])
            o.append(f"{w} {100 * np.nanmean(v > 0):.0f}٪/{np.nanmean(v):+.2f}/t{g.mean() / g.std() * len(g) ** .5 if len(g) > 2 else 0:+.1f}")
        print(f"  {nm} · {lab}: {len(z)} · " + " · ".join(o))


base = []
for s, a in S.items():
    seen = set()
    for x in a:
        d, m = ny(x[0])
        if d < "2026-11-09" or d in seen or not 600 <= m <= 885 or not PC[s].get(d):
            continue
        mv = (x[4] / PC[s][d] - 1) * 100
        if abs(mv) >= 2:
            seen.add(d)
            base.append((d, s, 1 if mv > 0 else -1, x[0] + 900))
tell("كلُّ سهمٍ تحرّك 2٪ (بلا شرط المال)", base)
for prem in (2.5e5, 5e5, 1e6, 2e6):
    w = pick(prem, 2.0, 99, 999, spread=9)
    tell(f"ودخل في عقده ≥{prem / 1e6:g}م", [(a[0], a[2], 1 if a[3][2] == "C" else -1, a[1]) for a in w])
w = pick(1e6, 2.0, 3.5) + pick(5e5, 2.0, 3.5)
print("PICKS " + " ".join(sorted({f"{k[0]}|{k[1]}|{k[2]}|{k[3]:g}" for k in (a[3] for a in w)})))

"""‏H193 — زخمُ العقود: شركةٌ ربح شراءُ كولها وبوتها معاً في الأشهر الماضية، أيربح في الشهر القادم؟ (‏Heston وآخرون، ‏Journal of Finance 2023)

أسعارٌ حقيقيّة 2019–2026: ‏post-no-preference/options على DoltHub (https://www.dolthub.com/repositories/post-no-preference/options · CC BY-SA 4.0).
كلَّ شهرٍ لكلّ شركة: الحدُّ الأقربُ إلى السعر، وأجلٌ من 20 إلى 40 يوماً، يُشترى بالعرض ويُحسم بإغلاق يوم الانتهاء. والإشارةُ متوسّطُ عوائد الأشهر 2 إلى 12 السابقة (بالوسط).
ثمّ عكسُها: أسوأُ عُشرٍ يُباع بخسارةٍ محدودة (يُشترى الأبعدُ من الجهتين)، والكلفةُ بالطلب والعرض.

    PYTHONPATH=<duckdb> python option_momentum.py <q.db>
"""
import datetime as dt
import glob
import json
import os
import sys

import duckdb
import numpy as np

DB, E0 = sys.argv[1], dt.date(1970, 1, 1)
HERE = os.path.dirname(os.path.abspath(__file__))
px = {}
for p in glob.glob(HERE + "/data/*.json"):
    r = json.load(open(p))
    if not isinstance(r, dict) or "chart" not in r:
        continue
    r = r["chart"]["result"][0]
    if "timestamp" not in r:
        continue
    q = r["indicators"]["quote"][0].get("close") or r["indicators"].get("adjclose", [{}])[0].get("adjclose") or []
    px[os.path.basename(p)[:-5]] = {(dt.datetime.fromtimestamp(t + r["meta"]["gmtoffset"], dt.timezone.utc).date() - E0).days: c for t, c in zip(r["timestamp"], q) if c}
con = duckdb.connect(DB, read_only=True)
con.execute("set threads=3; set memory_limit='5GB'")
names = "','".join(sorted(px))
T = con.execute(f"""
with d as (select dd, row_number() over (partition by strftime(date '1970-01-01'+dd, '%Y-%m') order by dd) r, strftime(date '1970-01-01'+dd, '%Y-%m') m from (select distinct dd from q) where day(date '1970-01-01'+dd) >= 8),
f as (select dd from d where r = 1),
p as (select q.s, q.dd, ee, k, max(case when c then b end) cb, max(case when c then a end) ca, max(case when not c then b end) pb, max(case when not c then a end) pa
      from q join f using (dd) where q.s in ('{names}') and ee - q.dd between 18 and 45 group by 1, 2, 3, 4)
select * from p where cb > 0 and pb > 0 and ca > 0 and pa > 0""").fetchall()
by = {}
for s, d, e, k, cb, ca, pb, pa in T:
    by.setdefault((s, d), {}).setdefault(e, []).append((k, cb, ca, pb, pa))
R = []
for (s, d), es in by.items():
    e = min(es, key=lambda x: abs(x - d - 30))
    L = sorted(es[e])
    i = min(range(len(L)), key=lambda j: abs(L[j][1] + L[j][2] - L[j][3] - L[j][4]))
    k, cb, ca, pb, pa = L[i]
    F = k + (cb + ca - pb - pa) / 2
    P = px[s]
    x, y = next((P[j] for j in range(d, d - 5, -1) if j in P), None), next((P[j] for j in range(e, e - 5, -1) if j in P), None)
    if not x or not y or e > max(P):
        continue
    S1 = F * y / x
    mid = (cb + ca + pb + pa) / 2
    if mid <= 0 or abs(k / F - 1) > .04:
        continue
    pay = abs(S1 - k)
    up, dn = next((z for z in L[i + 1:] if z[0] >= k + 1.2 * mid), None), next((z for z in L[:i][::-1] if z[0] <= k - 1.2 * mid), None)
    fly = np.nan
    cost = np.nan
    if up and dn:                                                    # بيعُ الجهتين وشراءُ الأبعد: الخسارةُ محدودة
        cr = cb + pb - up[2] - dn[4]
        w = max(up[0] - k, k - dn[0])
        loss = min(max(S1 - k, 0), up[0] - k) + min(max(k - S1, 0), k - dn[0])
        cost = w - cr
        fly = (cr - loss - .046) / cost if cost > 0 else np.nan
    R.append((s, d, pay / mid - 1, pay / (ca + pa) - 1, fly, (ca + pa - cb - pb) / mid, 100 * (ca + pa), 100 * cost))
ds = sorted({r[1] for r in R})
ss = sorted({r[0] for r in R})
M = {n: np.full((len(ds), len(ss)), np.nan) for n in ("mid", "ask", "fly", "spr", "cost", "need")}
for s, d, *v in R:
    for n, x in zip(M, v):
        M[n][ds.index(d), ss.index(s)] = x
print(f"{len(R)} أمراً · {len(ss)} رمزاً · {len(ds)} شهراً · وسطُ العائد بالوسط {100 * np.nanmean(M['mid']):+.1f}٪ وبالعرض {100 * np.nanmean(M['ask']):+.1f}٪ · وسيطُ الفرق {100 * np.nanmedian(M['spr']):.1f}٪")
yr = np.array([(E0 + dt.timedelta(d)).year for d in ds])


def say(nm, X, pick):
    m = np.array([np.nanmean(X[t][pick[t]]) if pick[t].any() and np.isfinite(X[t][pick[t]]).any() else np.nan for t in range(len(ds))])
    g = np.isfinite(m)
    v = X[pick & np.isfinite(X)]
    if g.sum() < 10:
        return
    a, b = m[g & (yr <= 2022)], m[g & (yr > 2022)]
    print(f"  {nm}: {len(v)} أمراً في {g.sum()} شهراً، نجح {100 * (v > 0).mean():.0f}٪، {100 * m[g].mean():+.1f}٪ في الشهر (t {m[g].mean() / m[g].std() * g.sum() ** .5:+.1f}) · حتى 2022 {100 * a.mean():+.0f} · بعدها {100 * b.mean():+.0f}")


for lab, lo, hi in (("‏2–12", 2, 13), ("‏1", 1, 2), ("‏1–6", 1, 7), ("‏1–24", 1, 25)):
    sig = np.full_like(M["mid"], np.nan)
    for t in range(lo, len(ds)):
        w = M["mid"][max(0, t - hi + 1):t - lo + 1]
        ok = np.isfinite(w).sum(0) >= max(1, int(.6 * min(len(w), hi - lo)))
        sig[t, ok] = np.nanmean(w[:, ok], 0)
    rk = np.full_like(sig, np.nan)
    for t in range(len(ds)):
        g = np.isfinite(sig[t]) & np.isfinite(M["mid"][t])
        if g.sum() >= 20 and t >= hi - 1 if hi < 20 else g.sum() >= 20 and t >= 12:
            rk[t, g] = sig[t, g].argsort().argsort() / g.sum()
    print(f"══ الإشارةُ متوسّطُ الأشهر {lab}")
    say("أعلى عُشر، شراءٌ بالوسط", M["mid"], rk >= .9)
    say("أعلى عُشر، شراءٌ بالعرض", M["ask"], rk >= .9)
    say("أعلى خُمس، شراءٌ بالعرض", M["ask"], rk >= .8)
    say("أدنى عُشر، شراءٌ بالوسط", M["mid"], rk < .1)
    say("أدنى عُشر، بيعٌ محدودُ الخسارة", M["fly"], rk < .1)
    say("أدنى خُمس، بيعٌ محدودُ الخسارة", M["fly"], rk < .2)
    say("أدنى خُمسٍ وما يلزمه 250$ فأقلّ", M["fly"], (rk < .2) & (M["need"] <= 250))
say("بيعٌ محدودُ الخسارة للجميع", M["fly"], np.isfinite(M["fly"]))

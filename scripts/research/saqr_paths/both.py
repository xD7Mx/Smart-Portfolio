"""السوقُ «هابطٌ» بالمتوسّطين: عقدُ الشراء وعقدُ البيع لأجل اليوم معاً (‏ATM، كلٌّ ×4 وإلا الإغلاق) — اليومُ كلُّه صفقةٌ واحدة (المالك 2026-12-18:
«هل نحتاج مساراً مخصّصاً للصعود ناجحاً للكول بقوّة مسار التدفّق في البوت؟»). يوميّاً 22 سنة (‏system.py) وبالساعة سنتين (‏gapup_hourly) بدخولٍ 10:30.
    IVM=1.45 python3 scripts/research/saqr_paths/both.py
"""
import io, os, sys, contextlib
from collections import defaultdict
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import system as S

def summ(name, per_day, mid):
    ds = sorted(per_day)
    v = np.array([per_day[d] for d in ds]); h1 = np.array([per_day[d] for d in ds if d < mid]); h2 = np.array([per_day[d] for d in ds if d >= mid])
    print(f"  {name:44s} أيّام {len(v):5d} · {v.mean() * 100:+6.1f}% · أيّامٌ خضراء {(v > 0).mean() * 100:3.0f}% · النصفان {h1.mean() * 100:+6.1f}% / {h2.mean() * 100:+6.1f}%")

D = {"put": defaultdict(list), "call": defaultdict(list)}
for d in S.days[260:]:
    dp = S.prev.get(d)
    if not dp or S.reg.get(dp) != "down":
        continue
    if S.B["SPY"][d]["open"] / S.B["SPY"][dp]["close"] - 1 >= 0.005:
        continue
    for call in (False, True):
        o = S.option("SPY", d, call, 1.0)
        if o:
            D["call" if call else "put"][d].append(o[1])
days = sorted(set(D["put"]) & set(D["call"]))
mid = days[len(days) // 2]
put = {d: D["put"][d][0] for d in days}; cal = {d: D["call"][d][0] for d in days}
both = {d: (put[d] + cal[d]) / 2 for d in days}
print(f"══ يوميّاً · SPY · السوقُ هابطٌ بلا فجوةٍ صاعدة · ‏IVM={S.IVM}")
summ("بيعٌ وحده (التدفّق)", put, mid); summ("شراءٌ وحده", cal, mid); summ("الاثنان معاً (نصفٌ ونصف)", both, mid)

with contextlib.redirect_stdout(io.StringIO()):
    import gapup_hourly as G
rows = [r for r in G.rows if r[1] == "SPY" and r[2] == "10:30" and r[4] == "down" and r[5] < 0.005]
hp = {r[0]: r[6] for r in rows if r[3] == "put"}; hc = {r[0]: r[6] for r in rows if r[3] == "call"}
hd = sorted(set(hp) & set(hc)); hm = hd[len(hd) // 2] if hd else ""
print(f"══ بالساعة · SPY · سنتان · دخولٌ 10:30 · ‏IVM={G.IVM}")
if hd:
    summ("بيعٌ وحده (التدفّق)", {d: hp[d] for d in hd}, hm); summ("شراءٌ وحده", {d: hc[d] for d in hd}, hm)
    summ("الاثنان معاً", {d: (hp[d] + hc[d]) / 2 for d in hd}, hm)
    allp = {r[0]: r[6] for r in G.rows if r[1] == "SPY" and r[2] == "10:30" and r[3] == "put"}
    allc = {r[0]: r[6] for r in G.rows if r[1] == "SPY" and r[2] == "10:30" and r[3] == "call"}
    ad = sorted(set(allp) & set(allc)); am = ad[len(ad) // 2]
    summ("العشوائيّ · الاثنان معاً في كلّ الأيّام", {d: (allp[d] + allc[d]) / 2 for d in ad}, am)

"""مسارُ التدفّق ونقطةُ المحور اليوميّة (اقتراحُ المالك 2026-12-18): البيعُ والسوقُ هابطٌ بالمتوسّطين — والسعرُ دون محور اليوم (‏P = (أعلى + أدنى + إغلاق الأمس) ÷ 3)
أو فوقه. يوميّاً 2006–2026 (الدخولُ عند الافتتاح، ‏system.py) وبالساعة سنتين (الدخولُ 10:30، ‏gapup_hourly)، بلا يوم الفجوة الصاعدة ولا ما بعد ارتدادٍ ‏+2٪ (‏D1084 · D1093).
    IVM=1.45 python3 scripts/research/saqr_paths/pivotfwd.py
"""
import io, os, sys, contextlib
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import system as S
from load import bars

def st(name, xs, mid):
    if len(xs) < 15:
        print(f"  {name:40s} n={len(xs)}"); return
    v = np.array([x[1] for x in xs]); h1 = np.array([x[1] for x in xs if x[0] < mid]); h2 = np.array([x[1] for x in xs if x[0] >= mid])
    print(f"  {name:40s} n={len(v):5d} · {v.mean() * 100:+6.1f}% · فوز {(v > 0).mean() * 100:3.0f}% · النصفان {h1.mean() * 100:+6.1f}% / {h2.mean() * 100:+6.1f}%")

D = {s: {b["date"]: b for b in bars(s)} for s in ("SPY", "QQQ", "IWM")}
ds = S.days
ix = {d: i for i, d in enumerate(ds)}
rows = []
for d in ds[260:]:
    dp = S.prev.get(d); i = ix[d]
    if not dp or S.reg.get(dp) != "down" or i < 3:
        continue
    if D["SPY"][d]["open"] / D["SPY"][dp]["close"] - 1 >= 0.005 or D["SPY"][dp]["close"] / D["SPY"][ds[i - 3]]["close"] - 1 >= 0.02:
        continue
    for sym in ("SPY", "QQQ", "IWM"):
        y = D[sym][dp]; P = (y["high"] + y["low"] + y["close"]) / 3
        o = S.option(sym, d, False, 1.0)
        if o:
            rows.append((d, o[1], D[sym][d]["open"] < P))
mid = sorted({r[0] for r in rows})[len({r[0] for r in rows}) // 2]
print(f"══ يوميّاً 2006–2026 · ‏IVM={S.IVM} · الدخولُ عند الافتتاح")
st("التدفّقُ كما يعمل (مع D1084 وD1093)", [(r[0], r[1]) for r in rows], mid)
st("   والافتتاحُ دون المحور", [(r[0], r[1]) for r in rows if r[2]], mid)
st("   والافتتاحُ فوق المحور", [(r[0], r[1]) for r in rows if not r[2]], mid)

with contextlib.redirect_stdout(io.StringIO()):
    import gapup_hourly as G
H = {s: G.hourly(s) for s in ("SPY", "QQQ", "IWM")}
hr = []
for r in G.rows:
    d, sym, lab, typ, rg, gap, ret = r
    if lab != "10:30" or typ != "put" or rg != "down" or gap >= 0.005:
        continue
    i = ix.get(d)
    if not i or i < 3 or D["SPY"][ds[i - 1]]["close"] / D["SPY"][ds[i - 3]]["close"] - 1 >= 0.02:
        continue
    y = D[sym][ds[i - 1]]; P = (y["high"] + y["low"] + y["close"]) / 3
    bd = sorted(x for x in H[sym].get(d, []) if 570 <= x[0] < 960)
    if not bd:
        continue
    hr.append((d, ret, bd[0][4] < P))
hm = sorted({r[0] for r in hr})[len({r[0] for r in hr}) // 2]
print(f"══ بالساعة سنتين · ‏IVM={G.IVM} · الدخولُ 10:30")
st("التدفّقُ كما يعمل (مع D1084 وD1093)", [(r[0], r[1]) for r in hr], hm)
st("   والسعرُ عند 10:30 دون المحور", [(r[0], r[1]) for r in hr if r[2]], hm)
st("   والسعرُ عند 10:30 فوق المحور", [(r[0], r[1]) for r in hr if not r[2]], hm)

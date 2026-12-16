"""الجهتان معاً كما يعمل المسار: السوقُ هابط ⇐ عقودُ بيع (هدف ×4)، والسوقُ صاعد ⇐ عقودُ شراء (هدف ×2) — بالمعايرة نفسها (‏IVM)."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "flow22.py")).read().split('print("\\n══ ١')[0])
crow = []
for sym in ("SPY", "QQQ", "IWM"):
    b = bars(sym); now = b[-1]["close"]
    for j in range(253, len(b)):
        dp, d = b[j - 1]["date"], b[j]["date"]
        iv = (vxn.get(dp) if sym == "QQQ" else None) or ((vx.get(dp) or 0) * (1.25 if sym != "SPY" else 1.0))
        if not iv:
            continue
        iv *= float(os.environ.get("IVM", "1"))
        S0, H, C = b[j]["open"], b[j]["high"], b[j]["close"]
        for m in MS:
            K = S0 * (1 + m)
            p0 = float(bs(S0, K, T0, iv, True))
            if p0 <= S0 * 0.0002:
                continue
            ph = float(bs(H, K, T0 / 2, iv, True)); end = float(bs(C, K, TEND, iv, True))
            r2 = ((2 * p0 if ph >= 2 * p0 else end) * (1 - COST)) / (p0 * (1 + COST)) - 1
            crow.append((d, sym, m, reg.get(dp, ""), p0 * 100 * now / S0, r2, r2, r2))


def st(name, xs):
    v = np.array([x[6] for x in xs]); h1 = np.array([x[6] for x in xs if x[0] < "2016"]); h2 = np.array([x[6] for x in xs if x[0] >= "2016"])
    print(f"  {name}: n={len(v)} · متوسّط {v.mean() * 100:+.1f}% · فوز {(v > 0).mean() * 100:.0f}% · النصفان {h1.mean() * 100:+.1f}% / {h2.mean() * 100:+.1f}%")
print("══ عقودُ الشراء لأجل اليوم (هدف ×2)")
st("السوقُ صاعد (قاعدةُ المسار)", [r for r in crow if r[3] == "up"])
st("كلُّ الأيام (وهميّ)", crow)
for m in MS:
    st(f"   صاعد · {m * 100:.1f}% فوق السعر", [r for r in crow if r[3] == "up" and r[2] == m])
pool = {}
for r in rows:
    if r[3] == "down":
        pool.setdefault(r[0], []).append(r)
for r in crow:
    if r[3] == "up":
        pool.setdefault(r[0], []).append(r)
alld = sorted({r[0] for r in rows} | {r[0] for r in crow})
import datetime as dt
starts = [f"{y}-{m:02d}-01" for y in range(2006, 2026) for m in range(1, 13)]
end_of = lambda s: (dt.date.fromisoformat(s) + dt.timedelta(days=365)).isoformat()


def win(cap, d0, d1, frac):
    cash, peak, mdd = cap, cap, 0.0
    for d in alld:
        if d < d0:
            continue
        if d >= d1:
            break
        room, k = cash * frac, 0
        for r in sorted(pool.get(d, []), key=lambda r: (-r[2], r[1] != "SPY", r[1])):
            c = r[4] + FEE
            if k >= 6 or c > room or c > cash:
                continue
            cash += r[4] * r[6] - 2 * FEE; room -= c; k += 1
        peak = max(peak, cash); mdd = max(mdd, 1 - cash / peak if peak else 0)
    return cash, mdd


print("\n══ الجهتان · حدٌّ يوميٌّ بنسبةٍ من المحفظة · الأبعدُ أوّلاً")
for frac in (0.08, 0.15):
    for cap in (500, 1000, 1500, 2000, 3000, 5000):
        res = [win(cap, s, end_of(s), frac) for s in starts]
        e = np.array([x[0] for x in res]) / cap; dd = np.array([x[1] for x in res])
        h1 = np.array([x[0] for x, s in zip(res, starts) if s < "2016"]) / cap; h2 = np.array([x[0] for x, s in zip(res, starts) if s >= "2016"]) / cap
        print(f"  {frac * 100:.0f}٪ · {cap:>6,}$: رابحةٌ {(e > 1).mean() * 100:.0f}% · الوسيط ×{np.median(e):.2f} · أسوأُ عُشر ×{np.percentile(e, 10):.2f}"
              f" · فقدُ 80٪ {(e < 0.2).mean() * 100:.0f}% · تراجع {np.median(dd) * 100:.0f}% · النصفان {(h1 > 1).mean() * 100:.0f}% / {(h2 > 1).mean() * 100:.0f}%")

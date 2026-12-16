"""مسارُ التدفّق على 22 سنة (المالك 2026-12-16: «اعمل اختباراً بمعاييرنا للماضي وعلى 22 سنة، ثمّ أخبرني ما أقلُّ رأس مالٍ للانطلاقة… هل هو 200
حتى لو كان عقداً واحداً — المهمّ نسبةُ النجاح»).
هيكلُ المسار وحده: السوقُ هابطٌ عند إغلاق الأمس ⇐ عقودُ بيعٍ لأجل اليوم على SPY وQQQ وIWM قربَ السعر (0 · ‏0.3 · ‏0.6 · ‏1٪ دونه) بعد الافتتاح
(نحو ستّ ساعات باقية)، جنيٌ عند ×4 (+300٪) بلا وقف، وإلا البيعُ قبل الإغلاق — بتسعير بلاك-شولز وتقلّب مؤشّر الخوف، وفارقٍ 3٪ لكلّ جهةٍ وعمولة 0.65$.
إشارةُ الصفقات غير الاعتيادية نفسُها لا تاريخَ لها في 22 سنة — فهذا قياسُ الهيكل، وما تضيفه الإشارةُ يُقاس على تنبيهات الراصد الحقيقية.
الأسعارُ بمستوى اليوم (العقدُ يُكبَّر بنسبة سعر الصندوق اليوم إلى سعره يومَها) ليكون «200$» عقداً واحداً كاليوم."""
import os, sys, math, random
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from load import bars
from paths import bs
import paths2 as p2

COST, FEE = 0.03, 0.65
T0, TEND = 6.0 / 8760, 0.25 / 8760
MS = [0.000, 0.003, 0.006, 0.010]
vix, reg, a200, vsp = p2.market()
vx = {d: v / 100 for d, v in vix.items()}
vxn = {b["date"]: b["close"] / 100 for b in bars("VXN")}
rows = []                                                         # (يوم, رمز, بُعد, اتّجاهُ الأمس, كلفةُ العقد بمستوى اليوم, عائد ×3, ×4, ×5)
for sym in ("SPY", "QQQ", "IWM"):
    b = bars(sym)
    now = b[-1]["close"]
    for j in range(253, len(b)):
        dp, d = b[j - 1]["date"], b[j]["date"]
        iv = (vxn.get(dp) if sym == "QQQ" else None) or ((vx.get(dp) or 0) * (1.25 if sym != "SPY" else 1.0))
        iv = iv * float(os.environ.get("IVM", "1"))                # معايرةُ عقد اليوم: النموذجُ بمؤشّر الخوف يُرخصه (SPY 697: 0.93 مقابل 1.57 حقيقيّاً)
        if not iv:
            continue
        S0, L, C = b[j]["open"], b[j]["low"], b[j]["close"]
        for m in MS:
            K = S0 * (1 - m)
            p0 = float(bs(S0, K, T0, iv, False))
            if p0 <= S0 * 0.0002:
                continue
            ph = float(bs(L, K, T0 / 2, iv, False))
            end = float(bs(C, K, TEND, iv, False))
            rs = [((x * p0 if ph >= x * p0 else end) * (1 - COST)) / (p0 * (1 + COST)) - 1 for x in (3.0, 4.0, 5.0)]
            rows.append((d, sym, m, reg.get(dp, ""), p0 * 100 * now / S0, *rs))
print("صفقاتٌ مرشّحة:", len(rows))


def stat(name, xs, k=6):
    if not xs:
        print(f"  {name}: —"); return
    v = np.array([x[k] for x in xs]); h1 = np.array([x[k] for x in xs if x[0] < "2016"]); h2 = np.array([x[k] for x in xs if x[0] >= "2016"])
    print(f"  {name}: n={len(v)} · متوسّط {v.mean() * 100:+.1f}% · فوز {(v > 0).mean() * 100:.0f}% · بلوغُ الهدف {(v > 1).mean() * 100:.0f}%"
          f" · النصفان {h1.mean() * 100 if len(h1) else 0:+.1f}% / {h2.mean() * 100 if len(h2) else 0:+.1f}% · وسيطُ كلفة العقد {np.median([x[4] for x in xs]):.0f}$")


print("\n══ ١ الصفقةُ الواحدة (×4)")
stat("السوقُ هابط (قاعدةُ المسار)", [r for r in rows if r[3] == "down"])
stat("كلُّ الأيام (دخولٌ بلا قاعدة)", rows)
stat("السوقُ صاعد (عكسُ القاعدة)", [r for r in rows if r[3] == "up"])
for m in MS:
    stat(f"   هابط · {m * 100:.1f}% دون السعر", [r for r in rows if r[3] == "down" and r[2] == m])
for k, lab in ((5, "×3"), (6, "×4"), (7, "×5")):
    stat(f"   هابط · الهدف {lab}", [r for r in rows if r[3] == "down"], k)

by_day: dict[str, list] = {}
for r in rows:
    if r[3] == "down":
        by_day.setdefault(r[0], []).append(r)
days = sorted(by_day)
alld = sorted({r[0] for r in rows})


def window(start_cap, d0, d1, per_day=6, budget=200.0, pool=None):
    cash, peak, mdd, n = start_cap, start_cap, 0.0, 0
    for d in alld:
        if d < d0:
            continue
        if d >= d1:
            break
        k = 0
        for r in sorted((pool or by_day).get(d, []), key=lambda r: (r[1] != "SPY", r[1], r[2])):
            if k >= per_day:
                break
            q = int(min(budget, cash) // (r[4] + FEE))
            if q < 1:
                continue
            cash += q * (r[4] * r[6] - 2 * FEE)
            k += 1; n += 1
        peak = max(peak, cash); mdd = max(mdd, 1 - cash / peak if peak else 0)
    return cash, mdd, n


import datetime as dt
starts = [f"{y}-{m:02d}-01" for y in range(2006, 2026) for m in range(1, 13)]
end_of = lambda s: (dt.date.fromisoformat(s) + dt.timedelta(days=365)).isoformat()
rand_pool: dict[str, list] = {}
random.seed(7)
for r in rows:                                                    # الوهميّ: أيامٌ عشوائيةٌ بعدد أيام القاعدة نفسِه
    pass
rd = set(random.sample(alld, len(days)))
for r in rows:
    if r[0] in rd:
        rand_pool.setdefault(r[0], []).append(r)
print("\n══ ٢ رأسُ مال الانطلاقة — نوافذُ سنةٍ تبدأ كلَّ شهر 2006–2025 (240 نافذة) · 200$ للصفقة · ستٌّ في اليوم على الأكثر")
for cap in (100, 150, 200, 300, 400, 600, 1000, 2000, 5000):
    for lab, pool in (("القاعدة", None), ("وهميّ", rand_pool)):
        res = [window(cap, s, end_of(s), pool=pool) for s in starts]
        e = np.array([x[0] for x in res]) / cap; dd = np.array([x[1] for x in res]); nn = np.array([x[2] for x in res])
        h1 = np.array([x[0] for x, s in zip(res, starts) if s < "2016"]) / cap; h2 = np.array([x[0] for x, s in zip(res, starts) if s >= "2016"]) / cap
        print(f"  {cap:>5,}$ {lab}: رابحةٌ بعد سنة {(e > 1).mean() * 100:.0f}% · الوسيط ×{np.median(e):.2f} · أسوأُ عُشر ×{np.percentile(e, 10):.2f}"
              f" · فقدُ 80٪ فأكثر {(e < 0.2).mean() * 100:.0f}% · وسيطُ أعمق تراجع {np.median(dd) * 100:.0f}% · صفقاتٌ {np.median(nn):.0f}"
              f" · النصفان: رابحة {(h1 > 1).mean() * 100:.0f}% / {(h2 > 1).mean() * 100:.0f}%")


def window2(start_cap, d0, d1, frac, far_first, pool=None):
    """سياسةُ الحدّ اليوميّ: مجموعُ ما يُشترى في اليوم ≤ نسبةٍ من قيمة المحفظة (صفقاتُ اليوم الواحد رهانٌ واحد — تتحرّك معاً)."""
    cash, peak, mdd, n = start_cap, start_cap, 0.0, 0
    for d in alld:
        if d < d0:
            continue
        if d >= d1:
            break
        room = cash * frac
        cands = sorted((pool or by_day).get(d, []), key=lambda r: (-r[2] if far_first else r[2], r[1] != "SPY", r[1]))
        k = 0
        for r in cands:
            if k >= 6:
                break
            c = r[4] + FEE
            if c > room or c > cash:
                continue
            cash += r[4] * r[6] - 2 * FEE
            room -= c; k += 1; n += 1
        peak = max(peak, cash); mdd = max(mdd, 1 - cash / peak if peak else 0)
    return cash, mdd, n


print("\n══ ٣ حدٌّ يوميٌّ بنسبةٍ من المحفظة (صفقاتُ اليوم رهانٌ واحد) — عقدٌ لكلّ صفقة · ستٌّ على الأكثر")
for frac in (0.04, 0.08, 0.15):
    for far in (False, True):
        for cap in (200, 500, 1000, 2000, 3000, 5000, 10000):
            res = [window2(cap, s, end_of(s), frac, far) for s in starts]
            e = np.array([x[0] for x in res]) / cap; dd = np.array([x[1] for x in res]); nn = np.array([x[2] for x in res])
            h1 = np.array([x[0] for x, s in zip(res, starts) if s < "2016"]) / cap; h2 = np.array([x[0] for x, s in zip(res, starts) if s >= "2016"]) / cap
            print(f"  {frac * 100:.0f}٪ · {'الأبعدُ أوّلاً' if far else 'الأقربُ أوّلاً'} · {cap:>6,}$: رابحةٌ {(e > 1).mean() * 100:.0f}% · الوسيط ×{np.median(e):.2f}"
                  f" · أسوأُ عُشر ×{np.percentile(e, 10):.2f} · فقدُ 80٪ {(e < 0.2).mean() * 100:.0f}% · تراجع {np.median(dd) * 100:.0f}% · صفقات {np.median(nn):.0f}"
                  f" · النصفان {(h1 > 1).mean() * 100:.0f}% / {(h2 > 1).mean() * 100:.0f}%")

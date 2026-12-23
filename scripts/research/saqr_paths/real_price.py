"""السعرُ الحقيقيُّ للعقد اليوميّ كما يضعه السوق، مقابلَ سعرنا المحسوب — من عقود SPY لليوم التالي قبل الإغلاق.

عقدُ «S&P 500 عند حدٍّ فأعلى» ليوم الغد يساوي ميلَ سعر الكول بين حدَّين متجاورين؛ وأرشيفُ البوّابة (‏scripts/ops/ibkr_opt_archive) يحفظ
طلبَ عقود SPY وعرضَها دقيقةً بدقيقة ليوم الغد. فيُقرأ منهما ما يدفعه السوقُ حقّاً لكلّ بُعد، ويُقابَل بحساب ‏range_daily.ask (دون نصف الفارق)
وVIX1D كما كان في الدقيقة نفسِها — لا كما سُجّل بعد الإغلاق.

    python real_price.py مجلّدُ_الأرشيف [HH:MM]        (الأرشيف من ‏ibkr_archive pack، والدقيقةُ بتوقيت نيويورك — ‏15:40 افتراضاً)
"""
import csv
import datetime as dt
import glob
import gzip
import json
import math
import os
import sys
import urllib.request
from zoneinfo import ZoneInfo

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import range_daily as R  # noqa: E402

NY = ZoneInfo("America/New_York")


def vix1d():
    """‏VIX1D كلَّ خمس دقائق في ستّين يوماً (ياهو): {اليوم: {الدقيقة: القيمة عند نهايتها}}."""
    u = "https://query1.finance.yahoo.com/v8/finance/chart/%5EVIX1D?range=60d&interval=5m"
    with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=40) as r:
        x = json.load(r)["chart"]["result"][0]
    out = {}
    for t, c in zip(x["timestamp"], x["indicators"]["quote"][0]["close"]):
        if c:
            e = dt.datetime.fromtimestamp(t + 300, NY)
            out.setdefault(e.date().isoformat(), {})[e.strftime("%H:%M")] = c
    return out


def legs(path, day, hm):
    """طلبُ عقود SPY وعرضُها لأقرب أجلٍ بعد اليوم في تلك الدقيقة: {(الحدّ، الجهة): (الطلب، العرض)}."""
    q = {}
    with gzip.open(path, "rt") as f:
        for r in csv.reader(f):
            if r[0] == "SPY" and r[4] == "BID_ASK" and r[1] > day.replace("-", "") and dt.datetime.fromtimestamp(int(r[5]), NY).strftime("%H:%M") == hm and float(r[9]) > 0:
                q.setdefault(r[1], {})[(float(r[2]), r[3])] = (float(r[6]), float(r[9]))
    return (min(q), q[min(q)]) if q else (None, {})


def ladder(q, v):
    """لكلّ حدّ: (بُعدُه بالحركة المتوقَّعة، سعرُ السوق، سعرُنا المحسوب) — والآجلُ من تعادل الكول والبوت."""
    mid = {k: sum(x) / 2 for k, x in q.items()}
    ks = sorted({k for k, _ in q})
    F = float(np.mean([k + mid[(k, "C")] - mid[(k, "P")] for _, k in sorted((abs(mid[(k, "C")] - mid[(k, "P")]), k) for k in ks if (k, "C") in q and (k, "P") in q)[:3]]))
    (r, sl), day = R.CURVE["كما عويِر"], v / 100 / math.sqrt(252)
    out = []
    for k in ks:
        real = [s * (mid[(k - 1, c)] - mid[(k + 1, c)]) / 2 + (c == "P") for c, s in (("C", 1), ("P", 1)) if (k - 1, c) in q and (k + 1, c) in q]
        if real:
            out.append((math.log(k / F) / (R.AR.VOL_K * day), float(np.mean(real)), R.ask(F, k, r * day, sl, "C") - R.HALF))
    return F, np.array(out)


def main(folder, hm="15:40"):
    V, tot = vix1d(), []
    for p in sorted(glob.glob(os.path.join(folder, "20??-??-??.csv.gz"))):
        day = os.path.basename(p)[:10]
        exp, q = legs(p, day, hm)
        v = V.get(day, {}).get(hm)
        if not q or v is None:
            print(f"{day}: لا أسعارَ عند {hm}")
            continue
        F, a = ladder(q, v)
        z = a[(a[:, 0] >= -1.2) & (a[:, 0] <= -.5)]
        tot += list(100 * (z[:, 1] - z[:, 2]))
        print(f"{day} {hm} · أجل {exp} · SPY {F:.2f} · VIX1D {v:.2f} · سعرُ السوق ناقصُ سعرنا بالسنت: " + " · ".join(f"عند {x:+.2f} {100 * (m - c):+.1f}" for x, m, c in a if x <= .8))
    if tot:
        print(f"في منطقة عقد صقر (‎−1.2 إلى ‎−0.5): {np.mean(tot):+.1f} سنت بالمتوسّط، وأبعدُها {max(tot, key=abs):+.1f} — من {len(tot)} حدّاً")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    main(*sys.argv[1:3])

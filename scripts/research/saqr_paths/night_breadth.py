"""‏H297 — أيقوى عقدُ الغد ليلةَ الإشارة متى صعد السوقُ في يومها صعوداً واسعاً؟ (المالك 2026-12-29: «كلُّ العوامل التي تساعد في إنجاح الصفقة تقوى معاً»)

    PYTHONPATH=<duckdb>:. python night_breadth.py <e.db> <مجلّد المصفوفات>

الاتّساع: حصّةُ الشركات التي أغلقت فوق سعر افتتاحها في ذلك اليوم (116 شركةً من شموع اليوم، ‏Yahoo Finance). والثمنُ من عروض SPY المسجَّلة عند الإغلاق وفوقه سنتٌ
ونصفٌ و2.29$ للعقد (‏steady_nights.one): ‏Philipp D. Dubach، Historic Options Dataset، رخصة MIT.
"""
import contextlib
import datetime as dt
import glob
import io
import json
import os
import sys

DB, OUT = sys.argv[1:3]
sys.argv = ["x", DB, OUT, "rule"]
import numpy as np  # noqa: E402

with contextlib.redirect_stdout(io.StringIO()):
    import steady_nights as S  # noqa: E402

IX = {str(d)[:10]: i for i, d in enumerate(S.D.d)}


def breadth():
    rows = []
    for f in sorted(glob.glob("data/*.json")):
        try:
            r = json.load(open(f))["chart"]["result"][0]
            q, t = r["indicators"]["quote"][0], r["timestamp"]
        except (KeyError, TypeError, IndexError, ValueError):
            continue
        if os.path.basename(f).startswith("^") or r["meta"].get("instrumentType") not in (None, "EQUITY"):
            continue
        x = np.full(S.n, np.nan)
        for a, o, c in zip(t, q["open"], q["close"]):
            i = IX.get(dt.datetime.fromtimestamp(a, dt.timezone.utc).date().isoformat())
            if i is not None and o and c:
                x[i] = c > o
        rows.append(x)
    z = np.array(rows)
    return len(rows), np.where(np.sum(~np.isnan(z), 0) >= 40, np.nanmean(z, 0), np.nan)


def cell(g, m):
    x = g[m & np.isfinite(g)]
    return f"{len(x):3d} ليلة {100 * (x > 0).mean():3.0f}٪ {x.mean():+5.1f}$ (t {x.mean() / x.std() * len(x) ** .5:+.1f})" if len(x) > 5 else f"{len(x):3d} ليلة —"


N, B = breadth()
SETS = {"كلُّ ليالي الإشارة": S.SIG, "الحصّةُ دون 40٪": S.SIG & (B < .4), "40–60٪": S.SIG & (B >= .4) & (B < .6), "60–70٪": S.SIG & (B >= .6) & (B < .7), "70٪ فأكثر": S.SIG & (B >= .7),
        "80٪ فأكثر": S.SIG & (B >= .8), "دون إشارة: 85٪ فأكثر": ~S.SIG & (B >= .85), "دون إشارة: 15٪ فأقلّ": ~S.SIG & (B <= .15)}
print("شركات", N, "· العهود:", " · ".join(e for e, _ in S.ERA))
for z in (-1.0, -.75, -.5, -.25):
    c, g = S.one(z)
    for nm, m in SETS.items():
        m = m & ~S.FAR
        ok = m & np.isfinite(g)
        print(f"{z:+.2f} {nm:22s} ثمنُه {np.nanmean(c[ok]) if ok.any() else 0:3.0f}$ | " + " | ".join(cell(g, m & e) for _, e in S.ERA) + " ‖ معاً " + cell(g, m))

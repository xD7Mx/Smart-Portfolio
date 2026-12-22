"""‏D1117 — الشراءُ قبل الإغلاق بدقائق بدل ما بعده: هل يبقى ربحُ العقد الواحد والنطاق في أيّام القوّة؟

كان «النطاقُ اليوميّ» يشتري بين 16:02 و16:14، وفي مساء 2026-12-22 قُرئت بوّابةُ IBKR ثلاثَ مرّاتٍ فلم يكن لعقد الغد طلبٌ ولا عرضٌ فيها.
فالقرارُ والسعرُ هنا بشمعة الخمس دقائق التي تُغلق عند 15:55 (أو قبلها) من SPY، والحسمُ بإغلاق المؤشّر في الجلسة التالية كما هو.
ومعه الأداةُ البديلة: فارقُ XSP بدرجتين متجاورتين (عمولةُ ساقين ونصفُ فارقٍ سنتان) إن لم يُسعَّر الثنائيّ أصلاً.
السعرُ من منحنى ‏range_daily نفسِه — تقديرٌ لا سجلّ.
    python range_preclose.py SPY.csv.gz        شموعُ IBKR ‏(t, o, h, l, c) كما تجلبها مهمّةُ ibkr_bars
"""
import math
import sys

import numpy as np
import pandas as pd

import range_daily as R

FROM = "2016-12-01"
TOOLS = (("الثنائيّ (0.18$ ونصفُ فارقٍ سنت)", .178, .01), ("فارقُ XSP (1.5$ للساقين ونصفُ فارقٍ سنتان)", 1.5, .02))


def bars(path):
    d = pd.read_csv(path)
    t = pd.to_datetime(d["t"], unit="s", utc=True).dt.tz_convert("America/New_York")
    d["day"], d["hm"] = t.dt.strftime("%Y-%m-%d"), t.dt.strftime("%H:%M")
    return d.pivot_table(index="day", columns="hm", values="c", aggfunc="last")


def nights(D, p, hm, fee, half):
    """ربحُ كلّ يومِ قوّةٍ من الثمن: العقدُ عند −0.9، والنطاق. ‏hm شمعةُ القرار — وNone بإغلاق المؤشّر نفسِه."""
    k1, sl = R.CURVE["كما عويِر"]
    r, one, box = (p[hm] / p["15:55"]).to_dict() if hm else {}, [], []
    for i in range(252, D.n - 1):
        q = r.get(D.d[i]) if hm else 1.0
        if D.d[i] < FROM or q is None or q != q:
            continue
        now, last = D.c[i] * q, D.c[i - 199:i]
        if not (now > (last.sum() + now) / 200 and now >= D.c[i - 19:i].max()):
            continue
        F, v, s0 = now / 10, D.v1[i], k1 * D.v1[i] / 100 / math.sqrt(252)
        o, k = R.AR.one(now, v), R.AR.plan(now, v)
        if o is None or k is None:
            continue
        end = D.c[i + 1] / 10
        cost = lambda K, rt: R.ask(F, K, s0, sl, rt) - R.HALF + half + fee / 100     # noqa: E731, B023
        a = cost(o["k"], "C")
        one.append((D.real[i], 100 * (float(end >= o["k"]) - a), 100 * a))
        b = cost(k["lo"], "C") + cost(k["hi"], "P")
        box.append((D.real[i], 100 * (float(end >= k["lo"]) + float(end < k["hi"]) - b), 100 * b))
    return np.array(one, float), np.array(box, float)


def say(x):
    t = lambda y: y.mean() / (y.std(ddof=1) / len(y) ** .5)       # noqa: E731
    g, re = x[:, 1], x[x[:, 0] > 0, 1]
    return f"{len(g)} يوماً فاز {np.mean(g > 0) * 100:.0f}٪ {g.mean():+.1f}$ (t {t(g):+.1f}) من {x[:, 2].mean():.0f}$ · بـVIX1D الحقيقيّ {len(re)} يوماً {np.mean(re > 0) * 100:.0f}٪ {re.mean():+.1f}$ (t {t(re):+.1f})"


def main():
    D, p = R.Days(), bars(sys.argv[1])
    for hm in (None, "15:50", "15:45", "15:40", "15:30"):
        print("القرارُ", "بعد الإغلاق (كما كان)" if not hm else f"بإغلاق شمعة {hm}")
        for name, fee, half in TOOLS:
            one, box = nights(D, p, hm, fee, half)
            print("  ", name, "\n      عقد −0.9:", say(one), "\n      النطاق:  ", say(box))


if __name__ == "__main__":
    main()

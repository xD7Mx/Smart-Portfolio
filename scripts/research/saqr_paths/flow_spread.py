"""‏H161 — إشارةُ «التدفّق المؤكَّد» (‏H130) بعقدين لليوم نفسِه بدل بوتٍ واحد: يُدفع أقلّ، وتُحسم بالإغلاق بلا أمر بيع.

المالك 2026-12-24: «أكمل البحث عن طريقة ترفع النمو الأسبوعي إلى 20%». البوتُ الواحدُ ثمنُه نحو 140$ ونجاحُه 36٪؛ والعقدان (بوتٌ يُشترى وبوتٌ أدنى يُباع، أو كولان
بالدفع نفسِه) يدفعان متى أُغلق المؤشّرُ دون الحدّ. الشبكةُ: مركزُ الحدّين من ‎−1.0 إلى ‎+1.2 من الحركة الباقية × عرضُ 1 و2 و3 و5 نقاط = 48.
الثمنُ من مؤشّر الخوف لحظتَها كما في ‏flow_agree.py، وفوقه انحرافُ الأسعار بالحدّ وسنتٌ ونصفٌ للأمر، والعمولةُ 2.39$ — وكلُّ الأيّام بالقاعدة نفسِها للمقارنة.

    python3 scripts/research/saqr_paths/flow_spread.py [انحراف ٪ لكلّ حركة، 8] [سنتاتٌ فوق المحسوب، 1.5]
"""
import datetime as dt
import json
import math
import os
import sys

SK, OVER = float(sys.argv[1]) / 100 if len(sys.argv) > 1 else .08, float(sys.argv[2]) / 100 if len(sys.argv) > 2 else .015
sys.argv = sys.argv[:1]
import numpy as np                              # noqa: E402

import flow_agree as F                           # noqa: E402

LV, FEE = 733.0, 2.39


def ncdf(x):
    return .5 * (1 + np.vectorize(math.erf)(x / 2 ** .5))


def put(S, K, s):
    d = np.log(S / K) / s + s / 2
    return K * ncdf(s - d) - S * ncdf(-d)


def growth(r, per_week):
    """أعلى نموٍّ أسبوعيٍّ بحصّةٍ واحدةٍ ثابتة — والحصّةُ نفسُها."""
    f = np.arange(.01, .96, .01)
    g = np.log1p(np.maximum(f[:, None] * r[None], -.999)).mean(1)
    j = int(g.argmax())
    return (math.exp(max(g[j], 0) * per_week) - 1) * 100, f[j] if g[j] > 0 else 0


def sigma(sym):
    """حركةُ ما بقي من الجلسة كما يسعّرها السوق لكلّ يومٍ وشمعة — نسخةُ ‏flow_agree.main."""
    r = json.load(open(os.path.join(F.HERE, "data", "daily", "VIX.json")))["chart"]["result"][0]
    vix = {dt.datetime.fromtimestamp(t, F.NY).date(): x for t, x in zip(r["timestamp"], r["indicators"]["quote"][0]["close"]) if x}
    ds, A = F.load(sym)
    n, C = len(ds), A[:, :, 3]
    pc, rem, late = np.r_[np.nan, C[:-1, 77]], np.log(C[:, 77:] / C), np.array([d.year >= 2022 for d in ds])
    base = np.array([np.nan] + [vix.get(ds[i - 1], np.nan) for i in range(1, n)])[:, None] * np.exp(-F.BETA * np.log(C / pc[:, None])) / 100 / math.sqrt(252)
    sg = np.full((n, 78), np.nan)
    for k in range(5, 54):
        for h in (False, True):
            g = (late == h) & ~np.isnan(base[:, k])
            g[:60] = False
            sg[g, k] = base[g, k] * np.abs(rem[g, k]).mean() / (base[g, k].mean() * math.sqrt(2 / math.pi)) * F.PREM
    return ds, A, sg


def trades(ds, A, sg, idx, ks, m, w):
    """(كلفةُ الأمر، ما دفعه) لمركزٍ ‏m من الحركة الباقية وعرضِ ‏w — بحدودٍ صحيحة على مستوى XSP."""
    s, S = sg[idx, ks], LV
    ST = LV * A[idx, 77, 3] / A[idx, np.minimum(ks + 1, 77), 0]                # التنفيذُ عند افتتاح الشمعة التالية
    k2 = np.round(S * np.exp(m * s) - w / 2)
    k1 = k2 + w
    iv = lambda K: s * (1 - SK * np.clip(np.log(K / S) / s, -2.5, 2.5))        # noqa: E731
    c = put(S, k1, iv(k1)) - put(S, k2, iv(k2)) + OVER
    return 100 * c + FEE, 100 * np.clip(k1 - ST, 0, w)


def main():
    print(f"انحراف {SK:.2f} · فوق المحسوب {100 * OVER:.1f} سنت")
    for sym in ("SPY", "QQQ"):
        ds, A, sg = sigma(sym)
        tot, yr = -F.D * F.agree(A).sum(2), np.array([d.year for d in ds])
        first = np.array([next((k for k in range(5, 54) if tot[i, k] <= -7), -1) for i in range(len(ds))])
        first[:60] = -1
        sel, ev = np.where((first >= 0) & ~np.isnan(sg[np.arange(len(ds)), np.maximum(first, 5)]))[0], np.arange(60, len(ds))
        ev = ev[~np.isnan(sg[ev, 7])]
        mv = np.log(A[sel, 77, 3] / A[sel, np.minimum(first[sel] + 1, 77), 0]) / sg[sel, first[sel]]
        yrs = len(ds) / 252
        print(f"══ {sym} · {len(sel)} يوماً اتّفقت، {len(sel) / yrs:.0f} في السنة · الحركةُ بعدها بوحدتها: الوسط {np.median(mv):+.2f} المتوسّط {mv.mean():+.3f} (t {mv.mean() / mv.std() * len(mv) ** .5:+.1f}) الاتّساع {mv.std():.2f}")
        rows = []
        for m in np.arange(-1.0, 1.21, .2):
            for w in (1, 2, 3, 5):
                c, v = trades(ds, A, sg, sel, first[sel], m, w)
                ok = (c > 8) & (c < 100 * w - 3)
                r, e = v[ok] / c[ok] - 1, yr[sel][ok] >= 2022
                if ok.sum() < 200:
                    continue
                cb, vb = trades(ds, A, sg, ev, np.full(len(ev), 7), m, w)
                o = (cb > 8) & (cb < 100 * w - 3)
                rows.append((growth(r, len(r) / yrs / 52), m, w, np.median(c[ok]), 100 * (r > 0).mean(), 100 * r.mean(), r.mean() / r.std() * len(r) ** .5, 100 * r[~e].mean(), 100 * r[e].mean(), 100 * (vb[o] / cb[o] - 1).mean()))
        rows.sort(key=lambda x: -x[0][0])
        for g, m, w, c, win, a, t, a1, a2, b in rows[:7] + [x for x in rows if x[4] >= 78][:4]:
            print(f"  مركز {m:+.1f} عرض {w}: كلفة {c:.0f}$ نجح {win:.0f}٪ متوسّط {a:+.1f}٪ (t {t:+.1f}) قبل 2022 {a1:+.1f} ومنذها {a2:+.1f} · كلّ الأيّام {b:+.1f}٪ · نموّ الأسبوع {g[0]:.2f}٪ بحصّة {g[1]:.2f}")


if __name__ == "__main__":
    main()

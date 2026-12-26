"""‏H238 (ب) — «محرّكُ الاحتمال» من خطّة الوكيل: نموذجٌ يتعلّم ممّا مضى ويقدّر احتمالَ بلوغ ‎+40٪ قبل ‎−25٪، ولا يُشترى إلا ما قدّره 80٪ فأكثر.

يُدرَّب على كلّ ما حُسم قبل السنة، ويُمتحن عليها وحدها (2021 إلى 2026) — سنةٌ بسنة، على عقود prob_first.py نفسِها.
    PYTHONPATH=<sklearn> python3 prob_model.py <ملفّ الحفظ>
"""
import sys

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier as HGB
from sklearn.linear_model import LogisticRegression as LR
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler as SS

import prob_first as P

e, p = pd.read_pickle(sys.argv[1])
rng = np.random.default_rng(0)
for tp, sl, hold in ((.4, .25, 20), (.4, 0, 30)):
    x = P.outcome(e, p, tp, sl, hold, True).copy()
    x = x[x.t >= 21]
    s = np.where(x.c, 1.0, -1.0)
    F = pd.DataFrame({"c": s, "e": x.e * s, "rsi": (x.rsi - 50) * s, "mh": x.mh * s, "vw": x.vw * s, "vr": np.log(x.vr.clip(.05, 20)), "brk": np.where(x.c, x.bu, x.bd).astype(float), "ret": np.where(x.c, x.ru, x.rd).astype(float),
                      "ext": x.ext * s, "m20": x.m20 * s, "m5": x.m5 * s, "m200": x.m200 * s, "rv": x.rv, "iv": x.iv, "ivrv": x.iv / x.rv, "de": x.de, "t": x.t, "a": x.a, "sp": 1 - x.b / x.a, "me": x.me * s, "mm": x.mm * s, "mrsi": (x.mrsi - 50) * s,
                      "mm5": x.mm5 * s, "vix": x.vix.fillna(18)}).replace([np.inf, -np.inf], np.nan).fillna(0)
    y, yr = (x.how == 2).to_numpy(int), (1970 + x.dd / 365.25).astype(int).to_numpy()
    out = {k: np.full(len(x), np.nan) for k in ("خطّيّ", "أشجار")}
    for Y in range(2021, 2027):
        a, b = x.dd.to_numpy() < (Y - 1970) * 365.25 - 45, yr == Y                         # ‏45 يوماً: لا يُدرَّب على ما لم يُحسم بعد
        if b.sum() < 200:
            continue
        for k, m in (("خطّيّ", make_pipeline(SS(), LR(C=.05, max_iter=500))), ("أشجار", HGB(max_iter=120, max_depth=4, learning_rate=.05, min_samples_leaf=200, l2_regularization=5))):
            out[k][b] = m.fit(F[a], y[a]).predict_proba(F[b])[:, 1]
    print(f"══ هدف +40٪ · {'وقف −25٪' if sl else 'بلا وقف'} · المعدّلُ العامّ {100 * y.mean():.0f}٪")
    for k, q in out.items():
        ok = np.isfinite(q)
        z = x[ok].assign(q=q[ok], y=y[ok])
        print(f"  {k}: أعلى احتمالٍ قدّره {100 * z.q.max():.0f}٪ · ما قدّره 80٪ فأكثر {int((z.q >= .8).sum())} عقداً · ‏Brier {((z.q - z.y) ** 2).mean():.3f} (بلا نموذج {(z.y.mean() * (1 - z.y.mean())):.3f})")
        for nm, v in (("أعلى 10٪ احتمالاً", z[z.q >= z.q.quantile(.9)]), ("أعلى 1٪", z[z.q >= z.q.quantile(.99)]), ("أفضلُ عقدٍ كلَّ يوم", z.sort_values("q").groupby("dd").tail(1)), ("ما قدّره 80٪", z[z.q >= .8])):
            if len(v) < 20:
                continue
            g = 1970 + v.dd / 365.25
            print(f"    {nm}: قدّر {100 * v.q.mean():.0f}٪ — {P.cell(v)} · حتى 2023 {P.cell(v[g < 2024])} · بعدها {P.cell(v[g >= 2024])}", flush=True)

"""‏D1172 · ‏H201 — كم أمراً يُنفَّذ بحدّ المسار؟ على ليالي الإشارة بالعرض والطلب الحقيقيّين لـSPY.

    python order_limit.py <مجلّد عقود SPY> <مجلّد أسعاره> [2016]

لكلّ ليلةٍ يُحسب الحدُّ كما يحسبه الخادم على الدرجتين الحقيقيّتين نفسيهما، ويُقارَن بما يطلبه السوقُ فعلاً: يُنفَّذ الأمرُ متى كان العرضُ عند الحدّ أو دونه، وبسعر السوق لا بالحدّ."""
import math
import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("SP_STATE_DIR", tempfile.mkdtemp())
os.environ.setdefault("LASTGOOD_PATH", os.path.join(os.environ["SP_STATE_DIR"], "lastgood.json"))
import numpy as np  # noqa: E402

import real_night as N  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "backend"))
from app.services import saqr_range as RG  # noqa: E402
from app.services import saqr_replay as RP  # noqa: E402
from app.services import saqr_spread as SS  # noqa: E402

F, G = 733.0, N.G                                                 # الحسابُ على مستوى المؤشّر الحاليّ
rows = []
for d in sorted(N.B):
    if d not in N.ix or N.ix[d] >= N.n - 1 or not G.sig[N.ix[d]]:
        continue
    i = N.ix[d]
    vol, s0 = N.u[i] * 100 * math.sqrt(252), N.px[d]
    for w in (1, 3):
        r = N.pair(d, .5, w / F)
        if not r or not 4 < vol < 100:
            continue
        cost, mid, _, paid, wide = r
        k = [q for q in sorted(k for t, k in N.B[d] if t == "p") if q <= s0 * math.exp(-.5 * .9 * N.u[i]) + 1e-9][-1] * F / s0
        width, n, s = wide * F / s0, 12, RG.VOL_K * vol / 100 / math.sqrt(252)
        est = math.ceil((sum(RP._odds(F, k - (j + .5) * width / n, vol, "C") for j in range(n)) / n + RP.HALF) * 100 - 1e-6) / 100
        p = [RG.odds(RG.LOW, max(RG.LOW[0], math.log((k - j * width / n) / F) / s)) for j in range(n + 1)]
        path = math.nan if None in p else math.floor((sum(p) / len(p) - SS.FEE / 100 / w - SS.EDGE) * 100 + 1e-9) / 100
        rows.append((d, w, cost / wide, mid / wide, paid / wide, est, path))
print("كلُّه بالسنت لكلّ نقطة عرض")
for w in (1, 3):
    for era, lo, hi in (("2016–10/2022", "0", "2022-11"), ("11/2022–2025", "2022-11", "9")):
        c, m, p, e, l = np.array([r[2:] for r in rows if r[1] == w and lo <= r[0] < hi]).T
        gap = 100 * (c - e)
        print(f"عرضُ {w} · {era} · {len(c)} ليلة: السوقُ فوق المحسوب {gap.mean():+.1f} (أدنى عُشرٍ {np.percentile(gap, 10):+.1f}، وسيطُه {np.median(gap):+.1f}، أعلى عُشرٍ {np.percentile(gap, 90):+.1f})")
        for name, cap in [("حدُّ المسار", l)] + [(f"المحسوبُ +{o}", e + o / 100) for o in (2, 3, 4, 5, 6, 8)] + [("بلا حدّ", e + 9)]:
            f, g = c <= cap + 1e-9, 100 * (p - c - SS.FEE / 100 / w)
            print(f"    {name}: نُفّذ {100 * f.mean():.0f}٪، ربحُ المنفَّذ {g[f].mean():+.1f} ونجاحُه {100 * (g[f] > 0).mean():.0f}٪، وربحُ الليلة {g[f].sum() / len(c):+.2f}")

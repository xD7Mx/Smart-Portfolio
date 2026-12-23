"""200$ بالنظام المثبَّت (‏D1116: الارتداد، ثمّ العقدُ إلى نحو 400$، ثمّ النطاق) بعد عمولة كلّ أمر: سنةً سنة منذ 2022، ثمّ بالتراكم سنةً وسنتين وثلاثاً من كلّ شهر.
المؤشّرُ والأسهمُ أسعارُها حقيقيّة، وسعرُ العقد محسوبٌ من منحنى ‏range_daily — ومعه السعرُ الأغلى 5٪."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import range_daily as R  # noqa: E402

YEARS = ("2022-05-16", "2023-05-16"), ("2023-01-03", "2024-01-01"), ("2024-01-02", "2025-01-01"), ("2025-01-02", "2026-01-01"), ("2026-01-02", "2027"), ("2026-07-01", "2027")


class Fees(R.Book):
    """محفظةُ ‏Book نفسُها، ومعها عمولةُ أوامر الارتداد كما هي على محفظةٍ صغيرة: أمرا شراءٍ وأمرُ بيع بـ0.35$ (المتدرّجة)."""

    def walk(q, a, m, eq, rebound=True, fee=.35):
        cash, due, had, path, won = eq, 0.0, None, [], []
        for i in range(a, a + m):
            cash, due = cash + due, 0.0
            if had:
                due, had = had[1], won.append(had[1] > had[0])
            cash *= 1 + q.reb[i]
            cash -= 2 * fee if q.reb[i] and not q.reb[i - 1] else 0
            cash -= fee if q.reb[i] and i + 1 < len(q.reb) and not q.reb[i + 1] else 0
            path.append(cash + due)
            if i in q.sig:
                cost, pay = q.buy(i, cash + due, cash)
                if cost:
                    cash, had = cash - cost, (cost, pay)
        return np.array(path), won


def main():
    D, reb, busy = R.with_rebound()
    days = [i for i in np.where(D.sig & ~busy)[0] if not np.isnan(D.x1[i])]
    B = {c: Fees(D, reb, days, R.CURVE[c], R.AR.choose) for c in ("كما عويِر", "أغلى 5٪")}
    at = lambda x: int(np.searchsorted(D.d, x))                      # noqa: E731
    for a, b in YEARS:
        i, e = at(a), min(at(b), D.n - 1)
        (p, w), (x, _) = (k.walk(i, e - i, 200.0) for k in B.values())
        wk = np.array([p[min(k + 5, len(p) - 1)] / p[k] - 1 for k in range(0, len(p) - 1, 5)])
        print(f"{a} → {D.d[e - 1]}: {p[-1]:.0f}$ · أغلى 5٪ {x[-1]:.0f}$ · أدنى {p.min():.0f}$ · ليالٍ {sum(w)}/{len(w)} · أسابيع خضراء {(wk > .001).sum()} حمراء {(wk < -.001).sum()} · أفضلُها {wk.max() * 100:+.0f}٪")
    for nm, a, b in (("2000–2012", "2000-02-01", "2013-01-01"), ("2013–2026", "2013-01-01", "2027")):
        for y in (1, 2, 3):
            m, r = 252 * y, []
            for c, k in B.items():
                e = np.array([k.walk(s, m, 200.0)[0][-1] for s in range(at(a), min(at(b), D.n - m), 21)])
                r.append(f"{c}: وسيط {np.median(e):.0f}$ عُشر {np.quantile(e, .1):.0f}$ رابحة {np.mean(e > 200) * 100:.0f}٪")
            print(nm, f"بعد {y} سنة", " · ".join(r))


if __name__ == "__main__":
    main()

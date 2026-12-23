"""‏H113: من 200$ إلى كلّ مرحلة (‎+30٪ ثمّ 400$ و1,000$ و2,000$ و5,000$ و10,000$) بشيفرة التطبيق نفسِها — كم بدايةً بلغتها، وفي كم شهر.

البدايةُ كلَّ خمس جلسات، ومدّةُ المشي ثلاثُ سنواتٍ ونصف، والمالُ يعود في اليوم التالي، وعمولةُ كلّ أمر محسوبة. ومعه السعرُ الأغلى 5 و10٪، والبدايةُ والمؤشّرُ دون متوسّط 200 يوم.
المؤشّرُ والأسهمُ أسعارُها حقيقيّة، وسعرُ العقد محسوبٌ من منحنى ‏range_daily.   python milestones.py
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import range_daily as R  # noqa: E402

GOALS, MONTH = (260, 400, 1000, 2000, 5000, 10000), 21


def walk(book, sig, a, days, eq):
    """(يومُ بلوغ كلّ مرحلة، ليالي العقود، الرابحةُ منها)"""
    D, reb, cash, due, had, at, n, w = book.D, book.reb, eq, 0.0, None, {}, 0, 0
    for i in range(a, min(a + days, D.n)):
        cash, due = cash + due, 0.0
        if had:
            due, n, w, had = had[1], n + 1, w + (had[1] > had[0]), None
        if reb[i]:
            cash = cash * (1 + reb[i]) - (.70 if not reb[i - 1] else 0) - (.35 if i + 1 < D.n and not reb[i + 1] else 0)
        for g in GOALS:
            if cash + due >= g:
                at.setdefault(g, i - a)
        if len(at) == len(GOALS):
            break
        if sig[i]:
            cost, pay = book.buy(i, cash + due, cash)
            if cost:
                cash, had = cash - cost, (cost, pay)
    return at, n, w


def table(name, W, sig, curve, rule, a, b, only=None, eq=200.0, days=882):
    book = R.Book(W[0], W[1], [], curve, rule)
    at = lambda x: int(np.searchsorted(W[0].d, x))                   # noqa: E731
    X = [walk(book, sig, i, days, eq) for i in range(at(a), at(b), 5) if only is None or only[i]]
    say = []
    for g in (g for g in GOALS if g > eq):
        t = np.array([x[0].get(g, 1e9) for x in X])
        q = np.mean(t < 1e9)
        say.append(f"{g:,}$ {q:.0%}" + (f" في {np.median(t) / MONTH:.1f} شهراً" if q > .5 else ""))
    print(f"{name} ({len(X)} بداية): " + " · ".join(say) + f" · نجاحُ الليالي {sum(x[2] for x in X) / sum(x[1] for x in X):.0%}")


def main():
    W = R.with_rebound()
    D, _, busy = W
    sig = D.sig & ~busy & ~np.isnan(D.x1)
    new, old, one = ("2013-01-01", "2023-06-01"), ("2000-02-01", "2009-06-01"), (lambda *a: R.AR.choose(*a, alone=True))
    for nm, c in R.CURVE.items():
        table(f"القاعدة 2013–2026 {nm}", W, sig, c, R.AR.choose, *new)
        table(f"العقدُ وحده 2013–2026 {nm}", W, sig, c, one, *new)
        table(f"القاعدة 2000–2012 {nm}", W, sig, c, R.AR.choose, *old)
    c = R.CURVE["كما عويِر"]
    table("والبدايةُ دون متوسّط 200 يوم، 2013–2026", W, sig, c, R.AR.choose, *new, only=D.c < D.ma)
    table("والبدايةُ دون متوسّط 200 يوم، 2000–2012", W, sig, c, R.AR.choose, *old, only=D.c < D.ma)
    table("من 1,000$، 2013–2026", W, sig, c, R.AR.choose, *new, eq=1000.0)


if __name__ == "__main__":
    main()

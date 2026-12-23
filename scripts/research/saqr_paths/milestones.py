"""‏H113: من 200$ إلى كلّ مرحلة (‎+30٪ ثمّ 400$ و1,000$ و2,000$ و5,000$ و10,000$) بشيفرة التطبيق نفسِها — كم بدايةً بلغتها، وفي كم شهر.

البدايةُ كلَّ خمس جلسات، ومدّةُ المشي ثلاثُ سنواتٍ ونصف، والمالُ يعود في اليوم التالي، وعمولةُ كلّ أمر محسوبة. ومعه السعرُ الأغلى 5 و10٪، والبدايةُ والمؤشّرُ دون متوسّط 200 يوم.
المؤشّرُ والأسهمُ أسعارُها حقيقيّة، وسعرُ العقد محسوبٌ من منحنى ‏range_daily.   python milestones.py
  order   بعمولة الحساب الأساسيّ (‎2.29$ لكلّ أمر شراءٍ أو بيع، قولُ المالك 2026-12-23): ومن أيّ مبلغٍ تستحقّ أسهمُ الارتداد عمولتَها
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import range_daily as R  # noqa: E402

GOALS, MONTH, ORDER = (260, 400, 1000, 2000, 5000, 10000), 21, 2.29


class PerOrder(R.Book):
    """عمولةُ الأمر كاملةً بدل عمولة العقد التي في سعره — والعددُ ينقص إن لم يتّسع له النقد."""

    def buy(q, i, eq, cash):
        k, cost, pay = R.AR.plan(R.LEVEL, q.D.v1[i]), 0.0, 0.0
        for g in q.rule(eq, cash, k, R.LEVEL, q.D.v1[i], bool(q.D.hot[i])) if k else []:
            a, w = q._leg(i, g["right"], g["k"])
            a -= R.AR.FEE / 100
            n = min(g["qty"], int((cash - cost - ORDER) // (100 * a)))
            if a <= g["cap"] and n > 0:
                cost, pay = cost + 100 * n * a + ORDER, pay + 100 * n * w
        return cost, pay


def walk(book, sig, a, days, eq, busy=None, floor=0.0, fees=(.70, .35)):
    """(يومُ بلوغ كلّ مرحلة، ليالي العقود، الرابحةُ منها) — والارتدادُ لا يبدأ دون ‏floor، وليلتُه إذن للعقد (‏busy)."""
    D, reb, cash, due, had, at, n, w, on = book.D, book.reb, eq, 0.0, None, {}, 0, 0, False
    for i in range(a, min(a + days, D.n)):
        cash, due = cash + due, 0.0
        if had:
            due, n, w, had = had[1], n + 1, w + (had[1] > had[0]), None
        on = bool(reb[i]) and (cash >= floor if not reb[i - 1] or i == a else on)
        if on:
            cash = cash * (1 + reb[i]) - (fees[0] if not reb[i - 1] else 0) - (fees[1] if i + 1 < D.n and not reb[i + 1] else 0)
        for g in GOALS:
            if cash + due >= g:
                at.setdefault(g, i - a)
        if len(at) == len(GOALS):
            break
        if sig[i] and not (busy is not None and busy[i] and cash >= floor):
            cost, pay = book.buy(i, cash + due, cash)
            if cost:
                cash, had = cash - cost, (cost, pay)
    return at, n, w


def table(name, W, sig, curve, rule, a, b, only=None, eq=200.0, days=882, book=R.Book, **k):
    book = book(W[0], W[1], [], curve, rule)
    at = lambda x: int(np.searchsorted(W[0].d, x))                   # noqa: E731
    X = [walk(book, sig, i, days, eq, **k) for i in range(at(a), at(b), 5) if only is None or only[i]]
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
    if sys.argv[1:] == ["order"]:
        full, c = D.sig & ~np.isnan(D.x1), R.CURVE["كما عويِر"]
        for era, w in (("2013–2026", new), ("2000–2012", old)):
            for floor in (0, 300, 400, 600, 1e9):
                nm = f"{era} عمولةُ {ORDER}$ للأمر، والارتدادُ " + ("لا يعمل" if floor == 1e9 else f"من {floor}$")
                table("القاعدة " + nm, W, full, c, R.AR.choose, *w, book=PerOrder, busy=busy, floor=floor, fees=(ORDER, ORDER))
                table("العقدُ وحده " + nm, W, full, c, one, *w, book=PerOrder, busy=busy, floor=floor, fees=(ORDER, ORDER))
        return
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

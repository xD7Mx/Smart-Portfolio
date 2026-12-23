"""‏H113: من 200$ إلى كلّ مرحلة (‎+30٪ ثمّ 400$ و1,000$ و2,000$ و5,000$ و10,000$) بشيفرة التطبيق نفسِها — كم بدايةً بلغتها، وفي كم شهر.

البدايةُ كلَّ خمس جلسات، ومدّةُ المشي ثلاثُ سنواتٍ ونصف، والمالُ يعود في اليوم التالي، وعمولةُ كلّ أمر محسوبة. ومعه السعرُ الأغلى 5 و10٪، والبدايةُ والمؤشّرُ دون متوسّط 200 يوم.
المؤشّرُ والأسهمُ أسعارُها حقيقيّة، وسعرُ العقد محسوبٌ من منحنى ‏range_daily.   python milestones.py
  order   بعمولة الحساب الأساسيّ (‎2.29$ لكلّ أمر شراءٍ أو بيع، قولُ المالك 2026-12-23): ومن أيّ مبلغٍ تستحقّ أسهمُ الارتداد عمولتَها
  back [من] [إلى]   متى تعود محفظةٌ خاسرةٌ إلى بدايتها والمؤشّرُ تحت متوسّط 200 يومٍ بأقلّ من 3٪ (المالك 2026-12-23: «محفظة صقر… تحويلها للربحية هو أقوى برهان»)
  night [من] [إلى]  ليلةٌ واحدةٌ من أقوى الليالي بحجمٍ يعيدها (‏D1132)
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


def back(W, eq=866.70, goal=1000.0):
    """من كلّ يومٍ كيومنا: كم بدايةً عادت في شهرٍ وشهرين وستّةٍ وسنة، وكم هبطت قبلها دون 80٪ من بدايتها — بأحجامٍ مختلفة."""
    D, reb, busy = W
    sig, A, keep = D.sig & ~np.isnan(D.x1), R.AR, (R.AR.RISK, R.AR.RISK_ONE, R.AR.CALLS, R.AR.HOT_SHARE, R.AR.SOLO_SHARE)
    near, one = (D.c < D.ma) & (D.c / D.ma > .97), (lambda *a: A.choose(*a, alone=True))
    at = lambda x: int(np.searchsorted(D.d, x))                      # noqa: E731
    for nm, v, rule in (("القاعدة كما تعمل", keep, A.choose), ("نطاقٌ وكولٌ بضعف الحجم", (.20, .20, .20, .50, .20), A.choose), ("الكولُ وحده بثلث المحفظة", (*keep[:3], .45, .30), one), ("الكولُ وحده بنصفها", (*keep[:3], .60, .50), one)):
        A.RISK, A.RISK_ONE, A.CALLS, A.HOT_SHARE, A.SOLO_SHARE = v
        for era, a, b in (("2013–2026", "2013-01-01", None), ("2000–2012", "2000-02-01", "2013-01-01")):
            book, T, low = R.Book(D, reb, [], R.CURVE["كما عويِر"], rule), [], []
            for s in (i for i in range(at(a), at(b) if b else D.n - 252) if near[i]):
                cash, due, had, lo, t = eq, 0.0, None, eq, 1e9
                for i in range(s, min(s + 253, D.n)):
                    cash, due = cash + due, 0.0
                    due, had = (had, None) if had is not None else (due, None)
                    if reb[i]:
                        cash = cash * (1 + reb[i]) - (.70 if not reb[i - 1] else 0) - (.35 if i + 1 < D.n and not reb[i + 1] else 0)
                    lo = min(lo, cash + due)
                    if cash + due >= goal:
                        t = i - s
                        break
                    if sig[i] and not busy[i]:
                        cost, pay = book.buy(i, cash + due, cash)
                        cash, had = cash - cost, pay if cost else None
                T, low = T + [t], low + [lo < .8 * eq]
            q = lambda m: f"{np.mean(np.array(T) <= m * MONTH):.0%}"     # noqa: E731
            print(f"{nm} · {era} ({len(T)} بداية): شهر {q(1)} · شهرين {q(2)} · ستّة {q(6)} · سنة {q(12)} · الوسيط {np.median(T) / MONTH:.1f} شهر · هبطت دون {.8 * eq:.0f}$ {np.mean(low):.0%}")
    A.RISK, A.RISK_ONE, A.CALLS, A.HOT_SHARE, A.SOLO_SHARE = keep


def night(W, eq=866.70, goal=1000.0):
    """‏D1132: ليلةٌ واحدةٌ من أقوى الليالي بحجم ‏regain: كم نجحت، وأين تقف المحفظةُ بعدها رابحةً وخاسرة — وبعقودٍ أغلى."""
    D, _, _ = W
    H, yr = D.sig & D.hot & ~np.isnan(D.x1), np.array([int(x[:4]) for x in D.d])
    for nm, c in R.CURVE.items():
        book = R.Book(D, W[1], [], c, R.AR.choose)
        for a, b in ((1990, 2012), (2013, 2021), (2022, 2026)):
            I, X = [i for i in np.where(H)[0] if a <= yr[i] <= b], []
            for i in I:
                cost = pay = n = 0.0
                for g in R.AR.regain(R.LEVEL, D.v1[i], goal - eq, eq, eq):
                    x, w = book._leg(i, g["right"], g["k"])
                    if x <= g["cap"]:
                        cost, pay, n = cost + 100 * g["qty"] * x, pay + 100 * g["qty"] * w, n + g["qty"]
                if n:
                    X.append((n, cost, eq + pay - cost))
            X = np.array(X)
            up = X[:, 2] > eq
            print(f"{nm} · {a}–{b}: {len(I)} ليلة، اشترى في {len(X)} · نجح {up.mean():.1%} · {X[:, 0].mean():.1f} عقود بـ{X[:, 1].mean():.0f}$ · إن ربح {np.median(X[up, 2]):,.0f}$ وبلغ {goal:,.0f}$ في {(X[up, 2] >= goal).mean():.0%} · "
                  f"إن خسر {np.median(X[~up, 2]) if (~up).any() else np.nan:,.0f}$ · المتوسّط {X[:, 2].mean() - eq:+.0f}$")


def main():
    W = R.with_rebound()
    if sys.argv[1:2] == ["night"]:
        return night(W, *map(float, sys.argv[2:4]))
    if sys.argv[1:2] == ["back"]:
        return back(W, *map(float, sys.argv[2:4]))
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

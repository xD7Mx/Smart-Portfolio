#!/usr/bin/env python3
"""‏H307 (‏D1236) — إدارةُ المخاطر في المضاربة اليومية: أيُّ وقفٍ ومتحرّكٍ وهدف، وكم من الرصيد في الصفقة.

المالك 2026-12-30 وكشفُه: «هذه كانت أهدافي وفوقها كانت هناك حاسبة لحجم الصفقة وهي فن إدارة المخاطر… هل نستفيد منها»، ثمّ «اجعلها تلقائية وبنفس الوقت الوقف المتحرك من ضمنها».
الصفقاتُ أيّامُ الجهة العاملة نفسُها (‏side_tools)، والعقدُ عقدُ الجلسة القادمة عند السعر بتقلّبه المسجَّل يومَه وليلتَه السابقة (‏side_day.real)، وشمعةُ الخروج تُقرأ
بأعلاها وأدناها، والوقفُ إن قُفز فوقه فبسعر الافتتاح. ثمّ يُسحب من نتائجها 150 صفقةً (نحو سنة) عشرين ألف مرّةٍ لكلّ حجم.

    BARS=<مجلّد الشموع> python scripts/research/saqr_paths/day_risk.py

التقلّبُ المسجَّل: Philipp D. Dubach, «Historic Options Dataset: SPY, IWM, QQQ 2008–2025» (MIT) · الشموع: IBKR.
"""
import math

import numpy as np
from side_day import BETA, LEFT2, bs, real
from side_day import F as FF
from side_tools import CNT, DAY, FUND, RULE, SHARE, SLOT, YR, N, firm, fund

STEPS = (.30, .10, 0.), (.50, .25, 0.), (1., .50, .60)                 # درجاتُ ما قبل ‏D1236
EXITS = {"كشفُه: وقف 25 وهدف 50": {"stop": .25, "goal": .5, "flip": None}, "الدرجات": {"steps": STEPS}, "الدرجات ووقف 25": {"steps": STEPS, "stop": .25}, "الدرجات ووقف 35": {"steps": STEPS, "stop": .35},
         "الدرجات ووقف 50": {"steps": STEPS, "stop": .5}, **{f"وقف 50 ومتحرّك {x}": {"stop": .5, "trail": x / 100} for x in (10, 15, 20, 25, 30, 40)}, "وقف 50 وحدَه": {"stop": .5}, "انقلابُ الجهة وحدَه": {},
         **{f"متحرّك 15 و{q}٪ من الربح من {x}٪": {"stop": .5, "trail": .15, "steps": ((x / 100, .03, q / 100),)} for x in (20, 30) for q in (50, 60, 70, 80)}, "متحرّك 15 وهدف 20": {"stop": .5, "trail": .15, "goal": .2}}      # ‏D1242


def steady(b, k=3):
    return lambda h: np.where(np.abs(sum(b(h - j) for j in range(k))) == k, b(h), 0)


def signals():
    """[(اليوم، الشمعة، الجهة)] — أوّلُ جهةٍ ثابتةٍ في اليوم، وتأكيدُ الشركات متى توفّرت شموعُها."""
    fast, mix, has, out, done = steady(fund(10)), steady(RULE["الصندوقان 10 + الشركات 60%"]), ~np.isnan(firm(SHARE, 24)), [], np.zeros(N, bool)
    for h in (h for h in SLOT if h >= 14):
        a, b = fast(h), mix(h)
        for i in np.flatnonzero(~done):
            w = (b if has[i] else a)[i]
            if w and i > 60:
                done[i] = True
                out.append((i, h, int(w)))
    return sorted(out)


def path(s, i, h, g):
    """ثمنُ العقد عند الشراء، ونصفُ فارقه، وشموعُه حتى الإغلاق."""
    z = real(s, i)
    if z is None:
        return None
    sa, sb, w = z
    a, pc = FF[s][i], FF[s][i - 1, 77, 3]
    rc = math.log(a[77, 3] / pc)

    def vol(j, x):
        r = np.log(x / pc)
        return np.sqrt((sa * np.exp(BETA[s] * r) * LEFT2[j]) ** 2 + (sb * np.exp(BETA[s] * (r - rc))) ** 2)
    k = float(a[h - 1, 3])
    j, (hi, lo) = np.arange(h, 77), (1, 2) if g > 0 else (2, 1)
    O, H, L, C = (bs(a[j, x], k, vol(j, a[j, 3]), g) for x in (0, hi, lo, 3))
    return float(bs(k, k, float(vol(h - 1, k)), g)), w, O, H, L, C, j


def play(P, g, i, stop=None, trail=None, goal=None, steps=(), flip=-3):
    p, w, O, H, L, C, j = P
    e, peak, lock = p * (1 + w), 0., None
    for n in range(len(j)):
        first = O[n] * (1 - w) / e - 1
        if j[n] >= 76 or (flip is not None and n and g * FUND[i, j[n] - 1] <= flip):
            return first
        low, top = L[n] * (1 - w) / e, H[n] * (1 - w) / e
        for at in (lock, stop and 1 - stop):
            if at and low <= at:
                return min(at - 1, first)
        if goal and top >= 1 + goal:
            return max(goal, first) if n else goal
        peak = max(peak, top)
        if trail and peak * (1 - trail) >= 1.03:
            lock = max(lock or 0, peak * (1 - trail))
        for at, keep, part in steps:
            if peak - 1 >= at - 1e-9:
                lock = max(lock or 0, 1 + max(keep, part * (peak - 1)))
    return C[-1] * (1 - w) / e - 1


def year(v, f, n=150, m=20000, seed=7):
    """(وسيطُ الرصيد بعد سنة، احتمالُ خسارة نصفه) إن وُضع ‏f من الرصيد في كلّ صفقة."""
    c = np.cumprod(np.maximum(1 + f * np.random.default_rng(seed).choice(v, (m, n)), 1e-6), 1)
    return np.median(c[:, -1]), (c.min(1) < .5).mean()


if __name__ == "__main__":
    sig = signals()
    print(DAY[0], DAY[-1], N, "جلسة ·", len(sig), "يومَ جهة")
    for s in ("SPY", "QQQ"):
        P = [(i, g, x) for i, h, g in sig if (x := path(s, i, h, g))]
        y = np.array([YR[i] for i, *_ in P])
        print("══", s, len(P), "صفقة")
        for name, k in EXITS.items():
            v = np.array([play(x, g, i, **k) for i, g, x in P])
            t = lambda m: f"{100 * (v[m] > 0).mean():.0f}٪ {100 * v[m].mean():+.1f}٪"                 # noqa: E731
            sizes = " · ".join(f"{int(100 * f)}٪: ×{a:.2f} و{100 * b:.0f}٪" for f in (.85, .5, .3, .2, .1) for a, b in [year(v[y >= 2022], f)]) if s == "SPY" else ""
            print(f"{name:24s} {t(y > 0)} ‖ 17–21 {t(y <= 2021)} ‖ 22–23 {t((y >= 2022) & (y <= 2023))} ‖ 24–26 {t(y >= 2024)} ‖ أسوأ عُشر {100 * np.quantile(v, .1):.0f}٪ ‖ {sizes}")

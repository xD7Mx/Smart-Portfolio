"""الأفكارُ على حساب المحاكاة (‏H306): كلُّ فكرةٍ دالّةٌ ترى ما أُغلق من شموعٍ وحدَه، وتشتري من مكتب الوسيط (‏sim.Desk).

    TAPE=<مجلّدُ الأسعار> python scripts/research/saqr_paths/sim_ideas.py [أقدمُ جلسة 2026-12-14]

- ‏live: المضاربةُ اليوميةُ كما تعمل على الخادم (‏D1232) — جهةُ السوق بدوالّ ‏market_side نفسِها، وعقدُ SPY أو QQQ الأكثرُ تداولاً في الجهة.
- ‏alone: كلُّ رمزٍ بجهته هو (افتتاحُه وإغلاقُ أمسه ومتوسّطُ يومه وآخرُ نصف ساعة)، بلا انتظار السوق كلِّه.
- ‏back: ما يشبه عقودَ المنافس — كولُ سهمٍ نزل عن إغلاق أمسه ثمّ عاد فوق متوسّط يومه، يُمسك حتى ثلاث جلسات.
"""
import datetime as dt
import sys
from pathlib import Path

import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[3] / "backend")]
import sim as S                 # noqa: E402

STEPS = ((.30, .10, 0.), (.50, .25, 0.), (1., .50, .60))                 # درجاتُ حفظ الربح العاملة
END = "15:50"
OUT = {"الدرجات العاملة": (STEPS, None, None, END), "درجات ووقف 40": (STEPS, None, .4, END), "هدف 20": (None, .2, None, END), "هدف 20 ووقف 30": (None, .2, .3, END),
       "هدف 30 ووقف 40": (None, .3, .4, END), "هدف 40": (None, .4, None, END), "هدف 50 ووقف 50": (None, .5, .5, END), "إلى آخر الجلسة": (None, None, None, END)}


def own(c, s):
    """جهةُ الرمز نفسِه وقوّةُ حركته من افتتاحه: ‏(+1 صعود، −1 هبوط، 0 لم تتّفق الأربع)."""
    g, p, y = c.bars(s), c.last(s), c.close(s)
    if g is None or not p or not y or c.k < 16 or np.isnan(g[0, 0]):
        return 0, 0.
    vw = np.nansum(g[:, 1:4].mean(1) * g[:, 4]) / max(np.nansum(g[:, 4]), 1)
    z = [np.sign(p - x) for x in (g[0, 0], y, vw, g[c.k - 16, 3])]
    return (1 if sum(z) == 4 else -1 if sum(z) == -4 else 0), abs(p / g[0, 0] - 1)


def best(c, syms, side, lo, hi, cash, liq=500, far=(-.004, .02)):
    """العقدُ الأكثرُ مالاً في الجهة ممّا يتّسع له النقد."""
    out = []
    for s in syms:
        px = c.last(s)
        if not px:
            continue
        for n, _, k, p, v in c.alive(s, side, lo, hi):
            if p >= .30 and p * 103 + S.FEE <= cash and v >= liq and far[0] <= side * (k / px - 1) <= far[1]:
                out.append((p * v, n, p))
    return max(out)[1:] if out else None


def buy(c, d, n, p, out, flip=None, days=0):
    return d.play(c, n, round((p + S.half(S.NAME.match(n)[1], p)) * 1.03, 2), 1, out, flip, days)


def live(side, out, share=.85):
    """‏side: ‏{جلسة: قراءاتُ sim.side_rows}."""
    def idea(c, d):
        for k in range(30, min(151, c.n - 10)):                        # 10:30 إلى 14:30
            z = side[c.day].get(k)
            if not z or not z[0]:
                continue
            c.k, g = k, 1 if z[0] == "call" else -1
            b = best(c, ("SPY", "QQQ"), g, 1, 8, share * d.cash)
            if b and buy(c, d, *b, out, lambda j: (y := side[c.day].get(j)) is not None and g * y[1] <= -3):
                return
    return idea


def alone(syms, frm, to, out, lo=1, hi=8, liq=500, days=0, turn=1):
    def idea(c, d):
        for k in range(frm, min(to, c.n - 10), 3):
            c.k = k
            for m, s, g in sorted(((own(c, s)[1], s, own(c, s)[0]) for s in syms), reverse=True):
                b = g and best(c, (s,), g * turn, lo, hi, .85 * d.cash, liq)
                if b and buy(c, d, *b, out, None, days):
                    return
    return idea


def back(syms, frm, to, out, lo=2, hi=14, liq=300, days=2, least=.003, most=.04, side=1):
    """سهمٌ نزل عن إغلاق أمسه بين ‏least و‏most ثمّ عاد فوق متوسّط يومه — أكثرُها تداولاً."""
    def idea(c, d):
        for k in range(frm, min(to, c.n - 10), 5):
            c.k, got = k, []
            for s in syms:
                g, p, y = c.bars(s), c.last(s), c.close(s)
                if g is None or not p or not y or not least <= -side * (p / y - 1) <= most:
                    continue
                if side * (p - np.nansum(g[:, 1:4].mean(1) * g[:, 4]) / max(np.nansum(g[:, 4]), 1)) > 0:
                    got.append(s)
            b = best(c, got, side, lo, hi, .85 * d.cash, liq, (0., .08))
            if b and buy(c, d, *b, out, None, days):
                return
    return idea


def show(book, nm, idea, until=None, detail=False):
    """كلُّ جلسةٍ برصيدٍ جديدٍ من أمسِ إلى الوراء، ثمّ الرصيدُ نفسُه متّصلاً."""
    T, A = S.walk(book, idea, until, fresh=True), S.walk(book, idea, until)
    n = len([d for d in book.days[1:] if not until or d >= until])
    print(f"{nm}: {S.say(T, n)} · الرصيد المتّصل 250$ ⇐ {A.cash:.0f}$ في {len(A.done)}")
    for t in T if detail else ():
        print("    ", t["day"], t["name"], t["in"], t["px"], "→", t["left"], t["out"], t["sold"], t["why"], f"{t['net']:+.0f}$", f"قمّتُه {100 * t['peak']:+.0f}٪")
    return T


if __name__ == "__main__":
    import os
    os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://x:x@localhost/x")
    from app.services import market_side as MS
    B = S.Book()
    U = dt.date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else dt.date(2026, 12, 14)
    side = {d: S.side_rows(B, d, MS) if d >= U else {} for d in B.days}
    firms = [s for s in B.of if s not in S.FUNDS]
    for nm, o in OUT.items():
        show(B, "المضاربةُ العاملة · " + nm, live(side, o), U, nm == "الدرجات العاملة")
    for nm, o in OUT.items():
        show(B, "الصندوقُ بجهته من 10:30 · " + nm, alone(("SPY", "QQQ"), 30, 150, o), U)
    for nm, o in OUT.items():
        show(B, "الشركةُ بجهتها من 10:30 · " + nm, alone(firms, 30, 150, o, 1, 11), U)
    for nm in ("هدف 20", "هدف 40", "هدف 50 ووقف 50"):
        show(B, "كولُ سهمٍ ارتدّ دون أمسه، حتى ثلاث جلسات · " + nm, back(firms, 30, 185, OUT[nm]), U, nm == "هدف 40")
        show(B, "بوتُ سهمٍ انكسر فوق أمسه، حتى ثلاث جلسات · " + nm, back(firms, 30, 185, OUT[nm], side=-1), U)

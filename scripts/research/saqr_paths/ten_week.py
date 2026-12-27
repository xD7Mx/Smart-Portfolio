"""‏H246 — كم أسبوعاً يبلغ ‎+10٪ فعلاً؟ كلُّ ما نجح عندنا في رصيدٍ واحد من 250$، ثمّ أثرُ السعر الأرخص، ثمّ أقصى ما تبلغه ليلةُ الإشارة لو تكرّرت.

الليالي بأسعار SPY المسجَّلة (عرضٌ وطلب) وبحجم الخادم وحدّ أمره والمالُ محجوزٌ إلى حسم الغد (‏big_boot.py)، ونمطُ النهار بسعره المحسوب (‏rival_mix.py).
مساراتُ ثلاثة أشهرٍ مخلوطةٌ من مقاطع 9 و21 و63 جلسة. (‏Philipp D. Dubach، Historic Options Dataset، رخصة MIT.)
    BARS=<شموع> ETF=<مصفوفات> python3 ten_week.py
"""
import contextlib
import csv
import datetime as dt
import io
import math
import os
import sys

sys.argv = ["x", "none"]
import numpy as np                              # noqa: E402

import rival_mix as RM                          # noqa: E402

sys.argv = ["x", os.environ["ETF"]]
with contextlib.redirect_stdout(io.StringIO()):
    import big_boot as BB                       # noqa: E402
B, R, SS, N = BB.B, BB.R, BB.SS, np.asarray(BB.N, bool)
Z, SH, n = -.75, .85, R.n
C0, V0 = B.LEG[Z]
EST = {w: np.full(n, np.nan) for w in B.W}
for i in range(n):
    vol = R.G.u[i] * 100 * math.sqrt(252)
    if 4 < vol < 100:
        k = math.floor(B.F * math.exp(Z * B.RG.VOL_K * vol / 100 / math.sqrt(252)) + 1e-9)
        for w in B.W:
            EST[w][i] = B.RP.ask(B.F, k, vol, "C", w)

D, c = R.G.D, np.asarray(R.G.D.c, float)
g = {r["date"]: float(r["gex"]) / float(r["price"]) ** 2 for r in csv.DictReader(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "DIX.csv"), encoding="utf-8"))}
v = np.array([g.get(d, np.nan) for d in D.d])
gam = np.zeros(n, bool)
for i in range(506, n):
    w = v[i - 504:i]
    w = w[np.isfinite(w)]
    gam[i] = len(w) > 400 and np.isfinite(v[i - 1]) and (w < v[i - 1]).mean() >= .9
dn = np.r_[False, c[1:] < c[:-1]]
three = np.array([i > 2 and dn[i] and dn[i - 1] and dn[i - 2] for i in range(n)]) & (c > np.asarray(D.ma, float))

T = RM.table()
E = T["E"]
z = RM.pick(T, E["لونُ CVD"] & E["قبل 12:00"] & ~E["ليلةُ الخطّة خلال أسبوع"])
at = {(dt.date(1970, 1, 1) + dt.timedelta(int(d))).isoformat(): j for j, d in enumerate(R.DD)}
DC, DW = np.full(n, np.nan), np.full(n, np.nan)
for q in z:
    if (j := at.get(str(T["ds"][T["i"][q]]))) is not None:
        DC[j], DW[j] = T["c"][q], T["c"][q] + T["p"][q]


def life(night, day, ix, less=0.):
    """‏less: كم دولاراً أرخصَ يُشترى به العقدان من العرض المسجَّل."""
    cash, held, p, g, bought = B.B0, 0., [B.B0], [], []
    for i in ix:
        worth, got = cash + held, 0.
        b = 0
        if day and np.isfinite(DC[i]) and cash >= DC[i]:
            cash -= DC[i]
            got = DW[i]
            g.append(DW[i] - DC[i])
            b = 1
        new = 0.
        if night[i]:
            for w in B.W:
                ck, vk, e = C0[w][i], V0[w][i], EST[w][i]
                if not np.isfinite(ck + vk + e):
                    continue
                ck -= less
                cap = min(w - .01, round(e + SS.REACH * w, 2))
                q = min(int(SH * worth / (100 * (e + .02 * w) + SS.FEE) + 1e-9), int(cash / (100 * cap + SS.FEE) + 1e-9), 6)
                if not q and w == 1 and cash >= 100 * cap + SS.FEE:
                    q = 1
                if q:
                    if ck <= 100 * cap + 1e-6:
                        cash -= q * (ck + SS.FEE)
                        new = q * vk
                        g.append(q * (vk - ck - SS.FEE))
                        b = 1
                    break
        cash += held + got
        held = new
        p.append(cash + held)
        bought.append(b)
    return p, g, bought


def run(nm, night, day, S, less=0., k=300):
    P, t, H = [], [], []
    for bl in (9, 21, 63):
        rng = np.random.default_rng(11 + bl)
        a = rng.choice(S[:-bl] if bl < len(S) else S[:1], size=(k, 63 // bl))
        for ix in (a[:, :, None] + np.arange(bl)).reshape(k, -1)[:, :63]:
            p, g, b = life(night, day, ix, less)
            P.append(p)
            H.append(b)
            t += g
    P, t, H = np.array(P), np.array(t), np.array(H)
    wk = P[:, 5::5] / P[:, :-5:5][:, :P[:, 5::5].shape[1]] - 1
    m = P[:, -1]
    print(f"  {nm}: الأسبوع {100 * ((np.median(m) / B.B0) ** (5 / 63) - 1):+.1f}٪ · نجح {100 * (t > 0).mean():.0f}٪ · صفقاتٌ {len(t) / len(P) / 12.6:.2f} أسبوعيّاً · أسابيعُ ‎+10٪ فأكثر {100 * (wk >= .0999).mean():.0f}٪ "
          f"وخضراءُ {100 * (wk > .001).mean():.0f}٪ وحمراءُ {100 * (wk < -.001).mean():.0f}٪ وبلا صفقة {100 * (np.abs(wk) <= .001).mean():.0f}٪ · ثلاثةُ أشهر {np.median(m):.0f}$ (العُشرُ الأدنى {np.quantile(m, .1):.0f}$) · دون نصفه {100 * (P.min(1) < .5 * B.B0).mean():.0f}٪", flush=True)


if __name__ == "__main__":
    last = min(np.where(np.isfinite(BB.L.sg))[0][-1] - 2, n - 2)
    for lab, lo, hi in (("10/2017 ⇐ 10/2022", 17450, R.CUT), ("11/2022 ⇐ 12/2025", R.CUT, 99999)):
        S = np.where((R.DD >= lo) & (R.DD < hi) & (np.arange(n) < last))[0]
        print(f"══ {lab}: ليالي الإشارة {N[S].sum()} · الجاما وحدَها {(gam & ~N)[S].sum()} · ثلاثةُ إغلاقاتٍ هابطة {(three & ~N)[S].sum()} · نمطُ النهار {np.isfinite(DC[S]).sum()} · سنوات {len(S) / 252:.1f}")
        run("ليلةُ الإشارة وحدَها", N, False, S)
        run("ومعها نمطُ النهار (المعمولُ به)", N, True, S)
        run("ومعهما ليالي الجاما", N | gam, True, S)
        run("ومعهما ليالي الهبوط الثلاثيّ", N | three, True, S)
        run("كلُّها", N | gam | three, True, S)
        for d in (1, 2, 4, 6):
            run(f"المعمولُ به والعقدان أرخصُ {d}$", N, True, S, d)
        run("كلُّها وأرخصُ 2$", N | gam | three, True, S, 2)
        # أقصى ما تبلغه ليلةُ الإشارة لو كان كلُّ يومٍ ليلةَ إشارة
        J = S[N[S]]
        rng, P = np.random.default_rng(5), []
        for _ in range(900):
            P.append(life(N, False, rng.choice(J, 63))[0])
        P = np.array(P)
        wk = P[:, 5::5] / P[:, :-5:5][:, :P[:, 5::5].shape[1]] - 1
        print(f"  لو كان كلُّ يومٍ ليلةَ إشارة: الأسبوع {100 * ((np.median(P[:, -1]) / B.B0) ** (5 / 63) - 1):+.1f}٪ · أسابيعُ ‎+10٪ فأكثر {100 * (wk >= .0999).mean():.0f}٪ · ثلاثةُ أشهر {np.median(P[:, -1]):.0f}$ · دون نصفه {100 * (P.min(1) < .5 * B.B0).mean():.0f}٪")

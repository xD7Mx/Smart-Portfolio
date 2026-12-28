"""‏H257 — مؤشّرُ الخوف في يوم الإشارة يحدّد مبلغَ خطّة عقد الغد: ليلةٌ صعد فيها ‏VIX عن إغلاق أمس بنصفه (المالك 2026-12-28).

بحجم الخطّة وحدّ أمرها نفسِهما (‏binary_night.py) على عروض SPY المسجَّلة، وثلاثةُ أشهرٍ مخلوطة (كتلُ 9 و21 و63 جلسة) من 250$ في عهدين.

    python3 fear_size.py <e.db> <مجلّد السلاسل>
"""
import datetime as dt
import json
import math
import sys

import numpy as np

sys.argv = [sys.argv[0], *sys.argv[1:3], "250"]
import binary_night as X                                    # noqa: E402
from app.services import broker_buy as BU                   # noqa: E402
from app.services.broker_big import share                   # noqa: E402

R, B, N = X.R, X.B, X.N
last = np.where(np.isfinite(X.L.sg))[0][-1] - 2
_r = json.load(open("data/daily/VIX.json"))["chart"]["result"][0]
_v = {dt.date.fromtimestamp(t).toordinal() - 719163: c for t, c in zip(_r["timestamp"], _r["indicators"]["quote"][0]["close"]) if c}
v = np.array([_v.get(int(d), np.nan) for d in R.DD])
UP = np.r_[False, v[1:] > v[:-1]]


def run(ix, up, down, fee, over=.015):
    """ثلاثةُ أشهر: (الرصيدُ ليلةً ليلة، ربحُ كلّ صفقة) بنصيب الليلة من مبلغها."""
    cash, back, p, g = B.B0, 0., [B.B0], []
    for i in ix:
        free, cash = cash, cash + back
        back, worth, e, m = 0., cash, X.EST[i], up if UP[i] else down
        if N[i] and m and np.isfinite(e + X.PR[-1.][i]):
            cap = min(X.TOP, round(e + X.ROOM, 2))
            q = 0 if cap < e else min(int(m * share(worth) * worth / (100 * e + fee) + 1e-9), int(free / (100 * cap + fee) + 1e-9), 6)
            if not q and cap >= e and free >= 100 * cap + fee:
                q = 1
            c = min(.99, math.ceil(100 * (X.PR[-1.][i] + over) - 1e-6) / 100)
            if q and c <= cap + 1e-9:
                cash -= q * (100 * c + fee)
                back = 100. * q * X.WIN[-1.][i]
                g.append(back - q * (100 * c + fee))
        p.append(cash + back)
    return p, g


if __name__ == "__main__":
    print("ليالي الإشارة", int(N.sum()), "· صعد فيها الخوف", int((N & UP).sum()))
    for lab, lo, hi in (("2016–10/2022", 16800, R.CUT), ("11/2022–12/2025", R.CUT, 99999)):
        S, IX = np.where((R.DD >= lo) & (R.DD < hi) & (np.arange(R.n) < last))[0], []
        for bl in (9, 21, 63):
            a = np.random.default_rng(7 + bl).choice(S[:-bl], size=(150, 63 // bl))
            IX.append((a[:, :, None] + np.arange(bl)).reshape(150, 63))
        for fee in (2.29, .25):
            for nm, up in (("بلا قاعدة", 1), ("نصفٌ حين يصعد", BU.HALF), ("تُترك حين يصعد", 0)):
                A = [run(i, up, 1, fee) for i in np.concatenate(IX)]
                P, t = np.array([a[0] for a in A]), np.array([x for a in A for x in a[1]])
                print(f"{lab} · {fee}$ · {nm}: الأسبوع {100 * ((np.median(P[:, 63]) / B.B0) ** (5 / 63) - 1):+.1f}٪ · نجح {100 * (t > 0).mean():.0f}٪ · العُشرُ الأدنى {np.quantile(P[:, 63], .1):.0f}$ · دون النصف {100 * (P.min(1) < 125).mean():.0f}٪", flush=True)

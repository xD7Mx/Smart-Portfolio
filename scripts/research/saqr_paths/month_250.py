"""كم صفقةً في الشهر وكم ربحها؟ (المالك 2026-12-29: «كم يقدر عدد الصفقات الذي سيكون فالشهر بعد هذه الخطط وكم الايراد المتوقع للمحفظة»)

رصيدٌ واحدٌ من 250$ وعقدٌ واحدٌ في كلّ صفقة، يوماً بيوم: عقدُ الغد ليلةَ الإشارة وليلةَ تراجع السوق الصاعد (‏H253 · ‏H288) وكولُ الشركة بعد التراجع (‏H281).
كلُّ شهرٍ يبدأ من 250$، ومالُ البيع لا يُنفق في يومه، و2.29$ لكلّ أمر. ثمنُ عقد الغد من عروض SPY المسجَّلة حتى 2025 (‏Philipp D. Dubach، رخصة MIT) وفوق وسطها سنتٌ
ونصف، وفي 2026 محسوبٌ بمعادلة الخادم (المقيسُ منها 88.7$ مقابل 87.8$ محسوبة). وعقدُ الشركة كما في ‏company_flow/pullback_company.py (‏DoltHub، ‏CC BY-SA 4.0).

    BARS=<مجلّد الشموع> DOLT=<مجلّد q.db وevents.json> PYTHONPATH=<duckdb>:. python month_250.py <e.db> <مجلّد المصفوفات>
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "company_flow"))
sys.argv = ["x", *sys.argv[1:3], "none"]
import numpy as np                              # noqa: E402
import pandas as pd                             # noqa: E402

import pullback_company as PC                   # noqa: E402
import steady_nights as S                       # noqa: E402
from app.services import saqr_range as RG       # noqa: E402
from app.services import saqr_replay as RP      # noqa: E402

BN, FEE, DD = S.BN, S.FEE, np.asarray(S.DD, int)
MON = np.array([str(d)[:7] for d in S.D.d])
P = S.guess(-1.0), *S.one(-1.0)
WEAK = (pd.Series(PC.nights()).reindex(DD).to_numpy() < 30) & ~S.SIG & ~S.FAR                            # ‏D1219
DAY = lambda x: (pd.Timestamp(str(x)[:10]) - pd.Timestamp("1970-01-01")).days                            # noqa: E731


def later():
    """2026 بلا عروضٍ مسجَّلة: الثمنُ المحسوبُ ومعه ما زاده المقيسُ عليه منذ نوفمبر 2022."""
    nxt, (e, c, _) = np.r_[np.diff(np.log(S.C)), np.nan] / S.G.u, P
    ok = (S.SIG | WEAK) & np.isfinite(e + c) & (DD >= S.CUT)
    add = c[ok].mean() - 100 * e[ok].mean()
    for i in np.where((DD >= 20454) & np.isfinite(nxt) & ~S.FAR)[0]:
        vol = S.G.u[i] * 100 * math.sqrt(252)
        if 4 < vol < 100:
            e[i] = RP.ask(733.0, math.floor(733.0 * math.exp(-RG.VOL_K * vol / 100 / math.sqrt(252)) + 1e-9), vol, "C")
            c[i], BN.WIN[-1.0][i] = 100 * min(.99, math.ceil(100 * e[i] + add - 1e-6) / 100), float(nxt[i] >= -1)


def firms():
    """لكلّ وضعٍ: يومُ الشراء ⇐ (ثمنُ العقد يومَها، ما يعود من بيعه قبل عمولته، عددُ الجلسات)."""
    px, T = PC.table(PC.nights())
    ev = {s: [DAY(x if isinstance(x, str) else x[0]) for x in v or []] for s, v in json.load(open(PC.DOLT + "/events.json")).items()}
    U = PC.priced(T[T.dr <= 110])
    U["cheap"], U["dr"] = U.iv / U.sd, U.groupby("dd").dv.rank(ascending=False)
    out = {}
    for m in PC.MODES:
        z = PC.pick(PC.book(U[U.dr <= 40], px, ev, m, PC.CAP, 1.0), (("m6", False), ("cheap", True), ("corr", False)))
        k = z.S / [px[s].close.iloc[-1] for s in z.s]
        out[m] = {int(d): (a * f, (p + a + 2 * FEE) * f, int(j)) for d, a, p, j, f in zip(z.dd, z.a, z.p, z.j, k)}
    return out


def life(F, i0, n):
    """[(اليوم، النوع، الربح)] من 250$ على ‏n جلسة."""
    cash, due, pos, G = 250., 0., None, []
    for i in range(i0, min(i0 + n, len(DD))):
        free, back, due = cash, due, 0.
        if pos and i >= pos[0]:
            back += pos[1]
            G.append((i, "firm", pos[1] - pos[2]))
            pos = None
            sold = True
        else:
            sold = False
        f = F.get(int(DD[i])) if not pos and not sold else None
        if f and free >= f[0] + FEE:
            pos = i + f[2], f[1] - (FEE if f[1] > 2 else 0), f[0] + FEE
            free, cash = free - pos[2], cash - pos[2]
        e, c = P[0][i], P[1][i]
        if (S.SIG[i] or WEAK[i]) and np.isfinite(e + c):
            cap = min(BN.TOP, round(e + BN.ROOM, 2))
            if cap >= e and free >= 100 * cap + FEE and c <= 100 * cap + 1e-6:
                cash, due = cash - c - FEE, 100. * BN.WIN[-1.0][i]
                G.append((i, "sig" if S.SIG[i] else "dip", due - c - FEE))
        cash += back
    return G


def months(F, a, b):
    R = []
    for m in sorted({x for x in MON if a <= x <= b}):
        ix = np.where(MON == m)[0]
        G = [x for x in life(F, ix[0], len(ix) + 4) if x[0] <= ix[-1] + (3 if x[1] == "firm" else 0)]
        R.append((m, len(G), sum(x[2] for x in G), sum(x[2] > 0 for x in G), sum(x[1] == "firm" for x in G)))
    return pd.DataFrame(R, columns=["m", "n", "p", "w", "f"])


if __name__ == "__main__":
    later()
    for mode, F in {**firms(), "عقدُ الغد وحدَه": {}}.items():
        for a, b in (("2020-02", "2022-10"), ("2022-11", "2025-12"), ("2026-01", "2026-12"), ("2020-02", "2026-12")):
            r = months(F, a, b)
            print(f"{mode} {a}→{b}: {len(r)} شهراً · صفقاتُ الشهر {r.n.mean():.1f} (شركات {r.f.mean():.1f}) نجح {100 * r.w.sum() / r.n.sum():.0f}٪ · ربحُ الشهر {r.p.mean():+.0f}$ وسيطُه {r.p.median():+.0f}$ · "
                  f"رابحة {(r.p > 0).sum()} خاسرة {(r.p < 0).sum()} · أسوأُ شهرٍ {r.p.min():+.0f}$ وأفضلُه {r.p.max():+.0f}$", flush=True)

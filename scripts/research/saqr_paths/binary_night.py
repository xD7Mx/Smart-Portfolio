"""‏H253 — ليلةُ الإشارة بشراء «عقد الغد» اليوميّ على S&P 500 (‏XSPBW: يدفع 100$ إن أغلق المؤشّرُ غداً عند حدّه فأعلى) بدل عقدَي الشراء والبيع.

    PYTHONPATH=<duckdb>:. python binary_night.py <e.db> <مجلّد المصفوفات> [المبلغ 250]

الحسابُ الأساسيُّ يرفض بيعَ عقد؛ وهذا يُشترى وحده. وثمنُه من عروض SPY المسجَّلة عند الإغلاق (‏Philipp D. Dubach، رخصة MIT): احتمالُ الإغلاق
دون الحدّ = فرقُ وسطَي بوتين حوله نقطةً من كلّ جهة. وعُوير على عرضَي 2026-12-28 معاً: 730 · 733 · 735 · 738 محسوبةٌ 0.908 · 0.838 · 0.763 · 0.595
ووسطُ المعروض 0.910 · 0.835 · 0.760 · 0.595. ويُدفع فوق الوسط سنتٌ ونصف (نصفُ الفارق المعروض وزيادة)، والأشدُّ ثلاثةُ سنتات.
"""
import sys

DB, OUT = sys.argv[1], sys.argv[2]
sys.argv = ["x", OUT] + sys.argv[3:]
import math  # noqa: E402

import duckdb  # noqa: E402
import numpy as np  # noqa: E402

import big_rule as B  # noqa: E402

L, R, SS, N, RG = B.L, B.R, B.SS, B.L.night, B.RG
Z = (-.25, -.5, -.75, -1.0)
F = 733.0


def table():
    con = duckdb.connect(DB, read_only=True)
    px = dict(con.execute("select dd, c from p where s='SPY'").fetchall())
    nx = {int(a): int(b) for a, b in zip(R.DD, R.DD[1:])}
    days = [int(R.DD[i]) for i in np.where(N)[0]]
    P = {}
    q = "select dd, ee, k, (b + a) / 2 from e where s='SPY' and not c and a > 0 and b >= 0 and a >= b and dd in (select unnest(?))"
    for d, e, k, m in con.execute(q, [days]).fetchall():
        if nx.get(d) == e:
            P.setdefault(d, {})[float(k)] = m
    pr, win = {z: np.full(R.n, np.nan) for z in Z}, {z: np.full(R.n, np.nan) for z in Z}
    for i in np.where(N)[0]:
        d, vol = int(R.DD[i]), R.G.u[i] * 100 * math.sqrt(252)
        if d not in P or d not in px or nx[d] not in px or not 4 < vol < 100:
            continue
        ks = np.array(sorted(P[d]))
        pm, f = np.array([P[d][k] for k in ks]), px[d] / F
        for z in Z:
            K = math.floor(F * math.exp(z * RG.VOL_K * vol / 100 / math.sqrt(252)) + 1e-9)
            lo, hi = (K - 1) * f, (K + 1) * f
            if lo < ks[0] or hi > ks[-1]:
                continue
            a, b = np.interp([lo, hi], ks, pm)
            pr[z][i], win[z][i] = 1 - (b - a) / (2 * f), px[nx[d]] >= K * f - 1e-9
    return pr, win


PR, WIN = table()


EST = np.full(R.n, np.nan)
for _i in np.where(N)[0]:
    _v = R.G.u[_i] * 100 * math.sqrt(252)
    if 4 < _v < 100:
        EST[_i] = B.RP.ask(F, math.floor(F * math.exp(-RG.VOL_K * _v / 100 / math.sqrt(252)) + 1e-9), _v, "C")
ROOM, TOP, FEE1 = .04, .96, 2.29


def served(ix, over=.015, fee=FEE1):
    """كما تعمل في الخادم (‏broker_buy): حدٌّ على حركةٍ كاملةٍ تحت السعر، وحدُّ الأمر ‎4 سنتاتٍ فوق المحسوب، وحصّةٌ تقلّ بنموّ الرصيد."""
    from app.services.broker_big import share
    cash, back, p, g, miss = B.B0, 0., [B.B0], [], 0
    for i in ix:
        free, cash = cash, cash + back
        back, worth = 0., cash
        e = EST[i]
        if N[i] and np.isfinite(e + PR[-1.0][i]):
            cap = min(TOP, round(e + ROOM, 2))
            q = 0 if cap < e else min(int(share(worth) * worth / (100 * e + fee) + 1e-9), int(free / (100 * cap + fee) + 1e-9), 6)
            if not q and cap >= e and free >= 100 * cap + fee:
                q = 1
            c = min(.99, math.ceil(100 * (PR[-1.0][i] + over) - 1e-6) / 100)
            if q and c <= cap + 1e-9:
                cash -= q * (100 * c + fee)
                back = 100. * q * WIN[-1.0][i]
                g.append(back - q * (100 * c + fee))
            miss += bool(q) and c > cap + 1e-9
        p.append(cash + back)
    return p, g, miss


def life(pick, f, ix, over, flat):
    """‏pick: حدٌّ ثابت، أو "goal" ⇒ أبعدُ حدٍّ يكفي ربحُه لِما بقي من ‎+10٪ في الأسبوع."""
    cash, back, p, g, base = B.B0, 0., [B.B0], [], B.B0
    for t, i in enumerate(ix):
        free, cash = cash, cash + back
        back, worth = 0., cash
        if t % 5 == 0:
            base = worth
        if N[i]:
            for z in ((pick,) if pick != "goal" else (-1.0, -.75, -.5)):
                if not np.isfinite(PR[z][i]):
                    continue
                c = 100 * min(.99, math.ceil(100 * (PR[z][i] + over) - 1e-6) / 100)
                fee = lambda q: SS.FEE if flat else SS.FEE * q                                        # noqa: E731
                q = min(int((min(f * worth, free) - (SS.FEE if flat else 0)) / (c + (0 if flat else SS.FEE)) + 1e-9), 6)
                if not q and free >= c + SS.FEE:
                    q = 1
                if not q:
                    continue
                if pick == "goal":
                    need = 1.1 * base - worth
                    if need <= 0:
                        break
                    if q * (100 - c) - fee(q) < need and z != -.5:
                        continue
                cash -= q * c + fee(q)
                back = 100. * q * WIN[z][i]
                g.append(back - q * c - fee(q))
                break
        p.append(cash + back)
    return p, g


def main(paths=700, seed=11):
    last = np.where(np.isfinite(L.sg))[0][-1] - 2
    grow = lambda e: 100 * ((np.median(e) / B.B0) ** (5 / 63) - 1)                                     # noqa: E731
    for lab, lo, hi in (("2010 ⇐ 2015", 0, 16800), ("2016 ⇐ 10/2022", 16800, R.CUT), ("11/2022 ⇐ 12/2025", R.CUT, 99999)):
        m = (R.DD >= lo) & (R.DD < hi)
        for z in Z:
            o = m & np.isfinite(PR[z])
            for ov in (.015, .03):
                c = 100 * np.minimum(.99, np.ceil(100 * (PR[z][o] + ov) - 1e-6) / 100)
                g = 100 * WIN[z][o] - c - SS.FEE
                if o.sum() > 20:
                    print(f"{lab} · حدّ {z} · فوق الوسط {100 * ov:.1f} سنت: {o.sum()} ليلة · ثمنُه {np.median(c):.0f}$ · نجح {100 * WIN[z][o].mean():.0f}٪ · {g.mean():+.1f}$ (‏t {g.mean() / g.std() * len(g) ** .5:+.1f}) · {100 * g.mean() / c.mean():+.1f}٪")
    for lab, lo, hi in (("2016 ⇐ 10/2022", 16800, R.CUT), ("11/2022 ⇐ 12/2025", R.CUT, 99999)):
        S = np.where((R.DD >= lo) & (R.DD < hi) & (np.arange(R.n) < last))[0]
        IX = []
        for bl in (9, 21, 63):
            a = np.random.default_rng(seed + bl).choice(S[:-bl], size=(paths, 63 // bl))
            IX.append((a[:, :, None] + np.arange(bl)).reshape(paths, 63))
        IX = np.concatenate(IX)

        def line(nm, A):
            P, t = np.array([a[0] for a in A]), np.array([x for a in A for x in a[1]])
            wk = P[:, 5::5] / P[:, :-5:5][:, :P[:, 5::5].shape[1]] - 1
            act = np.abs(wk) > 1e-9
            print(f"{lab} · {nm}: الأسبوع {grow(P[:, 63]):+.1f}٪ · نجح {100 * (t > 0).mean():.0f}٪ · ثلاثةُ أشهر {np.median(P[:, 63]):.0f}$ · أسابيعُ الشراء: رابحٌ {100 * (wk[act] > 0).mean():.0f}٪ وبلغ ‎+10٪ في {100 * (wk[act] >= .0999).mean():.0f}٪ · دون نصفه {100 * (P.min(1) < .5 * B.B0).mean():.0f}٪", flush=True)
        o = m = (R.DD >= lo) & (R.DD < hi) & np.isfinite(PR[-1.0] + EST)
        gap = 100 * (np.ceil(100 * (PR[-1.0][o] + .015) - 1e-6) / 100 - EST[o])
        print(f"{lab} · العرضُ ناقص المحسوب بالسنت: وسيط {np.median(gap):+.1f} · 90٪ دون {np.quantile(gap, .9):+.1f} · وفي حدّ الأمر {100 * np.mean(gap <= 100 * ROOM + 1e-6):.0f}٪ · وما نُفّذ منها نجح {100 * WIN[-1.0][o][gap <= 100 * ROOM + 1e-6].mean():.0f}٪")
        for nm, kw in (("كما في الخادم", {}), ("كما في الخادم · أسوأُ ثمناً", {"over": .03})):
            line(nm, [served(i, **kw) for i in IX])
        line("العقدان الآن (‎−0.75 و85٪)", [B2.life(-.75, .85, i) for i in IX])
        for pick, f in ((-.5, .85), (-.75, .85), (-1.0, .85), (-1.0, .5), ("goal", .85)):
            for ov, flat in ((.015, False), (.015, True), (.03, False)):
                if (ov, flat) != (.015, False) and (pick, f) not in ((-.75, .85), ("goal", .85)):
                    continue
                line(f"عقدُ الغد {'بهدف الأسبوع' if pick == 'goal' else pick} و{100 * f:.0f}٪{' · عمولةٌ للأمر كلِّه' if flat else ''}{' · أسوأُ ثمناً' if ov > .02 else ''}", [life(pick, f, i, ov, flat) for i in IX])


if __name__ == "__main__":
    import big_boot as B2
    main()

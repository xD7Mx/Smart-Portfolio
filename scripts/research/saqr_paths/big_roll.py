"""‏H211 — ليلتا إشارةٍ متتابعتان: يُباع عقدا أمسِ قبل إغلاق يومهما الأخير فيُشترى بثمنهما في الليلة نفسِها، بدل أن يفوتا لأنّ المال محجوز.

    PYTHONPATH=<duckdb> python big_roll.py <مجلّد المصفوفات> <e.db> [المبلغ 250]

‏H199 (‏big_rule.py) يحبس مالَ الليلة إلى ما بعد إغلاق الغد، ونصفُ ليالي الإشارة تقريباً يلي ليلةَ إشارةٍ مباشرةً. هنا البيعُ بطلب SPY الحقيقيّ في لقطة إغلاق يوم الانتهاء
(المصدر: ‏Philipp D. Dubach، Historic Options Dataset، رخصة MIT، عبر github.com/anahatsingh-ui/options-dataset-hist)، وعمولةُ أمرٍ ثانية، وحسمٌ يُجرَّب على ثمن البيع لأنّ سوق XSP أوسعُ من SPY."""
import math
import sys

OUT, DB, B0 = sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 250.0
sys.argv = ["x", OUT]
import duckdb  # noqa: E402
import numpy as np  # noqa: E402

import big_rule as B  # noqa: E402
import real_ladder as L  # noqa: E402
import real_shapes as R  # noqa: E402

SS, DD, n = B.SS, R.DD, R.n
ZS = (-.5, -.75, -1.0)


def sells():
    """ما يُقبض ببيع عقدَي الليلة ‏i في لقطة إغلاق الغد، بمقياس الكلفة نفسِه."""
    con = duckdb.connect(DB, read_only=True)
    con.execute("set threads=2")
    px = dict(con.execute("select dd, c from p where s = 'SPY'").fetchall())
    con.execute("create or replace temp table nx(d int, x int)")
    con.executemany("insert into nx values (?, ?)", [(int(a), int(b)) for i, (a, b) in enumerate(zip(DD, DD[1:])) if L.night[i]])
    q = {0: {}, 1: {}}
    for w, sql in ((0, "dd = d and ee = x"), (1, "dd = x and ee = x")):
        for d, k, c, b, a in con.execute(f"select d, k, c, b, a from e join nx on {sql} where s = 'SPY' and a > 0 and b >= 0 and a >= b").fetchall():
            q[w].setdefault(d, ({}, {}))[0 if c else 1][round(float(k), 2)] = (b, a)
    S = {z: {w: np.full(n, np.nan) for w in B.W} for z in ZS}
    for i in np.where(L.night)[0]:
        d = int(DD[i])
        if d not in q[0] or d not in q[1]:
            continue
        (C, P), (C1, P1) = q[0][d], q[1][d]
        K = np.array(sorted(set(C) & set(P)))
        if len(K) < 8:
            continue
        s0, f = px[d], px[d] / 733
        near = lambda x: K[np.argmin(np.abs(K - x))]                                          # noqa: E731
        for z in ZS:
            a = near(s0 * np.exp(z * L.sg[i]))
            for w in B.W:
                b = near(a - w * f)
                if b >= a:
                    continue
                g = []
                if b in C1 and a in C1:
                    g.append(C1[b][0] - C1[a][1])
                if b in P1 and a in P1:
                    g.append(a - b - P1[a][1] + P1[b][0])
                if g:
                    S[z][w][i] = min(max(max(g), 0), a - b) / (a - b) * w * 100
    return S


def life(z, f, s, H, S, cut=0.0, roll=True, f2=None):
    """مسارُ الرصيد من البداية ‏s بحجم الخادم وحدّ أمره؛ ‏roll: يُباع عقدا أمسِ قبل الإغلاق متى جاءت إشارةٌ جديدة. ‏f2: حصّةُ الليلة التي تلي ليلةً."""
    c, v = B.LEG[z]
    cash, held, p, got, miss, sold = B0, None, [B0], [], 0, 0
    for i in range(s, s + H):
        back = held[1] if held else 0.0
        worth, after, was = cash + back, cash + back, held is not None
        free = cash
        if held and roll and L.night[i]:
            j, w, q = i - 1, held[2], held[3]
            x = S[z][w][j]
            if np.isfinite(x) and x * (1 - cut) * q > 3 * SS.FEE:
                g = q * x * (1 - cut) - SS.FEE
                free = worth = after = cash + g                                               # القبضُ الآن، والحسمُ لم يبقَ له شيء
                sold += 1
        cash, held = after, None
        if L.night[i]:
            done, ff = False, f2 if was and f2 is not None else f
            for w in B.W:
                ck, vk, e = c[w][i], v[w][i], B.EST[z][w][i]
                if not np.isfinite(ck + vk + e):
                    continue
                cap = min(w - .01, round(e + SS.REACH * w, 2))
                one = 100 * (e + .02 * w) + SS.FEE
                q = min(int(ff * worth / one + 1e-9), int(free / (100 * cap + SS.FEE) + 1e-9), 6)
                if not q and w == 1 and free >= 100 * cap + SS.FEE:
                    q = 1
                if q:
                    if ck <= 100 * cap + 1e-6:
                        cash -= q * (ck + SS.FEE)
                        held = (i, q * vk, w, q)
                        got.append(q * (vk - ck - SS.FEE))
                    done = True
                    break
            miss += not done
        p.append(cash + (held[1] if held else 0))
    return p, got, miss, sold


if __name__ == "__main__":
    S = sells()
    I = np.where(L.night)[0]
    for z in ZS:
        c, v = B.LEG[z]
        x = np.array([(S[z][3][i], v[3][i]) for i in I if np.isfinite(S[z][3][i] + v[3][i])])
        print(f"الحدُّ {z}: {len(x)} ليلةً لها سعرُ بيعٍ من {len(I)} · الرابحُ كاملاً قُبض منه {100 * (x[x[:, 1] > 299][:, 0] / 300).mean():.1f}٪ · والمتوسّطُ {(x[:, 0] - x[:, 1]).mean():+.1f}$ عن انتظار الحسم")
    last = np.where(np.isfinite(L.sg))[0][-1] - 64
    for lab, lo, hi in (("2016 ⇐ 10/2022", 16800, R.CUT), ("11/2022 ⇐ 12/2025", R.CUT, 99999)):
        J = np.where((DD >= lo) & (DD < hi) & (np.arange(n) < last))[0]
        print(f"══ {lab} · {len(J)} بداية من {B0:.0f}$")
        for z, f in ((-.5, .2), (-.75, .75), (-1.0, .75), (-.75, .5), (-.75, .35), (-1.0, .5)):
            for how, kw in (("ينتظر الحسم", dict(roll=False)), ("يبيع ويشتري", {}), ("يبيع بأقلّ 2٪", dict(cut=.02)), ("يبيع بأقلّ 5٪", dict(cut=.05))):
                if (z, f) not in ((-.5, .2), (-.75, .75), (-1.0, .75)) and kw and kw.get("roll", True) and "cut" in kw and kw["cut"] == .05:
                    continue
                A = [life(z, f, s, 63, S, **kw) for s in J]
                P, t = np.array([a[0] for a in A]), np.array([x for a in A for x in a[1]])
                e = P[:, 63]
                print(f"  {z} حصّةُ {100 * f:.0f}٪ · {how}: نجح {100 * (t > 0).mean():.0f}٪ · أوامر {len(t) / len(J):.1f} فاته {np.mean([a[2] for a in A]):.1f} وباع {np.mean([a[3] for a in A]):.1f} · شهر {np.median(P[:, 21]):.0f}$ · ثلاثة {np.median(e):.0f}$ (المتوسّط {e.mean():.0f}) ⇐ "
                      f"الأسبوع {100 * ((np.median(e) / B0) ** (5 / 63) - 1):+.1f}٪ · رابحٌ {100 * (e > B0 + .01).mean():.0f}٪ · ضعفُه {100 * (P.max(1) >= 2 * B0).mean():.0f}٪ · دون نصفه {100 * (P.min(1) < .5 * B0).mean():.0f}٪")

"""‏H210 — الارتدادُ (‏H054) بعقدين محدودَي الكلفة بدل الأسهم: أيُّ فارقٍ وأيُّ أجلٍ وأيُّ خروجٍ، بعرض SPY وQQQ وIWM وطلبها الحقيقيّين كلَّ يومٍ منذ 2008.

    PYTHONPATH=<duckdb> python rebound_spread.py <e.db> [SPY]

المصدر: ‏Philipp D. Dubach، Historic Options Dataset، رخصة MIT، عبر github.com/anahatsingh-ui/options-dataset-hist وgithub.com/Darthh/Nasdaq-QQQ-Options-Data.
الشراءُ بلقطة إغلاق يوم الإشارة: يُدفع العرضُ ويؤخذ الطلب، بالكول أو بالبوت أيُّهما أرخص. والعمولةُ 2.4$ لكلّ أمرٍ على فارقٍ بمستوى مؤشّرٍ عند 7,330، والحسمُ بإغلاق يوم الانتهاء بلا عمولة.
كلُّ صفقةٍ من إشارةٍ جديدة بعد انتهاء التي قبلها، فلا تتداخل. و«أيُّ يوم»: الفارقُ نفسُه كلَّ عاشر جلسةٍ فوق المتوسّط — ليُعرف ما تضيفه الإشارة."""
import sys

import duckdb
import numpy as np

DB, SYMS = sys.argv[1], sys.argv[2:] or ["SPY", "QQQ"]
SH = [(-1, -.5), (-1, 0), (-.5, 0), (-.5, .5), (0, .5), (0, 1), (.5, 1), (.5, 1.5), (-1, None), (0, None), (.5, None)] + [(z, f"w{w}") for z in (-1, -.5, 0, .5, 1) for w in (1, 2, 3, 5)]      # ‏w نقاطٌ من مؤشّرٍ عند 733
TEN, EX = (1, 2, 3, 5, 7, 10, 15, 21), ("إلى نهايته", "زوال الهبوط", "‎+50٪", "أوّل ربح")
CUTS = (0, 16800, 19297, 99999)                                       # حتى 2015 · حتى 10/2022 · بعده
con = duckdb.connect(DB, read_only=True)
con.execute("set threads=1")


def rsi2(c):
    g = l_ = 0.0
    r = np.full(len(c), np.nan)
    for i in range(1, len(c)):
        ch = c[i] - c[i - 1]
        g, l_ = (g + max(ch, 0)) / 2, (l_ + max(-ch, 0)) / 2
        r[i] = 100 if l_ == 0 else 100 - 100 / (1 + g / l_)
    return r


def episodes(on, out, i0):
    """بداياتٌ لا تتداخل: إشارةٌ، ثمّ لا جديدَ حتى يزول الهبوط أو تمضي عشرُ جلسات."""
    got, i = [], i0
    while i < len(on) - 1:
        if on[i]:
            got.append(i)
            j = i + 1
            while j < len(on) and not out[j] and j - i < 10:
                j += 1
            i = j
        i += 1
    return got


def study(s):
    dd, px = (np.array(x) for x in zip(*con.execute("select dd, c from p where s = ? order by dd", [s]).fetchall()))
    n, at = len(dd), {int(d): i for i, d in enumerate(dd)}
    r, ma = rsi2(px), np.r_[np.full(199, np.nan), np.convolve(px, np.ones(200) / 200, "valid")]
    up, first = px > ma, con.execute("select min(dd) from e where s = ?", [s]).fetchone()[0]
    i0 = max(int(np.searchsorted(dd, first)), 200)
    sig = {"صاعدٌ، يومان دون 25": episodes(up & (r < 25) & (np.r_[np.nan, r[:-1]] < 25), r > 70, i0), "صاعدٌ، يومٌ دون 10": episodes(up & (r < 10), r > 70, i0),
           "هابطٌ، دون 10": episodes(~up & (r < 10), r > 70, i0), "أيُّ يومٍ فوق المتوسّط": [i for i in range(i0, n - 1, 10) if up[i]]}
    need = sorted({int(dd[j]) for v in sig.values() for i in v for j in range(i, min(n, i + 22))})
    con.execute("create or replace temp table nd(d int)")
    con.execute("insert into nd select unnest(?::int[])", [need])
    q = con.execute("""select dd, ee, k, max(case when c then b end) cb, max(case when c then a end) ca, max(case when not c then b end) pb, max(case when not c then a end) pa
        from e join nd on dd = d join p using (s, dd) where s = ? and ee - dd between 0 and 34 and k between p.c * .9 and p.c * 1.1 and a > 0 and a >= b group by dd, ee, k having ca is not null and pa is not null order by dd, ee, k""".replace("p using (s, dd)", "p on p.s = e.s and p.dd = e.dd").replace("select dd, ee", "select e.dd dd, ee").replace("where s = ?", "where e.s = ?").replace("ee - dd", "ee - e.dd").replace("join nd on dd = d", "join nd on e.dd = d").replace("then b end", "then e.b end").replace("case when c ", "case when e.c ").replace("not c then", "not e.c then").replace("group by dd", "group by e.dd"), [s]).fetchnumpy()
    D, E = np.asarray(q["dd"]), np.asarray(q["ee"])
    K, CB, CA, PB, PA = (np.asarray(q[x], float) for x in ("k", "cb", "ca", "pb", "pa"))
    cut = np.r_[0, np.where((np.diff(D) != 0) | (np.diff(E) != 0))[0] + 1, len(D)]
    ch = {(int(D[a]), int(E[a])): (a, b) for a, b in zip(cut, cut[1:])}
    days = {}
    for d, e in ch:
        days.setdefault(d, []).append(e)

    def quote(d, e, k1, k2, buy):
        """كلفةُ شراء الفارق أو ما يُقبض ببيعه — بالعرض والطلب."""
        if (d, e) not in ch:
            return None
        a, b = ch[d, e]
        i = a + np.searchsorted(K[a:b], k1 - 1e-3)
        if i >= b or abs(K[i] - k1) > 1e-2:
            return None
        if k2 is None:
            return CA[i] if buy else CB[i]
        j = a + np.searchsorted(K[a:b], k2 - 1e-3)
        if j >= b or abs(K[j] - k2) > 1e-2:
            return None
        h = k2 - k1
        return min(CA[i] - CB[j], h - PB[j] + PA[i]) if buy else max(CB[i] - CA[j], h - PA[j] + PB[i])

    def trade(i, T, sh):
        """ربحُ الدولار لكلّ خروج، والكلفةُ بالدولار — أو None."""
        d, s0 = int(dd[i]), px[i]
        es = [(abs(at[e] - i - T), e) for e in days.get(d, []) if e in at and at[e] > i]
        if not es or min(es)[0] > max(0, T // 4):
            return None
        e = min(es)[1]
        a, b = ch[d, e]
        if b - a < 8:
            return None
        m = a + np.argmin(np.abs(CB[a:b] + CA[a:b] - PB[a:b] - PA[a:b]))
        v = (CB[m] + CA[m] + PB[m] + PA[m]) / 2 / s0 * 1.2533
        ks = K[a:b]
        k1 = ks[np.argmin(np.abs(ks - s0 * np.exp(sh[0] * v)))]
        w = int(sh[1][1:]) * s0 / 733 if isinstance(sh[1], str) else 0
        k2 = None if sh[1] is None else ks[np.argmin(np.abs(ks - (k1 + w if w else s0 * np.exp(sh[1] * v))))]
        if w and abs(k2 - k1 - w) > max(.51, .35 * w):
            return None
        if k2 is not None and k2 <= k1:
            return None
        c, fee = quote(d, e, k1, k2, True), .024 * s0 / 733
        if c is None or c <= .02 * s0 / 733:
            return None
        cost, z = c + fee, at[e]
        end = max(px[z] - k1, 0) if k2 is None else min(max(px[z] - k1, 0), k2 - k1)
        got = [end / cost - 1] + [None] * 3
        for j in range(i + 1, z):
            w = quote(int(dd[j]), e, k1, k2, False)
            if w is None:
                continue
            g = (w - fee) / cost - 1
            for x, ok in ((1, r[j] > 70), (2, g >= .5), (3, g > .03)):
                if ok and got[x] is None:
                    got[x] = g
        return [got[0]] + [got[0] if g is None else g for g in got[1:]], cost * 100 * 733 / s0
    res, tried = [], 0
    for nm, S in sig.items():
        for T in TEN:
            for sh in SH:
                t = [(i, x) for i in S if (x := trade(i, T, sh))]
                for x, lab in enumerate(EX):
                    if T == 1 and x:
                        continue
                    tried += 1
                    era = [np.array([g[0][x] for i, g in t if lo <= dd[i] < hi]) for lo, hi in zip(CUTS, CUTS[1:])]
                    if sum(len(a) >= 12 for a in era) < 2:
                        continue
                    f = [(len(a), 100 * (a > 0).mean(), 100 * a.mean(), a.mean() / a.std() * len(a) ** .5) if len(a) >= 12 and a.std() > 0 else None for a in era]
                    al = np.concatenate(era)
                    res.append((min(y[3] for y in f if y), nm, T, sh, lab, f, al.mean() / al.std() * len(al) ** .5, np.median([g[1] for _, g in t]), al))
    print(f"══ {s}: {tried} تجربة · " + " · ".join(f"{k} {len(v)}" for k, v in sig.items()))
    base = {(T, sh, lab): al.mean() for _, nm, T, sh, lab, f, t, c, al in res if nm.startswith("أيُّ")}
    for nm in sig:                                                    # الهضبةُ لا القمّة: كم شكلاً يربح في العهود كلِّها، بالأجل
        for T in TEN:
            z = [x for x in res if x[1] == nm and x[2] == T and x[4] in EX[:2] and all(x[5])]
            if z:
                print(f"    {nm} · أجل {T}: {len(z)} شكلاً، رابحٌ في العهود الثلاثة {100 * np.mean([all(y[2] > 0 for y in x[5]) for x in z]):.0f}٪، متوسّطُها {np.mean([100 * x[8].mean() for x in z]):+.1f}٪ ({' | '.join(f'{np.mean([x[5][j][2] for x in z]):+.0f}' for j in range(3))})")
        for m, _, T, sh, lab, f, t, c, al in sorted((x for x in res if x[1] == nm), key=lambda x: -x[0])[:7]:
            grow = max((np.log(np.maximum(1 + q * al, 1e-6)).mean(), q) for q in np.arange(.02, 1, .02))
            print(f"  {nm} · أجل {T} · {sh[0]:+} إلى {'بلا سقف' if sh[1] is None else sh[1] if isinstance(sh[1], str) else format(sh[1], '+')} · {lab} · كلفته {c:.0f}$: " + " | ".join("قليل" if y is None else f"{y[0]} نجح {y[1]:.0f}٪ {y[2]:+.0f}٪ t {y[3]:.1f}" for y in f)
                  + f" · الكلّ {100 * al.mean():+.1f}٪ t {t:.1f} (أيُّ يومٍ {100 * base.get((T, sh, lab), np.nan):+.1f}٪) · نموُّ الصفقة {100 * (np.exp(grow[0]) - 1):+.1f}٪ بحصّة {grow[1]:.2f}")


for s in SYMS:
    study(s)

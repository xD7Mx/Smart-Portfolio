"""‏H205 — عقودُ SPY وQQQ لأجل ثلاث جلساتٍ إلى شهر، تُباع بعد جلسةٍ إلى خمسٍ بسعرها المسجَّل يومئذٍ (لا إلى الانتهاء)، وبيعُ عقد الغد مقابل شراء عقدٍ أبعد منه أجلاً.

المصدر كما في real_night.py (‏Philipp D. Dubach، رخصة MIT). يُشترى بالعرض ويُباع بالطلب دخولاً وخروجاً، والعمولةُ 2.29$ لكلّ أمر، على سعر SPY عند 733.

    PYTHONPATH=<duckdb> python real_exit.py build <e.db> <مجلّد الحفظ> <SPY|QQQ> <من سنة> <إلى سنة>
    python real_exit.py scan <مجلّد الحفظ> <SPY|QQQ> [‏t 2]
"""
import glob
import sys

ARG = sys.argv[1:]
sys.argv = ["x", "none"]
import numpy as np  # noqa: E402

TS, HOLD, ZZ = (3, 5, 10, 21), (1, 2, 3, 5), (-1.0, -.5, 0.0, .5, 1.0)
NM = []
for T_ in TS:
    for h_ in HOLD:
        if h_ < T_:
            NM += [f"{a} {z:+} أجل {T_} يُباع بعد {h_}" for a in ("كول", "بوت") for z in ZZ]
            NM += [f"{a} {z:+} عرض {w} أجل {T_} يُغلق بعد {h_}" for a in ("بائعُ بوتين", "بائعُ كولين") for z in ZZ for w in (3, 10)]
    NM += [f"يُباع {a} الغد {z:+} ويُشترى أجل {T_}" for a in ("كول", "بوت") for z in (-1.0, -.5, 0.0, .5, 1.0)]


def build(db, out, s, y0, y1):
    import datetime as T

    import duckdb
    con = duckdb.connect(db, read_only=True)
    con.execute("set threads=1; set enable_progress_bar=false")
    e0 = T.date(1970, 1, 1)
    days = [r[0] for r in con.execute("select distinct dd from e where s = ? order by 1", [s]).fetchall()]
    ix = {d: i for i, d in enumerate(days)}
    px = dict(con.execute("select dd, c from p where s = ?", [s]).fetchall())
    allp = sorted(px)
    pos = {d: i for i, d in enumerate(allp)}
    rows, dd_ = [], []
    lo, hi = (T.date(y0, 1, 1) - e0).days, (T.date(y1, 1, 1) - e0).days
    book = {}

    def chain(d):
        """سلسلةُ اليوم؛ تُقرأ ستّين يوماً دفعةً."""
        if d not in book:
            z = d // 60 * 60
            q = con.execute("select dd, ee, c, k, b, a from e where s = ? and dd >= ? and dd < ? + 60 and ee > dd and ee <= dd + 40 and a > 0 and a >= b order by dd, ee, c, k", [s, z, z]).fetchnumpy()
            dd, ee, c, k, b, a = (np.asarray(q[n_]) for n_ in ("dd", "ee", "c", "k", "b", "a"))
            for old in [y for y in book if y < z - 60]:
                del book[old]
            for y in days:
                if z <= y < z + 60:
                    book[y] = {}
            cut = np.flatnonzero(np.r_[True, (dd[1:] != dd[:-1]) | (ee[1:] != ee[:-1]) | (c[1:] != c[:-1])]) if len(ee) else []
            for i, j in zip(cut, [*cut[1:], len(ee)]):
                book[int(dd[i])][int(ee[i]), bool(c[i])] = (np.round(k[i:j].astype(float), 2), b[i:j].astype(float), a[i:j].astype(float))
        return book[d]

    def at(ch, ee, call, k):
        q = ch.get((ee, call))
        if q is None:
            return None
        j = np.searchsorted(q[0], k)
        return (q[1][j], q[2][j]) if j < len(q[0]) and abs(q[0][j] - k) < .01 else None

    for d in days:
        if not lo <= d < hi or d not in pos or pos[d] + 6 >= len(allp):
            continue
        ch, s0, f = chain(d), px[d], px[d] / 733.0
        fee = .0229 * f
        ex = sorted({e for e, _ in ch})
        ses = {e: pos[e] - pos[d] for e in ex if e in pos}
        r = []
        e1 = allp[pos[d] + 1] if (allp[pos[d] + 1], True) in ch and (allp[pos[d] + 1], False) in ch else None
        fut = [allp[pos[d] + h] for h in HOLD]
        nx = [chain(z) if z in ix else {} for z in fut]
        for t in TS:
            cand = [e for e in ex if e in ses and abs(ses[e] - t) <= max(0, t // 4) and (e, True) in ch and (e, False) in ch]
            size = sum(1 for h in HOLD if h < t) * 30 + 10
            if not cand:
                r += [np.nan] * size
                continue
            e = min(cand, key=lambda z: (abs(ses[z] - t), z))
            kc, bc, ac = ch[e, True]
            kp, bp, ap = ch[e, False]
            K = np.intersect1d(kc, kp)
            if len(K) < 10:
                r += [np.nan] * size
                continue
            jc, jp = np.searchsorted(kc, K), np.searchsorted(kp, K)
            g = np.abs((bc[jc] + ac[jc] - bp[jp] - ap[jp]) / 2)
            m = int(np.argmin(g))
            v = (bc[jc[m]] + ac[jc[m]] + bp[jp[m]] + ap[jp[m]]) / 2 / s0 * 1.2533
            near = lambda x: float(K[np.argmin(np.abs(K - x))])                      # noqa: E731
            for h, nc in zip(HOLD, nx):
                if h >= t:
                    continue
                for call in (True, False):
                    for z in ZZ:
                        k = near(s0 * np.exp(z * v))
                        q, w = at(ch, e, call, k), at(nc, e, call, k)
                        r.append((w[0] - fee) / (q[1] + fee) if q and w and q[1] >= .05 * f else np.nan)
                for call in (False, True):
                    for z in ZZ:
                        k = near(s0 * np.exp(z * v))
                        for wd in (3, 10):
                            k2 = near(k + (wd if call else -wd) * f)
                            q, q2, w, w2 = at(ch, e, call, k), at(ch, e, call, k2), at(nc, e, call, k), at(nc, e, call, k2)
                            H = abs(k - k2)
                            if H < .4 * wd * f or None in (q, q2, w, w2):
                                r.append(np.nan)
                                continue
                            risk = H - (q[0] - q2[1]) + fee
                            r.append((H - min(max(w[1] - w2[0], 0), H) - fee) / risk if .03 * H < risk < 1.2 * H else np.nan)
            u = v / max(ses[e], 1) ** .5
            for call in (True, False):
                for z in (-1.0, -.5, 0.0, .5, 1.0):
                    k = near(s0 * np.exp(z * u))
                    q1 = at(ch, e1, call, k) if e1 else None
                    q, w = at(ch, e, call, k), at(nx[0], e, call, k)
                    if e1 is None or None in (q1, q, w) or e == e1:
                        r.append(np.nan)
                        continue
                    s1 = px[e1]
                    c0 = q[1] - q1[0] + fee
                    r.append((w[0] - (max(s1 - k, 0) if call else max(k - s1, 0)) - fee) / c0 if c0 > .05 * f else np.nan)
        rows.append(r)
        dd_.append(d)
    np.savez_compressed(f"{out}/exit_{s}_{y0}.npz", X=np.array(rows, "f4"), d=np.array(dd_))
    print(s, y0, len(rows), "يوماً", len(NM), "شكلاً")


def scan(out, s, need=2.0):
    import contextlib
    import io
    with contextlib.redirect_stdout(io.StringIO()):
        import real_shapes as R
    Z = [np.load(p) for p in sorted(glob.glob(f"{out}/exit_{s}_*.npz"))]
    d, X0 = np.concatenate([z["d"] for z in Z]), np.vstack([z["X"] for z in Z]).astype(float)
    X = np.full((R.n, X0.shape[1]), np.nan)
    ix = {int(a): i for i, a in enumerate(R.DD)}
    for a, x in zip(d, X0):
        if int(a) in ix:
            X[ix[int(a)]] = x
    sg = R.load(out, s)[1]
    S = R.states(sg)
    old, new = (R.DD < R.CUT) & (R.DD >= 16800), R.DD >= R.CUT
    hold = np.array([int(q.split("بعد ")[1]) if "بعد" in q else 1 for q in NM])

    def tv(A):
        nn = np.isfinite(A).sum(0)
        with np.errstate(all="ignore"):
            return nn, np.nanmean(A, 0), np.nanmean(A, 0) / np.nanstd(A, 0) * (nn / hold) ** .5, np.nanmean(A > 0, 0) * len(A) / np.maximum(nn, 1), np.nansum(A < -.15, 0)
    hits, tried = [], 0
    for nm, m in S.items():
        a, b = tv(X[m & old] - 1), tv(X[m & new] - 1)
        g = (a[0] >= 30) & (b[0] >= 25) & (a[4] >= 2) & (b[4] >= 2)
        tried += g.sum()
        for j in np.where(g & (np.minimum(a[1], b[1]) >= .02) & (np.minimum(a[2], b[2]) >= need))[0]:
            hits.append((min(a[2][j], b[2][j]), nm, NM[j], [q[j] for q in a], [q[j] for q in b]))
    print(f"══ {s}: {tried} تجربة، ربح في العهدين {len(hits)}")
    for t, nm, sh, a, b in sorted(hits, key=lambda q: -q[0])[:30]:
        print(f"  {nm} · {sh}: قديم {a[0]} نجح {100 * a[3]:.0f}٪ {100 * a[1]:+.1f}٪ t {a[2]:.1f} · حديث {b[0]} نجح {100 * b[3]:.0f}٪ {100 * b[1]:+.1f}٪ t {b[2]:.1f}")
    a, b = tv(X[old] - 1), tv(X[new] - 1)
    print("كلُّ ليلة، أحسنُ عشرة:")
    for j in np.argsort(-np.nan_to_num(np.minimum(a[2], b[2]), nan=-9))[:10]:
        print(f"  {NM[j]}: {100 * a[1][j]:+.1f}٪ (t {a[2][j]:.1f}) · {100 * b[1][j]:+.1f}٪ (t {b[2][j]:.1f})")


if __name__ == "__main__" and ARG:
    build(ARG[1], ARG[2], ARG[3], int(ARG[4]), int(ARG[5])) if ARG[0] == "build" else scan(ARG[1], ARG[2], float(ARG[3]) if len(ARG) > 3 else 2.0)

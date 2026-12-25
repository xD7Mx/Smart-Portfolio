"""‏H202 — أتقول سلسلةُ عقود SPY نفسُها (العقودُ القائمة، والحجمُ، وميلُ التقلّب، والجاما المحسوبةُ منها) أيَّ الليالي تربح عقودُ الغد؟

المصدر كما في real_night.py (‏Philipp D. Dubach، رخصة MIT). القراءةُ من لقطة الإغلاق، والعقودُ القائمةُ من صباح اليوم نفسِه، فلا يُقرأ ما لم يُعرف.

    PYTHONPATH=<duckdb> python chain_state.py build <مجلّد ملفّات SPY> <مجلّد الحفظ>
    python chain_state.py scan <مجلّد الحفظ>          كلُّ قراءةٍ (خُمسُها الأعلى والأدنى والعُشر) × كلُّ شكلٍ في غير ليالي الإشارة وفيها، ومثلُه بقراءةٍ مخلوطة
"""
import contextlib
import io
import sys

ARG = sys.argv[1:]
import numpy as np  # noqa: E402

SQL = """
with o as (select date d, date_diff('day', date::date, expiration::date) t, strike k, type='call' c, bid b, ask a, (bid+ask)/2 m, volume v, open_interest oi,
                  implied_volatility iv, delta dl, gamma g, bid_size bs, ask_size az
           from read_parquet('{f}') where ask > 0 and bid >= 0 and ask >= bid),
s as (select d, avg(k + case when c then m else 0 end) x from o group by d),
nx as (select d, min(t) t1 from o where t > 0 group by d),
r as (select o.*, nx.t1 from o join nx using (d) where t > 0)
select d,
  sum(case when c then g*oi else -g*oi end) gex,
  sum(case when t <= 7 then case when c then g*oi else -g*oi end else 0 end) gex7,
  sum(g*oi) gtot,
  sum(case when c then v else 0 end)*1.0/nullif(sum(case when not c then v else 0 end),0) cpv,
  sum(case when c then oi else 0 end)*1.0/nullif(sum(case when not c then oi else 0 end),0) cpo,
  sum(case when c then v*m else 0 end)/nullif(sum(case when not c then v*m else 0 end),0) cpm,
  sum(case when t=t1 and c then v else 0 end)*1.0/nullif(sum(case when t=t1 and not c then v else 0 end),0) cpv1,
  sum(case when t=t1 and c then oi else 0 end)*1.0/nullif(sum(case when t=t1 and not c then oi else 0 end),0) cpo1,
  sum(case when t<=7 then v else 0 end)*1.0/nullif(sum(v),0) shortv,
  sum(v)*1.0/nullif(sum(oi),0) turn,
  sum(case when c then dl*v else 0 end)/nullif(-sum(case when not c then dl*v else 0 end),0) dflow,
  avg(case when t between 21 and 45 and not c and dl between -.3 and -.2 then iv end)-avg(case when t between 21 and 45 and c and dl between .2 and .3 then iv end) sk30,
  avg(case when t=t1 and not c and dl between -.3 and -.15 then iv end)-avg(case when t=t1 and c and dl between .15 and .3 then iv end) sk1,
  avg(case when t between 21 and 45 and abs(dl) between .45 and .55 then iv end) iv30,
  avg(case when t between 5 and 10 and abs(dl) between .45 and .55 then iv end) iv7,
  avg(case when t=t1 and abs(dl) between .4 and .6 then iv end) iv1,
  avg(case when t between 80 and 200 and abs(dl) between .45 and .55 then iv end) iv120,
  sum(case when t=t1 and c and dl between .2 and .8 then bs-az else 0 end)*1.0/nullif(sum(case when t=t1 and c and dl between .2 and .8 then bs+az else 0 end),0) imbc,
  sum(case when t=t1 and not c and dl between -.8 and -.2 then bs-az else 0 end)*1.0/nullif(sum(case when t=t1 and not c and dl between -.8 and -.2 then bs+az else 0 end),0) imbp,
  sum(case when not c and dl > -.1 and t <= 45 then v else 0 end)*1.0/nullif(sum(case when not c and t<=45 then v else 0 end),0) tail,
  sum(case when c then k*oi else 0 end)/nullif(sum(case when c then oi else 0 end),0) kc,
  sum(case when not c then k*oi else 0 end)/nullif(sum(case when not c then oi else 0 end),0) kp,
  arg_max(case when t<=7 and c then k end, case when t<=7 and c then oi end) wallc,
  arg_max(case when t<=7 and not c then k end, case when t<=7 and not c then oi end) wallp
from r group by d order by d
"""


def build(src, out):
    import duckdb
    rows, nm = [], None
    for y in range(2010, 2026):
        c = duckdb.connect()
        c.execute("set threads=3; set enable_progress_bar=false")
        q = c.execute(SQL.replace("{f}", f"{src}/options_{y}.parquet"))
        nm = [z[0] for z in q.description]
        rows += q.fetchall()
        print(y, len(rows), flush=True)
    np.savez_compressed(f"{out}/chain.npz", d=np.array([r[0] for r in rows]), X=np.array([[np.nan if v is None else float(v) for v in r[1:]] for r in rows]), nm=np.array(nm[1:]))


def roll(x, w=252):
    """رتبةُ اليوم بين آخر سنةٍ — ممّا مضى وحده."""
    r = np.full(len(x), np.nan)
    for i in range(60, len(x)):
        h = x[max(0, i - w):i]
        h = h[np.isfinite(h)]
        if len(h) >= 60 and np.isfinite(x[i]):
            r[i] = (h < x[i]).mean()
    return r


def feats(out):
    with contextlib.redirect_stdout(io.StringIO()):
        a, sys.argv = sys.argv, ["x", "none"]
        import real_shapes as R
        sys.argv = a
    z = np.load(f"{out}/chain.npz")
    ix = {d: i for i, d in enumerate(z["d"])}
    M = np.full((R.n, z["X"].shape[1]), np.nan)
    for i, d in enumerate(R.D.d):
        if str(d) in ix:
            M[i] = z["X"][ix[str(d)]]
    f = dict(zip(z["nm"], M.T))
    c = np.asarray(R.D.c, float) / 10 if np.nanmedian(np.asarray(R.D.c, float)[-50:]) > 2000 else np.asarray(R.D.c, float)
    f["gexn"] = f["gex"] / f["gtot"]
    f["gex7n"] = f["gex7"] / f["gtot"]
    f["ts17"] = f["iv1"] / f["iv7"]
    f["ts130"] = f["iv1"] / f["iv30"]
    f["ts30120"] = f["iv30"] / f["iv120"]
    f["wc"] = f["wallc"] / c
    f["wp"] = f["wallp"] / c
    f["kcr"] = f["kc"] / c
    f["kpr"] = f["kp"] / c
    for k in ("wallc", "wallp", "kc", "kp"):
        f.pop(k)
    for k in list(f):                                                        # ومعها تغيّرُها عن أمس
        f["Δ" + k] = f[k] - np.r_[np.nan, f[k][:-1]]
    return R, f


def scan(out):
    R, f = feats(out)
    X, sg, C = R.load(out, "SPY")
    old, new = R.DD < R.CUT, R.DD >= R.CUT
    ok = np.isfinite(sg) & (R.DD >= 14900)
    rk = {k: roll(v) for k, v in f.items()}
    rng = np.random.default_rng(5)

    def run(rk, show):
        hits, tot = [], 0
        for part, base in (("في غير ليالي الإشارة", ok & ~R.G.sig), ("ليالي الإشارة", ok & R.G.sig)):
            for k, r in rk.items():
                for lab, m in (("أدنى عُشر", r < .1), ("أدنى خُمس", r < .2), ("أدنى ثُلث", r < .33), ("أعلى ثُلث", r > .67), ("أعلى خُمس", r > .8), ("أعلى عُشر", r > .9)):
                    a, b = base & m & old, base & m & new
                    if a.sum() < 30 or b.sum() < 25:
                        continue
                    with np.errstate(all="ignore"):
                        A, B = X[a] - 1, X[b] - 1
                        na, nb = np.isfinite(A).sum(0), np.isfinite(B).sum(0)
                        ta = np.nanmean(A, 0) / np.nanstd(A, 0) * na ** .5
                        tb = np.nanmean(B, 0) / np.nanstd(B, 0) * nb ** .5
                    g = (na >= 30) & (nb >= 25)
                    tot += g.sum()
                    big = (np.nanmean(A, 0) >= .05) & (np.nanmean(B, 0) >= .05)          # ربحٌ دون ‎+5٪ لا ينمو به شيء، و‏t فيه مضلِّلٌ لندرة الخسارة
                    for j in np.where(g & big & (ta >= 2) & (tb >= 2))[0]:
                        hits.append((min(ta[j], tb[j]), part, k, lab, R.NAMES[j], na[j], nb[j], np.nanmean(A[:, j]), np.nanmean(B[:, j]), np.nanmean(A[:, j] > 0), np.nanmean(B[:, j] > 0)))
        return hits, tot

    h, tot = run(rk, True)
    for part in ("في غير ليالي الإشارة", "ليالي الإشارة"):
        q = sorted([x for x in h if x[1] == part], reverse=True)
        print(f"{part}: {len(q)} اجتاز ‏t 2 في العهدين من {tot} تجربةً في المجموع")
        for x in q[:18]:
            print(f"   {x[2]} {x[3]} · {x[4]}: قديم {x[5]} ليلة نجح {100 * x[9]:.0f}٪ {100 * x[7]:+.0f}٪ · حديث {x[6]} نجح {100 * x[10]:.0f}٪ {100 * x[8]:+.0f}٪ · أدنى t {x[0]:.1f}")
    null = []
    V = np.where(ok)[0]
    for _ in range(12):
        s = int(rng.integers(120, len(V) - 120))
        sh = {}
        for k, v in rk.items():
            sh[k] = np.full(R.n, np.nan)
            sh[k][V] = np.roll(v[V], s)
        h0, _t = run(sh, False)
        null.append((sum(x[1] == "في غير ليالي الإشارة" for x in h0), sum(x[1] == "ليالي الإشارة" for x in h0)))
    print("وبقراءةٍ مُزاحةٍ في الزمن (مصادفة):", null)


if __name__ == "__main__" and ARG:
    build(ARG[1], ARG[2]) if ARG[0] == "build" else scan(ARG[1])

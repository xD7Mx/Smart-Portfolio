"""‏H238 — خطّةُ «الاحتمال أوّلاً» من وكيلٍ خارجيّ (أرسلها المالك 2026-12-26: «لاتعتمدها بشكل مباشر لانها ليست مني ولكن اختبرها»).

كما كُتبت: عقدٌ واحدٌ (كول أو بوت) أجلُه 21 إلى 45 يوماً ودلتاه 0.55 إلى 0.70 وثمنُه 50 إلى 250$ وفرقُه 8٪ فأقلّ، يُباع عند ‎+40٪ أو ‎−25٪.
وشروطُه بترتيبه: ‏EMA 9 و21 · ‏RSI14 · ‏MACD · ‏VWAP · الحجم · اختراقُ عشرين جلسةً أو إعادةُ اختباره · حالُ السوق · التقلّبُ الضمنيّ.
النجاحُ بلوغُ الهدف قبل الوقف. الشراءُ بسعر العرض عند الإغلاق والبيعُ بالطلب، والعمولةُ 2.29$ لكلّ أمر. وما لم يُقرأ بعد الشراء لا يُحسب.
الشمعةُ يومية: ‏VWAP يومُها (الأعلى والأدنى والإغلاق على 3)، ولا مركزَ مفتوحاً (‏OI) في المصدر.
الأسعارُ من ‏post-no-preference/options على DoltHub، https://www.dolthub.com/repositories/post-no-preference/options (‏CC BY-SA 4.0).
    PYTHONPATH=<duckdb> python3 prob_first.py build <q.db> <مجلّد شركاتٍ لم تُرَ> <ملفّ الحفظ>
    PYTHONPATH=<duckdb> python3 prob_first.py show <ملفّ الحفظ>
"""
import glob
import json
import os
import sys

import numpy as np
import pandas as pd

HERE, FEE = os.path.dirname(os.path.abspath(__file__)), 2.29
FUNDS = {"DIA", "IWM", "QQQ", "SPY", "VIX", "VXN", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"}
SP = """select s,dd,arg_min(k+cm-pm,abs(cm-pm)) u from (select s,dd,ee,k,max(case when c then (a+b)/2 end) cm,max(case when not c then (a+b)/2 end) pm
 from z.q where a>0 and ee-dd between 5 and 50 and s in (select distinct s from g) group by 1,2,3,4 having cm is not null and pm is not null) group by 1,2"""


def bars(path):
    r = json.load(open(path))["chart"]["result"][0]
    if not r.get("timestamp"):
        return pd.DataFrame()
    q = r["indicators"]["quote"][0]
    d = pd.DataFrame({"dd": (np.array(r["timestamp"]) // 86400).astype(int), **{k: q[k] for k in ("open", "high", "low", "close", "volume")}}).dropna()
    return d.drop_duplicates("dd").reset_index(drop=True)


ema = lambda x, n: x.ewm(span=n, adjust=False).mean()                                      # noqa: E731


def feats(d):
    c, h, lo = d.close, d.high, d.low
    ch = c.diff()
    up, dn = ch.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean(), (-ch.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
    macd = ema(c, 12) - ema(c, 26)
    tr = pd.concat([h - lo, (h - c.shift()).abs(), (lo - c.shift()).abs()], axis=1).max(axis=1)
    atr = tr.ewm(alpha=1 / 14, adjust=False).mean()
    H, L = h.rolling(20).max().shift(), lo.rolling(20).min().shift()
    bu, bd = c > H, c < L
    lu, ld = H.where(bu).ffill(limit=5).shift(), L.where(bd).ffill(limit=5).shift()         # مستوى الاختراق في آخر خمس جلسات
    return pd.DataFrame(dict(dd=d.dd, e=ema(c, 9) / ema(c, 21) - 1, rsi=100 - 100 / (1 + up / dn.clip(lower=1e-9)), mh=(macd - ema(macd, 9)) / atr, vw=c / ((h + lo + c) / 3) - 1, vr=d.volume / d.volume.rolling(20).mean().shift(),
                             bu=bu, bd=bd, ru=(lo <= lu * 1.01) & (c > lu), rd=(h >= ld * .99) & (c < ld), ext=(c - ema(c, 21)) / atr, m20=c / c.shift(20) - 1, m5=c / c.shift(5) - 1, m200=c / c.rolling(200).mean() - 1,
                             rv=np.log(c).diff().rolling(20).std() * 252 ** .5, hr=h / c, lr=lo / c, cl=c))


def cdf(x):
    z = np.abs(x) / 2 ** .5
    t = 1 / (1 + .3275911 * z)
    y = 1 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - .284496736) * t + .254829592) * t * np.exp(-z * z)
    return .5 * (1 + np.sign(x) * y)


def bs(u, k, t, v, c):
    v = v * np.sqrt(np.maximum(t, 1) / 365)
    d1 = np.log(u / k) / v + v / 2
    call = u * cdf(d1) - k * cdf(d1 - v)
    return np.where(c, call, call - u + k), np.where(c, cdf(d1), 1 - cdf(d1))


def iv(m, u, k, t, c):
    lo, hi = np.full(len(m), .03), np.full(len(m), 4.0)
    for _ in range(26):
        x = (lo + hi) / 2
        up = bs(u, k, t, x, c)[0] > m
        hi, lo = np.where(up, x, hi), np.where(up, lo, x)
    return (lo + hi) / 2


def table(unseen):
    """شروطُ الوكيل لكلّ شركةٍ وكلّ يومٍ منذ 2019، ومعها حالُ السوق."""
    G = []
    for new, pat in ((False, os.path.join(HERE, "data", "*.json")), (True, os.path.join(unseen, "*.json"))):
        for f in sorted(glob.glob(pat)):
            s = os.path.basename(f)[:-5]
            if "_" in s or s in FUNDS or s == "IBIT":
                continue
            d = bars(f)
            if len(d) > 400:
                G.append(feats(d).assign(s=s, new=new)[lambda x: x.dd >= 17900])
    g = pd.concat(G).dropna(subset=["m200", "vr"]).drop_duplicates(["s", "dd"])
    spy = bars(os.path.join(HERE, "data", "SPY.json"))
    x = feats(spy)
    vx = bars(os.path.join(HERE, "data", "VIX.json"))[["dd", "close"]].rename(columns={"close": "vix"}) if os.path.exists(os.path.join(HERE, "data", "VIX.json")) else None
    M = x[["dd", "e", "m200", "rsi", "m5"]].rename(columns=dict(e="me", m200="mm", rsi="mrsi", m5="mm5")).assign(i=np.arange(len(x)))
    M = M.merge(vx, on="dd", how="left") if vx is not None else M.assign(vix=np.nan)
    return g.merge(M, on="dd"), M


def build(db, unseen, out):
    import duckdb
    g, M = table(unseen)
    c = duckdb.connect()
    c.execute(f"set threads=4; set memory_limit='8GB'; set enable_progress_bar=false; attach '{db}' as z (read_only)")
    c.register("g0", g[["s", "dd", "i"]])
    c.register("m0", M[["dd", "i"]])
    c.execute("create temp table g as select * from g0")
    c.execute("create temp table sp as " + SP)
    e = c.execute("""select q.s,q.dd,q.ee,q.k,q.c,q.a,q.b,sp.u from z.q q join g using(s,dd) join sp using(s,dd) where q.a between .5 and 2.5 and q.b>=.92*q.a and q.ee-q.dd between 14 and 45 and q.k/sp.u between .8 and 1.2""").df()
    m = (e.a + e.b).to_numpy(float) / 2
    e["iv"] = iv(m, e.u.to_numpy(float), e.k.to_numpy(float), (e.ee - e.dd).to_numpy(float), e.c.to_numpy(bool))
    e["de"] = bs(e.u.to_numpy(float), e.k.to_numpy(float), (e.ee - e.dd).to_numpy(float), e.iv.to_numpy(), e.c.to_numpy(bool))[1]
    e = e[(e.de.between(.55, .70)) & e.iv.between(.05, 3)]
    e["t"] = e.ee - e.dd
    e["far"] = np.abs(e.de - .62) * 100 + np.abs(e.t - 32) / 2
    e = e.sort_values("far").groupby(["s", "dd", "c"], as_index=False).head(1).reset_index(drop=True)
    e["id"] = np.arange(len(e))
    print("عقودٌ تفي بشرط العقد", len(e), "· شركات", e.s.nunique(), "· أيّام", e.dd.nunique(), flush=True)
    c.register("e0", e[["id", "s", "ee", "k", "c", "dd"]])
    q = c.execute("select e0.id,q.dd,q.a pa,q.b pb,sp.u pu from e0 join z.q q on q.s=e0.s and q.ee=e0.ee and q.k=e0.k and q.c=e0.c and q.dd>e0.dd left join sp on sp.s=q.s and sp.dd=q.dd").df()
    e = e.merge(g.drop(columns=["hr", "lr"]), on=["s", "dd"])
    # كلُّ جلسةٍ بعد الشراء حتى 30: سعرُها المسجَّل متى وُجد، وإلا تقديرٌ من سعر السهم وآخرِ تقلّبٍ قُرئ للعقد وفرقِه — المصدرُ لا يسجّل العقدَ متى ابتعد
    c.register("e1", e[["id", "s", "ee", "k", "c", "dd", "i", "a", "b", "u", "iv", "cl"]])
    c.register("g1", g[["s", "dd", "i", "hr", "lr", "cl"]])
    c.register("q1", q)
    p = c.execute("""select e1.id,g1.dd,g1.i,e1.ee,e1.k,e1.c,e1.a,e1.b,e1.iv iv0,e1.u*g1.cl/e1.cl ux,g1.hr,g1.lr,q1.pa,q1.pb,q1.pu from e1 join g1 on g1.s=e1.s and g1.i>e1.i and g1.i<=e1.i+30 and g1.dd<e1.ee
        left join q1 on q1.id=e1.id and q1.dd=g1.dd order by 1,2""").df()
    n = lambda k: p[k].to_numpy(float)                                                    # noqa: E731
    C, t = p.c.to_numpy(bool), n("ee") - n("dd")
    seen = p.pu.notna().to_numpy() & (n("pb") > 0)
    v = np.full(len(p), np.nan)
    v[seen] = iv(((n("pa") + n("pb")) / 2)[seen], n("pu")[seen], n("k")[seen], t[seen], C[seen])
    v[~np.isfinite(v) | (v < .04) | (v > 3.9)] = np.nan
    p["v"], p["hs"] = v, np.where(seen, (n("pa") - n("pb")) / 2, np.nan)
    p["v"] = p.groupby("id").v.ffill().fillna(p.iv0)
    p["hs"] = p.groupby("id").hs.ffill().fillna((p.a - p.b) / 2)
    ux = np.where(seen, n("pu"), n("ux"))
    est = np.maximum(bs(n("ux"), n("k"), t, n("v"), C)[0] - n("hs"), 0)
    ok = seen & (n("pb") > .1)
    er = est[ok] / n("pb")[ok] - 1
    print(f"سطورُ ما بعد الشراء {len(p):,} · مقروءةٌ {100 * seen.mean():.0f}٪ · فرقُ التقدير عن المقروء: الوسيط {100 * np.median(er):+.1f}٪ وتسعون بالمئة منه دون {100 * np.quantile(np.abs(er), .9):.0f}٪")
    p["real"], p["pb"] = seen, np.where(seen, n("pb"), est)
    p["hi"] = np.maximum(p.pb, bs(ux * np.where(C, n("hr"), n("lr")), n("k"), t, n("v"), C)[0] - n("hs"))
    p["lo"] = np.minimum(p.pb, np.maximum(bs(ux * np.where(C, n("lr"), n("hr")), n("k"), t, n("v"), C)[0] - n("hs"), 0))
    pd.to_pickle((e, p[["id", "dd", "i", "pb", "hi", "lo", "a", "ee", "real"]]), out)


def outcome(e, p, tp, sl, hold, inside):
    """عائدُ كلّ عقدٍ (الهدف أو الوقف أو انتهاء المدّة) — ‏inside: يُحسب ما لُمس أثناء الجلسة، والوقفُ أوّلاً متى اجتمعا."""
    q = p.merge(e[["id", "i"]].rename(columns={"i": "i0"}), on="id")
    q = q[(q.i - q.i0 <= hold) & (q.ee - q.dd >= 5)]
    r = q.pb / q.a - 1
    hit = (q.hi if inside else q.pb) >= (1 + tp) * q.a
    out = ((q.lo if inside else q.pb) <= (1 - sl) * q.a) if sl else pd.Series(False, index=q.index)
    q = q.assign(r=r, k=np.where(out, 1, np.where(hit, 2, 0)))
    f = q[q.k > 0].groupby("id").first()
    z = q.groupby("id").last()
    res = z.r.copy()
    res[f.index] = np.where(f.k == 2, tp, np.where(inside, np.minimum(-sl, -sl) if sl else 0, f.r))
    how = pd.Series(0, index=z.index)
    how[f.index] = f.k
    x = e.set_index("id").loc[res.index].assign(r=res - 2 * FEE / (100 * e.set_index("id").a.loc[res.index]), how=how)
    return x


def rules(x):
    s = np.where(x.c, 1, -1)
    R = {"كلُّ عقدٍ يفي بشرط العقد": np.ones(len(x), bool), "ومعه متوسّطا 9 و21": x.e * s > 0}
    R["و‏RSI"] = np.where(x.c, x.rsi.between(50, 68), x.rsi.between(32, 50))
    R["و‏MACD"] = x.mh * s > 0
    R["و‏VWAP"] = x.vw * s > 0
    R["والحجمُ فوق معدّله"] = x.vr > 1
    R["واختراقٌ أو إعادةُ اختباره"] = np.where(x.c, x.bu | x.ru, x.bd | x.rd)
    R["ولم تُستنفد الحركة"] = x.ext * s < 2
    R["وحالُ السوق معه"] = (x.me * s > 0) & (x.mm * s > 0) & (x.vix.fillna(18) < 25)
    R["والتقلّبُ الضمنيُّ غيرُ مرتفع"] = x.iv < 1.35 * x.rv
    keep = np.ones(len(x), bool)
    for k, v in R.items():
        keep = keep & np.asarray(v, bool)
        yield k, keep


def cell(v):
    w = v.groupby("dd").r.mean()
    if len(w) < 20:
        return f"{len(v)}ع"
    return f"{len(v)}ع/{len(w)}ي نجح{100 * (v.how == 2).mean():.0f}٪ رابح{100 * (v.r > 0).mean():.0f}٪ {100 * v.r.mean():+.1f}٪ t{w.mean() / w.std() * len(w) ** .5:+.1f}"


CUT = 19358                                                                               # ‏2023-01-01


def show(path):
    e, p = pd.read_pickle(path)
    for tp, sl, hold, inside in ((.4, .25, 20, False), (.4, .25, 20, True), (.4, .20, 20, True), (.4, 0, 30, True)):
        x = outcome(e, p, tp, sl, hold, inside)
        x = x[x.t >= 21]
        print(f"══ هدف +{100 * tp:.0f}٪ ووقف {'−%.0f٪' % (100 * sl) if sl else 'بلا'} · {'بما لُمس أثناء الجلسة (تقدير)' if inside else 'بسعر الإغلاق المسجَّل وحده'} · الأعمدة: شركاتٌ حتى 2022 | منذ 2023 | شركاتٌ لم تُرَ")
        for call in (True, False):
            y = x[x.c == call]
            for k, m in rules(y):
                z = y[m]
                print(f"  {'كول' if call else 'بوت'} · {k}: " + " | ".join(cell(z[f]) for f in (~z.new & (z.dd < CUT), ~z.new & (z.dd >= CUT), z.new)), flush=True)


if __name__ == "__main__":
    build(*sys.argv[2:5]) if sys.argv[1] == "build" else show(sys.argv[2])

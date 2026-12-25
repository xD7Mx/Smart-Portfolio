"""‏H203 — عقودُ الشركات التي تنتهي خلال يومٍ إلى أربعة أيّام، بأسعارٍ حقيقيّة: كولٌ وبوتٌ منفردان، وعقدان معاً صعوداً وهبوطاً، إلى الانتهاء.

الأسعارُ من ‏post-no-preference/options على DoltHub، https://www.dolthub.com/repositories/post-no-preference/options (‏CC BY-SA 4.0): شراءٌ بالعرض وبيعٌ بالطلب، وعمولةُ 2.29$ للأمر، وأمرُ إغلاقٍ إن انتهى رابحاً مع سنتين.
والحسمُ بإغلاق السهم يومَ الانتهاء — فلا سعرَ خروجٍ مقدَّر.

    PYTHONPATH=<duckdb> python short_company.py build <q.db> <مجلّد الحفظ> [الجزء من كم]
    python short_company.py scan <مجلّد الحفظ>
"""
import datetime as dt
import glob
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
SKIP = {"IWM_60m", "QQQ_60m", "SPY_60m", "everyday_top", "VIX", "VXN"}
FUNDS = {"DIA", "IWM", "QQQ", "SPY", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"}
Z = (-1.5, -1, -.5, 0, .5, 1, 1.5)
SHAPES = [f"{a} {z:+}" for a in ("كول", "بوت") for z in Z] + [f"{a} {z:+} عرض {w}" for a in ("صعود", "هبوط") for z in Z for w in ("ضيّق", "وسط")]
CUT = (dt.date(2023, 1, 1) - dt.date(1970, 1, 1)).days
FEE = 2.29


def days(name):
    r = json.load(open(os.path.join(HERE, "data", f"{name}.json")))["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    if not r.get("timestamp"):
        return None
    d = pd.DataFrame({"dd": [(dt.datetime.fromtimestamp(t, dt.timezone.utc).date() - dt.date(1970, 1, 1)).days for t in r["timestamp"]], **{k: q[k] for k in ("open", "high", "low", "close", "volume")}}).dropna()
    return d.drop_duplicates("dd").reset_index(drop=True)


def daily(d):
    c, r = d.close, d.close.pct_change()
    up, dn = r.clip(lower=0), -r.clip(upper=0)
    rs = up.ewm(alpha=.5, adjust=False).mean() / (up + dn).abs().ewm(alpha=.5, adjust=False).mean().replace(0, np.nan)
    rv = r.rolling(20).std()
    f = pd.DataFrame({"dd": d.dd, "ret1": r / rv.shift(1), "ret5": (c / c.shift(5) - 1) / rv, "gap": (d.open / c.shift(1) - 1) / rv.shift(1), "day": (c / d.open - 1) / rv.shift(1),
                      "ma20": (c / c.rolling(20).mean() - 1) / rv, "ma50": (c / c.rolling(50).mean() - 1) / rv, "ma200": (c / c.rolling(200).mean() - 1) / rv, "rsi2": rs,
                      "hi250": c / c.rolling(250).max(), "volx": d.volume / d.volume.rolling(20).mean(), "ibs": (c - d.low) / (d.high - d.low).replace(0, np.nan), "rv20": rv, "rv5x": r.rolling(5).std() / rv})
    return f


def build(db, out, part=0, of=1):
    import duckdb
    con = duckdb.connect(db, read_only=True)
    con.execute("set threads=3; set enable_progress_bar=false")
    nm = sorted(os.path.basename(p)[:-5] for p in glob.glob(os.path.join(HERE, "data", "*.json")))
    nm = [s for s in nm if s not in SKIP and days(s) is not None][part::of]
    mk = daily(days("SPY"))[["dd", "ret1", "ret5", "ma20", "ma200", "rsi2"]].add_prefix("m_").rename(columns={"m_dd": "dd"})
    vx = days("VIX")
    mk = mk.merge(pd.DataFrame({"dd": vx.dd, "vix": vx.close, "dvix": vx.close.pct_change()}), on="dd")
    con.register("nm", pd.DataFrame({"s": nm}))
    q = con.execute("select q.s, dd, ee, k, max(case when c then b end) cb, max(case when c then a end) ca, max(case when not c then b end) pb, max(case when not c then a end) pa from q join nm using (s) where ee-dd between 1 and 4 and a > 0 group by 1,2,3,4 order by 1,2,3,4").df()
    lv = con.execute("select s, dd, w iv30 from cw join nm using (s)").df()
    P, M = [], []
    for s, g in q.groupby("s", sort=False):
        d = days(s)
        cl = dict(zip(d.dd, d.close))
        f = daily(d).merge(mk, on="dd").merge(lv[lv.s == s][["dd", "iv30"]], on="dd", how="left").set_index("dd")
        for (dd, ee), h in g.groupby(["dd", "ee"], sort=False):
            h = h.dropna()
            if dd not in cl or ee not in cl or dd not in f.index or len(h) < 5:
                continue
            k, cb, ca, pb, pa = h.k.values.astype(float), h.cb.values, h.ca.values, h.pb.values, h.pa.values
            j = int(np.argmin(np.abs((cb + ca - pb - pa) / 2)))
            x = k[j] + (cb[j] + ca[j] - pb[j] - pa[j]) / 2
            v = (cb[j] + ca[j] + pb[j] + pa[j]) / 2 / x * 1.2533
            if not 0.002 < v < .5 or abs(k[j] / x - 1) > .05:
                continue
            e = x * cl[ee] / cl[dd]
            sp = (ca[j] - cb[j] + pa[j] - pb[j]) / (ca[j] + cb[j] + pa[j] + pb[j])
            row = []
            near = [int(np.argmin(np.abs(k - x * np.exp(z * v)))) for z in Z]
            good = [abs(np.log(k[i] / x) - z * v) < .35 * v for i, z in zip(near, Z)]
            for a, y in ((ca, 1), (pa, -1)):
                for i, o in zip(near, good):
                    if not o or a[i] < .05:
                        row.append((np.nan, np.nan))
                        continue
                    w = max(y * (e - k[i]), 0)
                    cost = 100 * a[i] + FEE
                    row.append((((100 * max(w - .02, 0) - FEE) if w > .05 else 0) / cost - 1, cost))
            for y in (1, -1):
                for i, o in zip(near, good):
                    for t in (1, 2):
                        i2 = i - y * t                                         # يُحمى بالأبعد عكسَ الجهة: يربح كلَّه إن بقي السهمُ في جهة ‏k[i]
                        if not o or not 0 <= i2 < len(k):
                            row.append((np.nan, np.nan))
                            continue
                        H = abs(k[i] - k[i2])
                        if y > 0:                                             # صعود: يُباع بوتُ ‏k[i] ويُشترى الأدنى، أو كولُ الأدنى ويُباع كولُه — الأرخص
                            c1, c2 = H - (pb[i] - pa[i2]), ca[i2] - cb[i]
                            w = min(max(e - k[i2], 0), H)
                        else:
                            c1, c2 = H - (cb[i] - ca[i2]), pa[i2] - pb[i]
                            w = min(max(k[i2] - e, 0), H)
                        c0 = min(c1, c2)
                        if not .03 * H < c0 < H or H > .2 * x:
                            row.append((np.nan, np.nan))
                            continue
                        cost = 100 * c0 + FEE
                        out_ = FEE if .02 < w < H or c2 < c1 else 0           # إغلاقٌ حين يقع السعرُ بين العقدين أو كان الشراءُ بالدفع
                        row.append(((100 * w - out_) / cost - 1, cost))
            r = f.loc[dd]
            P.append(row)
            M.append([s, dd, ee - dd, x, v, sp, *[r[c] for c in f.columns], v / (r.rv20 * max(1, np.busday_count(np.datetime64(int(dd), "D"), np.datetime64(int(ee), "D"))) ** .5)])
    P = np.array(P, float)
    M = pd.DataFrame(M, columns=["s", "dd", "t", "x", "v", "sp", *f.columns, "ivrv"])
    np.savez_compressed(f"{out}/short_co{part}.npz", R=P[:, :, 0].astype("f4"), C=P[:, :, 1].astype("f4"))
    M.to_pickle(f"{out}/short_co{part}.pkl")
    print(len(M), "لقطة", M.s.nunique(), "اسماً", M.dd.nunique(), "يوماً", M.t.value_counts().to_dict())


def by_day(x, dd):
    """متوسّطُ كلّ يومٍ ثمّ ‏t على الأيّام — فالشركاتُ في اليوم الواحد ليست مستقلّة."""
    o = np.isfinite(x)
    if o.sum() < 40:
        return 0, np.nan, np.nan, np.nan
    s = pd.Series(x[o]).groupby(dd[o]).mean()
    return int(o.sum()), len(s), s.mean(), s.mean() / s.std() * len(s) ** .5


def load(out):
    Z_ = [np.load(p) for p in sorted(glob.glob(f"{out}/short_co*.npz"))]
    return np.vstack([z["R"] for z in Z_]).astype(float), np.vstack([z["C"] for z in Z_]).astype(float), pd.concat([pd.read_pickle(p) for p in sorted(glob.glob(f"{out}/short_co*.pkl"))], ignore_index=True)


def scan(out):
    R, C, M = load(out)
    dd, old = M.dd.values, M.dd.values < CUT
    for lab, m in (("كلُّ الشركات", ~M.s.isin(FUNDS).values), ("الأضيقُ فارقاً (≤8٪)", (~M.s.isin(FUNDS) & (M.sp <= .08)).values)):
        print(f"── {lab}: {m.sum()} لقطة")
        for j in range(len(SHAPES)):
            a, b = by_day(R[m & old, j], dd[m & old]), by_day(R[m & ~old, j], dd[m & ~old])
            if a[0] and b[0]:
                w = R[m, j]
                print(f"   {SHAPES[j]}: {100 * a[2]:+.0f}٪ (t {a[3]:.1f}) | {100 * b[2]:+.0f}٪ (t {b[3]:.1f}) · نجح {100 * np.mean(w[np.isfinite(w)] > 0):.0f}٪")


if __name__ == "__main__":
    build(sys.argv[2], sys.argv[3], *map(int, sys.argv[4:6])) if sys.argv[1] == "build" else scan(sys.argv[2])

"""مؤشّرُ المالك المركّب على السهم نفسِه ثمّ العقد (المالك 2026-12-24: «صفقات من رادار مؤشري المركب سواء كان التحليل على السهم نفسه ثم العقد»).

القاعدةُ هي قاعدةُ المؤشّر المجمَّدة (‏cvd_pair.signal) منقولةً إلى شمعة اليوم بلا ثابتٍ جديد: لونُ CVD D7M بهايكن آشي، ودلتا اليوم في جهته وقوّتُها مثلُ ونصفُ وسيطها،
وخمسٌ على الأقلّ صافيَ القراءات السبع (محورُ أمس، محورُ الأسبوع، متوسّطاتُ 20 و50 و200، وسعرُ خمسة أيّامٍ مضت، والسوقُ فوق متوسّطه 20). أخضر ⇐ كول وأحمر ⇐ بوت.
والعقودُ بأسعارٍ فعليّةٍ قرب الإغلاق منذ 2019: شراءٌ بسعر العرض وبيعٌ بسعر الطلب، وعمولةُ 2.29$ لكلّ أمر. وبجانبه كلُّ يومٍ بلا إشارة.
الأسعارُ من ‏post-no-preference/options على DoltHub، https://www.dolthub.com/repositories/post-no-preference/options (‏CC BY-SA 4.0).
    PYTHONPATH=<duckdb> python3 cvd_companies.py <q.db>
    PYTHONPATH=<duckdb> python3 cvd_companies.py <q.db> <مجلّد شموع الساعة>      القاعدةُ مجمَّدةً على شركاتٍ لم تُرَ: أوّلُ يومٍ أخضر، كولٌ فرقُه ≤5٪، يُباع غداً — ومعها لونُ الساعة عند الإغلاق
"""
import datetime as dt
import glob
import json
import os
import sys

import duckdb
import numpy as np
import pandas as pd

DB, HOURS = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None
from cvd_d7m import cvd, ema, ha_open  # noqa: E402 — يغيّر ‏sys.argv

HERE, FEE = os.path.dirname(os.path.abspath(__file__)), 2.29
FUNDS = {"DIA", "IWM", "QQQ", "SPY", "VIX", "VXN", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"}
SP = """select s,dd,arg_min(k+cm-pm,abs(cm-pm)) u from (select s,dd,ee,k,max(case when c then (a+b)/2 end) cm,max(case when not c then (a+b)/2 end) pm
 from z.q where a>0 and ee-dd between 5 and 40 and s in (select distinct s from g) group by 1,2,3,4 having cm is not null and pm is not null) group by 1,2"""


def days(name):
    r = json.load(open(os.path.join(HERE, "data", f"{name}.json")))["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    if not r.get("timestamp"):
        return pd.DataFrame()
    d = pd.DataFrame({"dd": [(dt.datetime.fromtimestamp(t, dt.timezone.utc).date() - dt.date(1970, 1, 1)).days for t in r["timestamp"]], **{k: q[k] for k in ("open", "high", "low", "close", "volume")}}).dropna()
    return d[(d.volume > 0)].drop_duplicates("dd").reset_index(drop=True)


def hours(name):
    """شموعُ الساعة وأيّامُها الكاملةُ وحدَها، ويومُها مجموعٌ منها."""
    r = json.load(open(os.path.join(HOURS, f"{name}.json")))["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    if not r.get("timestamp"):
        return pd.DataFrame(), pd.DataFrame()
    t = pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("America/New_York")
    h = pd.DataFrame({"dd": (t.tz_localize(None).normalize() - pd.Timestamp("1970-01-01")).days, "m": t.hour * 60 + t.minute, **{k: q[k] for k in ("open", "high", "low", "close", "volume")}}).dropna()
    h = h[(h.m >= 570) & (h.m < 960)]
    h = h[h.groupby("dd").m.transform("size") == 7].reset_index(drop=True)
    return h, h.groupby("dd").agg(open=("open", "first"), high=("high", "max"), low=("low", "min"), close=("close", "last"), volume=("volume", "sum")).reset_index()


def hour_color(h):
    """لونُ CVD على الساعة بهايكن آشي عند آخر شمعةٍ من اليوم — وهو لونُ شاشة المالك لحظةَ الإغلاق."""
    cum = cvd(h[["open", "high", "low", "close", "volume"]].to_numpy(float))
    op = np.r_[cum[0], cum[:-1]]
    hc = (op + cum) / 2
    return pd.Series(np.sign(hc - ha_open(op, hc)), h.dd.values).groupby(level=0).last()


def signal(d, mkt):
    """(اللون، قوّةُ الدلتا من وسيطها، صافي السبع) عند إغلاق كلّ يوم."""
    X = d[["open", "high", "low", "close", "volume"]].to_numpy(float)
    cum = cvd(X)
    dl = np.r_[cum[0], np.diff(cum)]
    op = np.r_[cum[0], cum[:-1]]
    hc = (op + cum) / 2
    col = np.sign(hc - ha_open(op, hc))
    z = dl / np.maximum(pd.Series(X[:, 4]).rolling(60, min_periods=20).median().shift().to_numpy(), 1)   # شمعةٌ واحدةٌ دلتاها من نصف حجمها إلى كلّه، فالقوّةُ في حجمها: على وسيط حجم السهم
    med = pd.Series(np.abs(z)).rolling(250, min_periods=120).median().shift().to_numpy()
    c = X[:, 3]
    piv = (d.high + d.low + d.close).shift().to_numpy() / 3
    wk = pd.Series((d.dd + 3) // 7)
    g = d.groupby(wk.values).agg(h=("high", "max"), l=("low", "min"), c=("close", "last")).shift()
    wp = wk.map((g.h + g.l + g.c) / 3).to_numpy()
    s = sum(np.nan_to_num(np.sign(x)) for x in (c - piv, c - wp, c - ema(c, 20), c - ema(c, 50), c - ema(c, 200), c - pd.Series(c).shift(5).to_numpy(), d.dd.map(mkt).to_numpy(float)))
    return col, np.sign(dl), np.abs(z) / med, s


def line(v, y0=2023):
    w = v.groupby("dd").r.mean()
    if len(w) < 25:
        return f"{len(v)} عقداً (قليل)"
    y = 1970 + w.index / 365.25
    return f"{len(v)} عقداً في {len(w)} يوماً · نجح {100 * (v.r > 0).mean():.0f}٪ · {100 * v.r.mean():+.1f}٪ · لليوم {100 * w.mean():+.1f}٪ (t {w.mean() / w.std() * len(w) ** .5:+.1f}) · قبل {y0} {100 * w[y < y0].mean():+.1f}٪ وبعده {100 * w[y >= y0].mean():+.1f}٪"


def main():
    m = days("SPY")
    mkt = dict(zip(m.dd, np.sign(m.close - m.close.rolling(20).mean())))
    cal = pd.DataFrame({"dd": m.dd, "i": np.arange(len(m))})
    out = []
    old = {os.path.basename(f)[:-5] for f in glob.glob(os.path.join(HERE, "data", "*.json"))}
    for f in sorted(glob.glob(os.path.join(HOURS or os.path.join(HERE, "data"), "*.json"))):
        n = os.path.basename(f)[:-5]
        if n in FUNDS or "_" in n or n == "IBIT":
            continue
        hb, d = hours(n) if HOURS else (None, days(n))
        if len(d) < 400:
            continue
        col, sz, st, s = signal(d, mkt)
        e = pd.DataFrame(dict(s=n, dd=d.dd, col=col, sz=sz, st=st, n7=s, **{f"f{h}": d.close.shift(-h) / d.close - 1 for h in (1, 2, 3, 5)}))
        ok = (e.col == e.sz) & (e.st >= 1.5) & (e.col * e.n7 >= 5)
        e["side"] = np.where(ok, e.col, 0)
        e["new"] = (e.side != 0) & (e.side != e.side.shift())
        e["unseen"], e["hc"] = n not in old, hour_color(hb).reindex(d.dd).to_numpy() if HOURS else np.nan
        out.append(e[e.dd >= 17900])
    g = pd.concat(out).dropna(subset=["st"])
    print(f"شركات {g.s.nunique()} · أيّامُ شركاتٍ {len(g):,} · أخضر {100 * (g.side > 0).mean():.1f}٪ أحمر {100 * (g.side < 0).mean():.1f}٪")
    print("══ السهمُ نفسُه: ما بعد الإشارة ناقصاً ما فعلته الشركاتُ كلُّها في الأيّام نفسِها")
    for h in (1, 2, 3, 5):
        x = g.dropna(subset=[f"f{h}"])
        a = x[f"f{h}"] - x.groupby("dd")[f"f{h}"].transform("mean")
        o = []
        for nm, k in (("أخضر", x.side > 0), ("أحمر", x.side < 0), ("أخضرُ أوّلَ يوم", (x.side > 0) & x.new), ("أحمرُ أوّلَ يوم", (x.side < 0) & x.new)):
            w = a[k].groupby(x.dd[k]).mean()
            o.append(f"{nm} {100 * w.mean():+.3f}٪ (t {w.mean() / w.std() * len(w) ** .5:+.1f})")
        print(f"  بعد {h} جلسة: " + " · ".join(o))
    c = duckdb.connect()
    c.execute(f"set threads=3; set memory_limit='5GB'; set enable_progress_bar=false; attach '{DB}' as z (read_only)")
    c.register("cal", cal)
    g["st"] = g.st.astype(float)
    c.register("g0", g[["s", "dd", "side", "new", "st", "unseen", "hc"]])
    c.execute("create temp table g as select * from g0")
    c.execute("create temp table sp as " + SP)
    c.execute("create temp table e as select q.*,sp.u,g.side,g.new,g.st,g.unseen,g.hc,(q.k/sp.u-1)*(case when q.c then 1 else -1 end) otm from z.q q join sp using(s,dd) join g using(s,dd) where q.a>0 and q.b>0 and q.ee-q.dd between 4 and 24 and abs(q.k/sp.u-1)<.12")
    if HOURS:
        for h in (1, 2):
            t = c.execute(f"""select e.*,x.b bx,x.a ax from e join cal a on a.dd=e.dd join cal b on b.i=a.i+{h} join z.q x on x.s=e.s and x.ee=e.ee and x.k=e.k and x.c=e.c and x.dd=b.dd
                where e.c and e.a between .5 and 2.4 and e.b>=.9*e.a and e.otm between -.01 and .06""").df()
            t["r"] = (100 * (t.bx - t.a) - 2 * FEE) / (100 * t.a)
            sig, tight = (t.side == 1) & t.new, t.b >= .95 * t.a
            for nm, u in (("لم تُرَ", t.unseen), ("رُئيت", ~t.unseen)):
                print(f"══ كولٌ يُباع بعد {h} · شركاتٌ {nm} ({t.s[u].nunique()})")
                for lb, k in (("كلُّ يومٍ بفرق ≤5٪", tight), ("القاعدةُ المجمَّدة: أوّلُ يومٍ أخضر بفرق ≤5٪", sig & tight), ("ومعها لونُ الساعة أخضر", sig & tight & (t.hc > 0)), ("أوّلُ يومٍ أخضر بفرق ≤10٪", sig), ("لونُ الساعة أخضرُ وحدَه بفرق ≤5٪", tight & (t.hc > 0)), ("لونُ الساعة أحمرُ بفرق ≤5٪", tight & (t.hc < 0))):
                    print(f"  {lb}: {line(t[k & u], 2026)}")
        return
    print("══ عقدٌ واحد: ثمنُه 50 إلى 240$ وفرقُه 10٪ فأقلّ")
    for h in (1, 2, 3):
        t = c.execute(f"""select e.*,x.b bx from e join cal a on a.dd=e.dd join cal b on b.i=a.i+{h} join z.q x on x.s=e.s and x.ee=e.ee and x.k=e.k and x.c=e.c and x.dd=b.dd
            where e.a between .5 and 2.4 and e.b>=.9*e.a and e.otm between -.01 and .06""").df()
        t["r"] = (100 * (t.bx - t.a) - 2 * FEE) / (100 * t.a)
        for call in (True, False):
            sd = 1 if call else -1
            v = t[t.c == call]
            print(f"  {'كول' if call else 'بوت'} يُباع بعد {h}: كلُّ يوم {line(v)}")
            for nm, k in (("بلونه", v.side == sd), ("بلونه أوّلَ يوم", (v.side == sd) & v.new), ("بعكس لونه", v.side == -sd)):
                print(f"      {nm}: {line(v[k])}")
    print("══ الكولُ أوّلَ يومٍ يخضرّ فيه المؤشّر: ما الذي ينقله من التعادل؟ (قطعٌ واحدٌ في كلّ مرّة)")
    for h in (1, 2):
        t = c.execute(f"""select e.*,x.b bx,x.a ax from e join cal a on a.dd=e.dd join cal b on b.i=a.i+{h} join z.q x on x.s=e.s and x.ee=e.ee and x.k=e.k and x.c=e.c and x.dd=b.dd
            where e.c and e.side=1 and e.new and e.a between .5 and 2.4 and e.b>=.9*e.a and e.otm between -.01 and .06""").df().merge(cal, on="dd").merge(pd.DataFrame({"dd": list(mkt), "mk": list(mkt.values())}), on="dd")
        t["r"] = (100 * (t.bx - t.a) - 2 * FEE) / (100 * t.a)
        t["r0"] = t.r
        q = t.st.quantile([1 / 3, 2 / 3]).tolist()
        dte = t.ee - t.dd
        for nm, k in (("كلُّه", t.a > 0), ("فرقٌ ≤5٪", t.b >= .95 * t.a), ("فرقٌ ≤3٪", t.b >= .97 * t.a), ("ثمنُه 150$ فأكثر", t.a >= 1.5), ("أقوى ثلث الدلتا", t.st >= q[1]), ("أضعفُ ثلثها", t.st < q[0]), ("السوقُ فوق متوسّطه", t.mk > 0), ("السوقُ تحته", t.mk < 0),
                      ("أجلٌ 4–9", dte <= 9), ("أجلٌ 10–24", dte >= 10), ("خارجَ السعر 0–2٪", t.otm.between(0, .02)), ("خارجَ السعر 2–6٪", t.otm > .02)):
            print(f"  بعد {h} · {nm}: {line(t[k])}")
        one = t.sort_values(["dd", "st", "otm"], ascending=[True, False, True]).groupby("dd").head(1)
        print(f"  بعد {h} · صفقةٌ واحدةٌ في اليوم من أقوى إشارة: {line(one)}")
        m = t.assign(r=(100 * ((t.bx + t.ax) / 2 - (t.a + t.b) / 2) - 2 * FEE) / (50 * (t.a + t.b)))
        print(f"  بعد {h} · لو نُفّذ في وسط العرض والطلب: {line(m)}")
    print("══ عقدان معاً حتى الانتهاء (4 إلى 9 أيّام): الأخضرُ يربح ما لم يهبط السهمُ دون الحدّ، والأحمرُ ما لم يصعد فوقه")
    t = c.execute("""select l.s,l.dd,l.ee,l.c,l.u,l.side,l.new,l.st,l.k k1,h.k k2,l.a-h.b cost,f.u ux from e l join e h on h.s=l.s and h.dd=l.dd and h.ee=l.ee and h.c=l.c and abs(h.k-l.k) between .9 and 5.1
        and ((l.c and h.k>l.k and h.k<l.u*.995 and h.k>l.u*.95) or (not l.c and h.k<l.k and h.k>l.u*1.005 and h.k<l.u*1.05)) join sp f on f.s=l.s and f.dd=l.ee where l.ee-l.dd between 4 and 9""").df()
    t["w"] = (t.k2 - t.k1).abs()
    t = t[(t.cost > .3 * t.w) & (t.cost < .97 * t.w) & (100 * t.cost < 245)]
    pay = np.where(t.c, np.clip(t.ux - t.k1, 0, t.w), np.clip(t.k1 - t.ux, 0, t.w))
    t["r"] = (100 * (pay - t.cost) - FEE) / (100 * t.cost)
    for call in (True, False):
        sd = 1 if call else -1
        v = t[t.c == call]
        print(f"  {'أخضر' if call else 'أحمر'}: كلُّ يوم {line(v)}")
        for nm, k in (("بلونه", v.side == sd), ("بلونه أوّلَ يوم", (v.side == sd) & v.new), ("بعكس لونه", v.side == -sd)):
            print(f"      {nm}: {line(v[k])}")


if __name__ == "__main__":
    main()

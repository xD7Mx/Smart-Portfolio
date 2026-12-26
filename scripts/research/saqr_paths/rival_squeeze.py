"""‏H226 — وصفةُ المنافس كما شرحها في صوره (المالك 2026-12-26: «أكمل البحث عن طريقة اختيار المنافس للأسهم»).

شاشتُه: شموعُ هايكن آشي، وتحتها انضغاطُ السعر بدرجاته (بولنجر داخل كيلتنر ×2 و×1.5 و×1) وأعمدةُ زخمه، وRSI وMFI وStochRSI والحجم. أُعيد بناؤها
فخرجت نقاطُ صورته لـCOIN يومَ 2026-08-04 (ثلاثٌ خضر ثمّ سوداوان ثمّ حمراوان) وألوانُ أعمدتها شمعةً بشمعة على الساعة. وما قاله عند الاختيار:
‏COIN «ليه توقّعته يرتفع»: انضغاطٌ يبدأ وعمودُه يعبر الصفر فوق منطقة طلب، والهدفُ المنطقةُ التالية ‎+12.8٪ · ‏ENPH «لو تحقّق الانفجار السعري سيصل 60–62، لذلك دخلته» ·
‏LULU «عند MFI 60 ممتاز فوق الخطّ الأصفر وعلى RSI» مع حجمٍ فوق المعتاد.

تُقاس على الساعة (2024–2026) واليوم (منذ 2019) بحركة السهم بعدها أمام حركته المعتادة، ثمّ بكولٍ رخيصٍ حقيقيّ (شراءٌ بالعرض وبيعٌ بالطلب).
الأسعارُ من ‏post-no-preference/options على DoltHub، https://www.dolthub.com/repositories/post-no-preference/options (‏CC BY-SA 4.0).
    PYTHONPATH=<duckdb> python3 rival_squeeze.py <q.db> <مجلّد شموع الساعة>
"""
import glob
import multiprocessing as mp
import os
import sys

DB, HR = sys.argv[1], sys.argv[2]
import duckdb                                                          # noqa: E402
import numpy as np                                                     # noqa: E402
import pandas as pd                                                    # noqa: E402

sys.argv = ["x", DB, HR]
import cvd_companies as K                                              # noqa: E402

sys.argv = ["x", DB, HR]
from ladder_out import CUT, RULES, out                                 # noqa: E402

N = 20


def ha(d):
    d = d.reset_index(drop=True)
    c = ((d.open + d.high + d.low + d.close) / 4).to_numpy()
    o = np.empty(len(d))
    o[0] = (d.open[0] + d.close[0]) / 2
    for i in range(1, len(d)):
        o[i] = (o[i - 1] + c[i - 1]) / 2
    return d.assign(open=o, close=c, high=np.maximum(d.high, np.maximum(o, c)), low=np.minimum(d.low, np.minimum(o, c)))


def line(s):
    """آخرُ نقطةٍ من خطّ الانحدار على عشرين شمعة."""
    x = np.arange(N) - (N - 1) / 2
    r = np.full(len(s), np.nan)
    r[N - 1:] = np.convolve(s.to_numpy(float), (1 / N + x * x[-1] / (x ** 2).sum())[::-1], "valid")
    return pd.Series(r, index=s.index)


def rma(s):
    return s.ewm(alpha=1 / 14, adjust=False).mean()


def screen(d):
    """شاشتُه: الانضغاط (0 لا · 1 أسود · 2 أحمر · 3 برتقاليّ) والعمود (‏A يصعد · B يهدأ · R ينزل · Y يتعافى) وRSI وMFI ومتوسّطاهما والحجم."""
    c, h, lo, p = d.close, d.high, d.low, d.close.shift()
    m, sd = c.rolling(N).mean(), 2 * c.rolling(N).std(ddof=0)
    r = pd.concat([h - lo, (h - p).abs(), (lo - p).abs()], axis=1).max(axis=1).rolling(N).mean()
    b = (c - ((h.rolling(N).max() + lo.rolling(N).min()) / 2 + m) / 2).dropna()
    mo = line(b).reindex(c.index)
    dl, tp = c.diff(), (h + lo + c) / 3
    rs = 100 - 100 / (1 + rma(dl.clip(lower=0)) / rma((-dl).clip(lower=0)))
    f = tp * d.volume
    mf = 100 - 100 / (1 + f.where(tp.diff() > 0, 0).rolling(14).sum() / f.where(tp.diff() < 0, 0).rolling(14).sum())
    return pd.DataFrame({"sq": np.where(sd < r, 3, np.where(sd < 1.5 * r, 2, np.where(sd < 2 * r, 1, 0))), "mo": mo,
                         "col": np.where(mo > 0, np.where(mo > mo.shift(), "A", "B"), np.where(mo < mo.shift(), "R", "Y")),
                         "rsi": rs, "rsm": rs.rolling(14).mean(), "mfi": mf, "mfm": mf.rolling(14).mean(), "rv": d.volume / d.volume.rolling(N).mean()}, index=d.index)


def marks(z):
    """شروطُه في كلّ شمعة."""
    on, a = z.sq > 0, z.col == "A"
    fresh = a & ~a.shift(3, fill_value=False)                          # صار سماويّاً في آخر ثلاث شموع كصورة COIN
    flow = (z.mfi >= 55) & (z.mfi > z.mfm) & (z.rsi > z.rsm)
    return pd.DataFrame({
        "انضغاطٌ وعمودٌ سماويٌّ جديد (COIN)": on & fresh,
        "ومعه عبر الصفرَ من تحته": on & fresh & (z.mo.shift(3) <= 0),
        "ومعه MFI وRSI فوق خطَّيهما (LULU)": on & fresh & flow,
        "ومعه حجمٌ فوق المعتاد": on & fresh & flow & (z.rv > 1),
        "انفجر إلى أعلى بعد انضغاط (ENPH)": ~on & on.shift(fill_value=False) & a,
        "انفجر ومعه MFI وRSI والحجم": ~on & on.shift(fill_value=False) & a & flow & (z.rv > 1),
        "يتعافى تحت الصفر بلا انضغاط (MU · LRCX)": ~on & (z.col == "Y") & (z.col.shift(3) == "R"),
    }, index=z.index)


def one(a):
    n, new, hourly = a
    h, d = K.hours(n) if hourly or new else (None, K.days(n))
    if len(d) < 300:
        return None
    b = h if hourly else d
    f = marks(screen(ha(b))).assign(dd=b.dd.to_numpy()).groupby("dd").last().reset_index()
    c, r = d.close, d.close.pct_change()
    up = d.high.rolling(60).max() / c - 1
    x = pd.DataFrame({"dd": d.dd, "s": n, "new": new, "room": up >= .08, "near": c / d.low.rolling(20).min() - 1 <= .06, **{f"r{k}": (c.shift(-k) / c - 1) / (r.rolling(60).std() * k ** .5) for k in (1, 3, 5)}})
    return x.iloc[120:].merge(f, on="dd")


def tstat(v, dd):
    w = pd.Series(v).groupby(dd).mean()
    return w.mean() / w.std() * len(w) ** .5 if len(w) > 9 else float("nan")


def main():
    old = {os.path.basename(f)[:-5] for f in glob.glob(os.path.join(K.HERE, "data", "*.json"))}
    a = [n for n in sorted(old - K.FUNDS) if "_" not in n]
    b = [os.path.basename(f)[:-5] for f in sorted(glob.glob(os.path.join(HR, "*.json")))]
    b = [n for n in b if n not in K.FUNDS and n != "IBIT"]
    m = K.days("SPY")
    c = duckdb.connect()
    c.execute(f"set threads=4; set memory_limit='8GB'; set enable_progress_bar=false; attach '{DB}' as z (read_only)")
    c.register("cal", pd.DataFrame({"dd": m.dd, "i": np.arange(len(m))}))
    with mp.Pool(4) as pool:
        for nm, jobs in (("الساعة", [(n, n not in old, True) for n in b]), ("اليوم", [(n, False, False) for n in a] + [(n, True, False) for n in b if n not in old])):
            g = pd.concat([x for x in pool.imap(one, jobs, 4) if x is not None])
            g = g[g.dd >= 17900].reset_index(drop=True)
            cols = [k for k in g if "(" in k or "ومعه" in k]
            cell = [~g.new & (g.dd < CUT), ~g.new & (g.dd >= CUT), g.new]
            print(f"\n══ {nm}: {g.s.nunique()} شركة، {g.dd.nunique()} جلسة · الخاناتُ: شركاتٌ حتى 2023 | هي بعدها | شركاتٌ جديدة")
            base = {k: g.groupby("dd")[f"r{k}"].transform("mean") for k in (1, 3, 5)}
            tests = [("كلُّ الأيّام", pd.Series(True, g.index))] + [(k, g[k]) for k in cols] + [("COIN كاملة: فوق منطقة طلبٍ والهدفُ 8٪ فأكثر", g[cols[0]] & g.room & g.near)]
            for k, w in tests:
                o = []
                for z in cell:
                    v = g[w & z]
                    o.append(f"{len(v)}: صعد {100 * (v.r3 > 0).mean():.0f}٪ " + " ".join(f"{(v[f'r{j}'] - base[j][v.index]).mean():+.2f}(t{tstat((v[f'r{j}'] - base[j][v.index]).to_numpy(), v.dd.to_numpy()):+.1f})" for j in (1, 3, 5)) if len(v) > 40 else f"{len(v)}")
                print(f"  {k} · " + " | ".join(o))
            c.register("g0", g[["s", "dd"]])
            c.execute("create or replace temp table g as select * from g0")
            c.execute("create or replace temp table sp as " + K.SP)
            t = c.execute("""with e as (select * from (select q.s,q.dd,q.ee,q.k,q.a,row_number() over (partition by q.s,q.dd order by abs(q.k/sp.u-1.05),q.ee) rn
                from z.q q join g using(s,dd) join sp using(s,dd) where q.c and q.a between .4 and 3.2 and q.b>=.88*q.a and q.ee-q.dd between 9 and 35 and q.k/sp.u between 1.0 and 1.12) where rn=1)
                select e.*,b.i-a.i h,x.b bx from e join cal a on a.dd=e.dd join cal b on b.i between a.i+1 and a.i+5 join z.q x on x.s=e.s and x.ee=e.ee and x.k=e.k and x.c and x.dd=b.dd""").df()
            p = t.pivot_table(index=["s", "dd", "ee", "k", "a"], columns="h", values="bx").reset_index().merge(g, on=["s", "dd"])
            p = p[p[5].notna()].reset_index(drop=True)
            P, ask = p[[1, 2, 3, 4, 5]].to_numpy(float), p.a.to_numpy(float)
            P = np.where(np.isnan(P), -1, P)
            cell = [~p.new & (p.dd < CUT), ~p.new & (p.dd >= CUT), p.new]
            print(f"  ── كولٌ حقيقيٌّ رخيص: {len(p)} عقداً (نجاحٌ٪ متوسّطٌ٪ t)")
            tests = [("كلُّ الأيّام", pd.Series(True, p.index))] + [(k, p[k]) for k in cols] + [("COIN كاملة", p[cols[0]] & p.room & p.near)]
            for k, w in tests:
                for r in ("الكلُّ عند +40٪", "الكلُّ عند ×2", "بلا هدف"):
                    v = out(P, ask, *RULES[r])
                    print(f"  {k} · {r}: " + " | ".join(f"{(w & z).sum()}ع {100 * (v[w & z] > 0).mean():.0f}٪ {v[w & z].mean():+.0f}٪ (t{tstat(v[w & z], p.dd[w & z].to_numpy()):+.1f})" if (w & z).sum() > 24 else f"{(w & z).sum()}ع" for z in cell))


if __name__ == "__main__":
    main()

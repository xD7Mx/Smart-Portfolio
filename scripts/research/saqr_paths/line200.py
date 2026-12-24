"""شروطُ المالك (2026-12-24): «اوجد له شروط ناجحة مثلا كخط ال200… وتحته نستهدف البوت واعلاه الكول او مثلا الاطار الاسبوعي للسهم وتحليل الشارت للمؤشر».

كلُّ شرطٍ يُقرأ في الجهتين: معه كولٌ وعكسُه بوت. وتُجرَّب الشروطُ فرادى ومثنى وثلاثاً على عقود الشركات بأسعارها الفعليّة (شراءٌ بالعرض وبيعٌ بالطلب، فرقٌ ≤5٪، عمولةُ 2.29$ لكلّ أمر):
البحثُ على شركاتٍ حتى نهاية 2023 وحدَها، ثمّ أفضلُه على الشركات نفسِها بعدها، ثمّ على شركاتٍ لم تدخل البحث قطّ. فما ربح في الثلاثة يُعتدّ به، وما سقط في واحدٍ يُترك.
الأسعارُ من ‏post-no-preference/options على DoltHub، https://www.dolthub.com/repositories/post-no-preference/options (‏CC BY-SA 4.0).
    PYTHONPATH=<duckdb> python3 line200.py <q.db> <مجلّد شموع الساعة للشركات الجديدة>
"""
import glob
import itertools
import os
import sys

DB, HR = sys.argv[1], sys.argv[2]
import duckdb                                                          # noqa: E402
import numpy as np                                                     # noqa: E402
import pandas as pd                                                    # noqa: E402

sys.argv = ["x", DB, HR]
import cvd_companies as K                                              # noqa: E402
import rsi_trend as RT                                                 # noqa: E402

FEE, CUT = 2.29, (np.datetime64("2024-01-01") - np.datetime64("1970-01-01")).astype(int)
NAMES = {"T200": "خطُّ 200", "T50": "خطُّ 50", "WH": "هايكن آشي الأسبوع", "WC": "CVD الأسبوع", "WP": "محورُ الأسبوع", "DC": "CVD اليوم", "DH": "هايكن آشي اليوم", "BO": "اختراقُ 20 يوماً", "PB": "تراجعٌ خمسةَ أيّامٍ عكسَ الجهة",
         "V": "دلتا قويّة", "M200": "السوقُ وخطُّ 200", "MW": "هايكن آشي أسبوع السوق", "MC": "CVD السوق"}


def weekly(d, x):
    """لونُ هايكن آشي لأسبوعٍ لم يكتمل كما يُرى في الشارت عند إغلاق كلّ يوم — ‏x: شموعُه (افتتاح، أعلى، أدنى، إغلاق)."""
    wk, out, ho, prev = ((d.dd + 3) // 7).to_numpy(), np.zeros(len(d)), None, None
    cur = None
    for i in range(len(d)):
        o, h, lo, c = x[i]
        if i == 0 or wk[i] != wk[i - 1]:
            if cur:
                hc = sum(cur) / 4
                ho = (cur[0] + cur[3]) / 2 if ho is None else ho
                ho, prev = (ho + hc) / 2, hc
            cur = [o, h, lo, c]
        else:
            cur = [cur[0], max(cur[1], h), min(cur[2], lo), c]
        hc = sum(cur) / 4
        out[i] = 0 if ho is None else np.sign(hc - ho)
    return out


def flags(d):
    X = d[["open", "high", "low", "close", "volume"]].to_numpy(float)
    c, cum = X[:, 3], K.cvd(X)
    dl, op = np.r_[cum[0], np.diff(cum)], np.r_[cum[0], cum[:-1]]
    q = np.stack([op, np.maximum(op, cum), np.minimum(op, cum), cum], 1)
    hc, pc = (op + cum) / 2, X[:, :4].mean(1)
    wk = pd.Series((d.dd + 3) // 7)
    g = d.groupby(wk.values).agg(h=("high", "max"), l=("low", "min"), c=("close", "last")).shift()
    hi, lo = pd.Series(X[:, 1]).rolling(20).max().shift().to_numpy(), pd.Series(X[:, 2]).rolling(20).min().shift().to_numpy()
    st = np.abs(dl) / pd.Series(np.abs(dl)).rolling(120, min_periods=60).median().shift().to_numpy()
    f = {"T200": np.sign(c - K.ema(c, 200)), "T50": np.sign(c - K.ema(c, 50)), "WH": weekly(d, X[:, :4]), "WC": weekly(d, q), "WP": np.sign(c - wk.map((g.h + g.l + g.c) / 3).to_numpy()), "DC": np.sign(hc - K.ha_open(op, hc)),
         "DH": np.sign(pc - K.ha_open(X[:, 0], pc)), "BO": np.where(c > hi, 1, np.where(c < lo, -1, 0)), "PB": -np.sign(c - pd.Series(c).shift(5).to_numpy()), "V": np.where(st >= 1.5, np.sign(dl), 0)}
    f.update(RT.read(X[:, 1], X[:, 2], c, f["T50"])[0])
    f = pd.DataFrame(f).fillna(0)
    f["dd"] = d.dd.to_numpy()
    f.loc[:199, list(NAMES)[:10] + list(RT.NAMES)] = 0                                   # خطُّ 200 لا يُقرأ قبل اكتماله
    return f


def stat(r, dd):
    if len(r) < 40:
        return None
    z = np.bincount(dd - 17000, r)
    k = np.bincount(dd - 17000)
    w = z[k > 0] / k[k > 0]
    u = w
    return None if len(u) < 25 else (len(r), len(u), (r > 0).mean(), r.mean(), w.mean(), w.mean() / w.std() * len(u) ** .5)


def say(z):
    return "قليل" if z is None else f"{z[0]} عقداً في {z[1]} يوماً نجح {100 * z[2]:.0f}٪ {100 * z[3]:+.1f}٪ لليوم {100 * z[4]:+.1f}٪ (t {z[5]:+.1f})"


def main():
    m = K.days("SPY")
    mf = flags(m)[["dd", "T200", "WH", "DC"]].rename(columns={"T200": "M200", "WH": "MW", "DC": "MC"})
    cal = pd.DataFrame({"dd": m.dd, "i": np.arange(len(m))})
    old, out = {os.path.basename(f)[:-5] for f in glob.glob(os.path.join(K.HERE, "data", "*.json"))}, []
    for n in sorted(old - K.FUNDS):
        d = K.days(n) if "_" not in n else pd.DataFrame()
        if len(d) > 400:
            out.append(flags(d).assign(s=n, new=False))
    for f in sorted(glob.glob(os.path.join(HR, "*.json"))):
        n = os.path.basename(f)[:-5]
        if n in old or n in K.FUNDS or n == "IBIT":
            continue
        d = K.hours(n)[1]
        if len(d) > 400:
            out.append(flags(d).assign(s=n, new=True))
    g = pd.concat(out).merge(mf, on="dd", how="left").fillna(0)
    g = g[g.dd >= 17900]
    c = duckdb.connect()
    c.execute(f"set threads=3; set memory_limit='5GB'; set enable_progress_bar=false; attach '{DB}' as z (read_only)")
    c.register("cal", cal)
    c.register("g0", g)
    c.execute("create temp table g as select * from g0")
    c.execute("create temp table sp as " + K.SP)
    # عقدٌ واحدٌ لكلّ سهمٍ وجهةٍ ومدّةٍ في اليوم: أضيقُها فرقاً
    c.execute("""create temp table e as select * from (select q.s,q.dd,q.ee,q.k,q.c,q.a,q.b,case when q.ee-q.dd<=24 then 0 else 1 end cl,
        row_number() over (partition by q.s,q.dd,q.c,(q.ee-q.dd<=24) order by q.b/q.a desc,abs(q.k/sp.u-1)) rn from z.q q join sp using(s,dd)
        where q.a between .5 and 2.4 and q.b>=.95*q.a and q.ee-q.dd between 8 and 60 and (q.k/sp.u-1)*(case when q.c then 1 else -1 end) between -.02 and .08) where rn=1""")
    WITH = os.environ.get("RSI")                                       # ‏RSI=1: كلُّ شكلٍ فيه قراءةٌ واحدةٌ على الأقلّ من RSI
    NAMES.update(RT.NAMES if WITH else {})
    OPP = -1 if os.environ.get("OPP") else 1                           # ‏OPP=1: السهمُ على عكس الجهة (كولٌ على سهمٍ أحمر) والسوقُ معها — كما ظهر في تنبيهات الرادار
    keys, best = list(NAMES), []
    subs = [x for r in (1, 2, 3) for x in itertools.combinations(keys, r) if not WITH or set(x) & set(RT.NAMES)]
    tested, T = 0, {}
    for h in (1, 3, 5, 10):
        t = c.execute(f"""select * from (select e.*,x.b bx,row_number() over (partition by e.s,e.dd,e.ee,e.k,e.c order by b.i) r2 from e join cal a on a.dd=e.dd join cal b on b.i between a.i+{h} and a.i+{h}+2
            join z.q x on x.s=e.s and x.ee=e.ee and x.k=e.k and x.c=e.c and x.dd=b.dd) where r2=1""").df().merge(g, on=["s", "dd"])
        t["r"] = (100 * (t.bx - t.a) - 2 * FEE) / (100 * t.a)
        for cl in (0, 1):
            for call in (True, False):
                v = t[(t.cl == cl) & (t.c == call)]
                sd = 1 if call else -1
                F, r, dd = {k: (v[k].to_numpy() == (sd * OPP if k[0] != "M" else sd)) for k in keys}, v.r.to_numpy(), v.dd.to_numpy()
                new = v.new.to_numpy(bool)
                a, b = ~new & (dd < CUT), ~new & (dd >= CUT)
                T[h, cl, call] = (F, r, dd, a, b, new)
                print(f"— {'كول' if call else 'بوت'} {'أسبوعان إلى ثلاثة' if cl == 0 else 'شهرٌ إلى شهرين'} يُباع بعد {h}: كلُّ يوم | حتى 2023 {say(stat(r[a], dd[a]))} | بعدها {say(stat(r[b], dd[b]))} | جديدة {say(stat(r[new], dd[new]))}")
                for x in subs:
                    k = np.logical_and.reduce([F[j] for j in x])
                    z = stat(r[k & a], dd[k & a])
                    tested += 1
                    if z and z[1] >= 40:
                        best.append((z[5], z[4], h, cl, call, x, z))
    print(f"══ جُرّب {tested} شكلاً حتى نهاية 2023. أفضلُ عشرين، وما فعلته بعدها:")
    good = 0
    best.sort(key=lambda q: -q[0])
    for tv, _, h, cl, call, x, z in best[:20]:
        F, r, dd, a, b, new = T[h, cl, call]
        k = np.logical_and.reduce([F[j] for j in x])
        z2, z3 = stat(r[k & b], dd[k & b]), stat(r[k & new], dd[k & new])
        ok = bool(z2 and z3 and z2[4] > 0 and z3[4] > 0)
        good += ok
        print(f"{'✔' if ok else ' '} {'كول' if call else 'بوت'} {'قصير' if cl == 0 else 'طويل'} بعد {h} · {' + '.join(NAMES[j] for j in x)}: {say(z)} ⇒ بعدها {say(z2)} ⇒ جديدة {say(z3)}")
    if WITH:
        print("══ كلُّ قراءةٍ وحدَها ومع الترند")
        for h, cl in ((1, 0), (3, 0), (5, 1), (10, 1)):
            for call in (True, False):
                F, r, dd, a, b, new = T[h, cl, call]
                for x in [(j,) for j in RT.NAMES] + [("DR", "WH"), ("DR", "T200"), ("DH2", "WH"), ("RP", "WH"), ("RB", "T200"), ("R50", "RT", "T50")]:
                    k = np.logical_and.reduce([F[j] for j in x])
                    zs = [stat(r[k & q], dd[k & q]) for q in (a, b, new)]
                    print(f"  {'كول' if call else 'بوت'} {'قصير' if cl == 0 else 'طويل'} بعد {h} · {' + '.join(NAMES[j] for j in x)}: " + " | ".join("—" if z is None else f"{z[0]}ع {100 * z[2]:.0f}٪ {100 * z[3]:+.1f}٪ (t {z[5]:+.1f})" for z in zs))
        return
    print("══ شروطُ المالك كما قالها، منفردةً ومعاً، على كلّ ما بعد 2023")
    for h, cl in ((1, 0), (5, 1), (10, 1)):
        for call in (True, False):
            F, r, dd, a, b, new = T[h, cl, call]
            for x in (("T200",), ("T200", "WH"), ("T200", "WH", "MW"), ("T200", "WC", "DC"), ("T200", "M200", "MC")):
                k = np.logical_and.reduce([F[j] for j in x])
                print(f"  {'كول' if call else 'بوت'} {'قصير' if cl == 0 else 'طويل'} بعد {h} · {' + '.join(NAMES[j] for j in x)}: حتى 2023 {say(stat(r[k & a], dd[k & a]))} | بعدها {say(stat(r[k & b], dd[k & b]))} | جديدة {say(stat(r[k & new], dd[k & new]))}")


if __name__ == "__main__":
    main()

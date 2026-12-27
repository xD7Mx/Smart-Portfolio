"""‏H250 — الحيتانُ في كلّ شركة: تداولُها خارج المنصّات يوماً بيوم من ملفّات ‏FINRA الرسميّة (2018-08 إلى 2026-12).

حين يشتري الكبيرُ خارج المنصّة يبيعه صانعُ السوق على المكشوف، فنصيبُ المكشوف من التداول المخفيّ أثرُ الشراء — وهي فكرةُ ‏DIX نفسُها منقولةً إلى السهم.
ومعه انضغاطُ السعر وانفجارُه كما في مؤشّر المنافس (‏rival_squeeze.py): الحيتانُ والانضغاطُ معاً في الشركة نفسِها.
القراءاتُ لكلّ سهمٍ أمام ماضيه وحدَه (60 جلسة): نصيبُ الشراء، وحجمُ التداول المخفيّ، وهما معاً والسهمُ هابطٌ أو صاعد. ويُنشر الملفُّ مساءَ يومه، فالدخولُ عند إغلاق الجلسة التالية.
أسعارُ العقود من ‏post-no-preference/options على DoltHub، https://www.dolthub.com/repositories/post-no-preference/options (‏CC BY-SA 4.0).
    PYTHONPATH=<duckdb> python3 whale_dark.py <q.db> <مجلّد شموع الساعة> <ملفّ finra_get.py>
"""
import os
import sys

DB, HR, FI = sys.argv[1:4]
sys.argv = ["x", DB, HR]
import duckdb                                                          # noqa: E402
import numpy as np                                                     # noqa: E402
import pandas as pd                                                    # noqa: E402

sys.argv = ["x", DB, HR]
import rival_signal as S                                               # noqa: E402
import rival_squeeze as Q                                              # noqa: E402

K, CUT, RULES, out = S.K, S.CUT, S.RULES, S.out


def table():
    f = pd.read_csv(FI, header=None, names=["d", "s", "sh", "tv"], dtype={"d": str}, keep_default_na=False)
    f["dd"] = (pd.to_datetime(f.d) - pd.Timestamp("1970-01-01")).dt.days
    f = f.groupby(["s", "dd"])[["sh", "tv"]].sum().reset_index()
    by, r = {k: g for k, g in f.groupby("s")}, []
    for nm, new in S.names().items():
        if nm not in by:
            continue
        d = (K.hours(nm)[1] if new else K.days(nm)).reset_index(drop=True)
        if len(d) < 200:
            continue
        d = d.merge(by[nm][["dd", "sh", "tv"]], on="dd", how="left")
        d = d[d.dd >= 17740].reset_index(drop=True)
        if d.tv.notna().sum() < 150:
            continue
        x, w = d.sh / d.tv.clip(lower=1), 60
        z = lambda a: (a - a.shift().rolling(w, min_periods=40).mean()) / a.shift().rolling(w, min_periods=40).std()        # noqa: E731
        c, scr = d.close, Q.screen(Q.ha(d))
        sq, a = scr.sq > 0, scr.col == "A"
        fresh = a & ~a.shift(3, fill_value=False)
        out_ = ~sq & sq.shift(fill_value=False) & a
        e = pd.DataFrame({"s": nm, "new": new, "dd": d.dd, "buy": z(x), "buy5": z(x.rolling(5).mean()), "vol": z(np.log(d.tv.clip(lower=1))), "lit": z(d.tv / d.volume), "mv": c / c.shift() - 1, "mv5": c / c.shift(5) - 1})
        e.iloc[:, 3:] = e.iloc[:, 3:].shift()                                # المنشورُ مساءَ أمس يُقرأ اليوم
        e["sq"], e["go"], e["base"] = sq & fresh, out_ | out_.shift(fill_value=False), (c <= 1.06 * d.low.rolling(20).min()) & (c > d.open)
        for k in (1, 5, 10):
            e[f"f{k}"] = c.shift(-k) / c - 1
        r.append(e)
    t = pd.concat(r, ignore_index=True)
    m = t.groupby(["dd", "new"])[["f1", "f5", "f10"]].transform("mean")
    for k in (1, 5, 10):
        t[f"x{k}"] = t[f"f{k}"] - m[f"f{k}"]
    return t


def kinds(t):
    return {"شراءٌ كبير (فوق انحرافين)": t.buy >= 2, "شراءٌ كبيرٌ وحجمٌ كبير": (t.buy >= 1.5) & (t.vol >= 1.5), "أسبوعُ شراء": t.buy5 >= 2, "شراءٌ كبيرٌ والسهمُ هبط 3٪": (t.buy >= 1.5) & (t.mv <= -.03),
            "شراءٌ وحجمٌ والسهمُ هبط 3٪": (t.buy >= 1) & (t.vol >= 1.5) & (t.mv <= -.03), "أسبوعُ شراءٍ والسهمُ هبط 8٪": (t.buy5 >= 1.5) & (t.mv5 <= -.08), "شراءٌ وحجمٌ والسهمُ صعد 3٪": (t.buy >= 1) & (t.vol >= 1.5) & (t.mv >= .03),
            "حجمٌ مخفيٌّ كبيرٌ بلا حركة": (t.vol >= 2) & (t.mv.abs() < .01), "نصيبُ المخفيّ من التداول كبير": t.lit >= 2, "بيعٌ كبير (دون انحرافين)": t.buy <= -2, "بيعٌ وحجمٌ والسهمُ صعد 3٪": (t.buy <= -1) & (t.vol >= 1.5) & (t.mv >= .03),
            "أسبوعُ بيع": t.buy5 <= -2,
            "انضغاطٌ وعمودٌ سماويٌّ جديد وحدَه": t.sq, "انضغاطٌ وشراءُ الحيتان": t.sq & ((t.buy >= 1) | (t.buy5 >= 1)), "انضغاطٌ وشراءٌ قويّ": t.sq & ((t.buy >= 2) | (t.buy5 >= 2)),
            "انفجارٌ إلى أعلى وحدَه": t.go, "انفجارٌ وشراءُ الحيتان": t.go & ((t.buy >= 1) | (t.buy5 >= 1)), "انفجارٌ وشراءٌ وحجمٌ مخفيٌّ كبير": t.go & (t.buy >= .5) & (t.vol >= 1),
            "قاعٌ وشمعةٌ خضراء وحدَهما (تفاؤل)": t.base, "قاعٌ وشمعةٌ خضراء وشراءُ الحيتان": t.base & ((t.buy >= 1.5) | (t.buy5 >= 1.5)), "وحجمٌ مخفيٌّ كبير": t.base & (t.buy >= 1) & (t.vol >= 1)}


def main():
    t = table()
    print(f"{len(t)} يوماً لـ{t.s.nunique()} شركة · الأعمدة حتى 2023 | بعدها | شركاتٌ لم تدخل بحثاً قبله")
    cells = (~t.new & (t.dd < CUT), ~t.new & (t.dd >= CUT), t.new)
    print("══ السهمُ نفسُه بعد 1 و5 و10 جلسات، زيادةً على شركات اليوم نفسِه (‏t بالأيّام)")
    for nm, u in kinds(t).items():
        o = []
        for z in cells:
            q, b = t[u & z], []
            for k in (1, 5, 10):
                y = q.groupby("dd")[f"x{k}"].mean().dropna()
                b.append(f"{100 * y.mean():+.2f}٪ t{y.mean() / y.std() * len(y) ** .5:+.1f}" if len(y) > 20 else "—")
            o.append(f"{len(q)}: " + " · ".join(b))
        print(f"  {nm}: " + " | ".join(o))
    m = K.days("SPY")
    c = duckdb.connect()
    c.execute(f"set threads=4; set memory_limit='7GB'; set temp_directory=''; set enable_progress_bar=false; attach '{DB}' as z (read_only)")
    c.register("cal", pd.DataFrame({"dd": m.dd, "i": np.arange(len(m))}))
    kk = kinds(t)
    hit = np.any(list(kk.values()), 0) & (t.dd >= 17900).to_numpy()
    c.register("g0", t.loc[hit, ["s", "dd"]].drop_duplicates())
    c.execute("create temp table g as select * from g0")
    c.execute("create temp table sp as " + K.SP)
    for s, mid, lo, hi in ((1, 1.05, 1.0, 1.14), (-1, .95, .86, 1.0)):
        H, w = int(os.environ.get("HOLD", 5)), "true" if s > 0 else "false"
        e = []
        for d0 in range(17850, int(t.dd.max()) + 1, 180):                    # نصفُ سنةٍ في كلّ مرّةٍ لضيق الذاكرة
            c.execute(f"""create or replace temp table ch as select * from (select q.s,q.dd,q.ee,q.k,q.a,row_number() over (partition by q.s,q.dd order by abs(q.k/sp.u-{mid}),q.ee) rn
                from (select s,dd,ee,k,a from z.q where dd between {d0} and {d0 + 179} and c={w} and a between .4 and 6 and b>=.85*a and ee-dd between {H + 4} and {6 * H + 8}) q
                join g using(s,dd) join sp using(s,dd) where q.k/sp.u between {lo} and {hi}) where rn=1""")
            e.append(c.execute(f"""select ch.*,b.i-a.i h,x.b bx from (select s,dd,ee,k,b from z.q where dd between {d0} and {d0 + 200} and c={w}) x
                join ch on x.s=ch.s and x.ee=ch.ee and x.k=ch.k join cal a on a.dd=ch.dd join cal b on b.dd=x.dd where b.i between a.i+1 and a.i+{H}""").df())
        e = pd.concat(e)
        p = e.pivot_table(index=["s", "dd", "ee", "k", "a"], columns="h", values="bx").reset_index()
        p = p[p[H].notna()].merge(t, on=["s", "dd"]).reset_index(drop=True)
        P, a = np.nan_to_num(p[list(range(1, H + 1))].to_numpy(float), nan=-1.), p.a.to_numpy(float)
        print(f"══ {'كول' if s > 0 else 'بوت'} يُشترى بالعرض عند إغلاق الجلسة التالية ويُباع بالطلب خلال {H} جلسات ({len(p)} عقداً)")
        for nm, u in kinds(p).items():
            b = []
            for rule in ("الكلُّ عند +40٪", "الكلُّ عند ×2"):
                v, o = out(P, a, *RULES[rule]), []
                for z in (~p.new & (p.dd < CUT), ~p.new & (p.dd >= CUT), p.new):
                    i = np.where(u & z)[0]
                    y = pd.Series(v[i]).groupby(p.dd.to_numpy()[i]).mean()
                    o.append(f"{len(i)}ع {100 * (v[i] > 0).mean():.0f}٪ {v[i].mean():+.0f}٪ t{y.mean() / y.std() * len(y) ** .5:+.1f}" if len(i) > 24 else f"{len(i)}ع")
                b.append(f"{rule}: " + " | ".join(o))
            print(f"  {nm} · " + " ⟵ ".join(b))


if __name__ == "__main__":
    main()

"""‏H186 — شكلُ أسهم المنافس الخمسة لحظةَ شرائه (2026-12-24): سهمٌ ساقطٌ من قمّته وتحت خطّيه، قفز يوماً قفزةً كبيرةً قبل أيّام، ثمّ استراح ⇐ كولٌ رخيصٌ قريبُ الأجل.

كولٌ واحدٌ لكلّ سهمٍ في اليوم بأسعارٍ فعليّة (شراءٌ بالعرض وبيعٌ بالطلب قرب الإغلاق، والعمولةُ للأمرين)، ثمّ يُباع بعد أيّام، أو متى بلغ هدفَه عند إغلاق يوم.
الضبطُ على شركاتٍ حتى نهاية 2023، ثمّ الشركاتُ نفسُها بعدها، ثمّ شركاتٌ لم تدخل البحث. وتُقاس بجانبها الأسهمُ الساقطةُ بلا قفزة، وكلُّ الأيّام.
الأسعارُ من ‏post-no-preference/options على DoltHub، https://www.dolthub.com/repositories/post-no-preference/options (‏CC BY-SA 4.0).
    PYTHONPATH=<duckdb> python3 fallen_bounce.py <q.db> <مجلّد شموع الساعة>
"""
import glob
import os
import sys

DB, HR = sys.argv[1], sys.argv[2]
import duckdb                                                          # noqa: E402
import numpy as np                                                     # noqa: E402
import pandas as pd                                                    # noqa: E402

sys.argv = ["x", DB, HR]
import cvd_companies as K                                              # noqa: E402

FEE, CUT = 2.29, 19723                                                 # ‏2024-01-01


def shape(d):
    c, r = d.close, d.close.pct_change()
    return pd.DataFrame({"dd": d.dd, "fall": c / d.high.rolling(60).max() - 1, "jump": r.shift().rolling(4).max(), "rest": r, "below": (c < c.rolling(50).mean()) & (c < c.rolling(200, min_periods=120).mean()),
                         "r5": c / c.shift(5) - 1}).iloc[120:]


def stat(r, dd):
    if len(r) < 25:
        return f"{len(r)}ع"
    w = pd.Series(r).groupby(dd).mean()
    return f"{len(r)}ع {len(w)}ي {100 * (r > 0).mean():.0f}٪ {100 * r.mean():+.0f}٪ يوم{100 * w.mean():+.0f} (t {w.mean() / w.std() * len(w) ** .5:+.1f})"


def main():
    old = {os.path.basename(f)[:-5] for f in glob.glob(os.path.join(K.HERE, "data", "*.json"))}
    m, out = K.days("SPY"), []
    for n in sorted(old - K.FUNDS):
        d = K.days(n) if "_" not in n else pd.DataFrame()
        if len(d) > 400:
            out.append(shape(d).assign(s=n, new=False))
    for f in sorted(glob.glob(os.path.join(HR, "*.json"))):
        n = os.path.basename(f)[:-5]
        if n not in old and n not in K.FUNDS and n != "IBIT" and len(d := K.hours(n)[1]) > 300:
            out.append(shape(d).assign(s=n, new=True))
    mc = m.close
    mk = pd.DataFrame({"dd": m.dd, "mb": (mc / mc.rolling(5).min() - 1 >= .025) & (mc.rolling(5).min() / m.high.rolling(60).max() - 1 <= -.05)})   # السوقُ نفسُه سقط 5٪ ثمّ ارتدّ 2.5٪ في أسبوع
    g = pd.concat(out).merge(mk, on="dd", how="left").fillna({"mb": False})
    g = g[(g.dd >= 17900) & (g.fall <= -.12)]
    c = duckdb.connect()
    c.execute(f"set threads=1; set memory_limit='4GB'; set enable_progress_bar=false; attach '{DB}' as z (read_only)")
    c.register("cal", pd.DataFrame({"dd": m.dd, "i": np.arange(len(m))}))
    c.register("g0", g)
    c.execute("create temp table g as select * from g0")
    c.execute("create temp table sp as " + K.SP)
    c.execute("""create temp table e as select * from (select q.s,q.dd,q.ee,q.k,q.a,q.b,case when q.ee-q.dd<=16 then 0 else 1 end cl,
        row_number() over (partition by q.s,q.dd,(q.ee-q.dd<=16) order by abs(q.k/sp.u-1.05)) rn from z.q q join g using(s,dd) join sp using(s,dd)
        where q.c and q.a between .4 and 3.2 and q.b>=.88*q.a and q.ee-q.dd between 5 and 45 and q.k/sp.u between 1.0 and 1.12) where rn=1""")
    t = c.execute("""select e.*,b.i-a.i h,x.b bx from e join cal a on a.dd=e.dd join cal b on b.i between a.i+1 and a.i+7 join z.q x on x.s=e.s and x.ee=e.ee and x.k=e.k and x.c and x.dd=b.dd""").df()
    p = t.pivot_table(index=["s", "dd", "ee", "k", "a", "cl"], columns="h", values="bx").reset_index().merge(g, on=["s", "dd"])
    net = lambda b: (100 * (b - p.a) - 2 * FEE) / (100 * p.a)          # noqa: E731
    R = {}
    for h in (1, 2, 3, 5):
        R[f"بعد {h}"] = p[[x for x in range(h, min(h + 3, 8)) if x in p]].bfill(axis=1).iloc[:, 0]
    for tp in (1.5, 2.0):                                              # بلغه إغلاقُ يومٍ بسعر الطلب، وإلا بِيع في الخامس
        q = p[[1, 2, 3, 4, 5]]
        R[f"هدف +{100 * (tp - 1):.0f}٪ أو 5"] = q.where(q.ge(tp * p.a, axis=0)).bfill(axis=1).iloc[:, 0].fillna(R["بعد 5"]).where(R["بعد 5"].notna())   # ومن غاب سعرُ خامسه يُترك ولو بلغ الهدف: عدُّه يُبقي الرابحَ ويُسقط الخاسر
    s1, s2, s3 = ~p.new & (p.dd < CUT), ~p.new & (p.dd >= CUT), p.new
    print(f"عقود: {len(p)} · الخاناتُ الثلاث: شركاتٌ حتى 2023 | هي بعدها | شركاتٌ جديدة")
    for cl in (0, 1):
        print(f"══ {'أجلُه أسبوعان فأقلّ' if cl == 0 else 'أسبوعان إلى ستّة'}")
        fb = lambda f, j, r: (p.fall <= -f) & (p.jump >= j) & p.below & ((p["rest"] < .015) | (not r))   # noqa: E731
        for nm, k in (("كلُّ سهمٍ ساقطٍ 15٪", p.fall <= -.15), ("سقط 15٪ وقفز 7٪ ثمّ استراح (شكلُ المنافس)", fb(.15, .07, 1)), ("سقط 15٪ وقفز 5٪ ثمّ استراح", fb(.15, .05, 1)), ("سقط 30٪ وقفز 5٪ ثمّ استراح", fb(.30, .05, 1)),
                      ("السوقُ ارتدّ والسهمُ ساقط", (p.fall <= -.15) & p.mb), ("السوقُ ارتدّ وشكلُ المنافس 5٪", fb(.15, .05, 1) & p.mb), ("السوقُ ارتدّ وشكلُ المنافس 7٪", fb(.15, .07, 1) & p.mb), ("السوقُ ارتدّ والسهمُ ساقطٌ 30٪", (p.fall <= -.30) & p.mb)):
            k = k.copy()
            k &= p.cl == cl
            for e, b in R.items():
                v = k & b.notna()
                print(f"  {nm} · {e}: " + " | ".join(stat(net(b)[v & q].to_numpy(), p.dd[v & q].to_numpy()) for q in (s1, s2, s3)))


if __name__ == "__main__":
    main()

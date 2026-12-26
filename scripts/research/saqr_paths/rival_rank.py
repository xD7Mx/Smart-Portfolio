"""‏H227 — نمطُ اختيار المنافس كما ظهر بالأرقام (2026-12-26): السهمُ من أكثر الشركات تقلّباً، ويومُه من أضعف أيّام الشركات، فعقدُه رخيص.

رتّبت rival_skill.py أسهمَه لحظةَ كلّ شراءٍ بين 110 شركات: من ثمانية كولاتٍ كان تقلّبُ السهم في أعلى 13٪ في ستّةٍ ويومُه في أضعف 16٪ في ستّةٍ،
واجتمعا في خمسة (وبوتُه على AMD عكسُها: يومُه في أقوى 5٪). والرتبةُ هنا كلَّ يومٍ بين الشركات كلِّها، فلا تتبع حالَ السوق، ثمّ كولٌ رخيصٌ خارج السعر (أو بوت) بسعره الحقيقيّ:
شراءٌ بالعرض وبيعٌ بالطلب، والعمولةُ 2.29$ لكلّ أمرٍ على أربعة عقود. والخاناتُ: شركاتٌ حتى 2023 | هي بعدها | شركاتٌ لم تدخل البحث.
الأسعارُ من ‏post-no-preference/options على DoltHub، https://www.dolthub.com/repositories/post-no-preference/options (‏CC BY-SA 4.0).
    PYTHONPATH=<duckdb> python3 rival_rank.py <q.db> <مجلّد شموع الساعة>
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

sys.argv = ["x", DB, HR]
from ladder_out import CUT, RULES, out                                 # noqa: E402


def main():
    old = {os.path.basename(f)[:-5] for f in glob.glob(os.path.join(K.HERE, "data", "*.json"))}
    names = {n: False for n in old - K.FUNDS if "_" not in n} | {n: True for f in glob.glob(os.path.join(HR, "*.json")) if (n := os.path.basename(f)[:-5]) not in old and n not in K.FUNDS and n != "IBIT"}
    g = []
    for n, new in sorted(names.items()):
        d = K.hours(n)[1] if new else K.days(n)
        if len(d) > 300:
            r = d.close.pct_change()
            g.append(pd.DataFrame({"dd": d.dd, "s": n, "new": new, "r": r, "w": d.close / d.close.shift(5) - 1, "vol": r.rolling(20).std().shift(), "f3": d.close.shift(-3) / d.close - 1}).iloc[60:])
    m = K.days("QQQ")
    g = pd.concat(g).merge(pd.DataFrame({"dd": m.dd, "up": m.close > m.close.shift(5)}), on="dd").dropna(subset=["r", "vol"])
    g = g[g.dd >= 17900].reset_index(drop=True)
    b = g.groupby(["new", "dd"])
    g["n"], g["rv"], g["rr"] = b.r.transform("size"), b.vol.rank(pct=True), b.r.rank(pct=True)
    g["x3"] = (g.f3 - b.f3.transform("mean")) / g.vol / 3 ** .5
    g = g[g.n >= 40].reset_index(drop=True)
    hot = g.rv >= .87
    calls = [("كلُّ الشركات", g.rv > 0), ("الأكثرُ تقلّباً وحدَه", hot), ("نمطُه: الأكثرُ تقلّباً ويومُه الأضعف", hot & (g.rr <= .16)), ("نمطُه والسوقُ صاعدٌ في أسبوعه", hot & (g.rr <= .16) & g.up), ("عكسُه: الأكثرُ تقلّباً ويومُه الأقوى", hot & (g.rr >= .84))]
    puts = [("كلُّ الشركات", g.rv > 0), ("نمطُه: الأكثرُ تقلّباً ويومُه الأقوى", hot & (g.rr >= .84)), ("الأكثرُ تقلّباً ويومُه الأضعف", hot & (g.rr <= .16))]
    cell = [~g.new & (g.dd < CUT), ~g.new & (g.dd >= CUT), g.new]
    print("السهمُ بعد ثلاث جلساتٍ أمام بقيّة الشركات، من حركته المعتادة (t على الأيّام)")
    for k, w in calls:
        o = []
        for z in cell:
            v = g[w & z].groupby("dd").x3.mean().dropna()
            o.append(f"{(w & z).sum()} {v.mean():+.3f} (t{v.mean() / v.std() * len(v) ** .5:+.1f})")
        print(f"  {k}: " + " | ".join(o))
    c = duckdb.connect()
    c.execute(f"set threads=4; set memory_limit='8GB'; set enable_progress_bar=false; attach '{DB}' as z (read_only)")
    c.register("cal", pd.DataFrame({"dd": m.dd, "i": np.arange(len(m))}))
    c.register("g0", g[["s", "dd"]])
    c.execute("create temp table g as select * from g0")
    c.execute("create temp table sp as " + K.SP)
    for side, tests, mid, lo, hi in (("كول", calls, 1.08, 1.02, 1.16), ("بوت", puts, .92, .84, .98)):
        t = c.execute(f"""with e as (select * from (select q.s,q.dd,q.ee,q.k,q.a,row_number() over (partition by q.s,q.dd order by abs(q.k/sp.u-{mid}),q.ee) rn
            from z.q q join g using(s,dd) join sp using(s,dd) where q.c={'true' if side == 'كول' else 'false'} and q.a between .4 and 3.2 and q.b>=.85*q.a and q.ee-q.dd between 7 and 35 and q.k/sp.u between {lo} and {hi}) where rn=1)
            select e.*,b.i-a.i h,x.b bx from e join cal a on a.dd=e.dd join cal b on b.i between a.i+1 and a.i+5 join z.q x on x.s=e.s and x.ee=e.ee and x.k=e.k and x.c={'true' if side == 'كول' else 'false'} and x.dd=b.dd""").df()
        p = t.pivot_table(index=["s", "dd", "ee", "k", "a"], columns="h", values="bx").reset_index()
        p = p[p[5].notna()].merge(g.reset_index(names="at")[["s", "dd", "new", "at"]], on=["s", "dd"])
        P, a, dd = p[[1, 2, 3, 4, 5]].to_numpy(float), p.a.to_numpy(float), p.dd.to_numpy()
        P = np.where(np.isnan(P), -1, P)
        cell = [~p.new & (p.dd < CUT), ~p.new & (p.dd >= CUT), p.new]
        print(f"══ {side}: {len(p)} عقداً")
        for k, w in tests:
            w = w.to_numpy()[p["at"]]
            for r in ("الكلُّ عند +40٪", "الكلُّ عند ×2", "بلا هدف"):
                v, o = out(P, a, *RULES[r]), []
                for z in cell:
                    q = w & z.to_numpy()
                    y = pd.Series(v[q]).groupby(dd[q]).mean()
                    o.append(f"{q.sum()}ع {100 * (v[q] > 0).mean():.0f}٪ {v[q].mean():+.0f}٪ (t{y.mean() / y.std() * len(y) ** .5:+.1f})" if q.sum() > 24 else f"{q.sum()}ع")
                print(f"  {k} · {r}: " + " | ".join(o))


if __name__ == "__main__":
    main()

"""‏H225 — استنتاجُ المالك عن المنافس (2026-12-26): «اول 100 عقد يكون بربح 40% ثم اذا زاد يكون جني الارباح على دفعات».

كولٌ رخيصٌ واحدٌ لكلّ شركةٍ في اليوم، يُشترى بالعرض ويُباع بالطلب المقروء قربَ إغلاق كلّ جلسة، في كلّ خروجٍ على العقود نفسِها:
الكلُّ عند ‎+40٪، أو نصفٌ عنده والباقي دفعاتٌ عند ‎+100 و‎+200٪، أو الكلُّ عند الضعف، أو بلا هدف. وما لم يُبَع يُباع في آخر المدّة.
والعمولةُ 2.29$ لكلّ أمرٍ على أربعة عقود (دفعتان أكثر ⇐ أمران أكثر). والخاناتُ: شركاتٌ حتى 2023 | هي بعدها | شركاتٌ لم تدخل البحث.
الأسعارُ من ‏post-no-preference/options على DoltHub، https://www.dolthub.com/repositories/post-no-preference/options (‏CC BY-SA 4.0).
    PYTHONPATH=<duckdb> python3 ladder_out.py <q.db> <مجلّد شموع الساعة>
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

sys.argv = ["x", DB, HR]                                               # الاستيرادُ يبدّلها
from fallen_bounce import CUT, FEE, shape                              # noqa: E402

LOT = 4
# الخروج: [(الحصّة، الهدفُ مضاعفاً أو None إلى آخر المدّة)] · وهل يُقفل الباقي إن عاد إلى ثمنه بعد أوّل دفعة
RULES = {"الكلُّ عند +40٪": ([(1, 1.4)], 0), "الكلُّ عند ×2": ([(1, 2)], 0), "الكلُّ عند ×3": ([(1, 3)], 0), "بلا هدف": ([(1, None)], 0),
         "نصفٌ عند +40٪ والباقي ×2 و×3": ([(.5, 1.4), (.25, 2), (.25, 3)], 0), "نصفٌ عند +40٪ والباقي بلا هدف": ([(.5, 1.4), (.5, None)], 0),
         "نصفٌ عند +40٪ والباقي ×2 و×3 أو ثمنُه": ([(.5, 1.4), (.25, 2), (.25, 3)], 1), "رُبعٌ عند +40٪ ثمّ ×2 ×3 ×4": ([(.25, 1.4), (.25, 2), (.25, 3), (.25, 4)], 0)}


def out(P, a, legs, safe):
    """P: الطلبُ في كلّ جلسةٍ (صفٌّ لكلّ عقد، وnan ما لم يُقرأ)، وآخرُ عمودٍ مقروءٌ كلُّه ⇒ الربحُ ٪ من الثمن."""
    got, n = np.zeros(len(a)), P.shape[1]
    first = np.full(len(a), n)                                         # متى بيعت الدفعةُ الأولى
    for i, (w, m) in enumerate(legs):
        at = np.full(len(a), n - 1)
        if m:
            hit = P >= m * a[:, None]
            at = np.where(hit.any(1), hit.argmax(1), n - 1)
            if i == 0:
                first = np.where(hit.any(1), at, n)
        if safe and i:
            back = (P >= 0) & (P <= a[:, None]) & (np.arange(n) > first[:, None])
            at = np.minimum(at, np.where(back.any(1), back.argmax(1), n - 1))
        got += w * P[np.arange(len(a)), at]
    return 100 * (got - a - FEE * (1 + len(legs)) / LOT / 100) / a


def main():
    old = {os.path.basename(f)[:-5] for f in glob.glob(os.path.join(K.HERE, "data", "*.json"))}
    m, g = K.days("SPY"), []
    for n in sorted(old - K.FUNDS):
        d = K.days(n) if "_" not in n else pd.DataFrame()
        if len(d) > 400:
            g.append(shape(d).assign(s=n, new=False))
    for f in sorted(glob.glob(os.path.join(HR, "*.json"))):
        n = os.path.basename(f)[:-5]
        if n not in old and n not in K.FUNDS and n != "IBIT" and len(d := K.hours(n)[1]) > 300:
            g.append(shape(d).assign(s=n, new=True))
    g = pd.concat(g)
    g = g[g.dd >= 17900]
    c = duckdb.connect()
    c.execute(f"set threads=4; set memory_limit='8GB'; set enable_progress_bar=false; attach '{DB}' as z (read_only)")
    c.register("cal", pd.DataFrame({"dd": m.dd, "i": np.arange(len(m))}))
    c.register("g0", g)
    c.execute("create temp table g as select * from g0")
    c.execute("create temp table sp as " + K.SP)
    c.execute("""create temp table e as select * from (select q.s,q.dd,q.ee,q.k,q.a,row_number() over (partition by q.s,q.dd order by abs(q.k/sp.u-1.05),q.ee) rn
        from z.q q join g using(s,dd) join sp using(s,dd) where q.c and q.a between .4 and 3.2 and q.b>=.88*q.a and q.ee-q.dd between 9 and 35 and q.k/sp.u between 1.0 and 1.12) where rn=1""")
    t = c.execute("""select e.*,b.i-a.i h,x.b bx from e join cal a on a.dd=e.dd join cal b on b.i between a.i+1 and a.i+5 join z.q x on x.s=e.s and x.ee=e.ee and x.k=e.k and x.c and x.dd=b.dd""").df()
    p = t.pivot_table(index=["s", "dd", "ee", "k", "a"], columns="h", values="bx").reset_index().merge(g, on=["s", "dd"])
    p = p[p[5].notna()].reset_index(drop=True)                         # من غاب سعرُ خامسه يُترك من كلّ الخروجات معاً
    P, a = p[[1, 2, 3, 4, 5]].to_numpy(float), p.a.to_numpy(float)
    P = np.where(np.isnan(P), -1, P)                                  # جلسةٌ بلا سعرٍ مقروء: لا هدفَ يُبلغ فيها ولا رجوع
    cells = (~p.new & (p.dd < CUT), ~p.new & (p.dd >= CUT), p.new)
    print(f"عقود {len(p)} · ‎+40٪ بلغها {100 * (P >= 1.4 * a[:, None]).any(1).mean():.0f}٪ منها في خمس جلسات")
    for nm, k in (("كلُّ الشركات", p.fall < 9), ("شكلُ أسهم المنافس", (p.fall <= -.15) & (p.jump >= .07) & p.below & (p["rest"] < .015)), ("سهمٌ صعد 5٪ في أسبوعٍ وفوق خطَّيه", ~p.below & (p.r5 >= .05))):
        print(f"══ {nm}")
        for r, (legs, safe) in RULES.items():
            v = out(P, a, legs, safe)
            print(f"  {r}: " + " | ".join(f"{(k & q).sum()}ع نجح {100 * (v[k & q] > 0).mean():.0f}٪ {v[k & q].mean():+.1f}٪ تذبذبُه {v[k & q].std():.0f}" for q in cells))


if __name__ == "__main__":
    main()

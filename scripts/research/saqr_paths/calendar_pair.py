"""‏H162 — عقدان بأجلين على السعر نفسِه: يُباع القريبُ (‏9–21 يوماً) ويُشترى الأبعد (بعده بأسبوعٍ إلى خمسة)، بأسعارٍ حقيقيّة شراءً وبيعاً.

المالك 2026-12-24: «أكمل البحث عن طريقة ترفع النمو الأسبوعي إلى 20%». الأسعارُ من ‏post-no-preference/options على DoltHub (‏CC BY-SA 4.0، 2019–2026).
الدخول: طلبُ الأبعد ناقصُ عرض القريب. الخروجُ يومَ انتهاء القريب: عرضُ الأبعد ناقصُ ما يدفعه القريب من إغلاق السهم. ولقطةُ المصدر تختار بضعةَ آجالٍ وحدودٍ
كلَّ يوم: فلا تُعدّ إلا أزواجٌ ظهر أجلُها الأبعدُ يومَ الخروج (وهذا من التقويم لا من السعر)، والحدُّ الغائبُ بين حدَّين مقروءين يُحسب بينهما، وخارجَهما صفر.
العمولةُ 2.29$ للدخول ومثلُها للخروج. ‏x نسبةُ تسعير القريب إلى الأبعد (تقلّبُهما الضمنيّ): فوق الواحد يعني القريبَ أغلى.

    PYTHONPATH=<duckdb> python3 calendar_pair.py <q.db> SPY QQQ …
"""
import sys

import duckdb
import numpy as np
import pandas as pd

Q = """
with m as (select dd, ee, k, max(case when c then (a+b)/2 end) cm, max(case when not c then (a+b)/2 end) pm from q where s=$1 and a>0 group by dd, ee, k having cm is not null and pm is not null),
sp as (select dd, arg_min(k+cm-pm, abs(cm-pm)+(ee-dd)*1e-6) S from m group by dd),
f as (select q.dd, q.ee e1, q.k, q.c, q.b b1, q.a a1, sp.S from q join sp using(dd) where q.s=$1 and q.ee-q.dd between 9 and 21 and abs(q.k/sp.S-1)<=.06 and q.b>0 and q.a<=q.b*1.6),
g as (select f.*, h.ee e2, h.b b2, h.a a2 from f join q h on h.s=$1 and h.dd=f.dd and h.k=f.k and h.c=f.c and h.ee-f.e1 between 7 and 35 and h.b>0 and h.a<=h.b*1.4)
select g.*, x.S S1, y.ks, y.bs from g join sp x on x.dd=g.e1
join (select dd, ee, c, list(k order by k) ks, list(b order by k) bs from q where s=$1 group by dd, ee, c having count(*)>=5) y on y.dd=g.e1 and y.ee=g.e2 and y.c=g.c
"""


def frame(db, syms):
    d = duckdb.connect(db, read_only=True)
    d.execute("set threads=1; set memory_limit='2500MB'")
    out = []
    for s in syms:
        t = d.execute(Q, [s]).df()
        if len(t):
            t["s"] = s
            out.append(t)
    t = pd.concat(out)
    t["cost"] = 100 * (t.a2 - t.b1) + 2.29
    t["bx"] = [np.interp(k, ks, bs, left=np.nan, right=np.nan) for k, ks, bs in zip(t.k, t.ks, t.bs)]
    intr = np.where(t.c, t.S1 - t.k, t.k - t.S1).clip(0)
    t["back"] = np.where(t.bx.notna(), np.maximum(100 * (t.bx.fillna(0) - intr) - 2.29, 0), 0)
    t["r"] = t.back / t.cost - 1
    t["miss"] = t.bx.isna()
    t["z"] = np.log(t.k / t.S)
    t["x"] = ((t.a1 + t.b1) / (t.a2 + t.b2)) / np.sqrt((t.e1 - t.dd) / (t.e2 - t.dd))
    t["yr"] = 1970 + t.dd / 365.2425
    return t[t.cost > 5]


def line(t):
    if len(t) < 60:
        return "عيّنةٌ صغيرة"
    w = t.groupby("dd").r.mean()                                              # يومٌ واحدٌ ملاحظةٌ واحدة
    e, l_ = t[t.yr < 2023].r.mean(), t[t.yr >= 2023].r.mean()
    return f"{len(t)} على {len(w)} يوماً · كلفة {t.cost.median():.0f}$ نجح {100 * (t.r > 0).mean():.0f}٪ متوسّط {100 * t.r.mean():+.1f}٪ (t {w.mean() / w.std() * len(w) ** .5 / 3:+.1f} بعد التداخل) قبل 2023 {100 * e:+.1f} ومنذها {100 * l_:+.1f} · غاب {100 * t.miss.mean():.0f}٪"


if __name__ == "__main__":
    t = frame(sys.argv[1], sys.argv[2:])
    print("══", len(t.s.unique()), "رمزاً ·", len(t), "صفقة")
    for nm, c in (("كول", True), ("بوت", False)):
        u = t[t.c == c]
        for lo, hi in ((-.06, -.03), (-.03, -.01), (-.01, .01), (.01, .03), (.03, .06)):
            print(f"  {nm} حدُّه {100 * lo:+.0f} إلى {100 * hi:+.0f}٪:", line(u[(u.z >= lo) & (u.z < hi)]))
    u = t[t.z.abs() < .01]
    for a, b in ((0, .9), (.9, .97), (.97, 1.03), (1.03, 1.1), (1.1, 1.25), (1.25, 9)):
        print(f"  عند السعر وتسعيرُ القريب إلى الأبعد {a} إلى {b}:", line(u[(u.x >= a) & (u.x < b)]))

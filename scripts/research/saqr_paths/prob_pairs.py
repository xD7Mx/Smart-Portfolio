"""‏H238 (هـ) — خيارُ الوكيل الثالث: ‏Vertical Spread بشروطه على أسهم الشركات — يُشترى عقدٌ ويُباع ما بعده بأجلٍ واحد، ويُمسك إلى الانتهاء.

شراءٌ بالعرض وبيعٌ بالطلب، وكلفةُ العقدين دون 245$، وعمولةُ أمرٍ واحد. والحسمُ بسعر السهم يومَ الانتهاء من تكافؤ العقود.
الأسعارُ من ‏post-no-preference/options على DoltHub، https://www.dolthub.com/repositories/post-no-preference/options (‏CC BY-SA 4.0).
    PYTHONPATH=<duckdb> python3 prob_pairs.py <q.db> <مجلّد شركاتٍ لم تُرَ>
"""
import sys

import duckdb
import numpy as np
import pandas as pd

import prob_first as P

g, M = P.table(sys.argv[2])
c = duckdb.connect()
c.execute(f"set threads=3; set memory_limit='6GB'; set enable_progress_bar=false; set temp_directory=''; attach '{sys.argv[1]}' as z (read_only)")
c.register("g0", g[["s", "dd"]])
c.execute("create temp table g as select * from g0")
c.execute("create temp table sp as " + P.SP)
DS = np.sort(c.execute("select distinct dd from z.ds").df().dd.to_numpy())
UX = c.execute("select s,dd xd,u ux from sp").df()
S, YR = "(case when e.c then 1 else -1 end)", range(2019, 2027)
TOP = f"((100*abs(h.k-e.k)-100*(e.a-h.b)-{P.FEE})/(100*(e.a-h.b)+{P.FEE}))"


def pairs(lo, hi, m0, m1):
    """لكلّ شركةٍ ويومٍ واتّجاه: الزوجُ الأبعدُ حدّاً الذي يدفع ربحُه الأقصى بين m0 وm1 — سنةً سنة كي لا تمتلئ الذاكرة."""
    out = []
    for y in YR:
        a = int((y - 1970) * 365.25)
        c.execute(f"""create or replace temp table e as select q.*,(q.k/sp.u-1)*(case when q.c then 1 else -1 end) otm from z.q q join sp using(s,dd) join g using(s,dd)
            where q.dd>={a} and q.dd<{a + 365.25} and q.a>0 and q.b>=.8*q.a and q.ee-q.dd between {lo} and {hi} and (q.k/sp.u-1)*(case when q.c then 1 else -1 end) between -.15 and .02""")
        out.append(c.execute(f"""select e.s,e.dd,e.c,arg_min((e.ee,e.a-h.b,abs(h.k-e.k),h.k),{TOP}) p,min({TOP}) top from e join e h on h.s=e.s and h.dd=e.dd and h.ee=e.ee and h.c=e.c
            and (h.k-e.k)*{S} between .9 and 5.1 where h.otm>=-.09 and e.a-h.b>.3*abs(h.k-e.k) and 100*(e.a-h.b)<245 and {TOP}>={m0} and {TOP}<{m1} group by 1,2,3""").df())
    t = pd.concat(out, ignore_index=True)
    q = pd.DataFrame(t.pop("p").tolist())
    t["ee"], t["cost"], t["w"], t["k2"] = q.iloc[:, 0], q.iloc[:, 1], q.iloc[:, 2], q.iloc[:, 3]
    t = t[t.ee <= DS[-1]]
    t["xd"] = DS[np.searchsorted(DS, t.ee, side="right") - 1]                              # آخرُ يومٍ مسجَّل حتى الانتهاء
    return t.merge(UX, on=["s", "xd"])


for lo, hi, m0, m1 in [tuple(map(float, v.split(","))) for v in sys.argv[3:]] or ((21, 45, .4, 9), (21, 45, .15, .4), (4, 12, .4, 9), (4, 12, .15, .4)):
    t = pairs(lo, hi, m0, m1)
    s = np.where(t.c, 1, -1)
    t["r"] = (100 * np.clip((t.ux - t.k2) * s + t.w, 0, t.w) - 100 * t.cost - P.FEE) / (100 * t.cost + P.FEE)
    t["how"] = np.where(t.r > 0, 2, 0)
    t = t.merge(g, on=["s", "dd"])
    t["iv"] = t.rv                                                                        # شرطُ التقلّب الضمنيّ يُترك هنا: لا يُقرأ لزوج
    for call in (True, False):
        y = t[t.c == call]
        print(f"══ {'صعود' if call else 'هبوط'} · أجلُه {lo:.0f} إلى {hi:.0f} يوماً · ربحُه الأقصى {100 * m0:.0f}{f' إلى {100 * m1:.0f}٪' if m1 < 1 else '٪ فأكثر'} · شركاتٌ حتى 2022 | منذ 2023 | لم تُرَ")
        for k, q in P.rules(y):
            z = y[q]
            print(f"  {k}: " + " | ".join(P.cell(z[f]) for f in (~z.new & (z.dd < P.CUT), ~z.new & (z.dd >= P.CUT), z.new)), flush=True)

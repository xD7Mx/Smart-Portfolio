"""‏H234 — طريقتُنا في اختيار عقد الشركة مع إشارة المنافس على السهم نفسِه (المالك 2026-12-26: «طريقتنا الخاصة لاختيار العقود من ادوات التطبيق اعطيها فرصة مع طريقة المنافس»).

طريقتُنا: قاعدةُ المؤشّر المركّب المجمَّدة على السهم (‏cvd_companies.signal — لونُ CVD D7M، ودلتا قويّة، وخمسٌ من القراءات السبع)، ثمّ عقدُها: كولٌ بـ50 إلى 240$ قرب السعر، أو عقدا الصعود تحت السعر كما في ليلة الإشارة.
وطريقتُه: موجةُ المتوسّطين (2 فوق 42) على اليوم وكسرُ حدّ شمعة التلاقي (‏rival_signal.walk). بأسعارٍ فعليّة: شراءٌ بالعرض وبيعٌ بالطلب، وعمولةُ 2.29$ لكلّ أمر.
الأسعارُ من ‏post-no-preference/options على DoltHub، https://www.dolthub.com/repositories/post-no-preference/options (‏CC BY-SA 4.0).
    PYTHONPATH=<duckdb> python3 rival_ours.py <q.db> <مجلّد شموع الساعة>
"""
import sys

ARG = ["x", *sys.argv[1:3]]
sys.argv = list(ARG)
import duckdb                                                          # noqa: E402
import numpy as np                                                     # noqa: E402
import pandas as pd                                                    # noqa: E402

import rival_signal as R                                               # noqa: E402

K, FEE, CUT = R.K, 2.29, 19723                                         # ‏2024-01-01


def table():
    m = K.days("SPY")
    mkt = dict(zip(m.dd, np.sign(m.close - m.close.rolling(20).mean())))
    w = lambda c: c.ewm(span=2, adjust=False).mean() > c.ewm(span=42, adjust=False).mean()                 # noqa: E731
    M = pd.DataFrame({"dd": m.dd, "i": np.arange(len(m)), "up": m.close > m.close.rolling(200).mean(), "mw": w(m.close)})
    out = []
    for n, new in R.names().items():
        d = (K.hours(n)[1] if new else K.days(n)).reset_index(drop=True)
        if len(d) < 400:
            continue
        col, sz, st, s = K.signal(d, mkt)
        a = [d[k].to_numpy(float) for k in ("open", "high", "low", "close")]
        x = R.haiken(*a)
        t = pd.Series(sum(x) / 4)
        brk = np.zeros(len(d), bool)
        for i, j, *_ in R.walk(a[0], a[1], a[2], np.where(R.cross(*x, 1))[0], x[1], x[2], 1, .03, True):
            brk[j] = True
        ours = (col == 1) & (sz == 1) & (st >= 1.5) & (s >= 5)
        out.append(pd.DataFrame({"s": n, "dd": d.dd, "new": new, "ours": ours, "first": ours & ~np.r_[False, ours[:-1]], "col": col == 1, "seven": s >= 5, "wave": w(t).to_numpy(), "brk": brk,
                                 "brk5": pd.Series(brk).rolling(5, min_periods=1).max().to_numpy() > 0})[lambda e: e.dd >= 17900])
    return pd.concat(out).merge(M, on="dd"), M


COND = {"كلُّ يوم": lambda t: t.dd > 0, "طريقتُنا وحدَها": lambda t: t.ours, "طريقتُه وحدَها: كسرٌ اليوم": lambda t: t.brk, "كسرٌ اليوم ولونُ CVD أخضر": lambda t: t.brk & t.col, "كسرٌ اليوم وخمسٌ من السبع": lambda t: t.brk & t.seven,
        "الطريقتان: كسرٌ اليوم وقاعدتُنا": lambda t: t.brk & t.ours, "كسرٌ في خمسة أيّامٍ وقاعدتُنا": lambda t: t.brk5 & t.ours, "كسرٌ في خمسة أيّامٍ وأوّلُ يومٍ لقاعدتنا": lambda t: t.brk5 & t["first"], "موجتُه مفتوحةٌ وأوّلُ يومٍ لقاعدتنا": lambda t: t.wave & t["first"],
        "كسرٌ في خمسة أيّامٍ وقاعدتُنا وموجةُ السوق": lambda t: t.brk5 & t.ours & t.mw & t.up}


def cell(v):
    w = v.groupby("dd").r.mean()
    return f"{len(v)}ع" if len(w) < 25 else f"{len(v)}ع/{len(w)}ي {100 * (v.r > 0).mean():.0f}٪ {100 * v.r.mean():+.0f}٪ يوم{100 * w.mean():+.0f} t{w.mean() / w.std() * len(w) ** .5:+.1f}"


def show(nm, t):
    print(f"══ {nm} · الأعمدة: شركاتٌ حتى 2023 | هي بعدها | شركاتٌ لم تُرَ")
    for k, f in COND.items():
        u = f(t)
        print(f"  {k}: " + " | ".join(cell(t[u & g]) for g in (~t.new & (t.dd < CUT), ~t.new & (t.dd >= CUT), t.new)), flush=True)


def main():
    g, M = table()
    print(f"شركات {g.s.nunique()} (منها لم تُرَ {g[g.new].s.nunique()}) · أيّام {len(g):,} · قاعدتُنا {100 * g.ours.mean():.1f}٪ · كسرُه {100 * g.brk.mean():.1f}٪ · معاً {100 * (g.brk & g.ours).mean():.2f}٪")
    c = duckdb.connect()
    c.execute(f"set threads=3; set memory_limit='5GB'; set enable_progress_bar=false; attach '{ARG[1]}' as z (read_only)")
    c.register("cal", M[["dd", "i"]])
    c.register("g0", g)
    c.execute("create temp table g as select * from g0")
    c.execute("create temp table sp as " + K.SP)
    c.execute("create temp table e as select q.*,sp.u,q.k/sp.u-1 otm from z.q q join sp using(s,dd) where q.c and q.a>0 and q.b>=.88*q.a and q.ee-q.dd between 4 and 45 and q.k/sp.u between .85 and 1.1")
    J = " join g on g.s=e.s and g.dd=e.dd "
    for lo, hi, holds in ((4, 24, (1, 2, 5)), (20, 45, (5, 10))):
        for h in holds:
            t = c.execute(f"""select e.a,e.b,x.b bx,g.* from e {J} join cal a on a.dd=e.dd join cal b on b.i=a.i+{h} join z.q x on x.s=e.s and x.ee=e.ee and x.k=e.k and x.c and x.dd=b.dd
                where e.a between .5 and 2.4 and e.b>=.9*e.a and e.otm between -.01 and .06 and e.ee-e.dd between {lo} and {hi}""").df()
            t["r"] = (100 * (t.bx - t.a) - 2 * FEE) / (100 * t.a)
            show(f"كولٌ أجلُه {lo} إلى {hi} يوماً يُباع بعد {h}", t)
    for z0, z1, nm in ((-.09, -.03, "أبعدُ تحت السعر"), (-.03, .005, "عند السعر")):
        t = c.execute(f"""select e.a-h.b cost,h.k-e.k w,h.k k2,f.u ux,g.* from e {J} join e h on h.s=e.s and h.dd=e.dd and h.ee=e.ee and h.k-e.k between .9 and 5.1 and h.otm between {z0} and {z1}
            join sp f on f.s=e.s and f.dd=e.ee where e.ee-e.dd between 4 and 12""").df()
        t = t[(t.cost > .3 * t.w) & (t.cost < .97 * t.w) & (100 * t.cost < 245)]
        t["r"] = (100 * (np.clip(t.ux - t.k2 + t.w, 0, t.w) - t.cost) - FEE) / (100 * t.cost)
        show(f"عقدا الصعود {nm} حتى الانتهاء (4 إلى 12 يوماً)", t)


if __name__ == "__main__":
    main()

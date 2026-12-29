"""‏H281 · ‏H291 كما تُنفَّذ: فارقُ كلّ عقدٍ من عرضه وطلبه المسجَّلين ليلتَها (أقربُ انتهاءٍ مسجَّل، الدرجةُ نفسُها) يُحسم من كامل ثمنه، ولا يُشترى إلا ما يجتاز الحدّ.

كان ‏pullback_company.py يحسم الفارقَ من القيمة الزمنيّة وحدَها ولا يطبّق حدَّ الـ3٪ الذي يشترط الخادمُ به — وهذا يصحّحه (‏D1221).

    BARS=<شموع الصندوقين> DOLT=<مجلّد q.db وevents.json> python3 real_spread.py
"""
import json
import sys

import duckdb
import pandas as pd
import pullback_company as PC

BEST = (("m6", False), ("cheap", True), ("corr", False))
ERAS = (2019, 2020), (2021, 2022), (2023, 2024), (2025, 2026)


def main():
    P, T = PC.table(PC.nights())
    day = lambda x: (pd.Timestamp(str(x if isinstance(x, str) else x[0])[:10]) - pd.Timestamp("1970-01-01")).days      # noqa: E731
    ev = {s: [day(x) for x in v or []] for s, v in json.load(open(PC.DOLT + "/events.json")).items()}
    U = PC.priced(T[T.dr <= 110])
    U["cheap"], U["dr"], U["px"] = U.iv / U.sd, U.groupby("dd").dv.rank(ascending=False), U.S
    U = U[U.dr <= 40].copy()
    U["dd"] = U.dd.astype(int)
    c = duckdb.connect(PC.DOLT + "/q.db", read_only=True)
    c.register("u", U[["s", "dd", "px", "iv"]])
    z = c.execute("select u.s, u.dd, u.px, u.iv, q.ee-q.dd n, q.k, q.b, q.a from u join q on q.s=u.s and q.dd=u.dd and q.c where q.ee-q.dd between 1 and 40 and q.k between u.px*.8 and u.px*1.1 and q.b>0 and q.a>q.b").df()
    z["w"] = (z.a - z.b) / (z.a + z.b) * 2
    z = z[z.n == z.groupby(["s", "dd"]).n.transform("min")]
    PC.cost = lambda val, itm, sp: sp / 2 * val
    for deep, g in ((1.0, .10), (0.0, .50)):
        y = z.assign(d=(z.k / (z.px * (1 - deep * z.iv)) - 1).abs()).sort_values(["s", "dd", "d"]).drop_duplicates(["s", "dd"])
        X = U.merge(y[y.d <= .5 * y.iv][["s", "dd", "w"]], on=["s", "dd"])
        r = [(t.s, t.dd, *w) for t in X.itertuples() if (w := PC.trade(P[t.s], t.dd, t.iv, ev.get(t.s, ()), t.w, 1.0, .025, deep=deep, g=g))]
        B = pd.DataFrame(r, columns=["s", "dd", "a", "p", "q", "j"]).merge(X, on=["s", "dd"])
        B = B[B.a * [S / P[s].close.iloc[-1] for S, s in zip(B.S, B.s)] <= PC.CAP]
        print(f"درجةٌ دون السعر بـ{deep:g} حركة، هدف {g:.0%} — وسيطُ الفارق {B.w.median():.1%}، ودون 3٪ ‏{(B.w <= .03).mean():.0%} من العقود")
        for lim in (.03, .05, .08, 9):
            q = B[B.w <= lim]
            print(f"   حدُّ الفارق {f'{lim:.0%}' if lim < 9 else 'بلا'}: ليالٍ فيها عقد {q.dd.nunique()} من {U.dd.nunique()} ·", PC.say(PC.alone(PC.pick(q, BEST), P), ERAS))


if __name__ == "__main__":
    sys.exit(main())

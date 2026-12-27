"""‏H248 — «مؤشّرُ الحيتان» كما يظهر في صورة المنافس (2026-12-24): مناطقُ شراءٍ عند القيعان ومناطقُ بيعٍ عند القمم، بأربعة أحجام، وعلى كلٍّ حجمُ تداولها.

المنطقةُ من قاع شمعة القاع إلى جسمها، والقاعُ أدنى ما حوله بـ5 أو 10 أو 20 أو 40 جلسةً من كلّ جهة (صغيرةٌ وكبيرةٌ وضخمةٌ ومهيمنة) ولا تُعرف إلا بعد اكتمالها، وتسقط متى أغلق السعرُ دونها. وحجمُها تداولُ أيّام القاع أمام معتاد السهم.
«عاد إليها» لمسها بعد أن ابتعد عنها 5٪ فأكثر ولم يغلق دونها. و«تفاؤل»: عاد وأغلق أخضرَ فوقها — كصورتَي MSTR وMU. والهدفُ أقربُ منطقة بيعٍ فوقه. والبوتُ بعكسه عند مناطق البيع.
الأسعارُ من ‏post-no-preference/options على DoltHub، https://www.dolthub.com/repositories/post-no-preference/options (‏CC BY-SA 4.0).
    PYTHONPATH=<duckdb> python3 whale_zone.py <q.db> <مجلّد شموع الساعة>          (و‏PART=stock السهمُ وحدَه)
"""
import os
import sys

DB, HR = sys.argv[1], sys.argv[2]
import duckdb                                                          # noqa: E402
import numpy as np                                                     # noqa: E402
import pandas as pd                                                    # noqa: E402

import rival_signal as S                                               # noqa: E402

K, CUT, RULES, out = S.K, S.CUT, S.RULES, S.out
SIZE = {5: "صغيرة", 10: "كبيرة", 20: "ضخمة", 40: "مهيمنة"}


def zones(o, h, lo, c, v, L):
    """قيعانُ الحجم ‏L: (يومُها، يومَ عُرفت، أسفلُها، أعلاها، قوّةُ حجمها)."""
    n, r = len(c), []
    w = pd.Series(lo).rolling(2 * L + 1, center=True).min().to_numpy()
    base = pd.Series(v).rolling(60, min_periods=30).median().to_numpy()
    for i in np.where(lo == w)[0]:
        if i + L < n and np.isfinite(base[i]) and base[i] > 0:
            a, b = max(0, i - L // 2), min(n, i + L // 2 + 1)
            r.append((i, i + L, lo[i], max(min(o[i], c[i]), lo[i] * 1.003), v[a:b].mean() / base[i]))
    return r


def events(d):
    """كلُّ يومٍ عاد فيه السعرُ إلى منطقة: (اليوم، الحجم، قوّةُ الحجم، أخضرُ فوقها؟، بُعدُ منطقة البيع التالية)."""
    o, h, lo, c, v = (d[k].to_numpy(float) for k in ("open", "high", "low", "close", "volume"))
    top = zones(-o, -lo, -h, -c, v, 10)
    r = []
    for L in SIZE:
        for i, at, z0, z1, q in zones(o, h, lo, c, v, L):
            away = False
            for t in range(at + 1, min(len(c), at + 250)):
                if c[t] < z0:
                    break
                away |= h[t - 1] > 1.05 * z1
                if away and lo[t] <= z1:
                    up = [-b for a_, b_at, b, _, _ in top if b_at < t and -b > c[t] * 1.03 and not (c[b_at:t] > -b).any()]
                    r.append((t, L, q, bool(c[t] > o[t] and c[t] >= z1), (min(up) / c[t] - 1) if up else np.nan))
                    away = False
    return r


def book(s):
    rows = []
    for nm, new in S.names().items():
        d = (K.hours(nm)[1] if new else K.days(nm)).reset_index(drop=True)
        d = d[d.dd >= 16500].reset_index(drop=True) if len(d) else d
        if len(d) < 200:
            continue
        c = d.close.to_numpy(float)
        x = d if s > 0 else d.assign(open=-d.open, high=-d.low, low=-d.high, close=-d.close)
        if s < 0:                                                        # مرآةُ السعر بالمقلوب كي تبقى النسبُ نسباً
            x = d.assign(open=1e4 / d.open, high=1e4 / d.low, low=1e4 / d.high, close=1e4 / d.close)
        f = {k: np.r_[c[k:] / c[:-k] - 1, np.full(k, np.nan)] for k in (1, 5, 10)}
        for t, L, q, g, far in events(x):
            rows.append((nm, new, int(d.dd[t]), L, q, g, far, f[1][t], f[5][t], f[10][t]))
    return pd.DataFrame(rows, columns=["s", "new", "dd", "L", "q", "g", "far", "f1", "f5", "f10"])


def ups(names):
    """متوسّطُ كلّ الشركات في اليوم نفسِه، ليُطرح السوقُ."""
    r = []
    for nm, new in names.items():
        d = (K.hours(nm)[1] if new else K.days(nm)).reset_index(drop=True)
        if len(d) > 200:
            c = d.close.to_numpy(float)
            r.append(pd.DataFrame({"dd": d.dd, "new": new, **{f"m{k}": np.r_[c[k:] / c[:-k] - 1, np.full(k, np.nan)] for k in (1, 5, 10)}}))
    return pd.concat(r).groupby(["dd", "new"]).mean().reset_index()


def kinds(t):
    big = t.q >= 1.5
    y = {"كلُّ عودةٍ إلى منطقة": t.L > 0, "أخضرُ فوقها (تفاؤل)": t.g, "وحجمُها 1.5 فأكثر": t.g & big, "وحجمُها 2.5 فأكثر": t.g & (t.q >= 2.5)}
    for L, n in SIZE.items():
        y[f"{n} · تفاؤل"] = t.g & (t.L == L)
    y["ضخمةٌ أو مهيمنةٌ وحجمُها 1.5 فأكثر · تفاؤل"] = t.g & (t.L >= 20) & big
    y["والهدفُ على بُعد 8٪ فأكثر"] = t.g & (t.far >= .08)
    y["ضخمةٌ أو مهيمنةٌ والهدفُ 8٪ فأكثر"] = t.g & (t.L >= 20) & (t.far >= .08)
    return y


def stock(t, s):
    m = ups(S.names())
    t = t.merge(m, on=["dd", "new"])
    print("  السهمُ نفسُه بعد 1 و5 و10 جلسات، زيادةً على شركات اليوم نفسِه (‏t بالأيّام):")
    for nm, u in kinds(t).items():
        o = []
        for z in (~t.new & (t.dd < CUT), ~t.new & (t.dd >= CUT), t.new):
            q = t[u & z]
            b = []
            for k in (1, 5, 10):
                y = (s * (q[f"f{k}"] - q[f"m{k}"])).groupby(q.dd).mean().dropna()
                b.append(f"{100 * y.mean():+.2f}٪ t{y.mean() / y.std() * len(y) ** .5:+.1f}" if len(y) > 20 else "—")
            o.append(f"{len(q)}: " + " · ".join(b))
        print(f"    {nm}: " + " | ".join(o))


def contracts(t, s, days_=(5, 10)):
    m = K.days("SPY")
    c = duckdb.connect()
    c.execute(f"set threads=4; set memory_limit='8GB'; set enable_progress_bar=false; attach '{DB}' as z (read_only)")
    c.register("cal", pd.DataFrame({"dd": m.dd, "i": np.arange(len(m))}))
    t = t[t.dd >= 17900]
    c.register("g0", t[["s", "dd"]].drop_duplicates())
    c.execute("create or replace temp table g as select * from g0")
    c.execute("create or replace temp table sp as " + K.SP)
    w = "true" if s > 0 else "false"
    mid, lo, hi = (1.05, 1.0, 1.14) if s > 0 else (.95, .86, 1.0)
    for H in days_:
        e = c.execute(f"""with e as (select * from (select q.s,q.dd,q.ee,q.k,q.a,row_number() over (partition by q.s,q.dd order by abs(q.k/sp.u-{mid}),q.ee) rn
            from z.q q join g using(s,dd) join sp using(s,dd) where q.c={w} and q.a between .4 and 6 and q.b>=.85*q.a and q.ee-q.dd between {H + 4} and {6 * H + 8} and q.k/sp.u between {lo} and {hi}) where rn=1)
            select e.*,b.i-a.i h,x.b bx from e join cal a on a.dd=e.dd join cal b on b.i between a.i+1 and a.i+{H} join z.q x on x.s=e.s and x.ee=e.ee and x.k=e.k and x.c={w} and x.dd=b.dd""").df()
        p = e.pivot_table(index=["s", "dd", "ee", "k", "a"], columns="h", values="bx").reset_index()
        p = p[p[H].notna()].merge(t, on=["s", "dd"]).reset_index(drop=True)
        P, a = p[[k for k in range(1, H + 1) if k in p]].to_numpy(float), p.a.to_numpy(float)
        P = np.where(np.isnan(P), -1, P)
        print(f"  العقدُ ({'كول' if s > 0 else 'بوت'}) يُشترى بالعرض عند الإغلاق ويُباع بالطلب خلال {H} جلسات · عقودٌ {p.drop_duplicates(['s', 'dd']).shape[0]}")
        for nm, u in kinds(p).items():
            b = []
            for rule in ("الكلُّ عند ×2", "بلا هدف"):
                v, o = out(P, a, *RULES[rule]), []
                for z in (~p.new & (p.dd < CUT), ~p.new & (p.dd >= CUT), p.new):
                    i = p[u & z].drop_duplicates(["s", "dd"]).index.to_numpy()
                    y = pd.Series(v[i]).groupby(p.dd.to_numpy()[i]).mean()
                    o.append(f"{len(i)}ع {100 * (v[i] > 0).mean():.0f}٪ {v[i].mean():+.0f}٪ t{y.mean() / y.std() * len(y) ** .5:+.1f}" if len(i) > 24 else f"{len(i)}ع")
                b.append(f"{rule}: " + " | ".join(o))
            print(f"    {nm} · " + " ⟵ ".join(b))


if __name__ == "__main__":
    for s in ((1, -1) if os.environ.get("SIDE") is None else (int(os.environ["SIDE"]),)):
        t = book(s)
        print(f"══ {'كول عند مناطق الشراء' if s > 0 else 'بوت عند مناطق البيع'}: {len(t)} عودةً على {t.s.nunique()} شركة · الأعمدة حتى 2023 | بعدها | شركاتٌ جديدة")
        stock(t, s) if os.environ.get("PART") == "stock" else contracts(t, s)

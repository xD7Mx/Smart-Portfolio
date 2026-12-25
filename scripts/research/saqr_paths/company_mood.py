"""‏H207 — مزاجُ 1,302 شركةٍ مجتمعةً: أيدلّ على ليلةٍ أو أيّامٍ رابحةٍ لعقود SPY وQQQ وIWM بأسعارها الحقيقيّة؟

القراءاتُ كلُّها جديدةٌ على البحث، ممّا يُعرف عند الإغلاق: فرقُ تقلّب الكول عن البوت في عقود الشركات كلِّها ومتوسّطُ تقلّبها ونسبتُه إلى تقلّب المؤشّر، ومواعيدُ إعلان الأرباح وردُّ فعل الأسهم عليها،
وترتيبُ المحلّلين وتعديلُ تقديراتهم. المصدر: ‏post-no-preference/options وpost-no-preference/earnings على DoltHub (‏CC BY-SA 4.0)، وعقودُ الصناديق كما في real_shapes.py.

    PYTHONPATH=<duckdb> python company_mood.py mood <q.db> <up.db> <مجلّد الأرباح> <mood.pkl>     مرّةً واحدة
    PYTHONPATH=<duckdb> python company_mood.py scan <mood.pkl> <مجلّد المصفوفات> SPY SPY3 …
"""
import contextlib
import io
import sys

ARG = sys.argv[1:]
sys.argv = ["x", "none"]
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

with contextlib.redirect_stdout(io.StringIO()):
    import real_shapes as R
DD, n = R.DD, R.n
MEGA = {"AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META", "TSLA", "AVGO"}
day = lambda x: (pd.to_datetime(x) - pd.Timestamp("1970-01-01")).dt.days                          # noqa: E731


def mood(qdb, udb, raw, out):
    import duckdb
    c = duckdb.connect()
    c.execute("set threads=3; set enable_progress_bar=false")
    c.execute(f"attach '{qdb}' as z (read_only); attach '{udb}' as u (read_only)")
    m = c.execute("""with a as (select s, dd, cw, w, lag(w) over (partition by s order by dd) w0, lag(cw) over (partition by s order by dd) c0, dd - lag(dd) over (partition by s order by dd) g
                     from z.cw where n >= 5 and w between .05 and 3 and abs(cw) < .2)
                     select dd, median(cw) cw, avg(w) iv, avg(case when g <= 4 then ln(w / w0) end) div, avg(case when g <= 4 then (w > w0)::int end) up, avg(case when g <= 4 then cw - c0 end) dcw, stddev(w) dis, count(*) k
                     from a group by dd having count(*) > 300 order by dd""").df().set_index("dd")
    e = c.execute("select dd, avg((r > 0)::int) br, stddev(r) sp from u.ev where abs(r) < .5 group by dd having count(*) > 300").df().set_index("dd")
    F = pd.DataFrame(index=DD[DD >= 17900])

    def at(s, k=3):
        s = s.reindex(range(int(F.index[0]) - 5, int(F.index[-1]) + 1))
        return (s.ffill(limit=k) if k else s).reindex(F.index)
    for k in ("cw", "iv", "div", "up", "dcw", "dis"):
        F[k] = at(m[k], 3 if k in ("cw", "iv", "dis") else 0)
    for k in ("br", "sp"):
        F[k] = at(e[k], 0)
    vix = pd.Series(R.D.vix, DD)
    F["cor"] = F.iv / vix.reindex(F.index) * 100                                                  # تقلّبُ الشركات إلى تقلّب المؤشّر
    k = pd.read_csv(f"{raw}/earnings_calendar.csv").rename(columns={"act_symbol": "s"})
    uni = set(c.execute("select distinct s from u.sp").df().s)
    k = k[k.s.isin(uni)]
    k["d"] = day(k.date)
    amc, bmo = k[k.when.astype(str).str.startswith("After")], k[k.when.astype(str).str.startswith("Before")]
    nx = dict(zip(DD[:-1], DD[1:]))
    A, B = amc.groupby("d").s.agg(set), bmo.groupby("d").s.agg(set)
    S = {d: A.get(d, set()) | B.get(nx.get(d, 0), set()) for d in F.index}
    ok = F.index >= 18290
    F["rep"] = np.where(ok, [len(S[d]) for d in F.index], np.nan)
    F["mega"] = np.where(ok, [len(S[d] & MEGA) for d in F.index], np.nan)
    rx = pd.read_pickle(f"{raw}/../react.pkl")
    rx["d"] += 1
    g = rx.groupby("d").r.agg(["sum", "count", lambda x: (x > 0).sum()]).reindex(range(int(F.index[0]), int(F.index[-1]) + 1)).fillna(0).rolling(7).sum()
    g.columns = ["s", "c", "u"]
    F["react"] = (g.s / g.c).where(g.c >= 20).reindex(F.index)
    F["beat"] = (g.u / g.c).where(g.c >= 20).reindex(F.index)
    r = pd.read_csv(f"{raw}/rank_score.csv", usecols=["date", "act_symbol", "rank"])
    r = r[r.act_symbol.isin(uni)]
    r["v"] = r["rank"].map({"Strong Buy": 2, "Buy": 1, "Hold": 0, "Sell": -1, "Strong Sell": -2})
    r["d"] = day(r.date)
    q = r.groupby("d").v.agg(["mean", "count"])
    q = q[q["count"] > 500]["mean"]
    F["rank"] = at(q.shift(0).rename(index=lambda x: x + 1), 14)                                  # تُعرف من غدِ تاريخها
    F["drank"] = F["rank"] - F["rank"].shift(20)
    x = pd.read_csv(f"{raw}/eps_full.csv", usecols=["date", "act_symbol", "period", "period_end_date", "consensus"])
    x = x[x.act_symbol.isin(uni) & (x.period == "Next Year")]
    x["d"] = day(x.date)
    x = x.sort_values(["act_symbol", "d"])
    x["p"] = x.groupby(["act_symbol", "period_end_date"]).consensus.shift(4)
    x = x[x.p.notna()]
    x["v"] = np.sign(x.consensus - x.p)
    q = x.groupby("d").v.agg(["mean", "count"])
    q = q[q["count"] > 300]["mean"]
    F["rev"] = at(q.rename(index=lambda z: z + 1), 14)
    F["drev"] = F["rev"] - F["rev"].shift(20)
    F.to_pickle(out)
    print(F.notna().sum().to_dict())


def states(F):
    """أعلى خُمسٍ وأدناه من كلّ قراءة، مقيساً بما سبقه وحدَه (‏250 جلسة)."""
    S = {}
    for k in F.columns:
        if k == "mega":
            S["شركةٌ كبرى تعلن الليلة"] = F.mega > 0
            S["كبرى أعلنت البارحة"] = F.mega.shift(1) > 0
            continue
        p = F[k].rolling(250, min_periods=60)
        S[k + " أعلى خُمس"] = F[k] > p.quantile(.8).shift(1)
        S[k + " أدنى خُمس"] = F[k] < p.quantile(.2).shift(1)
    O = {}
    for k, m in S.items():
        a = np.zeros(n, bool)
        a[np.searchsorted(DD, F.index.values)] = m.fillna(False).values.astype(bool)
        O[k] = a
        O[k + " بلا إشارة"] = a & ~R.G.sig
    return O


def scan(F, out, s, need=2.0, rng=None):
    X, sg, C = R.load(out, s)
    ol = (int("".join(z for z in s if z.isdigit()) or 1)) ** .5
    old, new = (DD >= 17900) & (DD < R.CUT), DD >= R.CUT
    Y, ok = np.where(np.isfinite(X), X - 1, 0), np.isfinite(X)
    hits, tried = [], 0
    for nm, m in states(F).items():
        if rng is not None:                                                                       # ضابطٌ: الحالُ نفسُها مزاحةً في الزمن
            i0 = np.searchsorted(DD, 17900)
            m = np.r_[m[:i0], np.roll(m[i0:], rng)]
        z = []
        for e in (old, new):
            g = m & e
            k = ok[g].sum(0)
            y = Y[g]
            a = y.sum(0) / np.maximum(k, 1)
            sd = np.sqrt(np.maximum((np.where(ok[g], y - a, 0) ** 2).sum(0) / np.maximum(k, 1), 1e-12))
            t = a / sd * k ** .5 / ol
            t[(k < 30) | ((y < -.3) & ok[g]).sum(0).__lt__(2)] = np.nan
            z.append((k, a, t, ((y > 0) & ok[g]).sum(0) / np.maximum(k, 1)))
        w = np.minimum(z[0][2], z[1][2])
        tried += np.isfinite(w).sum()
        for j in np.where(np.nan_to_num(w, nan=-9) >= need)[0]:
            hits.append((w[j], nm, R.NAMES[j], [(int(q[0][j]), 100 * q[1][j], q[2][j], 100 * q[3][j]) for q in z], np.nanmean(C[m & ok[:, j], j])))
    return tried, hits


if __name__ == "__main__" and ARG:
    if ARG[0] == "mood":
        mood(*ARG[1:5])
    else:
        F = pd.read_pickle(ARG[1])
        for s in ARG[3:]:
            t, h = scan(F, ARG[2], s)
            ctl = [len(scan(F, ARG[2], s, rng=q)[1]) for q in (97, 211, 353, 487, 601, 743, 877, 1009)]
            print(f"══ {s}: {t} تجربة، ربح في العهدين {len(h)} · ولو كانت الأحوالُ عشوائيّة: {ctl}")
            seen = {}
            for w, nm, sh, z, c in sorted(h, key=lambda x: -x[0]):
                seen[nm] = seen.get(nm, 0) + 1
                if seen[nm] <= 2 and len(seen) <= 9:
                    print(f"  {nm} · {sh} ({c:.0f}$): " + " ثمّ ".join(f"{a} ليلة {b:+.1f}٪ t{t_:+.1f} نجح {d:.0f}٪" for a, b, t_, d in z))
        if "SPY" in ARG[3:]:                                                                      # أتزيد القراءاتُ ليلةَ الإشارة نفسَها قوّةً؟ (للحصّة لا للدخول)
            X, sg, C = R.load(ARG[2], "SPY")
            j = R.NAMES.index("صاعد -0.5 عرض 3")
            g = R.G.sig & np.isfinite(X[:, j]) & (DD >= 17900)
            x = X[:, j] - 1
            r = []
            for nm, m in states(F).items():
                a, b = x[g & m], x[g & ~m]
                if "بلا إشارة" not in nm and len(a) >= 25 and len(b) >= 25:
                    r.append(((a.mean() - b.mean()) / (a.var() / len(a) + b.var() / len(b)) ** .5, nm, len(a), 100 * (a > 0).mean(), 100 * a.mean(), 100 * (b > 0).mean(), 100 * b.mean()))
            print(f"ليالي الإشارة {g.sum()} · نجح {100 * (x[g] > 0).mean():.0f}٪ {100 * x[g].mean():+.1f}٪ · {len(r)} قسمة")
            for t, nm, k, w, a, wb, b in sorted(r, key=lambda z: -abs(z[0]))[:6]:
                print(f"  {nm}: {k} ليلة نجح {w:.0f}٪ {a:+.1f}٪ وسائرُها نجح {wb:.0f}٪ {b:+.1f}٪ (فرقٌ t {t:+.1f})")

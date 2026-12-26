"""‏H228 — شرطُ ظهور إشارة المنافس كما انكشف من أرقام صوره (2026-12-26)، وقيمتُه على التاريخ بأسعار عقودٍ فعليّة.

ثُبّتت شموعُ إشاراته بالسنت من «التأكيد» و«الإلغاء» والأهداف، فظهر أنّ الإشارةَ مرحلتان: تلاقي متوسّطٍ سريعٍ مع بطيءٍ طولُه نحو 40 شمعة
على شموع الرسم نفسِه، والشمعةُ المعدّة عنده أو بعده بشمعةٍ أو اثنتين، ثمّ لا تُعدّ إشارةً حتى يكسر السعرُ قمّتَها (كول) أو قاعَها (بوت) خلال عشرين شمعة.
الإلغاءُ من طرفها الآخر بخطوةٍ واحدة والأهدافُ خطواتٌ متساوية (3٪ لليوم، 1.5٪ للساعة، 1.5$ لصندوقَي المؤشّر على ربع الساعة).
«الشاهد» الآليّةُ نفسُها على كلّ شمعةٍ بلا شرط التلاقي. والخاناتُ: شركاتٌ حتى 2023 | هي بعدها | شركاتٌ لم تدخل البحث.
الأسعارُ من ‏post-no-preference/options على DoltHub، https://www.dolthub.com/repositories/post-no-preference/options (‏CC BY-SA 4.0).
    BARS=<شموع 5 دقائق> PYTHONPATH=<duckdb> python3 rival_signal.py <q.db> <مجلّد شموع الساعة>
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

FAST, SLOW, BOX = 2, 42, 20
HOLD = int(os.environ.get("HOLD", 5))                                  # جلساتُ الإمساك بالعقد


def haiken(o, h, lo, c):
    k = (o + h + lo + c) / 4
    f = np.empty(len(k))
    f[0] = (o[0] + c[0]) / 2
    for i in range(1, len(k)):
        f[i] = (f[i - 1] + k[i - 1]) / 2
    return f, np.maximum(h, np.maximum(f, k)), np.minimum(lo, np.minimum(f, k)), k


def cross(o, h, lo, c, s):
    """شمعةُ تلاقي السريع والبطيء في اتّجاه ‏s."""
    k = pd.Series((o + h + lo + c) / 4)
    v = ((k.ewm(span=FAST, adjust=False).mean() - k.ewm(span=SLOW, adjust=False).mean()) * s > 0).to_numpy()
    x = np.zeros(len(v), bool)
    x[1:] = v[1:] & ~v[:-1]
    x[:SLOW] = False
    return x


def walk(o, h, lo, at, hi, li, s, step, rel, last=60):
    """من شمعةٍ معدّةٍ إلى الكسر ثمّ إلى الهدف أو الإلغاء: شمعةُ الدخول، والربحُ نسبةً من السعر عند الهدف 1 و2 و4."""
    r = []
    for i in at:
        lv, ot = (hi[i], li[i]) if s > 0 else (li[i], hi[i])
        u = lv * step if rel else step
        st = ot - s * (ot * step if rel else step)
        for j in range(i + 1, min(i + BOX + 1, len(o))):
            if (lo[j] <= st) if s > 0 else (h[j] >= st):
                break
            if (h[j] > lv) if s > 0 else (lo[j] < lv):
                e = max(o[j], lv) if s > 0 else min(o[j], lv)
                g = []
                for n in (1, 2, 4):
                    t, v = lv + s * n * u, None
                    for m in range(j, min(j + last, len(o))):
                        if m > j and ((lo[m] <= st) if s > 0 else (h[m] >= st)):
                            v = (min(o[m], st) if s > 0 else max(o[m], st)) - e
                            break
                        if (h[m] >= t) if s > 0 else (lo[m] <= t):
                            v = (max(o[m], t) if s > 0 else min(o[m], t)) - e
                            break
                    g.append(100 * s * (v if v is not None else o[min(j + last, len(o) - 1)] - e) / e)
                r.append((i, j, *g))
                break
    return r


def names():
    old = {os.path.basename(f)[:-5] for f in glob.glob(os.path.join(K.HERE, "data", "*.json"))}
    return {n: False for n in sorted(old - K.FUNDS) if "_" not in n} | {n: True for f in sorted(glob.glob(os.path.join(HR, "*.json"))) if (n := os.path.basename(f)[:-5]) not in old and n not in K.FUNDS and n != "IBIT"}


def book(d, s, key, step, rel, thin, ha=True):
    """كلُّ صفقات الإشارة وشاهدُها لسلسلةٍ واحدة."""
    a = [d[k].to_numpy(float) for k in ("open", "high", "low", "close")]
    x = haiken(*a) if ha else a
    c = np.where(cross(*x, s))[0]
    r = []
    for tag, at in [(f"بعد {n}", c[c + n < len(d)] + n) for n in (0, 1, 2)] + [("شاهد", np.arange(SLOW, len(d) - 2, thin))]:
        r += [(key, tag, s, *z) for z in walk(a[0], a[1], a[2], at, x[1], x[2], s, step, rel)]
    return r


def show(t, cells, by):
    for s, nm in ((1, "كول"), (-1, "بوت")):
        for tag in ("بعد 0", "بعد 1", "بعد 2", "شاهد"):
            o = []
            for z in cells:
                q = t[(t.s == s) & (t.tag == tag) & z]
                m = q.groupby(by)[["g1", "g2", "g4"]].mean()
                o.append(f"{len(q)} نجح {100 * (q.g1 > 0).mean():.0f}·{100 * (q.g2 > 0).mean():.0f}·{100 * (q.g4 > 0).mean():.0f}٪ ربح {q.g1.mean():+.2f}·{q.g2.mean():+.2f}·{q.g4.mean():+.2f}٪ (t{m.g2.mean() / m.g2.std() * len(m) ** .5:+.1f})" if len(q) > 24 else str(len(q)))
            print(f"  {nm} {tag}: " + " | ".join(o))


def main(part):
    col = ["key", "tag", "s", "i", "j", "g1", "g2", "g4"]
    if part == "funds":
        for n, step in (("SPY", .00214), ("QQQ", .00214)):
            q = pd.read_csv(os.path.join(os.environ["BARS"], n + ".csv.gz")).rename(columns={"o": "open", "h": "high", "l": "low", "c": "close"})
            e = pd.to_datetime(q.t, unit="s", utc=True).dt.tz_convert("America/New_York")
            q["dd"] = (e.dt.tz_localize(None).dt.normalize() - pd.Timestamp(0)).dt.days
            q["m"] = (e.dt.hour * 60 + e.dt.minute - 570) // 15
            d = q.groupby(["dd", "m"]).agg(open=("open", "first"), high=("high", "max"), low=("low", "min"), close=("close", "last")).reset_index()
            t = pd.DataFrame([z for s in (1, -1) for z in book(d, s, n, step, True, 7)], columns=col)
            t["dd"] = d.dd.to_numpy()[t.j]
            print(f"══ {n} ربع ساعة منذ 2016 — حتى 2021 | بعدها")
            show(t, [t.dd < 18993, t.dd >= 18993], "dd")
        return
    if part == "hour":
        r = []
        for n in names():
            if not os.path.exists(os.path.join(HR, n + ".json")):
                continue
            d = K.hours(n)[0].reset_index(drop=True)
            r += [(int(d.dd[z[4]]), *z) for s in (1, -1) for z in book(d, s, n, .015, True, 23)]
        t = pd.DataFrame(r, columns=["dd", *col])
        mid = int(t.dd.median())
        print(f"══ {t.key.nunique()} شركةً على الساعة — النصفُ الأوّل | الثاني")
        show(t, [t.dd < mid, t.dd >= mid], "dd")
        return
    r, dd = [], {}
    for n, new in names().items():
        d = (K.hours(n)[1] if new else K.days(n)).reset_index(drop=True)
        d = d[d.dd >= 17700].reset_index(drop=True) if len(d) else d
        if len(d) > 150:
            dd[n] = d.dd.to_numpy()
            r += [(int(dd[n][z[4]]), new, *z) for s in (1, -1) for z in book(d, s, n, .03, True, 11)]
    t = pd.DataFrame(r, columns=["dd", "new", *col])
    cell = [~t.new & (t.dd < CUT), ~t.new & (t.dd >= CUT), t.new]
    print(f"══ {t.key.nunique()} شركةً على اليوم — السهمُ نفسُه (نجاحُ الهدف 1·2·4 وربحُ كلٍّ منها)")
    show(t, cell, "dd")
    m = K.days("SPY")
    c = duckdb.connect()
    c.execute(f"set threads=4; set memory_limit='8GB'; set enable_progress_bar=false; attach '{DB}' as z (read_only)")
    c.register("cal", pd.DataFrame({"dd": m.dd, "i": np.arange(len(m))}))
    print(f"══ العقدُ يُشترى بالعرض عند إغلاق يوم الكسر ويُباع بالطلب خلال {HOLD} جلسات")
    for s, side, mid, lo, hi in ((1, "كول", 1.05, 1.0, 1.14), (-1, "بوت", .95, .86, 1.0)):
        g = t[t.s == s].rename(columns={"key": "n"})[["n", "dd", "new", "tag"]].drop_duplicates()
        c.register("g0", g[["n", "dd"]].drop_duplicates().rename(columns={"n": "s"}))
        c.execute("create or replace temp table g as select * from g0")
        c.execute("create or replace temp table sp as " + K.SP)
        w = "true" if s > 0 else "false"
        e = c.execute(f"""with e as (select * from (select q.s,q.dd,q.ee,q.k,q.a,row_number() over (partition by q.s,q.dd order by abs(q.k/sp.u-{mid}),q.ee) rn
            from z.q q join g using(s,dd) join sp using(s,dd) where q.c={w} and q.a between .4 and 6 and q.b>=.85*q.a and q.ee-q.dd between {7 if HOLD == 5 else 2 * HOLD} and {40 if HOLD == 5 else 6 * HOLD} and q.k/sp.u between {lo} and {hi}) where rn=1)
            select e.*,b.i-a.i h,x.b bx from e join cal a on a.dd=e.dd join cal b on b.i between a.i+1 and a.i+{HOLD} join z.q x on x.s=e.s and x.ee=e.ee and x.k=e.k and x.c={w} and x.dd=b.dd""").df()
        p = e.pivot_table(index=["s", "dd", "ee", "k", "a"], columns="h", values="bx").reset_index()
        p = p[p[HOLD].notna()].merge(g.rename(columns={"n": "s"}), on=["s", "dd"])
        P, a, day = p[list(range(1, HOLD + 1))].to_numpy(float), p.a.to_numpy(float), p.dd.to_numpy()
        P = np.where(np.isnan(P), -1, P)
        cell = [~p.new & (p.dd < CUT), ~p.new & (p.dd >= CUT), p.new]
        for tag in ("بعد 0", "بعد 1", "بعد 2", "شاهد"):
            for k in ("الكلُّ عند +40٪", "الكلُّ عند ×2", "بلا هدف"):
                v, o = out(P, a, *RULES[k]), []
                for z in cell:
                    q = ((p.tag == tag) & z).to_numpy()
                    y = pd.Series(v[q]).groupby(day[q]).mean()
                    o.append(f"{q.sum()}ع {100 * (v[q] > 0).mean():.0f}٪ {v[q].mean():+.0f}٪ (t{y.mean() / y.std() * len(y) ** .5:+.1f})" if q.sum() > 24 else f"{q.sum()}ع")
                print(f"  {side} {tag} · {k}: " + " | ".join(o))


if __name__ == "__main__":
    main(os.environ.get("PART", "day"))

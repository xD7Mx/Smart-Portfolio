"""‏H149 — أيُّ ليالي القوّة أقوى؟ ما يُقرأ عند الإغلاق يقسمها ثلاثةَ أثلاث، ويُقاس الفرقُ بين أعلاها وأدناها في عهدين منفصلين (‏1990–2012 · ‏2013–2026).

    python strong_split.py          # كلُّ قراءة: ربحُ الأمر ونجاحُه في كلّ ثلث، و‏t الفرق في كلّ عهد — لا يُعتمد إلا ما اتّفق عليه العهدان بـ‏t ‏3 فأكثر معاً

السعرُ محسوبٌ من VIX1D، والعقدان عند ‎−0.5 بعرض نقطةٍ واحدة قبل العمولة."""
import sys, json, io, contextlib, os
sys.argv = ["x", ".35", "250"]
import numpy as np
with contextlib.redirect_stdout(io.StringIO()):
    import both_paths as P
G, D, n, yr, sig = P.G, P.D, P.n, P.yr, P.sig
Q = G.Q
C, W = G.C[:, 1], G.W[:, 1]
pl = W - C
ix = {d: i for i, d in enumerate(D.d)}


def bars(s):
    """إغلاقاتُ رمزٍ على أيّام S&P 500."""
    r = json.load(open(f"data/daily/{s}.json"))["chart"]["result"][0]
    o, q = np.full(n, np.nan), r["indicators"].get("adjclose", r["indicators"]["quote"])[0]
    for t, c in zip(r["timestamp"], q.get("adjclose") or q["close"]):
        i = ix.get(P.T.datetime.fromtimestamp(t + r["meta"]["gmtoffset"], P.T.timezone.utc).date().isoformat())
        if i is not None and c:
            o[i] = float(c)
    return o


roll = Q.R.roll
lag = lambda x, k: np.r_[np.full(k, np.nan), x[:-k]]     # noqa: E731
ret = lambda x, k: x / lag(x, k) - 1                       # noqa: E731
top = lambda x, k: (x >= roll(x, k, np.max)).astype(float)  # noqa: E731
c, u = D.c, D.v1 / 100 / np.sqrt(252)
F = {"VIX": D.vix, "VIX اليوم": ret(D.vix, 1), "VIX خمسة": ret(D.vix, 5), "VIX1D÷VIX": D.v1 / D.vix, "VIX9D÷VIX": D.v9 / D.vix,
     "حركةُ اليوم": ret(c, 1) / lag(u, 1), "حركةُ يومين": ret(c, 2) / u, "حركةُ خمسة": ret(c, 5) / u, "حركةُ عشرين": ret(c, 20) / u, "حركةُ 120": ret(c, 120),
     "مكانُ الإغلاق": Q.pos, "فوق متوسّط 200": c / D.ma - 1, "RSI2": Q.rsi2, "مدى اليوم": (D.h - D.l) / c / u,
     "ليالي قوّةٍ في عشرة": lag(np.convolve(sig, np.ones(10), "full")[:n], 1), "ليالي قوّةٍ في ستّين": lag(np.convolve(sig, np.ones(60), "full")[:n], 1)}
r1 = np.r_[np.nan, np.diff(np.log(c))]
rv = lambda k: np.r_[np.full(k - 1, np.nan), [r1[i - k + 1:i + 1].std() for i in range(k - 1, n)]]   # noqa: E731
F["تذبذبُ 10 ÷ المسعَّر"], F["تذبذبُ 5 ÷ 20"] = rv(10) / u, rv(5) / rv(20)
E = {s: bars(s) for s in ("NDX", "RUT", "DIA", "MID", "IXIC", "XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY", "TLT", "GLD", "IEF", "EEM", "SOX", "VIX3M")}
F["عددُ المؤشّرات عند القمّة"] = sum(top(E[s], 20) for s in ("IXIC", "RUT", "MID"))
F["عددُ القطاعات عند القمّة"] = sum(top(E[s], 20) for s in ("XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"))
F["الدفاعيّةُ أمام الدوريّة"] = ret(E["XLP"], 5) + ret(E["XLU"], 5) - ret(E["XLK"], 5) - ret(E["XLY"], 5)
F["ناسداك أمام S&P خمسة"] = ret(E["IXIC"], 5) - ret(c, 5)
F["راسل أمام S&P خمسة"] = ret(E["RUT"], 5) - ret(c, 5)
F["السنداتُ اليوم"], F["الذهبُ اليوم"], F["السنداتُ خمسة"], F["أشباهُ الموصّلات خمسة"] = ret(E["TLT"], 1), ret(E["GLD"], 1), ret(E["TLT"], 5), ret(E["SOX"], 5)
F["VIX÷VIX3M"] = D.vix / E["VIX3M"]
g = os.environ.get("DIX")
if g:
    import csv
    for nm, k in (("جاما أمس", 3), ("DIX أمس", 2)):
        o = np.full(n, np.nan)
        for x in list(csv.reader(open(g)))[1:]:
            if x[0] in ix:
                o[ix[x[0]]] = float(x[k])
        F[nm] = lag(o, 1)
F["يومُ الأسبوع"] = np.array([P.T.date.fromisoformat(a).weekday() for a in D.d], float)
F["يومُ الشهر"] = np.array([int(a[8:10]) for a in D.d], float)

if __name__ == "__main__":
    ok = sig & ~np.isnan(pl)
    print(f"ليالي {ok.sum()} · ربحُ الأمر {np.nanmean(pl[ok]):+.2f}$ على {np.nanmean(C[ok]):.0f}$")
    out = []
    for nm, x in F.items():
        row, ts = [], []
        for lo, hi in ((1990, 2013), (2013, 2027)):
            m = ok & (yr >= lo) & (yr < hi) & np.isfinite(x)
            if m.sum() < 150:
                row.append("—"); ts.append(0.0); continue
            a, b = np.quantile(x[m], [1 / 3, 2 / 3])
            L, H = pl[m & (x <= a)], pl[m & (x >= b)]
            M = pl[m & (x > a) & (x < b)]
            t = (H.mean() - L.mean()) / np.sqrt(H.var() / len(H) + L.var() / len(L)); ts.append(t)
            row.append(f"{L.mean():+5.1f} {M.mean() if len(M) else 0:+5.1f} {H.mean():+5.1f} (نجح {100*(L>0).mean():.0f}·{100*(H>0).mean():.0f}) t {t:+.1f}")
        out.append((min(abs(ts[0]), abs(ts[1])) * (1 if ts[0] * ts[1] > 0 else -1), nm, row))
    for s, nm, row in sorted(out, reverse=True):
        print(f"{nm:<26} {row[0]:<48} | {row[1]}")

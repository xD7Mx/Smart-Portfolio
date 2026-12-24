"""‏H153 — عقدا الصباح: غداةَ ليلة القوّة، أو متى بلغ S&P 500 مستواها عند 11:00، يُباع بوتٌ لليوم نفسِه ويُشترى الذي تحته بثلاث نقاط.

    python morning_pair.py [نسبةُ ما يدفعه السوقُ من تقديرنا 0.93]

الثمنُ من VIX1D لحظةَ الشراء (‏data/daily/VIX1D_1h.json منذ مارس 2024) بما بقي من حركة اليوم في العقود الحقيقيّة (‏LEFT)، ولعشر سنواتٍ من VIX1D أمس
بالنسبة نفسِها. والشموعُ في data/ibkr/SPY.csv.gz. العمولةُ 2.29$ وفارقُ السعر 1.5 سنت. والنسبةُ من عقود SPY في 21 ديسمبر (‏pair_price_check.py)."""
import contextlib
import datetime as dt
import io
import json
import os
import sys
from zoneinfo import ZoneInfo

RATE = float(sys.argv[1]) if len(sys.argv) > 1 else .93
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.argv = ["x"]
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

with contextlib.redirect_stdout(io.StringIO()):
    import both_paths as P
G, D, n, sig, yr = P.G, P.D, P.n, P.sig, P.yr
Q, F, u, NY = G.Q, G.F, G.u, ZoneInfo("America/New_York")
LEFT = ([.25, .5, 1, 1.5, 2, 3, 4, 5], [.87, .83, .745, .655, .58, .46, .34, .25])
TIMES, FEE = (630, 660, 720, 780), 2.29


def put(k, s):
    d = np.log(F / k) / s + s / 2
    return k * Q.cdf(s - d) - F * Q.cdf(-d)


def gain(s, move, z, w):
    """ربحُ العقدين بالدولار: الانحرافُ لما بقي من اليوم، والحركةُ حتى إغلاقه."""
    k = np.floor(F * np.exp(z * s) + 1e-9)
    v = [put(x, s * np.maximum(1 - .10 * np.clip(np.log(x / F) / s, -2.5, 2.5), .3)) for x in (k, k - w)]
    return 100 * (v[0] - v[1]) - 1.5 - 100 * np.clip(k - F * np.exp(move), 0, w) - FEE


def days():
    """لكلّ يومٍ ووقت: سعرُ المؤشّر حينئذٍ، وVIX1D لحظتَها إن عُرف."""
    r = json.load(open(os.path.join(HERE, "data", "daily", "VIX1D_1h.json")))["chart"]["result"][0]
    v = {}
    for t, o in zip(r["timestamp"], r["indicators"]["quote"][0]["open"]):
        z = dt.datetime.fromtimestamp(t, NY)
        if o and z.minute == 30:
            v.setdefault(z.date().isoformat(), {})[z.hour + .5] = o
    b = pd.read_csv(os.path.join(HERE, "data", "ibkr", "SPY.csv.gz"))
    ts = pd.to_datetime(b.t, unit="s", utc=True).dt.tz_convert("America/New_York")
    b["d"], b["m"] = ts.dt.strftime("%Y-%m-%d"), ts.dt.hour * 60 + ts.dt.minute
    ix, out = {d: i for i, d in enumerate(D.d)}, []
    for d, x in b[(b.m >= 570) & (b.m < 960)].groupby("d"):
        i = ix.get(d)
        if i is None or i < 205 or len(x) < 70 or not np.isfinite(u[i - 1]):
            continue
        line = max(np.mean(D.c[i - 199:i]), np.max(D.c[i - 19:i]))
        for t in TIMES:
            p = x.c.values[np.searchsorted(x.m.values, t - 5)] / x.c.values[-1] * D.c[i]
            h = v.get(d) or {}
            now = np.interp(t / 60, sorted(h), [h[a] for a in sorted(h)]) / 100 / 252 ** .5 * np.interp((t - 570) / 60, *LEFT) if len(h) >= 4 else np.nan
            out.append((yr[i], t, bool(sig[i - 1]), p >= line, u[i - 1], now, np.log(D.c[i] / p)))
    return pd.DataFrame(out, columns=["y", "t", "after", "hit", "u", "s", "move"])


def say(q):
    return f"{len(q)} · نجح {100 * np.mean(q > 0):.0f}% · {q.mean():+.1f}$ (t {q.mean() / q.std() * len(q) ** .5:+.1f})" if len(q) > 9 else "—"


if __name__ == "__main__":
    R = days()
    for rate in (1.0, RATE):
        print(f"══ السوقُ يدفع {rate:.2f} من تقديرنا للحركة الباقية")
        for t in TIMES:
            a = R[R.t == t]
            r = np.nanmedian(a.s / a.u)
            for nm, m in (("غداةَ ليلة القوّة", a.after), ("بلغ المستوى", a.hit)):
                x, y = a[m & a.s.notna()], a[m]
                g = gain(y.u.values * r * rate, y.move.values, -.5, 3)
                print(f"  {t // 60}:{t % 60:02d} {nm}: بالمؤشّر لحظتَها منذ 3/2024 {say(gain(x.s.values * rate, x.move.values, -.5, 3))} | عشرُ سنوات {say(g)} · حتى 2021 {say(g[y.y.values < 2022])} · بعدها {say(g[y.y.values >= 2022])}")

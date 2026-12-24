"""H190 — عقدُ شركةٍ رخيصٌ ينتهي في يومه يُشترى في ساعاته الأخيرة باتّجاه يومه (المنافس 2026-12-24: ‏MSFT 465 كول بـ0.20$ فبلغ 1.38$)

لا أسعارَ عقودٍ لهذه الساعات، فالثمنُ محسوبٌ بحركة السهم نفسِه في الساعات ذاتها من ستّين جلسةً قبلها، مرفوعةً بنشاط يومه — والربحُ من الاتّجاه وحده لا من رخصٍ مفترض.
    HOURS=<مجلّد شموع الساعة> python expiry_hours.py
"""
import glob
import json
import math
import os
import sys

import numpy as np
import pandas as pd

N = lambda z: .5 * (1 + np.vectorize(math.erf)(z / math.sqrt(2)))        # noqa: E731
SEEN = {os.path.basename(p)[:-5] for p in glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "*.json"))}


def opt(S, K, s, side):
    d = np.log(S / K) / s + s / 2
    return np.where(side > 0, S * N(d) - K * N(d - s), K * N(s - d) - S * N(-d))


def load(p):
    r = json.load(open(p))["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    x = pd.DataFrame({k: q[k] for k in ("open", "high", "low", "close", "volume")}, index=pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("America/New_York")).dropna()
    x["d"], x["b"] = x.index.date, (x.index.hour * 60 + x.index.minute - 570) // 60
    x = x[(x.b >= 0) & (x.b < 7)].drop_duplicates(["d", "b"])
    n = x.groupby("d").b.nunique()
    return x[x.d.isin(n[n == 7].index)]


def rows(p, cut):
    """قرارٌ عند نهاية الشمعة cut-1: (13:30 ⇐ ‏cut=4 · 14:30 ⇐ ‏cut=5)."""
    x = load(p)
    if len(x) < 700:
        return None
    c, h, lo, o = (x.pivot(index="d", columns="b", values=k) for k in ("close", "high", "low", "open"))
    S, end, half = c[cut - 1], c[6], o[6]
    rest, last = np.log(end / S), np.log(end / half)
    sig, sl = rest.rolling(60).std().shift(1), last.rolling(60).std().shift(1)
    H, L = h[range(cut)].max(axis=1), lo[range(cut)].min(axis=1)
    rng = (H - L) / S
    act = (rng / rng.rolling(60).mean().shift(1)).clip(.6, 2.5)
    pc = end.shift(1)
    hc = (o + h + lo + c) / 4
    ho = o[0].copy()
    for b in range(1, cut):
        ho = (ho + hc[b - 1]) / 2
    return pd.DataFrame({"sym": os.path.basename(p)[:-5], "S": S, "end": end, "half": half, "sig": sig * (1 + act) / 2, "sl": sl * (1 + act) / 2, "day": S / pc - 1, "sd": np.log(S / pc).rolling(60).std().shift(1),
                         "pos": (S - L) / (H - L), "ha": np.sign(hc[cut - 1] - ho), "act": act}).dropna()


def say(t, name):
    if len(t) < 60:
        return f"{name}: {len(t)} قليل"
    g = t.groupby(level=0).r.mean()
    return f"{name}: {len(t)} عقداً في {len(g)} يوماً · نجح {100 * (t.r > 0).mean():.0f}٪ · المتوسّط {100 * t.r.mean():+.0f}٪ · t {g.mean() / g.std() * math.sqrt(len(g)):+.1f} · أيّامٌ خضراء {100 * (g > 0).mean():.0f}٪ · ×5 فأكثر {100 * (t.r >= 4).mean():.0f}٪"


def main():
    fs = sorted(glob.glob(os.path.join(os.environ["HOURS"], "*.json")))
    for cut, at in ((4, "13:30"), (5, "14:30")):
        T = pd.concat([r for p in fs if (r := rows(p, cut)) is not None])
        T.index = pd.to_datetime(T.index)
        z = T.day / T.sd
        mk = T.groupby(level=0).day.median().reindex(T.index).values
        for far in (.4, .8):
            for how in ("إلى الإغلاق", "قبله بنصف ساعة"):
                out = []
                for nm, side in (("باتّجاه اليوم (‏1σ) وعند طرفه وشموعُه معه", np.where((z > 1) & (T.pos > .8) & (T.ha > 0), 1, np.where((z < -1) & (T.pos < .2) & (T.ha < 0), -1, 0))),
                                 ("ومعه السوقُ كلُّه", np.where((z > 1) & (T.pos > .8) & (T.ha > 0) & (mk > .003), 1, np.where((z < -1) & (T.pos < .2) & (T.ha < 0) & (mk < -.003), -1, 0))),
                                 ("بعكس اليوم من طرفه", np.where((z > 1) & (T.pos > .8), -1, np.where((z < -1) & (T.pos < .2), 1, 0))),
                                 ("كولُ كلّ يوم", np.ones(len(T))), ("بوتُ كلّ يوم", -np.ones(len(T)))):
                    K = T.S * np.exp(side * far * T.sig)
                    p = opt(T.S.values, K.values, T.sig.values, side)
                    pay = p * 1.05 + .02 + .0229
                    got = np.where(side > 0, np.maximum(T.end - K, 0), np.maximum(K - T.end, 0)) - .0229 * (how != "إلى الإغلاق") if how == "إلى الإغلاق" else opt(T.half.values, K.values, T.sl.values, side) * .95 - .01 - .0229
                    t = T.assign(r=got / pay - 1, p=pay)[(side != 0) & (pay >= .10) & (pay <= 2.5)]
                    fri = t[t.index.dayofweek == 4]
                    out.append("  " + say(t, nm) + " || الجمعة: " + say(fri, "") + " || غيرُ المرئيّ: " + say(t[~t.sym.isin(SEEN)], ""))
                print(f"══ قرارُ {at} · حدٌّ أبعدُ بـ{far:g} من حركة ما بقي · {how}")
                print("\n".join(out))


if __name__ == "__main__":
    sys.exit(main())

"""‏H130 — التدفّقُ بمعيار المالك: بوتٌ لليوم نفسِه متى اتّفق المحورُ والأطرُ السبعةُ كلُّها على الهبوط أوّلَ مرّةٍ بين 10:00 و14:00.

المالك 2026-12-23: «لم يكن لديه معيارٌ يعرف متى يدخل فيه، أو المحورُ أو الإطارات التي تجعله يتوقّف عندما تكون الصفقةُ عكسَ المسار».
شموعُ الخمس دقائق من IBKR لعشر سنوات. الأسئلةُ السبعة: محورُ اليوم · متوسّطُ اليوم بالحجم · الافتتاح · متوسّطُ مئتَي شمعة · متوسّطُ عشرين ساعة ·
إغلاقُ أمس من متوسّط عشرين يوماً · سعرُ ما قبل نصف ساعة. وثمنُ العقد من مؤشّر الخوف
لحظتَها (إغلاقُ أمس يرتفع خمسةً لكلّ واحدٍ يهبطه السوق)، معايَراً لكلّ ساعةٍ ونصفِ مدّةٍ ليزيد 5٪ على ما تحقّق في كلّ الأيّام؛ ثمّ يُعاد بعقدٍ أغلى.

    python3 scripts/research/saqr_paths/flow_agree.py [غلاءُ العقد في أيّام الاتّفاق ٪، مثلاً 19] [call] [أقلُّ اتّفاق 7]
‏call (‏H160): الجهةُ الأخرى — كولٌ متى اتّفقت الأطرُ على الصعود. و5 يعني ستّةً معه وواحداً ضدّه.
      # الشموعُ في data/ibkr/{SPY,QQQ}.csv.gz
"""
import csv
import datetime as dt
import gzip
import json
import math
import os
import sys
from zoneinfo import ZoneInfo

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SYMS, FAR, TAKE = ("SPY", "QQQ"), 0.003, 4.0                  # الحدُّ تحت السعر · الهدفُ من ثمن الشراء (ولا وقف)
SLOW, HOURS, DAYS, BACK = 200, 240, 20, 6                        # متوسّطا الخمس دقائق (240 شمعةً = عشرون ساعة) · أيّامُ المتوسّط · نصفُ ساعة
CALL, NEED = "call" in sys.argv, int(sys.argv[3]) if len(sys.argv) > 3 else 7
D = 1 if CALL else -1
NY, LEVEL, BETA, PREM = ZoneInfo("America/New_York"), {"SPY": 735.0, "QQQ": 675.0}, 5.0, 1.05
cdf = lambda x: .5 * (1 + math.erf(x / 2 ** .5))                        # noqa: E731


def load(sym):
    days = {}
    for r in csv.DictReader(gzip.open(os.path.join(HERE, "data", "ibkr", sym + ".csv.gz"), "rt")):
        t = dt.datetime.fromtimestamp(int(r["t"]), NY)
        k = (t.hour * 60 + t.minute - 570) // 5
        if 0 <= k < 78:
            days.setdefault(t.date(), {})[k] = [float(r[x]) for x in ("o", "h", "l", "c", "v")]
    ds = [d for d in sorted(days) if len(days[d]) >= 77 and 0 in days[d] and 77 in days[d]]
    A = np.full((len(ds), 78, 5), np.nan)
    for i, d in enumerate(ds):
        for k, v in days[d].items():
            A[i, k] = v
        for k in range(1, 78):
            if np.isnan(A[i, k, 0]):
                A[i, k], A[i, k, 4] = A[i, k - 1], 0
    return ds, A


def ema(x, n):
    a, y = 2 / (n + 1), np.empty_like(x)
    y[0] = x[0]
    for i in range(1, len(x)):
        y[i] = y[i - 1] + a * (x[i] - y[i - 1])
    return y


def put(S, K, s):
    if s <= 0:
        return max(D * (S - K), 0)
    d = math.log(S / K) / s + s / 2
    if CALL:
        return S * cdf(d) - K * cdf(d - s)
    return K * cdf(s - d) - S * cdf(-d)


def agree(A):
    n, C = len(A), A[:, :, 3]
    H, L, O, cl, f = A[:, :, 1].max(1), A[:, :, 2].min(1), A[:, 0, 0], C[:, 77], C.ravel()
    vol, typ = np.cumsum(A[:, :, 4], 1), A[:, :, 1:4].mean(2)
    vwap = np.cumsum(typ * A[:, :, 4], 1) / np.maximum(vol, 1)
    piv, pc = np.r_[np.nan, ((H + L + cl) / 3)[:-1]], np.r_[np.nan, cl[:-1]]
    ma = np.r_[np.full(DAYS, np.nan), [cl[i - DAYS:i].mean() for i in range(DAYS, n)]]
    back = np.concatenate([np.repeat(O[:, None], BACK, 1), C[:, :-BACK]], 1)
    return np.stack([np.sign(C - piv[:, None]), np.sign(C - vwap), np.sign(C - O[:, None]), np.sign(C - ema(f, SLOW).reshape(n, 78)), np.sign(C - ema(f, HOURS).reshape(n, 78)),
                     np.sign(pc - ma)[:, None] * np.ones((1, 78)), np.sign(C - back)], 2)


def main():
    dear = 1 + float(sys.argv[1]) / 100 if len(sys.argv) > 1 else 1.0
    r = json.load(open(os.path.join(HERE, "data", "daily", "VIX.json")))["chart"]["result"][0]
    vix = {dt.datetime.fromtimestamp(t, NY).date(): x for t, x in zip(r["timestamp"], r["indicators"]["quote"][0]["close"]) if x}
    for sym in SYMS:
        ds, A = load(sym)
        n, C, m = len(ds), A[:, :, 3], agree(A)
        tot, pc, rem, late = -D * m.sum(2), np.r_[np.nan, C[:-1, 77]], np.log(C[:, 77:] / C), np.array([d.year >= 2022 for d in ds])
        base = np.array([np.nan] + [vix.get(ds[i - 1], np.nan) for i in range(1, n)])[:, None] * np.exp(-BETA * np.log(C / pc[:, None])) / 100 / math.sqrt(252)
        sg = np.full((n, 78), np.nan)
        for k in range(5, 54):
            for h in (False, True):
                g = (late == h) & ~np.isnan(base[:, k])
                g[:60] = False
                sg[g, k] = base[g, k] * np.abs(rem[g, k]).mean() / (base[g, k].mean() * math.sqrt(2 / math.pi)) * PREM
        out = []
        for need in (-NEED, -99):                                          # المعيارُ · وبلا معيارٍ عند 10:10
            z = []
            for i in range(60, n):
                k = next((k for k in range(5, 54) if tot[i, k] <= need), None) if need == -NEED else 7
                if k is None or np.isnan(sg[i, k]):
                    continue
                g, s = LEVEL[sym] / C[i, k], sg[i, k] * (dear if need == -NEED else 1)
                K = float(round(LEVEL[sym] * (1 + D * FAR)))
                p = put(LEVEL[sym], K, s) + .015
                hit = any(put(g * A[i, j, 1 if CALL else 2], K, s * math.sqrt((77.5 - j) / (77.5 - k))) >= TAKE * p for j in range(k + 1, 77))
                v = TAKE * p if hit else max(put(g * C[i, 76], K, s * math.sqrt(1.5 / (77.5 - k))) - .015, 0)
                z.append((ds[i].year, 100 * p + .65, 100 * v - (.65 if v else 0)))
            z = np.array(z)
            x = z[:, 2] / z[:, 1] - 1
            out.append(f"{len(x)} يوماً، نجح {100 * np.mean(x > 0):.0f}٪، الثمن {np.median(z[:, 1]):.0f}$، المتوسط {100 * x.mean():+.0f}٪ (t {x.mean() / x.std() * len(x) ** .5:+.1f})"
                       + ("" if need != -NEED else "، بالسنة " + " ".join(f"{int(y)}:{100 * x[z[:, 0] == y].mean():+.0f}٪" for y in np.unique(z[:, 0]))))
        print(f"══ {sym} {ds[0]} → {ds[-1]}\n  {'صاعدة' if CALL else 'هابطة'} بـ{NEED} فأكثر: {out[0]}\n  بلا معيار: {out[1]}")
        print("  ديسمبر عند 10:10 (‎−7 = اتّفقت):", {ds[i].isoformat()[5:]: int(tot[i, 7]) for i in range(n - 6, n)})


def recent(dear):
    """محفظةٌ من 866.70$ بعقدٍ من SPY بحدّ خُمسها، على مؤشّر اليوم الواحد لحظةَ الدخول (‏data/daily/VIX1D_1h.json من ياهو، منذ مارس 2024) ونسبةِ ما دُفع إليه
    في عقود 21 و22 ديسمبر الحقيقيّة — وكلُّ ثلاث جلساتٍ بداية."""
    r = json.load(open(os.path.join(HERE, "data", "daily", "VIX1D_1h.json")))["chart"]["result"][0]
    hours = {}
    for t, x in zip(r["timestamp"], r["indicators"]["quote"][0]["open"]):
        z = dt.datetime.fromtimestamp(t, NY)
        if x and z.minute == 30:
            hours.setdefault(z.date(), {})[z.hour + .5] = x
    for sym, mult in (("SPY", 1.0), ("QQQ", 1.32)):
        ds, A = load(sym)
        tot, C, S, got = -D * agree(A).sum(2), A[:, :, 3], LEVEL[sym], {}
        for i in range(60, len(ds)):
            h, k = hours.get(ds[i]) or {}, next((k for k in range(5, 54) if tot[i, k] <= -NEED), None)
            if len(h) < 4 or k is None:
                continue
            at = (k + 1) / 12
            s = np.interp(9.5 + at, sorted(h), [h[x] for x in sorted(h)]) / 100 / math.sqrt(252) * mult * dear * np.interp(at, [.25, .5, 1, 1.5, 2, 3, 4, 5], [.87, .83, .745, .655, .58, .46, .34, .25])
            g, K = S / C[i, k], round(S * (1 + D * FAR))
            p = put(S, K, s) + .015
            hit = any(put(g * A[i, j, 1 if CALL else 2], K, s * math.sqrt((77.5 - j) / (77.5 - k))) >= TAKE * p for j in range(k + 1, 77))
            got[ds[i]] = (100 * p + .65, 100 * (TAKE * p if hit else max(put(g * C[i, 76], K, s * math.sqrt(1.5 / (77.5 - k))) - .015, 0)) - .65)
        x = np.array([(d.year * 10 + (d.month - 1) // 3 + 1, b / a - 1, b - a) for d, (a, b) in got.items()])
        print(f"  منذ مارس 2024 {sym}: {len(x)} صفقة، نجح {100 * np.mean(x[:, 1] > 0):.0f}٪، المتوسط {100 * x[:, 1].mean():+.0f}٪ (t {x[:, 1].mean() / x[:, 1].std() * len(x) ** .5:+.1f})، صافي عقدٍ واحد بالربع "
              + " ".join(f"{int(q)}:{x[x[:, 0] == q, 2].sum():+.0f}$" for q in np.unique(x[:, 0])))
        if sym == "SPY":
            days, end = sorted(hours), []
            for s0 in range(0, len(days) - 60, 3):
                cash = 866.7
                for d in days[s0:s0 + 60]:
                    a, b = got.get(d, (1e9, 0))
                    cash += (b - a) if a <= .2 * cash else 0
                end.append(cash / 866.7 - 1)
            print(f"  محفظةٌ من 866.70$ بعد ستّين جلسة: الوسيط {100 * np.median(end):+.0f}٪، ورابحةٌ {100 * np.mean(np.array(end) > 0):.0f}٪ من {len(end)} بداية")


if __name__ == "__main__":
    main()
    recent(1.08 if len(sys.argv) < 2 else 1 + float(sys.argv[1]) / 100)

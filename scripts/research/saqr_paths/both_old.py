"""‏H164 على ما لم تُختَر عليه: «العقدان معاً» يومَ اتّفاق الهبوط، على عشر السنوات الأسبق (2006–2016) وعلى IWM، ومعها 2016–2026 للمقارنة.

القاعدةُ مجمَّدةٌ كما في ‏both_sides.py: أوّلُ شمعةٍ تتّفق فيها القراءاتُ السبع على الهبوط بين 10:00 و14:00، وكولٌ وبوتٌ لليوم نفسِه على بُعد 0.25٪، إلى الإغلاق.
ومعها الصيغةُ الأرخص للمحفظة الصغيرة: الإشارةُ قبل 12:00 والشراءُ 15:00.
والثمنُ هنا لا ينظر إلى المستقبل: مؤشّرُ الخوف من إغلاق أمس مُعدَّلاً بحركة الصباح، ومضبوطاً على ما تحرّكه السوقُ فعلاً في آخر 500 جلسةٍ من الساعة نفسِها، وفوقه 5٪.
ولم تكن لهذه الصناديق عقودٌ تنتهي كلَّ يومٍ قبل 2022؛ فالامتحانُ هنا لسلوك السوق: هل يتحرّك بعد الاتّفاق أكثر ممّا يُسعَّر؟
يعمل على الخادم حيث الشموع (‏ibkr_measure)، ومحلّيّاً بـBARS=<مجلّد الشموع>.
"""
import csv
import datetime as dt
import gzip
import math
import os
import sys
from zoneinfo import ZoneInfo

import numpy as np

sys.argv = ["x"]
import flow_agree as F                           # noqa: E402

BARS, HERE, NY = os.environ.get("BARS", "/d"), os.path.dirname(os.path.abspath(F.__file__)), ZoneInfo("America/New_York")
BACK, BETA, PREM, PX = 500, 5.0, 1.05, {"QQQ": 670.0, "IWM": 266.0}                  # سعرُ الصندوق اليوم: عليه تُدوَّر الأسعارُ وتُحسب العمولة
NN = np.vectorize(lambda x: .5 * (1 + math.erf(x / 2 ** .5)), otypes=[float])


def vix():
    out = {}
    for ln in open(os.path.join(HERE, "vix_close.txt"), encoding="utf-8"):
        if ln[:1] != "#":
            y, *v = ln.split()
            out.update({dt.date(int(y), int(x[:2]), int(x[2:4])): float(x[5:]) for x in v})
    return out


def load(name):
    days = {}
    with gzip.open(os.path.join(BARS, name + ".csv.gz"), "rt") as f:
        for r in csv.DictReader(f):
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


def opt(S, K, s, call):
    d = np.log(S / K) / s + s / 2
    v = S * NN(d) - K * NN(d - s)
    return np.maximum(v if call else v - S + K, 0)


def main():
    V = vix()
    for name in ("SPY-old", "QQQ-old", "SPY", "QQQ", "IWM", "DIA"):
        if not os.path.exists(os.path.join(BARS, name + ".csv.gz")):
            print(f"══ {name}: لا شموعَ له")
            continue
        ds, A = load(name)
        if len(ds) < 400:
            print(f"══ {name}: {len(ds)} يوماً فقط")
            continue
        n, C, tot = len(ds), A[:, :, 3], F.agree(A).sum(2)
        keys, j, pv = sorted(V), 0, np.full(n, np.nan)
        for i, d in enumerate(ds):                                              # آخرُ إغلاقٍ لمؤشّر الخوف قبل اليوم
            while j < len(keys) and keys[j] < d:
                j += 1
            pv[i] = V[keys[j - 1]] if j else np.nan
        pc = np.r_[np.nan, C[:-1, 77]]
        base = pv[:, None] * np.exp(-BETA * np.log(C / pc[:, None])) / 100 / math.sqrt(252)
        q = np.abs(np.log(C[:, 77:] / C)) / (base * math.sqrt(2 / math.pi))
        cs = np.nancumsum(np.where(np.isnan(q), 0, q), 0)
        sg = np.full((n, 78), np.nan)
        for i in range(120, n):
            a = max(1, i - BACK)
            sg[i] = base[i] * (cs[i - 1] - cs[a - 1]) / (i - a) * PREM
        yr, yrs = np.array([d.year for d in ds]), (ds[-1] - ds[120]).days / 365.25
        print(f"══ {name} · {ds[120]} ← {ds[-1]}")
        px = PX.get(name[:3], 735.0)
        for nm, m, at in (("اتّفاقُ الهبوط (النظريّة)", tot <= -7, 0), ("اتّفاقُ الهبوط قبل 12:00 والشراءُ 15:00", tot <= -7, 65), ("اتّفاقُ الصعود", tot >= 7, 0),
                          ("كلُّ الأيّام 10:10", np.arange(78)[None].repeat(n, 0) >= 7, 0), ("كلُّ الأيّام 15:00", np.arange(78)[None].repeat(n, 0) >= 7, 65)):
            m = m.copy()
            m[:, :5] = m[:, 30 if at else 54:] = False
            f = np.where(m.any(1), m.argmax(1), -1)
            f[:120] = -1
            i = np.where(f >= 0)[0]
            k = np.full(len(i), at) if at else f[i]
            s, g = sg[i, k], px / A[i, k + 1, 0]                               # كلُّ يومٍ يُقاس إلى سعر الصندوق اليوم
            S1, z = g * C[i, 77], np.log(C[i, 77] / A[i, k + 1, 0]) / s
            for dear in (1.0, 1.1) if nm.startswith("اتّفاقُ الهبوط") else (1.0,):
                c = v = 0
                for call in (True, False):
                    K = np.full(len(i), round(px * (1.0025 if call else .9975)))
                    x = s * dear * (1 - .08 * np.clip(np.log(K / px) / s, -2.5, 2.5))
                    p = opt(px, K, x, call)
                    c, v = c + p + np.maximum(.01, .01 * p), v + np.maximum(S1 - K if call else K - S1, 0)
                c, pl = 100 * c, 100 * (v - c) - 6.87
                r = pl / c
                half = np.median(yr[i])
                print(f"  {nm}{'' if dear == 1 else ' والثمنُ أغلى 10٪'}: {len(r)} يوماً ({len(r) / yrs:.0f} في السنة)، ثمن {np.median(c):.0f}$، نجح {100 * (pl > 0).mean():.0f}٪، {100 * r.mean():+.1f}٪ (t {r.mean() / r.std() * len(r) ** .5:+.1f})، "
                      f"بلا أفضل 3٪ {100 * np.sort(r)[:-max(3, int(.03 * len(r)))].mean():+.0f} · النصفان {100 * r[yr[i] <= half].mean():+.0f} و{100 * r[yr[i] > half].mean():+.0f} · الحركةُ إلى المسعَّر {np.sqrt((z ** 2).mean()):.2f}")
                if nm.startswith("اتّفاقُ الهبوط") and dear == 1:
                    print("    بالسنة " + " ".join(f"{y}:{100 * r[yr[i] == y].mean():+.0f}({(yr[i] == y).sum()})" for y in np.unique(yr[i])))

        put_exit(A, C, sg, np.where((tot <= -7)[:, 5:54].any(1), (tot <= -7)[:, 5:54].argmax(1) + 5, -1), yr, px)


def put_exit(A, C, sg, f, yr, px):
    """بوتُ التدفق وحده (دون السعر 0.3٪): خروجُه المعمولُ به (أربعةُ أمثال الثمن أو 15:45) أمام إمساكه إلى الإغلاق."""
    f[:120] = -1
    i = np.where(f >= 0)[0]
    k = f[i]
    g, K = px / A[i, k + 1, 0], np.full(len(i), round(px * .997))
    sm = lambda s: s * (1 - .08 * np.clip(np.log(K / px) / s, -2.5, 2.5))                    # noqa: E731
    p = opt(px, K, sm(sg[i, k]), False)
    c, out = 100 * (p + np.maximum(.01, .01 * p)), np.full(len(i), np.nan)
    for j in range(7, 75):                                                                     # من الشمعة التالية إلى 15:45
        on = np.isnan(out) & (j > k)
        s = sg[i, j]
        v = 100 * opt(g * C[i, j], K, s * (1 - .08 * np.clip(np.log(K / (g * C[i, j])) / s, -2.5, 2.5)), False)
        out = np.where(on & (v >= 4 * c), 4 * c, out)
        if j == 74:
            out = np.where(np.isnan(out), np.maximum(v - np.maximum(1, .01 * v), 0), out)
    x, s = g * C[i, 76], sg[i, 76]                                                            # ‏D1163: عقدُ الصندوق يُسلَّم أسهماً، فآخرُ بيعه 15:55 بفرقه
    v = 100 * opt(x, K, s * (1 - .08 * np.clip(np.log(K / x) / s, -2.5, 2.5)), False)
    five = np.maximum(v - np.maximum(1, .01 * v), 0)
    for nm, v in (("هدفٌ أربعةُ أمثال أو 15:45", out), ("بلا هدفٍ ويُباع 15:55", five), ("إلى الإغلاق بلا هدف", 100 * np.maximum(K - g * C[i, 77], 0))):
        r = (v - c - 2.29 - np.where(v > 0, 2.29, 0)) / c
        half = np.median(yr[i])
        print(f"  بوتُ التدفق وحده · {nm}: {len(r)}، ثمن {np.median(c):.0f}$، نجح {100 * (r > 0).mean():.0f}٪، {100 * r.mean():+.1f}٪ (t {r.mean() / r.std() * len(r) ** .5:+.1f})، "
              f"بلا أفضل 3٪ {100 * np.sort(r)[:-max(3, int(.03 * len(r)))].mean():+.0f} · النصفان {100 * r[yr[i] <= half].mean():+.0f} و{100 * r[yr[i] > half].mean():+.0f}")


if __name__ == "__main__":
    main()

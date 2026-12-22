"""‏D1098 — المساراتُ الأربعةُ السابقةُ (التدفّق · الفجوة · زخم الحجم · الاتّجاه) على حركة الصندوق أو السهم نفسِه، بلا تسعير عقودٍ ولا قاعدة خروج.

السببُ: قياساتُها السابقةُ كانت بعقودٍ مسعَّرةٍ بنموذج، والنموذجُ يرخّص العقدَ والخوفُ مرتفع — فيربح فيه شراءُ البيع والشراء معاً في الأيّام نفسِها. فالسؤالُ هنا
أبسط: هل تحرّك الأصلُ بجهة المسار أكثرَ ممّا يتحرّك في سائر الأيّام؟ والوحدةُ في التدفّق والفجوة نقطةُ أساس (1٪ = 100) من الافتتاح إلى الإغلاق، وصفقاتُ
اليوم الواحد تُجمع في مشاهدةٍ واحدة قبل حساب ‏t.
    python old_paths.py
"""
import os
import re

import numpy as np

from load import bars
import paths2 as p2

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
MID = "2016-06-01"
ETF3 = ("SPY", "QQQ", "IWM")


def t(a):
    a = np.asarray(a, float)
    return a.mean() / (a.std(ddof=1) / len(a) ** .5) if len(a) > 5 else float("nan")


def ema(x, n):
    k, e, o = 2 / (n + 1), None, []
    for v in x:
        e = v if e is None else v * k + e * (1 - k)
        o.append(e)
    return o


def show(nm, rows, mid=MID, u=""):
    by = {}
    for d, v in rows:
        by.setdefault(d, []).append(v)
    d = np.array(sorted(by))
    v = np.array([np.mean(by[x]) for x in d])
    a, b = v[d < mid], v[d >= mid]
    print(f"  {nm:58s} {len(v):5d} يوماً · {v.mean():+6.2f}{u} (t {t(v):+.2f}) · النصفان {a.mean():+.2f} (t {t(a):+.1f}) / {b.mean():+.2f} (t {t(b):+.1f})")


def flow_and_gap():
    spy = bars("SPY")
    sd, sc = [b["date"] for b in spy], [b["close"] for b in spy]
    e20, e50 = ema(sc, 20), ema(sc, 50)
    reg, r2, gap, below = {}, {}, {}, {}
    for i in range(60, len(spy)):
        j, d = i - 1, sd[i]
        reg[d] = "down" if sc[j] < e20[j] < e50[j] else "up" if sc[j] > e20[j] > e50[j] else "mixed"
        r2[d], gap[d] = sc[j] / sc[j - 2] - 1, spy[i]["open"] / sc[j] - 1
        below[d] = spy[i]["open"] < (spy[j]["high"] + spy[j]["low"] + sc[j]) / 3
    D = {s: {b["date"]: b for b in bars(s)} for s in ETF3}
    days = [d for d in reg if d >= "2006-01-01"]

    def short(sel, syms=ETF3):                                    # ما يكسبه البيعُ على المكشوف من الافتتاح إلى الإغلاق
        return [(d, -(D[s][d]["close"] / D[s][d]["open"] - 1) * 1e4) for d in days if sel(d) for s in syms if d in D[s]]

    def live(d):                                                  # القاعدةُ كما كانت تعمل: السوقُ هابط · بلا فجوةٍ صاعدة (‏D1084) · بلا ارتداد يومين (‏D1093) · دون المحور (‏D1094)
        return reg[d] == "down" and gap[d] < .005 and r2[d] < .02 and below[d]
    print("التدفّق — جهةُ البيع، بنقاط الأساس في اليوم:")
    show("كلُّ الأيّام", short(lambda d: True))
    show("السوقُ هابط", short(lambda d: reg[d] == "down"))
    show("  + بلا فجوةٍ صاعدة (H029)", short(lambda d: reg[d] == "down" and gap[d] < .005))
    show("  + بلا ارتداد يومين (H043)", short(lambda d: reg[d] == "down" and gap[d] < .005 and r2[d] < .02))
    show("  + دون المحور (H046) = القاعدةُ كما عملت", short(live))
    show("القاعدةُ كما عملت، SPY وحده", short(live, ("SPY",)))
    print("الفجوة — جهةُ الشراء، بنقاط الأساس في اليوم:")
    for nm, lo, hi in (("افتتاحٌ هابطٌ 1٪ فأكثر", -1, -.01), ("كلُّ الأيّام", -1, 1)):
        out = []
        for s in ETF3:
            b = sorted(D[s].values(), key=lambda z: z["date"])
            out += [(y["date"], (y["close"] / y["open"] - 1) * 1e4) for x, y in zip(b, b[1:]) if y["date"] >= "2006-01-01" and lo <= y["open"] / x["close"] - 1 < hi]
        show(nm, out)


def volume(H=8):
    """بعد الإشارة بـ‏H جلسات من افتتاح الغد: ما فوق SPY، وما فوق ذلك ممّا يفعله السهمُ نفسُه في أيّامه كلِّها."""
    src = open(os.path.join(ROOT, "backend/app/services/saqr_trader.py"), encoding="utf-8").read()
    k = src.index("VOL_UNIV = [")
    live = re.findall(r'"([A-Z]+)"', src[k:src.index("]", k)])
    w = open(os.path.join(ROOT, "scripts/research/saqr_paths/volwide.py"), encoding="utf-8").read()
    wide = "".join(re.findall(r'"([A-Z ]+)"', w[w.index("WIDE ="):w.index(".split()")])).split()
    vix, reg, *_ = p2.market()
    spy = {b["date"]: b["close"] for b in bars("SPY")}
    sd = sorted(spy)
    si = {d: i for i, d in enumerate(sd)}
    print(f"زخمُ الحجم — ٪ في {H} جلسات (النوافذُ متداخلة، فـt أعلى من حقيقته مرّتين إلى ثلاثاً):")
    for nm, U in ((f"أسهمُ المسار ({len(live)})", live), (f"أسهمٌ كبيرةٌ أخرى ({len(wide)})", wide)):
        raw, net = [], []
        for s in U:
            try:
                b = [x for x in bars(s) if x["date"] >= "2005-06-01"]
            except Exception:                                     # noqa: BLE001 — لا بياناتِ له
                continue
            if len(b) < 400:
                continue
            c, o, v, d = (np.array([x[f] for x in b]) for f in ("close", "open", "volume", "date"))
            ex = np.full(len(c), np.nan)
            for i in range(len(c) - H - 1):
                a, z = si.get(d[i]), si.get(d[i + H])
                if a is not None and z is not None:
                    ex[i] = (c[i + H] / o[i + 1] - 1) - (spy[sd[z]] / spy[sd[a]] - 1)
            m = np.nanmean(ex)
            for i in range(60, len(c) - H - 1):
                if v[i] > 1.5 * v[i - 20:i].mean() and c[i] > c[i - 1] and c[i] * v[i] > 3e6 and (reg.get(d[i]) == "up" or vix.get(d[i], 99) < 16) and np.isfinite(ex[i]):
                    raw.append((d[i], ex[i] * 100))
                    net.append((d[i], (ex[i] - m) * 100))
        show(nm + ": فوق SPY", raw, u="%")
        show(nm + ": فوق أيّام السهم نفسِه", net, u="%")


def trend():
    """صناديقُ المؤشّرات والقطاعات في 21 جلسةً بعد يومٍ والسوقُ صاعد، مقابل غيره — أشهرٌ لا تتداخل."""
    reg = p2.market()[1]
    al = {}
    for s in ("SPY", "QQQ", "IWM", "XLK", "XLF", "XLE", "XLV", "XLY", "XLI", "XLP", "XLU"):
        b = [x for x in bars(s) if x["date"] >= "2006-01-01"]
        for i in range(len(b) - 21):
            al.setdefault(b[i]["date"], []).append((b[i + 21]["close"] / b[i + 1]["open"] - 1) * 100)
    ds = sorted(al)[::21]
    u, n = ([np.mean(al[d]) for d in ds if (reg.get(d) == "up") == up] for up in (True, False))
    df = np.mean(u) - np.mean(n)
    print(f"الاتّجاه — ٪ في 21 جلسة: السوقُ صاعد {np.mean(u):+.2f}% ({len(u)} شهراً) · غيرُه {np.mean(n):+.2f}% ({len(n)}) · الفرق t {df / np.sqrt(np.var(u, ddof=1) / len(u) + np.var(n, ddof=1) / len(n)):+.2f}")


if __name__ == "__main__":
    flow_and_gap()
    volume()
    trend()

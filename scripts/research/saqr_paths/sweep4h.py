"""مسحُ الأربع ساعات + تحوّلُ الخمس دقائق + استهدافُ أعلى الأربع ساعات (لقطةُ المالك 2026-12-15) — على السعر نفسِه لا العقد.
لكلّ رمز: شموعُ خمس دقائق لستّين يوماً (ياهو) ⇒ كتلُ أربع ساعات في الجلسة (09:30–13:30 · 13:30–16:00).
الشراء: تكسر الكتلةُ الحاليةُ قاعَ السابقة (مسحُ سيولة) ثمّ تُغلق شمعةُ خمس دقائق فوق أعلى ستّ شموعٍ قبلها (تحوّل) ⇒ دخولٌ بالإغلاق،
وقفٌ قاعُ المسح، وهدفٌ أعلى الكتلة السابقة — والبيعُ مرآتُه. يُحسم بالأوّل بلوغاً حتى نهاية الكتلة التالية، وإلا بسعره.
الحظّ: في سيرٍ عشوائيٍّ بلا اتّجاه احتمالُ بلوغ الهدف أوّلاً = بُعدُ الوقف ÷ (بُعدُ الوقف + بُعدُ الهدف)."""
import json, os, sys, datetime, urllib.request
import numpy as np

H = os.path.dirname(os.path.abspath(__file__))
SYMS = ["SPY", "QQQ", "IWM", "AAPL", "NVDA", "MSFT", "AMZN", "META", "TSLA", "AMD"]


def fetch(sym):
    f = f"{H}/intra/{sym}_5m.json"
    if not os.path.exists(f):
        os.makedirs(f"{H}/intra", exist_ok=True)
        u = f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?interval=5m&range=60d"
        req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
        open(f, "wb").write(urllib.request.urlopen(req, timeout=30).read())
    d = json.load(open(f))["chart"]["result"][0]
    q = d["indicators"]["quote"][0]
    rows = []
    for i, t in enumerate(d["timestamp"]):
        o, h, l, c = q["open"][i], q["high"][i], q["low"][i], q["close"][i]
        if None in (o, h, l, c):
            continue
        ny = datetime.datetime.fromtimestamp(t, datetime.timezone(datetime.timedelta(hours=-5)))   # ‏EST — المدّةُ شتاءٌ غالباً
        mins = ny.hour * 60 + ny.minute
        if 9 * 60 + 30 <= mins < 16 * 60:
            rows.append((ny.date().isoformat(), mins, o, h, l, c))
    return rows


def blocks(rows):
    out = []
    for r in rows:
        key = (r[0], 0 if r[1] < 13 * 60 + 30 else 1)
        if not out or out[-1]["k"] != key:
            out.append({"k": key, "bars": []})
        out[-1]["bars"].append(r)
    for b in out:
        b["h"] = max(x[3] for x in b["bars"]); b["l"] = min(x[4] for x in b["bars"])
    return out


def run(sym):
    bl = blocks(fetch(sym))
    res = []
    for j in range(1, len(bl) - 1):
        prv, cur, nxt = bl[j - 1], bl[j], bl[j + 1]
        bars = cur["bars"]; after = bars + nxt["bars"]
        for side in (1, -1):
            swept, ext = False, None
            for i, b in enumerate(bars):
                if side == 1 and b[4] < prv["l"]:
                    swept, ext = True, min(ext or b[4], b[4])
                if side == -1 and b[3] > prv["h"]:
                    swept, ext = True, max(ext or b[3], b[3])
                if swept and i >= 6:
                    win = bars[i - 6:i]
                    if side == 1 and b[5] > max(x[3] for x in win) and b[4] > ext:
                        ent, stop, tgt = b[5], ext, prv["h"]
                    elif side == -1 and b[5] < min(x[4] for x in win) and b[3] < ext:
                        ent, stop, tgt = b[5], ext, prv["l"]
                    else:
                        if side == 1:
                            ext = min(ext, b[4])
                        else:
                            ext = max(ext, b[3])
                        continue
                    ds, dt = abs(ent - stop), abs(tgt - ent)
                    if ds <= 0 or dt <= 0 or (tgt - ent) * side <= 0:
                        break
                    out, last = None, ent
                    for x in after[after.index(b) + 1:]:
                        lo, hi = x[4], x[3]
                        if side == 1 and lo <= stop or side == -1 and hi >= stop:
                            out = -1.0; break
                        if side == 1 and hi >= tgt or side == -1 and lo <= tgt:
                            out = dt / ds; break
                        last = x[5]
                    if out is None:
                        out = (last - ent) * side / ds
                    res.append({"sym": sym, "day": b[0], "side": side, "R": out, "win": out > 0, "p0": ds / (ds + dt), "rr": dt / ds,
                                "dsp": ds / ent, "dtp": dt / ent, "nb": len(after) - after.index(b) - 1})
                    break
    return res


if __name__ == "__main__":
    allr = []
    for s in SYMS:
        try:
            r = run(s); allr += r
            print(f"{s}: {len(r)} إعداداً")
        except Exception as e:
            print(f"{s}: تعذّر ({type(e).__name__})")
    for name, xs in (("الكلّ", allr), ("شراء", [x for x in allr if x["side"] == 1]), ("بيع", [x for x in allr if x["side"] == -1])):
        if not xs:
            continue
        R = np.array([x["R"] for x in xs]); w = np.mean([x["win"] for x in xs]); p0 = np.mean([x["p0"] for x in xs])
        print(f"{name}: n={len(xs)} · بلوغُ الهدف أوّلاً {w:.0%} مقابل الحظّ {p0:.0%} · متوسّطُ العائد {R.mean():+.2f}R · العائدُ/المخاطرة الوسيط {np.median([x['rr'] for x in xs]):.2f}")


def placebo(sym, res, k=30, seed=5):
    """الحظُّ المنصف: نقاطُ دخولٍ عشوائية بالجهة وبُعدَي الوقف والهدف (نسبةً) ونافذةِ الوقت نفسِها."""
    import random
    rnd = random.Random(seed)
    bars = fetch(sym)
    out = []
    for x in res:
        for _ in range(k):
            i = rnd.randrange(0, len(bars) - x["nb"] - 1)
            ent = bars[i][5]; side = x["side"]
            stop = ent * (1 - side * x["dsp"]); tgt = ent * (1 + side * x["dtp"])
            r, last = None, ent
            for y in bars[i + 1:i + 1 + x["nb"]]:
                if side == 1 and y[4] <= stop or side == -1 and y[3] >= stop:
                    r = -1.0; break
                if side == 1 and y[3] >= tgt or side == -1 and y[4] <= tgt:
                    r = x["rr"]; break
                last = y[5]
            if r is None:
                r = (last - ent) * side / (ent * x["dsp"])
            out.append({"side": side, "R": r, "hit": r == x["rr"]})
    return out

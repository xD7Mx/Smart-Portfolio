"""محاكاةُ صفقات صقر على 22 سنة: إشارتُه (خوارزميتُه نفسُها) ⇒ عقدٌ عند سعر التنفيذ الأقرب، 45 يوماً، يُسعَّر يومياً بنموذج بلاك-شولز
بتقلّبٍ من مؤشّر الخوف (‏VIX/VXN) للمؤشّرات وبالتقلّب المحقَّق للأسهم — تقديرٌ لا أسعارٌ حقيقية، معلَن."""
import sys, os, json, glob, math, itertools
from collections import defaultdict
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "backend")); sys.path.insert(0, os.path.dirname(__file__))
os.environ.setdefault("LASTGOOD_PATH", os.path.join(os.path.dirname(__file__), "lg.json"))
from load import bars

H = os.path.dirname(__file__)
R, DTE, COST = 0.03, 45, 0.03
IDX_VIX = {"SPY", "DIA", "IWM", "XLF", "XLE", "XLK", "XLV", "XLY", "XLP", "XLI", "XLU"}


def ncdf(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def bs(S, K, T, sig, call):
    if T <= 0:
        return max(0.0, S - K) if call else max(0.0, K - S)
    sig = max(sig, 0.05)
    d1 = (math.log(S / K) + (R + sig * sig / 2) * T) / (sig * math.sqrt(T))
    d2 = d1 - sig * math.sqrt(T)
    if call:
        return S * ncdf(d1) - K * math.exp(-R * T) * ncdf(d2)
    return K * math.exp(-R * T) * ncdf(-d2) - S * ncdf(-d1)


def ema(xs, n):
    k, out = 2 / (n + 1), []
    for x in xs:
        out.append(x if not out else out[-1] + k * (x - out[-1]))
    return out


def regime(b):
    cl = [x["close"] for x in b]
    e20, e50 = ema(cl, 20), ema(cl, 50)
    return {x["date"]: ("up" if cl[i] > e20[i] > e50[i] else "down" if cl[i] < e20[i] < e50[i] else "mixed") for i, x in enumerate(b) if i >= 50}


def vol_series(b):
    """التقلّبُ المحقَّق لعشرين يوماً سنوياً."""
    out, rets = {}, []
    for i in range(1, len(b)):
        rets.append(math.log(b[i]["close"] / b[i - 1]["close"]))
        w = rets[-20:]
        if len(w) >= 10:
            m = sum(w) / len(w)
            out[b[i]["date"]] = math.sqrt(sum((r - m) ** 2 for r in w) / (len(w) - 1) * 252)
    return out


def load_all():
    vix = {x["date"]: x["close"] / 100 for x in bars("VIX")}
    vxn = {x["date"]: x["close"] / 100 for x in bars("VXN")}
    spy = bars("SPY")
    reg = regime(spy)
    data = {}
    for f in sorted(glob.glob(f"{H}/sig/*.json")):
        s = os.path.basename(f)[:-5]
        b = bars(s)
        rv = vol_series(b)
        if s == "QQQ":
            iv = {d: vxn.get(d) or vix.get(d) for d in rv}
        elif s in IDX_VIX:
            iv = {d: vix.get(d) for d in rv}
        else:
            iv = {d: min(1.5, max(0.2, v * 1.15)) for d, v in rv.items()}
        data[s] = (b, json.load(open(f)), iv)
    return data, reg


def trades(data, reg):
    """كلُّ إشارةٍ ⇒ مسارُ عقدها اليوميّ (السعرُ عند الأعلى والأدنى والإغلاق) لعشرين يومَ تداولٍ أو حتى قبل الانتهاء."""
    out = []
    for s, (b, sig, iv) in data.items():
        idx = {x["date"]: i for i, x in enumerate(b)}
        busy_until = -1
        for d, (grade, side) in sorted(sig.items()):
            i = idx.get(d)
            if i is None or i + 1 >= len(b) or i < busy_until:
                continue
            call = side == "long"
            e = b[i + 1]
            S0 = e["open"]
            K = S0
            sig0 = iv.get(d) or iv.get(e["date"])
            if not sig0:
                continue
            p0 = bs(S0, K, DTE / 365, sig0, call)
            if p0 <= 0.05 * S0 / 100:
                continue
            path = []
            for j in range(i + 1, min(len(b), i + 1 + 31)):
                x = b[j]
                days = (j - (i + 1)) * 365 / 252
                T = max(0.0, (DTE - days) / 365)
                sg = iv.get(x["date"]) or sig0
                ph = bs(x["high"] if call else x["low"], K, T, sg, call)
                pl = bs(x["low"] if call else x["high"], K, T, sg, call)
                pc = bs(x["close"], K, T, sg, call)
                path.append((ph / p0, pl / p0, pc / p0))
            # إشارةٌ معاكسةٌ لاحقة (خروجُ الخوارزمية)
            flip = None
            for j in range(i + 1, min(len(b), i + 1 + 31)):
                g = sig.get(b[j]["date"])
                if g and g[1] != side:
                    flip = j - (i + 1)
                    break
            out.append({"sym": s, "date": d, "year": d[:4], "call": call, "grade": grade, "reg": reg.get(d, "mixed"), "path": path, "flip": flip})
            busy_until = i + 1 + 1
    return out


def exit_ret(t, tp, sl, hold, use_flip):
    """عائدُ الصفقة بعد الفارق: الوقفُ قبل الجني إن بلغهما يومٌ واحد (الأسوأ)."""
    buy = 1 + COST
    for k, (hi, lo, cl) in enumerate(t["path"]):
        if sl is not None and lo <= 1 - sl:
            return ((1 - sl) * (1 - COST)) / buy - 1, k
        if tp is not None and hi >= 1 + tp:
            return ((1 + tp) * (1 - COST)) / buy - 1, k
        if (use_flip and t["flip"] is not None and k >= t["flip"]) or k + 1 >= hold:
            return (cl * (1 - COST)) / buy - 1, k
    cl = t["path"][-1][2] if t["path"] else 1
    return (cl * (1 - COST)) / buy - 1, len(t["path"])


def summarize(rs):
    if not rs:
        return None
    n = len(rs)
    w = sum(1 for r in rs if r > 0)
    avg = sum(rs) / n
    eq, peak, dd = 0.0, 0.0, 0.0
    for r in rs:
        eq += r
        peak = max(peak, eq)
        dd = min(dd, eq - peak)
    return {"n": n, "win": round(100 * w / n, 1), "avg": round(100 * avg, 1), "dd": round(100 * dd, 0)}


if __name__ == "__main__":
    data, reg = load_all()
    T = trades(data, reg)
    json.dump({"n": len(T)}, open(f"{H}/trades_meta.json", "w"))
    print("صفقات:", len(T), "رموز:", len(data))
    grid = []
    for tp, sl, hold, fl in itertools.product((0.3, 0.5, 1.0, None), (0.35, 0.5, None), (5, 10, 20), (False, True)):
        for filt in ("all", "with", "against"):
            sel = [t for t in T if filt == "all" or (filt == "with" and ((t["call"] and t["reg"] == "up") or (not t["call"] and t["reg"] == "down")))
                   or (filt == "against" and ((t["call"] and t["reg"] == "down") or (not t["call"] and t["reg"] == "up")))]
            sel.sort(key=lambda t: t["date"])
            rs = [exit_ret(t, tp, sl, hold, fl)[0] for t in sel]
            sm = summarize(rs)
            if sm:
                yrs = defaultdict(list)
                for t, r in zip(sel, rs):
                    yrs[t["year"]].append(r)
                ya = {y: round(100 * sum(v) / len(v), 1) for y, v in yrs.items()}
                pos_years = sum(1 for v in ya.values() if v > 0)
                grid.append({"tp": tp, "sl": sl, "hold": hold, "flip": fl, "filt": filt, **sm, "years_pos": pos_years, "years": len(ya),
                             "worst_year": min(ya.values()), "by_year": ya,
                             "calls": summarize([r for t, r in zip(sel, rs) if t["call"]]), "puts": summarize([r for t, r in zip(sel, rs) if not t["call"]])})
    grid.sort(key=lambda g: -g["avg"])
    json.dump(grid, open(f"{H}/grid.json", "w"), ensure_ascii=False)
    for g in grid[:25]:
        print({k: g[k] for k in ("tp", "sl", "hold", "flip", "filt", "n", "win", "avg", "dd", "years_pos", "years", "worst_year")}, "شراء", g["calls"], "بيع", g["puts"])

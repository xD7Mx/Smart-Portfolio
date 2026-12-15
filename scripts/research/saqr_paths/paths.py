"""منظومةُ المسارات (‏D1029) — آلافُ المسارات المرشّحة تُقاس على 2005–2026 ويُقبل منها ما ربح في النصفين معاً.

المسار = إشارةُ دخول × عائلةُ رموز × بُعدُ سعر التنفيذ × أجلُ العقد × قاعدةُ خروج.
العقدُ يُسعَّر يومياً بنموذج بلاك-شولز (تقلّبُ مؤشّر الخوف للصناديق، والمحقَّقُ ×1.15 للأسهم) مع كلفة 3٪ لكلّ جهة —
تقديرٌ لا أسعارٌ حقيقية، معلَن. والقبولُ: النصفُ الأوّل (2005–2016) والثاني (2017–2026) كلٌّ موجبٌ بذاته.
ويُقاس الحظُّ بمساراتٍ وهمية (دخولٌ عشوائيٌّ بالتواتر نفسه) تمرّ على الشروط نفسِها.
    python3 paths.py [--placebo]
"""
import sys, os, json, math, random, datetime
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from load import bars

H = os.path.dirname(os.path.abspath(__file__))
R, COST = 0.03, 0.03
SPLIT = "2017-01-01"
IDX = ["SPY", "QQQ", "IWM", "DIA"]
SECT = ["XLK", "XLF", "XLE", "XLV", "XLY", "XLI", "XLP", "XLU", "GLD", "TLT"]
SKIP = {"VIX", "VXN", "RVX"}
VOLIDX = {"QQQ": "VXN", "IWM": "RVX"}
GAP = 10                     # دخولٌ واحدٌ للرمز في المسار كلَّ عشرة أيام تداول على الأكثر
MONEY = {"itm": 0.95, "atm": 1.00, "otm": 1.03}
DTES = [30, 45, 60, 90]
EXITS = ["hold", "half", "tp50", "tp100", "tp50sl50", "trail"]


def ncdf(x):
    """التوزيعُ الطبيعيّ التراكميّ (تقريبُ أبراموفيتز-ستيغن 7.1.26 · خطأٌ دون 1.5e-7)."""
    x = np.asarray(x, float) / math.sqrt(2)
    s = np.sign(x); x = np.abs(x)
    t = 1 / (1 + 0.3275911 * x)
    y = 1 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * np.exp(-x * x)
    return 0.5 * (1 + s * y)


def bs(S, K, T, sig, call):
    S, T, sig = np.asarray(S, float), np.maximum(np.asarray(T, float), 1e-6), np.maximum(np.asarray(sig, float), 0.05)
    d1 = (np.log(S / K) + (R + sig * sig / 2) * T) / (sig * np.sqrt(T))
    d2 = d1 - sig * np.sqrt(T)
    if call:
        v = S * ncdf(d1) - K * np.exp(-R * T) * ncdf(d2)
    else:
        v = K * np.exp(-R * T) * ncdf(-d2) - S * ncdf(-d1)
    intr = np.maximum(S - K, 0) if call else np.maximum(K - S, 0)
    return np.where(T <= 1e-5, intr, np.maximum(v, intr))


def ema(x, n):
    k, out = 2 / (n + 1), np.empty_like(x)
    out[0] = x[0]
    for i in range(1, len(x)):
        out[i] = out[i - 1] + k * (x[i] - out[i - 1])
    return out


def rsi(c, n=2):
    d = np.diff(c, prepend=c[0])
    up, dn = np.maximum(d, 0), np.maximum(-d, 0)
    au, ad = ema(up, 2 * n - 1), ema(dn, 2 * n - 1)
    return 100 - 100 / (1 + au / np.maximum(ad, 1e-12))


def roll_max(x, n):
    out = np.full_like(x, np.nan)
    for i in range(n, len(x)):
        out[i] = x[i - n:i].max()
    return out


def roll_min(x, n):
    out = np.full_like(x, np.nan)
    for i in range(n, len(x)):
        out[i] = x[i - n:i].min()
    return out


def prep():
    vix = {b["date"]: b["close"] / 100 for b in bars("VIX")}
    vidx = {}
    for k, v in VOLIDX.items():
        try:
            vidx[k] = {b["date"]: b["close"] / 100 for b in bars(v)}
        except Exception:                                                # ‏RVX غيرُ متوفّر ⇒ مؤشّرُ الخوف العامّ
            pass
    spy = bars("SPY")
    sc = np.array([b["close"] for b in spy])
    se20, se50, se200 = ema(sc, 20), ema(sc, 50), ema(sc, 200)
    sreg = {b["date"]: ("up" if sc[i] > se20[i] > se50[i] else "down" if sc[i] < se20[i] < se50[i] else "mixed") for i, b in enumerate(spy) if i >= 200}
    s200 = {b["date"]: sc[i] > se200[i] for i, b in enumerate(spy) if i >= 200}
    vd = sorted(vix)
    va = np.array([vix[d] for d in vd]); vm = np.convolve(va, np.ones(20) / 20, "valid")
    vspike = {vd[i + 19]: va[i + 19] > 1.25 * vm[i] for i in range(len(vm))}
    out = {}
    for f in sorted(os.listdir(f"{H}/data")):
        sym = f[:-5]
        if sym in SKIP:
            continue
        try:
            b = bars(sym)
        except Exception:
            continue
        if len(b) < 300:
            continue
        d = [x["date"] for x in b]
        o, h, l, c = (np.array([x[k] for x in b]) for k in ("open", "high", "low", "close"))
        lr = np.diff(np.log(c), prepend=np.log(c[0]))
        rv = np.array([lr[max(0, i - 19):i + 1].std() * math.sqrt(252) if i >= 10 else np.nan for i in range(len(c))])
        if sym in IDX + SECT and sym not in ("GLD", "TLT"):
            src = vidx.get(sym, vix)
            iv = np.array([src.get(x, np.nan) for x in d])
            iv = np.where(np.isnan(iv), rv * 1.15, iv)
        else:
            iv = rv * 1.15
        grp = "idx" if sym in IDX else "sect" if sym in SECT else "stk"
        out[sym] = dict(d=d, o=o, h=h, l=l, c=c, iv=iv, e20=ema(c, 20), e50=ema(c, 50), e200=ema(c, 200), r2=rsi(c, 2),
                        hi55=roll_max(h, 55), lo55=roll_min(l, 55), hi252=roll_max(h, 252), grp=grp,
                        mreg=np.array([sreg.get(x, "") for x in d]), m200=np.array([s200.get(x, False) for x in d]),
                        vsp=np.array([vspike.get(x, False) for x in d]))
    return out


def signals(s):
    c, e20, e50, e200, r2 = s["c"], s["e20"], s["e50"], s["e200"], s["r2"]
    n = len(c)
    prev = lambda a: np.concatenate([[a[0]], a[:-1]])
    dn = c < prev(c)
    down3 = dn & prev(dn) & prev(prev(dn))
    g = (e50 > e200) & ~(prev(e50) > prev(e200))
    gold = np.array([g[max(0, i - 4):i + 1].any() for i in range(n)])
    ok = np.arange(n) >= 252
    S = {
        "trend": (c > e20) & (e20 > e50),
        "mkt_up": s["mreg"] == "up",
        "pullback": (c > e50) & (c < e20) & (prev(c) >= prev(e20)),
        "breakout55": c >= s["hi55"],
        "rsi2_low": (c > e200) & (r2 < 10),
        "down3": (c > e200) & down3,
        "vix_spike": s["vsp"] & s["m200"],
        "high252": c >= s["hi252"],
        "golden": gold,
        "bounce50": (c > e200) & (s["l"] <= e50) & (c > e50),
        "p_trend": (c < e20) & (e20 < e50),
        "p_break55": c <= s["lo55"],
        "p_rsi2_high": (c < e200) & (r2 > 90),
        "p_mkt_down": s["mreg"] == "down",
    }
    return {k: (v & ok) for k, v in S.items()}


def gate(mask, gap=GAP):
    idx, last = [], -10 ** 9
    for i in np.flatnonzero(mask):
        if i - last >= gap:
            idx.append(i); last = i
    return idx


def trade(s, i, call, m, dte):
    """مسارُ سعر العقد يومياً من الدخول إلى الأجل — يعيد (عوائدَ يومية نسبةً للدخول، أيامَ تقويم)."""
    d0 = datetime.date.fromisoformat(s["d"][i])
    S0 = s["c"][i]
    K = S0 * (m if call else 2 - m)
    sig0 = s["iv"][i]
    if not np.isfinite(sig0):
        return None
    p0 = float(bs(S0, K, dte / 365, sig0, call))
    if p0 <= 0.02 * S0 * 0.01:
        return None
    js, days = [], []
    for j in range(i + 1, len(s["c"])):
        dd = (datetime.date.fromisoformat(s["d"][j]) - d0).days
        if dd > dte:
            break
        js.append(j); days.append(dd)
    if not js or days[-1] < dte - 6:
        return None                                                      # الأجلُ يتجاوز البيانات
    js = np.array(js); days = np.array(days)
    iv = np.where(np.isfinite(s["iv"][js]), s["iv"][js], sig0)
    px = bs(s["c"][js], K, (dte - days) / 365, iv, call)
    return px / p0, days


def exit_ret(path, days, dte, rule):
    """العائدُ بعد الكلفة (3٪ لكلّ جهة) وأيامُ الاحتفاظ."""
    r = path
    end = np.flatnonzero(days >= dte - 2)
    k_end = int(end[0]) if len(end) else len(r) - 1
    k = k_end
    if rule == "half":
        h = np.flatnonzero(days >= dte // 2)
        k = int(h[0]) if len(h) else k_end
    elif rule in ("tp50", "tp100", "tp50sl50"):
        tp = 1.5 if rule != "tp100" else 2.0
        hit = np.flatnonzero(r[:k_end + 1] >= tp)
        sl = np.flatnonzero(r[:k_end + 1] <= 0.5) if rule == "tp50sl50" else np.array([], int)
        cands = [int(x[0]) for x in (hit, sl) if len(x)]
        k = min(cands) if cands else k_end
    elif rule == "trail":
        pk, armed = 0.0, False
        for t in range(k_end + 1):
            pk = max(pk, r[t])
            if pk >= 1.5:
                armed = True
            if armed and r[t] <= pk * 0.75:
                k = t; break
    gross = r[k] * (1 - COST) / (1 + COST) - 1
    return float(gross), int(days[k])


def run(placebo=False, seed=7):
    data = prep()
    rnd = random.Random(seed)
    trades = {}                                                          # مفتاحُ المسار ⇒ [(تاريخ, عائد, أيام)]
    for sym, s in data.items():
        sg = signals(s)
        for name, mask in sg.items():
            call = not name.startswith("p_")
            if placebo:                                                  # دخولٌ عشوائيٌّ بالتواتر نفسه
                k = int(mask.sum()); pool = list(range(252, len(mask)))
                mask = np.zeros_like(mask); mask[rnd.sample(pool, min(k, len(pool)))] = True
            for i in gate(mask):
                for mk, m in MONEY.items():
                    for dte in DTES:
                        t = trade(s, i, call, m, dte)
                        if t is None:
                            continue
                        path, days = t
                        for ex in EXITS:
                            ret, held = exit_ret(path, days, dte, ex)
                            for grp in (s["grp"], "all"):
                                trades.setdefault((name, grp, mk, dte, ex), []).append((s["d"][i], ret, held, sym))
    return trades


def stats(ts):
    a = np.array([t[1] for t in ts]); yrs = {}
    for t in ts:
        yrs.setdefault(t[0][:4], []).append(t[1])
    ym = {y: float(np.mean(v)) for y, v in yrs.items()}
    isv = [t[1] for t in ts if t[0] < SPLIT]; oos = [t[1] for t in ts if t[0] >= SPLIT]
    yi = [v for y, v in ym.items() if y < SPLIT[:4]]; yo = [v for y, v in ym.items() if y >= SPLIT[:4]]
    tstat = lambda v: float(np.mean(v) / (np.std(v, ddof=1) / math.sqrt(len(v)))) if len(v) > 2 and np.std(v) > 0 else 0.0
    held = float(np.mean([t[2] for t in ts]))
    return dict(n=len(a), mean=float(a.mean()), med=float(np.median(a)), win=float((a > 0).mean()),
                n_is=len(isv), m_is=float(np.mean(isv)) if isv else None, n_oos=len(oos), m_oos=float(np.mean(oos)) if oos else None,
                t_is=tstat(yi), t_oos=tstat(yo), yrs_pos=float(np.mean([v > 0 for v in ym.values()])), worst=min(ym.values()),
                held=held, per_day=float(a.mean()) / max(held, 1), years=ym, syms=len({t[3] for t in ts}))


def accept(st):
    return (st["n_is"] >= 30 and st["n_oos"] >= 30 and st["m_is"] > 0.05 and st["m_oos"] > 0.05
            and st["t_is"] >= 1.0 and st["t_oos"] >= 1.0 and st["yrs_pos"] >= 0.6)


if __name__ == "__main__":
    pl = "--placebo" in sys.argv
    tr = run(placebo=pl)
    res = {"|".join(map(str, k)): stats(v) for k, v in tr.items() if len(v) >= 20}
    ok = {k: v for k, v in res.items() if accept(v)}
    out = f"{H}/paths_{'placebo' if pl else 'real'}.json"
    json.dump({"all": res, "accepted": sorted(ok)}, open(out, "w"))
    print(f"{'وهمية' if pl else 'حقيقية'}: مساراتٌ مقيسة {len(res)} · مقبولة {len(ok)}")

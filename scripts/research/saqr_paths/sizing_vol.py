"""تحجيمُ الصفقة برأس المال (المالك 2026-12-15: «لو وضعتُ رأسَ المال غداً 200 دولار سيعمل ويسخّر المساراتِ المناسبة بالتكيّف؟»)
مساران مقيسان على 2005–2026 بتسعير بلاك-شولز نفسِه: قاعدةُ الاتّجاه (صناديق، والسوقُ صاعد، عند السعر، 45 يوماً، حتى قبل الانتهاء بيومين)
وزخمُ الحجم (حجمٌ > 150٪ في يومٍ صاعد والسوقُ صاعدٌ أو الخوفُ دون 16، ‏6٪ خارج السعر، 14 يوماً، ‏+50٪/−50٪ أو قبل الانتهاء بيومين).
السياساتُ: المبالغُ الثابتة (الحاليّة) مقابل نسبةٍ من قيمة المحفظة — ونوافذُ سنةٍ واحدة تبدأ كلَّ شهر من 200$ ومن 5,000$."""
import os, sys, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths2 as p
from paths import bs

FEE = 0.65
TREND_ETF = ["SPY", "QQQ", "IWM", "DIA", "XLK", "XLF", "XLE", "XLV", "XLY", "XLI", "XLP", "XLU"]
VOL_UNIV = ["AAPL", "ADBE", "AMD", "AMZN", "ARM", "AVGO", "BA", "BABA", "COIN", "COST", "CRM", "DIS", "GOOGL", "HOOD", "INTC", "JPM", "LULU",
            "META", "MSFT", "MSTR", "MU", "NFLX", "NIO", "NVDA", "ORCL", "PLTR", "PYPL", "RIVN", "SHOP", "SMCI", "SNOW", "SOFI", "TSLA", "TSM",
            "UBER", "WMT", "XOM"]


def trade(s, i, m, dte, call, tp, sl, left_exit):
    c, iv, od = s["c"], s["iv"], s["ord"]
    K = c[i] * m
    p0 = float(bs(c[i], K, dte / 365, iv[i], call))
    if not np.isfinite(p0) or p0 <= c[i] * 0.0005:
        return None
    N = len(c)
    for j in range(i + 1, N):
        cd = od[j] - od[i]
        left = dte - cd
        ivj = iv[j] if np.isfinite(iv[j]) else iv[i]
        P = float(bs(c[j], K, max(left, 0) / 365, ivj, call))
        r = P / p0
        if (tp and r >= 1 + tp) or (sl and r <= 1 - sl) or left <= left_exit:
            return p0, int(od[j]), r * (1 - p.COST) / (1 + p.COST)
    return None


mk = p.market()
vix, reg, a200, vsp = mk
cands: dict[int, list] = {}
for sym in TREND_ETF + VOL_UNIV:
    try:
        s = p.load_sym(sym, mk)
    except Exception:
        continue
    if len(s["c"]) < 300:
        continue
    N = len(s["c"])
    ok = (np.arange(N) >= 252) & np.isfinite(s["iv"])
    if sym in TREND_ETF:
        sig = ok & (s["mreg"] == "up")
        for i in np.flatnonzero(sig):
            t = trade(s, i, 1.00, 45, True, None, None, 2)
            if t:
                cands.setdefault(int(s["ord"][i]), []).append(("trend", sym, TREND_ETF.index(sym), *t))
    else:
        c, v = s["c"], s["v"]
        va20 = p.sma(v, 20)
        vr = (v > 1.5 * va20) & (c > p.prev(c)) & (c * v > 3e6)
        sig = ok & vr & ((s["mreg"] == "up") | (s["vix"] < 16))
        for i in np.flatnonzero(sig):
            t = trade(s, i, 1.06, 14, True, 0.5, 0.5, 2)
            if t:
                cands.setdefault(int(s["ord"][i]), []).append(("vol", sym, -v[i] / max(va20[i], 1), *t))
days = sorted(cands)
print("أيامٌ بترشيح:", len(days), "· ترشيحات:", sum(len(x) for x in cands.values()))


def run(start, d0, d1, pol):
    cash, opn, last = float(start), [], {}
    peak, mdd, n = start, 0.0, {"trend": 0, "vol": 0}
    for d in days:
        if d < d0:
            continue
        if d > d1:
            break
        keep = []
        for o in opn:
            if o[0] <= d:
                cash += o[2] * o[3] * 100 * o[4] - FEE * o[2]
            else:
                keep.append(o)
        opn = keep
        eq = cash + sum(o[2] * o[3] * 100 for o in opn)
        peak = max(peak, eq); mdd = max(mdd, 1 - eq / peak)
        day_n = {"trend": 0, "vol": 0}
        for kind, sym, rank, p0, dx, gross in sorted(cands[d], key=lambda x: (x[0] != "trend", x[2])):
            gap = 7 if kind == "trend" else 14
            if day_n[kind] >= 3 or (last.get(sym) and d - last[sym] < gap):
                continue
            if kind == "vol" and sum(1 for o in opn if o[1] == "vol") >= 6:
                continue
            budget = pol(kind, eq)
            if budget is None or cash < budget:
                continue
            qty = min(int(budget // (p0 * 100)), int(cash // (p0 * 100 + FEE)))
            if qty < 1:
                continue
            cash -= qty * (p0 * 100 + FEE)
            opn.append((dx, kind, qty, p0, gross))
            last[sym] = d; day_n[kind] += 1; n[kind] += 1
    eq = cash + sum(o[2] * o[3] * 100 * o[4] for o in opn)
    peak = max(peak, eq); mdd = max(mdd, 1 - eq / peak)
    return eq, mdd, n


POL = {
    "زخمٌ وحده · 250$ ثابت": lambda k, e: None if k == "trend" else 250.0,
    "زخمٌ وحده · الأقلُّ من 250$ وربعِ المحفظة": lambda k, e: None if k == "trend" else min(250.0, e * 0.25),
}
import datetime as dt
for start in (250, 500, 1000, 2000, 5000):
    print(f"\n══ من {start:,}$")
    for name, pol in POL.items():
        rs, ns = [], []
        for y in range(2006, 2026):
            for mth in range(1, 13):
                a = dt.date(y, mth, 1).toordinal()
                e, dd, n = run(start, a, a + 365, pol)
                rs.append(e / start - 1); ns.append(n["vol"])
        rs = np.array(rs); h1 = rs[:120]; h2 = rs[120:]
        print(f"  {name}: رابحة {100 * (rs > 0).mean():.0f}% · الوسيط {np.median(rs) * 100:+.0f}% · فقدُ 80٪ {100 * (rs < -0.8).mean():.0f}% · صفقاتٌ {np.median(ns):.0f} · النصفان {100 * (h1 > 0).mean():.0f}% / {100 * (h2 > 0).mean():.0f}%")

"""تعمّق: بنيةُ العقد (الأجل ودرجةُ الدخول في المال)، والصناديق وحدها (بلا انحياز البقاء)، والسهمُ نفسُه بلا خيارات — لإشارات صقر باتّجاه السوق."""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
import sim
from sim import bs, load_all, summarize, COST
from collections import defaultdict

ETF = {"SPY", "QQQ", "IWM", "DIA", "XLF", "XLE", "XLK", "XLV", "XLY", "XLP", "XLI", "XLU", "GLD", "TLT"}
data, reg = load_all()


def run(dte, mny, hold, tp, sl, side_f, uni, grade_f=None):
    out = []
    for s, (b, sig, iv) in data.items():
        if uni == "etf" and s not in ETF:
            continue
        if uni == "stocks" and s in ETF:
            continue
        idx = {x["date"]: i for i, x in enumerate(b)}
        busy = -1
        for d, (grade, side) in sorted(sig.items()):
            if grade_f and grade != grade_f:
                continue
            i = idx.get(d)
            if i is None or i + 1 >= len(b) or i < busy:
                continue
            call = side == "long"
            r = reg.get(d, "mixed")
            if side_f == "with" and not ((call and r == "up") or (not call and r == "down")):
                continue
            if side_f == "calls_with" and not (call and r == "up"):
                continue
            if side_f == "puts_with" and not ((not call) and r == "down"):
                continue
            S0 = b[i + 1]["open"]
            K = S0 * (1 - mny) if call else S0 * (1 + mny)          # ‏mny>0: داخلُ المال
            sg0 = iv.get(d) or iv.get(b[i + 1]["date"])
            if not sg0:
                continue
            p0 = bs(S0, K, dte / 365, sg0, call)
            if p0 <= 0:
                continue
            res, k_end = None, 0
            for k, j in enumerate(range(i + 1, min(len(b), i + 1 + hold))):
                x = b[j]
                T = max(0.0, (dte - k * 365 / 252) / 365)
                sg = iv.get(x["date"]) or sg0
                hi = bs(x["high"] if call else x["low"], K, T, sg, call) / p0
                lo = bs(x["low"] if call else x["high"], K, T, sg, call) / p0
                cl = bs(x["close"], K, T, sg, call) / p0
                if sl is not None and lo <= 1 - sl:
                    res = (1 - sl) * (1 - COST) / (1 + COST) - 1; break
                if tp is not None and hi >= 1 + tp:
                    res = (1 + tp) * (1 - COST) / (1 + COST) - 1; break
                res, k_end = cl * (1 - COST) / (1 + COST) - 1, k
            if res is None:
                continue
            stock = (b[min(len(b) - 1, i + hold)]["close"] / S0 - 1) * (1 if call else -1)
            out.append((d, s, call, res, stock))
            busy = i + 2
    return out


def rep(name, rows):
    rs = [r[3] for r in rows]
    st = [r[4] for r in rows]
    sm = summarize(rs)
    if not sm:
        print(name, "—"); return
    yrs = defaultdict(list)
    for r in rows:
        yrs[r[0][:4]].append(r[3])
    ya = {y: round(100 * sum(v) / len(v), 1) for y, v in sorted(yrs.items())}
    print(f"{name}: n={sm['n']} فوز={sm['win']}% متوسّط={sm['avg']}% · السهمُ نفسُه={round(100 * sum(st) / len(st), 2)}% · سنواتٌ رابحة {sum(v > 0 for v in ya.values())}/{len(ya)} · أسوأ سنة {min(ya.values())}%")
    print("   ", ya)


for uni in ("etf", "stocks"):
    for side_f in ("calls_with", "puts_with"):
        for dte, mny in ((45, 0.0), (90, 0.05), (180, 0.10)):
            for hold, tp, sl in ((20, None, None), (20, 0.5, None), (40, None, None), (40, 0.5, 0.5)):
                rep(f"[{uni} · {side_f} · {dte}ي · داخلَ المال {int(mny*100)}٪ · احتفاظ {hold} · جني {tp} · وقف {sl}]", run(dte, mny, hold, tp, sl, side_f, uni))

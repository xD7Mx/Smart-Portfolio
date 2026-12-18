"""طلبُ المالك 2026-12-18: قاعدةُ اتّجاهٍ أدقُّ من المتوسّطين — نقطةُ المحور اليوميّة، وتأكيدُ ثلاثة أطرٍ زمنيّة (يوميّ · 4 ساعات · ساعة)،
و‏RSI و‏MACD، والحجم، ونماذجُ الشموع. كلُّ قاعدةٍ تُقاس بما يهمّنا وحده: عقدٌ لأجل اليوم عند السعر عند 10:30 بالاتّجاه الذي تقوله
(شراءٌ إن قالت صاعداً وبيعٌ إن قالت هابطاً)، ×4 وإلا الإغلاق — مقابل عكسها والعشوائيّ، في النصفين، بثلاث معايرات.
شموعُ الساعة سنتين (‏SPY · QQQ · IWM) — وهي الأدقُّ والحاكمة في منهجيّتنا.

    IVM=1.45 python3 scripts/research/saqr_paths/direction.py
"""
import io
import os
import sys
import contextlib

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
with contextlib.redirect_stdout(io.StringIO()):
    import gapup_hourly as G           # noqa: E402  (الشموعُ والتسعيرُ نفسُه)
from load import bars                  # noqa: E402
import paths2 as p2                    # noqa: E402


def ema(x, n):
    k, out, e = 2 / (n + 1), [], None
    for v in x:
        e = v if e is None else v * k + e * (1 - k)
        out.append(e)
    return out


def rsi(c, n=14):
    out, g, l = [None] * len(c), 0.0, 0.0
    for i in range(1, len(c)):
        ch = c[i] - c[i - 1]
        g, l = (g * (n - 1) + max(ch, 0)) / n, (l * (n - 1) + max(-ch, 0)) / n
        out[i] = 100 - 100 / (1 + g / l) if l else 100
    return out


rows = []      # (يوم, رمز, القاعدة, اتّجاهُها 1/−1, عائدُ الشراء, عائدُ البيع)
for sym in ("SPY", "QQQ", "IWM"):
    dB = bars(sym)
    dd = [b["date"] for b in dB]
    C = [b["close"] for b in dB]; Hh = [b["high"] for b in dB]; L = [b["low"] for b in dB]; O = [b["open"] for b in dB]; V = [b["volume"] for b in dB]
    e20 = ema(C, 20); e50 = ema(C, 50); R = rsi(C)
    m12, m26 = ema(C, 12), ema(C, 26); mac = [a - b for a, b in zip(m12, m26)]; sig = ema(mac, 9)
    ix = {d: i for i, d in enumerate(dd)}
    Hr = G.hourly(sym)
    seq = []
    for d in sorted(Hr):
        for x in sorted(y for y in Hr[d] if 570 <= y[0] < 960):
            seq.append((d, x[0], x[4]))
    hc = [x[2] for x in seq]; h20 = ema(hc, 20); h80 = ema(hc, 80)       # ساعةٌ · ‏4 ساعات (‏20 شمعةً من أربع ساعات ≈ 80 ساعة)
    pos = {(x[0], x[1]): k for k, x in enumerate(seq)}
    for d, bd in sorted(Hr.items()):
        bd = sorted(x for x in bd if 570 <= x[0] < 960)
        i = ix.get(d)
        if len(bd) < 6 or not i or i < 60:
            continue
        j = i - 1                                                        # الأمس (مكتمل)
        dp = dd[j]
        iv = (G.vxn.get(dp) if sym == "QQQ" else None) or ((G.vx.get(dp) or 0) * (1.25 if sym != "SPY" else 1.0))
        if not iv:
            continue
        iv *= G.IVM
        S = bd[0][4]                                                     # السعرُ عند 10:30
        rc = G.run(bd, S, 630, S, iv, True); rp = G.run(bd, S, 630, S, iv, False)
        if rc is None or rp is None:
            continue
        k = pos.get((d, bd[0][0]))
        piv = (Hh[j] + L[j] + C[j]) / 3
        rules = {
            "المتوسّطان 20/50 (الحاليّ)": 1 if C[j] > e20[j] > e50[j] else -1 if C[j] < e20[j] < e50[j] else 0,
            "نقطةُ المحور اليوميّة": 1 if S > piv else -1,
            "الأطرُ الثلاثة (يوم · 4 ساعات · ساعة)": (lambda a, b, c: a if a == b == c else 0)(
                1 if C[j] > e20[j] else -1, 1 if (k is not None and hc[k] > h80[k]) else -1, 1 if (k is not None and hc[k] > h20[k]) else -1),
            "RSI(14) يوميّ فوق/تحت 50": 1 if (R[j] or 50) > 50 else -1,
            "MACD يوميّ فوق/تحت إشارته": 1 if mac[j] > sig[j] else -1,
            "RSI وMACD معاً": (lambda a, b: a if a == b else 0)(1 if (R[j] or 50) > 50 else -1, 1 if mac[j] > sig[j] else -1),
            "حجمٌ عالٍ أمس باتّجاه شمعته": (1 if C[j] > O[j] else -1) if V[j] > 1.2 * np.mean(V[j - 20:j]) else 0,
            "ابتلاعٌ أمس (صاعدٌ/هابط)": 1 if (C[j] > O[j] and C[j - 1] < O[j - 1] and C[j] >= O[j - 1] and O[j] <= C[j - 1]) else
                                        -1 if (C[j] < O[j] and C[j - 1] > O[j - 1] and C[j] <= O[j - 1] and O[j] >= C[j - 1]) else 0,
            "المحورُ والأطرُ الثلاثة معاً": 0,
        }
        a = rules["نقطةُ المحور اليوميّة"]; b = rules["الأطرُ الثلاثة (يوم · 4 ساعات · ساعة)"]
        rules["المحورُ والأطرُ الثلاثة معاً"] = a if a == b else 0
        for name, dr in rules.items():
            if dr:
                rows.append((d, sym, name, dr, rc, rp))
        rows.append((d, sym, "العشوائيّ", 0, rc, rp))

mid = sorted({r[0] for r in rows})[len({r[0] for r in rows}) // 2]


def line(name, xs):
    if len(xs) < 20:
        return f"  {name:44s} n={len(xs)}"
    v = np.array([x[1] for x in xs]); h1 = np.array([x[1] for x in xs if x[0] < mid]); h2 = np.array([x[1] for x in xs if x[0] >= mid])
    return f"  {name:44s} n={len(v):5d} · {v.mean() * 100:+6.1f}% · فوز {(v > 0).mean() * 100:3.0f}% · النصفان {h1.mean() * 100:+6.1f}% / {h2.mean() * 100:+6.1f}%"


print(f"══ ‏IVM={G.IVM} · دخولٌ 10:30 · {min(r[0] for r in rows)} ← {max(r[0] for r in rows)}")
rnd = [r for r in rows if r[2] == "العشوائيّ"]
print(line("العشوائيّ (شراءٌ وبيعٌ في كلّ يوم)", [(r[0], r[4]) for r in rnd] + [(r[0], r[5]) for r in rnd]))
for name in ["المتوسّطان 20/50 (الحاليّ)", "نقطةُ المحور اليوميّة", "الأطرُ الثلاثة (يوم · 4 ساعات · ساعة)", "RSI(14) يوميّ فوق/تحت 50",
             "MACD يوميّ فوق/تحت إشارته", "RSI وMACD معاً", "حجمٌ عالٍ أمس باتّجاه شمعته", "ابتلاعٌ أمس (صاعدٌ/هابط)", "المحورُ والأطرُ الثلاثة معاً"]:
    X = [r for r in rows if r[2] == name]
    print(line(name + " · معه", [(r[0], r[4] if r[3] > 0 else r[5]) for r in X]))
    print(line("   عكسَه", [(r[0], r[5] if r[3] > 0 else r[4]) for r in X]))
    print(line("   صعوداً وحده (شراء)", [(r[0], r[4]) for r in X if r[3] > 0]))
    print(line("   هبوطاً وحده (بيع)", [(r[0], r[5]) for r in X if r[3] < 0]))

"""اتّجاهُ اليوم من ساعته الأولى (سؤالُ المالك 2026-12-17: «لماذا لا نحدّد السوقَ أوّلاً طالعٌ أو نازل ثمّ نختار الاتّجاهَ الصحيح بدل
التحيّز لاتّجاهٍ واحد؟»). بشموع الساعة سنتين: الشمعةُ الأولى (9:30–10:30) صاعدةٌ ⇐ عقدُ شراءٍ لأجل اليوم عند السعر عند 10:30، وهابطةٌ ⇐ عقدُ
بيع — وبعتبةٍ للحركة (0 · 0.3٪ · 0.5٪) — مقابل الاتّجاه المعاكس والعشوائيّ؛ وبالاتّجاه البطيء أيضاً. الهدفُ ×4 وإلا الإغلاق، وبلاك-شولز
بتقلّب مؤشّر الخوف × ‏IVM وفارقٌ 3٪ لكلّ جهة.

    IVM=1.6 python3 scripts/research/saqr_paths/firsthour.py
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("IVM", "1.6")
import gapup_hourly as G     # noqa: E402  — يجلب شموعَ الساعة ويعيد قياسَه، ثمّ نستعمل أدواته

rows = []
for sym in ("SPY", "QQQ", "IWM"):
    d1 = {b["date"]: b for b in G.bars(sym)}
    days = sorted(d1)
    prev = {days[i]: days[i - 1] for i in range(1, len(days))}
    H = G.hourly(sym)
    for d, bd in sorted(H.items()):
        bd = sorted(x for x in bd if 570 <= x[0] < 960)
        if len(bd) < 6 or d not in prev:
            continue
        dp = prev[d]
        iv = (G.vxn.get(dp) if sym == "QQQ" else None) or ((G.vx.get(dp) or 0) * (1.25 if sym != "SPY" else 1.0))
        if not iv:
            continue
        iv *= G.IVM
        o0, c1 = bd[0][1], bd[0][4]
        mv = c1 / o0 - 1
        for call in (True, False):
            r = G.run(bd, c1, 630, c1, iv, call)
            if r is not None:
                rows.append((d, sym, call, mv, G.reg.get(dp, ""), r))
mid = sorted({r[0] for r in rows})[len({r[0] for r in rows}) // 2]
print(f"\n\n══════ اتّجاهُ الساعة الأولى · ‏IVM={G.IVM} · {len(rows)} صفقة")


def stat(name, xs):
    if len(xs) < 12:
        print(f"  {name:52s} n={len(xs)}"); return
    v = np.array([x[5] for x in xs]); h1 = np.array([x[5] for x in xs if x[0] < mid]); h2 = np.array([x[5] for x in xs if x[0] >= mid])
    print(f"  {name:52s} n={len(v):5d} · {v.mean() * 100:+6.1f}% · فوز {(v > 0).mean() * 100:3.0f}% · ×4 {(v > 1).mean() * 100:3.0f}% · النصفان {h1.mean() * 100:+6.1f}% / {h2.mean() * 100:+6.1f}%")


stat("العشوائيّ (كلُّ الأيّام · الاتّجاهان)", rows)
for th in (0.0, 0.003, 0.005):
    w = [r for r in rows if (r[2] and r[3] > th) or (not r[2] and r[3] < -th)]
    a = [r for r in rows if (r[2] and r[3] < -th) or (not r[2] and r[3] > th)]
    stat(f"مع الساعة الأولى (حركةٌ > {th * 100:.1f}٪)", w)
    stat(f"   عكسَها", a)
    stat(f"   مع الساعة الأولى والاتّجاهُ البطيءُ موافق", [r for r in w if (r[2] and r[4] == "up") or (not r[2] and r[4] == "down")])

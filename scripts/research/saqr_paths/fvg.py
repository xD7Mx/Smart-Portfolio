"""فجوةُ القيمة العادلة (‏FVG) — سؤالُ المالك 2026-12-18 مع صورة صفقة ‏NDX 27830 Call يومَ 2026-05-01 (شراءٌ بـ10.58 عند 10:35 بتوقيت نيويورك
بعد اندفاع الافتتاح، وبيعٌ بـ20.80 عند 11:47): «ما رأيك في فكرة FVG، هل هي مفيدة؟».

الفجوةُ الصاعدة: ثلاثُ شموعٍ أعلى الأولى دون أدنى الثالثة — فراغٌ لم يتداوَل فيه السعر. والقاعدةُ المتداولة: يعود السعرُ إليها ثمّ يكمل
اتّجاهَها. فيُقاس: أوّلُ عودةٍ إلى أعلى الفجوة الصاعدة (أو أدنى الهابطة) في يومها قبل 15:00 ⇐ عقدُ شراءٍ (أو بيعٍ) لأجل اليوم عند السعر،
×4 أو ×2 وإلا الإغلاق — مقابل العقد المعاكس في اللحظة نفسِها، والدخولِ في أوقاتٍ عشوائيّةٍ من الأيّام نفسِها. بشموع الخمس دقائق (ستّون
يوماً) والساعة (سنتان)، على SPY وQQQ وIWM، بلاك-شولز بتقلّب مؤشّر الخوف × ‏IVM وفارقٌ 3٪ لكلّ جهة.

    IVM=1.45 python3 scripts/research/saqr_paths/fvg.py
"""
import datetime as dt
import os
import random
import sys
import time

import httpx
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from load import bars        # noqa: E402
from paths import bs         # noqa: E402
import paths2 as p2          # noqa: E402

COST = 0.03
IVM = float(os.environ.get("IVM", "1.45"))
MIN_GAP = float(os.environ.get("MIN_GAP", "0.0003"))
vix, _r, _a, _v = p2.market()
vx = {d: v / 100 for d, v in vix.items()}
vxn = {b["date"]: b["close"] / 100 for b in bars("VXN")}


def intraday(sym, rng, itv):
    r = httpx.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range={rng}&interval={itv}", headers={"User-Agent": "Mozilla/5.0"}, timeout=40)
    res = r.json()["chart"]["result"][0]
    q, off = res["indicators"]["quote"][0], res["meta"]["gmtoffset"]
    out = {}
    for i, t in enumerate(res["timestamp"]):
        if None in (q["open"][i], q["high"][i], q["low"][i], q["close"][i]):
            continue
        ts = dt.datetime.fromtimestamp(t + off, dt.timezone.utc)
        m = ts.hour * 60 + ts.minute
        out.setdefault(ts.date().isoformat(), []).append((m, q["open"][i], q["high"][i], q["low"][i], q["close"][i]))
    return {d: sorted(v) for d, v in out.items()}


def ride(bd, j, S, t_in, iv, call, tgt, step):
    """من الشمعة ‏j إلى الإغلاق: الهدفُ على أعلى الشمعة (أدناها للبيع) وإلا الإغلاق."""
    T = lambda m: max(960 - m, 15) / 60 / 8760
    p0 = float(bs(S, S, T(t_in), iv, call))
    if p0 <= S * 0.0002:
        return None
    for (m, o, h, l, c) in bd[j:]:
        if float(bs(h if call else l, S, T(m + step / 2), iv, call)) >= tgt * p0:
            return (tgt * p0 * (1 - COST)) / (p0 * (1 + COST)) - 1
    return (float(bs(bd[-1][4], S, 15 / 60 / 8760, iv, call)) * (1 - COST)) / (p0 * (1 + COST)) - 1


def run(rng, itv, step):
    rows, rnd = [], []
    for sym in ("SPY", "QQQ", "IWM"):
        days = sorted(b["date"] for b in bars(sym))
        prev = {days[i]: days[i - 1] for i in range(1, len(days))}
        D = intraday(sym, rng, itv)
        time.sleep(1)
        for d, bd in D.items():
            # الدقائقُ منذ منتصف الليل بتوقيت نيويورك: الشمعةُ الأولى 9:30
            if not bd:
                continue
            base = bd[0][0]
            bd = [(570 + (x[0] - base), *x[1:]) for x in bd]
            bd = [x for x in bd if 570 <= x[0] < 960]
            dp = prev.get(d)
            iv = ((vxn.get(dp) if sym == "QQQ" else None) or ((vx.get(dp) or 0) * (1.25 if sym != "SPY" else 1.0))) if dp else None
            if not iv or len(bd) < 5:
                continue
            iv *= IVM
            done = False
            for i in range(2, len(bd) - 1):
                if done or bd[i][0] >= 900:
                    break
                h0, l0, h2, l2 = bd[i - 2][2], bd[i - 2][3], bd[i][2], bd[i][3]
                up = l2 > h0 and (l2 - h0) / bd[i][4] >= MIN_GAP
                dn = h2 < l0 and (l0 - h2) / bd[i][4] >= MIN_GAP
                if not (up or dn):
                    continue
                edge = l2 if up else h2
                for j in range(i + 1, len(bd)):
                    m, o, h, l, c = bd[j]
                    if m >= 900:
                        break
                    if (up and l <= edge) or (dn and h >= edge):
                        for tgt in (2.0, 4.0):
                            for call in (True, False):
                                r = ride(bd, j + 1, edge, m, iv, call, tgt, step)   # بسعر الشمعة عند بدئها: وقتٌ أطولُ فعقدٌ أغلى (الأحوط)
                                if r is not None:
                                    rows.append((d, sym, tgt, call == up, r))
                        done = True
                        break
            for _ in range(2):                                      # دخولٌ عشوائيٌّ في اليوم نفسِه
                j = random.randrange(1, max(2, len([x for x in bd if x[0] < 900])))
                for tgt in (2.0, 4.0):
                    call = random.random() < 0.5
                    r = ride(bd, j + 1, bd[j][4], bd[j][0] + step, iv, call, tgt, step)
                    if r is not None:
                        rnd.append((d, sym, tgt, None, r))
    return rows, rnd


def stat(name, xs):
    if len(xs) < 12:
        print(f"  {name:40s} n={len(xs)}"); return
    ds = sorted({x[0] for x in xs}); mid = ds[len(ds) // 2]
    v = np.array([x[4] for x in xs]); h1 = np.array([x[4] for x in xs if x[0] < mid]); h2 = np.array([x[4] for x in xs if x[0] >= mid])
    print(f"  {name:40s} n={len(v):5d} · {v.mean() * 100:+6.1f}% · فوز {(v > 0).mean() * 100:3.0f}% · النصفان {h1.mean() * 100:+6.1f}% / {h2.mean() * 100:+6.1f}%")


random.seed(7)
print(f"══════ ‏FVG · ‏IVM={IVM} · أدنى فجوة {MIN_GAP * 100:.2f}٪")
for lab, rng, itv, step in (("خمسُ دقائق · ستّون يوماً", "60d", "5m", 5), ("الساعة · سنتان", "730d", "60m", 60)):
    R, N = run(rng, itv, step)
    print(f"── {lab}")
    for tgt in (2.0, 4.0):
        stat(f"×{tgt:g} · مع اتّجاه الفجوة", [x for x in R if x[2] == tgt and x[3]])
        stat(f"×{tgt:g} · عكسَه", [x for x in R if x[2] == tgt and not x[3]])
        stat(f"×{tgt:g} · عشوائيّ", [x for x in N if x[2] == tgt])

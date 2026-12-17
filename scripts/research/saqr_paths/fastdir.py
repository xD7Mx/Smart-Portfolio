"""طرقٌ سريعةٌ لاتّجاه اليوم بدل المتوسّطات (سؤالُ المالك 2026-12-17: «ألا توجد طريقةٌ غيرُ المتوسّطات لأنّها بطيئة — مثل الفوليوم بروفايل
أو اكتشاف الزخم أو طرقٍ تقنيّةٍ أدقّ؟ المتوسّطاتُ مدرسةٌ قديمةٌ للصفقات الطويلة، والمضاربةُ التي نفعلها تكون متأخّرة»).

  أ) سعرُ التداول المرجَّح بالحجم (‏VWAP، أقربُ ما يُقاس من الفوليوم بروفايل بشموعٍ لا بصفقات): فوقه ⇐ عقدُ شراء، تحته ⇐ عقدُ بيع —
     عند 10:30 و11:30، وببُعدٍ عنه (0 · 0.2٪ · 0.4٪) — شموعُ الساعة سنتين
  ب) كسرُ نطاق الافتتاح (أوّلُ 30 دقيقة) — أوّلُ كسرٍ فوقه ⇐ شراء وتحته ⇐ بيع عند سعر الكسر — شموعُ الخمس دقائق (ستّون يوماً)
مقابل الاتّجاه المعاكس والعشوائيّ؛ عقدٌ لأجل اليوم عند السعر، الهدفُ ×4 وإلا الإغلاق، بلاك-شولز بتقلّب مؤشّر الخوف × ‏IVM وفارقٌ 3٪.

    IVM=1.6 python3 scripts/research/saqr_paths/fastdir.py
"""
import datetime as dt
import os
import sys
import time

import httpx
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from load import bars        # noqa: E402
from paths import bs         # noqa: E402
import paths2 as p2          # noqa: E402

COST = 0.03
IVM = float(os.environ.get("IVM", "1.6"))
vix, reg, _a, _v = p2.market()
vx = {d: v / 100 for d, v in vix.items()}
vxn = {b["date"]: b["close"] / 100 for b in bars("VXN")}


def intraday(sym, rng, itv):
    r = httpx.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range={rng}&interval={itv}", headers={"User-Agent": "Mozilla/5.0"}, timeout=40)
    res = r.json()["chart"]["result"][0]
    q, off = res["indicators"]["quote"][0], res["meta"]["gmtoffset"]
    out = {}
    for i, t in enumerate(res["timestamp"]):
        if q["close"][i] is None or q["open"][i] is None:
            continue
        ts = dt.datetime.fromtimestamp(t + off, dt.timezone.utc)
        m = ts.hour * 60 + ts.minute
        if 570 <= m < 960:
            out.setdefault(ts.date().isoformat(), []).append((m, q["open"][i], q["high"][i], q["low"][i], q["close"][i], q["volume"][i] or 0))
    return {d: sorted(v) for d, v in out.items()}


def ride(bd, S, t_in, iv, call, step):
    """من دقيقة ‏t_in إلى 15:45: ×4 على أعلى الشمعة (أدناها للبيع) وإلا الإغلاق."""
    T = lambda m: max(960 - m, 15) / 60 / 8760
    p0 = float(bs(S, S, T(t_in), iv, call))
    if p0 <= S * 0.0002:
        return None
    for (m, o, h, l, c, v) in bd:
        if m + step <= t_in:
            continue
        if float(bs(h if call else l, S, T(m + step / 2), iv, call)) >= 4 * p0:
            return (4 * p0 * (1 - COST)) / (p0 * (1 + COST)) - 1
    return (float(bs(bd[-1][4], S, 15 / 60 / 8760, iv, call)) * (1 - COST)) / (p0 * (1 + COST)) - 1


def ivof(sym, d, prev):
    dp = prev.get(d)
    iv = (vxn.get(dp) if sym == "QQQ" else None) or ((vx.get(dp) or 0) * (1.25 if sym != "SPY" else 1.0))
    return iv * IVM if iv else None


A, B = [], []        # (يوم, نوع, مع/عكس, بُعد, عائد)
for sym in ("SPY", "QQQ", "IWM"):
    days = sorted(b["date"] for b in bars(sym))
    prev = {days[i]: days[i - 1] for i in range(1, len(days))}
    H = intraday(sym, "730d", "60m"); time.sleep(1)
    for d, bd in H.items():
        iv = ivof(sym, d, prev)
        if not iv or len(bd) < 6:
            continue
        for k, t_in in ((1, 630), (2, 690)):
            pv = sum((x[2] + x[3] + x[4]) / 3 * x[5] for x in bd[:k]); vv = sum(x[5] for x in bd[:k])
            if not vv:
                continue
            S, vw = bd[k - 1][4], pv / vv
            dist = S / vw - 1
            for call in (True, False):
                r = ride(bd, S, t_in, iv, call, 60)
                if r is not None:
                    A.append((d, f"{t_in // 60}:{t_in % 60:02d}", (dist > 0) == call, abs(dist), r))
    M = intraday(sym, "60d", "5m"); time.sleep(1)
    for d, bd in M.items():
        iv = ivof(sym, d, prev)
        rng = [x for x in bd if x[0] < 600]
        if not iv or len(rng) < 5:
            continue
        hi, lo = max(x[2] for x in rng), min(x[3] for x in rng)
        brk = next(((x[0] + 5, x[4], x[4] > hi) for x in bd if x[0] >= 600 and (x[4] > hi or x[4] < lo)), None)
        if not brk or brk[0] > 900:
            continue
        for call in (True, False):
            r = ride([x for x in bd if x[0] >= brk[0] - 5], brk[1], brk[0], iv, call, 5)
            if r is not None:
                B.append((d, "كسر", brk[2] == call, 0, r))


def stat(name, xs):
    if len(xs) < 12:
        print(f"  {name:46s} n={len(xs)}"); return
    ds = sorted({x[0] for x in xs}); mid = ds[len(ds) // 2]
    v = np.array([x[4] for x in xs]); h1 = np.array([x[4] for x in xs if x[0] < mid]); h2 = np.array([x[4] for x in xs if x[0] >= mid])
    print(f"  {name:46s} n={len(v):5d} · {v.mean() * 100:+6.1f}% · فوز {(v > 0).mean() * 100:3.0f}% · ×4 {(v > 1).mean() * 100:3.0f}% · النصفان {h1.mean() * 100:+6.1f}% / {h2.mean() * 100:+6.1f}%")


print(f"\n══════ ‏IVM={IVM}")
print("أ) VWAP بشموع الساعة (سنتان)")
for t in ("10:30", "11:30"):
    X = [x for x in A if x[1] == t]
    stat(f"   {t} · العشوائيّ", X)
    for th in (0.0, 0.002, 0.004):
        stat(f"   {t} · مع VWAP (بُعدٌ > {th * 100:.1f}٪)", [x for x in X if x[2] and x[3] > th])
        stat(f"   {t} · عكسَه", [x for x in X if not x[2] and x[3] > th])
print("ب) كسرُ نطاق الافتتاح 30 دقيقة (خمسُ دقائق · ستّون يوماً)")
stat("   العشوائيّ (الاتّجاهان عند الكسر)", B)
stat("   مع الكسر", [x for x in B if x[2]])
stat("   عكسَه", [x for x in B if not x[2]])

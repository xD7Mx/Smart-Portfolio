#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها — كلفةُ التنفيذ الحقيقية وانحرافُ التقلّب بين الجهتين (المالك 2026-12-19: «أريد فرصةً جيدةً كلَّ يوم»).
نماذجُ القياس كلُّها تحسب فارقاً ثابتاً 3٪ لكلّ جهةٍ وتقلّباً واحداً للشراء والبيع — وهذا يظلم العقودَ القريبة من السعر (فارقُها سنتٌ
على عقدٍ بدولارين) ويظلم عقودَ الشراء إن كانت أرخصَ تسعيراً. فمن سلسلة التطبيق أثناء الجلسة:
لكلّ رمزٍ (‏SPY · QQQ · IWM) وأجلٍ (اليوم · الغد) وبُعدٍ عن السعر: الفارقُ بالدولار ونسبتُه من المنتصف، ودلتا العقد،
والتقلّبُ الضمنيُّ من المنتصف ÷ مؤشّر الخوف لكلّ جهة. لا يكتب شيئاً.
(سلسلةُ التطبيق نفسُها — ‏options_chain.chain — لا مصدرٌ جديد.)
"""
import asyncio
import datetime as dt
import sys
import math
import statistics as stt

import httpx

sys.path.insert(0, "/app")
from app.services import options_chain as OC        # noqa: E402

H = {"User-Agent": "Mozilla/5.0"}
N = lambda x: 0.5 * (1 + math.erf(x / math.sqrt(2)))


def bs(S, K, T, s, call):
    if T <= 0 or s <= 0:
        return max(0.0, (S - K) if call else (K - S))
    d1 = (math.log(S / K) + s * s / 2 * T) / (s * math.sqrt(T)); d2 = d1 - s * math.sqrt(T)
    return S * N(d1) - K * N(d2) if call else K * N(-d2) - S * N(-d1)


def implied(px, S, K, T, call):
    lo, hi = 0.01, 5.0
    if bs(S, K, T, hi, call) < px or bs(S, K, T, lo, call) > px:
        return None
    for _ in range(60):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if bs(S, K, T, m, call) < px else (lo, m)
    return (lo + hi) / 2


def vix_prev(sym):
    r = httpx.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=10d&interval=1d", headers=H, timeout=30).json()["chart"]["result"][0]
    cs = [(dt.datetime.fromtimestamp(t, dt.timezone.utc).date(), c) for t, c in zip(r["timestamp"], r["indicators"]["quote"][0]["close"]) if c]
    today = dt.datetime.now(dt.timezone.utc).date()
    return [c for d, c in cs if d < today][-1] / 100


async def main():
    now = dt.datetime.now(dt.timezone.utc)
    vix, vxn = vix_prev("^VIX"), vix_prev("^VXN")
    print(f"الآن {now:%Y-%m-%d %H:%M}Z · مؤشّرُ الخوف للأمس {vix * 100:.2f} · ‏VXN {vxn * 100:.2f}")
    for sym in ("SPY", "QQQ", "IWM"):
        first = await OC.chain(sym)
        if not first:
            print(f"\n══ {sym} · لا سلسلة"); continue
        S = float(first.get("price") or 0)
        base = vxn if sym == "QQQ" else vix * (1.25 if sym == "IWM" else 1.0)
        exps = [e for e in first.get("expirations") or [] if e["dte"] <= 3][:2]
        print(f"\n══ {sym} · السعر {S:.2f} · الآجالُ {[e['date'] for e in exps]}")
        for e in exps:
            ch = first if e["t"] == first.get("expiry") else await OC.chain(sym, e["t"])
            if not ch:
                continue
            exp_close = dt.datetime.fromisoformat(e["date"] + "T21:00:00+00:00")
            T = (exp_close - now).total_seconds() / (365 * 86400)
            if T <= 0:
                continue
            rows = []
            for call, lst in ((True, ch.get("calls") or []), (False, ch.get("puts") or [])):
                for o in lst:
                    K, b, a = o.get("strike"), float(o.get("bid") or 0), float(o.get("ask") or 0)
                    if not K or b <= 0 or a <= 0 or a < b:
                        continue
                    mid = (a + b) / 2
                    m = (K / S - 1) * (1 if call else -1)            # موجبٌ = خارجَ السعر
                    iv = implied(mid, S, K, T, call)
                    dl = None
                    if iv:
                        d1 = (math.log(S / K) + iv * iv / 2 * T) / (iv * math.sqrt(T)); dl = N(d1) if call else 1 - N(d1)
                    rows.append((call, m, a - b, (a - b) / mid, dl or 0, mid, iv / base if iv else None))
            ex = e["date"][2:].replace("-", "")
            print(f"  الأجل 20{ex} · باقٍ {T * 365 * 24:.1f} ساعة")
            for lab, lo, hi in (("عند السعر ±0.25٪", -0.0025, 0.0025), ("خارجَه 0.25–0.75٪", 0.0025, 0.0075), ("خارجَه 0.75–1.5٪", 0.0075, 0.015),
                                ("داخلَه 0.25–0.75٪", -0.0075, -0.0025)):
                for call in (True, False):
                    x = [r for r in rows if r[0] == call and lo <= r[1] < hi]
                    if not x:
                        continue
                    ivm = [r[6] for r in x if r[6]]
                    print(f"    {lab:18s} {'شراء' if call else 'بيع '} n={len(x):3d} · المنتصف {stt.median([r[5] for r in x]):6.2f}$ · الفارق {stt.median([r[2] for r in x]):.3f}$"
                          f" = {stt.median([r[3] for r in x]) * 100:4.1f}٪ · دلتا {stt.median([r[4] for r in x]):.2f}"
                          f" · ‏IVM {stt.median(ivm) if ivm else float('nan'):.2f}")


asyncio.run(main())

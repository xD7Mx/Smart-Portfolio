#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها — مؤشّرُ المالك المركّب داخلَ الجلسة على أسهم الشركات نفسِها (المالك 2026-12-24: «صفقات من رادار مؤشري المركب سواء كان التحليل على السهم نفسه ثم العقد»).

شموعُ الساعة لسنتين من المصدر. أوّلُ لونٍ في اليوم عند 10:30 أو 11:30 أو 12:30: لونُ CVD D7M بهايكن آشي على الساعة، ودلتا اليوم في جهته وقوّتُها مثلُ ونصفُ وسيطها في الساعة
نفسِها من أربعين يوماً، وخمسٌ على الأقلّ من القراءات السبع — ثوابتُ القاعدة المجمَّدة كما هي (‏cvd_pair.signal). ثمّ: أين انتهى السهمُ عند الإغلاق وغداً، وكم مرّةً تحرّك بما يكفي لعقد.
لا يكتب شيئاً، ويطبع النتائجَ وحدَها.
"""
import asyncio
import datetime as dt
import sys
from collections import defaultdict
from statistics import median
from zoneinfo import ZoneInfo

sys.path.insert(0, "/app")
NY = ZoneInfo("America/New_York")
NAMES = ("AAPL AMD AMZN AVGO BA BABA COIN COST CRM CRWD CVX DIS GOOGL GS HD HOOD INTC JPM LLY LRCX META MRVL MSFT MSTR MU NFLX NKE NVDA ORCL PANW PLTR PYPL QCOM ROKU SHOP SMCI SNOW SOFI TSLA TSM UBER UNH WMT XOM").split()


async def bars(c, s):
    z = await c.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?range=730d&interval=1h")
    if z.status_code != 200:
        print("  تعذّر", s, z.status_code)
        return {}
    r = (z.json()["chart"]["result"] or [{}])[0]
    q = (r.get("indicators", {}).get("quote") or [{}])[0]
    D = defaultdict(list)
    for t, o, h, lo, x, v in zip(r.get("timestamp") or [], *(q.get(k, []) for k in ("open", "high", "low", "close", "volume"))):
        if None not in (o, h, lo, x):
            t = dt.datetime.fromtimestamp(t, NY)
            if 570 <= t.hour * 60 + t.minute < 960:
                D[t.date()].append((o, h, lo, x, float(v or 0)))
    return {d: b for d, b in D.items() if len(b) == 7}               # نصفُ الجلسة خارجَ القياس


def delta(b):
    o, h, lo, c, v = b
    w, body = h - max(o, c) + min(o, c) - lo, abs(c - o)
    r = .5 * (w + 2 * body) / (w + body) if w + body > 0 else .5
    return v * (r or .5) * (1 if c >= o else -1)


sg = lambda x: (x > 0) - (x < 0)                                    # noqa: E731


def signals(D, need=5, times=1.5):
    ds = sorted(D)
    cum = ho = pc = None
    e1 = e2 = None
    past, out, last_c = defaultdict(list), [], None
    for i, d in enumerate(ds):
        b, a, vol, pv = D[d], 0.0, 0.0, 0.0
        y = D[ds[i - 1]] if i else None
        cl = [D[x][-1][3] for x in ds[max(0, i - 20):i]]
        hit = None
        for k, x in enumerate(b):
            o = cum or 0.0
            cum = o + delta(x)
            hc = (o + cum) / 2
            ho, pc = (hc if ho is None else (ho + pc) / 2), hc
            c = x[3]
            e1, e2 = (c, c) if e1 is None else (e1 + 2 / 18 * (c - e1), e2 + 2 / 21 * (c - e2))
            a, vol, pv = a + delta(x), vol + x[4], pv + (x[1] + x[2] + c) / 3 * x[4]
            z = a / max(vol, 1)
            if y and len(cl) == 20 and k < 3 and hit is None and len(past[k]) >= 20:
                s = sg(hc - ho)
                piv = (max(q[1] for q in y) + min(q[2] for q in y) + y[-1][3]) / 3
                n7 = sum(sg(c - q) for q in (piv, pv / max(vol, 1), b[0][0], e1, e2, last_c)) + sg(cl[-1] - sum(cl) / 20)
                st = abs(z) / max(median(past[k][-40:]), 1e-9)
                if s and s * z > 0 and s * n7 >= need and st >= times:
                    hit = (k, s, c, st)
            past[k].append(abs(z))
            last_c = c
        nx = D[ds[i + 1]] if i + 1 < len(ds) else None
        rest = {k: (b[-1][3] / b[k][3] - 1, (nx[-1][3] / b[k][3] - 1) if nx else None, max(q[1] for q in b[k + 1:]) / b[k][3] - 1, min(q[2] for q in b[k + 1:]) / b[k][3] - 1) for k in range(3)}
        out.append((d, hit, rest))
    return out


def tt(w):
    if len(w) < 20:
        return "قليل"
    m = sum(w) / len(w)
    sd = (sum((x - m) ** 2 for x in w) / (len(w) - 1)) ** .5
    return f"{100 * m:+.3f}٪ (t {m / sd * len(w) ** .5:+.1f})"


async def main():
    import httpx
    S = {}
    async with httpx.AsyncClient(timeout=20, headers={"User-Agent": "Mozilla/5.0"}) as c:
        for s in ["SPY", *NAMES]:
            D = await bars(c, s)
            await asyncio.sleep(1.0)
            if len(D) > 120:
                S[s] = signals(D)
    base = {k: defaultdict(list) for k in range(3)}
    for s, v in S.items():
        if s != "SPY":
            for d, _, r in v:
                for k in range(3):
                    base[k][d].append(r[k])
    days = sorted(base[0])
    mid = days[len(days) // 2]
    print(f"شركات {len(S) - 1} · جلسات {len(days)} من {days[0]} إلى {days[-1]}")
    for side, nm in ((1, "أخضر"), (-1, "أحمر")):
        raw, ex, nxt, nex, big, day1 = (defaultdict(list) for _ in range(6))
        n = win = 0
        for s, v in S.items():
            if s == "SPY":
                continue
            for d, h, r in v:
                if h and h[1] == side:
                    k, x = h[0], r[h[0]]
                    m = [q[0] for q in base[k][d]]
                    raw[d].append(side * x[0])
                    ex[d].append(side * (x[0] - sum(m) / len(m)))
                    n, win = n + 1, win + (side * x[0] > 0)
                    big[d].append((x[2] if side > 0 else -x[3]) >= .015)
                    day1[d].append((h[3], side * x[0]))
                    if x[1] is not None:
                        m1 = [q[1] for q in base[k][d] if q[1] is not None]
                        nxt[d].append(side * x[1])
                        nex[d].append(side * (x[1] - sum(m1) / len(m1)))
        f = lambda w, u=lambda d: True: [sum(z) / len(z) for d, z in w.items() if u(d)]          # noqa: E731
        print(f"══ {nm}: {n} إشارة في {len(raw)} يوماً · في جهتها عند الإغلاق {100 * win / max(1, n):.0f}٪")
        print(f"  إلى الإغلاق: السهمُ {tt(f(raw))} · فوق بقيّة الشركات {tt(f(ex))} · النصفُ الأوّل {tt(f(ex, lambda d: d < mid))} والثاني {tt(f(ex, lambda d: d >= mid))}")
        print(f"  إلى إغلاق الغد: السهمُ {tt(f(nxt))} · فوق بقيّة الشركات {tt(f(nex))}")
        print(f"  تحرّك 1.5٪ في جهته قبل الإغلاق {100 * sum(map(sum, big.values())) / max(1, n):.0f}٪ — وكلُّ سهمٍ كلَّ يومٍ من الساعة نفسِها {100 * sum(((q[2] if side > 0 else -q[3]) >= .015) for z in base[1].values() for q in z) / max(1, sum(map(len, base[1].values()))):.0f}٪")
        print(f"  أقوى إشارةٍ في اليوم وحدَها: {tt([max(z)[1] for z in day1.values()])}")


asyncio.run(main())

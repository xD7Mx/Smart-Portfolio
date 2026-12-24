#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها — ‏H164: كم كان ثمنُ عقود اليوم نفسِه فعلاً في أيّام الإشارة، أمام الثمن المحسوب في القياس؟

نظريّةُ العقدين معاً (كولٌ وبوتٌ يومَ يتّفق المحورُ والأطرُ على الهبوط) قيست بثمنٍ من مؤشّر اليوم الواحد مضبوطٍ على يومين عاديّين (21 و22 ديسمبر).
وهنا أسعارُ التنبيهات المحفوظة لعقود SPY وQQQ التي تنتهي في يومها: التباينُ المسعَّر فيها ÷ المحسوبُ لحظتَها، يوماً يوماً.
السعرُ عند المزوّد متأخّرٌ ربعَ ساعة، فالسوقُ المقابلُ له قبل العيّنة بربع ساعة. تُطبع النسبُ وحدها.
"""
import asyncio
import datetime as dt
import math
import sys
from collections import defaultdict
from zoneinfo import ZoneInfo

sys.path.insert(0, "/app")
from app.services import uoa as U                                   # noqa: E402

NY, AT, FAC = ZoneInfo("America/New_York"), [.25, .5, 1, 1.5, 2, 3, 4, 5], [.87, .83, .745, .655, .58, .46, .34, .25]
HH, FIX, MULT = [.5, 1.5, 2.5, 3.5, 4.5], [1.02, .98, 1.02, 1.08, 1.18], {"SPY": 1.0, "QQQ": 1.37}
LATE = ([4.5, 5, 5.5, 5.75], [1.0, .9, .75, .67])                    # بعد 14:00: المسعَّرُ عندها مضروباً في نسبة الحركة الباقية


def ip(x, xs, ys):
    if x <= xs[0]:
        return ys[0]
    for a, b, p, q in zip(xs, xs[1:], ys, ys[1:]):
        if x <= b:
            return p + (q - p) * (x - a) / (b - a)
    return ys[-1]


def N(x):
    return .5 * (1 + math.erf(x / 2 ** .5))


def bs(S, K, s, call):
    d = math.log(S / K) / s + s / 2
    v = S * N(d) - K * N(d - s)
    return v if call else v - S + K


def implied(p, S, K, call):
    lo, hi = 1e-4, .08
    if p <= max(S - K if call else K - S, 0) + .01:
        return None
    for _ in range(40):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if bs(S, K, m, call) < p else (lo, m)
    return lo


async def chart(c, s, iv):
    z = await c.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?range=1mo&interval={iv}")
    if z.status_code != 200:
        print("تعذّر", s, z.status_code)
        return {}
    r, out = z.json()["chart"]["result"][0], {}
    for t, o in zip(r["timestamp"], r["indicators"]["quote"][0]["open"]):
        if o:
            out[t] = o
    return out


async def main():
    import httpx
    al = [a for a in U.history() if a.get("src", "live") == "live" and a.get("symbol") in MULT and a.get("expiry") == a.get("date") and a.get("type") in ("call", "put")]
    P = {}
    async with httpx.AsyncClient(timeout=30, headers={"User-Agent": "Mozilla/5.0"}) as c:
        for s, iv in (("SPY", "5m"), ("QQQ", "5m"), ("%5EVIX1D", "60m")):
            P[s] = await chart(c, s, iv)
            await asyncio.sleep(1.2)
    V = defaultdict(dict)
    for t, o in P["%5EVIX1D"].items():
        x = dt.datetime.fromtimestamp(t, NY)
        if x.minute == 30:
            V[x.date().isoformat()][x.hour + x.minute / 60 - 9.5] = o
    G, seen = defaultdict(list), set()
    for a in al:
        call, K = a["type"] == "call", float(a["strike"])
        for t, px in a.get("ticks") or []:
            x = dt.datetime.fromisoformat(t).replace(tzinfo=dt.timezone.utc) - dt.timedelta(minutes=15)
            y = x.astimezone(NY)
            at, d, b = y.hour + y.minute / 60 - 9.5, y.date().isoformat(), int(x.timestamp()) // 300 * 300
            key = (a["symbol"], call, K, x)
            if d != a["date"] or not .4 <= at <= 5.8 or len(V.get(d, {})) < 3 or key in seen:
                continue
            seen.add(key)
            S0, S1 = P[a["symbol"]].get(b), P[a["symbol"]].get(b + 300)
            if not S0 or not S1:
                continue
            S = S0 + (S1 - S0) * (x.timestamp() - b) / 300
            h = V[d]
            z = min(at, 4.5)
            s = ip(z, sorted(h), [h[q] for q in sorted(h)]) / 100 / math.sqrt(252) * MULT[a["symbol"]] * ip(z, AT, FAC) * ip(z, HH, FIX) * ip(at, *LATE)
            if abs(math.log(K / S)) > (.9 if at < 4.6 else 1.6) * s:
                continue
            v = implied(float(px), S, K, call)
            if v:
                G[(a["symbol"], d)].append((at, call, v / s, S))
    print("نسبةُ التباين المسعَّر فعلاً إلى المحسوب (1.00 = كما في القياس)")
    for (s, d), v in sorted(G.items()):
        row = []
        for lo, hi, nm in ((.4, 1.5, "10–11"), (1.5, 2.5, "11–12"), (2.5, 4.6, "12–14"), (4.6, 5.8, "14–15:15")):
            q = sorted(r for at, _, r, _ in v if lo <= at < hi)
            row.append(f"{nm}: {q[len(q) // 2]:.2f} ({len(q)})" if len(q) > 4 else f"{nm}: —")
        c, p = sorted(r for _, k, r, _ in v if k), sorted(r for _, k, r, _ in v if not k)
        md = lambda q: f"{q[len(q) // 2]:.2f}" if q else "—"            # noqa: E731
        print(f"  {s} {d} · " + " · ".join(row) + f" · كول {md(c)} بوت {md(p)} · VIX1D " + "/".join(f"{V[d][k]:.0f}" for k in sorted(V[d])[:3]))


asyncio.run(main())

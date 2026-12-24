#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها — مؤشّرُ المالك CVD D7M وهايكن آشي على الأسهم نفسِها (المالك 2026-12-24: «لو كان اخضر يقدم الكول على البوت او العكس»).

  ١ عقودُ المنافس الخمسة: ماذا كان يقول المؤشّرُ على سهمها لحظةَ شرائه؟ وأين كان السعرُ من المحور والفيبو التلقائي؟
  ٢ عقودُ الراصد الفعليّة: هل يربح العقدُ الذي يوافق لونَ المؤشّر على سهمه أكثرَ من الذي يخالفه؟
الشراءُ بأوّل سعرٍ بعد ربع ساعةٍ من التنبيه، وفرقُ 2٪ في كلّ جهة، وعمولةُ 2.29$ لكلّ أمر، بكامل 250$. لا يكتب شيئاً.
"""
import asyncio
import datetime as dt
import math
import sys
from collections import Counter, defaultdict
from zoneinfo import ZoneInfo

sys.path.insert(0, "/app")
from app.services import uoa as U                                   # noqa: E402

NY, FEE, HALF, START, TOP = ZoneInfo("America/New_York"), 2.29, .02, 250.0, 42
RIVAL = [("MSTR", 80, "2026-12-22", "15:45"), ("QCOM", 170, "2026-12-22", "15:45"), ("COIN", 100, "2026-12-22", "15:40"), ("MU", 900, "2026-12-23", "09:44"), ("LRCX", 190, "2026-12-23", "13:42")]
LV = (0, .5, .618, 1, 1.1, 1.5, 1.618, 2, -.1, -.5, -.618, -1)


async def chart(c, s):
    z = await c.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?range=1mo&interval=5m")
    if z.status_code != 200:
        print("  تعذّر", s, z.status_code)
        return []
    r = (z.json()["chart"]["result"] or [{}])[0]
    q = (r.get("indicators", {}).get("quote") or [{}])[0]
    return [(dt.datetime.fromtimestamp(t, NY), o, h, lo, x, v or 0) for t, o, h, lo, x, v in zip(r.get("timestamp") or [], *(q.get(k, []) for k in ("open", "high", "low", "close", "volume"))) if None not in (o, h, lo, x)]


def group(b, m):
    out = {}
    for t, o, h, lo, x, v in b:
        k = t.replace(minute=0, second=0) + dt.timedelta(minutes=((t.hour * 60 + t.minute - 570) // m) * m + 570 - t.hour * 60)
        if k in out:
            g = out[k]
            out[k] = (g[0], g[1], max(g[2], h), min(g[3], lo), x, g[5] + v)
        else:
            out[k] = (k, o, h, lo, x, v)
    return [out[k] for k in sorted(out)]


def delta(g):
    _, o, h, lo, c, v = g
    tw, bw, body = h - max(o, c), min(o, c) - lo, abs(c - o)
    r = .5 * (tw + bw + 2 * body) / (tw + bw + body) if tw + bw + body > 0 else .5
    return v * (r or .5) * (1 if c >= o else -1)


def colors(G, m):
    """لكلّ شمعةٍ مكتملة: (وقتُ إغلاقها، لونُ CVD بهايكن آشي، فوق متوسّطه 200 أو تحته، لونُ هايكن آشي للسعر)."""
    cum = e = 0.0
    ho = hp = pc = pp = None
    out = []
    for g in G:
        o = cum
        cum += delta(g)
        hc = (o + cum) / 2
        ho = hc if ho is None else (ho + pc) / 2
        pc = hc
        e = hc if not out else e + 2 / 201 * (hc - e)
        c = sum(g[1:5]) / 4
        hp = (g[1] + c) / 2 if hp is None else (hp + pp) / 2
        pp = c
        out.append((g[0] + dt.timedelta(minutes=m), 1 if hc > ho else -1, 1 if hc > e else -1, 1 if c > hp else -1))
    return out


def fib(G, mult=3, L=3):
    a, p, tr = None, [], []
    for t in range(len(G)):
        _, _, h, lo, c, _ = G[t]
        y = G[t - 1][4] if t else c
        tr.append(max(h - lo, abs(h - y), abs(lo - y)))
        a = None if t < 9 else sum(tr) / 10 if a is None else (a * 9 + tr[-1]) / 10
        if t < 2 * L or a is None:
            continue
        for hi in (True, False):
            s = [G[k][2] if hi else -G[k][3] for k in range(t - 2 * L, t + 1)]
            if max(s[L + 1:]) > s[L] or max(s[:L]) >= s[L]:
                continue
            q = abs(s[L])
            if not p or (p[-1][1] == hi and (q > p[-1][0] if hi else q < p[-1][0])):
                p[-1:] = [(q, hi)]
            elif p[-1][1] != hi and abs(q / p[-1][0] - 1) >= a / c * mult and (q > p[-1][0]) == hi:
                p.append((q, hi))
    return [] if len(p) < 2 else sorted((p[-1][0] + (p[-2][0] - p[-1][0]) * x, x) for x in LV)


def at(v, t):
    z = [x for x in v if x[0] <= t]
    return z[-1] if z else None


def when(a):
    t = dt.datetime.fromisoformat(str(a["at"]).replace("Z", "+00:00"))
    return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)


def play(a, tp, sessions):
    t0, buy, last, seen = when(a) + dt.timedelta(minutes=14), None, None, []
    for t, px in a["ticks"]:
        x = dt.datetime.fromisoformat(t).replace(tzinfo=dt.timezone.utc)
        d = x.astimezone(NY).date().isoformat()
        if x < t0:
            continue
        if d not in seen:
            seen.append(d)
            if len(seen) > sessions:
                break
        if buy is None:
            if d != a["date"] or not 30 <= 102 * float(px) <= START - FEE:
                return None
            buy = float(px) * (1 + HALF)
            continue
        last = float(px) * (1 - HALF)
        if tp and last >= buy * (1 + tp):
            last = buy * (1 + tp)
            break
    if buy is None or last is None:
        return None
    n = int((START - FEE) // (100 * buy))
    return (100 * n * (last - buy) - 2 * FEE) / START


async def main():
    import httpx
    al = [a for a in U.history() if a.get("src", "live") == "live" and a.get("entry") and a.get("ticks") and a.get("S") and .3 <= a["entry"] <= 2.4 and a["symbol"] not in U.ETFS and not a["symbol"].startswith("^")]
    top = [s for s, _ in Counter(a["symbol"] for a in al).most_common(TOP)]
    B = {}
    async with httpx.AsyncClient(timeout=20, headers={"User-Agent": "Mozilla/5.0"}) as c:
        for s in dict.fromkeys([r[0] for r in RIVAL] + top):
            b = await chart(c, s)
            await asyncio.sleep(1.2)
            if len(b) > 400:
                G = {m: group(b, m) for m in (15, 30, 60)}
                B[s] = (b, G, {m: colors(G[m], m) for m in G})
    print("══ ١ مؤشّرُك على أسهم المنافس لحظةَ شرائه (+ أخضر · − أحمر)")
    for s, k, d, hm in RIVAL:
        if s not in B:
            continue
        b, G, K = B[s]
        t = dt.datetime.fromisoformat(f"{d}T{hm}").replace(tzinfo=NY)
        px = [x for x in b if x[0] <= t][-1][4]
        day = [x for x in b if x[0].date() == t.date() and x[0] < t]
        prev = max(x[0].date() for x in b if x[0].date() < t.date())
        y = [x for x in b if x[0].date() == prev]
        H, L, C = max(x[2] for x in y), min(x[3] for x in y), y[-1][4]
        P = (H + L + C) / 3
        piv = sorted({"المحور": P, "R1": 2 * P - L, "S1": 2 * P - H, "R2": P + H - L, "S2": P - H + L}.items(), key=lambda z: z[1])
        up = [f"{n} {v:.2f}" for n, v in piv if v > px][:2]
        F = [(v, x) for v, x in fib([g for g in G[30] if g[0] + dt.timedelta(minutes=30) <= t]) if v > px][:3]
        hi = max(x[2] for x in b if x[0] >= t)
        sg = lambda i: " ".join(f"{m}د{'+' if at(K[m], t)[i] > 0 else '−'}" for m in (15, 30, 60))               # noqa: E731
        print(f"  {s} كول {k} · السهمُ {px:.2f} ({100 * (px / C - 1):+.1f}٪ عن أمس) · لونُ CVD {sg(1)} · فوق متوسّطه {sg(2)} · هايكن آشي {sg(3)} · دلتا اليوم {'+' if sum(map(delta, day)) > 0 else '−'} · فوقه {' · '.join(up) or 'لا محور'} · فيبو {' · '.join(f'{v:.2f} ({x:g})' for v, x in F) or '—'} · أعلى ما بلغ بعدها {hi:.2f} ({100 * (hi / px - 1):+.1f}٪)")
    rows = []
    for a in al:
        if a["symbol"] not in B:
            continue
        b, _, K = B[a["symbol"]]
        t, s = when(a).astimezone(NY), 1 if a["type"] == "call" else -1
        k15, k30, k60 = (at(K[m], t) for m in (15, 30, 60))
        if not (k15 and k30 and k60):
            continue
        d = sum(delta(x) for x in b if x[0].date() == t.date() and x[0] + dt.timedelta(minutes=5) <= t)
        rows.append((a, s, {"لونُ CVD 30د": s * k30[1], "لونُ CVD ساعة": s * k60[1], "CVD فوق متوسّطه 30د": s * k30[2], "دلتا اليوم": s * (1 if d > 0 else -1), "هايكن آشي 30د": s * k30[3],
                            "كلُّها معاً": s * (1 if len({k30[1], k60[1], k30[2], k30[3], 1 if d > 0 else -1}) == 1 else 0) * k30[1]}))
    print(f"\n══ ٢ عقودُ الراصد على {len(B)} شركة: {len(rows)} عقداً · الأيّام {len({r[0]['date'] for r in rows})}")
    for tp, ses in ((None, 1), (.3, 1), (None, 2), (.5, 2)):
        P = [(a, s, f, r) for a, s, f in rows if (r := play(a, tp, ses)) is not None]
        print(f"— {'بلا هدف' if tp is None else f'هدف {100 * tp:.0f}٪'}، يُباع {'في يومه' if ses == 1 else 'غداً'} · {len(P)}")
        for nm in (rows[0][2] if rows else {}):
            o = []
            for lb, side, ok in (("كول يوافق", 1, 1), ("كول يخالف", 1, -1), ("بوت يوافق", -1, 1), ("بوت يخالف", -1, -1)):
                by = defaultdict(list)
                for a, s, f, r in P:
                    if s == side and f[nm] == ok:
                        by[a["date"]].append(r)
                z, w = [r for q in by.values() for r in q], [sum(q) / len(q) for q in by.values()]
                if len(z) > 14:
                    sd = math.sqrt(sum((x - sum(w) / len(w)) ** 2 for x in w) / max(1, len(w) - 1))
                    o.append(f"{lb} {len(z)}: نجح {100 * sum(r > 0 for r in z) / len(z):.0f}٪ {100 * sum(z) / len(z):+.0f}٪ أيّام {sum(x > 0 for x in w)}/{len(w)}" + (f" t{sum(w) / len(w) / sd * len(w) ** .5:+.1f}" if sd else ""))
            print(f"   {nm}: " + " · ".join(o))


asyncio.run(main())

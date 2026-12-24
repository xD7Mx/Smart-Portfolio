#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها — الرادارُ بمؤشّرات الرسم البيانيّ (المالك 2026-12-24: «اجعل التحليل للرادار كالرسم البياني بمؤشراته … ادخل مؤشر rsi المدمج مع الترند والدايفرجنس»).

على سهم كلّ تنبيهٍ لحظةَ ظهوره، على 5 و15 و60 دقيقة: ‏RSI فوق 50، وفوق متوسّطه، والترند (متوسّط 200 شمعة)، والدايفرجنس العاديّ والخفيّ.
ثمّ: هل يربح العقدُ الذي توافقه القراءةُ أكثرَ من الذي تخالفه؟ الشراءُ بأوّل سعرٍ بعد ربع ساعة، وفرقُ 2٪ في كلّ جهة، وعمولةُ 2.29$ لكلّ أمر، بكامل 250$. ويطبع تنبيهاتِ اليوم التي يجتمع لها كلُّ شيء. لا يكتب شيئاً.
"""
import asyncio
import datetime as dt
import math
import sys
from collections import Counter, defaultdict
from zoneinfo import ZoneInfo

sys.path.insert(0, "/app")
from app.services import uoa as U                                   # noqa: E402

NY, FEE, HALF, START, TOP = ZoneInfo("America/New_York"), 2.29, .02, 250.0, 44


async def chart(c, s):
    z = await c.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?range=1mo&interval=5m")
    if z.status_code != 200:
        print("  تعذّر", s, z.status_code)
        return []
    r = (z.json()["chart"]["result"] or [{}])[0]
    q = (r.get("indicators", {}).get("quote") or [{}])[0]
    return [(dt.datetime.fromtimestamp(t, NY), h, lo, x) for t, h, lo, x in zip(r.get("timestamp") or [], *(q.get(k, []) for k in ("high", "low", "close"))) if None not in (h, lo, x)]


def group(b, m):
    out = {}
    for t, h, lo, x in b:
        k = t.replace(minute=0, second=0) + dt.timedelta(minutes=((t.hour * 60 + t.minute - 570) // m) * m + 570 - t.hour * 60)
        g = out.get(k)
        out[k] = (k, h, lo, x) if g is None else (k, max(g[1], h), min(g[2], lo), x)
    return [out[k] for k in sorted(out)]


def read(G, m, p=14, L=5, R=2, keep=6):
    """لكلّ شمعةٍ مكتملة: (وقتُ إغلاقها، RSI حول 50، حول متوسّطه، الترند، دايفرجنس عاديّ، خفيّ) — والقاعُ يُعرف بعد شمعتين منه."""
    c, r, u, v, e, a, out = [g[3] for g in G], [], 0.0, 0.0, None, None, []
    for i, x in enumerate(c):
        d = x - c[i - 1] if i else 0.0
        w = p if i > p else max(1, i)
        u, v = u + (max(d, 0) - u) / w, v + (max(-d, 0) - v) / w
        r.append(100 - 100 / (1 + u / v) if v > 0 else 50.0 if u == 0 else 100.0)
        e = x if e is None else e + 2 / 201 * (x - e)
        a = r[-1] if a is None else a + .2 * (r[-1] - a)
        out.append([G[i][0] + dt.timedelta(minutes=m), 1 if r[-1] > 50 else -1, 1 if r[-1] > a else -1, 1 if x > e else -1, 0, 0])
    for sd, k in ((1, 2), (-1, 1)):
        y = [sd * g[k] for g in G]
        P = [i for i in range(L, len(y) - R) if y[i] <= min(y[i - L:i]) and y[i] < min(y[i + 1:i + R + 1])]
        for q, b in zip(P, P[1:]):
            if 5 <= b - q <= 40:
                for i in range(b + R, min(b + R + keep, len(y))):
                    if y[b] < y[q] and sd * r[b] > sd * r[q]:
                        out[i][4] = sd
                    elif y[b] > y[q] and sd * r[b] < sd * r[q] and out[b + R][3] == sd:
                        out[i][5] = sd
    return out


def at(v, t):
    z = [x for x in v if x[0] <= t]
    return z[-1] if len(z) > 60 else None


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
    return (100 * int((START - FEE) // (100 * buy)) * (last - buy) - 2 * FEE) / START


async def main():
    import httpx
    al = [a for a in U.history() if a.get("src", "live") == "live" and a.get("entry") and a.get("ticks") and .3 <= a["entry"] <= 2.4 and a["symbol"] not in U.ETFS and not a["symbol"].startswith("^")]
    B = {}
    async with httpx.AsyncClient(timeout=20, headers={"User-Agent": "Mozilla/5.0"}) as c:
        for s in [s for s, _ in Counter(a["symbol"] for a in al).most_common(TOP)]:
            b = await chart(c, s)
            await asyncio.sleep(1.1)
            if len(b) > 400:
                B[s] = {m: read(group(b, m), m) for m in (5, 15, 60)}
    rows, today = [], dt.datetime.now(NY).date().isoformat()
    for a in al:
        if a["symbol"] not in B:
            continue
        t, s = when(a).astimezone(NY), 1 if a["type"] == "call" else -1
        k = {m: at(B[a["symbol"]][m], t) for m in (5, 15, 60)}
        if None in k.values():
            continue
        f = {}
        for m, z in k.items():
            f[f"RSI حول 50 · {m}د"], f[f"RSI حول متوسّطه · {m}د"], f[f"الترند · {m}د"] = s * z[1], s * z[2], s * z[3]
            f[f"RSI مع الترند · {m}د"] = s * z[1] if z[1] == z[2] == z[3] else 0
            f[f"دايفرجنس عاديّ · {m}د"], f[f"دايفرجنس خفيّ · {m}د"] = s * z[4], s * z[5]
        g = [k[m][1] for m in k] + [k[m][3] for m in k]
        f["RSI والترند على الأُطر الثلاثة"] = s * g[0] if len(set(g)) == 1 else 0
        rows.append((a, s, f))
    print(f"══ عقودُ الرادار على {len(B)} شركة: {len(rows)} عقداً · الأيّام {len({r[0]['date'] for r in rows})}")
    for tp, ses in ((None, 1), (.3, 1), (None, 2)):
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
                if len(z) > 11 and len(w) > 2:
                    sd = math.sqrt(sum((x - sum(w) / len(w)) ** 2 for x in w) / (len(w) - 1))
                    o.append(f"{lb} {len(z)}: {100 * sum(r > 0 for r in z) / len(z):.0f}٪ {100 * sum(z) / len(z):+.0f}٪ أيّام {sum(x > 0 for x in w)}/{len(w)}" + (f" t{sum(w) / len(w) / sd * len(w) ** .5:+.1f}" if sd else ""))
            print(f"   {nm}: " + " · ".join(o))
    now = [(a, f) for a, s, f in rows if a["date"] == today]
    print(f"══ اليوم {today}: {len(now)} تنبيهاً · توافقها الأُطرُ الثلاثة:")
    for a, f in now:
        if f["RSI والترند على الأُطر الثلاثة"] > 0:
            print(f"  {when(a).astimezone(NY):%H:%M} {a['symbol']} {a['type']} {a['strike']} {a['expiry']} بـ{a['entry']} · مبلغ {a.get('prem')} · دايفرجنس خفيّ {[m for m in (5, 15, 60) if f[f'دايفرجنس خفيّ · {m}د'] > 0]}")


asyncio.run(main())

#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها — ‏H160: تنبيهاتُ التدفّق الحقيقيّة بمعيار المالك (المحورُ والأطر) في الجهتين، كولاً وبوتاً.

المالك 2026-12-24: «الخطأ كان في الاختيار في الاتّجاه الصاعد بدون الاعتماد على تأكيدٍ كمحورٍ أو أطرٍ زمنيّة». و‏H130 قاسه على البوت بثمنٍ محسوب؛ وهذا على التنبيهات نفسِها بأسعارها المرصودة.
الأسئلةُ السبعة لحظةَ التنبيه (‏flow_agree.py): محورُ اليوم · متوسّطُ اليوم بالحجم · الافتتاح · متوسّطا 200 و240 شمعةَ خمس دقائق · إغلاقُ أمس من متوسّط عشرين يوماً · سعرُ ما قبل نصف ساعة —
مرّةً على السوق (‏SPY) ومرّةً على السهم نفسِه. و«معه» اتّفاقُ ستّةٍ منها فأكثر بجهة العقد، و«ضدّه» بعكسها.
السعرُ عند المزوّد متأخّرٌ ربعَ ساعة، فالدخولُ بأوّل عيّنةٍ بعد التنبيه بربع ساعةٍ فأكثر، يُشترى فوقها بـ2٪ ويُباع دونها بـ2٪. لا يكتب شيئاً."""
import asyncio
import datetime as dt
import math
import sys
from collections import defaultdict

sys.path.insert(0, "/app")
from app.services import uoa as U                                   # noqa: E402

OUT, NEED, MOST = 0.02, 5, 70                                       # ‏NEED: مجموعُ السبعة بالإشارة — خمسةٌ تعني ستّةً معه وواحداً ضدّه


def when(a):
    t = dt.datetime.fromisoformat(str(a["at"]).replace("Z", "+00:00"))
    return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)


def ema(x, n):
    a, y = 2 / (n + 1), [x[0]]
    for v in x[1:]:
        y.append(y[-1] + a * (v - y[-1]))
    return y


def scores(r):
    """لكلّ يومٍ: [(وقتُ إغلاق الشمعة، مجموعُ السبعة بالإشارة)]."""
    q, off, D = r["indicators"]["quote"][0], r["meta"]["gmtoffset"], defaultdict(list)
    for ts, o, h, lo, c, v in zip(r["timestamp"], q["open"], q["high"], q["low"], q["close"], q["volume"]):
        x = dt.datetime.fromtimestamp(ts + off, dt.timezone.utc)
        if c and o and h and lo and 570 <= x.hour * 60 + x.minute < 960:
            D[x.date().isoformat()].append((ts + 300, o, h, lo, c, v or 0))
    ds = sorted(D)
    f = [b[4] for d in ds for b in D[d]]
    e1, e2, i, out = ema(f, 200), ema(f, 240), 0, {}
    sg = lambda x: (x > 0) - (x < 0)                                # noqa: E731
    for n, d in enumerate(ds):
        b, pv, vv, rows = D[d], 0.0, 0.0, []
        p = D[ds[n - 1]] if n else None
        piv = (max(x[2] for x in p) + min(x[3] for x in p) + p[-1][4]) / 3 if p else None
        cl = [D[x][-1][4] for x in ds[max(0, n - 20):n]]
        for k, (t, o, h, lo, c, v) in enumerate(b):
            pv, vv = pv + (h + lo + c) / 3 * v, vv + v
            if len(cl) == 20:
                back = b[k - 6][4] if k >= 6 else b[0][1]
                rows.append((t, sg(c - piv) + sg(c - pv / max(vv, 1)) + sg(c - b[0][1]) + sg(c - e1[i]) + sg(c - e2[i]) + sg(cl[-1] - sum(cl) / 20) + sg(c - back)))
            i += 1
        out[d] = rows
    return out


def at(S, t):
    v = [x for x in (S or {}).get(t.date().isoformat(), []) if x[0] <= t.timestamp()]
    return v[-1][1] if v else None


def play(a, tp, same):
    """من أوّل عيّنةٍ بعد ربع ساعة: الهدفُ وإلا آخرُ عيّنةٍ (في يومها أو حتى الانتهاء)."""
    t0, e, last = when(a) + dt.timedelta(minutes=15), None, None
    for t, px in a["ticks"]:
        x = dt.datetime.fromisoformat(t).replace(tzinfo=dt.timezone.utc)
        if x < t0 or t[:10] > a["expiry"] or (same and t[:10] != a["date"]):
            continue
        if e is None:
            e = px * (1 + OUT)
            continue
        if tp and px >= e * tp:
            return (tp * (1 - OUT) - 1) * 100
        last = px
    return None if not e or last is None else (last * (1 - OUT) / e - 1) * 100


def line(v, ex):
    by = defaultdict(list)
    for a in v:
        if a["r"][ex] is not None:
            by[a["date"]].append(a["r"][ex])
    x, w = [sum(q) / len(q) for q in by.values()], [z for q in by.values() for z in q]
    if not w:
        return "—"
    m = sum(x) / len(x)
    s = math.sqrt(sum((z - m) ** 2 for z in x) / (len(x) - 1)) if len(x) > 2 else 0
    return f"{m:+.0f}% t{m / s * math.sqrt(len(x)) if s else 0:+.1f} فوز{100 * sum(z > 0 for z in w) / len(w):.0f} خضراء{sum(z > 0 for z in x)}/{len(x)}"


async def main():
    import httpx
    al = [a for a in U.history() if a.get("src", "live") == "live" and a.get("at") and a.get("type") in ("call", "put") and len(a.get("ticks") or []) > 1 and a.get("expiry")]
    n = defaultdict(int)
    for a in al:
        n[a["symbol"]] += (a.get("prem") or 0) >= 2.5e5
    syms = ["SPY"] + [s for s in sorted(n, key=lambda s: -n[s]) if s != "SPY" and n[s]][:MOST]
    P = {}
    async with httpx.AsyncClient(timeout=30, headers={"User-Agent": "Mozilla/5.0"}) as c:
        for s in syms:
            try:
                z = await c.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?range=60d&interval=5m")
                if z.status_code == 429:
                    print("ياهو طلب التمهّل: يُكتفى بما وصل")
                    break
                P[s] = scores(z.json()["chart"]["result"][0])
            except Exception as e:                                  # noqa: BLE001
                print("تعذّر", s, type(e).__name__)
            await asyncio.sleep(1)
    if "SPY" not in P:
        return print("لا شموعَ لـSPY")
    EX = {"×2 يومَه": (2.0, True), "×4 يومَه": (4.0, True), "×2": (2.0, False), "حتى الانتهاء": (None, False)}
    for a in al:
        t, a["sg"] = when(a), 1 if a["type"] == "call" else -1
        m, o = at(P["SPY"], t), at(P.get(a["symbol"]), t)
        a["m"], a["o"] = None if m is None else m * a["sg"], None if o is None else o * a["sg"]
        a["fund"] = a["symbol"] in U.ETFS or a["symbol"].startswith("^")
        a["r"] = {k: play(a, *v) for k, v in EX.items()}
    days = sorted({a["date"] for a in al})
    print(f"تنبيهاتٌ حيّة {len(al)} في {len(days)} أيّام ({days[0]} ← {days[-1]}) · رموزٌ بشموعها {len(P)}")
    W = (("كلُّها", lambda a: True), ("السوقُ معه", lambda a: a["m"] is not None and a["m"] >= NEED), ("السوقُ ضدّه", lambda a: a["m"] is not None and a["m"] <= -NEED), ("السوقُ مختلط", lambda a: a["m"] is not None and abs(a["m"]) < NEED),
         ("السهمُ معه", lambda a: a["o"] is not None and a["o"] >= NEED), ("كلاهما معه", lambda a: a["o"] is not None and a["m"] is not None and min(a["o"], a["m"]) >= NEED), ("كلاهما ضدّه", lambda a: a["o"] is not None and a["m"] is not None and max(a["o"], a["m"]) <= -NEED))
    for name, f in (("صناديقُ ومؤشّرات · أجلُ يومٍ فأقلّ (مسارُ التدفّق)", lambda a: a["fund"] and (a.get("dte") or 0) <= 1), ("شركات · أجلُ أسبوعٍ فأقلّ · ربعُ مليونٍ فأكثر", lambda a: not a["fund"] and (a.get("dte") or 0) <= 7 and a["prem"] >= 2.5e5)):
        print(f"\n══ {name}")
        for side, lab in ((1, "كول"), (-1, "بوت")):
            for w, g in W:
                v = [a for a in al if f(a) and a["sg"] == side and g(a)]
                if len(v) >= 5:
                    print(f"  {lab} · {w:12} n={len(v):4} · " + " · ".join(f"{k} {line(v, k)}" for k in EX))
    print("\n══ صفقةٌ واحدةٌ في اليوم لكلّ جهة: أوّلُ تنبيهٍ يتّفق معه السوقُ والسهم (10:00–14:00)")
    for name, fund in (("صناديق", True), ("شركات", False)):
        for d in days:
            row = []
            for side in (1, -1):
                v = [a for a in sorted(al, key=when) if a["date"] == d and a["fund"] == fund and a["sg"] == side and (a.get("dte") or 0) <= (1 if fund else 7) and a["prem"] >= 2.5e5 and a["m"] is not None and a["m"] >= NEED
                     and a["o"] is not None and a["o"] >= NEED and 14 * 60 + 45 <= when(a).hour * 60 + when(a).minute < 19 * 60 and a["r"]["×2 يومَه"] is not None]
                row.append("—" if not v else f"{v[0]['symbol']} {v[0]['strike']:g} {when(v[0]):%H:%M} " + " / ".join(f"{v[0]['r'][k]:+.0f}%" for k in ("×2 يومَه", "×4 يومَه", "حتى الانتهاء")))
            print(f"  {name} {d[5:]} · السوق عند 11:00 {at(P['SPY'], dt.datetime.fromisoformat(d + 'T16:00:00+00:00'))} · كول: {row[0]} · بوت: {row[1]}")


asyncio.run(main())

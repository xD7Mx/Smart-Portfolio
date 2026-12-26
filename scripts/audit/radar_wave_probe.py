#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها — طريقتُنا في اختيار العقد مع إشارة المنافس (المالك 2026-12-26: «طريقتنا الخاصة لاختيار العقود من ادوات التطبيق اعطيها فرصة مع طريقة المنافس»).

الرادارُ يختار العقدَ كما يختاره (مالُ العقد، وأجلُه، وثمنُه، وحركةُ سهمه)، ثمّ يُسأل شارتُ السهم نفسِه لحظةَ التنبيه: هل موجةُ المنافس مفتوحةٌ في جهته، وهل كُسر حدُّها اليوم، وكم قراءةً من مؤشّرنا توافقها؟
الشراءُ فوق السعر بـ3٪ والبيعُ تحته 3٪، وعمولةُ كلّ أمرٍ على أربعة عقود. لا يكتب شيئاً."""
import asyncio
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

sys.path.insert(0, "/app")
from app.services import uoa as U                                   # noqa: E402

NY, COST, ORDER, LOT, MOST = ZoneInfo("America/New_York"), .03, 2.29, 4, 110
FIELDS = ("open", "high", "low", "close", "volume")


async def chart(c, s):
    z = await c.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?range=1mo&interval=5m")
    if z.status_code != 200:
        return None if z.status_code == 429 else []
    r = (z.json()["chart"]["result"] or [{}])[0]
    q = (r.get("indicators", {}).get("quote") or [{}])[0]
    b = [(datetime.fromtimestamp(t, NY), *x) for t, *x in zip(r.get("timestamp") or [], *(q.get(k, []) for k in FIELDS)) if None not in x[:4]]
    return [(t, o, h, lo, x, v or 0) for t, o, h, lo, x, v in b if 570 <= t.hour * 60 + t.minute < 960]


def group(b, m):
    G = {}
    for t, o, h, lo, x, v in b:
        g = ((t.hour * 60 + t.minute - 570) // m + 1) * m + 570
        k = t.replace(hour=0, minute=0) + timedelta(minutes=min(g, 960))
        G[k] = (o, h, lo, x, v) if k not in G else (G[k][0], max(G[k][1], h), min(G[k][2], lo), x, G[k][4] + v)
    return [(k, *G[k]) for k in sorted(G)]


def delta(o, h, lo, c, v):
    tw, bw, body = h - max(o, c), min(o, c) - lo, abs(c - o)
    r = .5 * (tw + bw + 2 * body) / (tw + bw + body) if tw + bw + body > 0 else .5
    return v * (r or .5) * (1 if c >= o else -1)


def read(b, m):
    """لكلّ شمعةٍ مكتملة: (وقتُها، جهةُ الموجة، آخرُ كسرٍ لكول، آخرُ كسرٍ لبوت، لونُ CVD، هايكن آشي) — الموجةُ والكسرُ كما في ‏rival_day.py."""
    G, out = group(b, m), []
    cum = fo = hc = e1 = e2 = 0.0
    ch = cc = None
    on = {1: None, -1: None}
    hit = {1: None, -1: None}
    was = None
    for i, (k, o, h, lo, c, v) in enumerate(G):
        for s, w in on.items():                                     # كسرُ حدّ شمعة التلاقي قبل إلغائها
            if w:
                lv, st = w
                if (lo <= st) if s > 0 else (h >= st):
                    on[s] = None
                elif (h > lv) if s > 0 else (lo < lv):
                    hit[s], on[s] = k, None
        fo, hc = ((o + c) / 2 if i == 0 else (fo + hc) / 2), (o + h + lo + c) / 4
        top, low = max(h, fo, hc), min(lo, fo, hc)
        mid = (fo + top + low + hc) / 4
        e1, e2 = (mid, mid) if i == 0 else (e1 + 2 / 3 * (mid - e1), e2 + 2 / 43 * (mid - e2))
        up = e1 > e2
        if was is not None and up != was and i >= 42:
            on[1 if up else -1] = (top, low * .995) if up else (low, top * 1.005)
        was, q = up, cum
        cum += delta(o, h, lo, c, v)
        z = (q + cum) / 2
        ch = z if ch is None else (ch + cc) / 2
        cc = z
        out.append((k, 1 if up else -1, hit[1], hit[-1], 1 if z > ch else -1, 1 if hc > fo else -1))
    return out if len(out) > 60 else []


def when(a):
    t = datetime.fromisoformat(str(a["at"]).replace("Z", "+00:00"))
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def play(a, goal, day):
    """عائدُ العقد بعد فرقه وعمولته: يُباع عند ‏goal أضعاف ثمنه، وإلا فبآخر سعرٍ (اليومَ وحدَه أو إلى آخر ما سُجّل)."""
    t0, e = when(a).strftime("%Y-%m-%dT%H:%M"), a["entry"]
    px = [p for t, p in a["ticks"] if t > t0 and (t[:10] == t0[:10] if day else t <= a["expiry"] + "T20:45")]
    if not px:
        return None
    out = next((goal * e for p in px if goal and p >= goal * e), px[-1])
    return 100 * ((out * (1 - COST) - 2 * ORDER / LOT / 100) / (e * (1 + COST)) - 1)


def say(rows):
    o = []
    for nm, goal, day in (("في يومه", None, 1), ("عند +40٪", 1.4, 0), ("عند ×2", 2, 0), ("بلا هدف", None, 0)):
        w = [(a["date"], x) for a in rows if (x := play(a, goal, day)) is not None]
        by = defaultdict(list)
        for d, x in w:
            by[d].append(x)
        late = [x for d, x in w if d > "2026-12-18"]
        o.append(f"{nm} {100 * sum(x > 0 for _, x in w) / len(w):.0f}٪ {sum(x for _, x in w) / len(w):+.0f}٪ (بعد 18: {sum(late) / max(1, len(late)):+.0f}٪ من {len(late)}، أيّامٌ خضراء {sum(sum(v) > 0 for v in by.values())}/{len(by)})" if w else f"{nm} —")
    return " · ".join(o)


async def main():
    import httpx
    al = [a for a in U.history() if a.get("src", "live") == "live" and a.get("entry") and a.get("ticks") and a.get("S") and a["symbol"] not in U.ETFS and not a["symbol"].startswith("^")
          and .3 <= a["entry"] <= 3.5 and (a["dte"] if a.get("dte") is not None else 99) <= 45 and 600 <= (t := when(a).astimezone(NY)).hour * 60 + t.minute <= 930]
    al.sort(key=lambda a: -(a.get("prem") or 0))
    syms = list(dict.fromkeys(a["symbol"] for a in al))[:MOST]
    B = {}
    async with httpx.AsyncClient(timeout=20, headers={"User-Agent": "Mozilla/5.0"}) as c:
        for s in syms:
            b = await chart(c, s)
            if b is None:
                print("توقّف: المصدرُ طلب التمهّل")
                break
            if len(b) > 400:
                B[s] = (b, {m: read(b, m) for m in (15, 30, 60)})
            await asyncio.sleep(1.1)
    rows, had = [], set()
    for a in sorted(al, key=when):
        s = 1 if a["type"] == "call" else -1
        if a["symbol"] not in B or (key := (a["date"], a["symbol"], s)) in had:
            continue
        b, K = B[a["symbol"]]
        t = when(a).astimezone(NY)
        z = {m: next((x for x in reversed(K[m]) if x[0] <= t), None) for m in K}
        old = [x for x in b if x[0].date() < t.date()]
        now = [x for x in b if x[0].date() == t.date() and x[0] + timedelta(minutes=5) <= t]
        if None in z.values() or not old or not now:
            continue
        had.add(key)                                                # سهمٌ وجهةٌ مرّةً في اليوم: أوّلُ تنبيه
        fresh = {m: bool((h := z[m][2 if s > 0 else 3]) and h.date() == t.date()) for m in z}
        five = [s * z[30][4] > 0, s * z[60][4] > 0, s * z[30][5] > 0, s * sum(delta(*x[1:]) for x in now) > 0, s * (now[-1][4] - old[-1][4]) > 0]
        rows.append((a, s, {m: s * z[m][1] > 0 for m in z}, fresh, sum(five), 100 * s * (a["S"] / old[-1][4] - 1)))
    print(f"══ {len(rows)} عقداً على {len(B)} شركةً في {len({r[0]['date'] for r in rows})} أيّام (سهمٌ وجهةٌ مرّةً في اليوم)")
    big = lambda r: (r[0].get("prem") or 0) >= 1e6 and (r[0]["dte"] if r[0].get("dte") is not None else 99) <= 14 and r[5] >= .5                       # noqa: E731
    for lab, base in (("كلُّ تنبيهات الرادار", lambda r: True), ("اختيارُنا: مليونٌ فأكثر وأجلُه أسبوعان وسهمُه في جهته", big)):
        for sd, sn in ((1, "كول"), (-1, "بوت")):
            g = [r for r in rows if r[1] == sd and base(r)]
            print(f"── {lab} · {sn}")
            for nm, ok in (("بلا شرط", lambda r: True), ("موجةُ المنافس مفتوحةٌ على 30", lambda r: r[2][30]), ("عكسها على 30", lambda r: not r[2][30]), ("مفتوحةٌ على 30 و60", lambda r: r[2][30] and r[2][60]),
                           ("كُسر حدُّها اليوم على 15 أو 30", lambda r: r[3][15] or r[3][30]), ("كُسر اليوم على 30", lambda r: r[3][30]), ("أربعٌ فأكثر من قراءاتنا الخمس", lambda r: r[4] >= 4),
                           ("الموجةُ على 30 ومعها أربعٌ من قراءاتنا", lambda r: r[2][30] and r[4] >= 4), ("كُسر اليوم ومعه أربعٌ من قراءاتنا", lambda r: (r[3][15] or r[3][30]) and r[4] >= 4),
                           ("الموجةُ على 30 بلا أربعٍ من قراءاتنا", lambda r: r[2][30] and r[4] < 4)):
                q = [r[0] for r in g if ok(r)]
                print(f"  {nm}: {len(q)}" + (f" · {say(q)}" if len(q) > 4 else ""))


asyncio.run(main())

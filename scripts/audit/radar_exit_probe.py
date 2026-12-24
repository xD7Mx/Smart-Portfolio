#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها — خروجُ المنافس على عقود رادارنا (المالك 2026-12-24، صورُه: باع COIN 100 بـ4.44 وقد اشتراه بـ2.10، وMSTR 80 بـ2.26 وقد اشتراه بنحو 1.00، وقطع TSLA 395
بـ0.60 من 0.70 «قبل يوصل 40، مؤشراته عكست»): يترك الرابحَ حتى يتضاعف، ويقطع الخاسرَ بانعكاس شموع هايكن آشي لا بسعر العقد.

الشراءُ فوق العرض بـ3٪، والبيعُ بأوّل سعرٍ مسجَّلٍ بعد الانعكاس وتحته 3٪، وعمولتان. والانعكاسُ: عددٌ من شموع هايكن آشي المتتالية ضدّ العقد بعد شرائه — على السهم نفسِه أو على QQQ.
لا يكتب شيئاً."""
import asyncio
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

sys.path.insert(0, "/app")
from app.services import uoa as U                                   # noqa: E402
from app.services.market_data import market_service as M           # noqa: E402

NY, RY, COST, ORDER = ZoneInfo("America/New_York"), ZoneInfo("Asia/Riyadh"), .03, 2.29


def when(a):
    t = datetime.fromisoformat(str(a["at"]).replace("Z", "+00:00"))
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def heikin(b, m):
    """[(وقتُ إغلاق الشمعة بالعالميّ، لونُها 1 أو ‎-1)] من شموع الخمس دقائق مجموعةً إلى m دقيقة في الجلسة."""
    G = {}
    for x in b:
        t = datetime.strptime(str(x["date"])[:16], "%Y-%m-%d %H:%M").replace(tzinfo=RY).astimezone(NY)
        k = t.hour * 60 + t.minute - 570
        if not 0 <= k < 390 or None in (x.get("open"), x.get("high"), x.get("low"), x.get("close")):
            continue
        s = t.replace(hour=9, minute=30) + timedelta(minutes=k // m * m)
        g = G.get(s)
        G[s] = [x["open"], x["high"], x["low"], x["close"]] if g is None else [g[0], max(g[1], x["high"]), min(g[2], x["low"]), x["close"]]
    out, ho, pc = [], None, None
    for s in sorted(G):
        c = sum(G[s]) / 4
        ho = (G[s][0] + G[s][3]) / 2 if ho is None else (ho + pc) / 2
        pc = c
        out.append(((s + timedelta(minutes=m)).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M"), 1 if c > ho else -1))
    return out


def turn(ha, t0, sg, n):
    """أوّلُ وقتٍ بعد الشراء اكتملت فيه n شمعةً متتاليةً ضدّ العقد."""
    run = 0
    for t, c in ha:
        if t <= t0:
            continue
        run = run + 1 if c == -sg else 0
        if run >= n:
            yield t


def play(a, tp, turns, cond):
    """cond: «كلّ» يبيع عند أوّل انعكاس · «خاسر» إن كان دون ثمنه · «رابح» إن كان فوقه بالنصف."""
    t0, buy, last = when(a).strftime("%Y-%m-%dT%H:%M"), a["entry"] * (1 + COST), None
    turns, i = list(turns), 0
    for t, px in a["ticks"]:
        if t <= t0 or t > a["expiry"] + "T20:45":
            continue
        last, hit = px, False
        while i < len(turns) and turns[i] <= t:
            hit, i = True, i + 1
        if tp and px >= a["entry"] * tp:
            last = a["entry"] * tp
            break
        if hit and (cond == "كلّ" or (cond == "خاسر" and px < a["entry"]) or (cond == "رابح" and px >= 1.5 * a["entry"])):
            break
    return None if last is None else 100 * ((last * (1 - COST) - 2 * ORDER / 100) / buy - 1)


async def main():
    al = [a for a in U.history() if a.get("src", "live") == "live" and a.get("entry") and a.get("ticks") and a.get("S") and a["symbol"] not in U.ETFS and not a["symbol"].startswith("^")
          and a["entry"] <= 3.5 and (a.get("prem") or 0) >= 1e6 and (a["dte"] if a.get("dte") is not None else 99) <= 14]
    sem, day, five = asyncio.Semaphore(4), {}, {}

    async def bars(s, tf, box):
        async with sem:
            try:
                box[s] = [b for b in await asyncio.wait_for(M.get_bars(s, tf), 25) or [] if b.get("close")]
            except Exception:                                       # noqa: BLE001
                box[s] = []
    syms = sorted({a["symbol"] for a in al})
    await asyncio.gather(*(bars(s, "1d", day) for s in syms), *(bars(s, "5m", five) for s in [*syms, "QQQ"]))
    pool = []
    for a in sorted(al, key=lambda a: (when(a), -a["prem"])):
        p, t = [b["close"] for b in day[a["symbol"]] if U._bdate(b) < a["date"]], when(a).astimezone(NY)
        a["sg"] = 1 if a["type"] == "call" else -1
        if p and five[a["symbol"]] and 615 <= t.hour * 60 + t.minute <= 900:
            a["mv"] = (a["S"] / p[-1] - 1) * 100 * a["sg"]
            pool.append(a)
    rule, seen = [], defaultdict(set)
    for a in pool:
        if a["mv"] >= 2 and len(seen[a["date"]]) < 3 and a["symbol"] not in seen[a["date"]]:
            seen[a["date"]].add(a["symbol"])
            rule.append(a)
    once, had = [], set()
    for a in pool:
        if a["mv"] >= .5 and (k := (a["date"], a["symbol"], a["type"])) not in had:
            had.add(k)
            once.append(a)
    print(f"القاعدةُ {len(rule)} عقداً · كلُّ سهمٍ مرّةً في اليوم وجهته {len(once)} · بلا شموعٍ {sum(not v for v in five.values())}")
    ha = {(s, m): heikin(five[s], m) for s in {a["symbol"] for a in once + rule} | {"QQQ"} for m in (5, 15, 30, 60)}

    def say(group, f):
        w = [(a["date"], r) for a in group if (r := f(a)) is not None]
        by = defaultdict(list)
        for d, r in w:
            by[d].append(r)
        v = [r for _, r in w]
        late = [r for d, r in w if d > "2026-12-18"]
        return f"نجح{100 * sum(r > 0 for r in v) / len(v):.0f} {sum(v) / len(v):+.0f}٪ أخضر{sum(sum(x) > 0 for x in by.values())}/{len(by)} بعد18 {sum(late) / max(1, len(late)):+.0f} أسوأُها {min(v):+.0f}"
    for name, g in (("القاعدة", rule), ("الأوسع", once)):
        print(f"══ {name}")
        print("  ×2 بلا وقف: " + say(g, lambda a: play(a, 2.0, [], "كلّ")) + " || بلا هدف: " + say(g, lambda a: play(a, None, [], "كلّ")))
        for who in ("السهم", "QQQ"):
            for m, n in ((5, 3), (5, 6), (15, 1), (15, 2), (15, 3), (30, 1), (30, 2), (60, 1), (60, 2)):
                tn = lambda a: turn(ha[a["symbol"] if who == "السهم" else "QQQ", m], when(a).strftime("%Y-%m-%dT%H:%M"), a["sg"], n)   # noqa: E731,B023
                print(f"  {who} {n} شموع {m}د: " + " || ".join(f"{lab} {say(g, lambda a: play(a, tp, tn(a), c))}" for lab, tp, c in (("×2 ويقطع الخاسر", 2.0, "خاسر"), ("×2 ويخرج عند كلّ انعكاس", 2.0, "كلّ"), ("بلا هدفٍ ويبيع الرابح", None, "رابح"))))   # noqa: B023

    print("══ هل ترْكُ الرابح حقيقيٌّ أم صنعه عقدٌ واحد؟ (بعد بلوغ العتبة يُباع عند أوّل انعكاس، ولا هدفَ ثابتاً)")

    def run(a, tn, arm, floor):
        """arm: مضاعفٌ يُسلّح الخروج متى بلغه السعرُ مرّةً · floor: مضاعفٌ لا ينزل تحته بعد التسلّح."""
        t0, buy, last, on = when(a).strftime("%Y-%m-%dT%H:%M"), a["entry"] * (1 + COST), None, False
        turns, i = list(tn), 0
        for t, px in a["ticks"]:
            if t <= t0 or t > a["expiry"] + "T20:45":
                continue
            last, hit, was = px, False, on
            while i < len(turns) and turns[i] <= t:
                hit, i = True, i + 1
            on = on or px >= a["entry"] * arm
            if was and (hit or (floor and px <= a["entry"] * floor)):
                break
        return None if last is None else 100 * ((last * (1 - COST) - 2 * ORDER / 100) / buy - 1)

    def line(group, f):
        w = [(a["date"], r, play(a, 2.0, [], "كلّ")) for a in group if (r := f(a)) is not None]
        v, by = sorted(r for _, r, _ in w), defaultdict(float)
        for d, r, _ in w:
            by[d] += r
        n, best = len(v), max(by, key=by.get)
        rest = [r for d, r, _ in w if d != best]
        df = [r - b for _, r, b in w]
        m = sum(df) / n
        sd = (sum((x - m) ** 2 for x in df) / max(1, n - 1)) ** .5
        late = [r for d, r, _ in w if d > "2026-12-18"]
        return (f"نجح{100 * sum(r > 0 for r in v) / n:.0f} {sum(v) / n:+.0f}٪ وسيطُه {v[n // 2]:+.0f} · بلا أعلى عقد {sum(v[:-1]) / (n - 1):+.0f} وبلا أعلى اثنين {sum(v[:-2]) / (n - 2):+.0f} وبلا أحسن يوم {sum(rest) / max(1, len(rest)):+.0f}"
                f" · أخضر{sum(x > 0 for x in by.values())}/{len(by)} · بعد18 {sum(late) / max(1, len(late)):+.0f} · الفرقُ عن ×2 {m:+.0f} (t {m / sd * n ** .5 if sd else 0:.1f}، تحسّن {sum(x > .5 for x in df)} وساء {sum(x < -.5 for x in df)}) · أعلاها {v[-1]:+.0f}")
    for name, g in (("القاعدة", rule), ("الأوسع", once)):
        print(f"  {name} · ×2: " + line(g, lambda a: play(a, 2.0, [], "كلّ")))
        for tp in (1.5, 3.0, 4.0):
            print(f"  {name} · هدف ×{tp:g}: " + line(g, lambda a: play(a, tp, [], "كلّ")))   # noqa: B023
        for m, n in ((5, 6), (15, 1), (15, 2), (30, 1)):
            for arm, floor in ((1.5, None), (1.5, 1.25), (2.0, None), (2.0, 1.6)):
                print(f"  {name} · {n}×{m}د بعد ×{arm:g}{f' وأرضيّة ×{floor:g}' if floor else ''}: " + line(g, lambda a: run(a, turn(ha[a["symbol"], m], when(a).strftime("%Y-%m-%dT%H:%M"), a["sg"], n), arm, floor)))   # noqa: B023
    print("══ عقودُ القاعدة واحداً واحداً (×2 ← ثمّ 15د بعد ×2)")
    for a in rule:
        t0 = when(a).strftime("%Y-%m-%dT%H:%M")
        x = [(t, p) for t, p in a["ticks"] if t0 < t <= a["expiry"] + "T20:45"]
        if x:
            print(f"  {a['date'][5:]} {a['symbol']} {a['type']} {a['strike']:g} لأجل {a['expiry'][5:]} بـ{a['entry']:.2f} · قراءاتُه {len(x)} · أعلاه ×{max(p for _, p in x) / a['entry']:.1f} · آخرُه ×{x[-1][1] / a['entry']:.2f} ({x[-1][0][5:16]}) · ×2 {play(a, 2.0, [], 'كلّ'):+.0f} ← {run(a, turn(ha[a['symbol'], 15], t0, a['sg'], 1), 2.0, None):+.0f}")


asyncio.run(main())

#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها (المالك 2026-12-24 عن COIN 100: «المشكلة في الشروط لا تقيد الرادار حتى نبدا نربح»): أيُّ شرطٍ من شروط الصيد يُفتح؟

على تنبيهات الشركات الحيّة بأسعارها المسجَّلة بعدها، شراءٌ فوق العرض بـ3٪ وبيعٌ تحته بـ3٪، وبعد عمولتَي الحساب الأساسيّ:
  ١ الصيغةُ الحاليّة، ثمّ فتحُ كلّ شرطٍ وحدَه، ثمّ فتحُها معاً — بأربعة مخارج، يوماً يوماً
  ٢ كم عقداً في اليوم: الأوّلُ وحدَه أم الثلاثةُ الأولى أم كلُّها
لا يكتب شيئاً."""
import asyncio
import sys
from collections import defaultdict
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

sys.path.insert(0, "/app")
from app.services import uoa as U                                   # noqa: E402
from app.services.market_data import market_service as M           # noqa: E402

NY, COST, ORDER = ZoneInfo("America/New_York"), .03, 2.29
EXITS = (("×1.5 ووقف", 1.5, .5, False), ("×2 ووقف", 2.0, .5, False), ("×2 بلا وقف", 2.0, None, False), ("إغلاقُ يومه", None, None, True), ("حتى آخر سعر", None, None, False))


def when(a):
    t = datetime.fromisoformat(str(a["at"]).replace("Z", "+00:00"))
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def play(a, tp, sl, day):
    buy, last, t0 = a["entry"] * (1 + COST), None, when(a).strftime("%Y-%m-%dT%H:%M")
    for t, px in a["ticks"]:
        if t <= t0 or t > a["expiry"] + "T20:45" or (day and t[:10] != t0[:10]):
            continue
        last = px
        if sl and px <= a["entry"] * sl:
            break
        if tp and px >= a["entry"] * tp:
            last = a["entry"] * tp
            break
    return None if last is None else 100 * ((last * (1 - COST) - 2 * ORDER / 100) / buy - 1)


async def main():
    al = [a for a in U.history() if a.get("src", "live") == "live" and a.get("entry") and a.get("ticks") and a.get("S") and a["symbol"] not in U.ETFS and not a["symbol"].startswith("^")]
    sem, prev = asyncio.Semaphore(4), {}

    async def daily(s):
        async with sem:
            try:
                prev[s] = sorted((U._bdate(b), b["close"]) for b in await asyncio.wait_for(M.get_bars(s, "1d"), 25) or [] if b.get("close"))
            except Exception:                                       # noqa: BLE001
                prev[s] = []
    await asyncio.gather(*(daily(s) for s in sorted({a["symbol"] for a in al})))
    for a in al:
        t, p = when(a).astimezone(NY), [c for d, c in prev[a["symbol"]] if d < a["date"]]
        a["ny"], a["d"] = t.hour * 60 + t.minute, a["dte"] if a.get("dte") is not None else 99
        a["mv"] = (a["S"] / p[-1] - 1) * 100 * (1 if a["type"] == "call" else -1) if p else None
        a["r"] = [play(a, *e[1:]) for e in EXITS]
    al = [a for a in al if a["mv"] is not None and a["r"][0] is not None and 575 <= a["ny"] <= 930]
    days = sorted({a["date"] for a in al})
    print("تنبيهات", len(al), "· الأيّام", *(d[5:] for d in days), "· بلا إغلاقٍ سابق", sum(not v for v in prev.values()))
    base = {"prem": 2e6, "mv": .5, "d": 7, "ask": 2.0, "a": 615, "b": 900}
    forms = {"الحاليّة": {}, "السعرُ إلى 3.5$": {"ask": 3.5}, "السعرُ إلى 10$": {"ask": 10}, "الأجلُ إلى 14": {"d": 14}, "الأجلُ إلى 45": {"d": 45}, "المالُ من 500 ألف": {"prem": 5e5}, "المالُ من 100 ألف": {"prem": 1e5},
             "بلا شرط الحركة": {"mv": -99}, "الحركةُ 2٪": {"mv": 2}, "الوقتُ كلُّه": {"a": 575, "b": 930}, "سعر3.5 وأجل14": {"ask": 3.5, "d": 14}, "سعر3.5 وأجل45 ومال500": {"ask": 3.5, "d": 45, "prem": 5e5},
             "سعر3.5 وأجل14 وحركة2": {"ask": 3.5, "d": 14, "mv": 2}, "مفتوحٌ كلُّه إلى 3.5$": {"ask": 3.5, "d": 60, "prem": 0, "mv": -99, "a": 575, "b": 930}}
    for side in (None, "call", "put"):
        print(f"\n══ {'الجهتان' if side is None else 'الكول' if side == 'call' else 'البوت'}")
        for n, f in forms.items():
            q = {**base, **f}
            v = sorted((a for a in al if (side is None or a["type"] == side) and a["prem"] >= q["prem"] and a["mv"] >= q["mv"] and a["d"] <= q["d"] and a["entry"] <= q["ask"] and q["a"] <= a["ny"] <= q["b"]), key=lambda a: (when(a), -a["prem"]))
            by = defaultdict(list)
            for a in v:
                if a["symbol"] not in {x["symbol"] for x in by[a["date"]]}:       # السهمُ مرّةً في اليوم
                    by[a["date"]].append(a)
            for k in (1, 3, 99):
                if side and k != 3:
                    continue
                out = []
                for i, e in enumerate(EXITS):
                    x = [[a["r"][i] for a in z[:k] if a["r"][i] is not None] for z in by.values()]
                    x = [z for z in x if z]
                    w, m = [r for z in x for r in z], [sum(z) / len(z) for z in x]
                    if m:
                        out.append(f"{e[0]} {sum(m) / len(m):+.0f}٪ نجح{100 * sum(r > 0 for r in w) / len(w):.0f} أخضر{sum(r > 0 for r in m)}/{len(m)}")
                print(f"  {n} · {'الأوّل' if k == 1 else 'أوّلُ ثلاثة' if k == 3 else f'كلُّها ({sum(map(len, by.values()))})'}: " + " | ".join(out))
    def rule(ask=3.5, d=14, prem=2e6, mv=2.0, k=3, side=None):
        by = defaultdict(list)
        for a in sorted((a for a in al if a["entry"] <= ask and a["d"] <= d and a["prem"] >= prem and a["mv"] >= mv and 615 <= a["ny"] <= 900 and side in (None, a["type"])), key=lambda a: (when(a), -a["prem"])):
            if len(by[a["date"]]) < k and a["symbol"] not in {x["symbol"] for x in by[a["date"]]}:
                by[a["date"]].append(a)
        return by

    def say(by, tp, sl=None):
        z = {d: [r for a in v if (r := play(a, tp, sl, False)) is not None] for d, v in by.items()}
        z = {d: v for d, v in z.items() if v}
        w = [r for v in z.values() for r in v]
        h = [[r for d, v in z.items() if (d <= "2026-12-18") == f for r in v] for f in (True, False)]
        return "لا شيء" if not w else (f"{len(w)}ع نجح{100 * sum(r > 0 for r in w) / len(w):.0f} {sum(w) / len(w):+.0f}٪ أخضر{sum(sum(v) > 0 for v in z.values())}/{len(z)}"
                                       f" · حتى 18 {sum(h[0]) / max(1, len(h[0])):+.0f} وبعده {sum(h[1]) / max(1, len(h[1])):+.0f}")
    print("\n══ ٣ · ما حول القاعدة: سعرٌ إلى 3.5$ وأجلٌ إلى 14 ومليونان وحركةُ 2٪ وثلاثةٌ في اليوم — ×2 بلا وقف")
    for n, vs in (("ask", (2, 2.5, 3, 3.5, 4, 5)), ("d", (4, 7, 10, 14, 21, 45)), ("prem", (1e6, 1.5e6, 2e6, 3e6, 5e6)), ("mv", (0, .5, 1, 1.5, 2, 3, 4)), ("k", (1, 2, 3, 5, 99))):
        for v in vs:
            print(f"  {n}={v:g}: {say(rule(**{n: v}), 2.0)} || كول: {say(rule(**{n: v}, side='call'), 2.0)}")
    for tp, sl in ((1.3, None), (1.5, None), (2.0, None), (3.0, None), (5.0, None), (None, None), (2.0, .3), (2.0, .5)):
        print(f"  هدف {tp} وقف {sl}: {say(rule(), tp, sl)} || كول: {say(rule(side='call'), tp, sl)}")
    print("══ ٤ · عقودُها واحداً واحداً")
    for d, v in sorted(rule().items()):
        for a in v:
            px = [x for t, x in a["ticks"] if t > when(a).strftime("%Y-%m-%dT%H:%M")]
            r = play(a, 2.0, None, False)
            print(f"  {d[5:]} {when(a).astimezone(NY):%H:%M} {a['symbol']:5} {a['type']:4} {a['strike']:g} ينتهي {a['expiry'][5:]} بـ{a['entry']:.2f} · السهم {a['mv']:+.1f}٪ · أدناه {min(px) / a['entry']:.2f} أعلاه {max(px) / a['entry']:.2f} آخرُه {px[-1] / a['entry']:.2f} ({a['ticks'][-1][0][5:16]}) · {r:+.0f}٪")
    print("══ ٥ · تنبيهاتُ COIN: كولُ 100 و101 لأجل 31 ديسمبر")
    for a in sorted(al, key=when):
        if a["symbol"] == "COIN" and a["type"] == "call" and a["strike"] in (100, 101) and a["expiry"] == "2026-12-31":
            print(f"  {when(a).astimezone(NY):%m-%d %H:%M} كول {a['strike']:g} بـ{a['entry']} · مالٌ {a['prem'] / 1e6:.2f} مليون · السهم {a['mv']:+.1f}٪ · أجلٌ {a['d']} · أعلاه {max(x for _, x in a['ticks']) / a['entry']:.2f} آخرُه {a['ticks'][-1][1] / a['entry']:.2f}")

    print("══ ٦ · خفضُ حدّ المال مع حركة السهم — ×2 بلا وقف")
    for pm in (2.5e5, 5e5, 7.5e5, 1e6, 2e6):
        for mv in (2, 3, 4):
            print(f"  مالٌ {pm / 1e6:g} مليون وحركةُ {mv}٪: " + " || ".join(f"{k} في اليوم: {say(rule(prem=pm, mv=mv, k=k), 2.0)}" for k in (3, 5, 99)))

    def exit_at(a, tp):
        """(وقتُ البيع، ثمنُه): الهدفُ أو آخرُ سعرٍ مسجَّل — وما لم يخرج بعدُ يُقوَّم به."""
        last = (None, None)
        for t, px in a["ticks"]:
            if when(a).strftime("%Y-%m-%dT%H:%M") < t <= a["expiry"] + "T20:45":
                last = (t, px)
                if px >= a["entry"] * tp:
                    return t, a["entry"] * tp
        return last
    print("══ ٧ · حسابٌ من 250$: يشتري ما يكفيه مالُه بترتيب التنبيه، وحصّةُ كلّ عقدٍ من المال الحاضر")
    for pm, tp, share, ask in ((1e6, 2.0, 1.0, 3.5), (1e6, 2.0, .5, 3.5), (2e6, 2.0, 1.0, 3.5), (2e6, 2.0, .5, 3.5), (1e6, 1.5, 1.0, 3.5), (1e6, 3.0, 1.0, 3.5), (1e6, 2.0, 1.0, 2.4), (1e6, 2.0, .34, 3.5)):
        cash, held, log = 250.0, [], []
        for a in [a for _, v in sorted(rule(prem=pm, ask=ask).items()) for a in v]:
            now = when(a).strftime("%Y-%m-%dT%H:%M")
            for h in [h for h in held if h[0] <= now]:
                held.remove(h)
                cash += h[1]
            one = a["entry"] * (1 + COST) * 100
            t, px = exit_at(a, tp)
            eq = cash + sum(h[2] for h in held)
            n = int((min(cash, max(eq * share, one if one + ORDER <= cash else 0)) - ORDER) // one)
            if n < 1 or t is None:
                log.append(f"{a['symbol']}×0")
                continue
            cash -= n * one + ORDER
            got = max(0.0, n * px * (1 - COST) * 100 - ORDER) if px * 100 * n > ORDER else 0.0
            held.append((t, got, n * one))
            log.append(f"{a['symbol']}×{n}={got - n * one - ORDER:+.0f}")
        print(f"  مالٌ {pm / 1e6:g}م هدف ×{tp:g} حصّة {share:.0%} سعرٌ إلى {ask}: 250 ← {cash + sum(h[1] for h in held):.0f}$ · " + " ".join(log))

    print("══ ٨ · طلبٌ تحت السعر كالمنافس (سعرُ العقد 0.80$ وطلبُه 0.70$ ووقفُه 0.40$): يُنفَّذ متى نزل إليه في يومه")
    pool = [a for _, v in sorted(rule(prem=1e6).items()) for a in v]
    for name, group in (("عقودُ القاعدة", pool), ("كلُّ ما فوق مليونٍ إلى 3.5$", [a for a in al if a["prem"] >= 1e6 and a["entry"] <= 3.5 and a["d"] <= 14 and 615 <= a["ny"] <= 900]), ("ليومه نفسِه، من 100 ألف", [a for a in al if a["d"] == 0 and a["entry"] <= 3.5 and a["prem"] >= 1e5 and 615 <= a["ny"] <= 900])):
        for f in (1.03, .95, .9, .875, .8, .7, .6):
            for tp, sl in ((2.0, None), (2.0, .57), (1.5, None)):
                res = []
                for a in group:
                    t0, lim = when(a).strftime("%Y-%m-%dT%H:%M"), a["entry"] * f
                    x = [(t, p) for t, p in a["ticks"] if t0 < t <= a["expiry"] + "T20:45"]
                    i = 0 if f > 1 else next((i for i, (t, p) in enumerate(x) if t[:10] == t0[:10] and p <= lim), None)
                    x = x if f > 1 else [] if i is None else x[i + 1:] or x[i:]
                    if not x:
                        continue
                    last = x[-1][1]
                    for _, p in x:
                        if (sl and p <= lim * sl) or p >= lim * tp:
                            last = min(p, lim * tp)
                            break
                    res.append(100 * ((last * (1 - COST) - 2 * ORDER / 100) / lim - 1))
                if res:
                    print(f"  {name} · طلبٌ ×{f:g} هدف ×{tp:g}{' ووقف' if sl else ''}: نُفّذ {len(res)} من {len(group)} · نجح {100 * sum(r > 0 for r in res) / len(res):.0f}٪ · {sum(res) / len(res):+.0f}٪ للمنفَّذ")


asyncio.run(main())

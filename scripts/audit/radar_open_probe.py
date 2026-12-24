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
    q = [a for a in al if a["entry"] <= 3.5 and a["d"] <= 14 and a["prem"] >= 5e5 and a["mv"] >= .5]
    print("\n══ يوماً يوماً: سعرٌ إلى 3.5$ وأجلٌ إلى 14 ومالٌ من 500 ألف — كلُّ سهمٍ مرّة، ×2 بلا وقف")
    for d in days:
        seen = {}
        for a in sorted((a for a in q if a["date"] == d), key=when):
            seen.setdefault(a["symbol"], a)
        r = [a["r"][2] for a in seen.values()]
        print(f"  {d}: {len(r)} · متوسّطٌ {sum(r) / len(r):+.0f}٪ · رابحٌ {sum(x > 0 for x in r)} · كول {sum(a['type'] == 'call' for a in seen.values())}" if r else f"  {d}: لا شيء")


asyncio.run(main())

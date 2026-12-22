#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها (المالك 2026-12-22: «اليوم كان فيه هبوطٌ قويّ وتوقّعت مسارَ التدفّق يعمل»): كلُّ تنبيهٍ حيٍّ رصده الراصد، بعيّناته
السعريّة كلَّ ربع ساعة، يُعاد بقاعدةٍ تقرأ اتّجاهَ اليوم نفسِه لا متوسّطات الأسابيع:
  الاتّجاه: ‏SPY وQQQ عند لحظة التنبيه مقابل إغلاق أمس (±0.3٪) · أو حركةُ السهم نفسِه · أو كلاهما — ومعها العكسُ للمقارنة
  الأجل: يومٌ فأقلّ · الكلفة: ≤ 200$ · الترتيب: أعلى قيمة · الخروج: ×1.5 و×2 و×3 و×4 أو آخرُ عيّنةٍ قبل 15:45 من يوم الانتهاء
والكلفةُ 3٪ لكلّ جهة. ويُطبع كلُّ يومٍ وحدَه. لا يكتب شيئاً."""
import asyncio
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone

sys.path.insert(0, "/app")
from app.services import uoa as U                                   # noqa: E402
from app.services.market_data import market_service as M           # noqa: E402

RY = timezone(timedelta(hours=3))
NYH = 5                                                             # ديسمبر: نيويورك = العالميّ − 5
COST = 0.03
EXITS = (("×1.5", 1.5), ("×2", 2.0), ("×3", 3.0), ("×4", 4.0), ("الانتهاء", 99.0))


def when(a):
    t = datetime.fromisoformat(str(a["at"]).replace("Z", "+00:00"))
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def play(a, tp):
    """عائدُ الصفقة بعيّناتها بعد التنبيه: بلوغُ الهدف، وإلا آخرُ عيّنةٍ قبل 15:45 يومَ الانتهاء (أو آخرُ ما رُصد إن لم ينتهِ)."""
    buy, last = a["entry"] * (1 + COST), None
    end = a["expiry"] + "T20:45"
    for t, px in a.get("ticks") or []:
        if t <= when(a).strftime("%Y-%m-%dT%H:%M") or t > end:
            continue
        if px >= a["entry"] * tp:
            return (a["entry"] * tp * (1 - COST) / buy - 1) * 100
        last = px
    return None if last is None else (last * (1 - COST) / buy - 1) * 100


async def main():
    al = [a for a in U.history() if a.get("src", "live") == "live" and a.get("entry") and a.get("ticks") and a.get("S")]
    days = sorted({a["date"] for a in al})
    print("التنبيهاتُ الحيّة بعيّناتها:", len(al), "· الأيّام", len(days), days[:1], days[-1:])
    five, prev = {}, {}
    for s in ("SPY", "QQQ"):
        five[s] = [(b["date"], b["close"]) for b in await M.get_bars(s, "5m") or [] if b.get("close")]
    syms = sorted({a["symbol"] for a in al})
    sem = asyncio.Semaphore(4)

    async def daily(s):
        async with sem:
            try:
                prev[s] = sorted((U._bdate(b), b["close"]) for b in await asyncio.wait_for(M.get_bars(s, "1d"), 25) or [] if b.get("close"))
            except Exception:                                       # noqa: BLE001
                prev[s] = []
    await asyncio.gather(*(daily(s) for s in syms))

    def pc(s, d):
        v = [c for x, c in prev.get(s) or [] if x < d]
        return v[-1] if v else None

    def idx(s, t):
        k = t.astimezone(RY).strftime("%Y-%m-%d %H:%M")
        v = [c for x, c in five[s] if x <= k and x[:10] == k[:10]]
        return v[-1] if v else None
    for a in al:
        t = when(a)
        ch = []
        for s in ("SPY", "QQQ"):
            p, q = pc(s, a["date"]), idx(s, t)
            ch.append((q / p - 1) * 100 if p and q else None)
        a["m"] = None if None in ch else sum(ch) / 2
        p = pc(a["symbol"], a["date"])
        a["own"] = (a["S"] / p - 1) * 100 if p else None
        a["ny"] = (t.hour - NYH) * 60 + t.minute
        a["sg"] = 1 if a["type"] == "call" else -1
        a["d"] = a.get("dte") if a.get("dte") is not None else 9
    for d in days:
        v = [a for a in al if a["date"] == d]
        ms = [a["m"] for a in v if a["m"] is not None]
        print(f"  {d}: {len(v)} · بيعٌ {sum(a['sg'] < 0 for a in v)} · متوسّطُ حركة المؤشّرين عند التنبيه {sum(ms) / len(ms) if ms else 0:+.2f}%")
    DIR = {"مع اليوم": lambda a: a["m"] is not None and a["m"] * a["sg"] >= .3, "عكسُ اليوم": lambda a: a["m"] is not None and a["m"] * a["sg"] <= -.3,
           "مع السهم": lambda a: a["own"] is not None and a["own"] * a["sg"] >= .5, "عكسُ السهم": lambda a: a["own"] is not None and a["own"] * a["sg"] <= -.5,
           "معهما": lambda a: a["m"] is not None and a["own"] is not None and a["m"] * a["sg"] >= .3 and a["own"] * a["sg"] >= .5}
    mean = lambda v: sum(v) / len(v) if v else 0.0                  # noqa: E731
    print("\n══ كلُّ التنبيهات (الأجلُ ≤ يوم) — متوسّطُ العائد بالأيّام")
    for n, f in DIR.items():
        for side, sg in (("بيع", -1), ("شراء", 1)):
            v = [a for a in al if a["d"] <= 1 and a["sg"] == sg and f(a)]
            out = []
            for en, tp in EXITS:
                by = defaultdict(list)
                for a in v:
                    r = play(a, tp)
                    if r is not None:
                        by[a["date"]].append(r)
                x = [mean(q) for q in by.values()]
                w = [r for q in by.values() for r in q]
                out.append(f"{en} {mean(x):+.0f}% (فوز {100 * sum(r > 0 for r in w) / max(1, len(w)):.0f}%)")
            print(f"  {n:10} {side:4} n={len(v):5} · " + " · ".join(out))
    print("\n══ ما يشتريه حسابٌ صغير: بعد 10:15 · كلفةٌ ≤ 200$ · الأعلى قيمةً — مجموعُ كلّ يومٍ بالدولار")
    for n, cap, k in [(n, cap, k) for n in ("مع اليوم", "معهما", "عكسُ اليوم") for cap in (.5, 2.0) for k in (1, 3)]:
        if True:
            for en, tp in (EXITS[0], EXITS[1], EXITS[2], EXITS[3]):
                res = {}
                for d in days:
                    v = sorted((a for a in al if a["date"] == d and a["d"] <= 1 and DIR[n](a) and 615 <= a["ny"] <= 900 and .1 <= a["entry"] <= cap and a["symbol"] != "^SPX"),
                               key=lambda a: -(a.get("prem") or 0))
                    pick, seen = [], set()
                    for a in v:
                        if a["symbol"] in seen or (r := play(a, tp)) is None:
                            continue
                        seen.add(a["symbol"])
                        pick.append(r * a["entry"])                 # ‏% × السعر = دولاراتٌ للعقد الواحد
                        if len(pick) >= k:
                            break
                    if pick:
                        res[d] = sum(pick)
                g = sum(x > 0 for x in res.values())
                print(f"  {n:9} ≤{cap * 100:.0f}$ {k} في اليوم {en:4}: المجموع {sum(res.values()):+7.0f}$ · أيّامٌ خضراء {g}/{len(res)} · " + " ".join(f"{d[5:]}:{x:+.0f}" for d, x in res.items()))


asyncio.run(main())

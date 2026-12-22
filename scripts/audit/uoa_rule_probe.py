#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها — قاعدةُ عقود الشركات من تنبيهات الراصد (بعد ‏uoa_pick_probe): العقدُ عند السعر أو داخلَه، ومالٌ كبير، ومع السهم والسوق.
  ١ الحيّة: كلُّ المرشّحين لا أوّلُهم وحده (فالأوّلُ عيّنةٌ منهم) — كلُّ يومٍ بوزنٍ واحد، والجهتان مفصولتان
  ٢ الماضية (الدخولُ بإغلاق اليوم): الشروطُ نفسُها على أيّامٍ أكثر — هي الامتحان
  ٣ المفتوحُ الآن: ما يستوفي القاعدةَ من تنبيهات اليوم بسعره الجاري
الشراءُ بسعر البيع المعروض كما سُجّل، والبيعُ دون آخر سعرٍ مرصودٍ بـ2٪. لا يكتب شيئاً."""
import asyncio
import itertools
import math
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone

sys.path.insert(0, "/app")
from app.services import uoa as U                                   # noqa: E402
from app.services.market_data import market_service as M           # noqa: E402

RY = timezone(timedelta(hours=3))
OUT = 0.02


def when(a):
    t = datetime.fromisoformat(str(a["at"]).replace("Z", "+00:00"))
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def play(a, tp, sl=None, days=99):
    e, last = a["entry"], None
    t0, end = when(a).strftime("%Y-%m-%dT%H:%M"), a["expiry"] + "T20:45"
    seen = []
    for t, px in a.get("ticks") or []:
        if t <= t0 or t > end:
            continue
        if t[:10] not in seen:
            seen.append(t[:10])
            if len(seen) > days:
                break
        if sl is not None and px <= e * sl:
            return (px * (1 - OUT) / e - 1) * 100
        if px >= e * tp:
            return (tp * (1 - OUT) - 1) * 100
        last = px
    return None if last is None else (last * (1 - OUT) / e - 1) * 100


def mean(v):
    return sum(v) / len(v) if v else 0.0


def ts(v):
    if len(v) < 3:
        return 0.0
    m = mean(v)
    s = math.sqrt(sum((x - m) ** 2 for x in v) / (len(v) - 1))
    return m / s * math.sqrt(len(v)) if s else 0.0


def line(v, ex):
    by = defaultdict(list)
    for a in v:
        if a["r"].get(ex) is not None:
            by[a["date"]].append(a["r"][ex])
    x = [mean(q) for q in by.values()]
    w = [z for q in by.values() for z in q]
    return f"{mean(x):+.0f}% t{ts(x):+.1f} فوز{100 * sum(z > 0 for z in w) / max(1, len(w)):.0f} ({sum(z > 0 for z in x)}/{len(x)})", x


async def main():
    H = U.history()
    ok = lambda a: a.get("entry") and a["symbol"] not in U.ETFS and not a["symbol"].startswith("^")   # noqa: E731
    al = [a for a in H if a.get("src", "live") == "live" and ok(a) and a.get("ticks") and a.get("S")]
    hi = [a for a in H if a.get("src") == "hist" and ok(a) and a.get("path")]
    five, prev = {}, {}
    for s in ("SPY", "QQQ"):
        five[s] = [(b["date"], b["close"]) for b in await M.get_bars(s, "5m") or [] if b.get("close")]
    sem = asyncio.Semaphore(4)

    async def daily(s):
        async with sem:
            try:
                prev[s] = sorted((U._bdate(b), b["close"]) for b in await asyncio.wait_for(M.get_bars(s, "1d"), 25) or [] if b.get("close"))
            except Exception:                                       # noqa: BLE001
                prev[s] = []
    await asyncio.gather(*(daily(s) for s in sorted({a["symbol"] for a in al + hi} | {"SPY", "QQQ"})))

    def pc(s, d):
        v = [c for x, c in prev.get(s) or [] if x < d]
        return v[-1] if v else None

    def on(s, d):
        v = [c for x, c in prev.get(s) or [] if x == d]
        return v[-1] if v else None

    def idx(s, t):
        k = t.astimezone(RY).strftime("%Y-%m-%d %H:%M")
        v = [c for x, c in five[s] if x <= k and x[:10] == k[:10]]
        return v[-1] if v else None
    today = datetime.now(timezone.utc).date().isoformat()
    cnt = defaultdict(int)
    EX = ((1.3, None), (1.5, None), (1.5, .5), (2.0, None), (3.0, None), (99.0, None))
    for a in sorted(al, key=when):
        t = when(a)
        ch = [(q / p - 1) * 100 if (p := pc(s, a["date"])) and (q := idx(s, t)) else None for s in ("SPY", "QQQ")]
        a["m"], p = None if None in ch else sum(ch) / 2, pc(a["symbol"], a["date"])
        a["own"], a["sg"] = (a["S"] / p - 1) * 100 if p else None, 1 if a["type"] == "call" else -1
        a["ny"], a["d"], a["otm"] = (t.hour - 5) * 60 + t.minute, a["dte"] if a.get("dte") is not None else 9, (a["strike"] / a["S"] - 1) * 100 * a["sg"]
        k = (a["date"], a["symbol"], a["type"])
        a["rep"], cnt[k] = cnt[k], cnt[k] + 1
        a["r"] = {ex: play(a, *ex) for ex in EX}
    for a in hi:
        p, q = pc(a["symbol"], a["date"]), on(a["symbol"], a["date"])
        ms = [(on(s, a["date"]) / pc(s, a["date"]) - 1) * 100 for s in ("SPY", "QQQ") if on(s, a["date"]) and pc(s, a["date"])]
        a["sg"], a["own"], a["m"] = 1 if a["type"] == "call" else -1, (q / p - 1) * 100 if p and q else None, mean(ms) if ms else None
        a["otm"], a["d"] = (a["strike"] / q - 1) * 100 * a["sg"] if q and a.get("strike") else None, a.get("dte") or 0
        a["r"] = {}
        for tp, sl in EX:
            z = U.sim(a["entry"], a["path"], tp - 1 if tp < 90 else None, None if sl is None else sl - 1, a["expiry"] < today, 0.0)[0]
            a["r"][(tp, sl)] = None if z is None else ((1 + z / 100) * (1 - OUT) - 1) * 100
    W = {"مع السهم والسوق": lambda a: a["m"] is not None and a["own"] is not None and a["m"] * a["sg"] >= .3 and a["own"] * a["sg"] >= .5,
         "مع السهم": lambda a: a["own"] is not None and a["own"] * a["sg"] >= .5, "الكلّ": lambda a: True}
    Z = {"داخلَ السعر >2%": (-99, -2), "عندَ السعر ±": (-2, .5), "خارجَه ≤2.5%": (.5, 2.5), "أبعد": (2.5, 99)}
    for lab, pool in (("١ الحيّة", al), ("٢ الماضية", hi)):
        print(f"\n══ {lab}: {len(pool)} · أيّام {len({a['date'] for a in pool})}")
        for (wn, f), (zn, (lo, up)), pm, side in itertools.product(W.items(), Z.items(), (0, 1e6), (0, 1, -1)):
            v = [a for a in pool if f(a) and a["otm"] is not None and lo <= a["otm"] < up and a["prem"] >= pm and (not side or a["sg"] == side)]
            if len(v) < 20 or (side and wn == "الكلّ"):
                continue
            print(f"  {wn:15} {zn:14} {'≥مليون' if pm else 'كلُّ مال':8} {'الجهتان' if not side else 'شراء' if side > 0 else 'بيع':7} n={len(v):4} · " + " · ".join(f"×{ex[0]:g}{'و' if ex[1] else ''} {line(v, ex)[0]}" for ex in EX))
    print("\n══ ٣ · المفتوحُ من تنبيهات اليوم: مع السهم والسوق، مالٌ ≥ مليون، من داخل السعر إلى خارجه 0.5٪")
    v = [a for a in al if a["date"] == today and W["مع السهم والسوق"](a) and a["otm"] < .5 and a["prem"] >= 1e6]
    for a in sorted(v, key=when)[-40:]:
        tk = [p for p in a["ticks"] if p[0] > when(a).strftime("%Y-%m-%dT%H:%M")]
        print(f"  {when(a).strftime('%H:%M')} {a['symbol']} {a['type']} {a['strike']:g} أجل {a['expiry']} · دخولٌ {a['entry']} · الآن {tk[-1][1] if tk else '—'} ({tk[-1][0][11:] if tk else ''}) · القمّة {max((p[1] for p in tk), default=0)} · مالٌ {a['prem'] / 1e6:.1f}م · السهم {a['own']:+.1f}% · السوق {a['m']:+.1f}% · تكرار {a['rep']}")


asyncio.run(main())

#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها (المالك 2026-12-22: «لماذا أنت دائماً تذكر الصناديق، وبقيّة عقود الشركات!»): أيُّ تنبيهات عقود الشركات يربح؟
  ١ على التنبيهات الحيّة بعيّناتها: كلُّ صفةٍ معروفةٍ لحظةَ التنبيه (المالُ · الأجلُ · السعرُ · البعدُ · الساعةُ · حركةُ السهم · تكرارُ التنبيه) ونتيجتُها كلَّ يومٍ وحدَه
  ٢ ما يستطيع صقر تنفيذَه فعلاً: أوّلُ تنبيهٍ يستوفي الشرط (لا «أعلى تنبيهات اليوم» فذاك لا يُعرف إلا آخرَه) — ومعه الاختيارُ العشوائيّ من المرشّحين أنفسِهم
  ٣ على تنبيهات الماضي (الدخولُ بإغلاق يومها): الصفاتُ نفسُها على أيّامٍ أكثر
  ٤ والصيغةُ المجمَّدة في 2026-12-23 (‏H120) على ما أتى بعدها وحدَه: يوماً يوماً، وبعد عمولة الحساب الأساسيّ
لا يكتب شيئاً."""
import asyncio
import itertools
import math
import random
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone

sys.path.insert(0, "/app")
from app.services import uoa as U                                   # noqa: E402
from app.services.market_data import market_service as M           # noqa: E402

RY = timezone(timedelta(hours=3))
COST, ORDER = 0.03, 2.29                                          # فارقُ التنفيذ لكلّ جهة · وعمولةُ الأمر في الحساب الأساسيّ (قولُ المالك 2026-12-23)


def when(a):
    t = datetime.fromisoformat(str(a["at"]).replace("Z", "+00:00"))
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def play(a, tp, sl=None):
    buy, last = a["entry"] * (1 + COST), None
    t0, end = when(a).strftime("%Y-%m-%dT%H:%M"), a["expiry"] + "T20:45"
    for t, px in a.get("ticks") or []:
        if t <= t0 or t > end:
            continue
        if sl is not None and px <= a["entry"] * sl:
            return (px * (1 - COST) / buy - 1) * 100
        if px >= a["entry"] * tp:
            return (a["entry"] * tp * (1 - COST) / buy - 1) * 100
        last = px
    return None if last is None else (last * (1 - COST) / buy - 1) * 100


def mean(v):
    return sum(v) / len(v) if v else 0.0


def tstat(v):
    if len(v) < 3:
        return 0.0
    m = mean(v)
    s = math.sqrt(sum((x - m) ** 2 for x in v) / (len(v) - 1))
    return m / s * math.sqrt(len(v)) if s else 0.0


async def main():
    H = U.history()
    al = [a for a in H if a.get("src", "live") == "live" and a.get("entry") and a.get("ticks") and a.get("S") and a["symbol"] not in U.ETFS and not a["symbol"].startswith("^")]
    hi = [a for a in H if a.get("src") == "hist" and a.get("entry") and a.get("path") and a["symbol"] not in U.ETFS and not a["symbol"].startswith("^")]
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
    cnt = defaultdict(int)
    for a in sorted(al, key=when):
        t = when(a)
        ch = [(q / p - 1) * 100 if (p := pc(s, a["date"])) and (q := idx(s, t)) else None for s in ("SPY", "QQQ")]
        a["m"], p = None if None in ch else sum(ch) / 2, pc(a["symbol"], a["date"])
        a["own"] = (a["S"] / p - 1) * 100 if p else None
        a["ny"], a["sg"], a["d"] = (t.hour - 5) * 60 + t.minute, 1 if a["type"] == "call" else -1, a["dte"] if a.get("dte") is not None else 9
        a["otm"] = (a["strike"] / a["S"] - 1) * 100 * a["sg"]
        k = (a["date"], a["symbol"], a["type"])
        a["rep"] = cnt[k]
        cnt[k] += 1
        a["with"] = a["m"] is not None and a["own"] is not None and a["m"] * a["sg"] >= .3 and a["own"] * a["sg"] >= .5
        a["ws"] = a["own"] is not None and a["own"] * a["sg"] >= .5
        a["r"] = {(tp, sl): play(a, tp, sl) for tp in (1.3, 1.5, 2.0, 3.0) for sl in (None, .5)}
    days = sorted({a["date"] for a in al})
    print("حيّة", len(al), "· ماضية", len(hi), "على", len({a["date"] for a in hi}), "يوماً")
    B = {"المال (ألف$)": (lambda a: a["prem"] / 1000, (50, 100, 250, 1000, 3000, 1e9)), "الأجل": (lambda a: a["d"], (0, 1, 2, 4, 8, 15)), "سعر العقد": (lambda a: a["entry"], (.05, .3, .8, 1.5, 3, 6, 999)),
         "البعد عن السعر %": (lambda a: a["otm"], (-99, -2, 0, 1, 2.5, 5, 99)), "الساعة": (lambda a: a["ny"] / 60, (9.5, 10.25, 11, 12, 13.5, 16)), "حركة السهم %": (lambda a: abs(a["own"]), (.5, 1, 2, 3.5, 6, 99)),
         "تكرار التنبيه": (lambda a: a["rep"], (0, 1, 3, 8, 99)), "حجم÷اهتمام": (lambda a: a["vol"] / max(a["oi"], 1), (2, 3, 6, 15, 1e9))}
    for lab, pool in (("مع السهم والسوق", [a for a in al if a["with"]]), ("مع السهم", [a for a in al if a["ws"]])):
        print(f"\n══ ١ · {lab}: {len(pool)} تنبيهاً — متوسّطُ الأيّام بوزنٍ واحد (الأيّامُ الخضراء)")
        for n, (f, e) in B.items():
            print(" ", n)
            for lo, up in zip(e, e[1:]):
                v = [a for a in pool if lo <= f(a) < up]
                if len(v) < 15:
                    continue
                out = []
                for ex in ((1.3, None), (1.5, None), (1.5, .5), (2.0, None), (3.0, None)):
                    by = defaultdict(list)
                    for a in v:
                        if a["r"][ex] is not None:
                            by[a["date"]].append(a["r"][ex])
                    x = [mean(q) for q in by.values()]
                    w = [z for q in by.values() for z in q]
                    out.append(f"×{ex[0]}{'و' if ex[1] else ''} {mean(x):+.0f}% فوز{100 * sum(z > 0 for z in w) / max(1, len(w)):.0f} ({sum(z > 0 for z in x)}/{len(x)})")
                print(f"    {lo:g}–{up:g}: {len(v):4} · " + " · ".join(out))
    print("\n══ ٢ · أوّلُ تنبيهٍ يستوفي الشرط (منفَّذٌ فعلاً) — وبجانبه الاختيارُ العشوائيّ من المرشّحين أنفسِهم (وسيطُ 300 مرّة)")
    rnd, rows = random.Random(7), []
    for dn, pm, dt, cap, k, ex in itertools.product(("with", "ws"), (100e3, 250e3, 500e3, 1e6, 2e6), (1, 7, 14), (1.0, 2.0, 5.0), (1, 2), ((1.3, None), (1.5, None), (1.5, .5), (2.0, None))):
        res, cand = {}, {}
        for d in days:
            c = [a for a in al if a["date"] == d and a[dn] and a["prem"] >= pm and a["d"] <= dt and a["entry"] <= cap and 615 <= a["ny"] <= 900 and a["r"][ex] is not None]
            if not c:
                continue
            cand[d], pick, seen = c, [], set()
            for t in sorted({when(a) for a in c}):
                for a in sorted((x for x in c if when(x) == t), key=lambda x: -x["prem"]):
                    if a["symbol"] not in seen and len(pick) < k:
                        seen.add(a["symbol"])
                        pick.append(a)
            res[d] = mean([a["r"][ex] for a in pick])
        if len(res) >= 6:
            x = list(res.values())
            z = sorted(mean([rnd.choice(c)["r"][ex] for c in cand.values()]) for _ in range(300))
            rows.append((sum(q > 0 for q in x) / len(x), mean(x), dn, pm, dt, cap, k, ex, res, z[150], sum(q < mean(x) for q in z) / 300))
    print("جُرّب", len(rows), "· وسيطُ المتوسّطات", f"{sorted(r[1] for r in rows)[len(rows) // 2]:+.0f}%", "· أفضلُ من العشوائيّ في", sum(r[10] > .5 for r in rows))
    for r in sorted(rows, key=lambda r: (-r[0], -r[1]))[:16]:
        print(f"  {'السهم والسوق' if r[2] == 'with' else 'السهم':12} مالٌ≥{r[3] / 1000:.0f}ألف أجلٌ≤{r[4]} سعرٌ≤{r[5]:g} {r[6]}/يوم ×{r[7][0]}{' وقف' if r[7][1] else ''}: أخضر {r[0] * 100:.0f}% متوسّط {r[1]:+.0f}% (العشوائيّ {r[9]:+.0f}% · أعلى من {r[10] * 100:.0f}% منه) · " + " ".join(f"{d[8:]}:{v:+.0f}" for d, v in r[8].items()))
    print("\n══ ٤ · الصيغةُ المجمَّدة: أوّلُ تنبيهٍ على شركةٍ بمليونَي دولارٍ فأكثر مع سهمها، لأسبوعٍ فأقلّ وعقدٍ بدولارين فأقلّ، هدفُ ×1.5 ووقفُ النصف")
    new = []
    for d in days:
        c = [a for a in al if a["date"] == d and a["ws"] and a["prem"] >= 2e6 and a["d"] <= 7 and a["entry"] <= 2 and 615 <= a["ny"] <= 900 and a["r"][(1.5, .5)] is not None]
        if not c:
            print(f"  {d}: لا تنبيهَ يستوفيها")
            continue
        a = min(c, key=lambda a: (when(a), -a["prem"]))
        r = a["r"][(1.5, .5)]
        net = r - 2 * ORDER / (a["entry"] * (1 + COST))
        new += [net] if d > "2026-12-22" else []
        print(f"  {d} {when(a).astimezone(RY):%H:%M} {a['symbol']:5} {a['type']:4} {a['strike']:g} ينتهي {a['expiry']} بـ{a['entry']:.2f} · مالٌ {a['prem'] / 1e6:.1f} مليون · {r:+.0f}% وبعد العمولة {net:+.0f}%")
    print(f"  ما بعد التجميد: {len(new)} يوماً · أخضرُ {sum(x > 0 for x in new)} · متوسّطٌ بعد العمولة {mean(new):+.0f}%")
    print("\n══ ٣ · تنبيهاتُ الماضي (الدخولُ بإغلاق يومها): متوسّطُ الأيّام وt وعددُ الأيّام")
    today = datetime.now(timezone.utc).date().isoformat()
    for a in hi:
        p, q = pc(a["symbol"], a["date"]), on(a["symbol"], a["date"])
        ms = [(on(s, a["date"]) / pc(s, a["date"]) - 1) * 100 for s in ("SPY", "QQQ") if on(s, a["date"]) and pc(s, a["date"])]
        a["sg"], a["own"], a["m"] = 1 if a["type"] == "call" else -1, (q / p - 1) * 100 if p and q else None, mean(ms) if ms else None
        a["with"] = a["m"] is not None and a["own"] is not None and a["m"] * a["sg"] >= .3 and a["own"] * a["sg"] >= .5
        a["ws"] = a["own"] is not None and a["own"] * a["sg"] >= .5
        a["r"] = {tp: U.sim(a["entry"], a["path"], tp - 1 if tp < 90 else None, None, a["expiry"] < today)[0] for tp in (1.3, 1.5, 2.0, 3.0, 99.0)}
    for lab, f in (("الكلّ", lambda a: True), ("مع السهم", lambda a: a["ws"]), ("السهم والسوق", lambda a: a["with"])):
        for side, sg in (("شراء", 1), ("بيع", -1)):
            for pn, (lo, up) in (("كلُّ مال", (0, 1e12)), ("≥500 ألف", (5e5, 1e12)), ("≥2 مليون", (2e6, 1e12))):
                for dn, (a0, a1) in (("أجلٌ ≤14", (0, 14)), ("15–60", (15, 60))):
                    v = [a for a in hi if f(a) and a["sg"] == sg and lo <= a["prem"] < up and a0 <= (a.get("dte") or 0) <= a1]
                    if len(v) < 20:
                        continue
                    out = []
                    for tp in (1.3, 1.5, 2.0, 3.0, 99.0):
                        by = defaultdict(list)
                        for a in v:
                            if a["r"][tp] is not None:
                                by[a["date"]].append(a["r"][tp])
                        x = [mean(q) for q in by.values()]
                        w = [z for q in by.values() for z in q]
                        out.append(f"×{tp:g} {mean(x):+.0f}% t{tstat(x):+.1f} فوز{100 * sum(z > 0 for z in w) / max(1, len(w)):.0f}")
                    print(f"  {lab:12} {side:4} {pn:9} {dn:8} n={len(v):4} أيّام {len({a['date'] for a in v}):2} · " + " · ".join(out))


asyncio.run(main())

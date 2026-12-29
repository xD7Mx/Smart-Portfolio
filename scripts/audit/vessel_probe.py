#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها — «وعاءُ الفرص» كما وصفه المالك 2026-12-29: «أن يكون هو وعاءٌ يحتضن التنبيهات التي تكون جميعها إن دخلت فيها سأربح منها …
ولا يمنع من دخول الصفقة فقط السعر الغير متوافق مع رأس المال … المشكلة كانت في توقع الاتجاه، يعني التدفق كان ممتازاً في الهبوط».

كلُّ ما رصده الرادارُ حيّاً بثمنٍ يسعه 250$ ومعه حالُ السوق والسهم لحظةَ العرض (العرضُ متأخّرٌ ربعَ ساعة، فتُقرأ الشموعُ عند وقته لا عند وقت الرصد):
  السوق   : SPY وQQQ من نطاق حركتهما المعتادة في تلك الساعة · ومتوسّطُ سعر اليوم بالحجم · وكم من الشركات الأربعين فوق متوسّطها
  السهم   : نقاطُ المالك (متوسّط 200 على الساعة 4 · متوسّطُ السعر بالحجم 3 · تدفّقُ الحجم 2 · ونصفُ ساعته الأخيرة 1)
  الخروج  : إلى آخر المدّة · أو أمرٌ يلحق الربحَ بدرجات · أو هدفٌ ثابت
المدّةُ يومُه لما ينتهي اليومَ، وإلى إغلاق الغد لما بعده. البيعُ بعرض الشراء أو آخر صفقةٍ كلَّ نصف ساعة وفارقُ 3٪ في كلّ جهة. لا يكتب شيئاً ولا يذكر حساباً."""
import asyncio
import datetime as dt
import os
import sys
from collections import defaultdict
from zoneinfo import ZoneInfo

import numpy as np

sys.path.insert(0, "/app" if os.path.isdir("/app/app") else os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../backend"))
from app.services import uoa as U                                   # noqa: E402

NY, UTC, LATE = ZoneInfo("America/New_York"), dt.timezone.utc, dt.timedelta(minutes=15)
COST, LO, HI = .03, .20, 2.45
FUND = ("SPY", "QQQ", "IWM", "^SPX")
STEPS = ((1.0, .7), (.5, .3), (.3, .1), (.2, .0))                   # بلغ الأوّلَ ⇐ لا يُباع بأقلَّ من الثاني؛ وفوق الضعف ثلاثةُ أرباع ما بلغه من ربح


def when(a):
    t = dt.datetime.fromisoformat(str(a["at"]).replace("Z", "+00:00"))
    return t if t.tzinfo else t.replace(tzinfo=UTC)


def ema(x, n):
    y, out = x[0], np.empty(len(x))
    for i, v in enumerate(x):
        y += 2 / (n + 1) * (v - y)
        out[i] = y
    return out


async def read(c, s, first):
    """لكلّ يومٍ من الأوّل: ‏[إغلاق، متوسّطُ السعر بالحجم، تدفّقٌ متراكم، نقاطُ المالك، بُعدٌ عن الافتتاح والأمس بوحدة المعتاد، حجمٌ نسبةً إلى معتاده]."""
    z = await c.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?range=60d&interval=5m")
    if z.status_code != 200:
        return "429" if z.status_code == 429 else None
    r = (z.json()["chart"]["result"] or [{}])[0]
    q, D = (r.get("indicators", {}).get("quote") or [{}])[0], {}
    for t, *v in zip(r.get("timestamp") or [], *(q.get(k, []) for k in ("open", "high", "low", "close", "volume"))):
        x = dt.datetime.fromtimestamp(t, NY)
        k = (x.hour * 60 + x.minute - 570) // 5
        if 0 <= k < 78 and None not in v[:4]:
            D.setdefault(x.date().isoformat(), {})[k] = [*v[:4], v[4] or 0]
    ds = [d for d in sorted(D) if 0 in D[d]]
    A = np.full((len(ds), 78, 5), np.nan)
    for i, d in enumerate(ds):
        for k, v in D[d].items():
            A[i, k] = v
        for k in range(1, max(D[d]) + 1):
            if np.isnan(A[i, k, 0]):
                A[i, k] = [A[i, k - 1, 3]] * 4 + [0]
    o, h, lo, cl, v = (A[:, :, j] for j in range(5))
    vw = np.cumsum((h + lo + cl) / 3 * v, 1) / np.maximum(np.cumsum(v, 1), 1)
    tw, bw, body = h - np.maximum(o, cl), np.minimum(o, cl) - lo, abs(cl - o)
    al = tw + bw + body
    dl = v * np.where(al > 0, .5 * (al + body) / np.where(al > 0, al, 1), .5) * np.where(cl >= o, 1, -1)
    cd = np.cumsum(dl, 1)
    ok = ~np.isnan(cl)
    flat = cl[ok]
    e = np.full(cl.shape, np.nan)
    hr = ema(flat[11::12], 200)
    e[ok] = hr[np.clip((np.arange(len(flat)) + 1) // 12 - 1, 0, len(hr) - 1)]
    out = {}
    for i, d in enumerate(ds):
        if d < first or i < 15:
            continue
        base = o[i, 0]
        sig = np.nanmean(np.abs(cl[i - 14:i] / o[i - 14:i, :1] - 1), 0)
        yc = cl[i - 1][~np.isnan(cl[i - 1])][-1]
        hi, dn = max(base, yc), min(base, yc)
        far = np.where(cl[i] > hi, (cl[i] / hi - 1) / sig, np.where(cl[i] < dn, (cl[i] / dn - 1) / sig, 0))
        half = cd[i] - np.r_[np.zeros(6), cd[i][:-6]]
        s_ = np.sign
        mix = 4 * s_(cl[i] - e[i]) + 3 * s_(cl[i] - vw[i]) + 2 * s_(cd[i]) + s_(half)
        rv = np.cumsum(v[i]) / np.maximum(np.nanmean(np.cumsum(v[i - 14:i], 1), 0), 1)
        out[d] = np.array([cl[i], vw[i], cd[i], mix, far, rv, cl[i] / yc - 1], np.float32)
    return out


def play(a, how):
    """‏(ما قُبض، أعلى ما بلغه) نسبةً إلى سعر الرصد: ‏hold إلى آخر المدّة · steps بدرجاتٍ تلحق الربح · رقمٌ هدفٌ ثابت."""
    e, t0 = a["entry"], when(a).strftime("%Y-%m-%dT%H:%M")
    tk = [(t, p) for t, p in a["ticks"] if t > t0]
    days = sorted({t[:10] for t, _ in tk})
    if not days:
        return None
    nxt = [d for d in days if d > a["date"]]
    end = a["date"] if a["dte"] == 0 else min(a["expiry"], nxt[0]) if nxt else a["date"]
    tk = [(t, p) for t, p in tk if t[:10] <= end]
    if not tk:
        return None
    top, lock = 0.0, None
    for t, p in tk:
        g = p / e - 1
        if how == "steps" and lock is not None and g <= lock:
            top = max(top, g)
            break
        top = max(top, g)
        if isinstance(how, float) and g >= how:
            g = how
            break
        for up, keep in STEPS:
            if top >= up:
                lock = max(keep, .75 * top if top >= 1 else keep)
                break
    return ((1 + g) * (1 - COST) / (1 + COST) - 1) * 100, top * 100


def show(nm, L):
    R = [(a, play(a, "hold"), play(a, "steps"), play(a, .2), play(a, .5)) for a in L]
    R = [x for x in R if x[1]]
    if len(R) < 4:
        print(f"  {nm}: {len(R)} — قليل")
        return
    D = defaultdict(list)
    for x in R:
        D[x[0]["date"]].append(x[2][0])
    m = lambda j: np.mean([x[j][0] for x in R])                     # noqa: E731
    w = lambda j: 100 * np.mean([x[j][0] > 0 for x in R])           # noqa: E731
    top = np.array([x[1][1] for x in R])
    print(f"  {nm}: {len(R)} في {len(D)} أيّام · لمس +20٪ {100 * (top >= 20).mean():.0f}٪ و+50٪ {100 * (top >= 50).mean():.0f}٪ والضعفَ {100 * (top >= 100).mean():.0f}٪ | إلى آخر المدّة نجح {w(1):.0f}٪ {m(1):+.0f}٪"
          f" · بدرجات {w(2):.0f}٪ {m(2):+.0f}٪ · هدف 20 {w(3):.0f}٪ {m(3):+.0f}٪ · هدف 50 {w(4):.0f}٪ {m(4):+.0f}٪ | أيّامٌ خضراء {sum(np.mean(v) > 0 for v in D.values())} من {len(D)}")


async def main():
    import httpx
    al = [a for a in U.history() if a.get("src", "live") == "live" and a.get("entry") and a.get("ticks") and a.get("dte") is not None and LO <= a["entry"] <= HI]
    first = min(a["date"] for a in al)
    core = [s for s in U.CORE if s not in FUND]
    B, n = {}, defaultdict(int)
    for a in al:
        n[a["symbol"]] += 1
    want = ["SPY", "QQQ", "IWM", *core, *sorted((s for s in n if s not in U.CORE and s[0] != "^"), key=lambda s: -n[s])[:110]]
    async with httpx.AsyncClient(timeout=20, headers={"User-Agent": "Mozilla/5.0"}) as c:
        for s in want:
            try:
                r = await read(c, s, first)
            except Exception:                                       # noqa: BLE001
                r = None
            if r == "429":
                print("المصدرُ طلب التمهّل — وُقف الجلب عند", s)
                break
            if r:
                B[s] = r
            await asyncio.sleep(1.05)
    B["^SPX"] = B.get("SPY")
    if not B.get("SPY") or not B.get("QQQ"):
        print("شموعُ السوق غير متوفّرة")
        return
    print(f"تنبيهاتٌ بثمن {LO * 100:.0f}–{HI * 100:.0f}$: {len(al)} من {first} · رموزٌ لها شموع {len(B)}")
    wide = {d: np.nanmean([np.where(np.isnan(B[s][d][0]), np.nan, B[s][d][0] > B[s][d][1]) for s in core if s in B and d in B[s]], 0) for d in B["SPY"]}

    def state(a):
        t = (when(a) - LATE).astimezone(NY)
        k, d, s = (t.hour * 60 + t.minute - 570) // 5 - 1, t.date().isoformat(), a["symbol"]
        if d != a["date"] or not 1 <= k < 78 or s not in B or d not in B[s] or d not in B["SPY"] or d not in B["QQQ"]:
            return None
        g = 1 if a["type"] == "call" else -1
        x, y, z = B["SPY"][d][:, k], B["QQQ"][d][:, k], B[s][d][:, k]
        if np.isnan([x[0], y[0], z[0]]).any():
            return None
        return {"k": k, "vw": (g * (x[0] - x[1]) > 0) and (g * (y[0] - y[1]) > 0), "far": min(g * x[4], g * y[4]), "one": max(g * x[4], g * y[4]), "wide": float(wide[d][k]) if g > 0 else 1 - float(wide[d][k]),
                "mix": g * z[3], "own": g * z[4], "rv": z[5], "day": g * z[6] * 100, "otm": g * (a["strike"] / z[0] - 1) * 100 if s != "^SPX" else 0.0, "mix2": min(g * x[3], g * y[3])}
    L = [(a, s) for a in al if (s := state(a))]
    print(f"ولها حالُ السوق لحظتَها: {len(L)}")
    print("\n١ السوقُ في كلّ يوم: كم من الأربعين فوق متوسّطها · وبُعدُ SPY وQQQ عن معتادهما — عند 10:00 و10:30 و11:00 و12:00 و14:00، ثمّ ما ربحه كلُّ جانبٍ بعد 10:00")
    for d in sorted(B["SPY"]):
        row = []
        for k in (5, 11, 17, 29, 53):
            if k < 78 and not np.isnan(B["SPY"][d][0][k]):
                row.append(f"{100 * wide[d][k]:.0f}٪ {B['SPY'][d][4][k]:+.1f}/{B['QQQ'][d][4][k]:+.1f}")
        res = []
        for nm, k in (("كول", "call"), ("بوت", "put")):
            v = [play(a, "steps") for a, s in L if a["date"] == d and a["type"] == k and s["k"] >= 5]
            v = [x[0] for x in v if x]
            res.append(f"{nm} {100 * np.mean(np.array(v) > 0):.0f}٪ {np.mean(v):+.0f}٪ ({len(v)})" if v else f"{nm} —")
        print(f"  {d}: {' · '.join(row)} ‖ {' · '.join(res)}")
    gates = {"كلُّ التنبيهات كما هي": lambda s: True,
             "السوقان بجهته من متوسّط اليوم": lambda s: s["vw"],
             "وثلثا الشركات بجهته": lambda s: s["vw"] and s["wide"] >= .65,
             "وخرج السوقان من معتادهما": lambda s: s["vw"] and s["far"] > 1,
             "وهما معاً": lambda s: s["vw"] and s["far"] > 1 and s["wide"] >= .65,
             "ومعه نقاطُ السهم 8 فأكثر": lambda s: s["vw"] and s["wide"] >= .65 and s["mix"] >= 8,
             "ومعه نقاطُ السوقين 8 فأكثر": lambda s: s["vw"] and s["wide"] >= .65 and s["mix2"] >= 8,
             "وكلُّها": lambda s: s["vw"] and s["far"] > 1 and s["wide"] >= .65 and s["mix"] >= 8 and s["mix2"] >= 8,
             "عكسُ السوق": lambda s: not s["vw"] and s["wide"] <= .35}
    for title, f in (("عقودُ المؤشّر لليوم والغد", lambda a: a["symbol"] in FUND and a["dte"] <= 1), ("عقودُ الشركات لأسبوعٍ فأقلّ", lambda a: a["symbol"] not in FUND and a["symbol"] not in U.ETFS and a["dte"] <= 7)):
        print(f"\n٢ {title} — بعد 10:00")
        for nm, g in gates.items():
            show(nm, [a for a, s in L if f(a) and s["k"] >= 5 and g(s)])
        print("   بحسب الساعة، والسوقان وثلثا الشركات بجهته:")
        for nm, lo, hi in (("9:45–10:30", 2, 11), ("10:30–12:00", 11, 29), ("12:00–14:00", 29, 53), ("14:00–15:45", 53, 75)):
            show(nm, [a for a, s in L if f(a) and lo <= s["k"] < hi and s["vw"] and s["wide"] >= .65])
        print("   وبحسب الجهة:")
        for nm, k in (("كول", "call"), ("بوت", "put")):
            show(nm, [a for a, s in L if f(a) and s["k"] >= 5 and a["type"] == k and s["vw"] and s["wide"] >= .65])
    print("\n٣ عقدٌ واحدٌ كلَّ يوم: أوّلُ رصدٍ بين 10:00 و14:00 يجتمع فيه السوقُ وثلثا الشركات ونقاطُ السهم، والأعلى مالاً قرب السعر (‏2٪) بثمن 212$ فأقلّ")
    for title, f in (("مؤشّر", lambda a: a["symbol"] in FUND and a["dte"] <= 1), ("شركة", lambda a: a["symbol"] not in FUND and a["symbol"] not in U.ETFS and a["dte"] <= 7)):
        P = defaultdict(list)
        for a, s in L:
            if f(a) and 5 <= s["k"] <= 53 and s["vw"] and s["wide"] >= .65 and s["mix"] >= 8 and abs(s["otm"]) <= 2 and .4 <= a["entry"] <= 2.12:
                P[a["date"]].append((s["k"], a, s))
        got = []
        for d in sorted(P):
            k0 = min(k for k, _, _ in P[d])
            a = max((a for k, a, _ in P[d] if k <= k0 + 1), key=lambda a: a["prem"])
            got.append(a)
            h, z, t = play(a, "hold"), play(a, "steps"), play(a, .2)
            if h:
                print(f"  {title} {d[5:]} {(when(a) - LATE).astimezone(NY):%H:%M} {a['symbol']} {a['strike']:g}{'ك' if a['type'] == 'call' else 'ب'} {a['expiry'][5:]} بـ{100 * a['entry']:.0f}$ · بلغ {h[1]:+.0f}٪ · إلى آخر المدّة {h[0]:+.0f}٪ · بدرجات {z[0]:+.0f}٪ · هدف 20 {t[0]:+.0f}٪")
        show(title, got)


asyncio.run(main())

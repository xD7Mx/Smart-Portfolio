#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها — ‏H284: خطّةُ اليوم بخلطة المالك على أسعار العقود الحقيقيّة (‏D1217)، بقاعدةٍ جُمِّدت قبل أن تُرى أيّامُها.

المالك 2026-12-29: «يعني قبل بدء السوق نجهز عقود الكول وعقود البوت، ثم نحدد بعد فتح السوق … فقط تحليل ثم اختيار صحيح ثم الدخول ثم الخروج».

  السوق   : ‏SPY وQQQ معاً فوق إغلاق أمسهما وفوق متوسّط سعر اليوم بالحجم ⇐ كول · وكلاهما دونهما ⇐ بوت · وإلا انتظار
  الشركة  : عند 10:50، بعد الشمعة الثانية من أوّل نصف ساعة: متوسّط 200 على شمعة الساعة (‏4)، وجهةُ متوسّط السعر بالحجم (‏3)، وتدفّقُ الحجم منذ
            الافتتاح (‏2) وفي نصف ساعته الأخيرة (‏1): المجموعُ 8 فأكثر بجهة السوق، ومتوسّطُ 20 يوماً معها
  الاختيار: «الهادئة» أقلُّها حركةً في جهتها (تراجعٌ لا مطاردة) · و«السيولة» أعلاها حجماً نسبةً إلى معتادها — واحدةٌ من كلٍّ منهما، وثانيتاهما للمقارنة
  العقد   : أقربُ انتهاءٍ بعد يومٍ فأكثر، وأقربُ درجةٍ إلى السعر عرضُها ‏≤2.45 وفارقُها ‏≤15٪ — يُشترى بعرض البيع ويُباع بعرض الشراء كما سُجِّلا
  الهدوء  : سيولةُ العقود عند كلّ سعر (‏H025): متى مالت إلى الكول 0.30 فأكثر هدأ السوقُ وخسر شراءُ العقود القصيرة ⇐ يومُ انتظار (تُطبع خطّتُه للمقارنة وحدها)
  الخروج  : ‎+10٪ و‎+30٪ أوّلَ ما يبلغه عرضُ الشراء، وآخرُ اليوم، وأوّلُ الغد وآخرُه
ومعها جودةُ العروض (الفارقُ والتقلّبُ بعمر العقد)، و«قوّةُ التراجع» الليلةَ (‏H281)، وقائمتا الجلسة القادمة. لا يكتب شيئاً."""
import asyncio
import datetime as dt
import gzip
import json
import math
import sys
from collections import defaultdict
from zoneinfo import ZoneInfo

import numpy as np

sys.path.insert(0, "/app")
from app.services import oi_snapshot as SN                          # noqa: E402
from app.services import opt_tape as OT                             # noqa: E402
from app.services import uoa as U                                   # noqa: E402

NY, UTC, LATE, CAP, WIDE, K = ZoneInfo("America/New_York"), dt.timezone.utc, dt.timedelta(minutes=15), 2.45, .15, 16
FUND = ("SPY", "QQQ", "IWM", "^SPX")


async def bars(c, s):
    """أيّامُ السهم الكاملةُ وما اكتمل من يومه: ‏(التواريخ، مصفوفةُ [يوم، شمعة، O H L C V])."""
    z = await c.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?range=60d&interval=5m")
    if z.status_code != 200:
        return None if z.status_code != 429 else "429"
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
    return ds, A


def ema(x, n):
    y, out = x[0], []
    for v in x:
        y += 2 / (n + 1) * (v - y)
        out.append(y)
    return out


def delta(a):
    o, h, lo, c, v = a.T
    tw, bw, body = h - np.maximum(o, c), np.minimum(o, c) - lo, abs(c - o)
    z = tw + bw + body
    r = np.where(z > 0, .5 * (z + body) / np.where(z > 0, z, 1), .5)
    return v * np.where(r > 0, r, .5) * np.where(c >= o, 1, -1)


def feats(ds, A, day, k=K):
    if day not in ds or ds.index(day) < 21:
        return None
    i = ds.index(day)
    x = A[i, :k]
    if np.isnan(x[:, 3]).any():
        return None
    full = [j for j in range(i) if not np.isnan(A[j, 77, 3])]
    cl = [A[j, 77, 3] for j in full]
    sd = float(np.std(np.diff(np.log(cl[-21:]))))
    flat = np.concatenate([A[j, :, 3][~np.isnan(A[j, :, 3])] for j in range(i)] + [x[:, 3]])
    h1, c, v = flat[11::12], float(x[-1, 3]), x[:, 4]
    vw = float((x[:, 1:4].mean(1) * v).sum() / max(v.sum(), 1))
    d = np.cumsum(delta(x))
    usual = np.mean([np.nansum(A[j, :k, 4]) for j in full[-14:]])
    s = lambda z: int(np.sign(z))                                   # noqa: E731
    return {"c": c, "sd": sd, "day": math.log(c / cl[-1]) / sd, "vw": s(c - vw), "rv": float(v.sum() / max(usual, 1)), "d20": s(c - np.mean(cl[-20:])),
            "mix": 4 * s(c - ema(h1, 200)[-1]) + 3 * s(c - vw) + 2 * s(d[-1]) + s(d[-1] - d[-7])}


def strength(ds, A):
    """قوّةُ التراجع عند آخر إغلاق: متوسّطُ RSI (‏2 و5 و14) على شموع 65 و130 و195 دقيقة."""
    F, tot = A[[j for j in range(len(ds)) if not np.isnan(A[j, 77, 3])], :, 3], 0.0
    for size in (13, 26, 39):
        z = F[:, size - 1::size].ravel()
        for p in (2, 5, 14):
            u = w = 0.0
            for g in np.diff(z):
                u, w = u + (max(g, 0) - u) / p, w + (max(-g, 0) - w) / p
            tot += 100 - 100 / (1 + u / max(w, 1e-12))
    return tot / 9


def quality(L):
    out, near = defaultdict(list), {}
    for x in L:
        n = (dt.date.fromisoformat(x["e"]) - dt.date.fromisoformat(x["t"][:10])).days
        k = min(x["k"], key=lambda r: abs(r[0] - x["S"]))
        cb, ca, pb, pa = k[1], k[2], k[4], k[5]
        if not (cb and ca and pb and pa):
            continue
        g = ("مؤشّر" if x["s"] in FUND else "شركة", "اليوم" if n == 0 else "1" if n == 1 else "2–4" if n <= 4 else "5–8" if n <= 8 else "أكثر")
        out[g].append((ca - cb) / ((ca + cb) / 2))
        near.setdefault((x["s"], x["t"]), {})[n] = (cb + ca + pb + pa) / 2 / x["S"] / .7979
    print("الفارقُ عند السعر (نسبةٌ من ثمن الكول):", " · ".join(f"{a} {b}: {100 * float(np.median(v)):.1f}٪ ({len(v)})" for (a, b), v in sorted(out.items())))
    r = [v[a] / a ** .5 / (v[b] / b ** .5) for v in near.values() for a in v for b in v if 1 <= a <= 4 and 5 <= b <= 11]
    print("تقلّبُ القريب ÷ البعيد (بالأيّام):", f"{float(np.median(r)):.2f} على {len(r)}" if r else "غير متوفّر")


def tilt(T, sym, day):
    """(جاما الكول × قائمُه − جاما البوت × قائمُه) ÷ مجموعهما لعقود 1–10 أيّامٍ ضمن 2.5٪ من السعر (‏H025).

    القائمُ من لقطة اليوم بآجالها كلِّها (‏D1078)، وإلا فمن أوّل قراءةٍ في السجلّ؛ والتقلّبُ من عروض أوّل قراءةٍ عند السعر، ويُمدّ بجذر الأيّام إلى أجلٍ لا عرضَ له."""
    D, rows, seen = dt.date.fromisoformat(day), {}, {}
    for x in T.get((sym, day), []):
        k0 = min(x["k"], key=lambda r: abs(r[0] - x["S"]))
        if x["e"] > day and x["e"] not in seen and k0[1] and k0[2] and k0[4] and k0[5]:
            seen[x["e"]] = (k0[1] + k0[2] + k0[4] + k0[5]) / 2 / x["S"] / .7979
            if len(k0) >= 9:
                rows[x["e"]] = x["S"], [(r[0], r[7] or 0, r[8] or 0) for r in x["k"]]
    try:
        with gzip.open(f"{SN._dir()}/{day}.json.gz", "rt", encoding="utf-8") as f:
            z = json.load(f)["syms"].get(sym) or {}
        rows = {e: (z["price"], [(r[0], r[1] or 0, r[2] or 0) for r in ks]) for e, ks in z.get("exp", {}).items()} or rows
    except (OSError, ValueError, KeyError):
        pass
    if not seen:
        return None
    age = lambda e: max(int(np.busday_count(day, e)), 1)                                       # noqa: E731
    up = dn = 0.0
    for e, (S, ks) in rows.items():
        if not 1 <= (dt.date.fromisoformat(e) - D).days <= 10:
            continue
        a = e if e in seen else max(seen)
        v = seen[a] * (age(e) / age(a)) ** .5
        for k, c, q in ks:
            if abs(k / S - 1) <= .025:
                g = math.exp(-.5 * (math.log(k / S) / v) ** 2) / v
                up, dn = up + g * c, dn + g * q
    return (up - dn) / (up + dn) if up + dn else None


def contract(T, sym, day, side):
    """أوّلُ قراءةٍ عروضُها بعد 10:50 (القراءةُ 11:05 فما بعدها، حتى 11:45)."""
    c, p = (1, 2) if side > 0 else (4, 5)
    for x in T.get((sym, day), []):
        t = dt.datetime.fromisoformat(x["t"]).replace(tzinfo=UTC).astimezone(NY)
        if not dt.time(11, 5) <= t.time() <= dt.time(11, 45) or x["e"] <= day:
            continue
        for k in sorted(x["k"], key=lambda r: abs(r[0] - x["S"])):
            b, a = k[c], k[p]
            if b and a and side * (k[0] - x["S"]) > -.004 * x["S"] and a <= CAP and (a - b) / ((a + b) / 2) <= WIDE:
                return {"e": x["e"], "k": k[0], "a": a, "t": t, "S": x["S"], "far": side * (k[0] / x["S"] - 1)}
        return None                                                 # أقربُ انتهاءٍ وحدَه
    return None


def path(T, sym, day, side, w, nxt):
    c, out = 1 if side > 0 else 4, []
    for d in (day, nxt):
        for x in T.get((sym, d), []) if d else []:
            t = dt.datetime.fromisoformat(x["t"]).replace(tzinfo=UTC).astimezone(NY)
            if x["e"] == w["e"] and t > w["t"]:
                out += [(d, (t - LATE).strftime("%H:%M"), k[c] or 0.0) for k in x["k"] if k[0] == w["k"]]
    return out


def share(Z, k):
    """حصّةُ الشركات فوق افتتاحها عند نهاية الشمعة (‏H295)."""
    x = [z[k, 3] > z[0, 0] for s, z in Z.items() if s not in FUND and not np.isnan(z[k, 3])]
    return sum(x) / max(len(x), 1)


def fixed(T, B, d):
    """‏H296: عقدُ اليوم نفسِه الذي يدفع 100$ متى أغلق المؤشّرُ وراء حدّه، بثمنه **المقروء**: فرقُ درجتين حول الحدّ (خمسُ نقاطٍ من كلّ جهة) من عروض ‎^SPX المسجَّلة،
    والحدُّ ما كان ثمنُه أقربَ إلى 85 سنتاً — عند 10:30 · 11:30 · 12:30 · 13:30 في كلّ جهة. والمؤشّرُ من تكافؤ الكول والبوت في القراءة نفسها، وإغلاقُه بحركة SPY بعدها."""
    out, Z = [], {s: b[1][b[0].index(d)] for s, b in B.items() if d in b[0]}
    L = [(dt.datetime.fromisoformat(x["t"]).replace(tzinfo=UTC) - LATE, x) for x in T.get(("^SPX", d), []) if x["e"] == d]
    for k, hm in ((11, "10:30"), (23, "11:30"), (35, "12:30"), (47, "13:30")):
        at = dt.datetime.fromisoformat(f"{d}T{hm}").replace(tzinfo=NY)
        t, x = min(L, key=lambda z: abs(z[0] - at), default=(None, None))
        if x is None or abs(t - at) > dt.timedelta(minutes=8) or "SPY" not in Z or np.isnan(Z["SPY"][k, 3]):
            continue
        C, P = ({r[0]: (r[i] + r[i + 1]) / 2 for r in x["k"] if r[i] is not None and r[i + 1]} for i in (1, 4))
        both = [q for q in C if q in P]
        if not both:
            continue
        a = min(both, key=lambda q: abs(C[q] - P[q]))
        now, end = a + C[a] - P[a], Z["SPY"][77, 3]
        close = None if np.isnan(end) else now * end / Z["SPY"][k, 3]
        for g, V in ((1, P), (-1, C)):                            # صعوداً: يدفع إن أغلق عند الحدّ فأعلى · هبوطاً: دونه
            E = [(1 - g * (V[q + 5] - V[q - 5]) / 10, q) for q in V if q - 5 in V and q + 5 in V and g * (now - q) > 0]
            c, q = min(E, key=lambda z: abs(z[0] - .85), default=(0, 0))
            if .75 <= c <= .93:
                out.append({"d": d, "hm": hm, "up": share(Z, k), "g": g, "k": q, "far": 100 * (q / now - 1), "c": math.ceil(100 * c + 1.5 - 1e-6),
                            "won": None if close is None else (close >= q) == (g > 0), "near": close is not None and abs(close - q) < 2})
    return out


def fixed_say(R, ds):
    def cell(L):
        L = [x for x in L if x["won"] is not None]
        return f"{len(L)} عقداً نجح {100 * sum(x['won'] for x in L) / len(L):.0f}٪ بثمنٍ {sum(x['c'] for x in L) / len(L):.0f}$ وصافيه {sum(100 * x['won'] - x['c'] - .25 for x in L) / len(L):+.1f}$" if L else "لا شيء بعد"
    print("\n== عقدُ اليوم الثابتُ الدفعة على S&P 500 بأسعاره المقروءة (‏H296):")
    for d in ds[-3:]:
        for hm in ("10:30", "11:30", "12:30", "13:30"):
            z = [x for x in R if x["d"] == d and x["hm"] == hm]
            if z:
                print(f"  {d} {hm} الشركات {100 * z[0]['up']:.0f}٪ |", " · ".join(f"{'صعود' if x['g'] > 0 else 'هبوط'} {x['k']:g} ({x['far']:+.2f}٪) بـ{x['c']}$ {'لم يُغلق' if x['won'] is None else ('نجح' if x['won'] else 'خسر') + (' قريباً' if x['near'] else '')}" for x in z))
    print("  كلُّ القراءات بلا شرط:", cell(R))
    hit = {}
    for x in R:
        if (x["up"] >= .85 and x["g"] > 0) or (x["up"] <= .15 and x["g"] < 0):
            hit.setdefault(x["d"], x)
    print("  في جهة الشركات متى اتّفقت 85٪ (أوّلُ قراءةٍ من اليوم):", cell(list(hit.values())))


F_COST = {.5: (73.5, 68.5), .75: (80.5, 78.0), 1.0: (86.5, 85.5)}             # ثمنُها في عروض QQQ المسجَّلة (صعوداً، هبوطاً) — المستعمَلُ في القياس
F_LEFT = ([0, 30, 60, 90, 150, 210, 270, 315, 360, 390], [.8, .72, .655, .6, .515, .43, .375, .31, .2, 0.])      # دقائقُ من الافتتاح، وما بقي من حركة اليوم
F_SHARE, F_FAR, F_CAP, F_OVER, F_FEE = .85, .85, 78.0, 3.0, 2.29


def f_mid(k, i):
    b, a = k[i], k[i + 1]
    return (b + a) / 2 if b is not None and a and a >= b else None


def f_base(x):
    """(السعرُ الذي بُنيت عليه العروض، حركةُ ما بقي كما سعّرها السوق)."""
    ks = {k[0]: k for k in x["k"]}
    both = [k for k in ks if f_mid(ks[k], 1) and f_mid(ks[k], 4)]
    if len(both) < 7:
        return None
    a = min(both, key=lambda k: abs(k - x["S"]))
    f = a + f_mid(ks[a], 1) - f_mid(ks[a], 4)
    sg = (f_mid(ks[a], 1) + f_mid(ks[a], 4)) / f / .7979
    return (f, sg) if abs(f / x["S"] - 1) < .01 and sg > 0 else None


def f_price(x, K, i):
    """ثمنُ ما يدفع 100$ عند ‏K: ميلُ أسعار أقربِ ستِّ درجاتٍ إليه (‏i = 1 كول، 4 بوت) — ولا شيءَ متى كان الحدُّ خارجها."""
    v = sorted(((k[0], m) for k in x["k"] if (m := f_mid(k, i)) is not None), key=lambda q: abs(q[0] - K))[:6]
    if len(v) < 4 or not min(k for k, _ in v) <= K <= max(k for k, _ in v):
        return None
    mx, my = sum(k for k, _ in v) / len(v), sum(p for _, p in v) / len(v)
    return max(0.0, min(100.0, 100 * abs(sum((k - mx) * (p - my) for k, p in v) / sum((k - mx) ** 2 for k, _ in v))))


def mins(t):
    n = dt.datetime.fromisoformat(t).replace(tzinfo=UTC).astimezone(NY)
    return n.hour * 60 + n.minute - 570


def f_left(m):
    a, b = F_LEFT
    j = next((j for j in range(1, len(a)) if m <= a[j]), len(a) - 1)
    return b[j - 1] + (b[j] - b[j - 1]) * (min(m, 390) - a[j - 1]) / (a[j] - a[j - 1])


def med(v):
    v = sorted(v)
    return v[len(v) // 2]


async def daily(sym):
    from app.services.market_data import market_service as M
    b = await asyncio.wait_for(M.get_bars(sym, "1d"), 60)
    return {str(x["date"])[:10]: float(x["close"]) for x in b or [] if isinstance(x.get("close"), (int, float))}


async def falls():
    """‏H304: العقدُ الذي يربح ما لم يرتدّ المؤشّر، بقاعدةٍ جُمّدت 2026-12-30 قبل أيّ يومٍ يُحكم به: أوّلُ قراءةٍ بين 10:25 و13:45 هبطت فيها 85٪ من الشركات
    فأكثر عن افتتاحها، وحدُّه فوق السعر بـ0.85 من الحركة المتوقَّعة لما بقي (من مؤشّر الخوف أمس)، وثمنُه المقروءُ بزيادة 3$ لا يتجاوز 78$. لا شراءَ فيها."""
    print("\n== عقدُ الهبوط بثمنه المقروء (‏H304):")
    vix, idx = await daily("^VIX"), await daily("^GSPC")
    tot = []
    for day in OT.days()[-60:]:
        side, got, first = OT.sides(day), {}, None
        old = [d for d in sorted(idx) if d < day]
        for x in OT.read(day):
            if x["s"] not in ("^SPX", "SPY") or x["e"] != day or not 60 <= mins(x["t"]) <= 330 or not (z := f_base(x)):
                continue
            f, sg = z
            for g, i in ((1, 1), (-1, 4)):
                for m in F_COST:
                    if (p := f_price(x, f * (1 - g * m * sg), i)) is not None:
                        got.setdefault((x["s"], g, m), []).append(p)
            m_ = mins(x["t"]) - 15                                   # وقتُ العرض نفسِه: المزوّدُ يؤخّره ربعَ ساعة، فتُقرأ جهةُ الشركات في وقته لا بعده
            near = [(u, n) for t, u, n in side if abs(mins(t) - m_) <= 6]
            if first or x["s"] != "^SPX" or not near or not old or old[-1] not in vix or not 55 <= m_ <= 255 or 1 - near[-1][0] / near[-1][1] < F_SHARE:
                continue
            exp = .75 * vix[old[-1]] / 1600 * math.exp(-6.1 * math.log(f / idx[old[-1]])) * f_left(m_)
            K = f * (1 + F_FAR * exp)
            p = f_price(x, K, 4)
            print(f"   {day} {x['t'][11:]} هبط {1 - near[-1][0] / near[-1][1]:.0%} والحدُّ فوق السعر {100 * (K / f - 1):.2f}٪ وثمنُه {'غير متوفّر' if p is None else f'{p + F_OVER:.0f}$'} (غلاء {sg / exp:.2f})")
            if p is not None and p + F_OVER <= F_CAP:
                first = (K, p + F_OVER)
        for s in ("^SPX", "SPY"):
            o = [f"{'صعود' if g > 0 else 'هبوط'} " + " ".join(f"{m}:{med(v):.0f}({F_COST[m][g < 0]:.0f})" for m in F_COST if (v := got.get((s, g, m)))) for g in (1, -1)]
            print(day, s, "وسيطُ الثمن (والمستعمَلُ في القياس) |", " | ".join(o))
        if first and day in idx:
            r = (100.0 if idx[day] < first[0] else 0.0) - first[1] - F_FEE
            tot.append(r)
            print(f"{day}: القاعدةُ المجمَّدة {'ربحت' if r > 0 else 'خسرت'} {r:+.0f}$")
    print(f"القاعدةُ المجمَّدة: {len(tot)} يوماً" + (f"، نجح {100 * sum(r > 0 for r in tot) / len(tot):.0f}٪ و{sum(tot) / len(tot):+.1f}$ للعقد" if tot else " — لم يأتِ بعدُ يومُ هبوطٍ واسعٍ في السجلّ"))


async def main():
    import httpx
    try:
        await falls()
    except Exception as e:                                        # noqa: BLE001 — لا يُسقط ما بعده
        print("عقدُ الهبوط: تعذّر", type(e).__name__, e)
    ds = OT.days()[-6:]
    print("أيّامُ السجلّ:", len(OT.days()), "| الأخيرة:", " ".join(ds))
    if not ds:
        return
    T = defaultdict(list)
    for d in ds:
        for x in OT.read(d):
            if x["s"] in U.CORE:
                T[(x["s"], d)].append(x)
    for d in ds[-2:]:
        L = [x for (s, y), v in T.items() if y == d for x in v]
        print(f"\n== {d}: قراءات {len({x['t'][11:16] for x in L})} · رموز {len({x['s'] for x in L})} · سطور {len(L)}")
        quality(L)
    B = {}
    async with httpx.AsyncClient(timeout=20, headers={"User-Agent": "Mozilla/5.0"}) as c:
        for s in [s for s in U.CORE if s[0] != "^"]:
            r = await bars(c, s)
            if r == "429":
                print("المصدرُ طلب التمهّل — وُقف الجلب")
                break
            if r and len(r[0]) > 25:
                B[s] = r
            await asyncio.sleep(1.1)
    if not {"SPY", "QQQ"} <= set(B):
        print("شموعُ السوق غير متوفّرة")
        return
    from app.services.options_chain import _get
    q = ((((await _get("/v7/finance/options/NVDA")) or {}).get("optionChain") or {}).get("result") or [{}])[0].get("quote") or {}
    from app.services import usage_tracker as UT
    print("حصّةُ المصدر اليوم:", UT.used("yahoo"), "من", UT.limit_for("yahoo"))
    print("ما يصل مع سلسلة العقود من سعر الشركة: السعر", q.get("regularMarketPrice"), "· الافتتاح", q.get("regularMarketOpen"), "· إغلاق أمس", q.get("regularMarketPreviousClose"),
          "| افتتاحُ أوّل شمعة", round(float(B["NVDA"][1][-1][0, 0]), 2) if "NVDA" in B else "غير متوفّر")
    print("قوّةُ التراجع عند آخر إغلاق (دون 30 ليلةُ شراء):", f"{(strength(*B['SPY']) + strength(*B['QQQ'])) / 2:.0f}")
    end = max(d for ds_, A in B.values() for i, d in enumerate(ds_) if not np.isnan(A[i, 77, 3]))        # آخرُ يومٍ اكتمل: والسوقُ مفتوحٌ قائمةُ اليوم من إغلاق أمس
    G = {s: f for s, b in B.items() if s not in FUND and (f := feats(*b, end, 78))}
    # جهةُ اليوم (‏H295): حصّةُ الشركات فوق افتتاحها. متى بلغت 85٪ في جهةٍ — والصندوقان من متوسّط يومهما معها — مضى اليومُ في جهتها أكثرَ ممّا يعكس
    for d in ds[-2:]:
        Z = {s: b[1][b[0].index(d)] for s, b in B.items() if d in b[0]}
        n = max((k for k in range(78) if not np.isnan(Z["SPY"][k, 3])), default=-1) if "SPY" in Z else -1
        say = []
        for k in sorted({11, 17, 23, 35, 47, 59, n}):
            if 0 <= k <= n:
                x = [z[k, 3] > z[0, 0] for s, z in Z.items() if s not in FUND and not np.isnan(z[k, 3])]
                m = [np.sign(z[k, 3] - (z[:k + 1, 1:4].mean(1) * z[:k + 1, 4]).sum() / max(z[:k + 1, 4].sum(), 1)) for z in (Z["SPY"], Z["QQQ"])]
                w = sum(x) / max(len(x), 1)
                say.append(f"{(575 + 5 * k) // 60}:{(575 + 5 * k) % 60:02d} {100 * w:.0f}٪{' صعود' if w >= .85 and min(m) > 0 else ' هبوط' if w <= .15 and max(m) < 0 else ''}")
        print(f"الشركاتُ فوق افتتاحها يوم {d}:", " · ".join(say))
    fixed_say([x for d in ds for x in fixed(T, B, d)], ds)
    for nm, g in (("الكول", 1), ("البوت", -1)):
        z = sorted((s for s in G if g * G[s]["mix"] >= 8 and G[s]["d20"] == g), key=lambda s: abs(G[s]["day"]))
        print(f"قائمةُ {nm} للجلسة القادمة (بإغلاق {end}، الأهدأُ أوّلاً):", " · ".join(f"{s} {G[s]['c']:.2f}" for s in z[:5]) or "لا شيء")
    for i, d in enumerate(ds):
        nxt = ds[i + 1] if i + 1 < len(ds) else None
        F = {s: f for s, b in B.items() if (f := feats(*b, d))}
        a, b = F.get("SPY"), F.get("QQQ")
        if not a or not b:
            continue
        up = [np.sign(x["day"]) == g and x["vw"] == g for g in (1, -1) for x in (a, b)]
        g = 1 if up[0] and up[1] else -1 if up[2] and up[3] else 0
        print(f"\n== خطّةُ {d}: السوق {'صاعد — كول' if g > 0 else 'هابط — بوت' if g < 0 else 'مختلف — انتظار'} (‏SPY {a['day']:+.2f} · QQQ {b['day']:+.2f} من حركتهما اليوميّة)")
        z = [tilt(T, x, d) for x in ("SPY", "QQQ")]
        print("  سيولةُ العقود (كول ناقص بوت):", " · ".join("غير متوفّر" if x is None else f"{x:+.2f}" for x in z), "— يومُ انتظار" if z[0] is not None and z[0] >= .3 else "")
        for side in (g,) if g else (1, -1):
            Z = {s: f for s, f in F.items() if s not in FUND and side * f["mix"] >= 8 and f["d20"] == side}
            calm = sorted((s for s in Z if side * Z[s]["day"] > 0), key=lambda s: side * Z[s]["day"])[:2]
            busy = sorted(Z, key=lambda s: -Z[s]["rv"])[:2]
            for nm, L in (("الهادئة", calm), ("السيولة", busy)):
                for s in L:
                    w = contract(T, s, d, side)
                    head = f"  {'كول' if side > 0 else 'بوت'} · {nm} · {s} (حركتُه {Z[s]['day']:+.2f} · حجمُه ×{Z[s]['rv']:.1f})"
                    if not w:
                        print(head, "— لا عقدَ يسعه الرصيد بفارقٍ مقبول")
                        continue
                    p = path(T, s, d, side, w, nxt)
                    q = lambda v: f"{100 * (v / w['a'] - 1):+.0f}٪"    # noqa: E731,B023
                    best = max(p, key=lambda x: x[2], default=None)
                    hit = [f"+{h}٪ {next((x[0][8:] + ' ' + x[1] for x in p if x[2] >= w['a'] * (1 + h / 100)), 'لم يبلغه')}" for h in (10, 30)]
                    now, tom = [x for x in p if x[0] == d], [x for x in p if x[0] == nxt]
                    print(head, f"{w['k']:g} انتهاء {w['e'][5:]} بـ{100 * w['a']:.0f}$", f"| أعلاه {q(best[2])} ({best[0][8:]} {best[1]})" if best else "| بلا قراءةٍ بعده", "·", " · ".join(hit),
                          f"· آخرُ اليوم {q(now[-1][2])}" if now else "", f"· الغد {q(tom[0][2])} ثمّ {q(tom[-1][2])}" if tom else "")


asyncio.run(main())

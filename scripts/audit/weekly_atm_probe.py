#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها — سعرُ كول الأسبوع عند السعر في سوقٍ حيّ (‏H084): هل تقلّبُ عقد الأسبوع كتقلّب عقد الشهر، وكم فارقُه وكلفتُه بالدولار؟
لكلّ سهم: أقربُ أجلٍ بين 7 و11 يوماً وأقربُ أجلٍ إلى 31 يوماً ⇐ التقلّبُ الضمنيّ من وسط الكول والبوت عند السعر، بعدد الجلسات. لا يكتب شيئاً."""
import asyncio
import math
import statistics as st
import sys
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

sys.path.insert(0, "/app")
from app.services.options_chain import chain                       # noqa: E402

LOW = "VZ KO JNJ PG PEP MCD WMT DUK CL T CSCO SO PFE IBM AIG XOM GILD MDT MO MRK BMY USB WFC BAC C CMCSA MDLZ NEE ABT CVS COP SCHW".split()
HIGH = "INTC GM DIS NKE UBER PYPL HOOD SOFI NIO RIVN PLTR AMD NVDA TSLA AAPL AMZN GOOGL MSFT META MU SMCI COIN MSTR SPY QQQ IWM".split()
OFF = {"2026-12-25", "2027-01-01", "2027-01-18"}


def sessions(day):
    d, n = datetime.now(ZoneInfo("America/New_York")).date(), 0
    while d < day:
        d += timedelta(days=1)
        n += d.weekday() < 5 and d.isoformat() not in OFF
    return n


def cdf(x):
    return .5 * (1 + math.erf(x / math.sqrt(2)))


def bs(S, K, s, call):
    d = math.log(S / K) / s + s / 2
    c = S * cdf(d) - K * cdf(d - s)
    return c if call else c - S + K


def iv(px, S, K, n, call):
    lo, hi = .02, 4.0
    for _ in range(50):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if bs(S, K, m * math.sqrt(n / 252), call) < px else (lo, m)
    return lo


def atm(ch, n):
    S = ch.get("price")
    c, p = ({r["strike"]: r for r in ch.get(k) or [] if (r.get("bid") or 0) > 0 and (r.get("ask") or 0) > 0} for k in ("calls", "puts"))
    ks = sorted(set(c) & set(p), key=lambda k: abs(k - S)) if S else []
    if not ks or abs(ks[0] / S - 1) > .03:
        return None
    K = ks[0]
    f = K + (c[K]["bid"] + c[K]["ask"]) / 2 - (p[K]["bid"] + p[K]["ask"]) / 2       # السعرُ الآجل من تكافؤ العقدين
    v = [iv((r["bid"] + r["ask"]) / 2, f, K, n, b) for r, b in ((c[K], True), (p[K], False))]
    return {"S": S, "K": K, "iv": sum(v) / 2, "bid": c[K]["bid"], "ask": c[K]["ask"], "oi": c[K].get("oi")}


async def one(s, sem):
    async with sem:
        b = await chain(s)
        if not b or not b.get("expirations"):
            return s, None
        e = b["expirations"]
        a = min((x for x in e if 7 <= x["dte"] <= 11), key=lambda x: abs(x["dte"] - 9), default=None)
        m = min((x for x in e if 24 <= x["dte"] <= 40), key=lambda x: abs(x["dte"] - 31), default=None)
        if not a or not m:
            return s, None
        ca, cm = await chain(s, a["t"]), await chain(s, m["t"])
        x, y = (atm(c_, sessions(date.fromisoformat(z["date"]))) if c_ else None for c_, z in ((ca, a), (cm, m)))
        return s, (x, y, a["date"], m["date"]) if x and y else None


async def main():
    print("السوق الآن:", datetime.now(timezone.utc).strftime("%H:%M UTC"))
    sem = asyncio.Semaphore(4)
    rows = await asyncio.gather(*(one(s, sem) for s in LOW + HIGH))
    ok = [(s, *r) for s, r in rows if r]
    print("قُرئ", len(ok), "من", len(rows), "· لم يُقرأ:", " ".join(s for s, r in rows if not r))
    if not ok:
        return
    print("الأجلان:", ok[0][3], sessions(date.fromisoformat(ok[0][3])), "جلسات ·", ok[0][4], sessions(date.fromisoformat(ok[0][4])), "جلسة")
    print("سهم    السعر    الدرجة   عرض/طلب الكول    الفارق   تقلّب الأسبوع/الشهر   النسبة   ثمنُ العقد")
    for s, x, y, *_ in ok:
        mid = (x["bid"] + x["ask"]) / 2
        print(f"{s:5} {x['S']:8.2f} {x['K']:8.1f}  {x['bid']:6.2f}/{x['ask']:<6.2f} {(x['ask'] - x['bid']) / mid * 100:5.1f}%   {x['iv'] * 100:5.1f}/{y['iv'] * 100:<5.1f}   {x['iv'] / y['iv']:.2f}   {x['ask'] * 100:6.0f}$")
    for nm, g in (("هادئة", LOW), ("متحرّكة", HIGH)):
        q = [r for r in ok if r[0] in g]
        if q:
            sp = [(x["ask"] - x["bid"]) / (x["ask"] + x["bid"]) * 200 for _, x, *_ in q]
            print(f"{nm}: نسبةُ التقلّب وسيطُها {st.median(x['iv'] / y['iv'] for _, x, y, *_ in q):.2f} (من {min(x['iv'] / y['iv'] for _, x, y, *_ in q):.2f} إلى {max(x['iv'] / y['iv'] for _, x, y, *_ in q):.2f}) · الفارقُ وسيطُه {st.median(sp):.1f}% وأعلى ربعٍ {sorted(sp)[len(sp) * 3 // 4]:.1f}%")


asyncio.run(main())

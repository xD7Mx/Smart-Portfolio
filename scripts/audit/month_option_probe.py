#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها — كلفةُ عقود الشهر والشهرين في سوقٍ حيّ لـ121 شركةً وصندوقاً، كولاً وبوتاً، عند السعر وداخله (‏H084).
لكلّ سهم: أقربُ أجلٍ إلى 30 يوماً وأقربُ أجلٍ إلى 60 ⇐ ستّةُ عقود (عند السعر، وداخلَه بنحو 0.35 و0.80 من حركته) ⇐ نصفُ الفارق بالدولار وتقلّبُ وسطه.
يقف إن جاوز ما استُهلك اليوم من الحصّة 4,000 — فالباقي لمن يفتح التطبيق. لا يكتب شيئاً."""
import asyncio
import math
import statistics as st
import sys
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

sys.path.insert(0, "/app")
from app.services import usage_tracker as U                        # noqa: E402
from app.services.options_chain import chain                       # noqa: E402

NAMES = """AAPL ABBV ABT ACN ADBE ADP AIG AMAT AMD AMGN AMZN ARM AVGO AXP BA BABA BAC BK BKNG BLK BMY C CAT CHTR CL CMCSA COIN COP COST CRM CRWD CSCO CVS CVX DE DHR DIS DUK EMR F FDX GD GE GILD GM GOOGL GS HD HON HOOD
IBM INTC INTU ISRG JNJ JPM KLAC KO LIN LLY LMT LOW LRCX LULU MA MCD MDLZ MDT MET META MMM MO MRK MS MSFT MSTR MU NEE NFLX NIO NKE NOW NVDA ORCL PANW PEP PFE PG PLTR PM PYPL QCOM RIVN RTX SBUX SCHW SHOP SMCI SNOW SO SOFI
SPG T TGT TMO TSLA TSM TXN UBER UNH UNP UPS USB V VZ WFC WMT XOM SPY QQQ IWM""".split()
OFF = {"2026-12-25", "2027-01-01", "2027-01-18", "2027-02-15"}
TAGS = ("C0", "C35", "C80", "P0", "P35", "P80")


def sessions(day):
    d, n = datetime.now(ZoneInfo("America/New_York")).date(), 0
    while d < day:
        d += timedelta(days=1)
        n += d.weekday() < 5 and d.isoformat() not in OFF
    return n


def cdf(x):
    return .5 * (1 + math.erf(x / math.sqrt(2)))


def bs(f, k, s, call):
    d = math.log(f / k) / s + s / 2
    c = f * cdf(d) - k * cdf(d - s)
    return c if call else c - f + k


def iv(px, f, k, n, call):
    lo, hi = .02, 4.0
    for _ in range(45):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if bs(f, k, m * math.sqrt(n / 252), call) < px else (lo, m)
    return lo


def six(ch, n):
    s = ch.get("price")
    c, p = ({r["strike"]: r for r in ch.get(k) or [] if (r.get("bid") or 0) > 0 and (r.get("ask") or 0) > 0} for k in ("calls", "puts"))
    both = sorted(set(c) & set(p), key=lambda k: abs(k - s)) if s else []
    if not both or abs(both[0] / s - 1) > .04:
        return None
    k0 = both[0]
    mid = lambda r: (r["bid"] + r["ask"]) / 2                       # noqa: E731
    f = k0 + mid(c[k0]) - mid(p[k0])
    v = (iv(mid(c[k0]), f, k0, n, True) + iv(mid(p[k0]), f, k0, n, False)) / 2
    w, out = v * math.sqrt(n / 252), {}
    for tag, book, x in (("C0", c, 0), ("C35", c, -.35), ("C80", c, -.8), ("P0", p, 0), ("P35", p, .35), ("P80", p, .8)):
        k = min(book, key=lambda q: abs(q - f * math.exp(x * w)))
        if abs(math.log(k / f) / w - x) > .3:
            continue
        r = book[k]
        out[tag] = ((r["ask"] - r["bid"]) / 2, mid(r), mid(r) / max(bs(f, k, w, tag[0] == "C"), .01))
    return s, v, n, out


async def one(s, sem):
    async with sem:
        if U.used("yahoo") > 4000:
            return s, None
        b = await chain(s)
        res = []
        for want in (30, 60):
            e = min((x for x in (b or {}).get("expirations") or [] if abs(x["dte"] - want) <= 14), key=lambda x: abs(x["dte"] - want), default=None)
            c = await chain(s, e["t"]) if e else None
            res.append(six(c, sessions(date.fromisoformat(e["date"]))) if c else None)
        return s, res


async def main():
    print("السوق الآن:", datetime.now(timezone.utc).strftime("%H:%M UTC"), "· المستهلَكُ من الحصّة", U.used("yahoo"))
    sem = asyncio.Semaphore(4)
    rows = dict(await asyncio.gather(*(one(s, sem) for s in NAMES)))
    print("السهم السعر | لكلّ أجل: الجلسات:التقلّب ثمّ نصفُ الفارق بالدولار:الوسط —", " ".join(TAGS))
    agg = {}
    for s in NAMES:
        r = rows.get(s)
        if not r or not any(r):
            print("Q", s, "—")
            continue
        o = []
        for i, x in enumerate(r):
            if not x:
                o.append("—")
                continue
            o.append(f"{x[2]}:{x[1] * 100:.1f} " + " ".join(f"{x[3][t][0]:.2f}:{x[3][t][1]:.2f}" if t in x[3] else "-" for t in TAGS))
            for t, (h, m, q) in x[3].items():
                agg.setdefault((i, t), []).append((h / m, q))
        print("Q", s, f"{(r[0] or r[1])[0]:.2f}", "|", " | ".join(o))
    for (i, t), v in sorted(agg.items()):
        a = sorted(x for x, _ in v)
        print(("شهر" if i == 0 else "شهران"), t, f"نصفُ الفارق وسيطُه {st.median(a) * 100:.1f}٪ وأعلى ربعٍ {a[len(a) * 3 // 4] * 100:.1f}٪ · السعرُ إلى المحسوب بتقلّب السعر {st.median(q for _, q in v):.3f} · {len(v)} سهماً")
    print("المستهلَكُ بعده", U.used("yahoo"))


asyncio.run(main())

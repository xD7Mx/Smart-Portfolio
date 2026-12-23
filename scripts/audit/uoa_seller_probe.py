#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها (المالك 2026-12-23: «عندما كنّا نخسر كيف الطرف الآخر للعقد ربح»): هل يربح من يبيع ما يشتريه أصحابُ التنبيهات؟
  لكلّ تنبيهِ شراءٍ لأسبوعين فأقلّ: يُباع عقدُه نفسُه ويُشترى ما بعده في اتّجاهه (خسارةٌ محدودة)، ويُحسم بإغلاق السهم يومَ الانتهاء.
  ثمنُ الأوّل من التنبيه، وثمنُ الثاني محسوبٌ بتقلّب الأوّل نفسِه، ودون كلٍّ منهما فارقُ تنفيذ، وعمولةُ 2.29$ للأمر وأخرى لإغلاقه إن دخل السعر.
لا يكتب شيئاً."""
import asyncio
import math
import sys
from collections import defaultdict
from datetime import datetime, timezone

sys.path.insert(0, "/app")
from app.services import uoa as U                                   # noqa: E402
from app.services.market_data import market_service as M           # noqa: E402

FEE, SLIP = 2.29, .03


def cdf(x):
    return .5 * (1 + math.erf(x / math.sqrt(2)))


def bs(s, k, v, t, call):
    q = v * math.sqrt(t)
    d = math.log(s / k) / q + q / 2
    c = s * cdf(d) - k * cdf(d - q)
    return c if call else c - s + k


def vol(p, s, k, t, call):
    lo, hi = .03, 6.0
    if not bs(s, k, lo, t, call) < p < bs(s, k, hi, t, call):
        return None
    for _ in range(50):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if bs(s, k, m, t, call) < p else (lo, m)
    return lo


def tst(v):
    if len(v) < 4:
        return 0.0
    m = sum(v) / len(v)
    s = math.sqrt(sum((x - m) ** 2 for x in v) / (len(v) - 1))
    return m / s * math.sqrt(len(v)) if s else 0.0


async def main():
    al = [a for a in U.history() if a.get("entry") and a.get("S") and a.get("expiry") and not a["symbol"].startswith("^") and a.get("side") not in ("sell", "bid")]
    px, sem = {}, asyncio.Semaphore(4)

    async def daily(s):
        async with sem:
            try:
                px[s] = {U._bdate(b): b["close"] for b in await asyncio.wait_for(M.get_bars(s, "1d"), 25) or [] if b.get("close")}
            except Exception:                                       # noqa: BLE001
                px[s] = {}
    await asyncio.gather(*(daily(s) for s in sorted({a["symbol"] for a in al})))
    rows, why = [], defaultdict(int)
    for a in al:
        s, k, call, day = float(a["S"]), float(a["strike"]), a["type"] == "call", a["date"]
        end = px.get(a["symbol"], {}).get(a["expiry"])
        dte = (datetime.fromisoformat(a["expiry"]) - datetime.fromisoformat(day)).days
        if end is None or dte > 14:
            why["لم ينتهِ أو أبعد من أسبوعين" if end is None else "أبعد"] += 1
            continue
        t = max(dte + (.25 if a.get("src", "live") == "live" else .02), .15) / 365
        v = vol(float(a["entry"]), s, k, t, call)
        if v is None:
            why["ثمنٌ لا يُقرأ منه تقلّب"] += 1
            continue
        for w in (1.0, 2.5, 5.0):
            if not .004 <= w / s <= .04:
                continue
            k2 = k + w if call else k - w
            p2 = bs(s, k2, v, t, call)
            cr = float(a["entry"]) * (1 - SLIP) - p2 * (1 + SLIP) - .01
            if not .08 * w <= cr <= .7 * w:
                continue
            loss = min(max((end - k) if call else (k - end), 0), w)
            rows.append({"day": day, "sym": a["symbol"], "etf": a["symbol"] in U.ETFS, "call": call, "dte": dte, "prem": a.get("prem") or 0, "live": a.get("src", "live") == "live",
                         "own": a.get("own"), "otm": (k / s - 1) * (1 if call else -1), "pl": 100 * (cr - loss) - FEE - (FEE if loss else 0), "risk": 100 * (w - cr) + FEE, "w": w, "key": (day, a["symbol"], a["type"], k, a["expiry"])})
            break
    print("تنبيهاتٌ", len(al), "· أوامرُ البائع", len(rows), "· أيّام", len({r["day"] for r in rows}), "· ما استُبعد", dict(why))

    def rep(nm, v):
        seen, u = set(), []
        for r in v:                                                # العقدُ نفسُه في يومه مرّةٌ واحدة
            if r["key"] not in seen:
                seen.add(r["key"])
                u.append(r)
        if len(u) < 8:
            print(f"  {nm}: قليل ({len(u)})")
            return
        by = defaultdict(list)
        for r in u:
            by[r["day"]].append(100 * r["pl"] / r["risk"])
        d = [sum(x) / len(x) for x in by.values()]
        print(f"  {nm}: {len(u)} في {len(d)} يوماً · نجح البائع {100 * sum(r['pl'] > 0 for r in u) / len(u):.0f}% · {sum(r['pl'] for r in u) / len(u):+.1f}$ من {sum(r['risk'] for r in u) / len(u):.0f}$ · متوسّطُ الأيّام {sum(d) / len(d):+.1f}% (t {tst(d):.1f}، أخضر {sum(x > 0 for x in d)}/{len(d)})")
    for lab, f in (("الشركات", lambda r: not r["etf"]), ("الصناديق", lambda r: r["etf"])):
        for nm, g in (("كلُّها", lambda r: True), ("كولٌ اشتروه", lambda r: r["call"]), ("بوتٌ اشتروه", lambda r: not r["call"]), ("بمليونٍ فأكثر", lambda r: r["prem"] >= 1e6), ("لثلاثة أيّامٍ فأقلّ", lambda r: r["dte"] <= 3),
                      ("خارج السعر 1٪ فأكثر", lambda r: r["otm"] >= .01), ("عند السعر أو داخله", lambda r: r["otm"] < .01), ("الحيّةُ وحدها", lambda r: r["live"]), ("الماضيةُ وحدها", lambda r: not r["live"])):
            rep(f"{lab} · {nm}", [r for r in rows if f(r) and g(r)])
    print("تشغيل", datetime.now(timezone.utc).isoformat()[:16])


asyncio.run(main())

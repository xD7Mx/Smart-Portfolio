#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها — كم يدفع السوقُ فعلاً في فارق بيعٍ محدَّد الخسارة على XSP (عُشر SPX: أوروبيٌّ وتسويتُه نقد)؟

المالك 2026-12-22: «لا أريد 14 صفقة في السنة… أريد نتائج يومية وأسبوعية على الأقل». أساسُ فرضيّة H066: التقلّبُ الضمنيُّ من مؤشّرات Cboe حقيقيّ،
أمّا نسبةُ التقلّب عند السعر إليها، وميلُه، وكلفةُ الفارق (العرضُ والطلب) فتُعايَر من سلسلةٍ حقيقيّة. المصدرُ أسعارُ Cboe المتأخّرة (‏cboe_chain_probe).
يطبع نتائجَ المعايرة وحدَها، ولا يكتب شيئاً.
"""
import asyncio
import datetime as dt
import math

import httpx
import numpy as np

URL = "https://cdn.cboe.com/api/global/delayed_quotes/options/{}.json"
N = lambda x: 0.5 * (1 + math.erf(x / math.sqrt(2)))              # noqa: E731


def put(F, K, s):
    d1 = math.log(F / K) / s + s / 2
    return K * N(s - d1) - F * N(-d1)


def iv(px, F, K):
    lo, hi = 1e-4, 1.0
    if not (put(F, K, lo) < px < put(F, K, hi)):
        return None
    for _ in range(60):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if put(F, K, m) < px else (lo, m)
    return (lo + hi) / 2


def sessions(a: dt.date, b: dt.date) -> int:
    return sum(1 for i in range(1, (b - a).days + 1) if (a + dt.timedelta(days=i)).weekday() < 5 and (a + dt.timedelta(days=i)).isoformat() not in ("2026-12-25", "2027-01-01"))


async def main():
    async with httpx.AsyncClient(timeout=40, follow_redirects=True, headers={"User-Agent": "Mozilla/5.0"}) as c:
        for v in ("_VIX1D", "_VIX9D", "_VIX"):
            try:
                q = (await c.get(f"https://cdn.cboe.com/api/global/delayed_quotes/quotes/{v}.json")).json()["data"]
                print(v, q.get("current_price") or q.get("close"), q.get("last_trade_time"))
            except Exception as e:                                # noqa: BLE001
                print(v, "تعذّر", type(e).__name__)
        for sym in ("_XSP", "_SPX"):
            r = await c.get(URL.format(sym))
            if r.status_code != 200:
                print(sym, r.status_code)
                continue
            j = r.json()
            d = j["data"]
            S = d.get("current_price")
            day = dt.datetime.fromisoformat(str(d.get("last_trade_time") or j["timestamp"]).replace(" ", "T")[:19]).date()
            print(f"══ {sym} السعر {S} · وقتُ السوق {d.get('last_trade_time')} · وقتُ الملفّ {j.get('timestamp')} · عقود {len(d['options'])}")
            book: dict = {}
            for o in d["options"]:
                n = o["option"]
                root, body = n[:-15], n[-15:]
                if root not in ("XSP", "SPXW"):
                    continue
                e = dt.date(2000 + int(body[:2]), int(body[2:4]), int(body[4:6]))
                book.setdefault(e, {}).setdefault(int(body[7:]) / 1000, {})[body[6]] = (o.get("bid") or 0, o.get("ask") or 0, o.get("iv"), o.get("volume"), o.get("open_interest"))
            w = 1 if sym == "_XSP" else 5
            for e in sorted(book):
                h = sessions(day, e)
                if not 1 <= h <= 11:
                    continue
                B = {k: x for k, x in book[e].items() if "C" in x and "P" in x and x["P"][1] > 0 and x["C"][1] > 0}
                if len(B) < 8:
                    continue
                mid = lambda t: (t[0] + t[1]) / 2                 # noqa: E731
                k0 = min(B, key=lambda k: abs(mid(B[k]["C"]) - mid(B[k]["P"])))
                F = k0 + mid(B[k0]["C"]) - mid(B[k0]["P"])
                pts = []
                for k, x in B.items():
                    t = x["P"] if k <= F else (x["C"][0] + k - F, x["C"][1] + k - F)
                    s = iv(mid(t), F, k)
                    if s and x["P"][0] >= 0.05:
                        pts.append((k, s))
                atm = np.interp(F, *zip(*sorted(pts)))
                m = np.array([(math.log(k / F) / atm, s / atm) for k, s in pts if abs(math.log(k / F) / atm) <= 1.6])
                fit = np.polyfit(m[:, 0], m[:, 1], 2) if len(m) > 5 else (float("nan"),) * 3
                print(f"  {e} جلسات {h} · F {F:.2f} · σ الأفق {atm * 100:.3f}% · سنويّ {atm * math.sqrt(252 / h) * 100:.2f}% · ميل {fit[1]:+.3f} · انحناء {fit[0]:+.3f} · نقاط {len(m)}")
                row = []
                for x in (0, -0.25, -0.5, -0.75, -1.0, -1.5):
                    k = min(B, key=lambda z: abs(z - F * math.exp(x * atm)))
                    if k - w not in B:
                        continue
                    a, b = B[k]["P"], B[k - w]["P"]
                    row.append(f"{x:+.2f}σ K{k:g} ثمن {mid(a) - mid(b):.3f}/{w} تنفيذٌ فوريّ {a[0] - b[1]:+.2f} (عرض {a[0]:.2f}-{a[1]:.2f})")
                print("     " + " | ".join(row))


asyncio.run(main())

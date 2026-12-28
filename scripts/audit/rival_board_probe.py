#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها — لوحةُ المنافس نفسُها على رادارنا (المالك 2026-12-28: «مستغربٌ أنّ نمط المنافس لم نكتشفه بعد ولم نتجاوزه»).

تقريرُه لذلك اليوم: 52 صفقةً غير اعتياديّة، «وصلت» 23 منها ‎+40٪ (44٪) — ونفسُ اليوم 13 من 17 (76٪) وما بعده 10 من 35 (29٪).
هنا: تنبيهاتُنا يوماً يوماً بالمقياس نفسِه (أعلى ما بلغه العقدُ في يوم التنبيه)، ثمّ ما لا يذكره: ماذا يأخذ من باع عند ‎+40٪ وبقي معه الباقي
إلى آخر عيّنةٍ في يومه (وعقدُ اليوم إلى انتهائه)، بفرق ‎3٪ في كلّ جهة. لا يكتب شيئاً.
"""
import datetime as dt
import sys
from collections import defaultdict
from zoneinfo import ZoneInfo

sys.path.insert(0, "/app")
from app.services import uoa as U                                   # noqa: E402

NY = ZoneInfo("America/New_York")


def ny(s):
    t = dt.datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    return (t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)).astimezone(NY)


rows, seen = [], set()
for a in sorted((a for a in U.history() if a.get("src", "live") == "live" and a.get("entry") and a.get("ticks")), key=lambda a: str(a["at"])):
    t0 = ny(a["at"])
    p = [float(x[1]) for x in a["ticks"] if ny(x[0]).date() == t0.date() and ny(x[0]) > t0]
    if not p:
        continue
    e, first = a["entry"], (a["date"], a["symbol"], a["type"]) not in seen
    seen.add((a["date"], a["symbol"], a["type"]))
    pk = max(p) / e - 1
    rows.append({"d": a["date"], "z": a.get("dte") == 0, "c": a["type"] == "call", "pk": pk, "r": (.4 if pk >= .4 else p[-1] * .97 / (e * 1.03) - 1), "first": first, "h": t0.hour + t0.minute / 60,
                 "prem": a.get("prem") or 0, "voi": (a.get("vol") or 0) / max(1, a.get("oi") or 0), "etf": a["symbol"] in U.ETFS or a["symbol"].startswith("^"), "e": e, "n": len(p),
                 "far": abs(a["strike"] / a["S"] - 1) if a.get("S") and a.get("strike") else None})


def say(x):
    return "—" if not x else f"{sum(r['pk'] >= .4 for r in x)} من {len(x)} ({100 * sum(r['pk'] >= .4 for r in x) / len(x):.0f}٪) · الضعف {sum(r['pk'] >= 1 for r in x)} · من باع عند ‎+40٪: {100 * sum(r['r'] for r in x) / len(x):+.0f}٪"


by = defaultdict(list)
for r in rows:
    by[r["d"]].append(r)
print("══ لوحتُه على رادارنا: كم بلغ ‎+40٪ في يومه")
for d in sorted(by):
    x = by[d]
    print(f"{d}: الكلّ {say(x)}\n    نفسُ اليوم {say([r for r in x if r['z']])}\n    ما بعده {say([r for r in x if not r['z']])}\n    كول {say([r for r in x if r['c']])}\n    بوت {say([r for r in x if not r['c']])}")
z = [r for r in rows if r["z"]]
print("══ عقودُ اليوم نفسِه، كلُّ الأيّام:", say(z))
K = {"أوّلُ تنبيهٍ على السهم في جهته": lambda r: r["first"], "بمليون فأكثر": lambda r: r["prem"] >= 1e6, "بربع مليون فأكثر": lambda r: r["prem"] >= 2.5e5, "عشرةُ أضعاف القائم": lambda r: r["voi"] >= 10, "قبل 11": lambda r: r["h"] < 11,
     "من 11 إلى 13": lambda r: 11 <= r["h"] < 13, "بعد 13": lambda r: r["h"] >= 13, "صناديق": lambda r: r["etf"], "شركات": lambda r: not r["etf"], "كول": lambda r: r["c"], "بوت": lambda r: not r["c"],
     "ثمنُه دون 50$": lambda r: r["e"] < .5, "من 50 إلى 240$": lambda r: .5 <= r["e"] <= 2.4, "فوق 240$": lambda r: r["e"] > 2.4, "بعيدٌ دون نصفٍ بالمئة": lambda r: r["far"] is not None and r["far"] < .005}
for k, f in K.items():
    x = [r for r in z if f(r)]
    g = defaultdict(list)
    for r in x:
        g[r["d"]].append(r["r"])
    print(f"  {k}: {say(x)} · أيّامٌ رابحة {sum(sum(v) > 0 for v in g.values())} من {len(g)}")

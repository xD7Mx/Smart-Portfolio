#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها — هل يلتقط رادارُنا عقدَ المنافس قبل أن ينشره؟ (المالك 2026-12-24: «المنافس نزل عقد قبل نص ساعة كوين 101»).

لكلّ عقدٍ من عقوده: أوّلُ تنبيهٍ عندنا على العقد نفسِه ومتى كان من ساعة نشره، ورتبتُه بين تنبيهات يومه (التداولُ على القائم، والمبلغ).
ثمّ: كم عقداً مثلَه نبّهنا إليه كلَّ يوم، وماذا صنعت — فالالتقاطُ وحدَه ليس اختياراً. لا يكتب شيئاً.
"""
import datetime as dt
import sys
from collections import defaultdict
from statistics import median
from zoneinfo import ZoneInfo

sys.path.insert(0, "/app")
from app.services import uoa as U                                   # noqa: E402

NY = ZoneInfo("America/New_York")
RIVAL = [("MSTR", 80, "2026-12-22 15:45"), ("QCOM", 170, "2026-12-22 15:45"), ("COIN", 100, "2026-12-22 15:40"), ("MU", 900, "2026-12-23 09:44"), ("LRCX", 190, "2026-12-23 13:42"), ("COIN", 101, "2026-12-24 08:00")]


def when(a):
    t = dt.datetime.fromisoformat(str(a["at"]).replace("Z", "+00:00"))
    return (t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)).astimezone(NY)


def ratio(a):
    return a.get("vol", 0) / max(1, a.get("oi") or 0)


al = [a for a in U.history() if a.get("src", "live") == "live" and a.get("entry") and a["symbol"] not in U.ETFS and not a["symbol"].startswith("^")]
print("تنبيهاتٌ حيّة على الشركات:", len(al), "· الأيّام", len({a["date"] for a in al}))
for s, k, t in RIVAL:
    t0 = dt.datetime.strptime(t, "%Y-%m-%d %H:%M").replace(tzinfo=NY)
    same = sorted((a for a in al if a["symbol"] == s and a["type"] == "call" and abs(a["strike"] - k) < .01 and dt.timedelta(0) <= t0 - when(a) < dt.timedelta(days=5)), key=when)
    near = sorted((a for a in al if a["symbol"] == s and a["type"] == "call" and dt.timedelta(0) <= t0 - when(a) < dt.timedelta(days=2)), key=when)
    print(f"— {s} كول {k} نُشر {t}: على العقد نفسِه {len(same)} · كولٌ على السهم في يومين {len(near)}")
    for a in same[:3]:
        day = [x for x in al if x["date"] == a["date"] and x["type"] == "call" and .3 <= x["entry"] <= 10]
        print(f"    {when(a):%m-%d %H:%M} لأجل {a['expiry']} بـ{a['entry']} · تداول {a.get('vol')} على قائم {a.get('oi')} (×{ratio(a):.0f}، رتبتُه {1 + sum(ratio(x) > ratio(a) for x in day)} من {len(day)}) · بمبلغ {a.get('prem', 0) / 1e6:.1f} مليون (رتبتُه {1 + sum(x.get('prem', 0) > a.get('prem', 0) for x in day)})")
print("══ كولاتٌ تشبهه: ثمنُها 1 إلى 3$، تداولُها عشرون ضعفَ القائم فأكثر — ما بلغته بعد التنبيه وأين انتهت")
by = defaultdict(list)
for a in al:
    if a["type"] == "call" and 1 <= a["entry"] <= 3 and ratio(a) >= 20 and a.get("ticks"):
        p = [float(x[1]) for x in a["ticks"]][1:]
        if p:
            by[a["date"]].append((max(p) / a["entry"] - 1, p[-1] / a["entry"] - 1))
for d in sorted(by):
    z = by[d]
    print(f"  {d}: {len(z)} عقداً · بلغ ‎+30٪ {sum(x[0] >= .3 for x in z)} · وسيطُ أعلاها {100 * median(x[0] for x in z):+.0f}٪ · وسيطُ آخرها {100 * median(x[1] for x in z):+.0f}٪ · متوسّطُ آخرها {100 * sum(x[1] for x in z) / len(z):+.0f}٪")

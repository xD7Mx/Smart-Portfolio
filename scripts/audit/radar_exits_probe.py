#!/usr/bin/env python3
"""كاشفُ خروج تنبيهات الراصد — قراءةٌ فقط، لا يطلب من مصدرٍ ولا يكتب.

    docker exec sp_backend python /app/scripts/audit/radar_exits_probe.py

كلُّ تنبيهٍ حيٍّ من أيّامه المسجَّلة بأسعاره المقروءة بعده (‏ticks: أعلى الطلب وآخر صفقة، ولا تُحسب قراءةُ لحظته):
  ١ كم بلغ ‎+20٪ و‎+50٪ والضعفَ بعد التنبيه، وكم بقي بالوقف المتحرّك (يُسلَّح عند ‎+50٪، ولا ينزل عن ‎+20٪، ويترك 40٪ من القمّة)
  ٢ وما الذي فرّق الرابحَ عن الخاسر آخرَ يوم: الأجلُ والساعةُ والثمنُ وحركةُ السهم وقيمةُ التنبيه
"""
import os
import sys
import tempfile
from collections import defaultdict
from datetime import datetime, timedelta, timezone

sys.path.insert(0, "/app")
os.environ.setdefault("LASTGOOD_PATH", os.path.join(tempfile.mkdtemp(), "lastgood.json"))
from app.services import uoa as U  # noqa: E402

RY = timezone(timedelta(hours=3))


def after(a: dict) -> list[float]:
    t = datetime.fromisoformat(str(a["at"]).replace("Z", "+00:00"))
    t0 = (t if t.tzinfo else t.replace(tzinfo=timezone.utc)).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M")
    return [p for q, p in a.get("ticks") or [] if q > t0 and q[:10] == a["date"]]


def out(e: float, px: list[float], start: float = U.START, floor: float = U.FLOOR, give: float = U.GIVE) -> float:
    """نتيجةُ الوقف المتحرّك داخل يوم التنبيه — وما لم يُسلَّح يُباع بآخر قراءة."""
    hi = 0.0
    for p in px:
        stop = max(e * (1 + floor), hi * (1 - give)) if hi >= e * (1 + start) else None
        if stop is not None and p <= stop:
            return p / e - 1
        hi = max(hi, p)
    return px[-1] / e - 1


rows = []
for a in U.history():
    if a.get("src", "live") != "live" or not a.get("entry") or not a.get("at"):
        continue
    if px := after(a):
        rows.append((a["date"], a["type"], a["symbol"], a.get("dte"), a["entry"], max(px) / a["entry"] - 1, out(a["entry"], px), a.get("mv"), a.get("prem") or 0,
                     datetime.fromisoformat(str(a["at"]).replace("Z", "+00:00")).astimezone(timezone.utc).strftime("%H"), len(px)))
pc = lambda v: f"{100 * sum(v) / len(v):.0f}٪"      # noqa: E731


def line(w: list) -> str:
    r = [x[6] for x in w]
    return (f"{len(w)} · بلغ ‎+20 {pc([x[5] >= .2 for x in w])} · ‎+50 {pc([x[5] >= .5 for x in w])} · الضعف {pc([x[5] >= 1 for x in w])} · "
            f"بالوقف: رابحة {pc([v > 0 for v in r])} متوسّط {100 * sum(r) / len(r):+.0f}٪")


print("١ كلُّ يوم (الأسعارُ متأخّرةٌ ربعَ ساعة، وقراءةٌ كلَّ عشر دقائق إلى ثلاثين):")
days = sorted({x[0] for x in rows})
for d in days:
    for k, nm in (("call", "شراء"), ("put", "بيع")):
        if w := [x for x in rows if x[0] == d and x[1] == k]:
            print(f"  {d} {nm} {line(w)}")
D = days[-1]
print(f"٢ {D}: بيعٌ ثمّ شراء")
CUTS = [("مؤشّر", lambda x: x[2] in U.ETFS or x[2].startswith("^")), ("شركة", lambda x: not (x[2] in U.ETFS or x[2].startswith("^"))),
        ("ليومها", lambda x: x[3] == 0), ("للغد", lambda x: x[3] == 1), ("2–14 يوماً", lambda x: (x[3] or 0) >= 2),
        ("حتى 212$", lambda x: 20 <= 100 * x[4] <= 212), ("سهمُها معها", lambda x: x[7] is not None and (x[7] > 0) == (x[1] == "call") and x[7] != 0),
        ("سهمُها ضدّها", lambda x: x[7] is not None and (x[7] < 0) == (x[1] == "call") and x[7] != 0), ("بمليونٍ فأكثر", lambda x: x[8] >= 1e6)]
for k, nm in (("put", "بيع"), ("call", "شراء")):
    w0 = [x for x in rows if x[0] == D and x[1] == k]
    for lab, f in CUTS + [(f"ساعة {h} UTC", lambda x, h=h: x[9] == h) for h in sorted({x[9] for x in w0})]:
        if w := [x for x in w0 if f(x)]:
            print(f"  {nm} · {lab}: {line(w)}")
by = defaultdict(list)
for x in rows:
    if x[0] == D and x[1] == "put" and x[5] >= 1:
        by[x[2]].append(x)
print("  ما بلغ الضعف من البيع:", " · ".join(f"{s} {len(v)} (أعلاه {100 * max(q[5] for q in v):+.0f}٪، بقي {100 * max(q[6] for q in v):+.0f}٪)" for s, v in sorted(by.items(), key=lambda z: -len(z[1]))[:14]))

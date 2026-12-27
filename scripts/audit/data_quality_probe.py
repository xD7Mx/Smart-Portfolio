#!/usr/bin/env python3
"""جردُ جودة بيانات السوق على الخادم — قارئٌ فقط، أعدادٌ ونسبٌ لبيانات السوق وحدها، ولا شيءَ من حساب أحد.

    docker exec sp_backend python /app/scripts/audit/data_quality_probe.py      (مهمّةُ ‏ops: ‏probe)

مادّةُ «تقرير الجودة» (المالك 2026-12-27: «إنشاء تقرير يوضّح اقتراحاتك وملاحظاتك لرفع جودة التطبيق ودقّة بياناته»):
كم شركةً بلا قيمةٍ عادلة، وكم قائمةً قديمة، وأين تتطرّف القيمُ عن السعر، وما يقوله سجلُّ التحقّق بالزمن حتى اليوم.
"""
import collections
import datetime as dt
import statistics as st
import sys

sys.path.insert(0, "/app")
from app.services import engine_ledger as EL  # noqa: E402
from app.services.market_screener import get_cached_screener  # noqa: E402

num = lambda v: isinstance(v, (int, float)) and v == v  # noqa: E731
rows = get_cached_screener() or []
n = len(rows)
print(f"الشركات في جدول السوق: {n}")
if not n:
    sys.exit(1)
miss = lambda k: sum(1 for r in rows if not num(r.get(k)))  # noqa: E731
print("بلا قيمة:", {k: miss(k) for k in ("price", "change_pct", "fair_value", "finance_score", "dividend_yield", "analyst_target", "pe", "pb", "stmt_age_days")})
fv = [r for r in rows if num(r.get("fair_value")) and num(r.get("price")) and r["price"] > 0]
gap = [r["fair_value"] / r["price"] - 1 for r in fv]
print("الثقةُ بالقيمة العادلة:", dict(collections.Counter(str(r.get("fair_value_conf")) for r in fv)))
q = sorted(gap)
print(f"بُعدُ العادل عن السعر: وسيط {st.median(gap) * 100:+.1f}% · ربعان {q[len(q) // 4] * 100:+.0f}%..{q[3 * len(q) // 4] * 100:+.0f}% · فوق +60%: {sum(g > .6 for g in gap)} · دون −40%: {sum(g < -.4 for g in gap)}")
ages = [r["stmt_age_days"] for r in rows if num(r.get("stmt_age_days"))]
if ages:
    print(f"عمرُ القوائم: وسيط {st.median(ages):.0f} يوماً · فوق 135 يوماً: {sum(a > 135 for a in ages)} · فوق 270: {sum(a > 270 for a in ages)}")
at = [(r["fair_value"], r["analyst_target"]) for r in fv if num(r.get("analyst_target")) and r["analyst_target"] > 0]
if at:
    d = [abs(a / b - 1) for a, b in at]
    print(f"مقابل أهداف المحلّلين ({len(at)} شركة): وسيطُ الفرق {st.median(d) * 100:.0f}% · فرقٌ فوق 40%: {sum(x > .4 for x in d)}")
by = collections.defaultdict(lambda: [0, 0])
for r in rows:
    by[str(r.get("sector"))][0] += 1
    by[str(r.get("sector"))][1] += num(r.get("fair_value"))
print("قطاعاتٌ تنقصها القيمةُ العادلة:", {k: f"{a - b} من {a}" for k, (a, b) in sorted(by.items(), key=lambda x: x[1][1] - x[1][0]) if a - b} or "لا شيء")
led = EL.load()
days = sorted({r["d"] for r in led})
print(f"سجلُّ التحقّق: {len(days)} يوماً" + (f" · {days[0]} ← {days[-1]} · {len(led)} صفّاً" if days else ""))
EL.HORIZONS = (30, 60, 75, 90)
for h, r in EL.outcomes(led).items():
    print(f"  بعد {h} يوماً:", r["all"], "| بالثقة", {k: (v["n"], v["hit"], v["rank_corr"]) for k, v in r["by_conf"].items()})
if days:
    gaps = [(dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days for a, b in zip(days, days[1:])]
    print("  أطولُ انقطاعٍ في التسجيل:", max(gaps or [0]), "يوماً")

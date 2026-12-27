#!/usr/bin/env python3
"""الشركاتُ التي يحسب التطبيقُ لها على قوائمَ قديمة، والتي بلا درجةٍ أو سعرٍ عادل — قارئٌ فقط، بياناتُ سوقٍ عامّة وحدها.

    docker exec sp_backend python /app/scripts/audit/stale_statements_probe.py      (مهمّةُ ‏ops: ‏probe)
"""
import collections
import sys

sys.path.insert(0, "/app")
from app.services.market_screener import get_cached_screener  # noqa: E402

num = lambda v: isinstance(v, (int, float)) and v == v  # noqa: E731
rows = get_cached_screener() or []
print("مفاتيحُ الصفّ:", " ".join(sorted({k for r in rows for k in r})))
f = lambda r: f"{r.get('symbol')} {str(r.get('name') or r.get('name_ar'))[:22]} · {str(r.get('sector'))[:18]} · {r.get('stmt_age_days')}ي · عادل {r.get('fair_value')} ({r.get('fair_value_conf')}) · درجة {r.get('finance_score')} · سعر {r.get('price')}"  # noqa: E731
old = sorted((r for r in rows if num(r.get("stmt_age_days")) and r["stmt_age_days"] > 135), key=lambda r: -r["stmt_age_days"])
print(f"قوائمُ أقدمُ من 135 يوماً: {len(old)}")
for r in old:
    print("  ", f(r))
none = [r for r in rows if not num(r.get("stmt_age_days"))]
print(f"بلا تاريخ قوائم: {len(none)}")
for r in none:
    print("  ", f(r))
ns = [r for r in rows if not num(r.get("finance_score"))]
print(f"بلا درجة: {len(ns)} · بالقطاع", dict(collections.Counter(str(r.get("sector")) for r in ns)))
print("  منها بقوائمَ حديثة:", [r.get("symbol") for r in ns if num(r.get("stmt_age_days")) and r["stmt_age_days"] <= 135])
rec = [r for r in ns if num(r.get("stmt_age_days")) and r["stmt_age_days"] <= 135]
print("  أسبابُها:", dict(collections.Counter("خطٌّ أحمر" if r.get("red_lines") else str(r.get("quality_basis") or r.get("quality_coverage") or "بلا سبب") for r in rec)))
print("  مثال:", [(r.get("symbol"), r.get("red_lines"), r.get("quality_basis"), r.get("quality_coverage")) for r in rec[:4]])
cal = [r for r in rows if num(r.get("fair_value"))]
print("معايرةُ العادل:", dict(collections.Counter(str(r.get("fair_value_calibration_note"))[:60] for r in cal).most_common(5)))
nf = [r for r in rows if not num(r.get("fair_value"))]
print(f"بلا سعرٍ عادل: {len(nf)}")
for r in nf:
    print("  ", f(r))

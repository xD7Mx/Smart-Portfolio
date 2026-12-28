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

# ‏D1203: عمرُ القوائم من كلّ مصدرٍ يعرفه التطبيق — فلا يُحجب رقمٌ بُني على أحدثَ ممّا يقوله ملفُّ «تداول» وحده
from datetime import date  # noqa: E402

from app.services import lastgood  # noqa: E402
from app.services import tadawul_xbrl as X  # noqa: E402

held = set()
try:
    import asyncio

    from sqlalchemy import select

    from app.core.database import AsyncSessionLocal
    from app.models.portfolio import Company

    async def _own():
        async with AsyncSessionLocal() as db:
            return {str(s).replace(".SR", "") for s in (await db.execute(select(Company.symbol))).scalars().all()}
    held = asyncio.run(_own())
except Exception as e:                                             # noqa: BLE001
    print("قائمةُ الشركات المتابَعة لم تُقرأ:", type(e).__name__)
new = lambda ps: max((str(p.get("as_of") or "")[:10] for p in ps or [] if p.get("as_of")), default="—")  # noqa: E731
print("── التاريخُ من كلّ مصدر (ما جاوز 200 يوم في الصفّ أو بلا تاريخ):")
hit = 0
for r in sorted((r for r in rows if not num(r.get("stmt_age_days")) or r["stmt_age_days"] > 200), key=lambda r: r.get("stmt_age_days") or 0):
    s = str(r["symbol"]).replace(".SR", "")
    a = lastgood.load(f"analysis:{s}.SR") or {}
    pv = a.get("governance_provenance") or {}
    src = {"ربعي": new(X.for_symbol(s, "quarterly")), "سنوي": new(X.for_symbol(s, "annual")), "الدرجة": str(pv.get("تاريخ الأرقام"))[:10], "العادل": str(a.get("fair_value_asof"))[:10]}
    top = max((v for v in src.values() if v[:2] == "20"), default="")
    if not top:
        print("  ", s, str(r.get("name") or r.get("name_ar"))[:20], "· بلا تاريخٍ في أيّ مصدر", src, f"درجة {r.get('finance_score')} عادل {r.get('fair_value')}")
        continue
    age = (date.today() - date.fromisoformat(top)).days
    shown = num(r.get("finance_score")) or num(r.get("fair_value"))
    hit += bool(shown and age > 270)
    print("  ", s, str(r.get("name") or r.get("name_ar"))[:20], f"· الصفّ {r.get('stmt_age_days')}ي · الأحدث {top} ({age}ي)", src, "· معروض" if shown else "· بلا رقم", f"درجة {r.get('finance_score')} عادل {r.get('fair_value')}", "· متابَعة" if s in held else "")
print("يُحجب بالأحدث من المصادر كلّها:", hit)
hid = [r for r in rows if r.get("stmt_old")]
print(f"D1203 محجوبةٌ في السوق: {len(hid)} ·", " ".join(sorted(str(r.get("symbol")) for r in hid)))
print("سليم ✔" if not hit and all(r.get("fair_value") is None and r.get("finance_score") is None for r in hid) else "✘ رقمٌ معروضٌ على قوائمَ قديمة")

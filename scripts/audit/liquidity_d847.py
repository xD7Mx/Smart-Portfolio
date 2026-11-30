#!/usr/bin/env python3
"""حارسُ D847 — إدارةُ السيولة (المالك 2026-11-30): «اجعل الشركةَ قابلةً للضغط لتفتح صفحتَها» و«الدفعات: يقسم الإجماليَّ على 5 أو 4 أو 3 أو 2
أو كلّها — حسبتُها بالحاسبة فطلع الرقمُ أقلَّ بكثير».
  ١ الدفعةُ = إجماليُّ الخطّة كاملةً (ما تُوظّفه «كل السيولة») ÷ N — لا السيولةُ كلُّها ÷ N؛ والأزرارُ «على 5 · 4 · 3 · 2» والمعادلةُ ظاهرة.
  ٢ اسمُ الشركة وشعارُها رابطٌ إلى صفحتها.

    python3 scripts/audit/liquidity_d847.py
"""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
src = (ROOT / "frontend/src/components/portfolio/LiquidityTab.tsx").read_text(encoding="utf-8")
fail = 0


def check(ok, label):
    global fail
    fail |= not ok
    print(f"{'PASS' if ok else 'FAIL'} {label}")


check("const planTotal = fullPlan.spent + fullPlan.fees;" in src and ": planTotal / Math.max(1, prefs.n);" in src
      and ": cash / Math.max(1, prefs.n)" not in src and "[5, 4, 3, 2].map" in src and 'data-role="liq-tranche"' in src and "1/{k}" not in src,
      "١ الدفعةُ إجماليُّ الخطّة ÷ N (لا السيولةُ ÷ N)، والأزرارُ «على 5 · 4 · 3 · 2» والمعادلةُ ظاهرة")
check('<Link to={`/portfolio/${r.company_id}`}' in src and 'data-role="liq-co"' in src,
      "٢ الشركةُ في إدارة السيولة رابطٌ إلى صفحتها")
print("\nالنتيجة:", "نظيف ✔" if not fail else "عطب ✖")
sys.exit(fail)

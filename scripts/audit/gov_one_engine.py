"""محرّكُ حوكمةٍ واحدٌ في التطبيق كلِّه — حارسُ D149.

## القاعدة المعتمدة

**المحرّكُ الأصليّ** (‏`scores._finance_score_from_periods`) هو مصدرُ درجة
الحوكمة في كلّ قسم: بطاقةُ الحوكمة · صفحةُ الشركة · قسمُ السوق · جدولُ
القوائم. فدرجةُ الشركة الواحدة لا تختلف باختلاف الشاشة.

وستُّ إشاراتِه كلٌّ منها **سطرٌ يراه المستثمر في الجدول نفسِه**، فالرقمُ
مفسَّرٌ بما تحته لا مستقلٌّ عنه.

## العطب الذي يمنعه

كان التحليلُ يستبدل ركنَ الجودة بدرجة «المواصفة» بعد حسابه، والبطاقةُ
لا تفعل — فخرجت الشركةُ الواحدة بقوائمها نفسِها بدرجتين: ‎67 في البطاقة
و‎74 في صفحة الشركة. وكان يستبدل الدرجةَ المتعذّرةَ بـ‎50، ورقمٌ لم يُقَس
يُعرض كأنه قياسٌ أسوأُ من فراغٍ معلَن.

والفحصُ **سلوكيّ**: يُشغَّل المحرّكان على الشركة نفسِها بمسبارٍ يقوم مقام
السوق، وتُقارَن الدرجتان — لا تُقرأ الشيفرة.

    python scripts/audit/gov_one_engine.py
"""

from __future__ import annotations

import asyncio
import os
import sys
import types

# ══ فحصٌ لا يكتب في بيانات المالك ══
# هذا السكربتُ يشغّل مسارَ التحليل كاملاً، وهو يحفظ ما يقرؤه في
# `lastgood` و`storage` — فكان يلوّث ملفَّ تشغيلٍ متتبَّعاً في المستودع
# ويمنع بناءَ الحزمة. وسكربتُ فحصٍ يغيّر حالةً ليس فحصاً.
# فيُوجَّه إلى مجلّدٍ مؤقّت **قبل أيّ استيراد** — لأنّ الوحداتِ تقرأ
# المسارَ عند تحميلها لا عند استعمالها.
import tempfile as _tf
_SANDBOX = _tf.mkdtemp(prefix="sp-audit-")
os.environ["LASTGOOD_PATH"] = os.path.join(_SANDBOX, "lastgood.json")
os.environ["SP_STATE_DIR"] = _SANDBOX

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(os.path.dirname(_HERE))
for _p in ("/app", os.path.join(_ROOT, "backend"), _ROOT, _HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

SECTOR = "الاتصالات"


# ‏D1203: القوائمُ هنا حديثةٌ بتاريخ اليوم — وما جاوز تسعةَ أشهرٍ حالةٌ وحدَها (9005) لأنّ درجتَه تُحجب في الشاشات كلّها
def _rows(n: int = 5, ni: float = 1e9, back: int = 80) -> list[dict]:
    from datetime import date, timedelta
    end = [date.today() - timedelta(days=back + 365 * (n - 1 - k)) for k in range(n)]
    return [{"year": end[k].year, "as_of": end[k].isoformat(), "revenue": 9e9, "net_income": ni,
             "equity": 1e10, "eps": 3.0, "operating_cash_flow": 1.2e9,
             "capex": -2e8, "depreciation": 2e8, "total_debt": 1e9,
             "ending_cash": 5e8, "shares_outstanding": 3.3e8,
             "operating_income": 1.3e9, "total_assets": 1.4e10,
             "dividends_paid": -3e8, "total_liabilities": 4e9,
             "interest_expense": 5e7} for k in range(n)]


# حالاتٌ تغطّي المسارات: كاملةٌ · قصيرةُ التاريخ · خاسرةٌ · بلا قوائم
CASES = {"9001.SR": _rows(5), "9002.SR": _rows(2),
         "9003.SR": _rows(5, -4e8), "9004.SR": [], "9005.SR": _rows(5, back=400)}


def _stub() -> None:
    mod = types.ModuleType("app.services.market_data")

    class MS:
        async def get_financials(self, t, allow_supplement=False):
            return {"periods": CASES.get(t, [])}

        async def get_company_info(self, t):
            return {"name": "شركةُ فحص", "sector": SECTOR, "beta": 1.0,
                    "target_mean_price": 80.0, "current_price": 60.0,
                    "pe_ratio": 14, "price_to_book": 2}

        async def get_price(self, t):
            return {"price": 60.0, "change_pct": 0.0}

        async def get_history(self, *a, **k):
            return []

    mod.market_service = MS()
    sys.modules["app.services.market_data"] = mod


def main() -> int:
    _stub()
    from app.services.governance_engine import evaluate_company
    from app.services.statement_freshness import analyze_company   # ‏D1203: التحليلُ كما يُعرض
    from app.services import cache

    rows, bad, old_ok = [], [], []

    # ‏D640: المصدرُ الأصليّ صار `governed_finance_score` — الدرجةُ بخطوطها الحمراء، تقرؤه البطاقةُ والصفحةُ والجدول
    from app.services.scores import governed_finance_score

    async def run():
        for sym in CASES:
            cache.clear()
            card = await evaluate_company(sym, sector=SECTOR)
            cache.clear()
            page = await analyze_company(sym, "شركةُ فحص")
            c = (card or {}).get("overall")
            a = ((page or {}).get("financial") or {}).get("score")
            # المصدرُ الأصليُّ مباشرةً — هو ما يقرؤه قسمُ السوق وجدولُ
            # القوائم عبر `/financials`. فتُقارَن الثلاثةُ بأصلها لا
            # بعضُها ببعض: تطابقٌ على رقمٍ خاطئ تطابقٌ أيضاً.
            src = (governed_finance_score(CASES[sym], sym)[0]
                   if CASES[sym] else None)
            if sym == "9005.SR":                                  # ‏D1203: للمصدر درجةٌ، والشاشتان تحجبانها معاً
                old_ok.append(src is not None and c is None and a is None)
                continue
            rows.append((sym, c, a, src))
            if not (c == a == src):
                bad.append(sym)

    asyncio.run(run())

    print("═" * 60)
    print("  محرّكٌ واحد — البطاقةُ · صفحةُ الشركة · قسمُ السوق")
    print("═" * 60)
    print(f"  {'الرمز':10} {'البطاقة':>8} {'الصفحة':>8} {'السوق':>8}")
    for sym, c, a, src in rows:
        print(f"  {sym:10} {str(c):>8} {str(a):>8} {str(src):>8}   "
              f"{'✔' if c == a == src else '✖ مختلفة'}")

    # ولا خمسينَ مختلَقة: الشركةُ بلا قوائم تُعاد عدماً لا وسطاً
    empty = [a for s, _c, a, _s in rows if s == "9004.SR"]
    no_fake = empty and empty[0] is None
    print(f"\n  بلا قوائم → {empty[0] if empty else '—'} "
          f"({'عدمٌ معلَن' if no_fake else 'رقمٌ مختلَق'})")

    print(f"  قوائمُ أقدمُ من تسعة أشهر → {'محجوبةٌ في البطاقة والصفحة معاً' if old_ok == [True] else '✖ معروضة'}")
    ok = not bad and no_fake and old_ok == [True]
    print("═" * 60)
    print("  ✔ درجةٌ واحدةٌ لا تختلف باختلاف الشاشة." if ok
          else f"  ✖ اختلفت في {len(bad)}: {bad}"
          if bad else "  ✖ رقمٌ مختلَقٌ عند غياب القوائم")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

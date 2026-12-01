#!/usr/bin/env python3
"""حارسُ D717 · D718 — ملاحظاتُ المالك (2026-10-14) على الرسم والتقرير والمحفظة.

  · ‏D717 «المستوياتُ جعلتَها منقّطة — خلّها خطّاً متّصلاً»: مستوياتُ فيبوناتشي في D7M كلُّها متّصلة (كانت العاديّةُ متقطّعةً منذ D713).
  · ‏D717 «الشموعُ في تقرير المحفظة لتاسي فقط — احذف شموعَ الربح»: لا شموعَ لصافي الربح. (وشموعُ تاسي الشهريّةُ لخمس سنواتٍ التي
    بُنيت يومَها نسخها أمرُ المالك ‏D863: رسمُ تاسي هو رسمُ قسم الأبحاث — يقيسه ‎ui_d711.mjs‎ في المتصفّح و‎report_tasi_d863.py‎.)
  · ‏D718 «أيقونةُ مطابقة كشف الوسيط احذفها — مكرّرةٌ بلا قيمةٍ مضافة»: لا زرَّ ولا نافذةَ في المحفظة.

    python3 scripts/audit/owner_notes_d717.py
"""
import ast, datetime, pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]
fail = 0


def check(ok, label, det=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {det}" if det else ""))


def visible(path):
    s = (ROOT / path).read_text(encoding="utf-8")
    s = re.sub(r"\{/\*.*?\*/\}", "", s, flags=re.S)
    s = re.sub(r"/\*.*?\*/", "", s, flags=re.S)
    return re.sub(r"(?m)^\s*//.*$", "", s)


nc = visible("frontend/src/components/analysis/NativeChart.tsx")
fib = nc[nc.index("for (const l of fib.lines)"):nc.index("const zoneList")]
check("lineStyle: 0" in fib and "lineStyle: gold ? 0 : 2" not in fib and not re.search(r"lineStyle:\s*[^0\s,}]", fib),
      "١ مستوياتُ فيبوناتشي كلُّها خطٌّ متّصل — والذهبيّةُ تتميّز بلونها لا بنقطها")

src = (ROOT / "backend/app/api/v1/endpoints/reports.py").read_text(encoding="utf-8")
check("def profit_candles" not in src and "_profit_candles" not in src and '"candles":' not in src and "tasi_weekly" not in src,
      "٢ تقريرُ المحفظة لا يبني شموعَ صافي الربح ولا تاسي المحاذيَ لها")
# ‏D863 (المالك 2026-12-01): «مؤشّرُ تاسي في تقارير المحفظة — الأسبوعيّ والشهريّ والبقيّة — استبدله بمؤشّر تاسي الموجود في قسم الأبحاث»:
# أمرُ المالك اللاحق ينسخ شموعَ D717 الشهريّة — فلا تُبنى عند الإنشاء ولا تُرسل عند القراءة، والرسمُ رسمُ ورقة قسم الأبحاث (‏report_tasi_d863.py)
check("def tasi_monthly" not in src and "_tasi_candles(" not in src and '"tasi_candles":' not in src and 'data.pop("tasi_candles", None)' in src,
      "٣ ‏D863: لا شموعَ تاسي شهريّةً تُبنى مع التقرير، والمخزَّنةُ في القديم لا تُرسل — أمرُ المالك اللاحق")
rd = visible("frontend/src/components/reports/ReportDocument.tsx")
check("data.candles" not in rd and "data.tasi_candles" not in rd and "data.tasi_chart?.svg &&" in rd and "مؤشّرُ تاسي" in rd,
      "٦ والورقةُ ترسم تاسي وحده برسم قسم الأبحاث، ولو حمل تقريرٌ مؤرشَفٌ شموعَ الربح أو الشموعَ الشهريّة")
# ‏D717 (المالك): «لا تضع تبريراً بجانب كلمة مؤشّر تاسي — اجعل الرسمَ من الأسفل يوضّح ذلك، هنا قوّةُ التصميم»
crd = visible("frontend/src/components/reports/CompanyReportDocument.tsx")
titles = re.findall(r'<ReportCandles[^>]*?title="([^"]*)"', rd + crd, flags=re.S)
check(titles and all("—" not in t and "شموع" not in t for t in titles),
      "٦ب والعنوانُ اسمٌ وحده بلا شرحٍ بجانبه — السنواتُ والأشهرُ أسفلَ الرسم تقول المدّة", " · ".join(titles))
rc = visible("frontend/src/components/reports/ReportCandles.tsx")
check('data-role="year-label"' in rc and 'data-role="year-sep"' in rc and 'data-role="report-band"' in rc,
      "٧ والمكوِّنُ يسمّي السنواتِ ويفصلها، ويظلّل الفترةَ على شموعها")

pp = visible("frontend/src/pages/PortfolioPage.tsx")
check("كشف الوسيط" not in pp and "ReconcileModal" not in pp and "reconOpen" not in pp,
      "٨ ‏D718: لا أيقونةَ ولا نافذةَ لمطابقة كشف الوسيط في المحفظة — بأمر المالك: مكرّرةٌ بلا قيمةٍ مضافة")
# ‏D723 (المالك): «ميزانُ الخبراء ميزةٌ قديمةٌ عفا عنها الزمن، ولا تحاكي تصميمَ تطبيقنا ولا هويّته» — كان يعرض «ما خفض الدرجة» من
# محرّكٍ آخر (‏EV/EBITDA · اتّجاهُ السعر · تخفيفُ الوحدات) لرقمٍ لم يُحسب منها (‏D720)
gp = visible("frontend/src/pages/GovernancePage.tsx")
fe_all = "".join(f.read_text(encoding="utf-8") for f in (ROOT / "frontend/src").rglob("*.tsx"))
check(not (ROOT / "frontend/src/components/governance/GovernanceV2Modal.tsx").exists() and "GovernanceV2Modal" not in fe_all
      and "ميزان خبراء الحوكمة" not in gp and "onOpenV2" not in gp,
      "٩ ‏D723: لا نافذةَ «ميزان الخبراء» ولا زرَّها — ميزةٌ قديمةٌ لا تحاكي هويّةَ التطبيق، وأسبابُها من محرّكٍ آخر")
# ‏D726 (المالك 2026-11-14): «فحصُ السلامة مزعجٌ يأتي إنذاراً ويجعل الشكلَ قبيحاً — مكانُه الخفاء، وضمانُ البنية عملُك»
check("فحص سلامة لم يمرّ" not in pp and "portfolio-integrity" not in pp,
      "١٠ ‏D726: لا شريطَ «فحص السلامة» في المحفظة — الفحصُ في الخلفية، وأصلُ إنذاره الأخير عُولج (‏D725)")
print("\nالنتيجة:", "نظيف ✔" if not fail else "عطب ✖")
sys.exit(fail)

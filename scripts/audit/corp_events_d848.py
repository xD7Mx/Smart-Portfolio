#!/usr/bin/env python3
"""حارسُ D848 — أحداثُ الشركة (المالك 2026-11-30): «أيقونةٌ داخل الرسم البيانيّ… تقسيم، منحة، توزيع — مثل تريدينج فيو… أو خارجَ الرسم في
الصفّ الأوّل للشركة: أضغطها ويطلع جميعُ ما يؤثّر على نزول السهم أو طلوعه».
  ١ الخادمُ يجمع من مصادر التطبيق وحدها (إفصاحاتُ رأس المال · التوزيعاتُ الفعلية · الجوهريّة) — والمنحةُ التي عنوانُها تجزئةٌ «تقسيم»،
    والمعلَنُ غيرُ النافذ يُعلَّم، وما لم يتوفّر يُسمّى ولا يُملأ.
  ٢ زرُّ «أحداث الشركة» في الصفّ الأوّل للأسهم وحدها (لا المؤشّرات ولا العقود)، وقائمتُه بمرشّحاتٍ وتاريخٍ ورابط الإفصاح.
  ٣ الرسمُ يضع حرفَ الحدث على شمعة يومه من المصدر نفسِه — المنفَّذُ وحده، ومع علامات D7M لا بدلَها.

    python3 scripts/audit/corp_events_d848.py
"""
import os
import pathlib
import sys
import tempfile

_SB = tempfile.mkdtemp(prefix="sp_d848_")
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
os.environ["SP_STATE_DIR"] = _SB
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
fail = 0


def check(ok, label):
    global fail
    fail |= not ok
    print(f"{'PASS' if ok else 'FAIL'} {label}")


from app.services import corp_events as CE  # noqa: E402

div = CE.dividends({"history": [{"date": "2024-05-02", "year": 2024, "amount": 0.5}], "ex_date": "2099-01-01"})
check(len(div) == 2 and div[0]["k"] == "dividend" and div[0]["amount"] == 0.5 and div[0]["done"] and div[1].get("upcoming") and not div[1]["done"],
      "١ التوزيعاتُ الفعلية بمبلغها وتاريخها، والأحقّيةُ القادمة معلَّمةٌ غيرَ منفَّذة")
from app.services import capital_events as CAP  # noqa: E402
_orig = CAP._store
CAP._store = lambda: {"1234": {"h": "2026-11-01", "ev": [
    {"k": "bonus", "d": "2025-03-01", "t": "Board recommends stock split of the company's shares"},
    {"k": "bonus", "d": "2025-06-01", "t": "Results of the Extraordinary General Assembly approving bonus shares"},
    {"k": "reduction", "d": "2024-01-10", "t": "Capital reduction"}]}}
cap = CE.capital("1234.SR")
CAP._store = _orig
ks = {c["d"]: c for c in cap}
# ‏D983 (المالك 2026-12-08: «التجزئةُ باسم تجزئة وبجانبها معاملُها»): التوصيةُ (03-01) ونتائجُ الجمعية (06-01) عمليّةٌ واحدةٌ نافذةٌ بتاريخ إقرارها
# ومرحلتَيها — اسمُها «تجزئة» (والعنوانُ تجزئة) — والتخفيضُ حرفُه (‏S · D854)، ولا عنوانَ إنجليزيّ
check(len(cap) == 2 and ks["2025-06-01"]["k"] == "split" and ks["2025-06-01"]["label"] == "تجزئة" and ks["2025-06-01"]["done"]
      and [x["s"] for x in ks["2025-06-01"]["steps"]] == ["توصيةُ مجلس الإدارة", "إقرارُ الجمعية"] and ks["2024-01-10"]["letter"] == "S"
      and not any("Board" in c["title"] or "Results" in c["title"] for c in cap),
      "١ التوصيةُ ونتائجُ الجمعية حدثٌ واحدٌ «تجزئة» بمرحلتَيه (‏D983)، والتخفيضُ حرفُه (‏S · D854) — ولا عنوانَ إنجليزيّ")
mat = CE.material({"events": [{"date": "2025-02-02", "kind_ar": "قضاء", "negative": True, "title": "x", "url": "u"}, {"title": "بلا تاريخ"}]})
check(len(mat) == 1 and mat[0]["negative"] and mat[0]["letter"] is None, "١ الجوهريّةُ في القائمة بلا حرفٍ على الرسم، والسلبيّةُ معلَّمة")
src = (ROOT / "backend/app/services/corp_events.py").read_text(encoding="utf-8")
check('missing.append("التوزيعات")' in src and 'missing.append("أحداث رأس المال")' in src and "lastgood.save" not in src,
      "١ ما لم يتوفّر مصدرُه يُسمّى — والعرضُ لا يكتب شيئاً")
api = (ROOT / "backend/app/api/v1/endpoints/market.py").read_text(encoding="utf-8")
check('@router.get("/corp-events/{symbol}")' in api, "١ نقطةُ الخادم «/market/corp-events»")

# ‏D854 (المالك 2026-12-01): الزرُّ المستقلُّ والحرفُ الملصقُ تحت الشمعة أُبدلا بأمره — القائمةُ قسمٌ في «الأحداث»، والأيقوناتُ في حافّة الرسم
# السفلى (حارسُها ‏corp_events_d854.py). فيبقى هنا ما لم يتغيّر: القائمةُ بمرشّحاتها ورابط الإفصاح و«غير متوفّر»
ce = (ROOT / "frontend/src/components/chart/CorpEvents.tsx").read_text(encoding="utf-8")
check("export function CorpEventsList(" in ce and '"رأس المال"' in ce and '"التوزيعات"' in ce
      and 'data-role="corp-events-missing"' in ce and "غير متوفّر" in ce and 'rel="noopener noreferrer"' in ce,
      "٢ القائمةُ بمرشّحاتها ورابط الإفصاح، وما لم يتوفّر «غير متوفّر»")
css = (ROOT / "frontend/src/styles/globals.css").read_text(encoding="utf-8")
check(".ce-link {" in css and "min-height: 32px" in css.split(".ce-link {")[1].split("}")[0] and "prefers-reduced-motion: reduce) { .ce-list" in css,
      "٣ هدفُ اللمس ≥ 32px وتقليلُ الحركة محترم")
print("\nالنتيجة:", "نظيف ✔" if not fail else "عطب ✖")
sys.exit(fail)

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
check(ks["2025-03-01"]["k"] == "split" and ks["2025-03-01"]["label"] == "تقسيمُ السهم" and not ks["2025-03-01"]["done"]
      and ks["2025-06-01"]["k"] == "bonus" and ks["2025-06-01"]["done"] and ks["2024-01-10"]["letter"] == "خ"
      and all(c["title"] == "" for c in cap),
      "١ التجزئةُ «تقسيم» والمنحةُ «منحة» والتخفيضُ حرفُه — والمعلَنُ غيرُ النافذ معلَّم، ولا عنوانَ إنجليزيّ")
mat = CE.material({"events": [{"date": "2025-02-02", "kind_ar": "قضاء", "negative": True, "title": "x", "url": "u"}, {"title": "بلا تاريخ"}]})
check(len(mat) == 1 and mat[0]["negative"] and mat[0]["letter"] is None, "١ الجوهريّةُ في القائمة بلا حرفٍ على الرسم، والسلبيّةُ معلَّمة")
src = (ROOT / "backend/app/services/corp_events.py").read_text(encoding="utf-8")
check('missing.append("التوزيعات")' in src and 'missing.append("أحداث رأس المال")' in src and "lastgood.save" not in src,
      "١ ما لم يتوفّر مصدرُه يُسمّى — والعرضُ لا يكتب شيئاً")
api = (ROOT / "backend/app/api/v1/endpoints/market.py").read_text(encoding="utf-8")
check('@router.get("/corp-events/{symbol}")' in api, "١ نقطةُ الخادم «/market/corp-events»")

tr = (ROOT / "frontend/src/components/market/TradeRoom.tsx").read_text(encoding="utf-8")
ce = (ROOT / "frontend/src/components/chart/CorpEvents.tsx").read_text(encoding="utf-8")
check('{!isOption(symbol) && !symbol.startsWith("^") && (isSaudi(symbol) || !!chainOf(symbol)) && <CorpEvents symbol={symbol} />}' in tr
      and tr.index("<CorpEvents") < tr.index('data-role="troom-mhead"') + 10**6,
      "٢ زرُّ «أحداث الشركة» في الصفّ الأوّل للأسهم وحدها")
check('data-role="corp-events-btn"' in ce and "أحداث الشركة" in ce and '"رأس المال"' in ce and '"التوزيعات"' in ce
      and '<span className="ce-lbl">' in ce and '.troom-mhead .ce-btn .ce-lbl { display: none; }' in (ROOT / "frontend/src/styles/globals.css").read_text(encoding="utf-8") and 'data-role="corp-events-missing"' in ce and "غير متوفّر" in ce and 'rel="noopener noreferrer"' in ce,
      "٢ القائمةُ بمرشّحاتها ورابط الإفصاح، وما لم يتوفّر «غير متوفّر»")
pc = (ROOT / "frontend/src/components/chart/ProChart.tsx").read_text(encoding="utf-8")
check("export function corpMarks(" in pc and "!e.letter || !e.done" in pc and ".concat(hideAll ? [] : corpMarks(corp?.events, bars, D, tok))" in pc
      and "soloK, corp]);" in pc and 'shape: dn ? "arrowDown" : "arrowUp"' in pc,
      "٣ حرفُ الحدث المنفَّذ على شمعة يومه — مع علامات D7M لا بدلَها، ويُعاد الرسمُ حين تصل الأحداث")
css = (ROOT / "frontend/src/styles/globals.css").read_text(encoding="utf-8")
check(".ce-link {" in css and "min-height: 32px" in css.split(".ce-link {")[1].split("}")[0] and "prefers-reduced-motion: reduce) { .ce-list" in css,
      "٣ هدفُ اللمس ≥ 32px وتقليلُ الحركة محترم")
print("\nالنتيجة:", "نظيف ✔" if not fail else "عطب ✖")
sys.exit(fail)

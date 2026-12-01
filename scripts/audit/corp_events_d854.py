#!/usr/bin/env python3
"""حارسُ D854 — أيقوناتُ أحداث الشركة كتريدنق فيو (المالك 2026-12-01: «الحرفُ ملصقٌ أسفلَ كلّ شمعة — مشوِّه. أريدها أيقونةً مستقلّةً في الحافّة
السفلى للرسم: دائرةٌ بداخلها حرف — ‏S تقسيم · ‏D توزيع · ‏E أرباح — وفي إعدادات الرسم ألغيها أو لا، وادمج أحداثَ الشركة داخلَ زرّ الأحداث»).
  ١ الحروفُ لاتينية (‏D · S · E) ومواعيدُ النتائج من مصدرها (الماضي منفَّذ، والقادمُ «قادم»).
  ٢ لا حرفَ ملصقاً بالشموع: علاماتُ الشموع لـD7M وحدها، والأيقوناتُ صفٌّ مستقلٌّ في الحافّة السفلى فوق أعمدة الحجم، ولها تلميح.
  ٣ مفتاحُ «أحداثُ الشركة على الرسم» في إعدادات الرسم، محفوظ.
  ٤ لا زرَّ مستقلّاً: أحداثُ الشركة قسمٌ في لوحة «الأحداث» نفسِها، للسهم السعوديّ والأمريكيّ.

    python3 scripts/audit/corp_events_d854.py
"""
import os
import pathlib
import sys
import tempfile

_SB = tempfile.mkdtemp(prefix="sp_d854_")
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

ern = CE.earnings({"dates": ["2026-07-20", "2026-12-20"], "is_estimate": True}, "2026-12-01")
div = CE.dividends({"history": [{"date": "2026-05-04", "year": 2026, "amount": 0.45}]})
check(CE.LETTER == {"dividend": "D", "bonus": "S", "split": "S", "reduction": "S", "earnings": "E"}
      and [e["done"] for e in ern] == [True, False] and ern[1].get("upcoming") and "تقديريّ" in ern[1]["label"] and ern[0]["letter"] == "E"
      and div[0]["letter"] == "D" and "get_earnings_dates(sym)" in (ROOT / "backend/app/services/corp_events.py").read_text(encoding="utf-8"),
      "١ الحروفُ لاتينية (D · S · E) ومواعيدُ النتائج من مصدرها — الماضي منفَّذ والقادمُ «قادم»")
pc = (ROOT / "frontend/src/components/chart/ProChart.tsx").read_text(encoding="utf-8")
ov = (ROOT / "frontend/src/lib/chartOverlay.ts").read_text(encoding="utf-8")
check("corpMarks" not in pc and "export function corpBadges(" in pc and "badges: st.badges" in pc
      and 'zOrder: () => "top" as const, renderer: () => ({ draw: (t: CanvasRenderingTarget2D) => this.drawBadges(t) })' in ov
      and "const R = 8, y = H - R - 4;" in ov and "ctx.arc(x, y, R, 0, Math.PI * 2)" in ov
      and "overlay.current?.badgeAt(" in pc and 'data-role="pc-evtip"' in pc,
      "٢ لا حرفَ ملصقاً بالشموع — الأيقوناتُ دوائرُ في الحافّة السفلى فوق أعمدة الحجم، ولها تلميح")
check('lsGet("sp_chart_corpev") !== "0"' in pc and 'data-role="pc-corpev-toggle"' in pc and 'lsSet("sp_chart_corpev", v ? "1" : "0")' in pc
      and "أحداثُ الشركة على الرسم" in pc and "evOn && !mini ? corpBadges(" in pc,
      "٣ مفتاحُ «أحداثُ الشركة على الرسم» في إعدادات الرسم، والاختيارُ محفوظ")
tr = (ROOT / "frontend/src/components/market/TradeRoom.tsx").read_text(encoding="utf-8")
ee = (ROOT / "frontend/src/components/market/EconEvents.tsx").read_text(encoding="utf-8")
check("<CorpEvents " not in tr and "corp-events-btn" not in (ROOT / "frontend/src/components/chart/CorpEvents.tsx").read_text(encoding="utf-8")
      and "company={!isOption(symbol) && !symbol.startsWith(\"^\") && (isSaudi(symbol) || !!chainOf(symbol)) ? symbol : undefined}" in tr
      and "{company && <CorpEventsList symbol={company} />}" in ee and 'data-role="ee-market-h"' in ee,
      "٤ لا زرَّ مستقلّاً — أحداثُ الشركة قسمٌ في لوحة «الأحداث» للسهم السعوديّ والأمريكيّ، ثمّ أحداثُ السوق")
print("\nالنتيجة:", "نظيف ✔" if not fail else "عطب ✖")
sys.exit(fail)

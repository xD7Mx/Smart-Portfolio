#!/usr/bin/env python3
"""حارسُ D858–D861 — ملاحظاتُ المالك 2026-12-01 على الجوال والسرعة وتطبيق الرسم:
  ١ ‏D858 «زرُّ الشاشات صعد فوق جنب اسم الشركة — خلّه تحت بجانب تحليل الرسم وقبل التكبير»: في الصفّ الثاني على الجوال بترتيب DOM نفسِه.
  ٢ ‏D859 «لما أختار من شركةٍ إلى شركة اجعله يفتح أسرع»: الشموعُ تُجلب مسبقاً بمفتاح الرسم نفسِه (مرورٌ · لمسٌ · فراغٌ لأوّل 12 صفّاً)؛
     والقائمةُ لا تنتظر خدمةَ مؤشّر تاسي (قِيس النداءُ الباردُ 19.5 ثانية) — جلبٌ في الخلفية وآخرُ رقمٍ محفوظ.
  ٣ ‏D860 «أضغط إضافة إلى الشاشة فتظهر المحفظةُ نفسُها»: بيانُ تطبيق الرسم وأيقونتُه واسمُه يُكتبان وقتَ تحميل الصفحة بحسب المسار، ورابطُه
     وخطواتُ إضافته في صفحة الويدجت.
  ٤ ‏D861 «كلمةُ جفاف سيولة تكبّر اللوحة على الجوال — ألغِها»: لا وسمَ للجفاف، والوسمُ الباقي أيقونةٌ على الجوال.

    python3 scripts/audit/mobile_room_d858.py
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
F = ROOT / "frontend"
rd = lambda p: (F / p).read_text(encoding="utf-8")   # noqa: E731
css, tr, pc = rd("src/styles/globals.css"), rd("src/components/market/TradeRoom.tsx"), rd("src/components/chart/ProChart.tsx")
fail = 0


def check(ok, label):
    global fail
    fail |= not ok
    print(f"{'PASS' if ok else 'FAIL'} {label}")


mob = [m for m in re.findall(r"@media \(max-width: 767px\) \{([^@]*?)\n\}", css, re.S) if ".troom-mhead .troom-wide-btn { order: 3; }" in m]
check(bool(mob) and ".troom-mhead .troom-layctl { order: 3; }" in mob[0]
      and tr.index("<ChartRead symbol={symbol}") < tr.index('<span className="troom-layctl"') < tr.index('data-role="troom-wide"'),
      "١ زرُّ «الشاشات» على الجوال في الصفّ الثاني: تحليلُ الرسم ← الشاشات ← التكبير")
md = (ROOT / "backend/app/services/market_data.py").read_text(encoding="utf-8")
seg = md[md.index("async def get_prices(self, symbols: List[str], budget: float = 6.0)"):md.index("async def _batch_quotes")]
check("export const barsQuery = (symbol: string, tf: string)" in pc and "...barsQuery(symbol, tf)," in pc
      and "onPointerEnter={() => prefetchBars(r.symbol)} onTouchStart={() => prefetchBars(r.symbol)}" in tr
      and "rows.slice(0, 12).map(r => r.symbol)" in tr and "qc.prefetchQuery({ ...barsQuery(s, mainTf())" in tr
      and "await TM.index_quote()" not in seg and "_kick_index()" in seg and 'TM.INDEX_KEY + ":last"' in seg,
      "٢ الشموعُ تُجلب مسبقاً بمفتاح الرسم، والقائمةُ لا تنتظر خدمةَ مؤشّر تاسي")
ix = rd("index.html")
wc = rd("src/components/settings/WidgetCard.tsx")
check("var c = /^\\/chart-app/.test(location.pathname);" in ix and "'/chart.webmanifest?v=1'" in ix and "'/manifest.webmanifest?v=5'" in ix
      and '<link rel="manifest" href="/manifest.webmanifest' not in ix and ix.count('name="apple-mobile-web-app-title"') == 1
      and 'data-role="widget-chartapp-copy"' in wc and "/chart-app`" in wc and "سفاري" in wc,
      "٣ بيانُ تطبيق الرسم يُكتب وقتَ التحميل بحسب المسار، ورابطُه وخطواتُه في صفحة الويدجت")
pl, fpn = rd("src/components/analysis/pulse.ts"), rd("src/components/chart/ForcePanels.tsx")
check('!L.dry ? L.state : null' in pl and '<span className="fp-tag-t">{f.tag}</span>' in fpn and "aria-label={f.tag}" in fpn
      and ".fp-tag-t { display: none; }" in css,
      "٤ لا وسمَ «جفاف سيولة»، والوسمُ الباقي أيقونةٌ على الجوال باسمه لقارئ الشاشة")
print("\nالنتيجة:", "نظيف ✔" if not fail else "عطب ✖")
sys.exit(fail)

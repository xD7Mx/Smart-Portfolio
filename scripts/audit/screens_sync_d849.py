#!/usr/bin/env python3
"""حارسُ D849 — تقسيمُ الشاشات (المالك 2026-11-30): «في الجوال يُحفظ، والكمبيوترُ لا يحفظ ما في الجوال — منفصلان» و«خلّه في الصفّ الأوّل
لا داخل الرسم — بعد تحليل الرسم وقبل التكبير».
  ١ مخزنُ التخطيط في الخادم يقبل «roomScreens» دمجاً، والغرفةُ تقرؤه عند الفتح (الأحدثُ بختمه يغلب) وتحفظ فيه كلَّ تغيير.
  ٢ زرُّ «الشاشات» في الصفّ الخارجيّ بين «تحليل الرسم» و«التكبير» — ولا يُمرَّر إلى الرسم.

    python3 scripts/audit/screens_sync_d849.py
"""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
tr = (ROOT / "frontend/src/components/market/TradeRoom.tsx").read_text(encoding="utf-8")
st = (ROOT / "backend/app/api/v1/endpoints/settings.py").read_text(encoding="utf-8")
fail = 0


def check(ok, label):
    global fail
    fail |= not ok
    print(f"{'PASS' if ok else 'FAIL'} {label}")


fields = st[st.index("_LAYOUT_FIELDS = ("):st.index(")", st.index("_LAYOUT_FIELDS = ("))]
check('"roomScreens"' in fields and "settingsApi.getLayout().then" in tr and "rs.ts) > mine" in tr
      and "settingsApi.saveLayout({ roomScreens: { ts, presets, layout: layoutN, panes, sizes } }" in tr,
      "١ التقسيمُ والإعداداتُ المحفوظةُ في الخادم: تُقرأ عند فتح الغرفة (الأحدثُ يغلب) وتُحفظ مع كلّ تغيير — جهازٌ واحدٌ للجوال والكمبيوتر")
# ‏D1002: السعرُ انتقل إلى هويّة الشركة — فالصفُّ يُقرأ إلى نهاية كتلته لا إلى ‏<LiveQuote
hd = tr[tr.index('data-role="troom-mhead"'):tr.index('\n  );', tr.index('data-role="troom-mhead"'))]
check(hd.index("<ChartRead") < hd.index('data-role="troom-layctl"') < hd.index('data-role="troom-wide"') and "tools={layoutCtl}" not in tr,
      "٢ زرُّ «الشاشات» في الصفّ الأوّل بين «تحليل الرسم» و«التكبير»، لا داخل الرسم")
print("\nالنتيجة:", "نظيف ✔" if not fail else "عطب ✖")
sys.exit(fail)

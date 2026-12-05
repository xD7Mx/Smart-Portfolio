#!/usr/bin/env python3
"""حارسُ D926/D928 — التسخينُ اليوميُّ في الدقيقة الأولى من يوم الكاش، ويومُ الكاش بتوقيت عملية الخادم.

‏D928: كان هذا الحارسُ يقرأ منطقةَ الحاوية من ‏docker-compose وحده (لا ‏TZ ⇒ «عالميّ») فبُني عليه ‏D926 (نقلُ التسخين إلى 03:10)؛ والعمليةُ
بتوقيت الرياض لأنّ ‏main.py يفرض ‏TZ=Asia/Riyadh — كشفه سجلُّ الإقلاع على الخادم («إزاحة +3»). فيُقرأ ‏main.py أوّلاً.
(النصُّ أدناه وصفُ ‏D926 كما كُتب، وفرضيّتُه عن الحاوية خاطئة.)

‏job_daily_portfolio_refresh يُسخّن كاشاتِ الذكاء اليوميّة (رأيُ كلّ شركة، وتقييمُ المحفظة ومخاطرُها، والتقرير) «في الدقيقة
الأولى من اليوم الجديد حين تبرد». وكان مجدوَلاً 00:01 بتوقيت الرياض (المجدوِلُ بتوقيتها)، ومفاتيحُ تلك الكاشات ‏date.today()
في حاويةٍ بالتوقيت العالميّ (لا ‏TZ في ‏docker-compose) — فيومُ الكاش يبدأ 03:00 بالرياض: كان التسخينُ ليومٍ ينتهي بعد ثلاث
ساعات، ويبرد الكاشُ قبل أن يفتح المالكُ صباحاً، فيُدفع ثمنُ الذكاء مرّتين.

  ١ ساعةُ يوم الكاش تُقرأ من الشفرة: مفاتيحُ ‏ai_content بـ‏date.today() والحاويةُ بلا ‏TZ ⇒ يومُ الكاش يبدأ منتصفَ الليل العالميّ
  ٢ التسخينُ يقع في الساعة الأولى بعد بدء يوم الكاش — لا قبله

    python3 scripts/audit/warmup_day_d926.py
"""
import ast
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
B = ROOT / "backend"
fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {detail}" if detail else ""))


RIYADH = timezone(timedelta(hours=3))

# ١ ساعةُ يوم الكاش
ai = (B / "app/services/ai_content.py").read_text(encoding="utf-8")
keys = re.findall(r'key = f"ai:(opinion:v\d+|eval|risk|report):\{([^}]+)\}', ai)
uses_container_date = bool(keys) and all("date.today()" in expr for _, expr in keys)
compose = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
main = (B / "main.py").read_text(encoding="utf-8")
# ‏D928: منطقةُ العملية تُقرأ من حيث تُضبط فعلاً — ‏main.py يفرض ‏TZ قبل كلّ استيراد (‏D926 قرأ ‏docker-compose وحده فأخطأ)
m_main = re.search(r'^os\.environ\["TZ"\]\s*=\s*"([^"]+)"', main, re.M)
m_comp = re.search(r"TZ\s*[:=]\s*\"?([A-Za-z_/+\-0-9]+)", compose)
proc_tz = m_main.group(1) if m_main else (m_comp.group(1) if m_comp else "UTC")
riyadh_proc = proc_tz in ("Asia/Riyadh", "UTC-3")
if uses_container_date:
    cache_tz = RIYADH if riyadh_proc else timezone.utc
    cache_label = f"منتصفُ الليل بتوقيت العملية ‏{proc_tz} ({'الرياض' if riyadh_proc else 'العالميّ'})"
else:
    cache_tz, cache_label = RIYADH, "منتصفُ الليل بالرياض"
check(bool(keys), "١ مفاتيحُ الكاش اليوميّة تُقرأ من الشفرة وساعتُها معلومة",
      f"{len(keys)} مفاتيح · {'date.today()' if uses_container_date else 'تقويمٌ صريح'} ⇒ {cache_label}")

# ٢ موعدُ التسخين
sch = (B / "app/scheduler/scheduler.py").read_text(encoding="utf-8")
tree = ast.parse(sch)
when = None
for node in ast.walk(tree):
    if isinstance(node, ast.Call) and getattr(node.func, "attr", "") == "add_job" and node.args \
            and getattr(node.args[0], "id", "") == "job_daily_portfolio_refresh" and len(node.args) > 1 \
            and any(k.arg == "id" and getattr(k.value, "value", "") == "daily_portfolio_refresh" for k in node.keywords):
        trig = node.args[1]                       # تسخينُ أوّل اليوم وحده (وقبل الافتتاح وبعد الإغلاق تشغيلان آخران)
        kw = {k.arg: getattr(k.value, "value", None) for k in getattr(trig, "keywords", [])}
        when = (int(kw.get("hour", 0)), int(kw.get("minute", 0)))
tz_sched = "timezone=_RIYADH_TZ" in sch and "AsyncIOScheduler(timezone=_RIYADH_TZ)" in sch
if when is None:
    check(False, "٢ موعدُ التسخين مقروء", "لم يُعثر على ‏job_daily_portfolio_refresh")
else:
    fire = datetime(2026, 12, 5, when[0], when[1], tzinfo=RIYADH if tz_sched else timezone.utc)
    local = fire.astimezone(cache_tz)
    after = (local - local.replace(hour=0, minute=0, second=0, microsecond=0)).total_seconds() / 60
    check(0 <= after < 60, "٢ التسخينُ في الساعة الأولى بعد بدء يوم الكاش — لا قبله بساعات",
          f"{when[0]:02d}:{when[1]:02d} {'بالرياض' if tz_sched else 'عالميّ'} = {after:.0f} دقيقةً بعد بدء يوم الكاش")
print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)

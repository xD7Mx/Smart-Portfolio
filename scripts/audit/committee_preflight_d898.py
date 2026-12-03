#!/usr/bin/env python3
"""حارسُ D898: اللجنةُ لا تبدأ وقاعدةُ الاختبار لا تردّ — تُقال في الثانية الأولى، لا بعد أربعين دقيقةً من «سقوطٍ» لا يقيس شيئاً.

قِيس 2026-12-03 (جولة 110): أُعيد تشغيلُ بيئة العمل فتوقّف Postgres، فمضت الجولةُ تُسقط كلَّ فحصٍ حيٍّ برفض الاتّصال
(‏D481 · D482 · D483 · D484 …) والتطبيقُ سليم.

  ١ في ‏run.sh بوّابةٌ قبل أوّل فحص: ‏SP_PG_PORT معيَّنٌ وقاعدتُه لا تردّ ⇒ ‏FAIL D898 وخروجٌ فوريّ
  ٢ البوّابةُ نفسُها تُنفَّذ (مقتطعةً من ‏run.sh) على منفذٍ لا يردّ ⇒ تخرج 1 برسالتها في ثوانٍ — وبلا ‏SP_PG_PORT تمضي
"""
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
run = (ROOT / "scripts/audit/run.sh").read_text(encoding="utf-8")
fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {detail}" if detail else ""))


m = re.search(r'(?ms)^if \[ -n "\$\{SP_PG_PORT:-\}" \].*?^fi\n', run)
first_guard = min((i for i in (run.find("python3 scripts/audit/"), run.find("_node scripts/audit/")) if i >= 0), default=-1)
check(bool(m) and "select 1" in m.group(0) and "exit 1" in m.group(0) and "D898" in m.group(0) and 0 <= m.start() < first_guard,
      "١ بوّابةُ قاعدة الاختبار في ‏run.sh قبل أوّل فحص — لا ردَّ ⇒ ‏FAIL D898 وخروجٌ فوريّ")

if m:
    def go(env):
        t0 = time.time()
        p = subprocess.run(["bash", "-c", m.group(0) + 'echo "مضت"'], capture_output=True, text=True, timeout=60,
                           env={"PATH": "/usr/bin:/bin:/usr/local/bin", **env})
        return p.returncode, p.stdout.strip(), time.time() - t0
    dead = go({"SP_PG_PORT": "55499", "SP_PG_HOST": "/nonexistent-d898"})
    none = go({})
    check(dead[0] == 1 and "D898" in dead[1] and dead[2] < 30 and none[0] == 0 and none[1].endswith("مضت"),
          "٢ على منفذٍ لا يردّ تخرج 1 برسالتها في ثوانٍ — وبلا ‏SP_PG_PORT تمضي",
          f"ميّت: {dead[0]} في {dead[2]:.1f}ث · بلا منفذ: {none[0]}")

print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)

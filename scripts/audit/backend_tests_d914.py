#!/usr/bin/env python3
"""حارسُ D914 — التدقيق F-16: اختباراتُ الخادم (‏backend/tests) ميتةٌ وتُعلّق، ولا تشغّلها اللجنة.

قِيس 2026-12-04: الملفّاتُ الثلاثة تُعلّق بلا ناتج حتى تُقتل. السببُ الجذريّ مزدوج:
  · قواعدُ أُضيفت بعدها ولم تُحدَّث لها: حارسُ السيولة (شراءٌ بلا نقدٍ ⇒ 422)، وإقرارُ ما قبل التجزئة (‏confirm_prior_pre_split)،
    وتوقيعُ ‎delete_transaction(tx_id, reason, db)‎، وسببُ التغيير بدالّة Postgres ‎set_config‎ (‏D481)، ونسخةُ الأمان قبل الاستعادة (‏D894).
  · وأيُّ فشلٍ قبل ‎eng.dispose()‎ يُبقي خيطَ ‏aiosqlite (ليس خلفيّاً) فلا تنتهي العمليةُ أبداً — فالعطبُ يُخفي نفسَه تعليقاً لا رسالة.
  · وشُغّلت بلا عزلٍ فكتبت في ‎backend/lastgood.json‎ المتتبَّع (‏D160).

  ١ كلُّ ملفٍّ يجتاز كاملاً بأرقامه المحسوبة يدوياً (بلا تعليق: مهلةُ 180 ثانية)
  ٢ الفشلُ يُقال ولا يُعلّق: كلُّ ملفٍّ يخرج بـ‎os._exit(1)‎ بعد طباعة الخطأ
  ٣ لا يكتب في شجرة المستودع شيئاً (لا ‎lastgood.json‎ ولا غيرها) — المخزنُ في مجلّدٍ مؤقّت قبل أيّ استيرادٍ من ‎app‎

    python3 scripts/audit/backend_tests_d914.py
"""
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
B = ROOT / "backend"
fail = 0


def check(ok, label, det=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {det}" if det else ""))


def tree_state():
    r = subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain", "--", "backend"], capture_output=True, text=True)
    return set(r.stdout.splitlines())


before = tree_state()
files = sorted((B / "tests").glob("test_*.py"))
check(len(files) >= 3, "الملفّاتُ موجودة", ", ".join(f.name for f in files))
env = {k: v for k, v in os.environ.items() if k not in ("LASTGOOD_PATH", "SP_STATE_DIR")}   # يُختبر عزلُها هي لا عزلُ اللجنة
env.update(SCHEDULER_ENABLED="false", TELEGRAM_ENABLED="false")
for f in files:
    src = f.read_text(encoding="utf-8")
    try:
        pr = subprocess.run([sys.executable, str(f.relative_to(B))], cwd=str(B), env=env, capture_output=True, text=True, timeout=180)
        rc, out, err = pr.returncode, pr.stdout, pr.stderr
    except subprocess.TimeoutExpired:
        rc, out, err = None, "", "علِق — لم ينتهِ في 180 ثانية"
    last = (out.strip().splitlines() or ["—"])[-1]
    check(rc == 0 and "PASSED" in last, f"١ ‏{f.name} يجتاز كاملاً بأرقامه",
          last if rc == 0 else f"خرج {rc} · {(err.strip().splitlines() or ['?'])[-1][:200]}")
    check("os._exit(1)" in src and "traceback.print_exc()" in src,
          f"٢ ‏{f.name}: الفشلُ يُطبع ويُخرج منه (‎os._exit(1)‎) — لا يُعلّقه خيطُ aiosqlite")
    i_sb = src.find('os.environ["LASTGOOD_PATH"]')
    i_app = min([i for i in (src.find("from app"), src.find("import app")) if i >= 0] or [len(src)])
    check(0 <= i_sb < i_app, f"٣ ‏{f.name}: مخزنُ الحالة إلى مجلّدٍ مؤقّت قبل أيّ استيرادٍ من ‎app‎")
after = tree_state()
check(after == before, "٣ لا يكتب أيٌّ منها في شجرة المستودع (‎backend/lastgood.json‎ وغيره)", " ".join(sorted(after - before)) or "لا تغيير")
print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)

#!/usr/bin/env python3
"""حارسُ D933 — حدُّ الحسابات الأعلى خمسة (المالك 2026-12-05: «نقلّل عدد الحسابات من 10 إلى النصف»).

لكلّ حسابٍ صقرٌ سعوديٌّ قادم (دورةٌ كلَّ خمس دقائق في السوق)، وحصّةُ الذكاء واحدةٌ للخادم، والمالكُ يريد نصفَ الذاكرة متاحاً.

  ١ ‏HARD_MAX = 5
  ٢ حدٌّ محفوظٌ قديم (10) يُقرأ 5 — ولا يُكتب ملفُّ الإعداد بالقراءة
  ٣ طلبُ حدٍّ فوق الخمسة يُحفظ 5، وما دونها كما هو
  (والحساباتُ القائمة لا تُمسّ: الحدُّ يوقف التسجيلَ الجديد وحده — ‏accounts_d879.py)

    python3 scripts/audit/accounts_cap_d933.py
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
B = ROOT / "backend"
fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {detail}" if detail else ""))


HARNESS = r'''
import json, os
from app.core import users as U
out = {"hard": U.HARD_MAX}
p = U._cfg_path()
os.makedirs(os.path.dirname(p), exist_ok=True)
with open(p, "w", encoding="utf-8") as f:
    json.dump({"signup_open": True, "max_members": 10}, f)
m0 = os.stat(p).st_mtime_ns
out["read_old"] = U.signup_config()["max_members"]
out["file_untouched"] = os.stat(p).st_mtime_ns == m0 and json.load(open(p))["max_members"] == 10
out["set_9"] = U.set_signup_config(max_members=9)["max_members"]
out["set_3"] = U.set_signup_config(max_members=3)["max_members"]
print("RESULT " + json.dumps(out))
'''
work = Path(tempfile.mkdtemp(prefix="sp_d933_"))
env = dict(os.environ, PYTHONPATH=str(B), SP_STATE_DIR=str(work), LASTGOOD_PATH=str(work / "lg.json"), JWT_SECRET="d933-test-secret",
           APP_PASSWORD="pw-d933", SCHEDULER_ENABLED="false", TELEGRAM_ENABLED="false")
try:
    pr = subprocess.run([sys.executable, "-c", HARNESS], cwd=str(work), env=env, capture_output=True, text=True, timeout=120)
finally:
    subprocess.run(["rm", "-rf", str(work)])
line = next((x for x in pr.stdout.splitlines() if x.startswith("RESULT ")), None)
if not line:
    check(False, "السيناريو يعمل", (pr.stderr.strip().splitlines() or ["?"])[-1][:200])
else:
    R = json.loads(line[7:])
    check(R["hard"] == 5, "١ حدُّ الحسابات الأعلى خمسة", f"HARD_MAX = {R['hard']}")
    check(R["read_old"] == 5 and R["file_untouched"], "٢ حدٌّ محفوظٌ قديم (10) يُقرأ 5 — وملفُّ الإعداد لا يُكتب بالقراءة",
          f"يُقرأ {R['read_old']} · الملفّ {'كما هو' if R['file_untouched'] else 'تغيّر'}")
    check(R["set_9"] == 5 and R["set_3"] == 3, "٣ طلبُ حدٍّ فوق الخمسة يُحفظ 5، وما دونها كما هو", f"9 ⇒ {R['set_9']} · 3 ⇒ {R['set_3']}")
print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)

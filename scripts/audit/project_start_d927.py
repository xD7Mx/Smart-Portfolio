#!/usr/bin/env python3
"""حارسُ D927 (الخادم) — «المستقبل» في تاريخ بداية المشروع بتقويم الرياض كالعمليات والإيداع.

كان ‏project_start.set_project_start يقارن بـ‏date.today() في حاويةٍ بالتوقيت العالميّ: فبين منتصف الليل والثالثة فجراً
بالرياض يُرفض «اليوم» (والواجهةُ تقترحه بعد ‏D925) — ورفضُه كان صامتاً في الواجهة.

  ١ لا مقارنةَ بـ‏date.today() في الحكم على المستقبل، والمقارنةُ بتقويم الرياض
  ٢ اليومُ بتقويم الرياض يُقبل، والغدُ يُرفض — في مجلّدٍ مؤقّت لا يمسّ ملفَّ المالك

    python3 scripts/audit/project_start_d927.py
"""
import os
import re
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


src = (B / "app/services/project_start.py").read_text(encoding="utf-8")
body = src[src.find("def set_project_start"):]
body = body[:body.find("\ndef ", 10)]
code = "\n".join(l.split("#", 1)[0] for l in body.splitlines())          # الشفرةُ وحدها — التعليقُ قد يذكر القديم
check("date.today()" not in code and re.search(r"timedelta\(hours=3\)|Asia/Riyadh", code) is not None,
      "١ الحكمُ على «المستقبل» بتقويم الرياض لا بـ‏date.today() (حاويةٌ بالتوقيت العالميّ)")

HARNESS = r'''
import json
from datetime import datetime, timedelta, timezone
from app.services import project_start as P
ry = datetime.now(timezone(timedelta(hours=3))).date()
res = {}
try:
    res["today"] = str(P.set_project_start(ry.isoformat()))
except Exception as e:
    res["today"] = "رُفض: " + type(e).__name__
try:
    P.set_project_start((ry + timedelta(days=1)).isoformat())
    res["tomorrow"] = "قُبل"
except Exception as e:
    res["tomorrow"] = "رُفض"
res["ry"] = ry.isoformat()
print("RESULT " + json.dumps(res, ensure_ascii=False))
'''
work = Path(tempfile.mkdtemp(prefix="sp_d927_"))
env = dict(os.environ, PYTHONPATH=str(B), SP_STATE_DIR=str(work), LASTGOOD_PATH=str(work / "lg.json"), PROJECT_START_PATH=str(work / "ps.json"),
           JWT_SECRET="d927-test-secret", APP_PASSWORD="pw-d927", SCHEDULER_ENABLED="false", TELEGRAM_ENABLED="false")
try:
    # الملفُّ نفسُه يُكتب في مسار الخدمة — فيُشغَّل من نسخةٍ مؤقّتة لا تمسّ ملفَّ المالك
    pr = subprocess.run([sys.executable, "-c", "import app.services.project_start as P, os, sys; "
                         "P._p = (lambda: os.path.join(os.environ['SP_STATE_DIR'], 'project_start.json')); exec(sys.argv[1])", HARNESS],
                        cwd=str(work), env=env, capture_output=True, text=True, timeout=120)
finally:
    subprocess.run(["rm", "-rf", str(work)])
line = next((x for x in pr.stdout.splitlines() if x.startswith("RESULT ")), None)
if not line:
    check(False, "٢ السيناريو يعمل", (pr.stderr.strip().splitlines() or ["?"])[-1][:200])
else:
    import json
    R = json.loads(line[7:])
    check(R["today"] == R["ry"] and R["tomorrow"] == "رُفض", "٢ اليومُ بتقويم الرياض يُقبل، والغدُ يُرفض", str(R))
print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)

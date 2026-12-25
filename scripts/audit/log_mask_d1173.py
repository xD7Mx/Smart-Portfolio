#!/usr/bin/env python3
"""‏D1173 — رقمُ حساب الوسيط لا يظهر في سجلّ مهمّة.

سجلُّ مهامّ GitHub عامٌّ لأنّ المستودع عامّ. ومكتبةُ ‏ib_async تكتب رقمَ الحساب في رسالة خطئها متى تأخّر ردُّ البوّابة، فظهر رقمُ الحساب التجريبيّ في سجلّ
قراءةٍ في 2026-12-25. فكلُّ مهمّةٍ تمرّ بمصفاةٍ تحجبه قبل أن تُكتب. ويُشغَّل هنا سطرُ المصفاة نفسُه من ‏ops.yml على مخرَجٍ مصنوع."""
import os
import re
import subprocess
import sys
import tempfile

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
bad = 0


def ok(c, m):
    global bad
    bad += not c
    print("PASS" if c else "FAIL", m)


steps = [s for j in yaml.safe_load(open(os.path.join(ROOT, ".github/workflows/ops.yml"), encoding="utf-8"))["jobs"].values() for s in j.get("steps", [])]
run = next(s["run"] for s in steps if s.get("name") == "التنفيذ")
m = re.search(r'if \[ -z "\$\{IDMASK:-\}" \]; then\n.*?\nfi\n', run, re.S)
ok(bool(m), "المصفاةُ في خطوة التنفيذ")
ok(bool(m) and run.index("IDMASK") < run.index("MASKED") < run.index('case "$T" in\n'), "وقبل كلّ مهمّةٍ وقبل مصفاة المبالغ")


def play(body):
    with tempfile.NamedTemporaryFile("w", suffix=".sh", delete=False) as f:
        f.write((m.group(0) if m else "") + body)
    try:
        r = subprocess.run(["bash", "-e", f.name], capture_output=True, text=True, timeout=20, env={**os.environ, "IDMASK": ""})
        return r.stdout + r.stderr, r.returncode
    finally:
        os.unlink(f.name)


fake = ("DU" + "1234567", "DUR" + "765432", "U" + "7654321")               # أرقامٌ مصنوعة
out, rc = play("".join(f'echo "account updates for {x} request timed out" >&2; echo "حساب {x}"\n' for x in fake) + 'echo "D1170 H187 2026122 DU•••30"\nexit 3\n')
ok(not any(x in out for x in fake) and out.count("…") == 6, "الرقمُ محجوبٌ من المخرَجين في الصور الثلاث")
ok("D1170 H187 2026122 DU•••30" in out, "وأرقامُ السجلّ والتواريخُ كما هي")
ok(rc == 3, "وفشلُ المهمّة يبقى فشلاً")
sys.exit(bool(bad))

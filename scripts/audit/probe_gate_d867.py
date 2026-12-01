#!/usr/bin/env python3
"""حارسُ D867 — لا كاشفَ يُشغَّل على الخادم والذاكرةُ ضيّقة.

قِيس 2026-12-02: الخادمُ ذو 909 م.ب كان يعيش على المبادلة، فشُغِّل كاشفٌ يستورد التطبيقَ كلَّه فقتلت النواةُ الكاشفَ والخادمَ الخلفيَّ
معاً، وتوقّف مشغّلُ المهامّ. فكلُّ كاشفٍ يمرّ ببوّابة الذاكرة أوّلاً، والنسخُ الليليّ كذلك.

    python3 scripts/audit/probe_gate_d867.py
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
wf = (ROOT / ".github/workflows/ops.yml").read_text(encoding="utf-8")
bk = (ROOT / "scripts/ops/backup.sh").read_text(encoding="utf-8")
gate = (ROOT / "scripts/ops/mem_gate.sh").read_text(encoding="utf-8")
fail = 0


def check(ok, label, det=""):
    global fail
    fail |= not ok
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {det}" if det else ""))


pr = wf[wf.index("            probe)"):]
pr = pr[:pr.index(";;", pr.index('docker exec "$C" python "/app/scripts/audit/$P"')) + 2]
g = pr.find("mem_gate.sh")
m = re.search(r"mem_gate\.sh (\d+)", pr)
check(g >= 0 and g < pr.index('docker exec "$C" python') and "|| exit 1" in pr[g:pr.index('docker exec "$C" python')]
      and m and int(m.group(1)) >= 300,
      "١ الكاشفُ يمرّ ببوّابة الذاكرة (≥ 300 م.ب) قبل أن يُشغَّل، وإلا لا يُشغَّل", m.group(0) if m else "لا بوّابة")
check('mem_gate.sh" 200' in bk and "MemAvailable" in gate and "exit 1" in gate,
      "٢ والنسخُ الليليّ كذلك، والبوّابةُ تقيس المتاحَ فعلاً وترفض ما دونه")
print("\nالنتيجة:", "نظيف ✔" if not fail else "عطب ✖")
sys.exit(fail)

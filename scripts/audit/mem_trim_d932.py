#!/usr/bin/env python3
"""حارسُ D932 — الخادمُ يُعيد ما حرّره إلى النظام، ولا تتكاثر ساحاتُ الذاكرة.

المالك 2026-12-05: «أريد الخادمَ ألّا يستهلك كاملَ سعة الذاكرة، بل يحاول قدر الإمكان جعلَ نصف المساحة متاحاً — لحماية المشروع
على مدى الزمن ورفع الاستجابة والثبات». قِيس على الخادم (2 ج.ب): المتاحُ ~669 م.ب (~35٪) وعمليةُ الخادم ~658 م.ب مقيمة.
وما تحرّره بايثون من الكتل المتوسّطة (فوق 512 بايت ودون عتبة ‏mmap) يبقى في كومة ‏glibc محجوزاً ما لم يُقلَّم، وكلُّ خيطٍ من
خيوط المنفّذ يفتح ساحةً (حتى ثمانٍ لكلّ نواة) تحتفظ بما حُرّر فيها.

  ١ حاويةُ الخادم بـ‏MALLOC_ARENA_MAX=2
  ٢ المجدوِلُ يقلّم الذاكرةَ كلَّ عشر دقائق (‏mem_trim) في خيطٍ جانبيّ لا في الحلقة، وبلا ‏gc.collect يحبسها
  ٣ والتقليمُ يُعيد فعلاً: كومةٌ مجزّأةٌ بعد تحرير أغلبها — ‏job_mem_trim يُنزل الذاكرةَ المقيمة (في عمليةٍ منفصلة)

    python3 scripts/audit/mem_trim_d932.py
"""
import ast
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


# ١ ‏docker-compose: بيئةُ حاوية الخادم
comp = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
be = comp[comp.find("\n  backend:"):]
be = be[:be.find("\n  frontend:")] if "\n  frontend:" in be else be
env = be[be.find("environment:"):be.find("env_file:")] if "environment:" in be else ""
check(re.search(r"^\s*-\s*MALLOC_ARENA_MAX=2\s*$", env, re.M) is not None, "١ حاويةُ الخادم بـ‏MALLOC_ARENA_MAX=2",
      "موجود" if "MALLOC_ARENA_MAX" in env else "غائب")

# ٢ المجدوِل
sch = (B / "app/scheduler/scheduler.py").read_text(encoding="utf-8")
tree = ast.parse(sch)
fn = next((n for n in ast.walk(tree) if isinstance(n, ast.AsyncFunctionDef) and n.name == "job_mem_trim"), None)
src = ast.get_source_segment(sch, fn) if fn else ""
code = "\n".join(l.split("#", 1)[0] for l in src.splitlines())
code = re.sub(r'"""[\s\S]*?"""', "", code)
reg = None
for n in ast.walk(tree):
    if isinstance(n, ast.Call) and getattr(n.func, "attr", "") == "add_job" and n.args and getattr(n.args[0], "id", "") == "job_mem_trim":
        trig = n.args[1] if len(n.args) > 1 else None
        reg = {k.arg: getattr(k.value, "value", None) for k in getattr(trig, "keywords", [])}
        reg["id"] = next((getattr(k.value, "value", None) for k in n.keywords if k.arg == "id"), None)
m = re.fullmatch(r"(\d+)-59/(\d+)|\*/(\d+)", str((reg or {}).get("minute", "")))
every = int(m.group(2) or m.group(3)) if m else None
check(bool(fn) and "malloc_trim(0)" in code and "to_thread" in code and "gc.collect" not in code
      and reg is not None and reg.get("id") == "mem_trim" and every is not None and every <= 10 and "hour" not in reg,
      "٢ المجدوِلُ يقلّم الذاكرةَ كلَّ عشر دقائق في خيطٍ جانبيّ، بلا جمعٍ كاملٍ يحبس الحلقة",
      f"الموعد {reg} · كلَّ {every} دقائق" if reg else "لا ‏mem_trim")

# ٣ التقليمُ يُعيد فعلاً
HARNESS = r'''
import asyncio, json, random
from app.scheduler import scheduler as S
random.seed(7)
blocks = [bytes(random.randrange(600, 60000)) for _ in range(4500)]       # كتلٌ متوسّطة: فوق ‏pymalloc ودون ‏mmap
keep = blocks[::40]                                                       # يبقى جزءٌ مبعثرٌ فتتجزّأ الكومة
del blocks
r0 = S._rss_mb()
out = asyncio.run(S.job_mem_trim())
print("RESULT " + json.dumps({"before": r0, **out}))
'''
if fn:
    work = Path(tempfile.mkdtemp(prefix="sp_d932_"))
    envv = dict(os.environ, PYTHONPATH=str(B), SP_STATE_DIR=str(work), LASTGOOD_PATH=str(work / "lg.json"), JWT_SECRET="d932-test-secret",
                APP_PASSWORD="pw-d932", SCHEDULER_ENABLED="false", TELEGRAM_ENABLED="false", MALLOC_ARENA_MAX="2")
    try:
        pr = subprocess.run([sys.executable, "-c", HARNESS], cwd=str(work), env=envv, capture_output=True, text=True, timeout=180)
    finally:
        subprocess.run(["rm", "-rf", str(work)])
    line = next((x for x in pr.stdout.splitlines() if x.startswith("RESULT ")), None)
    if not line:
        check(False, "٣ السيناريو يعمل", (pr.stderr.strip().splitlines() or ["?"])[-1][:200])
    else:
        import json
        R = json.loads(line[7:])
        drop = R["before_mb"] - R["after_mb"]
        check(R["released"] == 1 and drop >= 40, "٣ التقليمُ يُعيد إلى النظام ما حرّرته بايثون (كومةٌ مجزّأة)",
              f"{R['before_mb']} ← {R['after_mb']} م.ب (−{drop})")
else:
    check(False, "٣ التقليمُ يُعيد فعلاً", "لا ‏job_mem_trim")
print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)

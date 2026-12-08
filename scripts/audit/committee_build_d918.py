#!/usr/bin/env python3
"""حارسُ D918 — التدقيق F-45: فحوصٌ تفتح الواجهةَ مبنيّةً تتخطّى نفسَها بصمتٍ في كلّ جولة.

‏live_screen · deals_screen · reports_screen تخدم ‏frontend/build لمتصفّحٍ حقيقيّ — ولم يكن في اللجنة بناءٌ، فكانت كلٌّ منها تطبع
«تعذّر الفحص: لا بناءَ للواجهة» وتخرج 0 (قِيس: الجولة 126 — ثلاثُ تخطّياتٍ في سجلّها، والجولةُ «نظيفة»).

  ١ كلُّ فحصٍ في ‏run.sh يخدم ‏frontend/build يأتي بعد خطوة البناء (‏_build_front) — لا قبلها ولا بدونها
  ٢ خطوةُ البناء تحمل وسمَ الجولة وتحصده (‏D889 · D882)، وتعذّرُها ‏FAIL لا تخطٍّ صامت، والمجلّدُ متجاهَلٌ في git
  ٣ وبصمةُ ‏D792 لا تشمل ‏frontend/build (البناءُ أثناء الجولة لا يُغيّر «الشجرة»)

    python3 scripts/audit/committee_build_d918.py
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
A = ROOT / "scripts/audit"
fail = 0


def check(ok, label, det=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {det}" if det else ""))


run = (A / "run.sh").read_text(encoding="utf-8")
lines = run.splitlines()
# ‏D963: ومن يقرأ البناءَ بمسارٍ آخر (‏join(FRONT, "build"…)) كحارس الويدجت D950 — كان قبل البناء فقرأ بناءَ الجولة السابقة (اللجنة 157)
users = sorted(p.name for p in A.glob("*.mjs") if re.search(r'join\((?:ROOT,\s*"frontend"|FRONT),\s*"build"', p.read_text(encoding="utf-8")))
build_at = next((i for i, l in enumerate(lines) if re.match(r"\s*_build_front\s*\|\|", l)), -1)
pos = {u: next((i for i, l in enumerate(lines) if re.match(rf"\s*_node scripts/audit/{re.escape(u)}\b", l)), -1) for u in users}
bad = [u for u, i in pos.items() if i < 0 or i < build_at or build_at < 0]
check(len(users) >= 3 and not bad, "١ كلُّ فحصٍ يفتح الواجهةَ مبنيّةً يأتي بعد خطوة البناء في اللجنة",
      f"الفحوص: {users} · البناءُ في السطر {build_at + 1}" + (f" · قبله أو بدونه: {bad}" if bad else ""))

fn = run[run.find("_build_front() {"):]
fn = fn[:fn.find("\n}\n") + 3]
gi = (ROOT / ".gitignore").read_text(encoding="utf-8")
check('SP_AUDIT_TAG="$_tag"' in fn and '_reap "$_tag"' in fn and "FAIL ‏D918" in fn and "return 1" in fn
      and "--outDir build" in fn and re.search(r"(?m)^build/$", gi),
      "٢ البناءُ يحمل وسمَ الجولة ويُحصد، وتعذّرُه ‏FAIL لا تخطٍّ، والمجلّدُ متجاهَلٌ في git")
fp = run[run.find("_tree_fp() {"):]
fp = fp[:fp.find("\n}\n")]
check("frontend/src" in fp and "frontend/build" not in fp and " frontend " not in fp,
      "٣ بصمةُ ‏D792 لا تشمل ‏frontend/build — البناءُ أثناء الجولة لا يُغيّر الشجرةَ المحكومَ عليها")
print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)

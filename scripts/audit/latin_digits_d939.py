#!/usr/bin/env python3
"""حارسُ D939 — «الأرقامُ لاتينيّة» (CLAUDE.md · العرض): لا رقمَ هنديّاً (٠–٩ · ۰–۹) في نصٍّ يراه المستخدم.

قِيس في تدقيق المرحلة الحادية عشرة (2026-12-05): سبعةُ نصوصٍ في الواجهة («عن قمّة ٥٢ أسبوعاً» · «متوسّط ٥٠ / ٢٠٠» · «آخر ١٢ شهراً» ·
«جيّدة عند ٧٠ / متوسّطة عند ٤٥») وخمسُ رسائلَ وتسمياتٍ من الخادم («الحدّ ٥ ميجابايت» ×2 · «بين صفر و٥٠٠٪» · «تخفيفُ الحصّة (٣ سنوات)» ·
«توزيعات ١٢ شهراً ÷ السعر»).

  ١ الواجهة: لا رقمَ هنديّاً في نصٍّ مرئيّ — خارج التعليقات وتعابير التحويل (إدخالُ المستخدم بأرقامه يُحوَّل إلى لاتينيّة، وذاك صوابٌ مقصود)
  ٢ الخادم: لا رقمَ هنديّاً في نصٍّ يصل المستخدم — خارج التوثيق وتوجيهات النموذج وجداول التحويل ومفاتيح المعايرة الداخليّة

    python3 scripts/audit/latin_digits_d939.py
"""
import ast
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
IND = re.compile("[٠-٩۰-۹]")
fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {detail}" if detail else ""))


# ١ الواجهة
front = []
for p in (ROOT / "frontend" / "src").rglob("*.tsx"):
    s = p.read_text(encoding="utf-8")
    s = re.sub(r"\{/\*.*?\*/\}", lambda m: "\n" * m.group(0).count("\n"), s, flags=re.S)
    s = re.sub(r"/\*.*?\*/", lambda m: "\n" * m.group(0).count("\n"), s, flags=re.S)
    for i, line in enumerate(s.splitlines(), 1):
        line = re.sub(r"(^|[^:])//.*$", r"\1", line)
        line = re.sub(r"/(?:\\.|\[[^\]]*\]|[^/\n])+/[gimsuy]*", "", line)        # تعابيرُ التحويل ‎/[٠-٩]/g‎
        if IND.search(line):
            front.append(f"{p.relative_to(ROOT).as_posix()}:{i}")
check(not front, "١ الواجهة: لا رقمَ هنديّاً في نصٍّ مرئيّ", " · ".join(front[:8]) or "نظيف")

# ٢ الخادم
SKIP_FILES = {"app/data/archetype_spec.py"}            # مفاتيحُ معايرةٍ داخليّة — لا تُعرض
back = []
for p in (ROOT / "backend" / "app").rglob("*.py"):
    rel = p.relative_to(ROOT / "backend").as_posix()
    if rel in SKIP_FILES:
        continue
    try:
        t = ast.parse(p.read_text(encoding="utf-8"))
    except SyntaxError:
        continue
    docs = {id(n.value) for n in ast.walk(t) if isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant)}
    for n in ast.walk(t):
        if not (isinstance(n, ast.Constant) and isinstance(n.value, str)) or id(n) in docs or not IND.search(n.value):
            continue
        v = n.value.strip()
        if re.fullmatch(r"[0-9٠-٩۰-۹٫٬.,]+", v):                       # جدولُ تحويل
            continue
        if re.search(r"\[[^\]]*[٠-٩۰-۹]-[٠-٩۰-۹][^\]]*\]", v):          # تعبيرٌ يلتقط أرقامَ المستخدم ليحوّلها
            continue
        if len(v) > 160 or re.match(r"^(أنت|مهمتك|اكتب|صُغ)", v):        # توجيهٌ للنموذج — لا يُعرض
            continue
        back.append(f"{rel}:{n.lineno} «{v[:40]}»")
check(not back, "٢ الخادم: لا رقمَ هنديّاً في نصٍّ يصل المستخدم", " · ".join(back[:6]) or "نظيف")
print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)

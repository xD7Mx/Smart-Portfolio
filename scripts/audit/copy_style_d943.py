#!/usr/bin/env python3
"""حارسُ D943 — دليلُ الصياغة (‏docs/COPY_STYLE.md) من صميم المشروع لا من الذاكرة.

المالك (2026-12-05): «صياغةُ الكلام أريدها من صميم البنية التحتية لمشروع التطبيق حتى لا نقع في تفاهات عند استحداث فكرةٍ جديدة أو قسمٍ جديد».

  ١ الدليلُ موجودٌ بقوالبه وقاموسه، ومذكورٌ في CLAUDE.md
  ٢ لا لفظَ عاميّاً ولا ضميرَ تملّكٍ لنظامٍ في نصٍّ يراه المستخدم — واسمُ «صقر» وحده — الواجهة ورسائل الخادم وسجلّاته
  ٣ اسمُ القسم واحدٌ للحسابات كلّها: «التداول الآلي» للمالك وللعضو

    python3 scripts/audit/copy_style_d943.py
"""
import ast
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {detail}" if detail else ""))


# ١ الدليل
doc = ROOT / "docs" / "COPY_STYLE.md"
claude = (ROOT / "CLAUDE.md").read_text(encoding="utf-8")
txt = doc.read_text(encoding="utf-8") if doc.exists() else ""
check(bool(txt) and "## القوالب" in txt and "## القاموس" in txt and "docs/COPY_STYLE.md" in claude,
      "١ دليلُ الصياغة بقوالبه وقاموسه، ومذكورٌ في CLAUDE.md")

# ٢ المعجمُ الممنوع — كلماتٌ تامّة بعد نزع التشكيل
TASH = re.compile("[ً-ْـ‏‎]")
BANNED = {
    # عاميّة
    "خل", "خلي", "خليه", "حط", "وش", "ايش", "إيش", "حقك", "حقي", "يبغى", "تبغى", "تبي", "ابي", "أبي", "عشان", "علشان",
    "ليش", "هيك", "شلون", "وايد", "الحين", "اوكي", "أوكي", "زي", "اللي",
    # ضميرُ تملّكٍ لنظامٍ أو ميزة
    "دفترك", "دفتري",
}
# اسمُ النظام «صقر» بلا ضمير تملّك (المالك 2026-12-05: «لا أريد رؤيتها») — تُبنى الصيغُ الممنوعة ولا تُكتب
BANNED |= {"صقر" + s for s in ("ي", "ك", "كم", "نا")}


def words(s: str):
    return [w for w in re.split(r"[^؀-ۿ]+", TASH.sub("", s)) if w]


def visible_tsx():
    for p in (ROOT / "frontend" / "src").rglob("*.tsx"):
        s = p.read_text(encoding="utf-8")
        s = re.sub(r"\{/\*.*?\*/\}", lambda m: "\n" * m.group(0).count("\n"), s, flags=re.S)
        s = re.sub(r"/\*.*?\*/", lambda m: "\n" * m.group(0).count("\n"), s, flags=re.S)
        for i, line in enumerate(s.splitlines(), 1):
            line = re.sub(r"(^|[^:])//.*$", r"\1", line)
            for m in re.finditer(r'"([^"\n]*)"|>([^<>{}\n]+)<|`([^`\n]*)`', line):
                yield f"{p.relative_to(ROOT).as_posix()}:{i}", "".join(g or "" for g in m.groups())


def visible_py():
    for p in (ROOT / "backend" / "app").rglob("*.py"):
        try:
            t = ast.parse(p.read_text(encoding="utf-8"))
        except SyntaxError:
            continue
        docs = {id(n.value) for n in ast.walk(t) if isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant)}
        # معاجمُ فهم ما يكتبه المستخدم (‏«وش اشتري» ⇒ نيّةُ الشراء) — تُطابِق مدخلاتِه ولا تُعرض عليه
        for n in ast.walk(t):
            if isinstance(n, (ast.Tuple, ast.List, ast.Set)) and sum(isinstance(e, ast.Constant) and isinstance(e.value, str) for e in n.elts) >= 3:
                docs.update(id(e) for e in n.elts)
            if isinstance(n, ast.Call) and sum(isinstance(e, ast.Constant) and isinstance(e.value, str) for e in n.args) >= 3:
                docs.update(id(e) for e in n.args)                       # ‏_has(q, "وش اشتري", …) — مطابقةُ مدخلات
        for n in ast.walk(t):
            if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docs:
                v = n.value.strip()
                if len(v) > 160 or re.match(r"^(أنت|مهمتك|اكتب|صُغ)", v):      # توجيهٌ للنموذج — لا يُعرض
                    continue
                yield f"{p.relative_to(ROOT).as_posix()}:{n.lineno}", v


hits = []
for where, text in list(visible_tsx()) + list(visible_py()):
    bad = sorted({w for w in words(text) if w in BANNED})
    if bad:
        hits.append(f"{where} «{'، '.join(bad)}»")
check(not hits, "٢ لا لفظَ عاميّاً ولا ضميرَ تملّكٍ لنظامٍ في نصٍّ يراه المستخدم", " · ".join(hits[:6]) or "نظيف")

# ٣ اسمُ القسم واحد
wp = (ROOT / "frontend" / "src" / "pages" / "WatchlistPage.tsx").read_text(encoding="utf-8")
owner = re.search(r'TABS = \[.*?\["lab", "([^"]+)"', wp)
member = re.search(r'MEMBER_TABS = \[.*?\["saqr", "([^"]+)"', wp)
check(bool(owner and member) and owner.group(1) == member.group(1) == "التداول الآلي",
      "٣ اسمُ القسم واحدٌ للحسابات كلّها: «التداول الآلي»", f"المالك «{owner.group(1) if owner else '؟'}» · العضو «{member.group(1) if member else '؟'}»")
# ٤ «صقر» مع ضمير تملّك لا يرد في أيّ ملفٍّ من المشروع — ولا في تعليقٍ أو سجلّ (المالك: «لا أريد رؤيتها»)
SAQR_POSS = {"صقر" + s for s in ("ي", "ك", "كم", "نا")}
found = []
for p in ROOT.rglob("*"):
    if not p.is_file() or {".git", "node_modules", "dist"} & set(p.parts) or p.suffix not in {".py", ".ts", ".tsx", ".mjs", ".js", ".md", ".json", ".sh", ".css", ".yml", ".html"}:
        continue
    try:
        s = p.read_text(encoding="utf-8")
    except Exception:
        continue
    if any(w in SAQR_POSS for w in words(s)):
        found.append(p.relative_to(ROOT).as_posix())
check(not found, "٤ «صقر» بلا ضمير تملّكٍ في المشروع كلّه — شيفرةً وتعليقاً وسجلّاً", " · ".join(found[:6]) or "نظيف")
print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)

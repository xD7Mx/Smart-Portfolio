#!/usr/bin/env python3
"""D988 — مكتباتُ الواجهة لا تدخل المستودع أبداً، ولو رابطاً.
في D986 كانت ‏frontend/node_modules في شجرة العمل الجانبية رابطاً (‏symlink) إلى مكتبات الشجرة الرئيسية، وقاعدةُ التجاهل
«node_modules/» تطابق المجلّدات وحدها — فدخل الرابطُ الإيداعَ بـ‏git add -A ودُفع، ولمّا تقدّمت الشجرةُ الرئيسيةُ إليه حذف git
مجلّدَ المكتبات المتجاهَلَ ووضع مكانه رابطاً يشير إلى نفسه. فالفحص:
  ١ لا مسارَ متتبَّعاً فيه مكوّنٌ اسمُه node_modules
  ٢ قاعدةُ التجاهل تطابق node_modules ملفّاً أو رابطاً لا مجلّداً وحده
    python3 scripts/audit/repo_hygiene_d988.py
"""
import subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
fail = 0


def say(ok, label, detail=""):
    global fail
    fail |= not ok
    print(f"{'PASS' if ok else 'FAIL'} {label}{' — ' + detail if detail else ''}")


files = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-z"], capture_output=True).stdout.decode("utf-8", "replace").split("\0")
bad = [f for f in files if f and "node_modules" in f.split("/")]
say(not bad, "١ لا مسارَ متتبَّعاً باسم node_modules — لا مكتباتٍ ولا رابطاً إليها", ", ".join(bad[:5]))

# مسارٌ غيرُ موجود يُعامَل ملفّاً لا مجلّداً — فيطابقه «node_modules» ولا يطابقه «node_modules/»
probe = "frontend/node_modules"
r = subprocess.run(["git", "-C", str(ROOT), "check-ignore", "-q", "--no-index", "--", "zz_d988_probe/" + probe], capture_output=True)
say(r.returncode == 0, "٢ قاعدةُ التجاهل تطابق node_modules رابطاً أو ملفّاً لا مجلّداً وحده (‏node_modules لا ‏node_modules/)")

print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)

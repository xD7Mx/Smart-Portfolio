#!/usr/bin/env python3
"""حارسُ D1097 — فحوصُ الواجهة التي سقطت بانتظارٍ ثابتٍ بعد فتح الصفحة تنتظر عناصرَها نفسَها (‏D1081 ثمّ D1097).

saqr_tabs_d1036 (١ على الحاسوب الفاتح) سقط في جولة اللجنة 272 بقائمة تبويباتٍ فارغةٍ كلِّها ونجح في بقيّة الجولة — العلّةُ نفسُها التي أسقطت
saqr_mirror_ui_d935 وui_d677 (‏D1081): مهلةٌ ثابتةٌ بعد فتح الصفحة وسط لجنةٍ مزدحمة.
  ١ لكلّ فتحٍ أو إعادة تحميلٍ في saqr_tabs_d1036 انتظارٌ لعنصرٍ بعينه في الأسطر الثلاثة التي تليه — لا مهلةٌ ثابتةٌ وحدها
  ٢ وانتظارا D1081 لتبويبات الغرفة باقيان في saqr_mirror_ui_d935 وui_d677
(وفي فحوص الواجهة الأخرى مهلٌ ثابتةٌ لم تسقط — لا تُمسّ بلا سببٍ مقيس.)
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FILES = ["saqr_tabs_d1036.mjs"]
fail = 0
for name in FILES:
    lines = (ROOT / "scripts/audit" / name).read_text(encoding="utf-8").splitlines()
    bad = []
    for i, ln in enumerate(lines):
        if "page.goto(" in ln or "page.reload(" in ln:
            nxt = "\n".join(lines[i:i + 4])
            if "waitForTimeout" in nxt and "waitForSelector" not in nxt and "waitForFunction" not in nxt:
                bad.append(i + 1)
    ok = not bad
    fail |= not ok
    print(f"{'PASS' if ok else 'FAIL'} ١ {name}: كلُّ فتحٍ وإعادةِ تحميلٍ يتبعه انتظارُ عنصرٍ بعينه{' — أسطرٌ بمهلةٍ ثابتةٍ وحدها: ' + str(bad) if bad else ''}")
for name in ("saqr_mirror_ui_d935.mjs", "ui_d677.mjs"):
    t = (ROOT / "scripts/audit" / name).read_text(encoding="utf-8")
    ok = "waitForSelector" in t and "room-tab" in t
    fail |= not ok
    print(f"{'PASS' if ok else 'FAIL'} ٢ {name}: انتظارُ تبويبات الغرفة (‏D1081) باقٍ")
print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(1 if fail else 0)

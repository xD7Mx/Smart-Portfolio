#!/usr/bin/env python3
"""‏D1009 (المالك 2026-12-11): «متوسّطُ 50 اجعل لونَه برتقالياً بشكلٍ افتراضيّ، وأعطِ متوسّطَ 100 لوناً آخرَ بديلاً في إعدادات دحم،
واجعله افتراضياً يعملان 20 و50».

١ الافتراضُ: متوسّطا 20 و50 ظاهران، و100 و200 و400 خيار.
٢ اللون: الخمسون برتقاليٌّ (‎#ff9800‎) في المظهرين، والمئةُ لونٌ آخرُ غيرُ برتقاليٍّ ولا مكرَّر (رموزُ الرسم ‎--pc-*‎ وجدولُ ألوان دحم).
٣ الترحيلُ مرّةً واحدة: الإعداداتُ المحفوظةُ قبله يظهر فيها المتوسّطان ويعود لونا 50 و100 إلى افتراضهما — ثمّ ما يختاره المالكُ يبقى.
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
F = ROOT / "frontend/src"
fail = 0


def check(ok, label, det=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {det}" if det else ""))


d7 = (F / "components/analysis/d7m.ts").read_text(encoding="utf-8")
pc = (F / "components/chart/ProChart.tsx").read_text(encoding="utf-8")
css = (F / "styles/globals.css").read_text(encoding="utf-8")

m = re.search(r"ema20: (\w+), ema50: (\w+), ema100: (\w+), ema200: (\w+), ema400: (\w+),", d7)
check(m is not None and m.groups() == ("true", "true", "false", "false", "false"),
      "١ متوسّطا 20 و50 يعملان افتراضاً، و100 و200 و400 خيارٌ في الإعدادات", str(m.groups() if m else "—"))

rows = re.findall(r"--pc-ema20: (#[0-9a-f]{6}); --pc-ema50: (#[0-9a-f]{6}); --pc-ema100: (#[0-9a-f]{6}); --pc-ema200: (#[0-9a-f]{6}); --pc-ema400: (#[0-9a-f]{6});", css, re.I)
tbl = re.search(r'\["ema50", "EMA 50", "([^"]+)"\], \["ema100", "EMA 100", "([^"]+)"\]', d7)
ok2 = len(rows) >= 2 and all(r[1].lower() == "#ff9800" and r[2].lower() != "#ff9800" and len({x.lower() for x in r}) == 5 for r in rows) \
    and tbl is not None and tbl.group(1) == "--gauge-warn" and tbl.group(2) != "--gauge-warn"
check(ok2, "٢ الخمسون برتقاليٌّ في المظهرين، والمئةُ لونٌ آخرُ لا يتكرّر — في رموز الرسم وجدول ألوان دحم",
      " | ".join("50=" + r[1] + " 100=" + r[2] for r in rows) + (f" · جدول {tbl.groups()}" if tbl else ""))

blk = re.search(r"if \(\(Number\(sv\.fibV\) \|\| 1\) < 7\) \{([\s\S]*?)\n      \}", pc)
b = blk.group(1) if blk else ""
check(bool(blk) and "m.ema20 = true; m.ema50 = true;" in b and "ema50: _e50, ema100: _e100" in b and "return { ...m, fibV: 7 };" in pc
      and re.search(r"fibV: 7,", d7) is not None,
      "٣ الترحيلُ مرّةً واحدة — يظهر المتوسّطان ويعود لونا 50 و100 إلى افتراضهما، ثمّ ما يختاره المالكُ يبقى")

print("\nالنتيجة:", "عطب ✖" if fail else "نظيف ✔")
sys.exit(fail)

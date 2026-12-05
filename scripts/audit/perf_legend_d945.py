#!/usr/bin/env python3
"""حارسُ D945 — مفتاحُ ألوان «أداء المحفظة»: الأخضرُ «صافي الربح» والآخرُ «رأس المال».

المالك (2026-12-05): «التعريفُ تحت باللون صدمني … الأخضرُ يرمز إلى صافي الربح … والثاني رأسُ المال فقط بدون المضخوخ والمدفوع حتى تكون مرتّبة».

  ١ مفتاحُ العمود الدلاليّ (لونُ الربح أو الخسارة) «صافي الربح»، ومفتاحُ العمود البيج «رأس المال» — كلمتان لا بديلَ لهما
  ٢ لا «المضخوخ» ولا «المدفوع» في الأداة، ولا في تلميح العمود

    python3 scripts/audit/perf_legend_d945.py
"""
import re
import sys
from pathlib import Path

src = (Path(__file__).resolve().parents[2] / "frontend" / "src" / "widgets" / "Widgets.tsx").read_text(encoding="utf-8")
fail = 0


def check(ok, label, detail=""):
    global fail
    fail |= not ok
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {detail}" if detail else ""))


legend = re.findall(r'<i style=\{\{ width: 11, height: 3, borderRadius: 2,[^>]*?background: ([^}]+?) \}\} />([^<]+)</span>', src, re.S)
got = [(bg.strip(), txt.strip()) for bg, txt in legend]
check(len(got) == 2 and "--pos-ink" in got[0][0] and got[0][1] == "صافي الربح" and "--paid" in got[1][0] and got[1][1] == "رأس المال",
      "١ المفتاح: الأخضرُ «صافي الربح» والبيجُ «رأس المال»", repr([t for _, t in got]))
bad = [w for w in ("المضخوخ", "المضخوخة", '"المدفوع"') if w in src]
check(not bad, "٢ لا «المضخوخ» ولا «المدفوع» في الأداة ولا تلميحِها", "، ".join(bad) or "نظيف")
print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)

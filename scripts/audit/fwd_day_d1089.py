#!/usr/bin/env python3
"""حارسُ D1089 — تعظيمُ القيمة بحدٍّ لليوم كلِّه (المالك 2026-12-17: «اعتمد 3 بالمئة»، بعد تصحيح القياس: 5٪ بحدٍّ لكلّ صفقة يبلغ هبوطُها
−63٪ لأنّ صفقاتِ اليوم الواحد متلازمة، و3٪ لليوم كلِّه تُبقي الشهورَ الخضراء 67٪ وأعمقَ هبوطٍ −41٪ — ‏system.py · ‏H037).

  ١ حدُّ اليوم: ربعُ المحفظة الصغيرة حتى 200$، ثمّ 200$، ثمّ 3٪ منها متى زادت على 6,667$ (10,000$ ⇐ 300$ · 50,000$ ⇐ 1,500$)
  ٢ صفقاتُ التدفّق في اليوم تتقاسم حدَّه ولا يأخذ كلٌّ منها حدّاً كاملاً (‏fwd_d1024 ٣ · ٣ج)
  ٣ «المسارات» تعرض للتدفّق «حدّ اليوم» بالقاعدة نفسِها، والفرضيّةُ ‏H037 معتمدةٌ بقرارها
"""
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d1089_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
from app.services import saqr_trader as T          # noqa: E402

fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}{' — ' + detail if detail else ''}")


v = {e: round(T.fwd_budget(e), 2) for e in (100, 800, 4000, 6666, 10000, 50000)}
check(v == {100: 25.0, 800: 200.0, 4000: 200.0, 6666: 200.0, 10000: 300.0, 50000: 1500.0},
      "١ حدُّ اليوم: ربعُ الصغيرة ثمّ 200$ ثمّ 3٪ فوق 6,667$ (10,000$ ⇐ 300$ · 50,000$ ⇐ 1,500$)", str(v))
src = (ROOT / "backend/app/services/saqr_trader.py").read_text(encoding="utf-8")
check("left = max(0.0, budget - spent)" in src and "qty = path_qty(st, ask, left)" in src and "left = max(0.0, left - float(p.get(\"cost\") or 0))" in src
      and "left < FWD_MIN_ASK * 100" in src,
      "٢ صفقاتُ التدفّق في اليوم تتقاسم حدَّه (ما أُنفق اليوم يُطرح، ويقف المسارُ متى نفد)")
paths = (ROOT / "frontend/src/components/saqr/SaqrPaths.tsx").read_text(encoding="utf-8")
H = {h["id"]: h for h in json.loads((ROOT / "docs/saqr_hypotheses.json").read_text(encoding="utf-8"))["hypotheses"]}
h = H.get("H037") or {}
check("(s.equity || 0) * 0.03" in paths and paths.count("limit: dayLimit") == 1 and '"fwd", name: "المضاربة اليومية"' in paths
      and h.get("status") == "adopted" and "D1089" in (h.get("ref") or []) and h.get("source") == "المالك",
      "٣ «المسارات» تعرض الحدَّ بالقاعدة نفسِها للفجوة، ومكانُ التدفّق المضاربةُ اليومية بحصّتها (‏D1232)، و‏H037 معتمدةٌ بقرار المالك")
print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)

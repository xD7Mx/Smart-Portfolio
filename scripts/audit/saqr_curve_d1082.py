#!/usr/bin/env python3
"""حارسُ D1082 — التمويلُ لا يظهر ربحاً في منحنى صقر (المالك 2026-12-17 رفع المحفظةَ 195.35$ ⇐ 1,000$ من «قيمة المحفظة»:
فقفز المنحنى عموديّاً وصار أخضرَ وصافي الربح ‏−54.65$).

  ١ كلُّ نقطةٍ قبل التمويل تُرفع بقدره: أوّلُ المنحنى 250 + 804.65 = 1,054.65 (صافي المساهمات) وآخرُه 1,000 — فهو أحمرُ هابطٌ كصافي الربح
  ٢ النقاطُ بعد التمويل كما هي، والسحبُ (تمويلٌ سالب) يُخفض ما قبله بقدره
  ٣ بلا تمويلٍ فالمنحنى كما كان بايتاً ببايت — والدفترُ نفسُه لا يُمسّ (التعديلُ في العرض وحده)
"""
import copy
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d1082_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
from app.services import saqr_trader as T          # noqa: E402

fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}{' — ' + detail if detail else ''}")


# ١
st = T.fresh(250, True, "us")
st["cash"] = 195.35
st["equity"] = [["2026-12-15T15:00:00+00:00", 250.0], ["2026-12-16T15:00:00+00:00", 230.0], ["2026-12-16T20:00:00+00:00", 195.35]]
T.apply_settings(st, {"equity_to": 1000})
st["fundings"][-1]["at"] = "2026-12-17T14:00:00+00:00"           # وقتُ التمويل ثابتٌ في الحارس — لا يتبع ساعةَ التشغيل
st["equity"].append(["2026-12-17T15:00:00+00:00", 1000.0])
raw = copy.deepcopy(st["equity"])
T.save(st)
c = T.view("us")["equity_curve"]
check([p[1] for p in c] == [1054.65, 1034.65, 1000.0, 1000.0] and c[-1][1] == round(T.equity(T.load("us")), 2) and c[0][1] > c[-1][1],
      "١ ما قبل التمويل يُرفع بقدره (250 ⇐ 1,054.65 = صافي المساهمات) وآخرُه القيمةُ الآن 1,000 — المنحنى هابطٌ كصافي الربح ‏−54.65", str([p[1] for p in c]))

# ٢
fl = [{"at": "2026-12-16T00:00:00+00:00", "delta": 500.0}, {"at": "2026-12-17T00:00:00+00:00", "delta": -100.0}]
pts = [["2026-12-15T15:00:00+00:00", 100.0], ["2026-12-16T15:00:00+00:00", 600.0], ["2026-12-17T15:00:00+00:00", 500.0]]
check(T.net_curve(pts, fl) == [["2026-12-15T15:00:00+00:00", 500.0], ["2026-12-16T15:00:00+00:00", 500.0], ["2026-12-17T15:00:00+00:00", 500.0]],
      "٢ ما بعد التمويل كما هو، والسحبُ يُخفض ما قبله — منحنى بلا ربحٍ ولا خسارةٍ يبقى مستوياً", str(T.net_curve(pts, fl)))

# ٣
check(T.net_curve(pts, []) is pts and T.load("us")["equity"] == raw,
      "٣ بلا تمويلٍ فالمنحنى كما كان، والدفترُ نفسُه لا يُمسّ — التعديلُ في العرض وحده")

print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)

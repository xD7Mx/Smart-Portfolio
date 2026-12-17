#!/usr/bin/env python3
"""حارسُ D1085 — «أسحب منه مبالغَ الربح بشكلٍ طبيعيٍّ كأيّ حسابٍ أموّله وأصرف منه — صقرٌ مسؤولُ الربح عن رأس المال الموجود» (المالك 2026-12-17).

  ١ عائدُ صقر مركَّبٌ بين التمويلات: 250 ⇐ 195.35 ثمّ تمويلٌ إلى 1,000 ثمّ 905.05 = (195.35÷250)×(905.05÷1,000) − 1 = −29.28٪ — لا الإيداعُ ربحٌ
     ولا يُخفي خسارةَ ما قبله؛ وبلا تمويلٍ هو القيمةُ ÷ رأس المال − 1 نفسُه
  ٢ سحبُ الربح فوق المساهمات مقبول: 200 ⇐ 1,000 بالربح ثمّ «القيمةُ الآن 100» ⇐ صافي المساهمات −700 وصافي الربح 800 كما كان،
     والعائدُ ‏+400٪ لا يتغيّر بالسحب، والهدفُ لا ينقلب سالباً، والتقدّمُ بلا خطأ
  ٣ تمويلٌ قديمٌ بلا قيمةٍ قبله يُقرأ من المنحنى، والسحبُ فوق النقد الحرّ ما زال مرفوضاً، والقيمةُ المكتوبةُ بين 10 و1,000,000
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d1085_")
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
T.apply_settings(st, {"equity_to": 1000})
st["cash"] = 905.05
plain = T.fresh(250, True, "us"); plain["cash"] = 300.0
check(T.twr(st) == -29.28 and st["fundings"][-1].get("eq") == 195.35 and T.twr(plain) == 20.0,
      "١ ‏250 ⇐ 195.35 ثمّ تمويلٌ إلى 1,000 ثمّ 905.05: العائدُ ‏−29.28٪ (لا الإيداعُ ربح)، وبلا تمويلٍ ‏+20٪ كالقيمة ÷ رأس المال",
      f"{T.twr(st)} · {T.twr(plain)}")

# ٢
w = T.fresh(200, True, "us")
w["cash"] = 1000.0
r0, pl0 = T.twr(w), T.equity(w) - w["capital"]
done = T.apply_settings(w, {"equity_to": 100})
T.save(w)
v = T.view("us")
check(done and w["capital"] == -700 and abs((T.equity(w) - w["capital"]) - pl0) < 1e-6 and r0 == 400.0 and T.twr(w) == 400.0
      and w["goal"] > 0 and v["pl"] == 800 and v["pl_pct"] == 400.0 and v["progress"] is None,
      "٢ سحبُ الربح فوق المساهمات (1,000 ⇐ 100): صافي المساهمات ‏−700 وصافي الربح 800 كما كان، والعائدُ ‏+400٪ لا يتغيّر، والهدفُ موجب، والعرضُ بلا خطأ",
      f"رأس المال {w['capital']} · ربح {v['pl']} · عائد {v['pl_pct']} · هدف {w['goal']}")

# ٣
old = T.fresh(250, True, "us")
old["equity"] = [["2026-12-16T20:00:00+00:00", 195.35]]
old["fundings"] = [{"at": "2026-12-17T14:00:00+00:00", "delta": 804.65, "budget": 1054.65}]
old["capital"], old["cash"] = 1054.65, 905.05
try:
    T.apply_settings(T.fresh(100, True, "us"), {"equity_to": 5})
    low = False
except ValueError:
    low = True
over_cash = T.fresh(100, True, "us")
T.buy(over_cash, {"contract": "F270115C00012000", "symbol": "F", "type": "call", "ask": 0.5, "bid": 0.5}, 1, ["x"])
try:
    T.apply_settings(over_cash, {"equity_to": 20})
    over = False
except ValueError:
    over = True
check(T.twr(old) == -29.28 and low and over,
      "٣ تمويلٌ قبل ‏D1085 يُقرأ من آخر نقطةٍ قبله في المنحنى، والقيمةُ دون 10 مرفوضة، والسحبُ فوق النقد الحرّ مرفوض", f"{T.twr(old)}")

print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)

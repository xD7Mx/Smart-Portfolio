#!/usr/bin/env python3
"""حارسُ D845 — فرصُ صقر (المالك 2026-11-30): «صقر عقيم… يبحث بحاجتين: التحليلُ الأساسيّ أوّلاً — شركةٌ جودتُها الماليةُ ممتازة — ثمّ
الفنيّ في مؤشّر دحم يوميّاً أو أسبوعيّاً، ويتنبّأ بنقطة الانعكاس… الفرصُ لازم تكون موجودة… ونسبةُ النجاح 90٪ لا تحتاجها».
  ١ انعكاسٌ متوقَّع: السعرُ عند منطقة الدعم أو الوسط في مؤشّر دحم وStoch RSI في تشبّعٍ بيعيٍّ يوميّاً أو أسبوعيّاً ⇐ فرصةٌ قبل اكتمال التقاطع
    (بوقفٍ تحت المنطقة ومستهدفِ المنطقة التالية، وعائدٍ ≥ 1)؛ وتصحيحٌ ضحلٌ بلا تشبّع ⇐ لا شيء. ولا يعلو التنبّؤُ الفرصةَ المكتملة.
  ٢ في المسح: يُقرأ الانعكاسُ حيث لم يجد الرسمُ فرصةً مكتملة — وفي السعوديّ للشركة الممتازة ماليّاً وحدها (‏≥ 80)؛ والقديمُ باقٍ.
  ٣ حدُّ النجاح 90٪ يُرفع مرّةً بأمر المالك — ويبقى له أن يضبطه بعدها.

    python3 scripts/audit/saqr_opps_d845.py
"""
import datetime as dt
import json
import os
import pathlib
import random
import sys
import tempfile

_SB = tempfile.mkdtemp(prefix="sp_d845_")
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
os.environ["SP_STATE_DIR"] = _SB
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
fail = 0


def check(ok, label, det=""):
    global fail
    fail |= not ok
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {det}" if det else ""))


from app.services import chart_tech as T   # noqa: E402


def series(frac, n_drop=18, seed=1):
    random.seed(seed)
    cl, p = [], 50.0
    for _ in range(240):
        p *= 1 + 0.003 + random.uniform(-0.01, 0.01)
        cl.append(p)
    tgt, start = max(cl) * frac, cl[-1]
    cl += [start + (tgt - start) * i / n_drop for i in range(1, n_drop + 1)]
    d0, out = dt.date(2025, 1, 1), []
    for i, c in enumerate(cl):
        o = c * (1 + random.uniform(-0.004, 0.004))
        out.append({"date": (d0 + dt.timedelta(days=i)).isoformat(), "open": o, "high": max(o, c) * 1.006, "low": min(o, c) * 0.994, "close": c, "volume": 1e6})
    return out


a = T.anticipate(series(0.7), saudi=True)
none = T.anticipate(series(0.9), saudi=True)
check(a and a["setup"].startswith("انعكاسٌ متوقَّع") and a["quality"] >= 50 and a["quality"] <= 80 and a["rr"] >= 1 and a["stop"] < a["close"] < a["target"]
      and a["side"] == "long" and a["anticipated"] and none is None,
      "١ انعكاسٌ متوقَّعٌ عند منطقة الدعم/الوسط مع تشبّعٍ بيعيّ (يوميّ أو أسبوعيّ) بوقفٍ تحتها ومستهدفٍ فوق، ولا يعلو المكتمل — والتصحيحُ الضحلُ لا شيء",
      f"{(a or {}).get('setup')} {(a or {}).get('quality')} rr {(a or {}).get('rr')}")
cs = (ROOT / "backend/app/services/chart_scan.py").read_text(encoding="utf-8")
check("FIN_EXCELLENT = 80" in cs and 'ok_fin = market == "us" or (fin is not None and fin >= FIN_EXCELLENT)' in cs and "T.anticipate(bars" in cs
      and "fins = fin_scores() if market == \"sa\" else {}" in cs and 'if not r or not r.get("setup") or r["quality"] < MIN_Q:' in cs,
      "٢ في المسح: الانعكاسُ المتوقَّعُ حيث لم يجد الرسمُ فرصةً مكتملة — للشركة الممتازة ماليّاً (‏≥ 80) في السعوديّ؛ والفرصُ المكتملةُ كما كانت")
from app.services import saqr_trader as TR   # noqa: E402
pth = TR._path("us")
os.makedirs(os.path.dirname(pth), exist_ok=True)
json.dump({"capital": 1000, "settings": {"min_win": 90}}, open(pth, "w"))
st = TR.load("us")
first = st["settings"].get("min_win")
st["settings"]["min_win"] = 70
TR.save(st)
check(first == 0 and TR.load("us")["settings"]["min_win"] == 70, "٣ حدُّ النجاح 90٪ يُرفع مرّةً بأمر المالك — ويبقى له ضبطُه بعدها", f"{first} ⇐ 70")
print("\nالنتيجة:", "نظيف ✔" if not fail else "عطب ✖")
sys.exit(fail)

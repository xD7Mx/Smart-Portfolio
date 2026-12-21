#!/usr/bin/env python3
"""حارسُ D1096 — مهارةُ الجهة لا تصنعها قاعدةُ الخروج (كُشف 2026-12-21 قبل نشر مختبرٍ بدليلٍ زائف).

  ١ المهارةُ في intraday5.judge واحدةٌ للقاعدة بإبطال VWAP وبدونه على البيانات نفسِها — فالخروجُ لا يدخل فيها
  ٢ ‏signed يقيس حركةَ الأصل بجهة القاعدة ودلالتَها: موجبةٌ حين تصيب، سالبةٌ حين تخطئ
  ٣ المنهجيّةُ تنصّ على ذلك، و‏H052 · ‏H053 مرفوضتان خارجَ المختبر، ولا مختبرَ كاماريلا في الوسيط
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "scripts/research/saqr_paths"))
import numpy as np              # noqa: E402
import intraday5 as I           # noqa: E402

fail = 0


def check(ok, label, detail=""):
    global fail
    fail |= not ok
    print(f"{'PASS' if ok else 'FAIL'} {label}{' — ' + detail if detail else ''}")


def day(k, drift):
    """يومٌ يفتح عند 100 ويرتفع إلى 101 عند 10:30 (فوق VWAP وافتتاحه) ثمّ يمضي بمقدار ‏drift حتى الإغلاق."""
    m = np.arange(570, 960, 5)
    c = np.where(m < 630, 100 + (m - 570) / 60, 101 + drift * (m - 630) / 330)
    B = np.column_stack([m, c, c + 0.02, c - 0.02, c, np.full(len(m), 1000.0), c])
    return {"d": f"20{20 + k // 300}-{k % 12 + 1:02d}-{k % 28 + 1:02d}", "sym": "SPY", "B": B, "piv": 99.0, "vwap": np.full(len(m), 100.6), "e200": np.full(len(m), 99.0),
            "base": 0.17, "open": 100.0, "orh": 100.5, "orl": 99.9}


rng = np.random.default_rng(7)
days = [day(k, float(rng.normal(0, 0.6))) for k in range(600)]
split = "2021-01-01"
a = I.judge(I.run(days, "الافتتاح", 630, inval=False, syms=("SPY",)), split)[3]
I._C.clear()
b = I.judge(I.run(days, "الافتتاح", 630, inval=True, syms=("SPY",)), split)[3]
check(max(abs(a[0] - b[0]), abs(a[1] - b[1])) < 1e-9, "١ المهارةُ نفسُها بإبطال VWAP وبدونه", f"{a} · {b}")

if hasattr(I, "signed"):
    pick = lambda x: I.signal(x, "الافتتاح", 630)      # noqa: E731
    up = I.signed([day(k, 0.5 + 0.01 * (k % 5)) for k in range(600)], pick, split, ("SPY",))["SPY"][2]
    dn = I.signed([day(k, -0.5 - 0.01 * (k % 5)) for k in range(600)], pick, split, ("SPY",))["SPY"][2]
    check(up[0] > 0 and up[1] > 3 and dn[0] < 0 and dn[1] < -3, "٢ حركةُ الأصل بجهة القاعدة ودلالتُها", f"{up} · {dn}")
else:
    check(False, "٢ حركةُ الأصل بجهة القاعدة ودلالتُها", "لا signed")

M = (ROOT / "docs/SAQR_METHOD.md").read_text(encoding="utf-8")
H = {h["id"]: h for h in json.loads((ROOT / "docs/saqr_hypotheses.json").read_text(encoding="utf-8"))["hypotheses"]}
BM = (ROOT / "backend/app/services/broker_mirror.py").read_text(encoding="utf-8")
check("الجهتان تُقارنان بخروجٍ واحد" in M and all(H.get(k, {}).get("status") == "rejected" and not H[k].get("lab") for k in ("H052", "H053")) and "lab-camarilla" not in BM,
      "٣ المنهجيّةُ تنصّ عليه، و‏H052 · ‏H053 مرفوضتان، ولا مختبرَ كاماريلا")

print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(1 if fail else 0)

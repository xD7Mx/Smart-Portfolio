#!/usr/bin/env python3
"""حارسُ D1095 — القياسُ العادل (المالك 2026-12-19: «إيجادُ فرصة تداولٍ جيدة كلَّ يوم مع مراعاة الجودة»).

أداةُ القياس نفسُها كانت تظلم العقودَ القريبة من السعر وتخلط مهارةَ الجهة باختيار اليوم. هذا الحارسُ يمنع عودةَ ذلك:
  ١ أداةُ البحث اليوميّة (‏everyday.py) تحسب الكلفةَ بالدولار (فارقُ العقد وعمولتُه) لا نسبةً ثابتة، والتقلّبَ لكلّ أجلٍ معايرةً لا رقماً واحداً،
    والوقفَ قبل الهدف في الشمعة الواحدة — وتحسبها حساباً صحيحاً على حالاتٍ معروفة
  ٢ وتفكّك الفضلَ إلى مهارة الجهة (القاعدة − متوسّط الجهتين في اليوم نفسِه) واختيار اليوم — على بياناتٍ مصنوعةٍ يُعرف جوابُها
  ٣ المنهجيّةُ تنصّ على ذلك، و‏H048 معتمدةٌ بقرارها، و‏H049 · ‏H050 · ‏H051 مرفوضةٌ ولا تجري في المختبر
"""
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RES = ROOT / "scripts/research/saqr_paths"
fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}{' — ' + detail if detail else ''}")


sys.path.insert(0, str(RES))
sys.dont_write_bytecode = True
try:
    spec = importlib.util.spec_from_file_location("everyday", RES / "everyday.py")
    E = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(E)
except Exception as e:                                          # noqa: BLE001
    E = None
    check(False, "١ أداةُ البحث تُحمَّل", f"{type(e).__name__}: {e}")

if E:
    # ١ الكلفةُ بالدولار: عقدٌ بدولارٍ يربح إلى 1.20 ⇐ (1.20 − 0.01 − 0.0065) ÷ (1.00 + 0.01 + 0.0065) − 1
    vals = [(1.25, 0.95, 1.20, 0.0)]
    r = E.trade(1.00, vals, 0.01, None, None, False, 0.0, True)
    want = (1.20 - 0.01 - 0.0065) / (1.00 + 0.01 + 0.0065) - 1
    cheap = E.trade(0.10, [(0.12, 0.09, 0.10, 0.0)], 0.01, None, None, False, 0.0, True)
    ok1 = abs(r - want) < 1e-9 and abs(E.COMM - 0.0065) < 1e-12 and E.SPREADS.get("حقيقيّ") == 0.01 and cheap < -0.2
    check(ok1, "١ الكلفةُ بالدولار: عقدٌ بدولارٍ يُغلق عند 1.20 يربح 16.4٪، وعقدٌ بعشرة سنتاتٍ يُغلق كما اشتُري يخسر أكثرَ من الخُمس",
          f"{r * 100:.2f}٪ · {cheap * 100:.1f}٪")
    both = E.trade(1.00, [(2.5, 0.4, 1.0, 0.0)], 0.01, 1.0, 0.5, False, 0.0, True)
    check(both == -0.5 and len(E.IVMS.get(0, ())) >= 3 and len(E.IVMS.get(1, ())) >= 3 and E.IVMS[0] != E.IVMS[1],
          "١ب الوقفُ قبل الهدف في الشمعة الواحدة، والتقلّبُ ثلاثُ معايراتٍ لكلّ أجلٍ لا رقمٌ واحد", f"{both} · {E.IVMS}")

    # ٢ التفكيك على بياناتٍ مصنوعة: كلُّ يومٍ عقدا الجهتين، والقاعدةُ تختار الرابحَ في نصف الأيّام والخاسرَ في الآخر
    def day(d, call_win, sig):
        hi, lo = (2.0, 0.5) if call_win else (0.5, 2.0)
        return {"d": d, "sym": "SPY", "sig": sig, "piv": 0.0,
                "paths": {(0, ivm, c): (1.0, [(9, 0.9, hi if c else lo, 0.0)]) for ivm in E.IVMS[0] for c in (True, False)}}
    up = {"piv": 1, "fh": 1, "gap": 1, "vw": 1, "e200": 1, "reg": 0}
    days = [day(f"2025-01-{k + 1:02d}", True, up) for k in range(10)] + [day(f"2026-01-{k + 1:02d}", False, up) for k in range(10)]
    dc = E.decompose(days, "المحورُ والساعةُ الأولى معاً", 0, ("SPY",))
    sk, sel, _ab = dc[E.IVMS[0][0]]
    check(sk[0] > 0.5 and sk[1] < -0.5 and abs(sel[0]) < 1e-9 and abs(sel[1]) < 1e-9,
          "٢ التفكيك: قاعدةٌ أصابت الجهةَ في نصفٍ وأخطأتها في الآخر تظهر مهارتُها موجبةً ثمّ سالبة، واختيارُ اليوم صفرٌ حين تعمل كلَّ يوم",
          f"الجهة {sk} · اليوم {sel}")

# ٣ المنهجيّة والفرضيّات والقرار
M = (ROOT / "docs/SAQR_METHOD.md").read_text(encoding="utf-8")
H = {h["id"]: h for h in json.load(open(ROOT / "docs/saqr_hypotheses.json", encoding="utf-8"))["hypotheses"]}
R = {d["id"] for d in json.load(open(ROOT / "scripts/audit/registry.json", encoding="utf-8"))["defects"]}
check("بكلفتها الحقيقيّة وتُقارن بالعشوائيّ في اليوم نفسِه" in M and "H049" in M
      and H.get("H048", {}).get("status") == "adopted" and "D1095" in H["H048"].get("ref", []) and "D1095" in R
      and all(H.get(k, {}).get("status") == "rejected" and not H[k].get("lab") for k in ("H049", "H050", "H051")),
      "٣ المنهجيّةُ تنصّ على الكلفة الحقيقيّة والعشوائيّ في اليوم نفسِه، و‏H048 معتمدةٌ بقرارها D1095، و‏H049–H051 مرفوضةٌ خارجَ المختبر")

print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)

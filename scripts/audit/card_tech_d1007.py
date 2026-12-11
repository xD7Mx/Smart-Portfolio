#!/usr/bin/env python3
"""‏D1007 (المالك 2026-12-11): «في التقرير اليوميّ عند ذكر الملاحظات الفنية اجعل البدايةَ مباشرةً للملاحظة الفنية وليس تبريراً يبدأ من فرص صقر،
وكذلك البطاقاتُ للفرص والعقود — أريد ملاحظاتٍ فنيةً إن وُجدت، مُحكمةً مختصرةً تغني عن الكلام الزائد».

١ ‏chart_scan.tech_note: سطرُ الرسم وحده — (نوعُ الفرصة) · الاتجاهُ ودرجتُه · ‏Stoch RSI ومنطقتُه · ‏RSI · الأسبوعيّ — وما غاب يُسكت عنه، بلا حكمٍ ولا تبرير.
٢ كلُّ فرصةٍ في المسح تحمله (‏item ← "tech")، والمركزُ يحمله من يوم دخوله (‏buy ← "tech").
٣ بابا الدخول (الأمريكيّ والسعوديّ) يمرّران سطرَ فرصته مع نوعها، والبطاقتان تعرضانه على وجههما (‏so-tech · sp-tech).
"""
import os
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
_SB = tempfile.mkdtemp(prefix="d1007_")                      # مخزنُ حالةٍ مؤقّتٌ قبل استيراد المحرّك (‏audit_sandbox)
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
os.environ["SP_STATE_DIR"] = _SB
sys.path.insert(0, str(ROOT / "backend"))
fail = 0


def check(ok, label, det=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {det}" if det else ""))


from app.services import chart_scan as CS        # noqa: E402

tn = getattr(CS, "tech_note", None)
x = {"setup": "انعكاسٌ متوقَّع من منطقة الوسط", "trend": {"word": "صاعد", "level": "ضعيف", "strength": 30}, "k": 3.2, "rsi": 47.4, "weekly": "صاعد",
     "reasons": ["الجودةُ المالية 89/100 — ممتازة"], "council": {"verdict": "يوافق", "score": 82}}
a = tn(x) if tn else ""
b = tn(x, True) if tn else ""
c = tn({"trend": {"word": "هابط", "level": "قويّ"}, "k": 85}) if tn else ""
d = tn({}) if tn else None
check(a == "الاتجاه صاعد ضعيف · Stoch RSI 3 تشبّعُ بيع · RSI 47 · الأسبوعيّ صاعد"
      and b == "انعكاسٌ متوقَّع من منطقة الوسط · " + a and c == "الاتجاه هابط قويّ · Stoch RSI 85 تشبّعُ شراء" and d == ""
      and not any(w in a + b + c for w in ("صقر", "يوافق", "/100", "الجودةُ المالية", "لأنّ")) and len(b) <= 110,
      "١ سطرُ الرسم وحده — الاتجاهُ · Stoch RSI ومنطقتُه · RSI · الأسبوعيّ (ونوعُ الفرصة للمركز)، وما غاب يُسكت عنه، بلا حكمٍ ولا تبرير",
      f"{b} | {c} | {d!r}")

src_cs = (ROOT / "backend/app/services/chart_scan.py").read_text(encoding="utf-8")
from app.services import saqr_trader as T        # noqa: E402
st = {"market": "us", "cash": 10_000.0, "positions": []}
k = {"contract": "AAPL261218C00200000", "symbol": "AAPL", "name": "Apple", "type": "call", "strike": 200, "expiry": "2026-12-18", "ask": 2.0, "bid": 1.9,
     "price": 210, "stop": 1.2, "take_x": 2, "tech": b}
try:
    p = T.buy(st, k, 1, ["سببٌ"])
except Exception as e:                            # noqa: BLE001
    p = {"err": str(e)}
check('out["tech"] = tech_note(out)' in src_cs and p.get("tech") == b and st["positions"] and st["positions"][-1].get("tech") == b,
      "٢ كلُّ فرصةٍ في المسح تحمل سطرَها، والمركزُ يحمله من يوم دخوله", str(p.get("tech") or p.get("err") or "—")[:80])

tr = (ROOT / "backend/app/services/saqr_trader.py").read_text(encoding="utf-8")
sa = (ROOT / "backend/app/services/saqr_sa.py").read_text(encoding="utf-8")
so = (ROOT / "frontend/src/components/saqr/SaqrOpps.tsx").read_text(encoding="utf-8")
sp = (ROOT / "frontend/src/components/saqr/SaqrPortfolio.tsx").read_text(encoding="utf-8")
check('"tech": CS.tech_note(x, True)' in tr and '"tech": CS.tech_note(x, True)' in sa
      and '<TechLine text={techOf(x)} cls="so-tech" role="so-tech" />' in so and '<TechLine text={p.tech} cls="sp-tech" role="sp-tech" />' in sp
      and 'dir="rtl" className="tl-seg"' in so,
      "٣ بابا الدخول (الأمريكيّ والسعوديّ) يمرّران سطرَ الفرصة، والبطاقتان تعرضانه على وجههما — كلُّ جزءٍ معزولٌ يميناً لا يقفز رقمُه")

print("\nالنتيجة:", "عطب ✖" if fail else "نظيف ✔")
sys.exit(fail)

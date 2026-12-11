#!/usr/bin/env python3
"""حارسُ D846 — التقريرُ اليوميّ (المالك 2026-11-30).
  ١ «النسقُ واحد — العنوانُ الرئيسيّ فوق والفرعيّ تحت»: يساراً عنوانُ الصفحة ثمّ التاريخ (كيمينها: المحفظة الذكية ثمّ القسم).
  ٢ «ألغِ قراءةَ صقر داخل نظرتنا».
  ٣ «نظرتنا… كلُّها شراءٌ حذر — إن كان فيه دليلٌ أفضل»: نظرةُ المركز قرارُ التطبيق (الحوكمة) لا موقفُ المستشار الآليّ.
  ٤ «أفضلُ اختياراتنا — اربطها بفرص صقر للسوق السعودي»: فرصُه أوّلاً (الموافَقُ عليها ثمّ بتحفّظ، لا المرفوض).
  ٥ «الإغلاقُ كأنّه لليوم السابق»: سعرُ المركز من لقطة «تداول» نفسِها التي يُقرأ منها تغيّرُ اليوم.

    python3 scripts/audit/report_d846.py
"""
import os
import pathlib
import sys
import tempfile

_SB = tempfile.mkdtemp(prefix="sp_d846_")
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
os.environ["SP_STATE_DIR"] = _SB
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
fail = 0


def check(ok, label, det=""):
    global fail
    fail |= not ok
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {det}" if det else ""))


from app.services import research_paper as RP   # noqa: E402
from app.services import chart_scan as CS       # noqa: E402

h = RP._page(1, 3, "النظرة الفنية اليومية", "2026-11-29", "<p>x</p>")
pt = h[h.index('class="pt"'):h.index("</header>")]
check(pt.index("<h1>") < pt.index('class="d"') and h.index("المحفظة الذكية") < h.index('data-k="desk"'),
      "١ النسقُ واحدٌ في الطرفين: العنوانُ الرئيسيّ فوق والفرعيّ تحت (يساراً العنوانُ ثمّ التاريخ)")
src = (ROOT / "backend/app/services/research_paper.py").read_text(encoding="utf-8")
check("{svg_gauge(tech.get(\"view\") or \"محايد\")}{_saqr_why(m)}" not in src, "٢ «نظرتنا» بلا قراءة صقر تحت مقياسها")
v1 = RP.position_view({"decision": "شراء", "action": "انتظر الشرط ثمّ أضف على دفعات"})
v2 = RP.position_view({"decision": "احتفاظ", "action": "انتظر الشرط ثمّ أضف على دفعات"})
v3 = RP.position_view({"decision": "تخفيف", "pnl": 12})
v4 = RP.position_view({"action": "احتفظ"})
check(v1 == "شراء" and v2 == "احتفاظ" and v3 == "جني الأرباح" and v4 == "احتفاظ",
      "٣ نظرةُ المركز قرارُ التطبيق (الحوكمة) لا موقفُ المستشار — والتخفيفُ الرابحُ جني أرباح، وبلا قرارٍ موقفُ المستشار", f"{v1} · {v2} · {v3} · {v4}")
CS.fresh = lambda m, days=4: {"items": [
    {"symbol": "1120", "name": "الراجحي", "side": "long", "setup": "ارتدادٌ من الدعم", "council": {"verdict": "يوافق بتحفّظ", "score": 70}},
    {"symbol": "2010", "name": "سابك", "side": "long", "setup": "اختراق", "council": {"verdict": "يوافق", "score": 82}},
    {"symbol": "7010", "name": "اس تي سي", "side": "long", "setup": "قاع", "council": {"verdict": "يرفض", "score": 30, "veto": True}}]}
c = RP.saqr_candidates({"1120"})
note = RP.pick_note({**c[0], "rsi": 55})
check([x["symbol"] for x in c] == ["2010", "1120"] and c[1]["held"] and note.startswith("اختراق") and "صقر" not in note and "saqr_candidates(held) or pick_candidates" in src,
      "٤ أفضلُ اختياراتنا من فرص صقر السعودية أوّلاً (الموافَقُ عليها ثمّ بتحفّظ، لا المرفوض) — والفرزُ احتياطاً", str([x["symbol"] for x in c]))
rd = (ROOT / "backend/app/services/research_desk.py").read_text(encoding="utf-8")
check('_px = RP._f((snap.get(p["symbol"]) or {}).get("price"))' in rd and 'p["price"] = _px' in rd,
      "٥ إغلاقُ المركز في التقرير من لقطة «تداول» (إغلاقُ يوم التقرير) لا من آخر شمعةٍ مخزّنة")
# ‏D1007 (المالك 2026-12-11: «اجعل البدايةَ مباشرةً للملاحظة الفنية لا تبريرَ يبدأ من فرص صقر… مُحكمةٌ مختصرة»): الملاحظةُ تبدأ بنمط الرسم،
# وموضعُ السعر من متوسّطيه كما هو لا «فوق» مسلَّمة، والقوةُ النسبيةُ بمنطقتها، والماكد بإشارته — بلا حكمٍ ولا درجةٍ ولا قيمةٍ عادلة
n1 = RP.pick_note({"saqr": {"setup": "ارتدادٌ من الدعم", "verdict": "يوافق", "score": 82}, "close": 31.5, "sma50": 30.2, "sma200": 29.1, "rsi": 58,
                   "macd_hist": .12, "upside": 18})
n2_ = RP.pick_note({"close": 26, "sma50": 30.2, "sma200": 29.1, "rsi": 28, "macd_hist": -.1})
n3 = RP.pick_note({"close": 29.5, "sma50": 30.2, "sma200": 29.1, "rsi": 74})
check(n1 == "ارتدادٌ من الدعم، فوق متوسّطي 50 و200 يوم (30.20 · 29.10)، القوةُ النسبية 58، الماكد إيجابيّ."
      and n2_.startswith("دون متوسّطي") and "تشبّعُ بيع" in n2_ and "الماكد سلبيّ" in n2_
      and n3.startswith("بين متوسّطي") and "تشبّعُ شراء" in n3 and RP.pick_note({}) == ""
      and not any(w in n1 + n2_ + n3 for w in ("صقر", "يوافق", "/100", "القيمة العادلة", "يتداول السهم")) and len(n1) <= 100,
      "٦ ‏D1007: الملاحظةُ الفنيةُ تبدأ بنمط الرسم مباشرةً، وموضعُ السعر من متوسّطيه كما هو (فوق · دون · بين)، والقوةُ النسبيةُ بمنطقتها — بلا تبريرٍ ولا حكمٍ ولا قيمةٍ عادلة",
      f"{n1} | {n2_} | {n3}")
print("\nالنتيجة:", "نظيف ✔" if not fail else "عطب ✖")
sys.exit(fail)

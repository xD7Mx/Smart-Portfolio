#!/usr/bin/env python3
"""حارسُ D979 — الميزانيةُ المناسبة لفرص صقر الأمريكيّ: مقاسةٌ من السوق، والعائدُ من سجلّه وحدَه.

المالك 2026-12-08: «هل نضع ميزةً يقول لنا صقر بعد التحليل والمسح: أحتاج 300 لا 150 حتى أحقّق ربحَ كذا؟» — ثمّ «نعم».
قِيس قبلها: لا يُعرف كم يكلّف دخولُ فرص اليوم القويّة ولا كم منها تتّسع له الميزانية — والمالكُ يخمّن الميزانيةَ فيبقى صقر خاملاً.

  ١ بلا قياس: لا مستويات، و«غير متوفّر» (‏measured = None)، والعائدُ «غير متوفّر» بعدد ما بقي (30 − المغلقة)
  ٢ بقياسٍ حديث: المستوياتُ تراكميّةٌ بأقوى الفرص (الكلفةُ = أرخصُ عقدٍ صالح + العمولة)، وحدُّ الصفقة لكلّ مستوى أغلى عقدٍ فيه،
    وما يتّسع له الآن يحترم حدَّ الصفقة والنقدَ والمقاعد، وأقصى خسارة اليوم = رأسُ المال × حدّ الوضع
  ٣ قياسٌ أقدمُ من 72 ساعة لا يُعرض (لا يُقدَّم قديمٌ على أنّه اليوم)
  ٤ العائدُ المتوقّع لا يظهر قبل ثلاثين صفقةً مغلقة، ومعها: متوسّطُ العائد على الكلفة وربيعاه ونسبةُ الرابحة — من السجلّ وحده
  ٥ دفترُ العقود يحفظ كلفةَ أرخصِ عقدٍ لكلّ فرصةٍ قويّة عند تجديده (حفظٌ وقراءة)، والعرضُ يحملها للأمريكيّ وحده
  ٦ الواجهة: بطاقةُ «الميزانيةُ المناسبة» في «المحفظة والمتابعة» للأمريكيّ، بلا رقمٍ مختلَق حين لا قياس

    python3 scripts/audit/saqr_budget_d979.py
"""
import json
import os
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d979_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
os.environ.setdefault("JWT_SECRET", "d979-local-only-0123456789abcdef0123")
os.environ.setdefault("APP_PASSWORD", "pw-d979")
fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {detail}" if detail else ""))


from app.services import saqr_trader as T  # noqa: E402
from app.services import option_picks as OP  # noqa: E402

# الدفترُ في صندوق الحارس — لا يمسّ ملفّاً حقيقيّاً
_BOOK = os.path.join(_SB, "optpicks", "book.json")
os.makedirs(os.path.dirname(_BOOK), exist_ok=True)
OP._book_path = lambda *a, **k: _BOOK
assert OP._costs_path().startswith(_SB), OP._costs_path()

st = T.fresh(450.0, market="us")
st["settings"] = {**(st.get("settings") or {}), "per_trade": 150}
eq = T.equity(st)
pf = T.profile(st)

# ١ بلا قياس
a = T.budget_advice(st, eq, 3)
check(a["levels"] == [] and a["measured"] is None and a["fits_now"] == 0 and a["record"] is None and a["record_need"] == 30 and a["record_have"] == 0
      and a["day_loss_cap"] == round(eq * pf["day_loss"], 2),
      "١ بلا قياسٍ: لا مستويات ولا رقمَ مختلَق، والعائدُ «غير متوفّر» حتى 30 صفقةً مغلقة", json.dumps(a, ensure_ascii=False)[:200])

# ٢ بقياسٍ حديث — الكلفةُ لكلّ عقدٍ بالدولار (العلاوةُ × 100)
COSTS = [{"symbol": "AAA", "side": "call", "min_cost": 120.0, "quality": 90, "grade": "اكتمال"},
         {"symbol": "BBB", "side": "call", "min_cost": 210.0, "quality": 80, "grade": "قويّة"},
         {"symbol": "CCC", "side": "put", "min_cost": 95.0, "quality": 70, "grade": "اكتمال"},
         {"symbol": "DDD", "side": "call", "min_cost": 140.0, "quality": 60, "grade": "قويّة"}]
OP.save_costs(list(reversed(COSTS)))                              # يُحفظ مرتّباً بالجودة مهما كان ترتيبُ وصوله
saved = OP.load_costs()
a = T.budget_advice(st, eq, 3)
F = T.FEE
lv = a["levels"]
exp_budget = [round(120 + F, 2), round(120 + 210 + 2 * F, 2), round(120 + 210 + 95 + 3 * F, 2), round(120 + 210 + 95 + 140 + 4 * F, 2)]
exp_pt = [round(120 + F, 2), round(210 + F, 2), round(210 + F, 2), round(210 + F, 2)]
# حدُّ الصفقة 150: ‏AAA (120.65) و‏CCC (95.65) و‏DDD (140.65) تحته، و‏BBB (210.65) فوقه؛ والنقدُ 450 والمقاعدُ 3 ⇒ ‏AAA + ‏CCC + ‏DDD = 356.95 ⇒ 3
check([x["symbol"] for x in saved["items"]] == ["AAA", "BBB", "CCC", "DDD"] and [x["budget"] for x in lv] == exp_budget
      and [x["per_trade"] for x in lv] == exp_pt and [x["k"] for x in lv] == [1, 2, 3, 4] and a["fits_now"] == 3 and a["strong"] == 4
      and a["cheapest"] == round(95 + F, 2) and a["measured"] == saved["at"],
      "٢ المستوياتُ تراكميّةٌ بأقوى الفرص (أرخصُ عقدٍ صالح + العمولة)، وحدُّ الصفقة أغلى عقدٍ فيها، وما يتّسع له الآن يحترم حدَّ الصفقة",
      f"{[(x['symbol'], x['budget'], x['per_trade']) for x in lv]} · يتّسع {a['fits_now']}")
a2 = T.budget_advice(st, eq, 1)
st_c = T.fresh(200.0, market="us")
st_c["settings"] = {**(st_c.get("settings") or {}), "per_trade": None}
a3 = T.budget_advice(st_c, T.equity(st_c), 5)
check(a2["fits_now"] == 1 and a3["fits_now"] == 1,
      "٢ب ولا يتجاوز المقاعدَ (مقعدٌ واحد ⇒ واحدة) ولا النقد (200$ بلا حدٍّ للصفقة ⇒ ‏AAA وحدها، والباقي لا يتّسع)",
      f"{a2['fits_now']} · {a3['fits_now']}")

# ٣ قياسٌ قديم
old = dict(saved, at=(datetime.now(timezone.utc) - timedelta(hours=T.ADVICE_MAX_AGE_H + 1)).isoformat(timespec="seconds"))
from app.core.state_file import save_json  # noqa: E402
save_json(OP._costs_path(), old)
a = T.budget_advice(st, eq, 3)
check(a["levels"] == [] and a["measured"] is None, "٣ قياسٌ أقدمُ من 72 ساعة لا يُعرض على أنّه اليوم", str(a["measured"]))
OP.save_costs(COSTS)

# ٤ العائدُ من السجلّ وحدَه — لا قبل 30
def closed(n):
    out = []
    for i in range(n):
        cost = 100.0
        pl = [40.0, -25.0, 10.0, -5.0, 60.0][i % 5]
        out.append({"symbol": f"S{i}", "cost": cost, "pl": pl, "closed": "2026-12-01T15:00:00+00:00", "reason": "take"})
    return out


st["closed"] = closed(29)
a29 = T.budget_advice(st, eq, 3)
st["closed"] = closed(30)
a30 = T.budget_advice(st, eq, 3)
r = a30["record"] or {}
rets = sorted(x["pl"] / x["cost"] for x in closed(30))
check(a29["record"] is None and a29["record_have"] == 29 and r.get("n") == 30 and r.get("mean") == round(sum(rets) / 30 * 100, 1)
      and r.get("win") == round(sum(1 for x in rets if x > 0) / 30 * 100, 1) and r.get("p25") <= r.get("mean") <= r.get("p75"),
      "٤ العائدُ المتوقّع لا يُقال قبل ثلاثين صفقةً مغلقة، ومعها متوسّطُ العائد على الكلفة وربيعاه ونسبةُ الرابحة من السجلّ وحده",
      f"29 ⇒ {a29['record']} · 30 ⇒ {r}")

# ٥ الدفترُ يحفظ الكلفة، والعرضُ للأمريكيّ وحده
src_op = (ROOT / "backend/app/services/option_picks.py").read_text(encoding="utf-8")
src_t = (ROOT / "backend/app/services/saqr_trader.py").read_text(encoding="utf-8")
run_src = src_op[src_op.index("async def run(budget"):src_op.index("def _costs_path(")]
check("costs.append(" in run_src and "if low:" in run_src and run_src.index("cache.set(f\"optpicks:res2:") < run_src.index("save_costs(costs)")
      and '"budget_advice": budget_advice(st, eq, seats) if market == "us" else None' in src_t,
      "٥ تجديدُ دفتر العقود يحفظ كلفةَ أرخصِ عقدٍ صالحٍ لكلّ فرصة، والعرضُ يحمل الميزانيةَ المناسبة للأمريكيّ وحده")

# ٦ الواجهة
desk = (ROOT / "frontend/src/components/saqr/SaqrDesk.tsx").read_text(encoding="utf-8")
check('data-role="sq-budget"' in desk and 'tab === "dash" && !sa && tools && s.budget_advice && <BudgetCard' in desk  # ‏D1043: خلف مفتاح الفحص and 'data-role="sq-budget-none"' in desk
      and "غير متوفّر" in desk[desk.index("function BudgetCard("):desk.index("const SHORT")] and 'data-role="sq-budget-record"' in desk,
      "٦ الواجهة: «الميزانيةُ المناسبة» في «المحفظة والمتابعة» للأمريكيّ، و«غير متوفّر» حيث لا قياسَ ولا سجلّ")

print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)

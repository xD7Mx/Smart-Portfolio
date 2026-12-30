#!/usr/bin/env python3
"""حارسُ D1169 — مقارنةُ خطط الحساب التجريبيّ من 250$ نحو 1,000$ (المالك 2026-12-24: «أضف لوحة المقارنة»).

  ١ دفترٌ بلا رصيدٍ يُعاد من 250$ بأوقاته وأسعاره المنفَّذة: ما كفاه الرصيدُ دخل بربحه، وما لم يكفِه لا يدخل ولا يُحسب ربحُه، ويُعدّ
  ٢ الترتيبُ بالوقت لا بموضع الصفّ: بيعٌ سبق شراءً يُحرّر مالَه له، ومعه إن اتّفقا وقتاً
  ٣ المفتوحُ بكلفته، وما لم يُنفَّذ لا أثرَ له، وما لم تصل نتيجتُه يُعدّ وحدَه بلا رقم
  ٤ الخطّةُ السريعة وأخضرُ CVD برصيد دفتريهما، وربحُهما منذ أوّل دورةٍ لا منذ آخرها، ودورةٌ بلا رقمٍ لا تُقدَّر
  ٥ مجموعُ صفوف لوحة الخطّة هو ربحُ سطرها متى كفى الرصيدُ كلَّ صفقاتها (صفقتا الرادار الحقيقيّتان: ‎−57.00 ثمّ ‎+66.63)
  ٦ الأربحُ أوّلاً وما لم تُحسم له صفقةٌ آخراً، والبدايةُ 250 والهدفُ 1,000 لكلّها
  ٧ قراءةٌ فقط: لا يتغيّر حرفٌ في الدفاتر الأربعة، ولا تظهر على الحساب الأساسيّ، وتصل شاشةَ الوسيط، وفي الواجهة اسمٌ لكلّ مفتاح

    python3 scripts/audit/plans_d1169.py
"""
import hashlib
import os
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d1169_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
from app.services import broker_cvd as CV           # noqa: E402
from app.services import broker_fast as FA          # noqa: E402
from app.services import broker_flow as FL          # noqa: E402
from app.services import broker_hunt as HU          # noqa: E402
from app.services import broker_ibkr as BK          # noqa: E402
from app.services import broker_plans as PL         # noqa: E402
from app.services import plan_gate as PG  # noqa: E402

PG.allowed = lambda key: True                                          # ‏D1185: هذا الحارسُ يمتحن طريقَ الشراء نفسَه، والبوّابةُ كما تُنشر في gate_d1185.py

fail = 0


def check(ok, label, detail=""):
    global fail
    fail |= not ok
    print(f"{'PASS' if ok else 'FAIL'} {label}{' — ' + str(detail) if detail != '' else ''}")


def row(px, pl=None, at="10:20", out="15:55", day="2026-12-28", state=None, fee=.65, sym="ANT"):
    b = {"state": state or ("open" if pl is None else "closed"), "fill_px": px, "fill_qty": 1, "fee_in": fee, "filled": f"{day}T{at}:00+00:00"}
    if pl is not None:
        b.update(pl=pl, exit_px=round(px + pl / 100, 2), closed=f"{day}T{out}:00+00:00")
    return {"date": day, "opened": b["filled"], "symbol": sym, "type": "call", "strike": 100.0, "expiry": "2026-12-31", "bk": b}


# ١ · ثلاثةُ عقودٍ في اليوم نفسِه: 120 ثمّ 110 يكفيهما 250، والثالثُ بـ200 لا يكفيه الباقي — وربحُه 300 لا يُحسب
g = PL.purse([row(1.2, 30.0), row(1.1, -40.0, "10:30"), row(2.0, 300.0, "10:40")], 250.0)
check(g["short"] == 1 and g["n"] == 2 and g["wins"] == 1 and g["value"] == 240.0 and g["pl"] == -10.0, "١ ما لم يكفِه الرصيدُ لا يدخل ولا يُحسب ربحُه، ويُعدّ", g)
only = PL.purse([row(3.0, 500.0)], 250.0)
check(only["short"] == 1 and only["n"] == 0 and only["value"] == 250.0, "١ وعقدٌ أغلى من الرصيد كلِّه لا يدخل", only)
edge = PL.purse([row(2.5, 10.0, fee=0)], 250.0), PL.purse([row(2.5, 10.0, fee=.65)], 250.0)
check(edge[0]["n"] == 1 and edge[1]["short"] == 1, "١ والعمولةُ من الكلفة: عقدٌ بـ250$ يدخل بلا عمولةٍ ولا يدخل بها")

lost = [row(2.45, -240.0), row(1.0, 20.0, "12:00", "13:00", "2026-12-29")]
g = PL.purse(lost, 250.0)
check((g["cycle"], g["value"], g["pl"], g["short"]) == (2, 270.0, -220.0, 0), "١ ومتى نفد رصيدُه بدأ دورةً جديدةً من 250$، وخسارةُ ما قبلها باقيةٌ في ربحه", g)

# ٢ · الثاني يُشترى بعد بيع الأوّل بماله، ولو كُتب قبله في الدفتر
a, b = row(2.4, 50.0, "10:20", "11:00"), row(2.8, 20.0, "11:00", "12:00")
check(PL.purse([b, a], 250.0)["n"] == 2 and PL.purse([a, b], 250.0)["value"] == 320.0, "٢ بيعٌ سبق شراءً أو وافقه وقتاً يُحرّر مالَه له، أيّاً كان ترتيبُ الصفوف")
b["bk"]["filled"] = "2026-12-28T10:59:00+00:00"
check(PL.purse([a, b], 250.0)["short"] == 1, "٢ وقبله بدقيقةٍ لا مالَ له")

# ٣
g = PL.purse([row(1.5), row(.8, state="error"), {"date": "2026-12-28", "opened": "2026-12-28T10:20:00+00:00", "bk": {"state": "unfilled"}}], 250.0)
check(g == {"value": 250.0, "pl": 0.0, "n": 0, "wins": 0, "open": 1, "cycle": 1, "hit": 0, "short": 0, "unknown": 1}, "٣ المفتوحُ بكلفته، وغيرُ المنفَّذ لا أثرَ له، وما لا تُعرف نتيجتُه يُعدّ بلا رقم", g)

# ٤ ٥ ٦ · الدفاترُ كلُّها
BK.configured, BK.live = lambda: True, lambda: False
v = PL.view()
check([r["key"] for r in v["rows"]].__len__() == 10 and all(r["value"] == 250 and r["pl"] == 0 and r["n"] == 0 for r in v["rows"]) and (v["start"], v["goal"]) == (250, 1000) and CV.START == 250,
      "٦ دفاترُ فارغة: عشرةُ أسطرٍ كلُّها من 250 نحو 1,000", v["rows"][0])
pair = lambda st, pl, n=1, day="2026-12-28": {"n": n, "date": day, "exp": day, "k": 740, "w": 1, "qty": 1, "state": st, "px": .7, "fee": 2.4, "paid": None if pl is None else 72.4 + pl, "pl": pl}  # noqa: E731
FA.save({**FA.load(), "n": 3, "from": "2026-12-28", "cash": 327.6, "rows": [pair("done", -72.4, 1), pair("lost", None, 2), pair("done", 150.0, 3), pair("missed", None, 3), pair("held", None, 3)],
         "past": [{"n": 1, "from": None, "end": "2026-12-22", "value": 20.0, "how": "out"}, {"n": 2, "from": None, "end": "2026-12-23", "value": None, "how": "lost"}]})
CV.save({**CV.load(), "n": 2, "cash": 310.0, "pairs": [pair("done", 60.0)], "rows": [row(.8, -80.7)], "past": [{"n": 1, "end": "2026-12-22", "value": 1010.0, "how": "goal"}]})
HU.save({"rows": [row(1.8, -57.0, day="2026-12-23", sym="NVDA"), row(1.35, 66.63, day="2026-12-24")]})
v = PL.view()
R = {r["key"]: r for r in v["rows"]}
check(R["fast"]["value"] == 400.0 and R["fast"]["pl"] == round(150 - 230, 2) and (R["fast"]["n"], R["fast"]["wins"], R["fast"]["cycle"], R["fast"]["open"], R["fast"]["unknown"]) == (2, 1, 3, 1, 1),
      "٤ الخطّةُ السريعة: رصيدُ دورتها 400، وخسارةُ الدورة الأولى باقيةٌ في ربحها، والتي بلا رقمٍ تُعدّ ولا تُقدَّر", R["fast"])
check(R["green"]["value"] == 310.0 and R["green"]["pl"] == 820.0 and R["green"]["hit"] == 1 and R["red"]["pl"] == -80.7 and R["red"]["value"] == 169.3,
      "٤ وأخضرُ CVD بدورته التي بلغت الهدف، وأحمرُه سطرٌ وحدَه بخسارته", (R["green"]["pl"], R["red"]["pl"]))
check(R["hunt"]["pl"] == HU.view()["pl"] == 9.63 and R["hunt"]["value"] == 259.63 and R["hunt"]["short"] == 0 and (R["hunt"]["wins"], R["hunt"]["n"]) == (1, 2), "٥ ربحُ السطر ربحُ لوحته متى كفى الرصيد", R["hunt"])
check([r["key"] for r in v["rows"]] == ["green", "fast", "red", "big", "goal", "buy", "firm", "firm50", "flow", "hunt"] and [r["key"] for r in v["rows"] if r.get("off")] == ["hunt"], "٦ الأربحُ أوّلاً، ثمّ ما لم تُحسم له صفقةٌ ولو خسر غيرُه، وما أُوقف شراؤه آخراً", [(r["key"], r["pl"]) for r in v["rows"]])

# ٧
files = sorted(Path(_SB).rglob("broker_*.json"))
sig = lambda: [hashlib.sha256(f.read_bytes()).hexdigest() for f in files]  # noqa: E731
was = sig()
PL.view()
check(len(files) == 3 and sig() == was and not re.search(r"\bsave\(|\.place\(|\.cancel\(", (ROOT / "backend/app/services/broker_plans.py").read_text(encoding="utf-8")), "٧ قراءةٌ فقط: لا يتغيّر دفترٌ ولا يُرسل أمر")
BK.live = lambda: True
check(PL.view() is None, "٧ ولا تظهر على الحساب الأساسيّ")
tr = (ROOT / "backend/app/services/saqr_trader.py").read_text(encoding="utf-8")
ui = "".join((ROOT / f"frontend/src/components/saqr/{f}.tsx").read_text(encoding="utf-8") for f in ("SaqrBroker", "SaqrPlans"))
names = ui[ui.index("const PLAN:"):ui.index("function Plans(")]
check('"plans": PL.view()' in tr and "sl?.plans?.rows.length && <Plans d={sl.plans}" in ui and all(re.search(rf"^  {r['key']}: \{{ name:", names, re.M) for r in v["rows"]), "٧ وتصل شاشةَ الوسيط، ولكلّ مفتاحٍ اسمُه وأيقونتُه")

sys.exit(fail)

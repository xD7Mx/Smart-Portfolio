#!/usr/bin/env python3
"""حارسُ D1259 — لكلّ مسارٍ سجلُّه: الصفقةُ لمن دخلها، ونسبةُ الفوز أمامه في «الإعدادات»، والسجلُّ والأرشيفُ فيها لا في «الصفقات».

المالك 2026-12-30: «انقل السجل والأرشيف من صفحة الصفقات إلى صفحة الإعدادات بشكل مخفي نظيف حتى لا تتكدس الإعدادات واحفظ حقوق المسار المفعل
مثلا الصفقة التي يدخلها مسار معين تسجل نسبة الفوز أمام كل مسار في الإعدادات».

  ١ كلُّ صفقةٍ مغلقةٍ لمسارها وحدَه، ولا يأخذها غيرُه
  ٢ وتبقى له وقد أُوقف، ومع محفظةٍ جديدة، ولو تجاوزت المغلقةُ ما يُعرض منها
  ٣ وما بِيع من عقود الصفقة على دفعاتٍ صفقةٌ واحدةٌ بنتيجتها كلِّها
  ٤ وتنبيهاتُ التدفّق السابقةُ ليست للمضاربة اليومية
  ٥ ولا يُحسب إلا ما نُفّذ وبِيع في الحساب: لا تنبيهٌ رُصد، ولا أمرٌ لم يُنفَّذ، ولا صفقةٌ ما زالت مفتوحة
    («واقصد بالنسبة العقود التي تم تنفيذها وليس التي رصدها»)
  ٦ الواجهة: السجلُّ والأرشيفُ سطرٌ واحدٌ مطويٌّ في «الإعدادات» عند الحسابين، ولا أثرَ لهما في «الصفقات»

    python3 scripts/audit/path_record_d1259.py
"""
import asyncio
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d1259_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
from app.services import saqr_trader as T           # noqa: E402

fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {detail}" if detail and not ok else ""))


def won(i, pct, qty=1, **path):
    at = f"2026-12-{10 + i % 18:02d}"
    return {"id": f"x{i}", "symbol": "SPY", "type": "call", "opened": f"{at}T16:00:00+00:00", "closed": f"{at}T18:00:00+00:00", "cost": 100.0 * qty, "pl": pct * qty, "pl_pct": float(pct), "qty": qty, "reason": "lock", **path}


# ١ كلُّ صفقةٍ لمسارها
st = T.fresh(250.0, True, "us")
st["settings"] = {"fwd": True, "dip": False, "rng": False}
st["closed"] = [won(1, 20, fwd=True, day="2026-12-30-A"), won(2, -30, fwd=True, day="2026-12-31-B"), won(3, 5, dip=True), won(4, 8, dip=True), won(5, -4, rng=True)]
T.save(st)
r = T.view("us")["record"]
check({k: (r[k]["wins"], r[k]["n"]) for k in r} == {"dip": (2, 2), "rng": (0, 1), "fwd": (1, 2)} and r["fwd"]["avg"] == -5.0 and r["dip"]["since"] == "2026-12-13", "١ كلُّ صفقةٍ مغلقةٍ لمسارها وحدَه: عددُها ورابحُها ومتوسّطُها ومنذ متى", r)

# ٢ تبقى له
st = T.load("us")
st["closed"] += [won(100 + i, 1, dip=True) for i in range(70)]
T.save(st)
many = T.view("us")
new = asyncio.run(T.set_capital(500, "us"))
v = T.view("us")
check(len(many["closed"]) == 60 and many["record"]["dip"]["n"] == 72 and not new["closed"] and {k: (x["wins"], x["n"]) for k, x in v["record"].items()} == {"dip": (72, 72), "rng": (0, 1), "fwd": (1, 2)} and not v["settings"]["dip"],
      "٢ وتبقى له وقد أُوقف، ومع محفظةٍ جديدة، ولو زادت المغلقةُ على ما يُعرض منها", (len(many["closed"]), many["record"], v["record"]))

# ٣ عقودُ الصفقة الواحدة
st = T.load("us")
st["closed"] = [won(6, 40, 1, fwd=True, day="2027-01-04-C", leg="a"), won(6, -30, 2, fwd=True, day="2027-01-04-C"), won(7, 30, 1, fwd=True, day="2027-01-05-D", leg="a"), won(7, -10, 1, fwd=True, day="2027-01-05-D")]
T.save(st)
r = T.view("us")["record"]["fwd"]
check((r["wins"], r["n"]) == (2, 4) and r["avg"] == round((20 - 30 + (40 - 60) / 3 + 10) / 4, 1), "٣ وما بِيع من عقود الصفقة على دفعاتٍ صفقةٌ واحدةٌ بنتيجتها كلِّها", r)
asyncio.run(T.set_capital(250, "us"))
again = T.view("us")["record"]["fwd"]
check(again == r, "٣ب وكذلك بعد أن تُنقل إلى سجلّ المحفظة الجديدة", (r, again))

# ٤ التدفّقُ السابق
st = T.load("us")
st["record"] = [{"path": "fwd", "symbol": "SPY", "type": "put", "opened": "2026-12-15T15:10:00+00:00", "closed": "2026-12-15T18:10:00+00:00", "pl_pct": 213.8, "reason": "take"}]      # كما يحفظه السجلُّ قبل ‏D1259
st["closed"] = [won(8, 12, fwd=True, day="2026-12-30-E")]
T.save(st)
r = T.view("us")["record"]
check(r["fwd"]["n"] == 1 and r["fwd"]["avg"] == 12.0 and r["flow"]["n"] == 1 and r["flow"]["avg"] == 213.8, "٤ وتنبيهاتُ التدفّق السابقةُ ليست للمضاربة اليومية: سجلُّها محفوظٌ باسمها", r)

# ٥ المنفَّذُ وحده
st = T.load("us")
was = T.view("us")["record"]
st["positions"] = [{**won(9, 50, fwd=True, day="2027-01-06-F"), "id": "open1", "contract": "SPY270108C00600000", "strike": 600.0, "expiry": "2027-01-08", "entry_px": 1.0, "bid": 1.5, "cost": 100.65}]
st["signals"] = [{"contract": f"SPY270108C00{600 + i}000", "symbol": "SPY", "type": "call", "peak_pct": 90, "now_pct": 60, "fwd": True} for i in range(9)]
st["orders"] = [{"id": "o1", "symbol": "QQQ", "type": "put", "fwd": True, "state": "cancelled"}]
T.save(st)
(Path(_SB) / "saqr").mkdir(exist_ok=True)
import json                                          # noqa: E402
(Path(_SB) / "saqr" / "broker_day.json").write_text(json.dumps({"rows": [{"id": "2027-01-07-G", "opened": "2027-01-07T16:00:00+00:00", "contract": "QQQ270108P00600000", "bk": {"state": "unfilled"}}]}), encoding="utf-8")
v = T.view("us")
check(len(v["positions"]) == 1 and v["record"] == was and was["fwd"]["n"] == 1, "٥ ولا يُحسب إلا ما نُفّذ وبِيع في الحساب: لا تنبيهٌ رُصد، ولا أمرٌ لم يُنفَّذ، ولا صفقةٌ ما زالت مفتوحة", (len(v["positions"]), was, v["record"]))
import inspect                                       # noqa: E402
src = inspect.getsource(T.path_record) + inspect.getsource(T._rec_row)
check("uoa" not in src and "signals" not in src and "alerts" not in src and src.count('st.get("') == 2, "٥ب ومصدرُه صفقاتُ المحفظة المغلقةُ وما نُقل منها وحدَهما", src.count('st.get("'))

# ٦ الواجهة
F = lambda n: (ROOT / f"frontend/src/components/saqr/{n}.tsx").read_text(encoding="utf-8")      # noqa: E731
us, tr, br, pa, rec = (F(n) for n in ("SaqrUs", "SaqrTrades", "SaqrBroker", "SaqrPaths", "SaqrRecords"))
rules = br[br.index("    rules: () =>"):]
check("SaqrLog" not in tr and "Archive" not in tr and "<SaqrRecords" in us and "<Fold" in rec and "open=" not in rec and "<SaqrRecords" in rules and 'role="sqb-records"' in rules and br.count("<Archive") == 1 and rules.count("<Archive") == 1
      and 's.record?.[p.k]' in pa and 'data-role="sqx-win"' in pa, "٦ السجلُّ والأرشيفُ سطرٌ واحدٌ مطويٌّ في «الإعدادات» عند الحسابين، ونسبةُ الفوز أمام كلّ مسارٍ من سجلّه في الخادم")

print("\nالنتيجة:", "عطب ✖" if fail else "نظيف ✔")
sys.exit(fail)

#!/usr/bin/env python3
"""حارسُ D904 — جدولا التقرير اليوميّ على أساسٍ واحدٍ للأسهم (بعد قياس D902 على الخادم 2026-12-03: ملكيةُ الأجانب في «الراجحي»
36.7 مليار بنسبة 14.01% والمنافسُ 51.5 بالنسبة نفسِها، و«أرامكو» و«الأهلي» يطابقانه بفرقٍ دون 3%). فأسهمُ آخر قوائمٍ تتخلّف عن المنح
والتجزئة حتى تُنشر قوائمُ بعدها، والتوزيعاتُ المعلنةُ قبل حدثٍ كهذا على سعر ما بعده تضاعف العائد — وأعلى العوائد هو موضعُ هذا الخطأ بعينه.

  ١ القيمةُ السوقية بالأسهم المصدرة اليوم من ملفّ الشركة في «تداول» (‏tadawul_financials)، وإلّا بالمتحقَّق منها من الإفصاح؛ وبُعدُهما وراء
    النطاق خطأُ مصدرٍ فلا قيمة؛ وتعذُّرُ القراءة لا يُسقط الحساب.
  ٢ حدثُ رأس المال منذ تاريخ: من سجلّ الأسهم المصدرة (بمعامله وتاريخه) ومن إفصاحات «تداول» المنفَّذة — لا المعلَنة ولا ما قبل التاريخ.
  ٣ التوزيعات: من جرى على رأس ماله حدثٌ منذ أوّل توزيعٍ محسوبٍ في سنته (بهامش أسبوع) يغيب ويُذكر سببُه، ومن سبقه الحدثُ يبقى؛ وبلا
    سؤالٍ عن الأحداث يبقى الحسابُ كما كان.
  ٤ التقريرُ يسأل عن الأحداث في قراءتَيه (الأولى والنهائية) ويحسب قيمةَ الملكية بالأسهم المصدرة.

    python3 scripts/audit/report_d904.py
"""
import os, pathlib, sys, tempfile   # noqa: E401
_SB = tempfile.mkdtemp(prefix="sp_d904_")
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
os.environ["SP_STATE_DIR"] = _SB
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
import asyncio  # noqa: E402
from datetime import date, timedelta  # noqa: E402
fail = 0


def check(ok, label, det=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {det}" if det else ""))


from app.services import lastgood, report_stats as RS, research_paper as RP  # noqa: E402
from app.services import tadawul_financials as TF  # noqa: E402
from app.services.capital_events import STORE as CAPEV  # noqa: E402
from app.services.split_watch import LEDGER  # noqa: E402

T = date(2026, 12, 3)


def drows(spec):
    return [{"eligibility": (T - timedelta(days=d)).isoformat(), "amount": a, "paid": None} for d, a in spec]


# ── ١ القيمةُ السوقية بالأسهم المصدرة
rows = {s: {"price": 10.0} for s in ("A", "B", "C", "D", "E", "F")}
fund = {"A": {"shares": 100.0, "verified": True}, "B": {"shares": 100.0, "verified": True}, "C": {"shares": 100.0, "verified": True},
        "E": {"shares": 100.0, "verified": True}, "F": {"shares": 100.0, "verified": True}}


def _iss(s):
    if s == "E":
        raise OSError("قراءةٌ متعذّرة")
    return {"A": 125.0, "C": 5000.0, "D": 300.0, "F": 50.0}.get(s)


caps = RP.company_caps(rows, fund, issued=_iss)
lastgood.save(TF.STORE.format("A"), {"at": T.isoformat(), "issued_shares": 140.0, "annual": [], "quarterly": []})
caps_default = RP.company_caps({"A": {"price": 10.0}, "B": {"price": 10.0}}, fund)
check(caps == {"A": 1250.0, "B": 1000.0, "D": 3000.0, "E": 1000.0, "F": 500.0} and caps_default == {"A": 1400.0, "B": 1000.0},
      "١ القيمةُ السوقية بالأسهم المصدرة من ملفّ «تداول» (منحةٌ ربعٌ ← 1250 لا 1000)، وإلّا بأسهم الإفصاح، وتخفيضٌ إلى النصف يُقبل — وخمسون ضعفاً "
      "خطأُ مصدرٍ فلا قيمة، والقراءةُ المتعذّرةُ تعود إلى الإفصاح، والمسارُ الافتراضيّ يقرأ مخزنَ «تداول» الليليّ", f"{caps} · {caps_default}")

# ── ٢ حدثُ رأس المال منذ تاريخ
lastgood.save(LEDGER, {"7010": [{"d": "2026-09-01", "f": 2.0}], "2222": [{"d": "2025-01-10", "f": 1.1}]})
lastgood.save(CAPEV, {"1120": {"h": T.isoformat(), "ev": [
    {"k": "bonus", "d": "2026-05-10", "t": "Al Rajhi Bank Announces the Results of the Extraordinary General Assembly Meeting (Increase of Capital via Bonus Shares)"},
    {"k": "bonus", "d": "2026-08-01", "t": "Al Rajhi Bank Board of Directors Recommends Increasing the Capital by Granting Bonus Shares"}]},
    "2010": {"h": T.isoformat(), "ev": [
        {"k": "paid", "d": "2026-03-01", "t": "Announcement of the Allocation of the Rights Issue Shares"}]}})
c1 = RS.capital_after("7010", "2026-06-01")
c2 = RS.capital_after("7010.SR", "2026-10-01")
c3 = RS.capital_after("1120", "2026-04-01")
c4 = RS.capital_after("1120", "2026-06-01")
c5 = RS.capital_after("2010", "2026-01-01")
c6 = RS.capital_after("2222", "2025-06-01")
check(c1 and "2.0" in c1 and "2026-09-01" in c1 and c2 is None and c3 and "منحة" in c3 and "2026-05-10" in c3 and c4 is None
      and c5 and "بمقابل" in c5 and c6 is None,
      "٢ حدثُ رأس المال منذ تاريخ: من سجلّ الأسهم المصدرة بمعامله وتاريخه، ومن إفصاحات «تداول» المنفَّذة (نتائجُ الجمعية · تخصيصُ الحقوق) — "
      "والتوصيةُ المعلَنةُ لا تُحسب، وما قبل التاريخ لا يُحسب", f"{c1} · {c3} · {c5}")

# ── ٣ التوزيعات لا تُجمع على أساسين
tables = {"7010": drows([(290, .55), (200, .55), (110, .55), (20, .55)]), "2222": drows([(290, .33), (200, .33), (110, .33), (20, .33)]),
          "4190": drows([(290, .3), (200, .3), (110, .3), (20, .3)])}
prices = {"7010": 21.15, "2222": 25.9, "4190": 25.5}
asked: dict = {}


def _cap(s, since):
    asked[s] = since
    return "منحةٌ أو تجزئة في 2026-09-01" if s == "7010" else None


rd = RS.regular_dividends(prices, {}, {}, T, lambda s: tables.get(s) or [], capital=_cap)
plain = RS.regular_dividends(prices, {}, {}, T, lambda s: tables.get(s) or [])
real = RS.regular_dividends(prices, {}, {}, T, lambda s: tables.get(s) or [], capital=RS.capital_after)
asym = RS.regularity([{"eligibility": d, "amount": a} for d, a in (("2025-04-20", 1.0), ("2025-08-20", .5), ("2026-04-20", 1.0), ("2026-08-20", .5))], T)
first = (T - timedelta(days=290 + RS.CAP_MARGIN)).isoformat()
check([r["symbol"] for r in rd["rows"]] == ["2222", "4190"] and rd["regular"] == 2 and [c["symbol"] for c in rd["capital"]] == ["7010"]
      and rd["capital"][0]["since"] == (T - timedelta(days=290)).isoformat() and asked.get("7010") == first
      and plain["rows"][0]["symbol"] == "7010" and plain["rows"][0]["yield"] == round(2.2 / 21.15 * 100, 2) and plain["capital"] == []
      and [r["symbol"] for r in real["rows"]] == ["2222", "4190"] and "2.0" in real["capital"][0]["why"]
      and asym and asym["since"] == "2026-04-20",
      "٣ التوزيعات: سهمٌ جُزّئ بعد أوّل توزيعٍ في سنته يغيب ويُذكر سببُه (عائدُه 10.4% على أساسين) والمنحةُ القديمةُ لا تُغيّبه؛ والسؤالُ منذ أوّل "
      "توزيعٍ محسوبٍ ناقصاً أسبوعاً، وللنصفيّ منذ أوّل نصفَي السنة — وبلا سؤالٍ يبقى الحسابُ كما كان",
      f"{[r['symbol'] for r in rd['rows']]} · غاب {[(c['symbol'], c['why']) for c in real['capital']]} · سُئل منذ {asked.get('7010')}")

# ── ٤ التقرير يسأل ويحسب بالأسهم المصدرة
from app.services import tadawul_dividends as TD  # noqa: E402


async def _no_fetch(sym):
    return {"ok": True}
TD.read = _no_fetch
for s, r in tables.items():
    lastgood.save(f"div:tadawul:{s}", {"rows": r})
for s, pct in (("7010", 9.9), ("2222", 0.72), ("4190", 22.5), ("1120", 14.0)):
    lastgood.save(f"fo:{s}", {"actual": pct, "at": (T - timedelta(days=1)).isoformat(), "read": T.isoformat()})
lastgood.save(TF.STORE.format("1120"), {"at": T.isoformat(), "issued_shares": 5.0e9, "annual": [], "quarterly": []})
rows4 = {"7010": {"price": 21.15}, "2222": {"price": 25.9}, "4190": {"price": 25.5}, "1120": {"price": 73.4}}
fund4 = {"7010": {"shares": 5.0e9, "verified": True}, "2222": {"shares": 242e9, "verified": True},
         "4190": {"shares": 1.2e9, "verified": True}, "1120": {"shares": 4.0e9, "verified": True}}
out = asyncio.run(RP.report_tables(rows4, {}, {}, fund4, T))
v1120 = {x["symbol"]: x["value"] for x in out["foreign"]["by_value"]}.get("1120")
src = (ROOT / "backend/app/services/research_paper.py").read_text(encoding="utf-8")
rt = src[src.index("async def report_tables("):src.index("def market_tables(")]
check([r["symbol"] for r in out["dividends"]["rows"]] == ["2222", "4190"] and out["dividends"]["capital"][0]["symbol"] == "7010"
      and v1120 and abs(v1120 - 5.0e9 * 73.4 * 0.14) < 1 and rt.count("capital=RS.capital_after") == 2,
      "٤ التقريرُ يسأل عن أحداث رأس المال في قراءتَيه ويغيّب المجزَّأ، وقيمةُ ملكية «الراجحي» بالأسهم المصدرة (5 مليارات × 73.4 × 14% = 51.4 مليار "
      "لا 41.1 بأسهم القوائم)", f"توزيعات {[r['symbol'] for r in out['dividends']['rows']]} · الراجحي {v1120 and round(v1120 / 1e9, 2)} مليار")

sys.exit(fail)

#!/usr/bin/env python3
"""حارسُ D1203 · لا درجةَ ولا سعرَ عادلاً على قوائمَ أقدمَ من تسعة أشهر — من موضعٍ واحدٍ تقرؤه الشاشاتُ كلُّها.

العطب: 29 شركةً (2026-12-28) تُعرض درجتُها وسعرُها العادلُ على قوائمَ مضى عليها من 272 يوماً إلى سبع سنوات، بلا فرقٍ عمّن
أفصحت هذا الربع. وثلاثٌ غيرُها عمرُها في الصفّ 361 يوماً وقوائمُها أحدثُ من مصدرٍ آخر — فالعمرُ من ملفٍّ واحدٍ كان يحجب السليم."""
import asyncio
import datetime as dt
import os
import pathlib
import re
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp()
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
os.environ["SP_STATE_DIR"] = _SB

fail = 0


def check(ok, label, det=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {det}" if det and not ok else ""))


from app.services import cache, content_engine as CE, lastgood, market_screener as MS   # noqa: E402
from app.services import statement_freshness as SF, tadawul_xbrl as X   # noqa: E402

T = dt.date.today()
ago = lambda n: (T - dt.timedelta(days=n)).isoformat()   # noqa: E731
Q = {"1010": ago(80), "4334": ago(2737), "4328": ago(361), "2330": ago(272), "8070": ago(1184), "7204": ago(910)}
SNAP = {"4328": ago(181), "4340": ago(362)}
X.for_symbol = lambda s, kind="annual": [{"as_of": Q[s]}] if kind == "quarterly" and s in Q else []
for s, d in SNAP.items():
    lastgood.save(f"analysis:{s}.SR", {"symbol": s, "fair_value_asof": d, "governance_provenance": {"تاريخ الأرقام": ago(362)}})

check(not SF.is_old(ago(270)) and SF.is_old(ago(271)) and SF.age("2026") is None, "١ الحدُّ 270 يوماً: يومُه الأخيرُ يُعرض وما بعده يُحجب، وما لا تاريخَ له لا يُحكم عليه")
check(SF.newest("4328") == ago(181) and SF.old("4328.SR") is None, "٢ العمرُ من أحدث مصدرٍ: ملفُّ «تداول» 361 يوماً وآخرُ تحليلٍ 181 ← لا يُحجب", SF.newest("4328"))
check(SF.old("4340") == ago(362) and SF.old("4334") == ago(2737) and SF.old("9999") is None and SF.old("AAPL", ago(900)) is None,
      "٣ وما لا تاريخَ له في الصفّ يُؤخذ تاريخُه من آخر تحليل، والمجهولُ وغيرُ السعوديّ لا يُحجبان")

base = {"price": 10.0, "finance_score": 77.0, "fair_value": 12.0, "fair_value_upside_pct": 20.0, "fair_value_conf": "متوسطة", "fair_value_low": 11.0, "fair_value_high": 13.0,
        "decision": "شراء", "red_lines": 0, "pe_ratio": 9.0, "dividend_yield": 5.0}
row = lambda s, **k: {**base, "symbol": s, "stmt_asof": Q.get(s), "stmt_age_days": SF.age(Q.get(s)), **k}   # noqa: E731
fresh = row("1010")
check(SF.hide_row(fresh) is fresh, "٤ الشركةُ الحديثةُ صفُّها كما هو")
r0 = row("4334")
r1 = SF.hide_row(r0)
check(all(r1.get(k) is None for k in SF._ROW_NONE) and r1["stmt_old"] and "غير كافية" in r1["decision"], "٥ والقديمةُ بلا درجةٍ ولا عادلٍ ولا بُعدٍ ولا ثقة، وحكمُها امتناعٌ لا شراء", str(r1))
check(r1["pe_ratio"] == 9.0 and r1["dividend_yield"] == 5.0 and r1["price"] == 10.0 and ago(2737) in r1["fair_value_unavailable"], "٦ والسعرُ والمكرّرُ والتوزيعُ باقية، والسببُ بتاريخ آخر قوائمها")
check(r0["finance_score"] == 77.0 and r0["fair_value"] == 12.0, "٧ والأصلُ المحفوظُ لا يُمسّ")
r2 = SF.hide_row(row("4328"))
check(r2["finance_score"] == 77.0 and r2["stmt_age_days"] == 181 and not r2.get("stmt_old"), "٨ ومن قوائمُه أحدثُ في مصدرٍ آخر يُصحَّح عمرُه ويبقى رقمُه", str(r2.get("stmt_age_days")))
check(SF.hide_row(row("8070", red_lines=1, decision="تجنب"))["decision"] == "تجنب", "٩ والخطُّ الأحمرُ يبقى حكمُه تجنّباً")

store = {s: {"finance_score": 77.0, "fair_value": 12.0, "fair_value_conf": "متوسطة", "score_asof": T.isoformat()} for s in ("1010", "4334", "4340", "2330")}
CE.fund_store_load = lambda: store
rows = [row(s) for s in ("1010", "4334", "4340", "2330")]
cache.set(MS.SCREENER_CACHE_KEY, rows, 600)
got = {r["symbol"]: r for r in MS.get_cached_screener()}
check(got["1010"]["fair_value"] == 12.0 and all(got[s]["fair_value"] is None and got[s]["finance_score"] is None for s in ("4334", "4340", "2330")),
      "١٠ وصفوفُ السوق التي تقرؤها المحادثةُ والنجومُ والسيولةُ محجوبةٌ من المصدر")
re2 = {r["symbol"]: r for r in asyncio.run(MS.refresh_derived([dict(r) for r in got.values()]))}
check(re2["1010"]["fair_value"] == 12.0 and re2["4334"]["fair_value"] is None and re2["4334"]["finance_score"] is None and re2["4340"]["finance_score"] is None,
      "١١ وإنعاشُ الجدول من المخزن لا يعيد المحجوب", str({k: v.get("fair_value") for k, v in re2.items()}))

an = {"symbol": "4334", "price": 10.0, "financial": {"score": 96, "verdict": "قوية", "spec": {"score": 90}}, "score": 96, "ai_score": 96, "evaluable": True, "narrative": "قوية",
      "fair_value": 12.0, "fair_value_low": 11.0, "fair_value_conf": "مرتفعة", "fair_value_detail": {"value": 12.0}, "fair_value_asof": ago(2737), "decision_ceiling": {"fair_value": 12.0},
      "decision": {"label": "شراء", "raw": "شراء"}, "governance_provenance": {"تاريخ الأرقام": ago(2900)}, "fundamentals": {"pe_ratio": 9.0}, "analyst_target": 14.0}
h = SF.hide_analysis(an, "4334.SR")
check(h["fair_value"] is None and h["fair_value_low"] is None and h["fair_value_conf"] is None and h["fair_value_detail"]["value"] is None and h["financial"]["score"] is None
      and h["score"] is None and h["ai_score"] is None and h["evaluable"] is False and h["decision_ceiling"] is None, "١٢ وتحليلُ الشركة بلا درجةٍ ولا عادلٍ في أيّ حقل")
check(h["decision"]["raw"] == "بيانات غير كافية" and ago(2737) in h["fair_value_unavailable_reason"] == h["decision"]["reason"], "١٣ وحكمُه امتناعٌ بسببٍ ظاهرٍ وتاريخ")
check(h["fundamentals"]["pe_ratio"] == 9.0 and h["analyst_target"] == 14.0 and an["fair_value"] == 12.0 and an["financial"]["score"] == 96, "١٤ والأساسياتُ وهدفُ المحلّلين باقية، والمخزَّنُ لا يُمسّ")
ok_an = {**an, "symbol": "1010", "fair_value_asof": ago(80)}
check(SF.hide_analysis(ok_an, "1010.SR") is ok_an and SF.hide_analysis(None) is None, "١٥ والحديثةُ تحليلُها كما هو")

SRC = {p: p.read_text(encoding="utf-8") for p in (ROOT / "backend/app").rglob("*.py")}
raw = sorted(p.name for p, t in SRC.items() if "from app.services.analysis import analyze_company" in t)
check(raw == ["market.py", "market_valuation_sweep.py", "stock_warm.py"], "١٦ لا يقرأ تحليلَ المحرّك مباشرةً إلا المسحةُ والتسخينُ وصفحةُ الشركة (وتحجب بنفسها)", str(raw))
mk = (ROOT / "backend/app/api/v1/endpoints/market.py").read_text(encoding="utf-8")
i, j = mk.find("_g = reapply_ceiling("), mk.find("data = hide_analysis(data, ysym)")
check(0 < i < j < mk.find("# Flatten common fundamentals"), "١٧ والصفحةُ تحجب بعد السقف الحيّ — فلا يعيد السعرُ حكماً")
fvm = mk[mk.find('@router.get("/fair-value-models/{symbol}")'):mk.find('@router.get("/material-events/{symbol}")')]
check("SF.old(sym4)" in fvm and '"target_12m": None' in fvm and "_old(sym, periods[-1]" in mk, "١٨ وتفاصيلُ النماذج وجدولُ القوائم كالصفحة")
gv = (ROOT / "backend/app/services/governance.py").read_text(encoding="utf-8")
ge = (ROOT / "backend/app/services/governance_engine.py").read_text(encoding="utf-8")
check("if not _old(s)}" in gv and "if deep and _old(sym):" in gv and "_SF.old(symbol)" in ge, "١٩ وخريطةُ القطاعات وبطاقةُ السلامة لا تعيدان الدرجة من مخزنٍ آخر")
for f in ("holdings.py", "companies.py"):
    check("None if _old_stmt(" in (ROOT / "backend/app/api/v1/endpoints" / f).read_text(encoding="utf-8"), f"٢٠ ودرجةُ {f} كذلك")
from engine_freeze_d635 import FILES   # noqa: E402
check(not any(f.name == "statement_freshness.py" for f in FILES) and not any("statement_freshness" in f.read_text(encoding="utf-8") for f in FILES if f.exists()),
      "٢١ والحجبُ شرطُ نشرٍ خارج المحرّك المجمَّد: يحسب ويُقاس كما كان")
ap = (ROOT / "frontend/src/components/analysis/AnalysisPanel.tsx").read_text(encoding="utf-8")
check(len(re.findall(r"data\.stmt_old \? \(\s*<OldStatements", ap)) == 2 and "غير متوفّر</div>" in ap, "٢٢ والصفحةُ تقول «غير متوفّر» وتاريخَ آخر القوائم في الدرجة والسعر العادل")
sys.exit(fail)

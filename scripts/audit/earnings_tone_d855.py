#!/usr/bin/env python3
"""حارسُ D855 — أيقونةُ الأرباح بلون نتيجتها كتريدنق فيو (المالك 2026-12-01: «فاقت أخضر، خاسرةٌ أحمر، تعادلٌ برتقاليّ»).
  ١ الأمريكيّ من «مفاجأة الأرباح» في ناسداك بتاريخ الإعلان نفسِه: فاقت ⇒ up · دون ⇒ down · ±1٪ ⇒ flat — ومن المَعبر الواحد.
  ٢ السعوديّ من إعلان «تداول»: صافي الربح مقابل الربع المماثل (خانتُه تُقرأ الآن) — نموّ ⇒ up · تراجعٌ أو خسارة ⇒ down · ±2٪ ⇒ flat.
  ٣ ما لا نتيجةَ مقروءةً له بلا لون، وموعدُ ياهو الماضي بجوار نتيجةٍ مقروءة لا يتكرّر؛ والقادمُ «قادم».
  ٤ الرسمُ يلوّن ‏E بنتيجته والقائمةُ كذلك، والتوزيعُ أزرق (لا يُخلط بأخضر الأرباح).

    python3 scripts/audit/earnings_tone_d855.py
"""
import os
import pathlib
import sys
import tempfile

_SB = tempfile.mkdtemp(prefix="sp_d855_")
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
os.environ["SP_STATE_DIR"] = _SB
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
fail = 0


def check(ok, label):
    global fail
    fail |= not ok
    print(f"{'PASS' if ok else 'FAIL'} {label}")


from app.services import earnings_results as ER, corp_events as CE, results_announcements as RA, lastgood  # noqa: E402

body = ('{"data":{"earningsSurpriseTable":{"rows":['
        '{"dateReported":"11/19/2025","eps":"1.30","consensusForecast":"1.25","percentageSurprise":"4"},'
        '{"dateReported":"8/27/2025","eps":"1.05","consensusForecast":"1.05","percentageSurprise":"0.4"},'
        '{"dateReported":"5/28/2025","eps":"0.81","consensusForecast":"0.93","percentageSurprise":"-12.9"}]}}}')
us = ER.parse_nasdaq(body)
src = (ROOT / "backend/app/services/earnings_results.py").read_text(encoding="utf-8")
check([r["tone"] for r in us] == ["up", "flat", "down"] and us[0]["d"] == "2025-11-19" and "TH._blocking_fetch" in src
      and "api.nasdaq.com/api/company/" in src and ER.parse_nasdaq("<html>") == [],
      "١ الأمريكيّ: فاقت ⇒ up · ±1٪ ⇒ flat · دون ⇒ down — بتاريخ الإعلان ومن المَعبر الواحد")
q = RA.parse("صافي الربح (الخسارة) العائد لمساهمي المصدر | 110 | 100 | 10 | 90 | 22\nجميع الأرقام بالـ (مليون) ريال سعودي",
             "X announces its Interim Financial results for the Period Ending on 2026-06-30( Six Months )")
lastgood.save(RA.STORE.format("1234"), {"at": "2026-07-28", "items": [
    {"as_of": "2026-06-30", "months": 6, "quarter": q["quarter"], "announced": "2026-07-27", "id": "a"},
    {"as_of": "2026-03-31", "months": 3, "quarter": {"net_income": -5e6}, "announced": "2026-04-28", "id": "b"},
    {"as_of": "2025-09-30", "months": 9, "quarter": {"net_income": 50.5e6}, "announced": "2025-10-28", "id": "c"},
    {"as_of": "2024-09-30", "months": 9, "quarter": {"net_income": 50e6}, "announced": "2024-10-29", "id": "d"}]})
sa = {r["d"]: r for r in ER.sa("1234.SR") or []}
check(q["quarter"].get("net_income_prev") == 100e6 and sa["2026-07-27"]["tone"] == "up" and sa["2026-07-27"]["ch"] == 10.0
      and sa["2026-04-28"]["tone"] == "down" and sa["2025-10-28"]["tone"] == "flat",
      "٢ السعوديّ: نموٌّ عن الربع المماثل ⇒ up · خسارة ⇒ down · ±2٪ ⇒ flat — والمماثلُ من الإعلان أو من سجلّه")
ev = CE.earnings({"dates": ["2025-11-20", "2025-02-01", "2026-02-25"], "is_estimate": True}, "2026-01-01", us, False)
by = {e["d"]: e for e in ev}
check("2025-11-20" not in by and by["2025-11-19"]["tone"] == "up" and by["2025-02-01"]["tone"] is None and by["2025-02-01"]["title"] == "بلا نتيجةٍ مقروءة"
      and by["2026-02-25"].get("upcoming") and "تقديريّ" in by["2026-02-25"]["label"],
      "٣ لا لونَ بلا رقم، ولا تكرارَ بجوار نتيجةٍ مقروءة، والقادمُ «قادم»")
pc = (ROOT / "frontend/src/components/chart/ProChart.tsx").read_text(encoding="utf-8")
css = (ROOT / "frontend/src/styles/globals.css").read_text(encoding="utf-8")
check('const ern = es.find(e => e.k === "earnings" && e.tone);' in pc and 'up: ["--pos-ink"' in pc and 'down: ["--neg-ink"' in pc and 'flat: ["--gauge-warn"' in pc
      and 'D: ["--info-ink"' in pc and '.ce-ic[data-tone="up"]' in css and '.ce-ic[data-tone="flat"]' in css,
      "٤ الرسمُ والقائمةُ يلوّنان ‏E بنتيجته، والتوزيعُ أزرق")
print("\nالنتيجة:", "نظيف ✔" if not fail else "عطب ✖")
sys.exit(fail)

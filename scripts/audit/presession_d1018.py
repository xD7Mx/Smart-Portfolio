#!/usr/bin/env python3
"""حارسُ D1018 — خطّةُ ما قبل الافتتاح الأمريكيّ: أين يكمن الربحُ واتّجاهُه قبل أن تبدأ الجلسة.

المالك 2026-12-11: «السوقُ الأمريكيُّ أصبح 23 ساعة، فلديه إمكانيةُ أن يتحضّر ويتجهّز قبل بدء الجلسة لاكتشاف الأرباح أين تكمن في اتّجاه الفرصة».

  ١ الفجوة: سعرُ الجلسة الليلية إن حمله المصدر وإلا ما قبل الافتتاح، مقابل إغلاق أمس
  ٢ التدفّق: صافي مال الصفقات غير الاعتيادية (الشراءُ موجبٌ والبيعُ سالب) منذ تاريخٍ معلوم
  ٣ الخطّة: شاهدان فأكثر بلا معارضٍ ⇒ بندٌ باتّجاهه وأسبابه؛ والشاهدُ الواحدُ أو المتعارضان لا؛ ووسمُ «نتائج اليوم»؛ والترتيبُ بعدد الشهود
  ٤ الخطّةُ ترتّب فرصَ اليوم في صيد صقر (‏sides — لليوم وحده) ولا تُضيف دخولاً: الترتيبُ في ‏saqr_trader يقرؤها، والبواباتُ كما هي
  ٥ تُعدّ قبل الافتتاح (‏15:45 و‏16:45 بتوقيت الرياض) في أيام السوق الأمريكيّ، ونقطتُها للقراءة

    python3 scripts/audit/presession_d1018.py
"""
import asyncio
import json
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d1018_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {detail}" if detail else ""))


from app.services import presession as P  # noqa: E402

g1 = P.ext_gap({"regularMarketPreviousClose": 100, "overnightMarketPrice": 103, "preMarketPrice": 101})
g2 = P.ext_gap({"regularMarketPreviousClose": 100, "preMarketPrice": 97.5})
g3 = P.ext_gap({"regularMarketPreviousClose": 100})
check(g1 == (3.0, "الجلسة الليلية") and g2 == (-2.5, "ما قبل الافتتاح") and g3 == (None, ""),
      "١ الفجوةُ من الجلسة الليلية إن حملها المصدر وإلا ما قبل الافتتاح، مقابل إغلاق أمس — ولا سعرَ ⇒ لا فجوة", f"{g1} · {g2} · {g3}")

al = [{"symbol": "AAA", "type": "call", "prem": 300000, "date": "2026-12-10"}, {"symbol": "AAA", "type": "put", "prem": 50000, "date": "2026-12-10"},
      {"symbol": "BBB", "type": "put", "prem": 900000, "date": "2026-12-10"}, {"symbol": "CCC", "type": "call", "prem": 999999, "date": "2026-12-01"}]
fl = P.flows(al, "2026-12-08")
check(fl == {"AAA": 250000.0, "BBB": -900000.0}, "٢ التدفّق: صافي مال الصفقات غير الاعتيادية (الشراءُ موجب والبيعُ سالب) منذ التاريخ — والأقدمُ لا يُحسب", str(fl))

today = datetime.now(timezone.utc).date().isoformat()
et = int(datetime.now(timezone.utc).timestamp())
quotes = {"AAA": {"regularMarketPreviousClose": 100, "preMarketPrice": 103, "shortName": "Aaa"},           # فجوةٌ + تدفّقٌ صاعدان ⇒ صعود (2)
          "BBB": {"regularMarketPreviousClose": 50, "preMarketPrice": 48},                                 # فجوةٌ + تدفّقٌ + فرصةٌ هابطة ⇒ هبوط (3)
          "DDD": {"regularMarketPreviousClose": 20, "preMarketPrice": 21, "earningsTimestamp": et},         # فجوةٌ صاعدةٌ + فرصةٌ هابطة ⇒ متعارض
          "EEE": {"regularMarketPreviousClose": 10, "preMarketPrice": 10.5},                               # شاهدٌ واحد
          "FFF": {"regularMarketPreviousClose": 10, "preMarketPrice": 10.4, "earningsTimestamp": et}}      # فجوة + فرصة صاعدتان + نتائج
opps = {"BBB": {"side": "short", "setup": "كسر الدعم", "quality": 72}, "DDD": {"side": "short"}, "FFF": {"side": "long", "quality": 80}}
items = P.build(quotes, fl, opps, today)
by = {x["symbol"]: x for x in items}
check([x["symbol"] for x in items][0] == "BBB" and set(by) == {"AAA", "BBB", "FFF"} and by["BBB"]["side"] == "short" and by["BBB"]["votes"] == 3
      and by["AAA"]["side"] == "long" and by["AAA"]["votes"] == 2 and by["FFF"]["earnings"] and not by["AAA"]["earnings"]
      and any("فجوة" in w for w in by["AAA"]["why"]) and any("تدفّق" in w for w in by["AAA"]["why"]) and any("فرصةُ صقر" in w for w in by["BBB"]["why"]),
      "٣ الخطّة: شاهدان فأكثر بلا معارض ⇒ بندٌ باتّجاهه وأسبابه (‏BBB هبوطٌ بثلاثة شهود أوّلاً · ‏AAA صعودٌ بشاهدين)؛ والمتعارضُ (‏DDD) والشاهدُ الواحد (‏EEE) لا؛ ووسمُ نتائج اليوم",
      json.dumps([(x["symbol"], x["side"], x["votes"], x["earnings"]) for x in items], ensure_ascii=False))

# ٤ الخطّةُ ترتّب صيدَ صقر وحده
d = {"at": datetime.now(timezone.utc).isoformat(), "date": today, "read": 5, "items": items}
with open(P._path(), "w", encoding="utf-8") as f:
    json.dump(d, f, ensure_ascii=False)
s_today, s_old = P.sides(), P.sides("2000-01-01")
tr = (ROOT / "backend/app/services/saqr_trader.py").read_text(encoding="utf-8")
check(s_today == {"AAA": "long", "BBB": "short", "FFF": "long"} and s_old == {} and "plan_side = PS.sides()" in tr and "agree(kv) * 1e6" in tr
      and tr.count("CN.confirm") >= 1,
      "٤ الخطّةُ لليوم وحده ترتّب فرصَ اليوم في صيد صقر (ما اتّفق اتّجاهُه أوّلاً) — ترتيبٌ لا دخولٌ جديد، وحكمُ صقر لحظةَ الشراء باقٍ",
      f"{s_today} · أمسِ {s_old}")

sch = (ROOT / "backend/app/scheduler/scheduler.py").read_text(encoding="utf-8")
mk = (ROOT / "backend/app/api/v1/endpoints/market.py").read_text(encoding="utf-8")
v = P.view()
check('add_job(job_presession, CronTrigger(day_of_week=US_TRADING_DAYS, hour="15,16", minute=45)' in sch and '@router.get("/saqr/presession")' in mk
      and v["items"] and v["read"] == 5,
      "٥ تُعدّ قبل الافتتاح (‏15:45 و‏16:45 بتوقيت الرياض) في أيام السوق الأمريكيّ، ونقطتُها للقراءة", str({k: v[k] for k in ("date", "read")}))

# ٦ (‏D1019) الخبر: المستفيدون والمتضرّرون من مجال المسح وحده — رمزٌ خارجه يُحذف، والحدثُ الطفيفُ يُعرض ولا يشهد
evs = [{"event": "حظرُ تصدير رقائق إلى الصين", "strength": 3, "up": [{"s": "intc", "why": "مصنعٌ محلّيّ"}, {"s": "ZZZZ", "why": "مختلَق"}],
        "down": [{"s": "NVDA", "why": "مبيعاتُ الصين"}, {"s": "AMD", "why": "مبيعاتُ الصين"}]},
       {"event": "ترقيةُ محلّلٍ طفيفة", "strength": 1, "up": [{"s": "AAPL", "why": "رفعُ السعر المستهدف"}]},
       {"event": "حدثٌ بلا رموزٍ مسموحة", "strength": 3, "up": [{"s": "QQQQ"}]}, "نصٌّ ليس حدثاً"]
clean, sp = P.spill_map(evs, {"INTC", "NVDA", "AMD", "AAPL"})
check(len(clean) == 2 and [x["s"] for x in clean[0]["up"]] == ["INTC"] and sp.get("NVDA", {}).get("sign") == -1 and sp.get("INTC", {}).get("sign") == 1
      and "AAPL" not in sp and "ZZZZ" not in str(clean) and "مستفيدٌ" in sp["INTC"]["why"] and "متضرّرٌ" in sp["AMD"]["why"],
      "٦ ‏D1019 أخبارُ السوق: المستفيدون والمتضرّرون من مجال المسح وحده (رمزٌ خارجه يُحذف — لا اختلاق)، والحدثُ الطفيفُ يُعرض ولا يشهد، والحدثُ بلا رمزٍ مسموحٍ يسقط",
      json.dumps({"events": len(clean), "spill": sp}, ensure_ascii=False)[:260])
nv = P.news_votes({"NVDA": {"impact": "إيجابي", "strength": 2, "event": "نتائجُ فوق التوقّعات"}, "INTC": {"impact": "سلبي", "strength": 3, "event": "تحقيق"},
                   "AMD": {"impact": "إيجابي", "strength": 1, "event": "طفيف"}}, sp)
check("NVDA" not in nv and "INTC" not in nv and nv.get("AMD", {}).get("sign") == -1 and "متضرّرٌ" in nv["AMD"]["why"],
      "٧ ‏D1019 شاهدُ الخبر: خبرُ الشركة (قوّة ≥2) وأثرُ السوق إن تعارضا فلا شاهد (‏NVDA · ‏INTC)، والطفيفُ يترك المجالَ لأثر السوق (‏AMD متضرّر)",
      json.dumps(nv, ensure_ascii=False)[:200])
it2 = P.build({"AMD": {"regularMarketPreviousClose": 100, "preMarketPrice": 97}}, {}, {}, today, nv)
check(len(it2) == 1 and it2[0]["side"] == "short" and it2[0]["votes"] == 2 and it2[0]["news"] and any("متضرّرٌ" in w for w in it2[0]["why"]),
      "٨ ‏D1019 الخبرُ شاهدٌ رابع: فجوةٌ هابطةٌ وخبرٌ يضرّ ‏AMD ⇒ بندُ هبوطٍ بشاهدين وسببُه في الأسباب", json.dumps(it2, ensure_ascii=False)[:200])

print("\nالنتيجة:", "عطب ✖" if fail else "نظيف ✔")
sys.exit(fail)

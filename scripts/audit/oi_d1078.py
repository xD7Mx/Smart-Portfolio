#!/usr/bin/env python3
"""حارسُ D1078 — لقطةُ العقود القائمة اليوميّة (المالك 2026-12-17: «نعم ابدأ الحفظ، لكن إذا كانت غيرَ مجديةٍ أو تأخذ مساحةً من الذاكرة
فلنوفّر العناء والجهد»).

  ١ لقطةٌ واحدةٌ لليوم: ‏SPY · QQQ · IWM، الآجالُ حتى 14 يوماً وأسعارُ التنفيذ في ‏±8٪، العقودُ القائمةُ والتقلّبُ للشراء والبيع — والثانيةُ في اليوم نفسِه لا تُكتب
  ٢ صغيرة: ملفٌّ مضغوطٌ واحد، دون 200 كيلوبايت لليوم بسلسلةٍ كاملة — ويُحذف ما مضى عليه 400 يوم
  ٣ تُؤخذ مرّةً في أيّام التداول الأمريكيّة بعد الافتتاح، ولا تُكتب والسوقُ مغلق، وخطؤها لا يُرفع
  ٤ غايتُها مكتوبة: ‏H025 قيست 2026-12-29 على تاريخٍ مفتوحٍ فسقطت مستوياتٍ تردّ السعر أو تجذبه، وبقيت قراءتُها شرطَ انتظارٍ في
    خطّة اليوم المجمَّدة (‏H284) — فاستمرّ الحفظ؛ ومتى رُفضت ‏H284 سقطت غايتُه. و‏H026 (القياسُ البديلُ) مرفوض
"""
import asyncio
import gzip
import json
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d1078_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
from app.services import oi_snapshot as OS        # noqa: E402
import app.services.options_chain as OC           # noqa: E402

fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}{' — ' + detail if detail else ''}")


PX = {"SPY": 680.0, "QQQ": 630.0, "IWM": 245.0}


async def chain(sym, t=None):
    if t is None:
        return {"price": PX[sym], "expirations": [{"t": i, "date": f"2026-12-{17 + i:02d}", "dte": i} for i in range(0, 25)]}
    lo, hi = int(PX[sym] * 0.7), int(PX[sym] * 1.3)
    rows = [{"strike": float(k), "oi": 1000 + k, "iv": 18.5} for k in range(lo, hi)]
    return {"price": PX[sym], "calls": rows, "puts": rows}


OC.chain = chain
NOW = datetime(2026, 12, 17, 14, 50, tzinfo=timezone.utc)
r1 = asyncio.run(OS.snap(NOW))
path = os.path.join(_SB, "oi", "2026-12-17.json.gz")
d = json.loads(gzip.decompress(open(path, "rb").read())) if os.path.exists(path) else {}
spy = (d.get("syms") or {}).get("SPY") or {}
ks = [r[0] for r in (spy.get("exp") or {}).get("2026-12-17") or []]
r2 = asyncio.run(OS.snap(NOW))
check(set(d.get("syms") or {}) == {"SPY", "QQQ", "IWM"} and len(spy.get("exp") or {}) == 15 and ks and min(ks) >= 680 * 0.92 and max(ks) <= 680 * 1.08
      and (spy["exp"]["2026-12-17"][0][1:] == [1000 + int(ks[0]), 1000 + int(ks[0]), 18.5, 18.5]) and "skip" in r2,
      "١ لقطةٌ واحدةٌ لليوم: ثلاثةُ صناديق، الآجالُ حتى 14 يوماً، ‏±8٪، العقودُ القائمةُ والتقلّب للجهتين — والثانيةُ لا تُكتب",
      f"آجال={len(spy.get('exp') or {})} · {r2}")
check(r1.get("bytes", 10**9) < 200_000, "٢ صغيرة: ملفٌّ مضغوطٌ دون 200 كيلوبايت لليوم بسلسلةٍ كاملة", f"{r1.get('bytes')} بايت · {r1.get('rows')} صفّاً")
for day in ("2025-01-01", "2025-11-20", "2026-12-16"):
    open(os.path.join(_SB, "oi", f"{day}.json.gz"), "wb").write(b"x")
n = OS.prune("2026-12-17")
left = sorted(f[:10] for f in os.listdir(os.path.join(_SB, "oi")))
check(n == 1 and left == ["2025-11-20", "2026-12-16", "2026-12-17"], "٢ب يُحذف ما مضى عليه أكثرُ من 400 يوم وحده", str(left))

sch = (ROOT / "backend/app/scheduler/scheduler.py").read_text(encoding="utf-8")
job = sch[sch.index("async def job_oi_snapshot"):sch.index("async def job_uoa_night")]
check('CronTrigger(day_of_week=US_TRADING_DAYS, hour=17, minute=50), id="oi_snapshot"' in sch and '!= "open"' in job and "except Exception" in job,
      "٣ مرّةً في أيّام التداول الأمريكيّة بعد الافتتاح، ولا تُكتب والسوقُ مغلق، وخطؤها لا يُرفع")

H = {h["id"]: h for h in json.loads((ROOT / "docs/saqr_hypotheses.json").read_text(encoding="utf-8"))["hypotheses"]}
h25, h284 = H.get("H025", {}), H.get("H284", {})
check(H.get("H026", {}).get("status") == "rejected" and "D1078" in (h25.get("ref") or []) and h25.get("status") == "rejected" and (ROOT / h25.get("path", "-")).is_file()
      and "H284" in h25.get("evidence", "") and h284.get("status") not in (None, "rejected"),
      "٤ غايتُها مكتوبة: H025 قيست فسقطت مستوياتٍ وبقيت قراءتُها شرطَ انتظارٍ في H284 القائمة، وH026 (القياسُ البديل) مرفوض", f"H025 {h25.get('status')} · H284 {h284.get('status')}")

print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)

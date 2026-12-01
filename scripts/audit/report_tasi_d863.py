#!/usr/bin/env python3
"""حارسُ D863 — مؤشّرُ تاسي في تقارير المحفظة هو مؤشّرُ تاسي في قسم الأبحاث.

المالك 2026-12-01: «مؤشّرُ تاسي داخل قسم تقارير المحفظة — الأسبوعيّ والشهريّ والبقيّة — استبدله بمؤشّر تاسي الموجود في قسم أبحاث
السوق». كانت التقاريرُ ترسم شموعاً شهريّةً لخمس سنواتٍ بمكوِّنها (‏D717)، وورقةُ قسم الأبحاث اليوميةُ ترسم تاسي اليوميّ بمؤشّر دحم
والمتوسّطين الأسّيّين 20 و50 وستوكاستيك RSI (‏svg_d7m). فرسمان لمؤشّرٍ واحد. صار الرسمُ واحداً:

  ١ ‏reports.tasi_chart يرسم بدالّة الورقة نفسِها (‏svg_d7m) وبعنوانها نفسِه، من شموع تاسي اليومية نفسِها بتحويلها نفسِه (آخرُ 260 جلسة).
  ٢ ينتهي بيوم إنشاء التقرير (بتوقيت الرياض): التقريرُ القديمُ يرى تاسي كما كان يومَه ولو جدّت شموعٌ بعده.
  ٣ أقلُّ من ثلاثين شمعةً لا رسم — لا رسمَ مختلَق؛ والقراءةُ لا تنتظر شموعاً متعثّرةً بلا حدّ، وتعذّرُها يحذف القسمَ لا التقرير.
  ٤ عمرُ المخبّأ دون الساعة فلا يُكتب على القرص (‏cache · D146 · D843) — والرسمُ لا يُخزَّن في التقرير بل يُرسم عند فتحه.
  ٥ والورقةُ تعرضه صورةً (‏data:image/svg+xml) لا شيفرةً تُحقن، ولا تعود الشموعُ الشهريّة المخزَّنة في القديم.
(والصورةُ نفسُها في المتصفّح يقيسها ‎ui_d711.mjs‎.)

    python3 scripts/audit/report_tasi_d863.py
"""
import asyncio
import datetime as dt
import math
import os
import pathlib
import re
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="d863-")
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
os.environ["SP_STATE_DIR"] = _SB
fail = 0


def check(ok, label, det=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {det}" if det else ""))


from app.api.v1.endpoints import reports as R          # noqa: E402
from app.services import cache, market_data             # noqa: E402
from app.services import research_paper as RP           # noqa: E402

src = (ROOT / "backend/app/api/v1/endpoints/reports.py").read_text(encoding="utf-8")
rp = (ROOT / "backend/app/services/research_paper.py").read_text(encoding="utf-8")
m = re.search(r'svg_d7m\(m\.get\("daily"\) or \[\], title="([^"]+)"', rp)
fn = src[src.index("async def tasi_chart("):src.index("async def _return_growth_boxes(")]
check(m and R.TASI_TITLE == m.group(1) and "RP.svg_d7m" in fn and "RP._bars_ok" in src,
      "١ رسمُ التقرير بدالّة ورقة قسم الأبحاث نفسِها وعنوانِها", m.group(1) if m else "عنوانُ الورقة غيرُ موجود")

bars, p, d = [], 11000.0, dt.date(2024, 6, 1)
while len(bars) < 640:
    d += dt.timedelta(days=1)
    if d.weekday() in (4, 5):
        continue
    k = len(bars)
    o, c = p, p * (1 + 0.011 * math.sin(k / 8) + 0.003 * math.cos(k / 2.5))
    bars.append({"date": d.isoformat() + "T00:00:00", "open": o, "high": max(o, c) * 1.004, "low": min(o, c) * 0.996, "close": c, "volume": 1e8})
    p = c
state = {"bars": bars, "calls": 0, "boom": False}


async def fake(sym, iv):
    state["calls"] += 1
    if state["boom"]:
        raise RuntimeError("المصدرُ متعثّر")
    return state["bars"] if (sym, iv) == ("^TASI.SR", "1d") else []

market_data.market_service.get_bars = fake
ttls = []
_set = cache.set
cache.set = lambda k, v, ttl=None, *a, **kw: (ttls.append(ttl), _set(k, v, ttl, *a, **kw))[1]

upto = "2026-02-26"
out = asyncio.run(R.tasi_chart(upto))
paper = [{"d": b["date"][:10], "o": b["open"], "h": b["high"], "l": b["low"], "c": b["close"]} for b in RP._bars_ok(bars) if b["date"][:10] <= upto][-260:]
mine = [{k: x[k] for k in ("d", "o", "h", "l", "c")} for x in R.tasi_chart_bars(bars, upto)]
same = out and out["svg"] == RP.svg_d7m(R.tasi_chart_bars(bars, upto), 706, 380, m.group(1) if m else "")
check(same and mine == paper and len(mine) == 260,
      "٢ والشموعُ شموعُ الورقة بتحويلها (آخرُ 260 جلسة)، والرسمُ هو رسمُها حرفاً بحرف", f"{len(mine)} شمعة")
svg = (out or {}).get("svg") or ""
check(all(t in svg for t in ("EMA 20", "EMA 50", "Stoch RSI 3 3 14 14", "TASI · Tadawul All Shares Index · 1D")) and "<script" not in svg
      and not re.search(r"\bon\w+=", svg),
      "٣ وفيه المتوسّطان الأسّيّان 20 و50 وستوكاستيك RSI كالورقة، ولا شيفرةَ فيه")
check(out and out["asof"] == max(b["d"] for b in paper) <= upto, "٤ وينتهي بيوم التقرير", (out or {}).get("asof", "—"))
cache._store.clear() if hasattr(cache, "_store") else None
state["bars"] = bars + [{**bars[-1], "date": "2027-01-05T00:00:00", "close": bars[-1]["close"] * 1.3}]
later = asyncio.run(R.tasi_chart(upto))
check(later and later["svg"] == out["svg"], "٥ والتقريرُ القديمُ يرى تاسي كما كان يومَه ولو جدّت شموعٌ بعده")
state["bars"] = bars
n0 = state["calls"]
again = asyncio.run(R.tasi_chart(upto))
check(again == later and state["calls"] == n0, "٦ وفتحُه ثانيةً من المخبّأ بلا جلبٍ جديد")
check(ttls and all(t is not None and t < 3600 for t in ttls), "٧ وعمرُ المخبّأ دون الساعة — لا يُكتب الرسمُ على القرص", f"{sorted(set(ttls))}")
check(asyncio.run(R.tasi_chart("2024-06-20")) is None, "٨ وأقلُّ من ثلاثين شمعةً لا رسم — لا رسمَ مختلَق")
gr = src[src.index("async def get_report("):src.index("@router.delete")]
check("asyncio.wait_for(tasi_chart(_riyadh_day(r.generated_at)), TASI_CHART_WAIT)" in gr and 'data["tasi_chart"] = None' in gr
      and 'data.pop("tasi_candles", None)' in gr and 0 < R.TASI_CHART_WAIT <= 15,
      "٩ والقراءةُ تنتظره بحدّ، وتعذّرُه يحذف القسمَ لا التقرير، والشموعُ الشهريّةُ المخزَّنة لا تُرسل", f"{R.TASI_CHART_WAIT}ث")
state["boom"] = True
try:
    asyncio.run(R.tasi_chart("2026-03-03"))
    boom = False
except Exception:                                                  # noqa: BLE001
    boom = True
check(boom, "١٠ وتعثّرُ المصدر يصل إلى القراءة فتحذف القسم — لا يُخبّأ رسمٌ فارغٌ مكانَه")
check(R._riyadh_day(dt.datetime(2026, 11, 30, 22, 30, tzinfo=dt.timezone.utc)) == "2026-12-01" and R._riyadh_day(None) is None,
      "١١ ويومُ التقرير بتوقيت الرياض — يومُ السوق")
gen = src[src.index("async def generate_report(") if "async def generate_report(" in src else src.index("content = {"):]
check('"tasi_candles"' not in gen[:gen.index("summary=content")] and "_tasi_candles(" not in src,
      "١٢ والرسمُ لا يُخزَّن في التقرير عند إنشائه — يُرسم عند فتحه فيعمّ القديمَ والجديد")
rd = (ROOT / "frontend/src/components/reports/ReportDocument.tsx").read_text(encoding="utf-8")
rdir = "".join(f.read_text(encoding="utf-8") for f in (ROOT / "frontend/src/components/reports").glob("*.tsx"))
check('"data:image/svg+xml;charset=utf-8," + encodeURIComponent(data.tasi_chart.svg)' in rd and "dangerouslySetInnerHTML" not in rdir
      and 'data-role="report-tasi-chart"' in rd and "alt=" in rd[rd.index('data-role="report-tasi-chart"') - 20:][:200],
      "١٣ والورقةُ تعرضه صورةً بنصٍّ بديل لا شيفرةً تُحقن")
print("\nالنتيجة:", "نظيف ✔" if not fail else "عطب ✖")
sys.exit(fail)

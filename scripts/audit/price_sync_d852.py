#!/usr/bin/env python3
"""حارسُ D852 — رقمٌ واحدٌ في الرسم والقائمة (المالك 2026-12-01: «الرقمُ على الرسم لا يطابق القائمةَ الجانبية، وتاسي وشركاتُ السوق السعوديّ
في الرسم والقائمة لا تجلب أحدثَ سعرٍ من الموقع»).
  ١ تاسي في القائمة من خدمة المؤشّر في «تداول» (كالرسم) لا من ياهو — ولقطةُ الشركات توقَظ من مسار القائمة ومن مسار الرسم.
  ٢ القائمةُ بإيقاع الجلسة (خمسُ ثوانٍ والسعوديُّ مفتوح) لا مرّةً عند الفتح — و«محفظتي» منها.
  ٣ صفُّ الشركة المفتوحة يقرأ السعرَ الحيَّ نفسَه الذي يقرؤه الرسم.

    python3 scripts/audit/price_sync_d852.py
"""
import asyncio
import os
import pathlib
import sys
import tempfile

_SB = tempfile.mkdtemp(prefix="sp_d852_")
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
os.environ["SP_STATE_DIR"] = _SB
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
fail = 0


def check(ok, label):
    global fail
    fail |= not ok
    print(f"{'PASS' if ok else 'FAIL'} {label}")


from app.services import cache, tadawul_market as TM  # noqa: E402
from app.services.market_data import MarketDataService  # noqa: E402

kicks = []
TM.ensure_fresh = lambda *a, **k: kicks.append(1) or False
cache.set(TM.INDEX_KEY, {"symbol": "^TASI", "price": 11234.56, "change": 12.3, "change_pct": 0.11, "prev_close": 11222.26, "source": "تداول"}, 60)
svc = MarketDataService.__new__(MarketDataService)
yahoo = []


async def _bq(self, syms):
    yahoo.extend(syms)
    return {}


async def _each(self, syms, budget):
    return {}

MarketDataService._batch_quotes = _bq
MarketDataService._each_within = _each
out = asyncio.run(MarketDataService.get_prices(svc, ["^TASI.SR"]))
check((out.get("^TASI.SR") or {}).get("price") == 11234.56 and (out["^TASI.SR"] or {}).get("source") == "تداول" and "^TASI.SR" not in yahoo and kicks,
      "١ تاسي في القائمة من «تداول» كالرسم لا من ياهو، ومسارُ القائمة يوقظ اللقطة")
lq = (ROOT / "backend/app/services/live_quote.py").read_text(encoding="utf-8")
seg = lq[lq.index("async def live("):lq.index("def ttl_for")]
check("TM.ensure_fresh()" in seg and seg.index("TM.ensure_fresh()") < seg.index("MarketDataService._tadawul_price(code)"),
      "١ مسارُ الرسم يوقظ لقطةَ «تداول» قبل أن يقرأ سعرَ الشركة")
tr = (ROOT / "frontend/src/components/market/TradeRoom.tsx").read_text(encoding="utf-8")
check(tr.count("refetchInterval: listEvery") == 3 and 'ACT.includes(ses?.sa?.state || "") ? 5_000' in tr and "refetchInterval: 60_000" not in tr,
      "٢ القوائمُ الثلاث («محفظتي» والقائمتان) بإيقاع الجلسة — خمسُ ثوانٍ والسعوديُّ مفتوح")
check("const withLive = (r: Row): Row => (r.symbol === symbol && live?.price != null" in tr
      and "renderRow(withLive(r), i, editing && owner)" in tr and "renderRow(withLive(r), i, false, list2, rows2.length)" in tr,   # ‏D856: القسمُ الثاني بقائمته
      "٣ صفُّ الشركة المفتوحة يقرأ السعرَ الحيَّ نفسَه الذي يقرؤه الرسم")
print("\nالنتيجة:", "نظيف ✔" if not fail else "عطب ✖")
sys.exit(fail)

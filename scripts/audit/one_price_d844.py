#!/usr/bin/env python3
"""حارسُ D844 — سعرٌ واحدٌ في كلّ شاشة (المالك 2026-11-30): «السعرُ في الرسم البيانيّ لا يتحدّث كما في القائمة… لازم تطابقٌ بين الشريط
فوق والمحفظة تحت والرسم — بأسعار تداول».
  ١ السعرُ الحيُّ للسهم السعوديّ (الذي يحرّك شمعةَ الرسم) من لقطة «تداول» نفسِها التي تقرؤها القائمةُ واللسانُ والمحفظة — لا فارغ.
  ٢ وتاسي من خدمة المؤشّر في «تداول» — الرقمُ نفسُه في اللسان.
  ٣ الرسمُ يحرّك شمعتَه بسعر «تداول» في الجلسة ويصحّح إغلاقَ اليوم بعدها.

    python3 scripts/audit/one_price_d844.py
"""
import asyncio
import os
import pathlib
import sys
import tempfile

_SB = tempfile.mkdtemp(prefix="sp_d844_")
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
os.environ["SP_STATE_DIR"] = _SB
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
fail = 0


def check(ok, label, det=""):
    global fail
    fail |= not ok
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {det}" if det else ""))


from app.services import live_quote as LQ                  # noqa: E402
from app.services import tadawul_market as TM              # noqa: E402
from app.services import cache                              # noqa: E402


async def no_tv(market, tickers, cols=None):
    return {}
LQ.tv_scan = no_tv
TM.row_for = lambda s: {"price": 27.35, "prev_close": 27.10, "change_pct": 0.92, "volume": 1000}
cache.set(TM.INDEX_KEY, {"symbol": "^TASI", "price": 10812.4, "change": 25.1, "change_pct": 0.23, "prev_close": 10787.3, "source": "تداول"}, 60)
from app.services.market_data import MarketDataService   # noqa: E402
ref = MarketDataService._tadawul_price("2222")
a = asyncio.run(LQ.live("2222.SR"))
t = asyncio.run(LQ.live("^TASI.SR"))
check(a and a["price"] == 27.35 == (ref or {}).get("price") and a["source"] == "تداول" and a.get("time"),
      "١ السعرُ الحيُّ للسهم السعوديّ من لقطة «تداول» — هو نفسُه سعرُ القائمة والمحفظة", str({k: a.get(k) for k in ("price", "source")}))
check(t and t["price"] == 10812.4 and t["source"] == "تداول", "٢ وتاسي من خدمة المؤشّر في «تداول» — رقمُ اللسان نفسُه", str((t or {}).get("price")))
pc = (ROOT / "frontend/src/components/chart/ProChart.tsx").read_text(encoding="utf-8")
check('const official = (L as any)?.source === "تداول";' in pc and '((L.tape ?? L.session?.state) !== "open" && !official)' in pc,      # ‏D1265: على حال الأسعار نفسِها لا على ساعة الشاشة
      "٣ الرسمُ يحرّك شمعتَه بسعر «تداول» في الجلسة ويصحّح إغلاقَ اليوم بعدها")
print("\nالنتيجة:", "نظيف ✔" if not fail else "عطب ✖")
sys.exit(fail)

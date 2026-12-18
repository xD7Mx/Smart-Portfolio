#!/usr/bin/env python3
"""حارسُ D1094 — نقطةُ المحور اليوميّة فاصلاً لعقود البيع (اقتراحُ المالك 2026-12-18، مقيسٌ: ‏pivotfwd.py · ‏H046).

  ١ المحورُ من شمعة الأمس المكتملة (‏(أعلى + أدنى + إغلاق) ÷ 3) لا من شمعة اليوم، والسعرُ من السعر الحيّ، وتعذّرُهما لا يمنع الدخول
  ٢ SPY فوق المحور ⇐ لا بيعَ ويُقال السببُ والمحور؛ ودونه ⇐ المسارُ كما كان
  ٣ ‏H046 معتمدةٌ بقرارها، و‏H047 (الأطرُ الثلاثة · ‏RSI · ‏MACD · الحجم · الابتلاع لعقود اليوم) مرفوضة
"""
import asyncio
import json
import os
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d1094_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
from app.services import uoa as U                  # noqa: E402
from app.services import saqr_trader as T          # noqa: E402
import app.services.options_chain as OC            # noqa: E402
import app.services.live_quote as LQ               # noqa: E402
from app.services.market_data import market_service as M   # noqa: E402

fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}{' — ' + detail if detail else ''}")


NOW = datetime(2026, 12, 18, 15, 10, tzinfo=timezone.utc)
BARS = [("2026-12-16", 700.0, 690.0, 696.15), ("2026-12-17", 718.2, 704.9, 716.7), ("2026-12-18", 999.0, 1.0, 726.0)]


async def bars(sym, itv):
    return [{"time": int(datetime.fromisoformat(d + "T21:00:00+00:00").timestamp()), "high": h, "low": l, "close": c} for d, h, l, c in BARS]


PX = {"v": 716.4}


async def quotes(syms):
    return {"SPY": {"regularMarketPrice": PX["v"]}}
M.get_bars, LQ.yahoo_quotes = bars, quotes
px, piv = asyncio.run(T.spy_pivot(NOW))
check(px == 716.4 and abs(piv - (718.2 + 704.9 + 716.7) / 3) < 1e-9, "١ المحورُ من شمعة الأمس المكتملة (713.27) والسعرُ الحيّ (716.40)", f"{px} · {piv}")

TODAY = NOW.date().isoformat()
d = U.load()
d["alerts"] = [{"contract": "P1P", "symbol": "P1", "type": "put", "strike": 100, "expiry": (NOW + timedelta(days=1)).date().isoformat(), "t": 1,
                "date": TODAY, "at": NOW.isoformat(), "vol": 5000, "oi": 100, "prem": 900_000, "entry": 1.0, "src": "live", "status": "مستمرة", "dte": 1}]
U.save(d)


async def chain(sym, t=None):
    return {"price": 100, "calls": [], "puts": [{"contract": "P1P", "ask": 1.0, "bid": 0.95}]}


async def down():
    return "down"


async def none_(now=None):
    return None
OC.chain, U.regime_now, T.spy_gap, T.spy_rally2 = chain, down, none_, none_


def hunt(price):
    PX["v"] = price
    st = T.fresh(2000, True, "us")
    asyncio.run(T._fwd_hunt(st, NOW))
    return st


a, b = hunt(716.4), hunt(710.0)
ma = a.get("fwd_meta") or {}
check(not a["positions"] and "فوق محور اليوم" in (ma.get("why") or "") and ma.get("pivot") == 713.27 and len(b["positions"]) == 1,
      "٢ SPY ‏716.40 فوق محوره 713.27 ⇐ لا بيعَ والسببُ والمحورُ في العرض؛ و710 دونه ⇐ المسارُ كما كان", f"{ma.get('why')} · {len(b['positions'])}")


async def boom(*a, **k):
    raise RuntimeError("down")
M.get_bars = boom
check(asyncio.run(T.spy_pivot(NOW)) == (None, None), "١ب تعذّرُ الشموع ⇐ لا محور (لا خطأ ولا منع)")
H = {h["id"]: h for h in json.loads((ROOT / "docs/saqr_hypotheses.json").read_text(encoding="utf-8"))["hypotheses"]}
check(H.get("H046", {}).get("status") == "adopted" and "D1094" in (H.get("H046", {}).get("ref") or []) and H.get("H047", {}).get("status") == "rejected",
      "٣ ‏H046 معتمدةٌ بقرارها، و‏H047 مرفوضة")
print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)

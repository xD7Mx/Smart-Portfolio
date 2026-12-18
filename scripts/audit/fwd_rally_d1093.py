#!/usr/bin/env python3
"""حارسُ D1093 — لا عقودَ بيعٍ بعد ارتدادٍ صاعدٍ في يومين (عتابُ المالك 2026-12-18: «لماذا اختار عقدَ بيعٍ والسوقُ صاعد؟ لماذا هو غبيّ حتى الآن؟»
— ‏SPY 717P يومَ 18 بعد أن صعد SPY ‏+2.95٪ في الجلستين السابقتين والمتوسّطان ما زالا «هابطاً»).

  ١ الحركةُ من الجلستين المكتملتين (إغلاقُ الأمس ÷ ما قبله بجلستين)، ولا تدخل شمعةُ اليوم الناقصة، وتعذّرُها لا يمنع الدخول
  ٢ ‏+2٪ فأكثر ⇐ لا بيعَ اليوم ويُقال السببُ ورقمُه؛ ودونها ⇐ المسارُ كما كان
  ٣ الفرضيّاتُ: ‏H043 معتمدةٌ بقرارها، و‏H044 (عقدُ شراءٍ في السوق الهابط) و‏H045 (الجهتان معاً) مرفوضتان بقياس الساعة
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
_SB = tempfile.mkdtemp(prefix="sp_d1093_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
from app.services import uoa as U                  # noqa: E402
from app.services import saqr_trader as T          # noqa: E402
import app.services.options_chain as OC            # noqa: E402
from app.services.market_data import market_service as M   # noqa: E402

fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}{' — ' + detail if detail else ''}")


NOW = datetime(2026, 12, 18, 15, 10, tzinfo=timezone.utc)            # 10:10 بتوقيت نيويورك
BARS = [("2026-12-15", 699.0), ("2026-12-16", 696.15), ("2026-12-17", 716.7), ("2026-12-18", 726.0)]


async def bars(sym, itv):
    return [{"time": int(datetime.fromisoformat(d + "T21:00:00+00:00").timestamp()), "close": c} for d, c in BARS]
M.get_bars = bars
r2 = asyncio.run(T.spy_rally2(NOW))


async def boom(sym, itv):
    raise RuntimeError("down")
M.get_bars = boom
r_none = asyncio.run(T.spy_rally2(NOW))
check(r2 is not None and abs(r2 - (716.7 / 699.0 - 1)) < 1e-9 and r_none is None,
      "١ الحركةُ من الجلستين المكتملتين (‏716.7 ÷ 699.0 = +2.53٪) بلا شمعة اليوم، وتعذّرُها لا خطأ", f"{r2} · {r_none}")

TODAY = NOW.date().isoformat()
d = U.load()
d["alerts"] = [{"contract": "P1P", "symbol": "P1", "type": "put", "strike": 100, "expiry": (NOW + timedelta(days=1)).date().isoformat(), "t": 1,
                "date": TODAY, "at": NOW.isoformat(), "vol": 5000, "oi": 100, "prem": 900_000, "entry": 1.0, "src": "live", "status": "مستمرة", "dte": 1}]
U.save(d)


async def chain(sym, t=None):
    return {"price": 100, "calls": [], "puts": [{"contract": "P1P", "ask": 1.0, "bid": 0.95}]}


async def down():
    return "down"


async def no_gap():
    return None
async def no_pivot(now=None):                                       # ‏D1094: المحورُ ثابتٌ في الحارس
    return None, None
OC.chain, U.regime_now, T.spy_gap, T.spy_pivot = chain, down, no_gap, no_pivot


def hunt(v):
    async def r(now=None):
        return v
    T.spy_rally2 = r
    st = T.fresh(2000, True, "us")
    asyncio.run(T._fwd_hunt(st, NOW))
    return st


a, b = hunt(0.0295), hunt(0.012)
ma = a.get("fwd_meta") or {}
check(not a["positions"] and ma.get("rally2") == 2.95 and "صعد SPY" in (ma.get("why") or "") and len(b["positions"]) == 1,
      "٢ بعد ‏+2.95٪ في جلستين لا بيعَ اليوم والسببُ ورقمُه في العرض، وبعد ‏+1.2٪ المسارُ كما كان", f"{ma.get('why')} · {len(b['positions'])}")

H = {h["id"]: h for h in json.loads((ROOT / "docs/saqr_hypotheses.json").read_text(encoding="utf-8"))["hypotheses"]}
check(H.get("H043", {}).get("status") == "adopted" and "D1093" in (H.get("H043", {}).get("ref") or []) and H.get("H044", {}).get("status") == "rejected"
      and H.get("H045", {}).get("status") == "rejected" and "FWD_RALLY2 = 0.02" in (ROOT / "backend/app/services/saqr_trader.py").read_text(encoding="utf-8"),
      "٣ ‏H043 معتمدةٌ بقرارها، و‏H044 و‏H045 مرفوضتان، والعتبةُ 2٪")
print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)

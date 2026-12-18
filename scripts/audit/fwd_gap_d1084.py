#!/usr/bin/env python3
"""حارسُ D1084 — يومُ الفجوة الصاعدة لا عقودَ بيعٍ فيه (المالك 2026-12-17، صورةُ المنافس «كلُّها دخلناها مع الافتتاح» ومحفظتُنا حمراء:
افتتح SPY ‏+1.26٪ وصعد، واشترى مسارُ التدفّق عقدَي بيعٍ لأجل اليوم عند 10:10 فهبطا نصفَهما).

  ١ افتتح SPY صاعداً 0.5٪ فأكثر ⇐ لا دخولَ للتدفّق اليوم، ويُقال السببُ وفجوتُه
  ٢ دون 0.5٪ أو هابطاً ⇐ المسارُ كما كان؛ وتعذّرُ قراءة الفجوة لا يمنع الدخول
  ٣ الفرضيّتان مسجّلتان: ‏H029 (تركُ يوم الفجوة الصاعدة) معتمدةٌ بقرارها، و‏H030 (عقدُ شراءٍ يومَها والاتّجاهُ هابط) مرفوضة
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
_SB = tempfile.mkdtemp(prefix="sp_d1084_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
from app.services import uoa as U                  # noqa: E402
from app.services import saqr_trader as T          # noqa: E402
import app.services.options_chain as OC            # noqa: E402

fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}{' — ' + detail if detail else ''}")


NOW = datetime.now(timezone.utc).replace(hour=15, minute=0, second=0, microsecond=0)
TODAY = NOW.date().isoformat()
d = U.load()
d["alerts"] = [{"contract": "P1P", "symbol": "P1", "type": "put", "strike": 100, "expiry": (NOW + timedelta(days=1)).date().isoformat(), "t": 1,
                "date": TODAY, "at": NOW.isoformat(), "vol": 5000, "oi": 100, "prem": 900_000, "entry": 1.0, "src": "live", "status": "مستمرة", "dte": 1}]
U.save(d)


async def chain(sym, t=None):
    return {"price": 100, "calls": [], "puts": [{"contract": "P1P", "ask": 1.0, "bid": 0.95}]}


async def down():
    return "down"


OC.chain = chain
U.regime_now = down


async def _no_rally(now=None):                                       # ‏D1093: حركةُ اليومين ثابتةٌ في الحارس
    return None
T.spy_rally2 = _no_rally


async def _no_pivot(now=None):                                        # ‏D1094: المحورُ ثابتٌ في الحارس
    return None, None
T.spy_pivot = _no_pivot


def run(g):
    async def gap():
        if isinstance(g, Exception):
            raise g
        return g
    T.spy_gap = gap if not isinstance(g, Exception) else T.spy_gap
    st = T.fresh(2000, True, "us")
    asyncio.run(T._fwd_hunt(st, NOW))
    return st


st = run(0.0126)
m = st.get("fwd_meta") or {}
check(not st["positions"] and m.get("gap") == 1.26 and "افتتح SPY صاعداً" in (m.get("why") or ""),
      "١ افتتح SPY ‏+1.26٪ ⇐ لا عقدَ بيعٍ اليوم، والسببُ وفجوتُه في العرض", f"مراكز {len(st['positions'])} · {m.get('why')}")
s2, s3, s4 = run(0.003), run(-0.012), run(None)
check(len(s2["positions"]) == 1 and len(s3["positions"]) == 1 and len(s4["positions"]) == 1 and (s4.get("fwd_meta") or {}).get("gap") is None,
      "٢ فجوةُ ‏+0.3٪ أو هابطةٌ أو غيرُ مقروءة ⇐ المسارُ كما كان (عقدُ البيع يُشترى)")


async def boom(*a, **k):
    raise RuntimeError("quote down")
import app.services.live_quote as LQ               # noqa: E402
LQ.yahoo_quotes = boom
import importlib                                   # noqa: E402
check(asyncio.run(importlib.reload(T).spy_gap()) is None, "٢ب تعذّرُ السعر الحيّ ⇐ لا فجوة (‏None) لا خطأ")
H = {h["id"]: h for h in json.loads((ROOT / "docs/saqr_hypotheses.json").read_text(encoding="utf-8"))["hypotheses"]}
h29, h30 = H.get("H029") or {}, H.get("H030") or {}
check(h29.get("status") == "adopted" and "D1084" in (h29.get("ref") or []) and h30.get("status") == "rejected" and h29.get("source") == "المنافس"
      and 'FWD_GAP_UP = 0.005' in (ROOT / "backend/app/services/saqr_trader.py").read_text(encoding="utf-8"),
      "٣ ‏H029 معتمدةٌ بقرارها (‏D1084 · مصدرُها صورةُ المنافس) و‏H030 مرفوضة، والعتبةُ 0.5٪")
print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)

#!/usr/bin/env python3
"""حارسُ D1025 — قاعدةُ الاتّجاه المقيسةُ على 22 سنة (المالك 2026-12-14: «طبّق القاعدة»).

  ١ والسوقُ صاعدٌ وحده: شراءٌ عند السعر (لا خارجَ المال) لصناديق المؤشّرات والقطاعات بأجلٍ أقربُه إلى 45 بين 35 و60 يوماً، ضمن حدّ الصفقة،
     وما يفوق الحدَّ أو فارقُه واسعٌ يُترك بسببه، وثلاثةٌ في اليوم على الأكثر
  ٢ لا دخولَ في سوقٍ هابطٍ أو متذبذب، ولا دخولَ جديدَ للصندوق قبل سبعة أيام
  ٣ الخروجُ بالأجل وحده (قبل الانتهاء بيومين)، بلا جنيٍ ولا وقف — وما انتهى يُحسم
  ٤ الإعداد: «قاعدةُ الاتّجاه» توقف الصيدَ المعتاد والاختبارَ الأماميّ، والدورةُ تختارها أوّلاً

    python3 scripts/audit/trend_d1025.py
"""
import asyncio
import os
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d1025_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {detail}" if detail else ""))


from app.services import uoa as U  # noqa: E402
from app.services import saqr_trader as T  # noqa: E402
import app.services.options_chain as OC  # noqa: E402

NOW = datetime.now(timezone.utc)
PRICE = {"SPY": 700.0, "QQQ": 600.0, "XLF": 50.0, "XLE": 90.0, "XLU": 60.0}
WIDE = {"XLU"}


async def fake_chain(sym, t=None):
    S = PRICE.get(sym, 400.0)
    exps = [{"date": (NOW + timedelta(days=d)).date().isoformat(), "t": d, "dte": d} for d in (7, 30, 44, 52, 90)]
    if t is None:
        return {"price": S, "expirations": exps}
    rows = []
    for k in (S * 0.97, S, S * 1.03):
        ask = round(S * 0.03 * (1.4 if k < S else 1.0 if k == S else 0.6), 2)
        bid = round(ask * (0.6 if sym in WIDE else 0.95), 2)
        rows.append({"contract": f"{sym}{int(k)}C{t}", "strike": round(k, 2), "ask": ask, "bid": bid})
    return {"price": S, "calls": rows, "puts": []}
OC.chain = fake_chain


async def up():
    return "up"


async def down():
    return "down"
U.regime_now = up
st = T.fresh(5000, True, "us")
st["settings"] = {**(st.get("settings") or {}), "per_trade": 200}
asyncio.run(T._trend_hunt(st, NOW))
got = {p["symbol"]: p for p in st["positions"]}
xlf = got.get("XLF", {})
sk = st["trend_meta"]["skipped"]
check(list(got) == ["XLF"] and xlf.get("type") == "call" and xlf.get("strike") == 50.0 and xlf.get("t") == 44 and xlf.get("qty") == 1
      and xlf.get("trend") and xlf.get("auto") and not xlf.get("take_x") and "فوق حدّ الصفقة" in sk.get("SPY", "") and "فارقٌ واسع" in sk.get("XLU", ""),
      "١ والسوقُ صاعد: شراءٌ عند السعر (50 لا 51.5) بأجلٍ أقربُه إلى 45 (44)، ضمن حدّ 200$ — وما يفوقه أو فارقُه واسعٌ يُترك بسببه",
      f"{list(got)} · {xlf.get('strike')} · {xlf.get('t')} · {sk}")

st2 = T.fresh(50000, True, "us")   # رأسُ مالٍ يتّسع فيُقاس حدُّ اليوم لا النقد
st2["settings"] = {**(st2.get("settings") or {}), "per_trade": 2000, "guard": False}   # ‏D1261: المسارُ بقاعدته وحدها — وإدارةُ المخاطر عليه في guard_d1261
asyncio.run(T._trend_hunt(st2, NOW))
n_day = len(st2["positions"])
again = asyncio.run(T._trend_hunt(st2, NOW + timedelta(days=1)))
U.regime_now = down
st3 = T.fresh(5000, True, "us")
none_ = asyncio.run(T._trend_hunt(st3, NOW))
check(n_day == 3 and again is not None and all(p["symbol"] not in [q["symbol"] for q in st2["positions"][:3]] for p in st2["positions"][3:])
      and none_ is None and not st3["positions"],
      "٢ ثلاثةٌ في اليوم، ولا دخولَ جديدَ للصندوق قبل سبعة أيام، ولا شيءَ والسوقُ غيرُ صاعد",
      f"{[p['symbol'] for p in st2['positions']]} · هابط: {len(st3['positions'])}")

from app.services.market_session import NY  # noqa: E402
ny = NOW.astimezone(NY)
p = {"expiry": (ny.date() + timedelta(days=10)).isoformat()}
check(T.trend_exit(p, 0.01, NOW) is None and T.trend_exit(p, 99.0, NOW) is None
      and T.trend_exit({"expiry": (ny.date() + timedelta(days=2)).isoformat()}, 1.0, NOW)[0] == "time"
      and T.trend_exit({"expiry": "2020-01-01"}, None, NOW)[0] == "expiry",
      "٣ الخروجُ بالأجل وحده: لا وقفَ عند الهبوط ولا جنيَ عند الصعود، والخروجُ قبل الانتهاء بيومين، وما انتهى يُحسم")


async def q0(pp):
    return None, None, None, 0
T.quote_position = q0
st4 = T.fresh(5000, True, "us")
st4["positions"] = [{**xlf, "expiry": "2020-01-01"}]
out = asyncio.run(T._review(st4, NOW, None))
check(len(out) == 1 and out[0]["reason"] == "expiry" and not st4["positions"], "٣ب ما انتهى بلا طلبٍ يُحسم ولا يبقى معلّقاً", str([c["reason"] for c in out]))

st5 = T.fresh(5000, True, "us")
st5["settings"] = {**(st5.get("settings") or {}), "auto": True, "fwd": True}
T.save(st5)
asyncio.run(T.settings({"trend": True}, "us"))
c5 = T.cfg(T.load("us"))
src = (ROOT / "backend/app/services/saqr_trader.py").read_text(encoding="utf-8")
check(c5.get("trend") is True and not c5.get("auto") and c5.get("fwd") is True and src.index("_trend_hunt(st, now)") < src.index("_fwd_hunt(st, now)") < src.index("pos = await _hunt(st, now)"),
      "٤ «قاعدةُ الاتّجاه» توقف الصيدَ المعتاد ويبقى مسارُ التدفّق بجانبها (‏D1030)، والدورةُ تختارها أوّلاً", str({k: c5.get(k) for k in ("trend", "auto", "fwd")}))

# ‏D1058: عقدُ الاتّجاه لا يتجاوز ربعَ المحفظة
_tsrc = (ROOT / "backend/app/services/saqr_trader.py").read_text(encoding="utf-8")
_tj = (ROOT / "frontend/src/components/saqr/SaqrJourney.tsx").read_text(encoding="utf-8")
check("if equity(st) * 0.25 < budget:" in _tsrc and "عقدُ الاتّجاه" in _tsrc and 'meta["small"] = budget * 4' in _tsrc and "meta.small ?" in _tj,
      "‏D1058 قاعدةُ الاتّجاه تبدأ حين يكون حدُّ صفقتها ربعَ المحفظة (1,500$ ⇐ 6,000$) — لا عقدَ بالمحفظة كلِّها")
print("\nالنتيجة:", "عطب ✖" if fail else "نظيف ✔")
sys.exit(fail)

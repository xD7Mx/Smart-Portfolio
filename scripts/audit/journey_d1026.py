#!/usr/bin/env python3
"""حارسُ D1026 — تبويبُ «الصفقات» في صقر: ترشيحٌ ثمّ دخولٌ ثمّ خروج (المالك 2026-12-14: «بكلّ بساطة — والتعقيدُ في الخلفية»).

  ١ قاعدةُ الاتّجاه تسجّل بطاقاتِ الترشيح: ما دُخل (بمعرّف مركزه) وما فاق حدَّ الصفقة (بكلفته) — والحدُّ معها
  ٢ والواجهةُ: «الصفقات» أوّلُ التبويبات وافتراضُها للأمريكيّ، تقرأ مراكزَ القاعدة وصفقاتِها المغلقةَ وبطاقاتِها

    python3 scripts/audit/journey_d1026.py
"""
import asyncio
import os
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d1026_")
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
PRICE = {"SPY": 700.0, "QQQ": 600.0, "XLF": 50.0}


async def fake_chain(sym, t=None):
    S = PRICE.get(sym, 400.0)
    if t is None:
        return {"price": S, "expirations": [{"date": (NOW + timedelta(days=44)).date().isoformat(), "t": 44, "dte": 44}]}
    ask = round(S * 0.03, 2)
    return {"price": S, "calls": [{"contract": f"{sym}C", "strike": S, "ask": ask, "bid": round(ask * 0.95, 2)}], "puts": []}
OC.chain = fake_chain


async def up():
    return "up"
U.regime_now = up
st = T.fresh(5000, True, "us")
st["settings"] = {**(st.get("settings") or {}), "per_trade": 200}
asyncio.run(T._trend_hunt(st, NOW))
m = st["trend_meta"]
pk = {k["symbol"]: k for k in m.get("picks") or []}
xlf, spy = pk.get("XLF", {}), pk.get("SPY", {})
pos = {p["symbol"]: p for p in st["positions"]}
check(xlf.get("state") == "bought" and xlf.get("id") == pos.get("XLF", {}).get("id") and xlf.get("qty") == 1
      and spy.get("state") == "over" and spy.get("ask") == 21.0 and spy.get("strike") == 700.0 and m.get("per_trade") == 200 and "SPY" not in pos,
      "١ بطاقاتُ الترشيح: ‏XLF دُخل بمعرّف مركزه، و‏SPY فوق حدّ 200$ (العقدُ 2,100$) — والحدُّ معها", str(m.get("picks"))[:300])

desk = (ROOT / "frontend/src/components/saqr/SaqrDesk.tsx").read_text(encoding="utf-8")
jr = (ROOT / "frontend/src/components/saqr/SaqrJourney.tsx").read_text(encoding="utf-8") if (ROOT / "frontend/src/components/saqr/SaqrJourney.tsx").exists() else ""
check('["trade", "الصفقات", Target]' in desk   # ‏D1038: بين «المحفظة» و«الإعدادات»
       and '|| "trade"; } catch { return "trade"; }' in desk and "<SaqrJourney s={s} owner={owner} />" in desk
      and 's.positions.filter(p => pathOf(p) !== "other")' in jr and 's.closed.filter(c => pathOf(c) !== "other")' in jr and 'k.state === "over"' in jr and '"الترشيح"' in jr and '"الدخول"' in jr and '"الخروج"' in jr,
      "٢ «الصفقات» أوّلُ التبويبات وافتراضُها، بمراحلها الثلاث من مراكز القاعدة وصفقاتها المغلقة وبطاقاتها")
print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)

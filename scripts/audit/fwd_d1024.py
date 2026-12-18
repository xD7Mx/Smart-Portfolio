#!/usr/bin/env python3
"""حارسُ D1024 — الاختبارُ الأماميّ برأس المال الافتراضيّ: الصفقاتُ غيرُ الاعتيادية باتّجاه السوق، بدفتر صقر نفسِه.

المالك 2026-12-14: «ابدأ الاختبارَ الأماميّ برأس المال الافتراضي» — بعد قياس الماضي: لا قاعدةَ رابحةٌ عامّة، والبيعُ رابحٌ في سوقٍ هابط.

  ١ اتّجاهُ السوق من ‏SPY: صاعدٌ فوق متوسّطَيه (20 فوق 50)، هابطٌ تحتهما، وإلا متذبذب — ولا حكمَ قبل خمسين شمعة
  ٢ التنبيهُ مع السوق أو عكسَه (قسمان في لوحة النتائج)
  ٣ الصيد: في سوقٍ هابطٍ بيعٌ وحده من تنبيهات اليوم الحيّة، الأعلى مالاً أوّلاً، ‏200$ للصفقة — ولا فارقَ واسع ولا لحاقَ ولا تكرار،
     وستٌّ في اليوم على الأكثر؛ وفي المتذبذب لا شيء
  ٤ الخروجُ بالقاعدة: جنيٌ +100٪ · وقفٌ −50٪ · يومُ الانتهاء قبل الإغلاق · وما انتهى بلا طلبٍ يُحسم بصفر — ولا خوارزميةَ ولا أطروحة
  ٥ الإعداد: «الاختبار الأماميّ» يوقف الصيدَ المعتاد، والدورةُ تختاره بدلَه

    python3 scripts/audit/fwd_d1024.py
"""
import asyncio
import os
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d1024_")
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

# ١ اتّجاهُ السوق
t0 = datetime(2026, 1, 1, 15, tzinfo=timezone.utc)
up = [{"time": int((t0 + timedelta(days=i)).timestamp()), "close": 100 + i} for i in range(80)]
down = [{"time": int((t0 + timedelta(days=i)).timestamp()), "close": 200 - i} for i in range(80)]
short = up[:40]
ru, rd, rs = U.regime_series(up), U.regime_series(down), U.regime_series(short)
check(ru[max(ru)] == "up" and rd[max(rd)] == "down" and rs == {} and min(ru) == U._bdate(up[50]),
      "١ اتّجاهُ السوق من ‏SPY: صاعدٌ فوق متوسّطَيه وهابطٌ تحتهما، ولا حكمَ قبل خمسين شمعة", f"{ru[max(ru)]} · {rd[max(rd)]} · {len(rs)}")

# ٢ مع السوق أو عكسَه
reg = {"2026-12-10": "down", "2026-12-11": "up", "2026-12-12": "mixed"}
w = [U.with_regime({"date": d, "type": t}, reg) for d, t in (("2026-12-10", "put"), ("2026-12-10", "call"), ("2026-12-11", "call"), ("2026-12-12", "put"))]
st_ = U.stats([{"date": "2026-12-10", "type": "put", "symbol": "A", "entry": 1, "path": []}, {"date": "2026-12-10", "type": "call", "symbol": "B", "entry": 1, "path": []}], reg)
check(w == ["with", "against", "with", None] and st_["with"]["n"] == 1 and st_["against"]["n"] == 1,
      "٢ التنبيهُ مع اتّجاه السوق (بيعٌ في هابط · شراءٌ في صاعد) أو عكسَه — قسمان في لوحة النتائج، والمتذبذبُ بلا حكم", str(w))

# ٣ الصيد
# ‏D1076: منتصفُ جلسة اليوم (15:00 بتوقيت غرينتش) — التاريخُ واحدٌ بتوقيتي غرينتش ونيويورك؛ وكان «الآن» الحقيقيّ بين منتصف الليل والخامسة
# بتوقيت غرينتش يومَ غدٍ هنا وأمسِ هناك، فيُحسب أجلُ «يومٍ» يومين ويُرفض عقدُ الامتحان (قِيس في اللجنة 253 عند 00:21)
NOW = datetime.now(timezone.utc).replace(hour=15, minute=0, second=0, microsecond=0)
TODAY = NOW.date().isoformat()


def AL(sym, typ, prem, entry=1.0, date=TODAY, days=1):                 # ‏D1054: أجلُ يومٍ — الأطولُ لا يدخله المسار
    return {"contract": f"{sym}{typ[0].upper()}", "symbol": sym, "type": typ, "strike": 100, "expiry": (NOW + timedelta(days=days)).date().isoformat(),
            "t": 1, "date": date, "at": NOW.isoformat(), "vol": 5000, "oi": 100, "prem": prem, "entry": entry, "src": "live", "status": "مستمرة", "dte": days}
alerts = [AL("P1", "put", 900_000), AL("P2", "put", 800_000), AL("WIDE", "put", 700_000), AL("RAN", "put", 600_000), AL("C1", "call", 990_000),
          AL("OLD", "put", 999_999, date="2020-01-01"), AL("LONG", "put", 950_000, days=3)] + [AL(f"Q{i}", "put", 500_000 - i) for i in range(8)]
d = U.load(); d["alerts"] = alerts; U.save(d)
QUOTES = {"P1P": (1.0, 0.95), "P2P": (0.5, 0.48), "WIDEP": (1.0, 0.5), "RANP": (1.5, 1.45)}


async def fake_chain(sym, t=None):
    c = f"{sym}P"
    ask, bid = QUOTES.get(c, (0.4, 0.38))
    return {"price": 100, "calls": [], "puts": [{"contract": c, "ask": ask, "bid": bid}]}
import app.services.options_chain as OC  # noqa: E402
OC.chain = fake_chain


async def reg_down():
    return "down"
U.regime_now = reg_down


async def _no_gap():                                                   # ‏D1084: فجوةُ SPY ثابتةٌ في الحارس لا من السوق الحيّ
    return None
T.spy_gap = _no_gap


async def _no_rally(now=None):                                        # ‏D1093: حركةُ اليومين ثابتةٌ في الحارس
    return None
T.spy_rally2 = _no_rally


async def _no_pivot(now=None):                                        # ‏D1094: المحورُ ثابتٌ في الحارس
    return None, None
T.spy_pivot = _no_pivot
st = T.fresh(12000, True, "us")                                     # ‏D1053: عقدٌ لكلّ 2,000$ — 12,000$ تتّسع لستّة
st["settings"] = {**(st.get("settings") or {}), "per_trade": 1500}   # ‏D1030: حدُّ قاعدة الاتّجاه لا يمسّ هذا المسار (‏200$ له وحده)
asyncio.run(T._fwd_hunt(st, NOW))
got = [p["contract"] for p in st["positions"]]
p1 = next((p for p in st["positions"] if p["contract"] == "P1P"), {})
p2_ = next((p for p in st["positions"] if p["contract"] == "P2P"), {})
spent = sum(p["cost"] for p in st["positions"])
check(got == ["P1P", "P2P"] and p1.get("qty") == 3 and p2_.get("qty") == 1 and spent <= 360 + 2 * 0.65 * 4
      and p1.get("fwd") and p1.get("auto") and p1.get("managed") and p1["stop"] == 0.0 and p1.get("take_x") == 4.0
      and st["fwd_meta"].get("day_budget") == 360.0 and st["fwd_meta"].get("day_left", 99) < 50,
      "٣ الصيد في سوقٍ هابط: بيعٌ وحده من تنبيهات اليوم، الأعلى مالاً أوّلاً، بلا وقف، ولا فارقَ واسع ولا لحاقَ ولا شراءَ ولا أمس — و‏D1089 حدُّ اليوم "
      "360$ (3٪ من 12,000$) لصفقات اليوم كلّها: ثلاثةٌ بـ1.00 ثمّ واحدٌ بـ0.50 ثمّ يقف (ولو كان حدُّ القاعدة 1,500$)",
      f"{got} · {[p['qty'] for p in st['positions']]} · {st['fwd_meta']}")
d = U.load(); d["alerts"] = [a_ for a_ in alerts if a_["symbol"] not in ("P1", "P2")]; U.save(d)
st5 = T.fresh(12000, True, "us")
asyncio.run(T._fwd_hunt(st5, NOW))
g5 = [p["contract"] for p in st5["positions"]]
check(st5["fwd_meta"]["skipped"].get("فارقٌ واسع") == 1 and st5["fwd_meta"]["skipped"].get("صعد بعد التنبيه — لا لحاق") == 1
      and "WIDEP" not in g5 and "RANP" not in g5 and "C1C" not in g5 and "OLDP" not in g5 and "LONGP" not in g5 and g5[:1] == ["Q0P"],
      "٣د لا فارقَ واسع ولا لحاقَ ولا شراءَ ولا أمسَ ولا أجلَ فوق يوم — والتالي مالاً يُشترى", f"{g5} · {st5['fwd_meta']['skipped']}")
d = U.load(); d["alerts"] = alerts; U.save(d)
again = asyncio.run(T._fwd_hunt(st, NOW))
async def reg_mixed():
    return "mixed"
U.regime_now = reg_mixed
st2 = T.fresh(5000, True, "us")
none_ = asyncio.run(T._fwd_hunt(st2, NOW))
check(again is None and len(st["positions"]) == 2 and none_ is None and not st2["positions"] and st2["fwd_meta"]["want"] is None,
      "٣ب لا تكرارَ ولا فوقَ حدّ اليوم في الدورة التالية، والسوقُ المتذبذبُ لا صفقةَ فيه", f"{len(st['positions'])} · {st2['fwd_meta']}")
U.regime_now = reg_down
d = U.load(); d["alerts"] = alerts; U.save(d)
st4 = T.fresh(5000, True, "us")
asyncio.run(T._fwd_hunt(st4, NOW))
check(len(st4["positions"]) == 1 and st4["positions"][0]["qty"] == 2 and st4["fwd_meta"].get("cap") == 2 and st4["fwd_meta"].get("day_budget") == 200.0,
      "٣ج ‏D1053 · ‏D1089 5,000$: صفقتان في اليوم على الأكثر، وحدُّ اليوم 200$ (3٪ منها دون 200$) يذهب كلُّه في عقدين بـ1.00 — فلا ثانية",
      f"{len(st4['positions'])} · {st4['fwd_meta'].get('cap')} · {st4['fwd_meta'].get('day_budget')}")

# ٤ الخروج
p = {"entry_px": 1.0, "expiry": (NOW + timedelta(days=2)).date().isoformat()}
from app.services.market_session import NY  # noqa: E402
ny_close = NOW.astimezone(NY).replace(hour=15, minute=50)
ny_noon = NOW.astimezone(NY).replace(hour=12, minute=0)
pe = {"entry_px": 1.0, "expiry": ny_noon.date().isoformat()}
check(T.fwd_exit(p, 2.05, NOW)[0] == "take" and T.fwd_exit(p, 0.49, NOW) is None and T.fwd_exit(p, 1.2, NOW) is None
      and T.fwd_exit(pe, 1.0, ny_noon) is None and T.fwd_exit(pe, 1.0, ny_close)[0] == "expiry"
      and T.fwd_exit({"entry_px": 1.0, "expiry": "2020-01-01"}, None, NOW)[0] == "expiry",
      "٤ الخروجُ بالقاعدة (‏D1030): جنيٌ عند الضعف بلا وقف، ويومُ الانتهاء قبل الإغلاق لا قبله، وما انتهى يُحسم")


async def q_expired(pp):
    return None, None, None, 0
T.quote_position = q_expired
st3 = T.fresh(5000, True, "us")
st3["positions"] = [{**st["positions"][0], "expiry": "2020-01-01"}]
cash0 = st3["cash"]
out = asyncio.run(T._review(st3, NOW, None))
check(len(out) == 1 and out[0]["reason"] == "expiry" and not st3["positions"] and st3["cash"] <= cash0,
      "٤ب ما انتهى بلا طلبٍ يُحسم بصفرٍ ولا يبقى معلّقاً — بلا خوارزميةٍ ولا أطروحة", str([(c["reason"], c["pl"]) for c in out]))

# ٥ الإعداد والدورة
st4 = T.fresh(5000, True, "us")
st4["settings"] = {**(st4.get("settings") or {}), "auto": True}
T.save(st4, "us") if "market" in T.save.__code__.co_varnames else T.save(st4)
asyncio.run(T.settings({"fwd": True}, "us"))
c4 = T.cfg(T.load("us"))
src = (ROOT / "backend/app/services/saqr_trader.py").read_text(encoding="utf-8")
check(c4.get("fwd") is True and c4.get("auto") is False and 'cfg(st).get("fwd"):' in src and "pos = (await _fwd_hunt(st, now)) or pos" in src
      and src.index("_fwd_hunt(st, now)") < src.index("pos = await _hunt(st, now)"),
      "٥ «الاختبارُ الأماميّ» يوقف الصيدَ المعتاد، والدورةُ تختاره بدلَه", str({k: c4.get(k) for k in ("fwd", "auto")}))

print("\nالنتيجة:", "عطب ✖" if fail else "نظيف ✔")
sys.exit(fail)

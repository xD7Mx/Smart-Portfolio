#!/usr/bin/env python3
"""حارسُ D1032 — مسارُ زخم الحجم (المالك 2026-12-15: «ابنِ مسارَ زخم الحجم»)، بما قِيس على 22 سنة لا غير.

  ١ الإشارة: حجمُ اليوم فوق 150٪ من متوسّط العشرين قبله، وإغلاقٌ فوق أمس، وقيمةٌ فوق 3 ملايين — وما نقص واحدةً لا إشارة
  ٢ الصيد: في آخر نصف ساعةٍ من الجلسة وحدها ومرّةً في اليوم، والسوقُ صاعدٌ أو الخوفُ دون 16؛ الأعلى نسبةَ حجمٍ أوّلاً، عقدُ شراءٍ
     خارجَ السعر نحو 6٪ بأجلٍ أقربُه إلى 14 يوماً، ‏250$ للمسار، وما فوقه أو فارقُه واسعٌ يُترك بسببه، وثلاثةٌ في اليوم، ولا تكرارَ لرمزٍ قبل أسبوعين
  ٣ الخروج: جنيٌ ‏+50٪ · وقفٌ ‏−50٪ · وإلا قبل الانتهاء بيومين — وما انتهى يُحسم
  ٤ الإعداد والدورة: يعمل بجانب القاعدة والتدفّق (لا يطفئ أحدُهما الآخر)، والدورةُ تصيده في الكتلة نفسِها
  ٥ الواجهة: سطرُ حالٍ وزرٌّ له في «الصفقات»، وبطاقاتُه باسمه

    python3 scripts/audit/vol_d1032.py
"""
import asyncio
import os
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d1032_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {detail}" if detail else ""))


from app.services import saqr_trader as T  # noqa: E402
import app.services.chart_scan as CS  # noqa: E402
import app.services.options_chain as OC  # noqa: E402


def mk(vol_last, up=True, px=100.0, base_vol=1_000_000):
    b = [{"date": f"2026-11-{i + 1:02d}", "open": px, "high": px, "low": px, "close": px, "volume": base_vol} for i in range(25)]
    b[-1] = {**b[-1], "close": px * (1.02 if up else 0.98), "volume": vol_last}
    return b


s1 = T.vol_signal(mk(1_600_000))
check(s1 and s1["ratio"] == 1.6 and T.vol_signal(mk(1_400_000)) is None and T.vol_signal(mk(2_000_000, up=False)) is None
      and T.vol_signal(mk(20_000, px=10.0, base_vol=10_000)) is None and T.vol_signal(mk(1_600_000)[:15]) is None,
      "١ الإشارة: ‏1.6× وصعودٌ ⇐ إشارة؛ و‏1.4× أو هبوطٌ أو قيمةٌ دون 3 ملايين أو شموعٌ قليلة ⇐ لا", str(s1))

# ٢ الصيد
NOW = datetime(2026, 12, 16, 20, 20, tzinfo=timezone.utc)         # ‏15:20 بتوقيت نيويورك (‏D1039: داخل النافذة قبل بوّابة آخر الجلسة)
DAILY = {"NVDA": mk(3_000_000, px=180.0), "AAPL": mk(2_000_000, px=250.0), "META": mk(1_700_000, px=600.0), "TSLA": mk(1_800_000, px=400.0),
         "AMD": mk(1_900_000, px=200.0), "WIDE": None}


async def fake_daily(sym, market, ses=None):
    return DAILY.get(sym) or mk(900_000)
CS.daily = fake_daily


async def fake_chain(sym, t=None):
    S = DAILY[sym][-1]["close"] if sym in DAILY and DAILY[sym] else 100.0
    exps = [{"date": (NOW + timedelta(days=d)).date().isoformat(), "t": d, "dte": d} for d in (3, 10, 15, 30)]
    if t is None:
        return {"price": S, "expirations": exps}
    rows = []
    for k in (S * 1.0, S * 1.06, S * 1.10):
        ask = {"NVDA": 1.20, "AAPL": 1.50, "META": 9.0, "TSLA": 2.0, "AMD": 1.0}.get(sym, 1.0) * (1.0 if abs(k - S * 1.06) < 1e-6 else 1.6)
        bid = ask * (0.6 if sym == "AMD" else 0.95)
        rows.append({"contract": f"{sym}{int(k)}C{t}", "strike": round(k, 2), "ask": round(ask, 2), "bid": round(bid, 2)})
    return {"price": S, "calls": rows, "puts": []}
OC.chain = fake_chain


async def ok_up():
    return True, "up", 22.0


async def not_ok():
    return False, "down", 24.0
T._market_ok = ok_up
st = T.fresh(5000, True, "us")
early = asyncio.run(T._vol_hunt(st, NOW - timedelta(hours=2)))
asyncio.run(T._vol_hunt(st, NOW))
got = {p["symbol"]: p for p in st["positions"]}
nv = got.get("NVDA", {})
sk = st["vol_meta"]["skipped"]
again = asyncio.run(T._vol_hunt(st, NOW + timedelta(minutes=5)))
check(early is None and not st["vol_meta"].get("signals") is None and list(got) == ["NVDA", "AAPL", "TSLA"] and nv.get("vol") and nv.get("strike") == round(180 * 1.02 * 1.06, 2)
      and nv.get("t") == 15 and nv.get("qty") == 2 and abs(nv.get("stop") - 0.6) < 1e-9 and nv.get("take_x") == 1.5
      and "فارقٌ واسع" in sk.get("AMD", "") and again is None and len(st["positions"]) == 3,
      "٢ آخرُ نصف ساعةٍ وحدها ومرّةً في اليوم: الأعلى نسبةَ حجمٍ أوّلاً، خارجَ السعر 6٪ بأجل 15 (الأقربُ إلى 14)، ‏250$ للمسار، والفارقُ الواسعُ يُترك — وثلاثةٌ في اليوم",
      f"{list(got)} · {nv.get('strike')} · {nv.get('t')} · {nv.get('qty')} · {sk}")
st2 = T.fresh(5000, True, "us")
T._market_ok = not_ok
asyncio.run(T._vol_hunt(st2, NOW))
st3 = T.fresh(5000, True, "us")
T._market_ok = ok_up
st3["closed"] = [{"symbol": "NVDA", "vol": True, "opened": (NOW - timedelta(days=5)).isoformat()}]
asyncio.run(T._vol_hunt(st3, NOW))
check(not st2["positions"] and "ليس صاعداً" in st2["vol_meta"].get("why", "") and "NVDA" not in {p["symbol"] for p in st3["positions"]}
      and "أسبوعين" in st3["vol_meta"]["skipped"].get("NVDA", "") and "META" in st3["vol_meta"]["skipped"],
      "٢ب السوقُ الهابطُ بخوفٍ مرتفعٍ لا دخولَ فيه، ولا تكرارَ لرمزٍ قبل أسبوعين، وما فوق حدّ المسار يُترك (‏META بـ900$)",
      f"{st2['vol_meta'].get('why')} · {st3['vol_meta']['skipped']}")

# ٢ج ‏D1039: النافذةُ تنتهي قبل بوّابة آخر الجلسة وتسع محاولتين بالصيد كلَّ عشرين دقيقة على الأقل
check(T.VOL_WINDOW[1] < 16 * 60 - T.CLOSE_WAIT and T.VOL_WINDOW[1] - T.VOL_WINDOW[0] >= 2 * T.SCAN_EVERY // 60 - 1
      and asyncio.run(T._vol_hunt(T.fresh(5000, True, "us"), datetime(2026, 12, 16, 20, 50, tzinfo=timezone.utc))) is None,
      "٢ج ‏D1039 نافذةُ زخم الحجم تنتهي قبل بوّابة آخر الجلسة (‏15:40) وتسع محاولتين — و‏15:50 خارجها", str(T.VOL_WINDOW))

# ٣ الخروج
p = {"entry_px": 1.0, "expiry": (NOW + timedelta(days=10)).date().isoformat()}
check(T.vol_exit(p, 1.5, NOW)[0] == "take" and T.vol_exit(p, 0.5, NOW)[0] == "stop" and T.vol_exit(p, 1.2, NOW) is None
      and T.vol_exit({**p, "expiry": (NOW + timedelta(days=2)).date().isoformat()}, 1.2, NOW)[0] == "time"
      and T.vol_exit({**p, "expiry": "2020-01-01"}, None, NOW)[0] == "expiry",
      "٣ الخروج: جنيٌ عند ‏+50٪، ووقفٌ عند ‏−50٪، وقبل الانتهاء بيومين، وما انتهى يُحسم")

# ٤ الإعداد والدورة
st4 = T.fresh(5000, True, "us")
st4["settings"] = {**(st4.get("settings") or {}), "auto": True}
T.save(st4, "us") if "market" in T.save.__code__.co_varnames else T.save(st4)
for k in ("trend", "fwd", "vol"):
    asyncio.run(T.settings({k: True}, "us"))
c4 = T.cfg(T.load("us"))
src = (ROOT / "backend/app/services/saqr_trader.py").read_text(encoding="utf-8")
blk = src[src.index("cfg(st).get(\"vol\")):"):src.index("pos = await _hunt(st, now)")] if "cfg(st).get(\"vol\")):" in src else ""
check(c4.get("trend") and c4.get("fwd") and c4.get("vol") and not c4.get("auto") and "pos = (await _vol_hunt(st, now)) or pos" in blk
      and 'if p.get("vol"):' in src and "path_rule(p, bid, now, vol_exit)" in src,   # ‏D1098: وأوامرُ المالك على المركز قبل قاعدته
      "٤ المساراتُ الثلاثةُ معاً والصيدُ المعتادُ موقوف، والدورةُ تصيد زخمَ الحجم في الكتلة نفسِها وتخرج بقاعدته", str({k: c4.get(k) for k in ("trend", "fwd", "vol", "auto")}))

jr = (ROOT / "frontend/src/components/saqr/SaqrJourney.tsx").read_text(encoding="utf-8")
pf = (ROOT / "frontend/src/components/saqr/SaqrPerf.tsx").read_text(encoding="utf-8")
check('k="vol" role="sj-vol"' in jr and "{PATH_NAMES[pathOf(p)]}" in jr and 'vol: "زخم الحجم"' in pf and 'p.vol ? "vol"' in pf and "marketApi.saqrSettings({ [k]: v }" in jr,
      "٥ «الصفقات»: سطرُ زخم الحجم وزرُّه، وبطاقاتُه باسمه")
# ٦ ‏D1057: عقدُ الزخم لا يتجاوز ربعَ المحفظة — دون 1,000$ لا دخول
_vsrc = (ROOT / "backend/app/services/saqr_trader.py").read_text(encoding="utf-8")
_vj = (ROOT / "frontend/src/components/saqr/SaqrJourney.tsx").read_text(encoding="utf-8")
check("if equity(st) * 0.25 < VOL_BUDGET:" in _vsrc and "عقدُ الزخم" in _vsrc and 'meta["small"] = VOL_BUDGET * 4' in _vsrc and "vm.small ?" in _vj,
      "٦ ‏D1057 زخمُ الحجم يبدأ من 1,000$ (عقدُه 250$ ربعُها) — المحفظةُ الأصغر لا تضع مالَها كلَّه في عقدٍ واحد")
print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)

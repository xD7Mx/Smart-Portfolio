#!/usr/bin/env python3
"""حارسُ D1077 — مسارُ الفجوة (المالك 2026-12-17: «أخبرتك سابقاً أن نعمل بذكاءٍ وبجهدٍ أقلّ — الماضي هو دليلُ وإثباتُ المستقبل»).
من صفقة المنافس الثاني (‏MGT · ‏SPX 6965 Call يوم 2026-12-16)، مقيسٌ بمعاييرنا (‏H024): يومٌ يفتح فيه الصندوقُ هابطاً 1٪ أو أكثر ⇐ عقدُ شراءٍ
لأجل اليوم فوق الافتتاح بـ1٪، والخروجُ ×4 وإلا البيعُ عند 15:45.

  ١ الفجوةُ من سعر افتتاح اليوم وإغلاق الأمس — والغائبُ لا فجوةَ له
  ٢ بين 9:35 و10:00 بتوقيت نيويورك: الأعمقُ فجوةً أوّلاً، أقربُ سعر تنفيذٍ فوق الافتتاح بـ1٪، أجلُ اليوم، ضمن ربع المحفظة — صفقةٌ واحدةٌ في اليوم
  ٣ لا دخولَ خارج النافذة، ولا دون فجوةٍ 1٪، ولا بفارقٍ واسعٍ، ولا فوق ربع المحفظة — ويُقال السبب
  ٤ الخروجُ بقاعدة التدفّق (×4 · 15:45)، وهدفُ اليوم لا يمسّه
  ٥ موقوفٌ ما لم يفعّله المالك (‏D1098)، وبطاقتُه في «المسارات» وسطرُه في «المحفظة»، وفرضيّتُه مرفوضةٌ بقرارها
"""
import asyncio
import json
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d1077_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
from app.services import saqr_trader as T          # noqa: E402
import app.services.options_chain as OC            # noqa: E402
import app.services.live_quote as LQ               # noqa: E402

fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}{' — ' + detail if detail else ''}")


# ١
check(abs(T.gap_of({"regularMarketOpen": 98.8, "regularMarketPreviousClose": 100.0}) + 0.012) < 1e-9
      and T.gap_of({"regularMarketOpen": None, "regularMarketPreviousClose": 100.0}) is None and T.gap_of({}) is None,
      "١ الفجوةُ من افتتاح اليوم وإغلاق الأمس، والغائبُ لا فجوةَ له")

DAY = "2026-12-17"
NOW = datetime(2026, 12, 17, 14, 40, tzinfo=timezone.utc)          # 9:40 بتوقيت نيويورك
Q = {"SPY": {"regularMarketOpen": 680.0, "regularMarketPreviousClose": 688.3}, "QQQ": {"regularMarketOpen": 630.0, "regularMarketPreviousClose": 632.0},
     "IWM": {"regularMarketOpen": 245.0, "regularMarketPreviousClose": 248.8}}
SPREAD = {"wide": False, "ask": 0.40}


async def quotes(syms):
    return {s: Q[s] for s in syms if s in Q}


async def chain(sym, t=None):
    if t is None:
        return {"expirations": [{"t": 111, "date": DAY, "dte": 0}, {"t": 222, "date": "2026-12-18", "dte": 1}]}
    o = Q[sym]["regularMarketOpen"]
    calls = [{"contract": f"{sym}C{k}", "strike": float(k), "ask": SPREAD["ask"], "bid": SPREAD["ask"] * (0.5 if SPREAD["wide"] else 0.9)}
             for k in range(int(o), int(o * 1.03) + 1)]
    return {"price": o, "calls": calls, "puts": []}


OC.chain = chain
LQ.yahoo_quotes = quotes
T._now = lambda: NOW          # ‏D1092: ساعةُ صقر ثابتةٌ على يوم الحارس — كان «فتحُ» المركز بالساعة الحقيقيّة، فسقط «مرّةً في اليوم» في اليوم التالي


def state():
    st = T.load("us")
    st.update(cash=250.0, capital=250.0, positions=[], closed=[], settings={"fwd": True})
    return st


# ٢
st = state()
p = asyncio.run(T._gap_hunt(st, NOW))
again = asyncio.run(T._gap_hunt(st, NOW.replace(minute=50)))
check(p is not None and p["symbol"] == "IWM" and p["type"] == "call" and p["strike"] == 248.0 and p["expiry"] == DAY and p["qty"] == 1
      and p.get("gap") and p.get("take_x") == 4.0 and again is None and len(st["positions"]) == 1,
      "٢ الأعمقُ فجوةً (IWM −1.5٪) ⇐ أقربُ سعرٍ فوق الافتتاح بـ1٪ (248) لأجل اليوم، عقدٌ واحدٌ ضمن الربع — ومرّةً في اليوم",
      f"{p and (p['symbol'], p['strike'], p['qty'])} · {st.get('gap_meta', {}).get('gaps')}")

# ٣
st = state()
r1 = asyncio.run(T._gap_hunt(st, datetime(2026, 12, 17, 15, 30, tzinfo=timezone.utc)))      # 10:30
w1 = (st.get("gap_meta") or {}).get("why", "")
Q["IWM"]["regularMarketOpen"], Q["SPY"]["regularMarketOpen"] = 247.0, 686.0
st = state()
r2 = asyncio.run(T._gap_hunt(st, NOW))
w2 = (st.get("gap_meta") or {}).get("why", "")
Q["IWM"]["regularMarketOpen"], Q["SPY"]["regularMarketOpen"] = 245.0, 680.0
SPREAD["wide"] = True
st = state()
r3 = asyncio.run(T._gap_hunt(st, NOW))
sk3 = (st.get("gap_meta") or {}).get("skipped", {})
SPREAD.update(wide=False, ask=0.90)
st = state()
r4 = asyncio.run(T._gap_hunt(st, NOW))
sk4 = (st.get("gap_meta") or {}).get("skipped", {})
SPREAD["ask"] = 0.40
check(r1 is None and "9:35" in w1 and r2 is None and "1٪" in w2 and r3 is None and set(sk3.values()) == {"فارقٌ واسع"}
      and r4 is None and set(sk4.values()) == {"فوق حدّ الصفقة"},
      "٣ لا دخولَ خارج النافذة ولا دون فجوة 1٪ ولا بفارقٍ واسع ولا فوق ربع المحفظة (250$ ⇐ 62.5$) — ويُقال السبب", f"{w2} · {sk3} · {sk4}")

# ٤
src = (ROOT / "backend/app/services/saqr_trader.py").read_text(encoding="utf-8")
st = state()
q = asyncio.run(T._gap_hunt(st, NOW))
r = T.fwd_exit(q, 1.61, NOW)
rx = T.fwd_exit(q, 0.10, datetime(2026, 12, 17, 20, 46, tzinfo=timezone.utc))
q["bid"] = 1.0
st["day"] = {**(st.get("day") or {}), "hit": None}
T.day_status = (lambda s, _o=T.day_status: {**_o(s), "pl": 500.0, "target": 100.0})
T.day_lock(st)
check(r and r[0] == "take" and rx and rx[0] == "expiry" and q["stop"] == 0.0 and 'if p.get("fwd") or p.get("gap"):' in src,
      "٤ الخروجُ بقاعدة التدفّق (×4 · 15:45) — وهدفُ اليوم لا يرفع وقفَه", f"{r} · {rx}")

# ٥
st = state()
on0 = T.cfg(st).get("gap")                                        # ‏D1098: موقوفٌ افتراضاً — لم تثبت أفضليّتُه على حركة الصناديق نفسِها منذ 2006
T.apply_settings(st, {"gap": True})
on1 = T.cfg(st).get("gap")
T.apply_settings(st, {"gap": False})
off = T.cfg(st).get("gap")
paths = (ROOT / "frontend/src/components/saqr/SaqrPaths.tsx").read_text(encoding="utf-8")
perf = (ROOT / "frontend/src/components/saqr/SaqrPerf.tsx").read_text(encoding="utf-8")
H = json.loads((ROOT / "docs/saqr_hypotheses.json").read_text(encoding="utf-8"))["hypotheses"]
h24 = next((h for h in H if h["id"] == "H024"), {})
check(on0 is False and on1 is True and off is False and '{ k: "gap", name: "مسار الفجوة"' in paths and '"fwd", "gap", "vol"' in perf and 'gap: "مسار الفجوة"' in perf
      and h24.get("status") == "rejected" and h24.get("path") == "gap" and {"D1077", "D1098"} <= set(h24.get("ref") or []) and h24.get("source") == "المنافس",
      "٥ موقوفٌ ما لم يفعّله المالك (‏D1098)، وبطاقتُه وسطرُه في الواجهة، وفرضيّتُه (‏H024) مرفوضةٌ بقرارها ومصدرُها المنافس")

print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)

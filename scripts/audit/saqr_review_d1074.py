#!/usr/bin/env python3
"""حارسُ D1074 — ما كشفته مراجعةُ الليل 2026-12-16 (المالك 2026-12-11: «قم بدور المشرف… يجب أن تكون محفظةُ صقر خضراء»):

  ١ «هدفُ اليوم» لا يرفع وقفَ مراكز المسارات ولا يقول إنها محميّة — كان السجلُّ يقول «الرابحاتُ محميّةٌ عند سعر دخولها (1)» عن عقد تدفّقٍ
    يخرج بقاعدته وحدها (لا يقرأ الوقف)، فهبط إلى −98٪ والسجلُّ يقول محميّ. ومراكزُ صقر خارج المسارات تُحمى كما كانت (‏D768)
  ٢ غابت سلسلةُ العقد قربَ انتهائه ⇒ سعرُ الصندوق من الاقتباس المباشر، فيُباع عقدُ اليوم عند 15:45 بقيمته الذاتيّة ولا يبقى مفتوحاً بعد الإغلاق
"""
import asyncio
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d1074_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
from app.services import saqr_trader as T          # noqa: E402

fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}{' — ' + detail if detail else ''}")


# ١
st = T.load("us")
st.update(cash=100.0, capital=250.0, positions=[], closed=[], settings={"fwd": True, "day_target": 100})
k = {"contract": "QQQ261216P00627000", "symbol": "QQQ", "type": "put", "strike": 627.0, "expiry": "2026-12-16", "ask": 0.55, "bid": 0.53, "price": 632.5, "stop": 0.0, "take_x": 4.0}
f = T.buy(st, k, 1, ["حارس"], src="fwd")
f.update(auto=True, fwd=True, managed=True, bid=1.66)
k2 = {**k, "contract": "XLF270115C00050000", "symbol": "XLF", "type": "call", "strike": 50.0, "expiry": "2027-01-15", "ask": 1.0, "bid": 0.98, "stop": 0.6}
o = T.buy(st, k2, 1, ["حارس"], src="saqr")
o.update(auto=True, bid=1.4)
st["day"] = {**(st.get("day") or {}), "date": "2026-12-16", "start_eq": 50.0, "hit": None}
T.day_status = (lambda s, _o=T.day_status: {**_o(s), "pl": 120.0, "target": 100.0})
n = T.day_lock(st)
msg = next((x["text"] for x in st.get("log") or [] if "هدفَ اليوم" in x["text"]), "")
check(f["stop"] == 0.0 and o["stop"] == 1.0 and n == 1 and "المسارات (1) تخرج بقاعدتها المقيسة" in msg and "الرابحاتُ محميّةٌ عند سعر دخولها" not in msg,
      "١ هدفُ اليوم لا يمسّ مراكزَ المسارات ولا يقول إنها محميّة — ومركزُ صقر خارجها يُحمى عند دخوله", msg)

# ٢
import app.services.options_chain as OC            # noqa: E402
import app.services.live_quote as LQ               # noqa: E402


async def no_chain(sym, t=None):
    return None


async def quotes(syms):
    return {s: {"regularMarketPrice": 641.2} for s in syms}


OC.chain = no_chain
LQ.yahoo_quotes = quotes
p = {"kind": "option", "contract": "QQQ261216P00627000", "symbol": "QQQ", "type": "put", "strike": 627.0, "expiry": "2026-12-16", "t": 1797379200}
bid, ask, S, dte = asyncio.run(T.quote_position(p))
now = datetime(2026, 12, 16, 20, 46, tzinfo=timezone.utc)            # 15:46 بتوقيت نيويورك
r = T.fwd_exit({**p, "entry_px": 0.55, "take_x": 4.0}, bid, now)
px = T.exit_px(p, bid, S, r, now)
check(S == 641.2 and bid is None and r and r[0] == "expiry" and px == 0.0,
      "٢ غابت السلسلةُ عند 15:45 ⇒ سعرُ الصندوق من الاقتباس المباشر، فيُباع العقدُ بقيمته الذاتيّة (0) ولا يبقى مفتوحاً", f"S={S} · {r} · px={px}")

# ٢ب ‏D1075: العقدُ المنتهي أمس لا يُسعَّر من سعر الصندوق اليوم — بلا طلبٍ يُحسم بالصفر
nxt = datetime(2026, 12, 17, 14, 35, tzinfo=timezone.utc)
async def quotes_low(syms):
    return {s: {"regularMarketPrice": 610.0} for s in syms}
LQ.yahoo_quotes = quotes_low
b2, a2, S2, d2 = asyncio.run(T.quote_position(p))
r2 = T.fwd_exit({**p, "entry_px": 0.55, "take_x": 4.0}, b2, nxt)
px2 = T.exit_px(p, b2, S2, r2, nxt)
check(S2 == 610.0 and r2 and r2[0] == "expiry" and px2 == 0.0,
      "٢ب ‏D1075 العقدُ المنتهي أمس بلا طلبٍ يُحسم بالصفر — لا بقيمةٍ ذاتيّةٍ من سعر اليوم (627 − 610)", f"px={px2}")

print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)

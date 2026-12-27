#!/usr/bin/env python3
"""حارسُ D1197 (الخادم) — سعرٌ واحدٌ للقائمة والرسم والمحفظة (المالك 2026-12-27: «أسعارُ القائمة الجانبية متأخّرةٌ عن الشارت… ليست موحّدة»).
كانت القائمةُ تقرأ الأمريكيَّ والعقدَ من مخبّأ ربع ساعة والرسمُ من المصدر كلَّ ثانيتين. بمصدرٍ مصطنعٍ يتحرّك سعرُه:
  ١ القائمةُ والرسمُ والمحفظةُ ولوحةُ الأسعار تقرأ الرقمَ نفسَه في اللحظة نفسِها — سهماً ومؤشّراً وعقداً.
  ٢ وبعد ثانيتين تتحرّك القائمةُ ولا تبقى على مخبّأ ربع الساعة  ٣ ومن سأل عن رمزٍ حدّث كلَّ ما تعرضه القوائمُ في النداء نفسِه — والعشرةُ معاً نداءٌ واحد.
  ٤ والمصدرُ ساكتٌ: آخرُ رقمٍ معروفٍ لا اختلاق.

    python3 scripts/audit/one_price_d1197.py
"""
import asyncio
import os
import pathlib
import sys
import tempfile

_SB = tempfile.mkdtemp(prefix="sp_d1197_")
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
os.environ["SP_STATE_DIR"] = _SB
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "backend"))
fail = 0


def check(ok, label, det=""):
    global fail
    fail |= not ok
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {det}" if det else ""))


from app.services import cache, live_quote as LQ  # noqa: E402
from app.services.market_data import market_service as M  # noqa: E402

ASKED, N, DEAD = [], {"v": 0}, {"on": False}
OPT = "SPY270115C00690000"


async def quotes(symbols):
    if DEAD["on"]:
        return {}
    ASKED.append(list(symbols))
    N["v"] += 1
    await asyncio.sleep(0.01)
    return {s: {"symbol": s, "regularMarketPrice": 100.0 + N["v"], "regularMarketPreviousClose": 100.0, "regularMarketChange": float(N["v"]),
                "regularMarketChangePercent": float(N["v"]), "marketState": "REGULAR", "regularMarketTime": 1} for s in symbols}


async def no_tv(*a, **k):
    return {}


async def no_one(sym):
    return None

LQ.yahoo_quotes, LQ.tv_scan, M.primary.get_price = quotes, no_tv, no_one
SYMS = ["AAPL", "NVDA", "^IXIC", OPT, "BTC-USD"]


async def shot():
    lst = await M.get_prices(SYMS)
    one = {s: (await LQ.live(s))["price"] for s in SYMS}
    brd = (await LQ.board(SYMS))["q"]
    return {s: {lst[s]["price"], one[s], brd[s][0]} for s in SYMS}


async def main():
    cache.clear()
    a = await shot()
    check(all(len(v) == 1 for v in a.values()) and len(ASKED) == 1, "١ القائمةُ والرسمُ واللوحةُ رقمٌ واحدٌ من نداءٍ واحد", f"{a[OPT]} · نداءات {len(ASKED)}")
    await asyncio.sleep(4.2)
    b = await shot()
    check(all(max(b[s]) > max(a[s]) and len(b[s]) == 1 for s in SYMS), "٢ وبعد ثوانٍ يتحرّك الجميعُ معاً — لا مخبّأَ ربع ساعةٍ للقائمة", f"{a[OPT]} ثمّ {b[OPT]}")
    ASKED.clear()
    await asyncio.sleep(1.7)
    await LQ.live("AAPL"), cache.delete("live:TSLA") if hasattr(cache, "delete") else None
    await LQ.live("TSLA")
    check(any("TSLA" in x and OPT in x and "NVDA" in x for x in ASKED), "٣ ومن حدّث رمزاً حدّث معه كلَّ ما تعرضه القوائم", str(len(ASKED)))
    ASKED.clear()
    await asyncio.sleep(1.7)
    await asyncio.gather(*(LQ.board(SYMS) for _ in range(5)), *(M.get_prices(SYMS) for _ in range(5)))
    check(len(ASKED) == 1, "٣ وعشرُ شاشاتٍ معاً نداءٌ واحدٌ للمصدر", str(len(ASKED)))
    last = (await LQ.board(["AAPL"]))["q"]["AAPL"][0]
    DEAD["on"] = True
    await asyncio.sleep(1.7)
    q = await M.get_prices(["AAPL", "ZZZZ"])
    check(q["AAPL"]["price"] == last and "ZZZZ" not in q, "٤ والمصدرُ ساكتٌ: آخرُ رقمٍ معروف، وما لا سعرَ له لا يُختلق", str(q["AAPL"]["price"]))


asyncio.run(main())
print("\nالنتيجة:", "نظيف ✔" if not fail else "عطب ✖")
sys.exit(fail)

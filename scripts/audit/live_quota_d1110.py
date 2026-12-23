#!/usr/bin/env python3
"""‏D1110 — شاشةُ صقر المفتوحة لا تُسقط قرارَه: كان قلبُه يسأل عن ثلاثة رموزٍ كلَّ ثانيتين بثلاثة نداءات، فتنفد حصّةُ الأسعار الحيّة
(15,000 في اليوم) قبل قرار 23:50 بتوقيت الرياض. والوسيطُ لا يُعدّ متّصلاً حتى تُحمَّل أوامرُه."""
import ast
import asyncio
import os
import re
import sys
import tempfile
from pathlib import Path

T = tempfile.mkdtemp(prefix="sp_d1110q_")
os.environ["LASTGOOD_PATH"] = T + "/lg.json"
os.environ["SP_STATE_DIR"] = T
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
import httpx                                          # noqa: E402

from app.services import live_quote as LQ             # noqa: E402
from app.services import usage_tracker as U           # noqa: E402
from app.services.market_data import market_service as M   # noqa: E402

BAD = []


def say(ok, text):
    print(("PASS " if ok else "FAIL ") + text)
    if not ok:
        BAD.append(text)


CALLS, LEFT = [], {"ok": True}


async def main():
    U.can_call = lambda name: LEFT["ok"]
    U.record = lambda name, *a, **k: CALLS.append(name)
    asked = []

    class R:
        status_code = 200

        def __init__(self, syms):
            self.syms = syms

        def raise_for_status(self):
            pass

        def json(self):
            return {"quoteResponse": {"result": [{"symbol": s, "regularMarketPrice": 100.0 + i, "regularMarketTime": 1} for i, s in enumerate(self.syms)]}}

    class C:
        def __init__(self, *a, **k):
            self.cookies = {}

        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        async def get(self, url, params=None, **k):
            syms = str((params or {}).get("symbols") or re.sub(r".*symbols=([^&]*).*", r"\1", str(url))).replace("%5E", "^").split(",")
            asked.append(syms)
            await asyncio.sleep(0)
            return R(syms)
    httpx.AsyncClient = C

    async def crumb(*a, **k):
        return ("c", {})
    M.primary._crumb = crumb                          # رمزُ ياهو ليس نداءَ سعر — لا يُعدّ هنا
    first = await LQ.yahoo_quotes(["QQQ"])
    say(first.get("QQQ", {}).get("regularMarketPrice") == 100.0 and CALLS == ["yahoo_live"], "٠ القراءةُ المصطنعة تعمل، ونداءٌ واحدٌ يُعدّ من الحصّة")
    CALLS.clear(); asked.clear()
    a = await asyncio.gather(*(LQ._row(s) for s in LQ.HEART))
    say(all(a) and len(asked) == 1 and len(CALLS) == 1 and set(asked[0]) == set(LQ.HEART), f"١ رموزُ القلب الثلاثةُ معاً من نداءٍ واحد — {len(asked)}")
    CALLS.clear(); asked.clear()
    await LQ._row("AAPL")
    say(asked == [["AAPL"]], "٢ وسهمٌ من غيرها يُسأل عنه وحده كما كان")
    LEFT["ok"] = False; asked.clear()
    none, must = await LQ.yahoo_quotes(["QQQ"]), await LQ.must_quotes(["QQQ", "SPY"])
    say(none == {} and set(must) == {"QQQ", "SPY"}, "٣ والحصّةُ نافدة: الشاشةُ تتوقّف وقرارُ صقر يصل سعرُه")
    say(await LQ.yahoo_quotes(["QQQ"]) == {}, "٤ ولا يبقى الاستثناءُ بعد قراءة القرار")
    svc = ROOT / "backend/app/services"
    for f, need in (("saqr_rebound.py", 3), ("saqr_range.py", 2), ("broker_drill.py", 1)):
        t = (svc / f).read_text(encoding="utf-8")
        plain = [ln for ln in t.splitlines() if re.search(r"import .*\byahoo_quotes\b", ln) and "must_quotes as yahoo_quotes" not in ln]
        say(t.count("must_quotes as yahoo_quotes") >= need and not plain, f"٥ {f}: كلُّ قراءةِ قرارٍ أو تسجيلٍ لا تمنعها الحصّة")
    src = (ROOT / "docker/ibgw/bridge.py").read_text(encoding="utf-8")
    fn = next(n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.FunctionDef) and n.name == "connected")

    class IBX:
        def isConnected(self):
            return True
    held = {"at": None}                                                 # ‏D1122: والربطُ المفكوكُ غيرُ متّصل
    ns = {"acct_ok": lambda a: bool(a), "freed_at": lambda: held["at"]}
    exec(compile(ast.Module([fn], []), "bridge", "exec"), ns)           # noqa: S102
    B = type("B", (), {"ib": IBX(), "accts": ["DU1"], "loading": True})
    mid = ns["connected"](B); B.loading = False
    co = src[src.index("async def connect_once"):src.index("async def keep")]
    seq = [co.find(x) for x in ("self.loading = True", "connectAsync(", "finally:", "self.loading = False", "managedAccounts()")]
    ok = ns["connected"](B)
    held["at"] = "2026-12-23T00:00:00+00:00"
    off = ns["connected"](B)
    say(mid is False and ok is True and off is False and -1 not in seq and seq == sorted(seq), "٦ الوسيطُ موصولُ المقبس ولمّا تُحمَّل أوامرُه: غيرُ متّصل، فلا يخرج أمرٌ مرّتين")
    print("النتيجة:", "نظيف ✔" if not BAD else f"{len(BAD)} ملاحظة")
    sys.exit(1 if BAD else 0)


asyncio.run(main())

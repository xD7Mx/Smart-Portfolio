#!/usr/bin/env python3
"""حارسُ D1211 — العقدُ المنتهي رابحاً لا يظهر خسارةً في حساب الوسيط.

المالك 2026-12-29: «الاثنين كانت هناك خسارة ثم اختفت وجا ربح لم يبيع الان انا انظر وجدت الخسارة هل هي مقصودة». وكان الوسيطُ يُخرج عقدَ المؤشّر المنتهيَ
بتنفيذٍ سعرُه صفرٌ ويدفع حقَّه نقداً خارج «ربح اليوم» و«المحقّق»: عقدٌ كلفتُه 72.27$ دُفع فيه 100$ عُرض ‎−72.27$‎. وهنا بما قاله الوسيطُ ليلتَها:

  ١ الوسيط: يقول كم قُيّد على كلّ عقدٍ انتهى — رقمٌ، أو لا شيءَ قُيّد، ولا يُقال قبل أن يصل الجواب؛ ولا يُسأل عنه مرّتين، ولا تسقط به اللقطة
  ٢ ربحُ اليوم والمحقّقُ بما دفعه العقد، وصفُّه وحدَه بما دفعه ونتيجتِه، والعقدان معاً بحدّهما، ولا «بيع 0$» بين التنفيذات
  ٣ من خسر يبقى خاسراً، والمدفوعُ بعضُه بقدره، وما لم يُقيّده الوسيطُ لا يُضاف إلى رقميه
  ٤ ما لم يُعرف إغلاقُه أو قيدُه بعدُ ⇐ «غير متوفّر» — لا خسارةٌ لم تقع ولا رقمٌ مقدَّر
  ٥ ولا تُحسب الدفعةُ مرّتين إن أدخلها الوسيط، ولا يُمسّ بيعٌ حقيقيٌّ ولا عقدُ سهم
  ٦ والجوابُ يصل قبل أن ينقطع التطبيق وإن تأخّر الإغلاق، ويُقرأ الإغلاقُ مرّةً واحدة

    python3 scripts/audit/ended_d1211.py
"""
import asyncio
import datetime as dt
import importlib.util
import os
import re
import sys
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace as NS

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d1211_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
from app.core.config import settings                # noqa: E402
from app.services import broker_ibkr as BK          # noqa: E402
from app.services import saqr_range as RG           # noqa: E402

fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}{' — ' + str(detail)[:300] if detail != '' else ''}")


# ══ ١ الوسيط ══
spec = importlib.util.spec_from_file_location("bridge", ROOT / "docker/ibgw/bridge.py")
BR = importlib.util.module_from_spec(spec)
spec.loader.exec_module(BR)
NAN, UNSET = float("nan"), 1.7976931348623157e308
AT = dt.datetime(2026, 12, 29, 2, 13, 29, tzinfo=dt.timezone.utc)


def con(sym, k, right, cid):
    return NS(symbol=sym, secType="OPT", right=right, strike=float(k), lastTradeDateOrContractMonth="20261228", multiplier="100", conId=cid, localSymbol="", currency="USD")


def ex(c, side, px, ref, i, fee=None):
    return NS(contract=c, execution=NS(permId=i, shares=1.0, price=px, side=side, orderRef=ref, execId=f"e{i}", time=AT), commissionReport=NS(commission=fee, execId=f"e{i}" if fee else ""))


WON, PAIR, SLOW = con("XSPBW", 737, "C", 5), con("XSP", 741, "P", 6), con("XSP", 740, "P", 7)


class IB:
    def __init__(self, broken=False):
        self.conn, self.asked, self.one, self.broken = False, [], {}, broken

    def isConnected(self):
        return self.conn

    async def connectAsync(self, *a, **k):
        self.conn = True

    def managedAccounts(self):
        return ["DU1234567"]

    def disconnect(self):
        self.conn = False

    async def accountSummaryAsync(self, acct):
        return []

    def portfolio(self, acct=""):
        return []

    def openTrades(self):
        return []

    def fills(self):
        return []

    async def reqPositionsAsync(self):
        return []

    async def reqCompletedOrdersAsync(self, apiOnly):
        return []

    def reqPnL(self, acct):
        return NS(dailyPnL=-77.49, unrealizedPnL=-8.24, realizedPnL=-72.2672)

    async def reqExecutionsAsync(self):
        return [ex(WON, "BOT", 0.72, "saqr:test:a:in", 1, 0.2672), ex(WON, "SLD", 0.0, "", 2), ex(PAIR, "BOT", 0.0, "", 3), ex(SLOW, "SLD", 0.0, "", 4)]

    def reqPnLSingle(self, acct, model, cid):
        if self.broken:
            raise AssertionError
        self.asked.append(cid)
        self.one[cid] = NS(realizedPnL={5: -72.2672, 6: UNSET}.get(cid, NAN), value=0.0 if cid != 7 else NAN)
        return self.one[cid]


async def bridge():
    ib = IB()
    ln = BR.Link(ib)
    await ln.connect_once()
    t0 = time.monotonic()
    a = (await ln.snapshot())["fills"]
    took = time.monotonic() - t0
    if 7 in ib.one:
        ib.one[7].realizedPnL, ib.one[7].value = UNSET, 0.0
    b, n = (await ln.snapshot())["fills"], list(ib.asked)
    await ln.connect_once()
    await ln.snapshot()
    bad = BR.Link(IB(broken=True))
    await bad.connect_once()
    return a, took, b, n, list(ib.asked), (await bad.snapshot())["fills"]


A, TOOK, B, N1, N2, BAD = asyncio.run(bridge())
say = lambda rows: [x.get("rpnl", "لم يُقل") for x in rows]   # noqa: E731
check(say(A) == ["لم يُقل", -72.2672, None, "لم يُقل"], "١ يقول كم قُيّد على العقد المنتهي: رقمٌ، ولا شيءَ قُيّد، ولا يُقال ما لم يصل — ولا يُقال على شراء", say(A))
check(say(B) == ["لم يُقل", -72.2672, None, None] and sorted(N1) == [5, 6, 7] and TOOK < 4, "١ب وما تأخّر يصل مع اللقطة التالية، ولا يُسأل عن عقدٍ مرّتين", f"{say(B)} · {N1} · {TOOK:.1f} ث")
check(len(N2) == 6 and len(BAD) == 4 and say(BAD) == ["لم يُقل"] * 4, "١ج ويُسأل من جديدٍ بعد انقطاع، وتعذّرُه لا يُسقط اللقطةَ التي تُقيَّد منها الأوامر", f"{N2} · {len(BAD)}")


# ══ ٢–٦ خادمُ التطبيق ══
def f(sym, k, right, side, q=1.0, px=0.0, ref=None, exp="20261228", sec="OPT", **x):
    return {"sym": sym, "sec": sec, "right": right, "strike": float(k), "expiry": exp, "mult": 100.0, "local": None, "side": side, "qty": q, "px": px, "ref": ref, "fee": None, "t": AT.isoformat(), **x}


# تنفيذاتُ ليلة 28/12 كما ردّها الوسيط: شراءُ العقد ثمّ خروجُه، وأرجلُ ثلاثة أزواجٍ لم يُقيَّد عليها شيء
BUY = f("XSPBW", 737, "C", "BOT", px=0.72, ref="saqr:test:next-20261228-today:in", fee=0.2672)
SALE = {**f("TQQQ", 0, None, "SLD", px=53.77, ref="saqr:test:drill-2026-12-28-TQQQ:out", sec="STK"), "strike": None, "expiry": None, "mult": None}
OUT = f("XSPBW", 737, "C", "SLD", rpnl=-72.2672)
LEGS = [f("XSP", k, "P", s, rpnl=None) for k, s in ((739, "BOT"), (738, "SLD"), (740, "SLD"), (737, "BOT"), (736, "SLD"), (741, "BOT"))]
STRIP = [f("XSP", 741, "P", "BOT", rpnl=None), f("XSP", 735, "P", "SLD", rpnl=None)]
bare = lambda x: {k: v for k, v in x.items() if k != "rpnl"}   # noqa: E731
asked = []


class Client:
    snap, slow = {}, 0.0

    def __init__(self, *a, **k):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False

    async def get(self, url, headers=None):
        d = {"connected": True, "paper": True, "account": "DU•••67"} if url.endswith("/health") else Client.snap
        return NS(status_code=200, json=lambda: d)


async def look(fills, close, daily=-77.49, real=-72.2672, hang=0.0, keep=False):
    """الشاشةُ كما تصل المالك — من ردّ الوسيط إلى ‎/market/saqr/broker‎."""
    async def official(day, end, now):
        asked.append(day)
        await asyncio.sleep(hang)
        return close if day == "2026-12-28" else None
    RG.close_of = official
    settings.IBKR_BRIDGE_TOKEN = "t0k"
    BK.httpx = NS(AsyncClient=Client)
    if not keep:
        try:
            from app.services import broker_ended as E
            E._CLOSE.clear()
        except ImportError:
            pass
    Client.snap = {"paper": True, "account": "DU•••67", "summary": {}, "fills": fills, "positions": [], "orders": [], "history": [], "pnl": {"daily": daily, "unreal": -8.24, "real": real}}
    s = (await BK.view())["snapshot"]
    return s, s["pnl"]["daily"], s["pnl"]["real"], {(r["strike"], r["w"]): (r["pay"], r["of"], r["pl"]) for r in s.get("ended") or []}


run = lambda *a, **k: asyncio.run(look(*a, **k))   # noqa: E731
S, day, real, E = run([BUY, SALE, OUT, *LEGS], 7418.97)
check((day, real) == (22.51, 27.73) and S["pnl"]["unreal"] == -8.24, "٢ ليلةُ 28/12: المحقّقُ ‎+27.73$‎ لا ‎−72.27$‎، وربحُ اليوم بالمئة التي دُفعت", f"{day} · {real}")
check(E == {(737.0, 0): (100.0, 100.0, 27.73), (737.0, 1.0): (100.0, 100.0, None), (739.0, 1.0): (100.0, 100.0, None), (741.0, 1.0): (100.0, 100.0, None)},
      "٢ب العقدُ بما دفعه ونتيجتِه، والأزواجُ الثلاثةُ كلٌّ بحدّه لا ستّةُ أرجل", E)
check([x["sym"] for x in S["fills"]] == ["XSPBW", "TQQQ"] and all(x["px"] for x in S["fills"]), "٢ج ولا «بيع 0$» بين التنفيذات، والشراءُ والبيعُ الحقيقيّان في مكانهما", [(x["sym"], x["side"], x["px"]) for x in S["fills"]])

S, day, real, E = run([BUY, OUT, *LEGS], 7365.0)
check((day, real) == (-77.49, -72.27) and E.get((737.0, 0)) == (0.0, 100.0, -72.27) and E.get((737.0, 1.0)) == (50.0, 100.0, None) and E.get((739.0, 1.0)) == (0.0, 100.0, None),
      "٣ أُغلق دون الحدّ: الخاسرُ خاسرٌ بكلفته، والزوجُ الذي أُغلق بين حدّيه بقدره", f"{day} · {real} · {E}")
got = [run(STRIP, x, 40.0, 0.0) for x in (7410.0, 7395.0, 7350.0)]
check([(g[1], g[2], g[3]) for g in got] == [(40.0, 0.0, {(741.0, 6.0): (p, 600.0, None)}) for p in (600.0, 450.0, 0.0)],
      "٣ب أوامرُ ليلةٍ تقاطعت فأخرجها الوسيطُ زوجاً واحداً، وما لم يُقيَّد لا يُضاف إلى الرقمين", [g[3] for g in got])

S, day, real, E = run([BUY, OUT, *LEGS], None)
check(day is None and real is None and E.get((737.0, 0)) == (None, 100.0, None) and S["pnl"]["unreal"] == -8.24, "٤ لم يُعرف الإغلاق ⇐ «غير متوفّر» لا خسارة", f"{day} · {real} · {E.get((737.0, 0))}")
a, b = run([BUY, bare(OUT)], 7418.97), run([BUY, bare(OUT)], 7300.0)
check(a[1:3] == (None, None) and b[1:3] == (-77.49, -72.27), "٤ب ولم يصل قيدُ الرابح بعد ⇐ «غير متوفّر»، ومن لم يدفع لا ينتظر شيئاً", f"{a[1:3]} · {b[1:3]}")

S, day, real, E = run([BUY, {**OUT, "rpnl": 27.7328}], 7418.97, 22.51, 27.7328)
check((day, real) == (22.51, 27.73) and E.get((737.0, 0)) == (100.0, 100.0, 27.73), "٥ أدخل الوسيطُ الدفعةَ بنفسه ⇐ لا تُحسب مرّتين", f"{day} · {real} · {E}")
SPY = f("SPY", 735, "P", "SLD", rpnl=-51.0)
asked.clear()
S, day, real, E = run([SPY, BUY, SALE], 7300.0)
check((day, real) == (-77.49, -72.2672) and not E and len(S["fills"]) == 3 and not asked, "٥ب عقدُ سهمٍ أو صندوقٍ انتهى، وبيعٌ حقيقيّ: كما قالها الوسيط", f"{day} · {real} · {len(S['fills'])}")

asked.clear()
run([BUY, OUT], 7418.97)
run([BUY, OUT], 7418.97, keep=True)
one = list(asked)
t0 = time.monotonic()
S, day, real, E = run([BUY, OUT], 7418.97, hang=60.0)
took = time.monotonic() - t0
APP = int(re.search(r"\n\s+timeout: (\d+),", (ROOT / "frontend/src/services/api.ts").read_text(encoding="utf-8")).group(1)) / 1000
check(one == ["2026-12-28"] and took < 8 and day is None and getattr(BK, "ANSWER", 99) + 2 <= APP, "٦ يُقرأ الإغلاقُ مرّةً، وإن تأخّر وصل الجوابُ في وقته بلا رقمٍ خاطئ", f"{one} · {took:.1f} ث · {day}")

print("— نجح حارسُ D1211" if not fail else "✖ فشل حارسُ D1211")
sys.exit(fail)

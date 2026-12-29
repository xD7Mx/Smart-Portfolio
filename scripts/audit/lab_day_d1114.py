#!/usr/bin/env python3
"""حارسُ D1114 — محفظةُ التجارب تبدأ بأمر المالك قبل ربط الأساسيّ بالمسارين اللذين ثبتا، والراصدُ فيها باتّجاه اليوم نفسِه متى فعّله هو (المالك 2026-12-22: «اليوم كان
فيه هبوطٌ قويّ وتوقّعت مسارَ التدفّق يعمل… وين التنبيهات وين الراصد» و«بإمكانك عملُ التجارب على محفظة صقر العادية»).

  ١ البدء: دفترٌ جديدٌ بمبلغه، يعمل فيه الارتدادُ والنطاق (‏D1115 من 200$) والتنبيهاتُ موقوفةٌ لأنّها خسرت (‏H078)، ودفترُ الحساب كما هو بايتاً ببايت · ٢ «اتّجاه اليوم» لا يُفتح على حساب الوسيط
  ٣ الجهة: هبوطٌ 0.3٪ ⇐ بيع · صعودٌ مثلُه ⇐ شراء · وما بينهما أو غيابُ سعرٍ ⇐ لا دخولَ بسببه
  ٤ الصيد: أعلى تنبيهات اليوم قيمةً بأجل يومٍ أو أقلّ في الجهة وحدّ اليوم، ولا أمرَ إلى IBKR — والحسابُ لا يشتري في اليوم نفسِه
  ٥ مهمّةُ البدء والنقطة: أوّلُ بدءٍ بمبلغٍ مسمّى وحده، وللمالك وحده

    python3 scripts/audit/lab_day_d1114.py
"""
import asyncio
import contextlib
import io
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace as NS

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT / "scripts/ops"))
_SB = tempfile.mkdtemp(prefix="sp_d1114_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {detail}" if detail else ""))


from app.services import broker_ibkr as BR  # noqa: E402
from app.services import broker_mirror as BM  # noqa: E402
from app.services import live_quote as LQ  # noqa: E402
from app.services import options_chain as OC  # noqa: E402
from app.services import saqr_trader as T  # noqa: E402
from app.services import uoa as U  # noqa: E402

go = asyncio.run
sent = []


async def spy_call(*a, **k):
    sent.append((a, k))
    return {}
for name in ("_req", "_call", "order", "send", "place"):
    if hasattr(BR, name):
        setattr(BR, name, spy_call)

# ١ البدء
us = T.fresh(1000.0, True, "us")
us["settings"] = {"dip": True, "rng": True, "fwd": False, "broker": True}
T.save(us)
raw0 = Path(T._path("us")).read_bytes()
go(T.set_capital(200.0, "lab"))
L = T.load("lab")
c = T.cfg(L)
check(T.has_lab() and L["cash"] == L["capital"] == 200.0 and T.view("lab")["acct"] == "sim" and all(c.get(k) for k in ("day", "dip", "rng")) and not c.get("fwd") and not c.get("auto") and T.path_caps(L)["rng"]["full"] < 200
      and Path(T._path("us")).read_bytes() == raw0 and T.view("us")["has_lab"] is True and T.view("us")["acct"] == "paper",
      "١ محفظةُ التجارب تبدأ بـ200$ بالارتداد والنطاق، والتنبيهاتُ موقوفةٌ حتى يفعّلها المالك، ودفترُ الحساب كما هو", str({k: c.get(k) for k in ("fwd", "day", "dip", "rng", "auto")}))
go(T.settings({"fwd": True, "dip": False}, "lab"))
go(T.set_capital(300.0, "lab"))
c2 = T.cfg(T.load("lab"))
check(c2.get("fwd") is True and c2.get("dip") is False and c2.get("day") is True and T.load("lab")["capital"] == 300.0, "١ب وبدؤها من جديدٍ يُبقي أوامرَ المالك كما هي")
go(T.set_capital(200.0, "lab"))
go(T.settings({"fwd": True, "dip": True}, "lab"))

# ٢ لا يُفتح على حساب الوسيط
try:
    go(T.settings({"day": True}, "us"))
    why = ""
except ValueError as e:
    why = str(e)
check("محفظة التجارب وحدها" in why and not T.cfg(T.load("us")).get("day"), "٢ «اتّجاه اليوم» في محفظة التجارب وحدها، ويُرفض على حساب الوسيط", why)

# ٣ الجهة
Q = {}


async def quotes(_syms):
    return {s: {"regularMarketPrice": p, "regularMarketPreviousClose": 100.0} for s, p in Q.items() if p is not None}


async def flat(*_a, **_k):
    return "flat"
LQ.yahoo_quotes, U.regime_now = quotes, flat


def side(spy, qqq):
    Q.update(SPY=spy, QQQ=qqq)
    return go(T.day_dir())
got = [side(99.57, 98.54), side(100.2, 100.5), side(99.8, 99.75), side(100.1, 99.9), side(99.0, None)]
check([g[0] for g in got] == ["put", "call", None, None, None] and abs(got[0][1] + 0.00945) < 1e-9 and got[4][1] is None,
      "٣ يومُ −0.43٪ و−1.46٪ ⇐ بيع · ‎+0.2٪ و+0.5٪ ⇐ شراء · ودون 0.3٪ أو بسعرٍ غائب ⇐ لا جهة", str(got))

# ٤ الصيد
NOW = datetime(2026, 12, 22, 16, 0, tzinfo=timezone.utc)
T._now = lambda: NOW                              # الساعةُ ساعةُ الحال المفحوصة: كان الحارسُ يسقط متى مضى يومُها
D = "2026-12-22"


def al(sym, typ, prem, ask, exp=D, **k):
    return {"contract": f"{sym}{typ[0]}{prem}", "symbol": sym, "type": typ, "strike": 100.0, "expiry": exp, "t": 1, "date": D, "prem": prem, "entry": ask,
            "vol": 9000, "oi": 900, "dte": 0, "at": "2026-12-22T15:40:00+00:00", "src": "live", "_ask": ask, **k}
AL = [al("^SPX", "put", 9e6, .4), al("MSFT", "put", 8e6, .4, "2026-12-31"), al("QQQ", "put", 7e6, 1.9), al("NVDA", "put", 6e6, .45), al("AMD", "put", 5e6, .3),
      al("SPY", "call", 8e6, .42), al("TSLA", "put", 7.5e6, .4, src="hist")]


READ = []


async def chain(sym, _t=None):
    READ.append(sym)
    row = lambda a: {"contract": a["contract"], "ask": a["_ask"], "bid": round(a["_ask"] * .92, 2)}   # noqa: E731
    return {"price": 100.0, "calls": [row(a) for a in AL if a["symbol"] == sym and a["type"] == "call"], "puts": [row(a) for a in AL if a["symbol"] == sym and a["type"] == "put"]}
OC.chain = chain
U.load = lambda: {"alerts": AL}


def hunt(book, spy, qqq):
    Q.update(SPY=spy, QQQ=qqq)
    s = T.load(book)
    if book == "us":
        s["settings"]["fwd"] = True
    p = go(T._fwd_hunt(s, NOW))
    return s, p
s1, p1 = hunt("lab", 99.57, 98.54)
s2, p2 = hunt("lab", 100.6, 100.9)
s3, p3 = hunt("lab", 100.1, 100.0)
s4, p4 = hunt("us", 99.57, 98.54)
again = go(T._fwd_hunt(s1, NOW))
check("QQQ" not in READ and "NVDA" in READ and s1["fwd_meta"]["skipped"] == {} and s2["fwd_meta"]["bought"] == 1, "٤هـ وعقدٌ سعرُه المرصودُ 1.90 وحدُّ اليوم 50$ لا تُقرأ سلسلتُه", str(READ))
check(p1 and p1["symbol"] == "NVDA" and p1["type"] == "put" and p1["qty"] == 1 and p1["take_x"] == T.fwd_tp("put") and p1["fwd"] and p1["src"] == "fwd" and abs(s1["fwd_meta"]["move"] + 0.945) < .006
      and abs(s1["cash"] - (200 - 45 - T.FEE)) < .011 and p2 and p2["symbol"] == "SPY" and p2["type"] == "call",
      "٤ يومٌ هابط ⇐ أعلى عقود البيع قيمةً في حدّ 50$ (لا مؤشّرَ ولا أجلَ طويلاً ولا تنبيهاً غيرَ حيّ)، وصاعدٌ ⇐ عقدُ الشراء", str([p1 and p1["contract"], p2 and p2["contract"], s1["cash"]]))
check(not p3 and "دون 0.3%" in s3["fwd_meta"]["why"] and not p4 and "متذبذب" in s4["fwd_meta"]["why"] and not again and s1["fwd_meta"]["today"] == 1,
      "٤ب ويومٌ هادئٌ بلا دخولٍ بسببه، وصفقةٌ واحدةٌ في اليوم عند 200$ — والحسابُ على قاعدته لا يشتري في اليوم نفسِه", s3["fwd_meta"]["why"])
check(not p1.get("bk") and not BM.enabled(s1) and not sent and "باتجاه اليوم" in p1["why"][0], "٤ج ولا أمرَ منها إلى IBKR، وسببُ الدخول مكتوبٌ على المركز", p1["why"][0])

# ٤د لوحةُ «تنبيهات الراصد»: آخرُ يومٍ حيٍّ وحده، بجهتيه، والأعلى قيمةً أوّلاً
AL2 = [{**x, "peak_pct": pk, "cur": cur} for x, pk, cur in ((al("QQQ", "put", 7e6, 2.0), 142.0, 1.0), (al("MSFT", "put", 8e6, .5), 157.0, .75), (al("SPY", "call", 5e6, .4), 40.0, None),
                                                            (al("AMD", "put", 9e6, .3, src="hist"), 500.0, .3), ({**al("NVDA", "put", 9e9, 1.0), "date": "2026-12-21"}, 900.0, 9.0))]
U.load = lambda: {"at": "2026-12-22T19:00:00", "alerts": AL2}
B, E = U.today(1), None
U.load = lambda: {}
E = U.today()
check(B["date"] == D and B["put"]["n"] == 2 and B["put"]["x2"] == 2 and [r["symbol"] for r in B["put"]["rows"]] == ["MSFT"] and B["put"]["rows"][0]["now_pct"] == 50.0 and B["call"]["rows"][0]["now_pct"] is None
      and "ticks" not in B["put"]["rows"][0] and E["date"] is None and E["at"] is None and E["side"] is None and all(E[k]["n"] == E[k]["x2"] == E[k]["prem"] == 0 and E[k]["rows"] == [] for k in ("put", "call")), "٤د لوحةُ التنبيهات: آخرُ يومٍ حيٍّ بجهتيه والأعلى قيمةً أوّلاً، وبلا تنبيهاتٍ لا رقم", str(B["put"]["rows"])[:200])

# ٥ مهمّةُ البدء والنقطة
import httpx  # noqa: E402
import saqr_restart as RS  # noqa: E402


class Client:
    posts = []

    def __init__(self, *_a, **_k):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_a):
        return False

    async def get(self, _p, params=None, headers=None):
        def bad():
            raise RuntimeError("404")
        return NS(status_code=404, raise_for_status=bad, json=lambda: {"detail": "لا توجد"})

    async def post(self, _p, json=None, headers=None):
        if json:
            Client.posts.append(json)
        return NS(status_code=200, raise_for_status=lambda: None, json=lambda: {"data": {"capital": 200.0, "cash": 200.0, "equity": 200.0, "acct": "sim", "has_lab": True, "positions": [], "closed": [],
                                                                                          "settings": T.LAB_START, "runs": [], "on": True}})
real, httpx.AsyncClient = httpx.AsyncClient, Client
buf, no = io.StringIO(), ""
with contextlib.redirect_stdout(buf):
    rc = go(RS.main("lab", 200.0))
    try:
        go(RS.main("lab", None))
    except SystemExit as e:
        no = str(e)
httpx.AsyncClient = real
mk = (ROOT / "backend/app/api/v1/endpoints/market.py").read_text(encoding="utf-8")
check(rc == 0 and Client.posts == [{"amount": 200.0, "confirm": True, "market": "lab", "force": True}] and "lab:200" in no and "صارت محفظةَ التجارب" not in buf.getvalue()
      and '@router.post("/saqr/capital", dependencies=[Depends(require_owner)])' in mk, "٥ أوّلُ بدءٍ بمبلغٍ مسمّى وحده، من نقطة المالك وحدها", no)

print("\nالنتيجة:", "عطب ✖" if fail else "نظيف ✔")
sys.exit(fail)

#!/usr/bin/env python3
"""حارسُ D1064 — ربطُ صقر بحساب المالك التجريبيّ في IBKR (المالك 2026-12-16: «اريد ان يكون صقر هو مرآة للحساب داخل التطبيق…
اعتمد الالية وابدا البناء»). المرحلةُ الأولى: البوّابةُ والوسيطُ وفحصُ القراءة — ولا أمرَ يخرج.

  ١ ‏docker-compose: خدمةُ ibgw لا تقوم إلا بالربط (‏profile ibkr)، ولا منفذَ لها على المضيف، وتجريبيّةٌ للقراءة فقط،
    وبياناتُ الدخول ملفٌّ مربوطٌ للقراءة لا متغيّراتُ بيئة، ولها سقفُ ذاكرة
  ٢ بياناتُ الدخول خارج GitHub: ‏.ibkr/ مستثنًى ولا ملفَّ متتبَّعاً فيه، ولا يدخل النسخَ الاحتياطيّ
  ٣ الصورة: مثبّتُ IBKR الرسميّ، وIBC بإصدارٍ وبصمةٍ مثبّتَين، ومكتباتُ الوسيط بإصداراتٍ مثبّتة؛ والتشغيلُ يرفض غيرَ التجريبيّ،
    ويقرأ بياناتِ الدخول بلا تنفيذ، ولا يمرّرها في سطر أمر، والقراءةُ فقط هي الأصل
  ٤ الوسيط: لا يقبل إلا حساباً يبدأ بـDU (وغيرُه يُقطع ولا يُعرض)، ويُقنّع رقمَ الحساب، ويرفض بلا رمز أو برمزٍ خاطئ،
    ولا يعرف إلا GET، ولا رقمَ مقدَّراً (‏nan وأكبرُ عددٍ ⇒ None) — ولا مسارَ لأمرٍ في شيفرته؛ و‏D1067 ربحُ اليوم وسجلُّ الأوامر
  ٥ عميلُ خادم التطبيق: بلا رمز «غير مربوط» ولا طلبَ يخرج؛ وما لا يقول إنه تجريبيٌّ يُرفض مرّةً ثانية
  ٦ المسار ‎/market/saqr/broker‎ للمالك وحده — والعضو لا يصل إليه
  ٧ مهمّةُ الربط: السرّان لا يصلان إلا ‎ibkr_setup‎، ولا يُطبعان، والملفُّ 600، وكلُّ سطرٍ من سجلّ IBC يمرّ بالمقنِّع
  ١٠ ‏D1070: أوامرُ الحساب التجريبيّ موقوفةٌ بلا IBKR_READONLY=no، وبسقوفها، وبلا تكرار، وبلا بيعٍ على المكشوف، والإلغاءُ لصقر وحده
  ٩ ‏D1066: آخرُ قراءةٍ صحيحةٍ تُعرض موسومةً بوقتها عند الانقطاع، ولا شيءَ بلا ربط
  ٩ب ‏D1129: ولقطةٌ أبطأُ من صبر التطبيق ⇐ آخرُ قراءةٍ بوقتها، والجوابُ يصل قبل أن ينقطع التطبيق فلا تبقى الشاشةُ فارغة
  ٨ ‏D1065: المقنِّعُ يحجب معرّفَ الحساب واسمَ المستخدم بأيّ حالةٍ للحروف، ولا يطبع سطورَ النوافذ (المستودعُ عامّ)
  ١٢ ‏D1083: بوّابةٌ متّصلةٌ لا تجيب ⇐ يُعاد الاتّصال، وبعد ربع ساعةٍ تُعاد الحاويةُ لدخولٍ جديد (لا في نافذة الإعادة الليليّة ولا نهاية الأسبوع)
"""
import asyncio
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace as NS

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d1064_")   # مخزنُ حالةٍ مؤقّتٌ قبل استيراد المحرّك (‏audit_sandbox)
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}{' — ' + detail if detail else ''}")


def rd(p):
    return (ROOT / p).read_text(encoding="utf-8")


# ١ docker-compose
dc = rd("docker-compose.yml")
m = re.search(r"\n  ibgw:\n(.*?)(?=\n  [a-z_]+:\n|\nvolumes:)", dc, re.S)
svc = m.group(1) if m else ""
check(bool(svc) and re.search(r'profiles:\s*\["ibkr"\]', svc) is not None, "١ خدمةُ ibgw لا تقوم إلا بالربط (profile ibkr)",
      "موجودة" if svc else "غائبة")
check("ports:" not in svc and "expose:" not in svc, "١ب لا منفذَ للبوّابة على المضيف — الوسيطُ على شبكة دوكر الداخليّة وحدها")
# ‏D1070: ‏IBKR_READONLY=no للتجريبيّ وحده ومعه سقوفُ الوسيط كلُّها — و‏D1101: الوضعُ تجريبيٌّ ما لم تكتب مهمّةُ الربط غيرَه، والأساسيُّ بلا أوامر (‏live_d1101)
check(re.search(r"-\s*IBKR_MODE=\$\{IBKR_MODE:-paper\}\s*$", svc, re.M) is not None and re.search(r"-\s*IBKR_LIVE_ORDERS=\$\{IBKR_LIVE_ORDERS:-no\}\s*$", svc, re.M) is not None
      and re.search(r"-\s*IBKR_READONLY=(yes|no)\s*$", svc, re.M) is not None
      and (re.search(r"-\s*IBKR_READONLY=yes\s*$", svc, re.M) is not None
           or all(re.search(rf"-\s*{k}=\d+\s*$", svc, re.M) for k in ("IBKR_MAX_QTY", "IBKR_MAX_NOTIONAL", "IBKR_MAX_ORDERS_DAY"))),
      "١ج تجريبيّةٌ في الأصل — والأوامرُ (‏IBKR_READONLY=no) لا تُفتح إلا بسقوف الوسيط الثلاثة (‏D1070)")
check("./.ibkr:/run/ibkr:ro" in svc and "env_file" not in svc and not re.search(r"IBKR_(PAPER_)?(USER|PASS)", svc),
      "١د بياناتُ الدخول ملفٌّ مربوطٌ للقراءة — لا متغيّراتُ بيئة ولا .env كاملاً")
check(re.search(r"mem_limit:\s*\d+m", svc) is not None, "١ه للبوّابة سقفُ ذاكرة")

# ٢ خارج GitHub والنسخ
ign = subprocess.run(["git", "check-ignore", "-q", ".ibkr/creds"], cwd=ROOT).returncode == 0
tracked = subprocess.run(["git", "ls-files", ".ibkr"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
check(ign and not tracked, "٢ ‏.ibkr/ مستثنًى من GitHub ولا ملفَّ متتبَّعاً فيه", tracked or "")
bk = rd("scripts/ops/backup.sh")
parts = re.search(r"for p in ([^;]+); do", bk)
check(parts is not None and ".ibkr" not in parts.group(1), "٢ب بياناتُ الدخول لا تدخل النسخَ الاحتياطيّ",
      parts.group(1) if parts else "")

# ٣ الصورة والتشغيل
df, st, rq = rd("docker/ibgw/Dockerfile"), rd("docker/ibgw/start.sh"), rd("docker/ibgw/requirements.txt")
check("https://download2.interactivebrokers.com/installers/ibgateway/" in df, "٣ البوّابةُ من مثبّت IBKR الرسميّ")
check(re.search(r"ARG IBC_VERSION=\d+\.\d+\.\d+", df) is not None and re.search(r'echo "[0-9a-f]{64}  /tmp/ibc.zip" \| sha256sum -c -', df) is not None,
      "٣ب IBC بإصدارٍ وبصمةٍ مثبّتَين")
reqs = [ln.strip() for ln in rq.splitlines() if ln.strip() and not ln.strip().startswith("#")]
check(bool(reqs) and all(re.fullmatch(r"[A-Za-z0-9_.-]+==[0-9][0-9A-Za-z.]*", r) for r in reqs) and any(r.startswith("ib_async==") for r in reqs),
      "٣ج مكتباتُ الوسيط بإصداراتٍ مثبّتة", " · ".join(reqs))
check('MODE="${IBKR_MODE:-paper}"' in st and re.search(r"^\s*\*\) echo .*exit 64 ;;$", st, re.M) is not None, "٣د التشغيلُ تجريبيٌّ في الأصل ويرفض وضعاً مجهولاً (والأساسيُّ في ‏live_d1101)")
check(re.search(r"^\s*(source|\.|eval)\s", st, re.M) is None and "done < /run/ibkr/creds" in st,
      "٣ه بياناتُ الدخول تُقرأ سطراً سطراً بلا تنفيذ")
check("--pw" not in st and "--user" not in st and "unset USER_ID PASS" in st, "٣و لا تُمرَّر في سطر أمر، وتُمحى قبل الوسيط")
check('RO="${IBKR_READONLY:-yes}"' in st and "ReadOnlyApi=${RO}" in st and "TradingMode=${MODE}" in st
      and "AcceptIncomingConnectionAction=reject" in st and "CommandServerPort=0" in st,
      "٣ز القراءةُ فقط هي الأصل، ولا اتّصالَ واردٌ إلا من داخل الحاوية، ولا خادمَ أوامر")

# ٤ الوسيط
spec = importlib.util.spec_from_file_location("sp_bridge", ROOT / "docker/ibgw/bridge.py")
BR = importlib.util.module_from_spec(spec)
spec.loader.exec_module(BR)
src = rd("docker/ibgw/bridge.py")
check(BR.paper_ok(["DU1234567"]) and not BR.paper_ok(["U1234567"]) and not BR.paper_ok([]) and not BR.paper_ok(["DU1", "U2"]),
      "٤ لا يُقبل إلا حسابٌ يبدأ بـDU")


class FakeIB:
    def __init__(self, accts):
        self.accts, self.conn, self.disc, self.kw = accts, False, 0, {}

    def isConnected(self):
        return self.conn

    async def connectAsync(self, *a, **k):
        self.kw, self.conn = k, True

    def managedAccounts(self):
        return self.accts

    def disconnect(self):
        self.conn, self.disc = False, self.disc + 1

    async def accountSummaryAsync(self, acct):
        av = lambda a, t, v: NS(account=a, tag=t, value=v, currency="USD")
        return [av(acct, "NetLiquidation", "1015725.5"), av(acct, "TotalCashValue", "nan"),
                av(acct, "BuyingPower", "1.7976931348623157e+308"), av("OTHER", "AvailableFunds", "5")]

    def portfolio(self, acct):
        c = NS(symbol="SPY", secType="OPT", right="P", strike=600.0, lastTradeDateOrContractMonth="20261216",
               multiplier="100", conId=1, localSymbol="SPY 261216P00600000", currency="USD")
        return [NS(contract=c, position=2.0, averageCost=150.0, marketPrice=float("nan"), marketValue=300.0,
                   unrealizedPNL=1.7976931348623157e308, realizedPNL=0.0)]

    def openTrades(self):
        return []

    async def reqOpenOrdersAsync(self):                           # ‏D1112: يُسأل عنها قبل كلّ أمرٍ جديد
        return self.openTrades()

    async def reqPositionsAsync(self):                            # ‏D1181: تُقابَل بها قائمةُ المراكز في كلّ لقطة
        return [NS(account=self.accts[0], contract=p.contract, position=p.position) for p in self.portfolio(self.accts[0])]

    async def reqExecutionsAsync(self):
        return []

    def fills(self):                                              # ‏D1140: المحفوظُ عند المكتبة
        return []

    def reqPnL(self, acct):   # ‏D1067
        return NS(dailyPnL=12.5, unrealizedPnL=float("nan"), realizedPnL=0.0)

    async def reqCompletedOrdersAsync(self, apiOnly):   # ‏D1067
        c = NS(symbol="QQQ", secType="OPT", right="P", strike=610.0, lastTradeDateOrContractMonth="20261215",
               multiplier="100", conId=2, localSymbol="QQQ 261215P00610000", currency="USD")
        mk = lambda st, f, avg, h: NS(contract=c, order=NS(action="BUY", totalQuantity=2.0, orderType="LMT", lmtPrice=0.5, orderRef="saqr:x"),
                                      orderStatus=NS(status=st, filled=f, avgFillPrice=avg),
                                      log=[NS(time=__import__("datetime").datetime(2026, 12, 15, h, 0, tzinfo=__import__("datetime").timezone.utc))])
        return [mk("Cancelled", 0.0, 0.0, 14), mk("Filled", 2.0, 0.49, 16)]


async def scenario():
    BR.token = lambda: "t0k"
    bad = BR.Link(FakeIB(["U7654321"]))
    await bad.connect_once()
    good = BR.Link(FakeIB(["DU1234567"]))
    await good.connect_once()
    snap = await good.snapshot()
    r = {"bad": (bad.connected(), bad.ib.disc, await bad.snapshot(), bad.refused),
         "kw": good.ib.kw, "snap": snap, "health": good.health(),
         "ping": await BR.route(bad, "GET", "/ping", {}),
         "notok": await BR.route(good, "GET", "/health", {}),
         "wrong": await BR.route(good, "GET", "/health", {"x-bridge-token": "nope"}),
         "ok": await BR.route(good, "GET", "/health", {"x-bridge-token": "t0k"}),
         "post": await BR.route(good, "POST", "/snapshot", {"x-bridge-token": "t0k"}),
         "down": await BR.route(bad, "GET", "/snapshot", {"x-bridge-token": "t0k"})}
    BR.token = lambda: ""
    r["unset"] = await BR.route(good, "GET", "/health", {"x-bridge-token": ""})
    return r


R = asyncio.run(scenario())
check(R["bad"][0] is False and R["bad"][1] == 1 and R["bad"][2] is None and R["bad"][3] is True,
      "٤ب حسابٌ غيرُ تجريبيّ يُقطع اتّصالُه ولا يُعرض منه شيء", str(R["bad"][:2]))
check(R["kw"].get("readonly") is True, "٤ج اتّصالُ الوسيط readonly")
S = R["snap"] or {}
blob = json.dumps(S, ensure_ascii=False, allow_nan=False)
check(S.get("account") == "DU•••67" and "1234567" not in blob and R["health"].get("account") == "DU•••67",
      "٤د رقمُ الحساب مقنَّعٌ في اللقطة والحال", str(S.get("account")))
summ = S.get("summary") or {}
pos = (S.get("positions") or [{}])[0]
check(summ.get("NetLiquidation") == 1015725.5 and summ.get("TotalCashValue") is None and summ.get("BuyingPower") is None
      and summ.get("AvailableFunds") is None and pos.get("px") is None and pos.get("upnl") is None and pos.get("qty") == 2.0,
      "٤ه لا رقمَ مقدَّراً: nan وأكبرُ عددٍ وقيمةُ حسابٍ آخر ⇒ غير متوفّر", json.dumps(summ, ensure_ascii=False))
PN, HI = S.get("pnl") or {}, S.get("history") or []
check(PN == {"daily": 12.5, "unreal": None, "real": 0.0} and [h["status"] for h in HI] == ["Filled", "Cancelled"]
      and HI[0]["avg"] == 0.49 and HI[1]["avg"] is None and HI[0]["t"].startswith("2026-12-15T16"),
      "٤ط ‏D1067 ربحُ اليوم كما تحسبه IBKR (والغائبُ None)، وسجلُّ الأوامر أحدثُه أوّلاً بمتوسّط تنفيذه — والملغى بلا سعرٍ مقدَّر",
      json.dumps({"pnl": PN, "h": [(h["status"], h["avg"]) for h in HI]}, ensure_ascii=False))
class DoneIB(FakeIB):                                            # ‏D1087: شكلُ الأمر المكتمل كما يرسله IBKR فعلاً
    async def reqCompletedOrdersAsync(self, apiOnly):
        c = NS(symbol="SPY", secType="OPT", right="P", strike=707.0, lastTradeDateOrContractMonth="20261217",
               multiplier="100", conId=3, localSymbol="SPY 261217P00707000", currency="USD")
        return [NS(contract=c, order=NS(action="BUY", totalQuantity=0.0, filledQuantity=2.0, permId=77, orderType="LMT", lmtPrice=0.99, orderRef="saqr:main:x:in"),
                   orderStatus=NS(status="Filled", filled=0.0, avgFillPrice=0.0), log=[]),
                NS(contract=c, order=NS(action="SELL", totalQuantity=1.0, filledQuantity=1.7976931348623157e308, permId=78, orderType="LMT", lmtPrice=1.2,
                                        orderRef="saqr:test:y:tp"), orderStatus=NS(status="Cancelled", filled=0.0, avgFillPrice=0.0), log=[])]

    async def reqExecutionsAsync(self):
        import datetime as _d
        c = NS(symbol="SPY", secType="OPT", right="P", strike=707.0, lastTradeDateOrContractMonth="20261217", multiplier="100", conId=3,
               localSymbol="SPY 261217P00707000", currency="USD")
        mk = lambda sh, px, m: NS(contract=c, execution=NS(permId=77, shares=sh, price=px, side="BOT", orderRef="saqr:main:x:in", execId=f"e{m}",
                                                            time=_d.datetime(2026, 12, 17, 15, 10, m, tzinfo=_d.timezone.utc)), commissionReport=None)
        return [mk(1.0, 0.98, 1), mk(1.0, 0.98, 2)]


async def done_scn():
    ln = BR.Link(DoneIB(["DU1234567"])); await ln.connect_once()
    return (await ln.snapshot())["history"]


DH = asyncio.run(done_scn())
dh = {h["side"]: (h["status"], h["qty"], h["filled"], h["avg"], (h["t"] or "")[:16]) for h in DH}
check(dh.get("BUY") == ("Filled", 2.0, 2.0, 0.98, "2026-12-17T15:10") and dh.get("SELL") == ("Cancelled", 1.0, 0.0, None, ""),
      "٤ي ‏D1087 الأمرُ المكتملُ كما يرسله IBKR (بلا حالٍ ولا سجلّ): المنفّذُ 2 بمتوسّط 0.98 ووقتِ تنفيذه من تنفيذات اليوم — والملغى 0 من 1 بلا سعرٍ ولا وقتٍ مقدَّرين",
      json.dumps(dh, ensure_ascii=False))
check(R["ping"][0] == 200 and R["notok"][0] == 401 and R["wrong"][0] == 401 and R["ok"][0] == 200 and R["unset"][0] == 401,
      "٤و كلُّ طلبٍ غيرِ ‎/ping‎ برمز — وبلا رمزٍ في الوسيط يُغلق كلُّ شيء",
      f"{R['ping'][0]}·{R['notok'][0]}·{R['wrong'][0]}·{R['ok'][0]}·{R['unset'][0]}")
check(R["post"][0] == 405 and R["down"][0] == 503, "٤ز الوسيطُ لا يعرف إلا GET، والانقطاعُ يُقال لا يُخفى",
      f"{R['post'][0]}·{R['down'][0]}")
check(not re.search(r"reqGlobalCancel|modifyOrder|bracketOrder|exerciseOptions", src) and src.count("placeOrder(") == 4 and src.count("self.ib.placeOrder(c, x)") == 1 and 'if o.get("side") != "BUY" or not isinstance(kids, list)' in src and "q[\"stop\"] <= was" in (up := src[src.index("async def _raise("):src.index("async def _climb(")]) and "self.ib.placeOrder(t.contract, od)" in up and 'if q["kind"] == "STP":\n                return await self._raise(old, q)' in src
      and src.count("t = self.ib.placeOrder(c, od)") == 1 and "self.ib.placeOrder(t.contract, od)" in (lift := src[src.index("def _lift("):src.index("async def _raise(")]) and "if t is None or live() or not orders_on()" in lift and "if new > old" in lift
      and src.count("cancelOrder(") == 1, "٤ح ‏D1070 بابٌ واحدٌ للأمر وبابٌ واحدٌ للإلغاء في الوسيط — لا إلغاءَ شاملاً ولا ممارسة. ‏D1178: وبابٌ ثالثٌ لا يفعل إلا رفعَ سعر أمرٍ قائمٍ على التجريبيّ. ‏D1252: ورابعٌ لا يفعل إلا رفعَ وقفٍ قائم")


# ‏D1070: أوامرُ الحساب التجريبيّ — موقوفةٌ بلا IBKR_READONLY=no، وبحدودها، وبلا تكرار، وبلا بيعٍ على المكشوف، والإلغاءُ لصقر وحده
class OrdIB(FakeIB):
    def __init__(self, accts):
        super().__init__(accts)
        self.placed, self.cancelled, self._trades = [], [], []
        self.pos = {}

    def fills(self):                                              # ‏D1098: الوسيطُ يسأل التنفيذاتِ عن العلامة بعد إعادة الاتّصال
        return []

    async def qualifyContractsAsync(self, c):
        c.conId = 99
        return [c]

    def positions(self, acct=""):
        return [NS(contract=NS(conId=k), position=v) for k, v in self.pos.items()]

    async def reqPositionsAsync(self):                             # ‏D1138: تُسأل عنها لحظةَ البيع
        return self.positions()

    def trades(self):
        return self._trades

    def openTrades(self):
        return [t for t in self._trades if t.orderStatus.status not in ("Cancelled",)]

    def placeOrder(self, c, od):
        od.orderId, od.permId = 1000 + len(self.placed), 5000 + len(self.placed)
        t = NS(contract=c, order=od, orderStatus=NS(status="PreSubmitted", filled=0.0, avgFillPrice=0.0), log=[])
        self.placed.append((c, od)); self._trades.append(t)
        return t

    def cancelOrder(self, od):
        self.cancelled.append(od.orderRef)
        for t in self._trades:
            if t.order is od:
                t.orderStatus.status = "Cancelled"


# ‏ib_async ليست في بيئة اللجنة (هي في صورة البوّابة وحدها) — فبدائلُ صغيرةٌ لأصناف العقد والأمر بالأسماء نفسِها
import types as _types  # noqa: E402


class _Ord:
    def __init__(self, action, totalQuantity, lmtPrice=None, kind="LMT"):
        self.action, self.totalQuantity, self.lmtPrice, self.orderType = action, totalQuantity, lmtPrice, kind
        self.orderRef, self.tif, self.account, self.outsideRth, self.goodAfterTime, self.ocaGroup, self.ocaType = "", "", "", False, "", "", 0


_fake = _types.ModuleType("ib_async")
_fake.Option = lambda sym, exp, strike, right, exch, multiplier="", currency="": NS(symbol=sym, lastTradeDateOrContractMonth=exp, strike=strike,
                                                                                  right=right, exchange=exch, multiplier=multiplier, currency=currency, conId=0)
_fake.Stock = lambda sym, exch, currency="", primaryExchange="": NS(symbol=sym, exchange=exch, currency=currency, primaryExchange=primaryExchange, conId=0)   # ‏D1098
_fake.LimitOrder = lambda a, q, p: _Ord(a, q, p, "LMT")
_fake.MarketOrder = lambda a, q: _Ord(a, q, None, "MKT")
sys.modules.setdefault("ib_async", _fake)


async def order_scenario():
    import os as _os
    BR.token = lambda: "t0k"
    sleep0 = BR.asyncio.sleep
    BR.asyncio.sleep = lambda *a, **k: sleep0(0)
    H = {"x-bridge-token": "t0k"}
    O = {"ref": "saqr:main:p1:in", "sym": "SPY", "expiry": "20261218", "strike": 600, "right": "P", "side": "BUY", "qty": 1, "kind": "LMT", "lmt": 0.5}
    out = {}
    _os.environ.pop("IBKR_READONLY", None)
    ln = BR.Link(OrdIB(["DU1234567"])); await ln.connect_once()
    out["off"] = await BR.route(ln, "POST", "/order", H, json.dumps(O).encode())
    _os.environ["IBKR_READONLY"] = "no"
    ln = BR.Link(OrdIB(["DU1234567"])); await ln.connect_once()
    out["kw"] = ln.ib.kw
    out["ok"] = await BR.route(ln, "POST", "/order", H, json.dumps(O).encode())
    out["again"] = await BR.route(ln, "POST", "/order", H, json.dumps(O).encode())
    out["n_placed"] = len(ln.ib.placed)
    od = ln.ib.placed[0][1]
    out["od"] = (od.orderRef, od.tif, od.action, od.totalQuantity, getattr(od, "lmtPrice", None))
    bad = {}
    for k, o in {"ref": {**O, "ref": "manual:1"}, "qty": {**O, "ref": "saqr:main:p2:in", "qty": 7},
                 "zero": {**O, "ref": "saqr:main:p2:in", "qty": 0}, "money": {**O, "ref": "saqr:main:p2:in", "lmt": 20.0},
                 "mkt_buy": {**O, "ref": "saqr:main:p2:in", "kind": "MKT"}, "oca": {**O, "ref": "saqr:main:p2:tp", "oca": "other:x"},
                 "naked": {**O, "ref": "saqr:main:p2:out", "side": "SELL"},
                 "gtc_buy": {**O, "ref": "saqr:main:p2:in", "tif": "GTC"}}.items():
        bad[k] = (await BR.route(ln, "POST", "/order", H, json.dumps(o).encode()))[0]
    out["bad"], out["n_after_bad"] = bad, len(ln.ib.placed)
    ln.ib.pos[99] = 1.0
    gat = {**O, "ref": "saqr:main:p1:tx", "side": "SELL", "kind": "MKT", "gat": "20261218 15:45:00 US/Eastern", "oca": "saqr:main:p1:x", "tif": "GTC"}
    out["sell_gat"] = await BR.route(ln, "POST", "/order", H, json.dumps(gat).encode())
    g = ln.ib.placed[-1][1]
    out["gat_od"] = (g.goodAfterTime, g.ocaGroup, g.ocaType, g.orderType, g.tif)
    tp = {**O, "ref": "saqr:main:p1:tp", "side": "SELL", "lmt": 2.0, "oca": "saqr:main:p1:x"}
    out["tp_same_group"] = (await BR.route(ln, "POST", "/order", H, json.dumps(tp).encode()))[0]
    out["over"] = (await BR.route(ln, "POST", "/order", H, json.dumps({**O, "ref": "saqr:main:p1:out", "side": "SELL", "lmt": 0.3}).encode()))[0]
    ln.ib._trades.append(NS(contract=NS(conId=1), order=NS(orderRef="manual-owner", orderId=1, permId=1), orderStatus=NS(status="Submitted")))
    out["cancel_bad"] = (await BR.route(ln, "POST", "/cancel", H, json.dumps({"prefix": "manual"}).encode()))[0]
    out["cancel"] = await BR.route(ln, "POST", "/cancel", H, json.dumps({"prefix": "saqr:main:p1"}).encode())
    out["cancelled"] = list(ln.ib.cancelled)
    BR.MAX_DAY, ln.day, ln.out = 2, {BR.dt.date.today().isoformat(): 2}, {}
    out["day"] = (await BR.route(ln, "POST", "/order", H, json.dumps({**O, "ref": "saqr:main:p9:in"}).encode()))[0]
    leave = lambda k: json.dumps({**O, "ref": f"saqr:day:q{k}:out", "side": "SELL", "lmt": 0.3, "oca": "saqr:day:q:x"}).encode()      # noqa: E731
    out["leave"] = [(await BR.route(ln, "POST", "/order", H, leave(k)))[0] for k in range(BR.MAX_DAY * BR.MAX_OUT + 1)], dict(ln.day), dict(ln.out)
    BR.MAX_DAY = 60

    # ‏D1138: القائمةُ المحفوظةُ لم تصل عند الاتّصال فبقيت فارغة — والعقدُ في الحساب
    class Lost(OrdIB):
        def __init__(self, said, book, mute=False):
            super().__init__(["DU1234567"])
            self.said, self.book, self.mute = said, book, mute

        def positions(self, acct=""):
            return []

        async def reqPositionsAsync(self):
            if self.mute:
                raise BR.asyncio.TimeoutError
            return [NS(account=a, contract=NS(conId=99), position=q) for a, q in self.said]

        def portfolio(self, acct=""):
            return [NS(contract=NS(conId=c), position=q) for c, q in self.book]

    async def sale(ib):
        lk = BR.Link(ib); await lk.connect_once()
        r = await BR.route(lk, "POST", "/order", H, json.dumps({**O, "ref": "saqr:main:p3:out", "side": "SELL", "lmt": 0.3}).encode())
        return r[0], r[1].get("error") or "", len(ib.placed)
    out["held"] = {"قالتها": await sale(Lost([("DU1234567", 1.0)], [])), "لحسابٍ آخر": await sale(Lost([("DU7654321", 1.0)], [])), "سكتت": await sale(Lost([], [(99, 1.0), (5, 3.0)], True)),
                   "سكتت ولا شيء": await sale(Lost([], [(5, 3.0)], True)), "بِيع": await sale(Lost([], [(99, 1.0)]))}
    _os.environ.pop("IBKR_READONLY", None)
    BR.asyncio.sleep = sleep0
    return out


Q = asyncio.run(order_scenario())
check(Q["off"][0] == 403, "١٠ ‏D1070 بلا IBKR_READONLY=no كلُّ أمرٍ مرفوض", str(Q["off"]))
check(Q["kw"].get("readonly") is False and Q["ok"][0] == 200 and Q["ok"][1].get("again") is False
      and Q["od"] == ("saqr:main:p1:in", "DAY", "BUY", 1, 0.5),
      "١٠ب والأوامرُ مفعّلة: أمرٌ محدَّدُ السعر لليوم بعلامة صقر", str(Q["od"]))
check(Q["again"][0] == 200 and Q["again"][1].get("again") is True and Q["n_placed"] == 1, "١٠ج العلامةُ نفسُها لا تُرسَل مرّتين",
      f"أوامر={Q['n_placed']}")
check(all(v == 422 for v in Q["bad"].values()) and Q["n_after_bad"] == 1,
      "١٠د يُرفض: علامةٌ بغير صقر · كميّةٌ خارج 1–6 · مبلغٌ فوق 1,500$ · شراءٌ بالسوق · مجموعةُ إلغاءٍ لغير صقر · بيعٌ على المكشوف · شراءٌ يبقى إلى الإلغاء",
      json.dumps(Q["bad"]))
check(Q["sell_gat"][0] == 200 and Q["gat_od"] == ("20261218 15:45:00 US/Eastern", "saqr:main:p1:x", 1, "MKT", "GTC"),
      "١٠هـ البيعُ المؤجَّل إلى 15:45 بإلغاءٍ متبادلٍ يبقى إلى يوم الانتهاء (‏GTC) — بيعُ ما يملكه الحسابُ وحده", str(Q["gat_od"]))
check(Q["tp_same_group"] == 200 and Q["over"] == 422,
      "١٠هـب أمرا الخروج في مجموعةٍ واحدةٍ يُعدّان مرّةً — وبيعٌ ثالثٌ فوقهما يُرفض حتى يُلغيا", f"{Q['tp_same_group']}·{Q['over']}")
check(Q["cancel_bad"] == 422 and Q["cancel"][0] == 200 and "manual-owner" not in Q["cancelled"]
      and set(Q["cancelled"]) == {"saqr:main:p1:in", "saqr:main:p1:tx", "saqr:main:p1:tp"},
      "١٠و الإلغاءُ لأوامر صقر ببادئتها وحدها — وأمرُ المالك لا يُمسّ", str(Q["cancelled"]))
check(Q["day"] == 429, "١٠ز سقفُ أوامر اليوم", str(Q["day"]))
check(Q["leave"][0] == [200] * 8 + [429] and set(Q["leave"][1].values()) == {2} and set(Q["leave"][2].values()) == {8},
      "١٠ز٢ ‏D1248 ومتى امتلأ حدُّ الشراء بقي البيعُ مقبولاً حتى أربعة أمثاله، ولا يُعدّ من الشراء", str(Q["leave"]))
check([Q["held"][k][::2] for k in ("قالتها", "سكتت")] == [(200, 1)] * 2 and all(Q["held"][k][0] == 422 and Q["held"][k][2] == 0 and "(يملك 0 ويُباع 0)" in Q["held"][k][1] for k in ("لحسابٍ آخر", "سكتت ولا شيء", "بِيع"))
      and "ib.positions(" not in src, "١٠ح ‏D1138 ما يملكه الحسابُ يُسأل عنه لحظةَ البيع — فقائمةٌ لم تصل عند الاتّصال لا تمنع بيعَ ما فيه، وما بِيع أو كان لحسابٍ آخر لا يُباع", str(Q["held"]))


# ‏D1181 (2026-12-25): سُئلت البوّابةُ عن الملخّص لحظةَ دخولها فأجابت بلا شيء، وفي الحساب عقودُ الامتحان الثلاثة
class Early(FakeIB):
    """كما قِيس: الملخّصُ فارغٌ منذ الاتّصال، وإعادةُ طلبه بلا إيقافٍ لا تُجاب، وبعد إيقافه تصل المراكزُ كلُّها."""
    def __init__(self, have, mute=False, deaf=False, got=()):
        super().__init__(["DU1234567"])
        self.have, self.mute, self.deaf, self.asked, self.on, self.got = have, mute, deaf, [], True, dict(got)
        self.client = NS(reqAccountUpdates=self._sub)

    def _sub(self, on, acct):
        self.asked.append((on, acct)); self.on = on

    def _row(self, k, n):
        c = NS(symbol="XSP", secType="OPT", right="P", strike=float(k), lastTradeDateOrContractMonth="20261228", multiplier="100", conId=k, localSymbol=str(k), currency="USD")
        return NS(account="DU1234567", contract=c, position=float(n), averageCost=40.0, marketPrice=0.4, marketValue=40.0 * n, unrealizedPNL=0.0, realizedPNL=0.0)

    async def reqAccountUpdatesAsync(self, acct):
        if self.on or self.mute:
            raise BR.asyncio.TimeoutError
        self.on, self.got = True, dict(self.have)

    async def reqPositionsAsync(self):
        if self.deaf:
            raise BR.asyncio.TimeoutError
        return [self._row(k, n) for k, n in self.have.items()] + [self._row(700, 0), NS(account="DU7654321", contract=NS(conId=5), position=3.0)]

    def portfolio(self, acct=""):
        return [self._row(k, n) for k, n in self.got.items() if n]


async def early():
    out = {}
    six = {741: -1, 740: 1, 739: -1, 738: 1, 737: -1, 736: 1}
    for name, ib in (("فارغة", Early(six)), ("ناقصة", Early(six, got={741: -1, 740: 1})), ("كاملة", Early(six, got=six)), ("سكتت", Early(six, mute=True)), ("لا جواب", Early(six, deaf=True)), ("لا شيء", Early({}))):
        lk = BR.Link(ib); await lk.connect_once()
        a, b = await lk.snapshot(), await lk.snapshot()
        out[name] = (len(a["positions"]), a["full"], len(b["positions"]), b["full"], ib.asked)
    return out


EA = asyncio.run(early())
again = [(False, "DU1234567")]
check(EA == {"فارغة": (6, True, 6, True, again), "ناقصة": (6, True, 6, True, again), "كاملة": (6, True, 6, True, []), "سكتت": (0, False, 0, False, again), "لا جواب": (0, None, 0, None, []), "لا شيء": (0, True, 0, True, [])},
      "١٠ط ‏D1181 قائمةُ المراكز تُقابَل بما في الحساب الآن: ما نقص منها يُوقف طلبُه ثمّ يُعاد فتكتمل، ولا يُعاد فوق مرّةٍ في الدقيقة، وما لم يكتمل يُقال إنّه ناقص", json.dumps(EA, ensure_ascii=False))

# ٥ عميلُ خادم التطبيق
from app.core.config import settings     # noqa: E402
from app.services import broker_ibkr as BK  # noqa: E402

calls = []


class FakeResp:
    def __init__(self, code, body):
        self.status_code, self._b = code, body

    def json(self):
        return self._b


waits = []


def fake_client(routes):
    class C:
        def __init__(self, *a, **k):
            waits.append(k.get("timeout"))

        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        async def get(self, url, headers=None):
            calls.append((url, headers))
            return routes[url.rsplit("/", 1)[-1]]
    return C


async def client_scenario():
    out = {}
    settings.IBKR_BRIDGE_TOKEN = None
    BK.httpx.AsyncClient = fake_client({})
    out["unlinked"] = await BK.view()
    out["calls0"] = len(calls)
    settings.IBKR_BRIDGE_TOKEN = "t0k"
    BK.httpx.AsyncClient = fake_client({"health": FakeResp(200, {"connected": True, "paper": True, "account": "U•••21"}),
                                        "snapshot": FakeResp(200, {"paper": True, "account": "U•••21"})})
    out["live"] = await BK.view()
    BK.httpx.AsyncClient = fake_client({"health": FakeResp(200, {"connected": True, "paper": True, "account": "DU•••67"}),
                                        "snapshot": FakeResp(200, {"paper": True, "account": "DU•••67", "summary": {}})})
    out["paper"] = await BK.view()
    out["hdr"] = calls[-1][1]
    BK.httpx.AsyncClient = fake_client({"health": FakeResp(200, {"connected": False, "err": "تعذّر الاتّصالُ بالبوّابة"})})
    out["down"] = await BK.view()
    return out


C = asyncio.run(client_scenario())


async def stale_scenario():
    """‏D1066: آخرُ لقطةٍ صحيحةٍ تُعرض موسومةً عند الانقطاع — ولا تُعرض بلا ربط."""
    settings.IBKR_BRIDGE_TOKEN = "t0k"
    BK._LAST.clear()
    BK.httpx.AsyncClient = fake_client({"health": FakeResp(200, {"connected": True, "paper": True, "account": "DU•••67"}),
                                        "snapshot": FakeResp(200, {"paper": True, "account": "DU•••67", "at": "T1", "summary": {}})})
    v1 = await BK.view()
    BK.httpx.AsyncClient = fake_client({"health": FakeResp(200, {"connected": False, "err": "تعذّر الاتّصالُ بالبوّابة"})})
    v2 = await BK.view()
    settings.IBKR_BRIDGE_TOKEN = None
    v3 = await BK.view()
    return v1, v2, v3


async def slow_scenario():
    """‏D1129: لقطةٌ أبطأُ من صبر التطبيق ⇐ آخرُ قراءةٍ بوقتها، والجوابُ كلُّه قبل أن ينقطع التطبيق."""
    settings.IBKR_BRIDGE_TOKEN = "t0k"
    ok = {"health": FakeResp(200, {"connected": True, "paper": True, "account": "DU•••67"}),
          "snapshot": FakeResp(200, {"paper": True, "account": "DU•••67", "at": "T9", "summary": {}})}
    BK._LAST.clear()
    BK.httpx.AsyncClient = fake_client(ok)
    waits.clear()
    await BK.view()
    total = sum(w or 999 for w in waits)

    def boom(*_a, **_k):
        raise BK.httpx.ReadTimeout("-")
    base = fake_client(ok)

    class C(base):
        async def get(self, url, headers=None):
            return boom() if url.endswith("/snapshot") else await base.get(self, url, headers)
    BK.httpx.AsyncClient = C
    v = await BK.view()
    settings.IBKR_BRIDGE_TOKEN = None
    return total, v


V1, V2, V3 = asyncio.run(stale_scenario())
SLOW, V4 = asyncio.run(slow_scenario())
APP_WAIT = int(re.search(r"\n\s+timeout: (\d+),", rd("frontend/src/services/api.ts")).group(1)) / 1000
check(SLOW <= APP_WAIT - 4 and V4["linked"] is True and V4["connected"] is False and V4["snapshot"] is None and (V4["stale"] or {}).get("at") == "T9",
      "٩ب ‏D1129 لقطةٌ أبطأُ من صبر التطبيق ⇐ آخرُ قراءةٍ بوقتها، والجوابُ يصل قبل أن ينقطع التطبيق", f"{SLOW:g} من {APP_WAIT:g} ثانية · {(V4.get('stale') or {}).get('at')}")
check(V1["stale"] is None and V2["connected"] is False and V2["snapshot"] is None and (V2["stale"] or {}).get("at") == "T1"
      and V3["linked"] is False and V3["stale"] is None,
      "٩ ‏D1066 الانقطاعُ يعرض آخرَ قراءةٍ بوقتها (لا لقطةً حيّة)، وبلا ربطٍ لا شيء", f"{(V2.get('stale') or {}).get('at')} · {V3.get('stale')}")
check(C["unlinked"]["linked"] is False and C["unlinked"]["connected"] is False and C["calls0"] == 0,
      "٥ بلا رمز «غير مربوط» ولا طلبَ يخرج")
check(C["live"]["connected"] is False and C["live"]["snapshot"] is None, "٥ب ما لا يبدأ بـDU يُرفض في خادم التطبيق أيضاً",
      str(C["live"].get("err")))
check(C["paper"]["connected"] is True and (C["paper"]["snapshot"] or {}).get("account") == "DU•••67"
      and C["hdr"] == {"X-Bridge-Token": "t0k"}, "٥ج الحسابُ التجريبيّ يُعرض، والرمزُ في ترويسة")
check(C["down"]["connected"] is False and C["down"]["snapshot"] is None and "تعذّر" in str(C["down"]["err"]),
      "٥د الانقطاعُ يُقال بسببه ولا لقطة", str(C["down"]["err"]))
check(type(settings).model_fields["IBKR_BRIDGE_TOKEN"].default is None if hasattr(type(settings), "model_fields") else True,
      "٥ه رمزُ الوسيط غائبٌ افتراضاً في الإعدادات")

# ٦ للمالك وحده
mk = rd("backend/app/api/v1/endpoints/market.py")
check('@router.get("/saqr/broker", dependencies=[Depends(require_owner)])' in mk, "٦ ‎/market/saqr/broker‎ للمالك وحده")
from app.core import tenancy  # noqa: E402
check(not tenancy.member_allowed("/api/v1/market/saqr/broker"), "٦ب العضو لا يصل إلى حساب المالك في IBKR")

# ٧ مهمّةُ الربط
ops, setup = rd(".github/workflows/ops.yml"), rd("scripts/ops/ibkr_setup.sh")
sec = re.findall(r"^\s*(IBKR_PAPER_\w+):\s*\$\{\{\s*(.+?)\s*\}\}\s*$", ops, re.M)
check(len(sec) == 2 and all(f"inputs.task == 'ibkr_setup' && secrets.{k} || ''" == v for k, v in sec)
      and ops.count("secrets.IBKR_PAPER_") == 2, "٧ السرّان لا يصلان إلا مهمّةَ ibkr_setup", str([k for k, _ in sec]))
check(not re.search(r"(echo|printf)[^\n]*\$\{?(IBKR_(PAPER|LIVE)_(USER|PASS)|OLD)", re.sub(r"""printf '(IBKR_USER=%s\\nIBKR_PASS=|)%s\\n' ("\$IBKR_(PAPER|LIVE)_USER" "\$IBKR_\3_PASS"|"\$OLD") > \.ibkr/creds""", "", setup))
      and "set -x" not in setup, "٧ب لا يُطبع السرّان (إلا إلى ملفّ الدخول)")
check("NEED=700" in setup and "then NEED=350; fi" in setup and 'docker ps -q -f name=\'^sp_ibgw$\'' in setup
      and 'mem_gate.sh "$NEED" "بوّابة IBKR"' in setup and 'mem_gate.sh 700 "بوّابة IBKR"' not in setup,
      "٧هـ ‏D1069 حدُّ الذاكرة 700 لأوّل تشغيلٍ وحده — واستبدالُ بوّابةٍ قائمةٍ يكفيه 350 (ذاكرتُها تعود)")
check("umask 077" in setup and "chmod 600 .ibkr/creds" in setup and "chmod 700 .ibkr" in setup,
      "٧ج ملفُّ الدخول 600 ومجلّدُه 700")
# ‏D1065: سجلُّ IBC يُسمّي نوافذَ البوّابة باسم الحساب — فكلُّ سطرٍ منه يمرّ بالمقنِّع، ويُجرَّب المقنِّعُ نفسُه على سجلٍّ مصطنع
check(sum("docker logs " in x and "grep -qiE" not in x for x in setup.splitlines()) == 2 and setup.count("2>&1 | ibc_log |") == 2, "٧د كلُّ سطرٍ من سجلّ IBC يمرّ بالمقنِّع (‏ibc_log) في الفحصين")
fn = re.search(r"^ibc_log\(\) \{\n(.*?)^\}\n", setup, re.S | re.M)
sample = "\n".join(["2026 IBC: detected dialog entitled: DUX999111 Trader Workstation Configuration (Simulated Trading); event=Opened",
                    "2026 IBC: Got config dialog from future", "2026 IBC: Login completed for dux999111", "2026 IBC: Login as abcuser9 ok",
                    "IBC Settings: IbLoginId=abcuser9", "• البوّابة 1050 · ذاكرةُ جافا 512m", "2026 IBC: Auto restart time set to 09:30 PM"]) + "\n"
out = subprocess.run(["bash", "-c", "ibc_log() {\n" + fn.group(1) + "}\nibc_log"], input=sample, capture_output=True, text=True,
                     env={"PATH": "/usr/bin:/bin:/usr/local/bin", "IBKR_PAPER_USER": "ABCUSER9"}).stdout if fn else ""
check(bool(out) and "X999111" not in out.upper() and "ABCUSER9" not in out.upper() and "dialog" not in out
      and "• البوّابة 1050" in out and "Auto restart time" in out,
      "٨ ‏D1065 لا معرّفَ حسابٍ ولا اسمَ مستخدمٍ يخرج من سجلّ IBC (بأيّ حالةٍ للحروف)، وسطورُ النوافذ لا تُطبع", out.strip().replace("\n", " ⏎ ")[:200])

# ١١ ‏D1070: امتحانُ الأوامر مهمّةٌ مستقلّة بوضعَين لا غير، وأوامرُه بعلامة ‏saqr:test — وخطّةُ الحساب الأساسيّ مكتوبةٌ قبل البدء به
tst, plan = rd("scripts/ops/ibkr_order_test.py"), (ROOT / "docs/IBKR_LIVE_PLAN.md")
check('case "$P" in place|stop|exits|idx|next|spread|climb|day|trail|take|with) ;;' in ops and 'python /app/scripts/ops/ibkr_day_test.py "$P"' in ops and "RG.order({" in tst and "python /app/scripts/ops/ibkr_order_test.py" in ops
      and all(r.startswith("saqr:test:") for r in re.findall(r'f"(saqr:[^"{]*)', tst)) and 'base = f"saqr:test:' in tst,
      "١١ امتحانُ الأوامر بأوضاعه (‏place · stop · exits · idx · next · day · trail · take) وبعلامة saqr:test وحدها")
pl = plan.read_text(encoding="utf-8") if plan.exists() else ""
check(all(k in pl for k in ("بوّابة التنفيذ", "مستخدمٌ مخصّص", "IB Key", "الممارسة التلقائية", "PDT", "أقصى خسارةٍ يومية",
                            "بوّابةٌ واحدة في كلّ وقت", "حصص المختبر لا تعمل على الحساب الحقيقي أبداً")),
      "١١ب خطّةُ الحساب الأساسيّ مكتوبةٌ ببوّاباتها وضوابطها — وبالتدوير لا الترقية، والمختبرُ لا يمسّ الحقيقيّ (‏docs/IBKR_LIVE_PLAN.md)")


# ١٢ ‏D1083 (صورة المالك 2026-12-17 «انقطع الاتصال — لم تردّ البوّابة في وقتها»): بوّابةٌ متّصلةٌ لا تجيب نحو تسع ساعات بعد إعادتها الليليّة
class HangIB(FakeIB):
    def __init__(self, accts):
        super().__init__(accts)
        self.hang = True

    async def accountSummaryAsync(self, acct):
        if self.hang:
            await asyncio.sleep(5)
        return await super().accountSummaryAsync(acct)

    async def reqExecutionsAsync(self):                              # ‏D1090: ما توقّف فعلاً بعد الإعادة الليليّة
        if self.hang:
            await asyncio.sleep(5)
        return await super().reqExecutionsAsync()


class CachedIB(HangIB):                                             # ‏D1090: ملخّصُ الحساب من الذاكرة يجيب والتنفيذاتُ لا تجيب
    async def accountSummaryAsync(self, acct):
        return await FakeIB.accountSummaryAsync(self, acct)

    async def reqExecutionsAsync(self):                              # تنقضي المهلةُ (بلا انتظارها في الحارس)
        raise asyncio.TimeoutError


async def watchdog():
    import datetime as _dt
    BR.PROBE_T = 0.05
    ny = lambda *a: _dt.datetime(*a, tzinfo=_dt.timezone(_dt.timedelta(hours=-5)))
    WED, NIGHT, SAT = ny(2026, 12, 16, 11, 0), ny(2026, 12, 16, 23, 50), ny(2026, 12, 19, 11, 0)
    ln = BR.Link(HangIB(["DU1234567"])); await ln.connect_once()
    kills = []
    ln.kill = lambda: kills.append(1)
    t0 = 1_000_000.0
    out = {"first": await ln.watch_step(t0, WED, 9e9), "disc": ln.ib.disc, "since": ln.bad_since == t0, "stale": bool(ln.health().get("stale_since"))}
    out["early"] = await ln.watch_step(t0 + 600, WED, 9e9)                  # عشرُ دقائق: لم تبلغ الربع
    out["night"] = await ln.watch_step(t0 + BR.DEAD_S + 60, NIGHT, 9e9)     # نافذةُ إعادة IBKR الليليّة
    out["sat"] = await ln.watch_step(t0 + BR.DEAD_S + 60, SAT, 9e9)         # صيانةُ نهاية الأسبوع
    out["young"] = await ln.watch_step(t0 + BR.DEAD_S + 60, WED, 1800)      # الحاويةُ أُعيدت قبل نصف ساعة
    out["kills0"] = len(kills)
    out["dead"] = await ln.watch_step(t0 + BR.DEAD_S + 60, WED, 9e9)
    out["kills"] = len(kills)
    ok = BR.Link(HangIB(["DU1234567"])); await ok.connect_once(); ok.ib.hang = False; ok.bad_since = t0
    out["heal"] = (await ok.watch_step(t0 + 30, WED, 9e9), ok.bad_since)
    ref = BR.Link(FakeIB(["U7654321"])); await ref.connect_once()
    out["ref"] = await ref.watch_step(t0 + BR.DEAD_S * 9, WED, 9e9)
    ca = BR.Link(CachedIB(["DU1234567"])); await ca.connect_once()          # ‏D1090
    out["cached"] = await ca.watch_step(t0, WED, 9e9)
    BR.token = lambda: "t0k"
    sn = BR.Link(CachedIB(["DU1234567"])); await sn.connect_once()
    code504, _ = await BR.route(sn, "GET", "/snapshot", {"x-bridge-token": "t0k"})
    out["snap504"] = (code504, sn.bad_since is not None)
    kills2 = []
    rc = BR.Link(FakeIB(["DU1234567"])); await rc.connect_once(); rc.kill = lambda: kills2.append(1)
    BR.uptime_s = lambda: 30.0
    young = await BR.route(rc, "POST", "/reconnect", {"x-bridge-token": "t0k"})
    BR.uptime_s = lambda: 9e9
    ok = await BR.route(rc, "POST", "/reconnect", {"x-bridge-token": "t0k"})
    await asyncio.sleep(1.2)
    noauth = await BR.route(rc, "POST", "/reconnect", {})
    out["reconnect"] = (young[0], ok[0], len(kills2), noauth[0])
    return out


W = asyncio.run(watchdog())
check(W["first"] == "reconnect" and W["disc"] == 1 and W["since"] and W["stale"] and W["early"] in ("reconnect", "wait"),
      "١٢ ‏D1083 بوّابةٌ متّصلةٌ لا يجيب حسابُها ⇐ يُقطع الاتّصالُ ليُعاد، ويُعرض منذ متى لا تجيب", json.dumps(W, ensure_ascii=False, default=str)[:300])
check(W["night"] != "restart" and W["sat"] != "restart" and W["young"] != "restart" and W["kills0"] == 0 and W["dead"] == "restart" and W["kills"] == 1
      and W["heal"] == ("ok", None) and W["ref"] == "refused",
      "١٢ب ربعُ ساعةٍ بلا ردٍّ ⇐ تُعاد الحاويةُ لدخولٍ جديد — لا في نافذة إعادة IBKR الليليّة ولا صيانة نهاية الأسبوع ولا قبل ساعةٍ من آخر إعادة؛ والردُّ يمحو العطل، والحسابُ غيرُ التجريبيّ لا يُعاد له")
# ‏D1108 (سجلُّ البوّابة 2026-12-22: إعادتُها 11:45 م وقعت في إعادة خوادم IBKR نفسِها، فلم تُجب حتى أعادها الحارسُ 1:16 ص بدخولٍ جديد): ساعتُها تُقرأ من ملفّها
import datetime as _dt
_at = re.search(r"^AutoRestartTime=(.+)$", rd("docker/ibgw/start.sh"), re.M)
_t = _dt.datetime.strptime(_at.group(1).strip(), "%I:%M %p") if _at else None
_days = [_dt.datetime(2026, 12, d, _t.hour, _t.minute) for d in range(21, 26)] if _t else []              # الاثنينُ حتى الجمعة
_reset = [_dt.datetime(2026, 12, 22, h, m) for h, m in ((23, 45), (0, 15), (0, 45), (1, 16), (1, 45))]   # ساعتا إعادة خوادم IBKR كما تقولهما صفحتاها
check(bool(_days) and not any(BR.quiet_window(x + _dt.timedelta(minutes=k)) for x in _days for k in (0, 60)) and all(x.hour >= 17 for x in _days)
      and all(BR.quiet_window(x) for x in _reset) and not BR.quiet_window(_dt.datetime(2026, 12, 22, 2, 0)),
      "١٢و ‏D1108 إعادةُ البوّابة الليليّة خارج إعادة خوادم IBKR وبعد الإغلاق، والحارسُ لا يعيدها قسراً في أيٍّ من ساعتَيها", str((_at and _at.group(1), [BR.quiet_window(x) for x in _reset])))
br = rd("docker/ibgw/bridge.py")
check("asyncio.ensure_future(link.watch())" in br and "os.kill(1, signal.SIGTERM)" in br and "restart: unless-stopped" in rd("docker-compose.yml"),
      "١٢ج الحارسُ يعمل مع الوسيط، والإعادةُ بإنهاء العمليّة الأولى فيعيد دوكر الحاويةَ (unless-stopped) ببيانات الدخول المربوطة")

check(W["cached"] == "reconnect" and W["snap504"] == (504, True),
      "١٢د ‏D1090 الحارسُ يسأل عن التنفيذات لا ملخّصِ الحساب المخبوء — فيكشف بوّابةً تجيب من ذاكرتها ولا تجيب عن التنفيذات، ولقطةٌ لا تأتي (504) تُحسب عطلاً",
      str((W["cached"], W["snap504"])))
check(W["reconnect"] == (429, 202, 1, 401),
      "١٢هـ ‏D1091 «تحديث» من «الوسيط» يعيد الحاويةَ لدخولٍ جديد (202) — لا قبل دقيقتين من آخر إعادة (429)، ولا بلا رمز (401)", str(W["reconnect"]))
print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)

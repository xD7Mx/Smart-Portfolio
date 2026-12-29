#!/usr/bin/env python3
"""حارسُ D1101 — الحسابُ الأساسيّ بالبوّابة نفسِها (المالك 2026-12-21: «هيا أنجز العمل لننتقل للحساب الأساسيّ… والأهمّ أن تنجح برأس مالٍ
ابتدائيٍّ 200 دولار»). الشيفرةُ نفسُها تُشغَّل ببدائلَ عن IBKR ودوكر، ولا يخرج أمرٌ ولا اتّصال:

  ١ الوسيط: لا يُقبل إلا حسابٌ أساسيٌّ واحدٌ ببصمته، والأصلُ قراءةٌ بلا أمر حتى يجتمع قرارُ الأوامر والبصمة
  ٢ أوامرُه أسهمُ المسار والعقدُ اليوميُّ (عقدُ صعودٍ واحدٌ — ‏D1133) بعلامة ‏saqr:main وحدها، ولا شراءَ فوق النقد المسوّى بالدولار، والبيعُ لما يملكه
  ٣ لا يُوقَظ المالكُ بطلب موافقةٍ ليلاً، والانتظارُ يُقال، ولا رقمَ حسابٍ يخرج
  ٤ ‏start.sh: كلُّ وضعٍ بما يُسمح له
  ٥ مهمّةُ الربط كاملةً: بلا سرٍّ أو قبل امتحان التنفيذ لا يتغيّر شيء، وأوّلُ دخولٍ لم يكتمل يعيد التجريبيَّ كما كان، ثمّ القراءةُ فالأوامرُ فالعودة
  ٦ سرّا الأساسيّ لا يصلان إلا خطوةَ ربطه، ولا يخرج من مهامّ الخادم مبلغٌ وهو مربوط
  ٧ سؤالُ الصلاحية والعمولة بلا أمر: العقدُ اليوميُّ شرطٌ، والصندوقان خبر
  ٨ التطبيق: الأصلُ تجريبيّ، والبصمةُ لا تخرج إلى الشاشة
"""
import asyncio
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import types
from pathlib import Path
from types import SimpleNamespace as NS

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d1101_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
os.environ["IBGW_ASKED"], os.environ["IBGW_NOW"] = os.path.join(_SB, "asked"), os.path.join(_SB, "now")
fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}{' — ' + str(detail)[:300] if detail else ''}")


def rd(p):
    return (ROOT / p).read_text(encoding="utf-8")


def mod(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


class Order:
    def __init__(self, action, totalQuantity, lmtPrice=None):
        self.action, self.totalQuantity, self.lmtPrice, self.orderType = action, totalQuantity, lmtPrice, "LMT"
        self.orderRef = self.tif = self.account = self.goodAfterTime = self.ocaGroup = ""
        self.outsideRth, self.ocaType, self.orderId, self.permId = False, 0, 0, 0


fake = types.ModuleType("ib_async")
fake.Stock = lambda sym, exch, currency="", primaryExchange="": NS(symbol=sym, exchange=exch, currency=currency, primaryExchange=primaryExchange, conId=0)
fake.Option = lambda *a, **k: NS(conId=0, secType="OPT")
fake.ComboLeg = lambda **k: NS(**k)
fake.Contract = lambda **k: NS(**{"conId": 0, "right": "", "strike": 0.0, **k})
fake.LimitOrder = Order
fake.MarketOrder = lambda a, q: Order(a, q)
sys.modules["ib_async"] = fake
BR = mod("sp_bridge_live", "docker/ibgw/bridge.py")


class IB:
    """بوّابةُ IBKR كما يراها الوسيط: حساباتُها ونقدُها وأسهمُها."""

    def __init__(self, accts, cash=200.0, settled=200.0, ccy="USD", own=0, up=True, pair=()):
        self.pair = pair                                           # ‏D1139: عقدا XSP قائمان — (الدرجة، العدد)
        self.accts, self.cash, self.settled, self.ccy, self.own, self.up = accts, cash, settled, ccy, own, up
        self.conn, self.kw, self.placed = False, {}, []

    def isConnected(self):
        return self.conn

    async def connectAsync(self, *a, **k):
        if not self.up:
            raise ConnectionRefusedError
        self.kw, self.conn = k, True

    def disconnect(self):
        self.conn = False

    def managedAccounts(self):
        return self.accts

    async def accountSummaryAsync(self, acct=""):
        return [NS(account=self.accts[0], tag=t, value=str(v), currency=self.ccy) for t, v in (("NetLiquidation", 512.4), ("TotalCashValue", self.cash), ("SettledCash", self.settled)) if v is not None]

    async def qualifyContractsAsync(self, *cs):
        for c in cs:
            c.conId = 9
        return list(cs)

    def positions(self, acct=""):
        return ([NS(contract=NS(conId=9), position=self.own)] if self.own else []) + [NS(contract=NS(conId=k, symbol="XSP", secType="OPT", right="P", strike=float(k), lastTradeDateOrContractMonth="20261222"), position=n) for k, n in self.pair]

    async def reqPositionsAsync(self):                             # ‏D1138: تُسأل عنها لحظةَ البيع
        return self.positions()

    def portfolio(self, acct):
        return []

    def fills(self):
        return []

    def trades(self):
        return self.placed

    openTrades = trades

    async def reqOpenOrdersAsync(self):                           # ‏D1112: يُسأل عنها قبل كلّ أمرٍ جديد
        return self.openTrades()

    def placeOrder(self, c, o):
        t = NS(contract=c, order=o, orderStatus=NS(status="PreSubmitted", filled=0.0, avgFillPrice=0.0), log=[])
        self.placed.append(t)
        return t

    async def reqExecutionsAsync(self):
        return []

    async def reqCompletedOrdersAsync(self, apiOnly):
        return []

    def reqPnL(self, acct):
        return None


def env(**kw):
    for k in ("IBKR_MODE", "IBKR_LIVE_ORDERS", "IBKR_ACCT", "IBKR_READONLY"):
        os.environ.pop(k, None)
    os.environ.update({"IBKR_READONLY": "no", **kw})


BR.token = lambda: "t0k"
nap = asyncio.sleep
BR.asyncio = NS(**{k: getattr(asyncio, k) for k in ("wait_for", "TimeoutError", "get_running_loop", "Lock", "ensure_future") if hasattr(asyncio, k)}, sleep=lambda *_: nap(0))
H = {"x-bridge-token": "t0k"}
ME = "U1234567"
FP = BR.fp(ME)
BUY = {"sec": "STK", "acct": "live", "sym": "TQQQ", "ref": "saqr:main:dip-2026-12-22-TQQQ:in", "side": "BUY", "qty": 2, "kind": "LOC", "lmt": 56.9}   # ‏D1107: بختم حسابه


async def link(ib):
    ln = BR.Link(ib)
    await ln.connect_once()
    return ln


async def send(ib, o):
    return await BR.route(await link(ib), "POST", "/order", H, json.dumps(o).encode())


def go(c):
    return asyncio.run(c)


# ١ الحسابُ المقصودُ وحده، والأصلُ قراءة
def who(*accts):
    ln = go(link(IB(list(accts))))
    return ln.connected(), ln.refused, ln.ib.conn


YES, NO = (True, False, True), (False, True, False)
env(IBKR_MODE="live")
ok = [who(ME) == YES, who("DU1234567") == NO, who(ME, "U7654321") == NO, who() == NO]
env(IBKR_MODE="live", IBKR_ACCT=FP)
ok += [who(ME) == YES, who("U7654321") == NO]
env()
ok += [who(ME) == NO, who("DU1234567") == YES]
check(all(ok), "١ لا يُقبل في وضع الأساسيّ إلا حسابٌ واحدٌ يبدأ بـU، ومتى حُفظت بصمتُه فهو وحده — ولا يُقبل في وضع التجريبيّ", ok)
got = []
for kw in ({}, {"IBKR_LIVE_ORDERS": "yes"}, {"IBKR_ACCT": FP}, {"IBKR_LIVE_ORDERS": "yes", "IBKR_ACCT": FP}):
    env(IBKR_MODE="live", **kw)
    ib = IB([ME])
    got.append((go(send(ib, BUY))[0], ib.kw.get("readonly"), len(ib.placed)))
check(got == [(403, True, 0)] * 3 + [(200, False, 1)], "١ب لا يخرج أمرٌ إلا وقد اجتمع قرارُ الأوامر وبصمةُ الحساب — وIBKR_READONLY=no للتجريبيّ وحده لا يفتحه", got)

# ٢ أوامرُه
env(IBKR_MODE="live", IBKR_LIVE_ORDERS="yes", IBKR_ACCT=FP)
OPT = {"acct": "live", "ref": "saqr:main:p1:in", "sym": "SPY", "expiry": "20261224", "strike": 600, "right": "C", "side": "BUY", "qty": 1, "kind": "LMT", "lmt": 0.5}
bad = [go(send(IB([ME]), o))[0] for o in (OPT, {**BUY, "ref": "saqr:lab-trail:a:in"}, {**BUY, "ref": "saqr:test:drill-2026-12-22-TQQQ:in"}, {**BUY, "sym": "AAPL"}, {**BUY, "sec": "OPT"})]
check(bad == [422] * 5, "٢ لا عقودَ ولا مختبرَ ولا امتحانَ ولا سهمَ من خارج المسار على الأساسيّ", bad)
rows = {k: go(send(IB([ME], **kw), {**BUY, "qty": q})) for k, (kw, q) in {"يكفي": (dict(cash=200.0, settled=200.0), 3), "يفوق": (dict(cash=200.0, settled=200.0), 4), "غيرُ مسوّى": (dict(cash=200.0, settled=60.0), 2),
        "سالب": (dict(cash=-5.0, settled=200.0), 1), "غائب": (dict(cash=200.0, settled=None), 1), "عملةٌ أخرى": (dict(cash=9999.0, settled=9999.0, ccy="SAR"), 1)}.items()}
codes = {k: v[0] for k, v in rows.items()}
check(codes == {"يكفي": 200, "يفوق": 422, "غيرُ مسوّى": 422, "سالب": 422, "غائب": 422, "عملةٌ أخرى": 422} and not re.search(r"\d", rows["يفوق"][1]["error"]),
      "٢ب لا شراءَ فوق النقد المسوّى بالدولار ولو أرسله التطبيق — وما لا تعطيه IBKR لا يُشترى به", codes)
SELL = {**BUY, "ref": "saqr:main:dip-2026-12-23-TQQQ:out", "side": "SELL", "lmt": 50.0}
sold = go(send(IB([ME], cash=0.0, settled=0.0, own=2), SELL))[0], go(send(IB([ME], own=1), SELL))[0]
check(sold == (200, 422), "٢ج والبيعُ لا ينتظر نقداً، ولا يتجاوز ما في الحساب", sold)
# ‏D1133: العقدُ اليوميُّ على الأساسيّ — عقدُ صعودٍ واحدٌ من النقد المسوّى، وسعرُه لكلّ واحدٍ من مئة
CALL = {"sec": "SPR", "acct": "live", "ref": "saqr:main:rg-2026-12-22-C:in", "sym": BR.SPR, "expiry": "20261223", "strike": 727, "low": 726, "right": "P", "side": "BUY", "qty": 1, "kind": "LMT", "lmt": 0.8}
day_ = {k: go(send(IB([ME], cash=c, settled=c), {**CALL, **kw})) for k, (c, kw) in {"عقد": (200.0, {}), "عقدان": (400.0, {"qty": 2}), "كسر": (400.0, {"qty": 0.5}), "كول": (200.0, {"right": "C"}), "نقطتان": (400.0, {"low": 725}), "ثنائيّ": (200.0, {"sec": "BIN", "sym": BR.BIN, "right": "C"}), "نقدٌ لا يكفي": (79.0, {}),
        "امتحان": (200.0, {"ref": "saqr:test:idx-2026-12-22-b:in"}), "بيع": (200.0, {"side": "SELL"}), "لحساب آخر": (200.0, {"acct": "paper"})}.items()}
two = IB([ME], cash=200.0, settled=200.0)


async def both():
    ln = await link(two)
    return [(await BR.route(ln, "POST", "/order", H, json.dumps(o).encode()))[0] for o in (CALL, {**CALL, "ref": "saqr:main:rg-2026-12-22-D:in"}, {**CALL, "ref": "saqr:main:rg-2026-12-22-E:in"}, BUY)]


seq = go(both())
keeps = [go(send(IB([ME], cash=c, settled=c, pair=p), CALL))[0] for c, p in ((180.0, ()), (180.0, ((728, -1), (727, 1))), (179.0, ((728, -1), (727, 1))), (260.0, ((728, -2), (727, 1), (726, 1))), (180.0, ((728, 1), (727, -1))))]   # ‏D1139: ما يحجزه القائمُ ليس نقداً يُشترى به
check({k: v[0] for k, v in day_.items()} == {"عقد": 200, "عقدان": 422, "كسر": 422, "كول": 422, "نقطتان": 422, "ثنائيّ": 422, "نقدٌ لا يكفي": 422, "امتحان": 422, "بيع": 422, "لحساب آخر": 422} and BR.LIVE_SPR == 1 and seq == [200, 200, 422, 422] and keeps == [200, 200, 422, 422, 200],
      "٢د ‏(‏D1133 · ‏D1139) وعقدا XSP معاً أمرٌ واحدٌ بعرض نقطة، بكلفته كاملةً (مئةُ مرّةٍ سعرُه) من النقد المسوّى، والمعلَّقُ منه محسوبٌ مثلَه — والقائمُ يحجز نقطتَه من النقد، والعقدُ اليوميُّ لا يُرسَل", f"{keeps} · { {k: v[0] for k, v in day_.items()} } · {seq}")

# ٣ موافقةُ المالك
et = lambda d, h, m=0: BR.dt.datetime(2026, 12, d, h, m)          # noqa: E731
H3 = 3 * 3600
day = [BR.may_restart(et(*a), up) for a, up in (((22, 10), H3), ((22, 10), H3 - 60), ((22, 17), 9e9), ((22, 1, 59), 9e9), ((22, 2), 9e9), ((26, 12), 9e9), ((27, 19), 9e9))]
env()
pd = BR.may_restart(et(22, 17), 3601), BR.may_restart(et(22, 17), 3500)
env(IBKR_MODE="live", IBKR_ACCT=FP)
wait = go(link(IB([ME], up=False)))
check(day == [True, False, False, False, True, False, False] and pd == (True, False),
      "٣ البوّابةُ لا تطلب موافقةَ المالك آلياً إلا بين 10:00 صباحاً ومنتصف الليل والنصف بالرياض ومرّةً كلَّ ثلاث ساعات — والتجريبيُّ كما كان", f"{day} · {pd}")
check("جوالك" in wait.health()["err"] and wait.health()["connected"] is False, "٣ب وانتظارُ الموافقة يُقال", wait.health()["err"])
env(IBKR_MODE="live")
first = go(link(IB([ME])))
snap = go(first.snapshot())
env(IBKR_MODE="live", IBKR_ACCT=FP)
h1, h2 = first.health(), go(link(IB([ME]))).health()
env(IBKR_MODE="live")
h1 = first.health()
check(h1.get("fp") == FP and "fp" not in h2 and h1["live"] and h1["paper"] is False and h1["readonly"] and snap["paper"] is False and ME not in json.dumps([h1, h2, snap]) and ME[1:] not in FP and len(FP) == 32,
      "٣ج البصمةُ تُقال مرّةً قبل حفظها، ورقمُ الحساب مقنَّعٌ في الحال واللقطة", f"{h1['account']}")

# بوّابةُ خرجت وعادت: لا يتكرّر الطلب — وأوّلُ مرّةٍ وبعد دخولٍ ناجحٍ ومتى ضغط المالكُ «تحديث» في الحال
NIGHT, NOON, HR = et(22, 19), et(22, 12), 3600


def gate(ago=None, press=False, when=NOON):
    for f in (BR.ASKED, BR.NOW):
        BR._drop(f)
    t0 = 1_800_000_000
    if ago is not None:
        Path(BR.ASKED).write_text("1")
        os.utime(BR.ASKED, (t0 - ago, t0 - ago))
    if press:
        Path(BR.NOW).write_text("1")
    return BR.may_login(when, t0)


g = [gate(), gate(when=NIGHT), gate(60), gate(4 * HR), gate(4 * HR, when=NIGHT), gate(60, press=True), gate(60, press=True, when=NIGHT)]
env(IBKR_MODE="live", IBKR_ACCT=FP)
Path(BR.ASKED).write_text("1")
ln = go(link(IB([ME], up=False)))
kept = os.path.exists(BR.ASKED)
go(ln.connect_once())
still = os.path.exists(BR.ASKED)
ln.ib.up = True
go(ln.connect_once())
ln.kill, up0, BR.uptime_s = (lambda: None), BR.uptime_s, (lambda: 9e9)
rc = go(BR.route(ln, "POST", "/reconnect", H))[0]
BR.uptime_s = up0
check(g == [True, True, False, True, False, True, True] and kept and still and not os.path.exists(BR.ASKED) and rc == 202 and BR._drop(BR.NOW),
      "٣د طلبُ موافقةٍ لم يُجب عنه لا يتكرّر قبل ثلاث ساعاتٍ ولا ليلاً، و«تحديث» يطلبه في الحال، والدخولُ الناجحُ يمحو الانتظار", f"{g} · {rc}")

# ٤ التشغيل
st = rd("docker/ibgw/start.sh")
blk = st[st.index('MODE="${IBKR_MODE:-paper}"'):st.index('USER_ID=""')]


def start(**kw):
    r = subprocess.run(["bash", "-c", blk + '\necho "$MODE $RO"'], capture_output=True, text=True, env={"PATH": "/usr/bin:/bin", **kw})
    return r.stdout.strip().split("\n")[-1] if r.returncode == 0 else r.returncode


runs = [start(), start(IBKR_READONLY="no"), start(IBKR_MODE="live", IBKR_READONLY="no"), start(IBKR_MODE="live", IBKR_LIVE_ORDERS="yes"), start(IBKR_MODE="live", IBKR_ACCT=FP),
        start(IBKR_MODE="live", IBKR_LIVE_ORDERS="yes", IBKR_ACCT=FP), start(IBKR_MODE="both"), start(IBKR_MODE="live", IBKR_LIVE_ORDERS="ask"), start(IBKR_LIVE_ORDERS="ask")]
check(runs == ["paper yes", "paper no", "live yes", "live yes", "live yes", "live no", 64, "live no", "paper yes"] and "TradingMode=${MODE}" in st and '--mode="$MODE"' in st and "ReadOnlyApi=${RO}" in st
      and st.index("bridge.py; echo") < st.index('if [ "$MODE" = live ]; then python3 /opt/bridge/bridge.py login-gate; fi') < st.index("exec /opt/ibc/scripts/ibcstart.sh"),
      "٤ البوّابةُ نفسُها تقوم للقراءة في الأساسيّ حتى يجتمع القرارُ والبصمة، ووضعٌ مجهولٌ لا يقوم", runs)

# ٥ مهمّةُ الربط كاملةً — دوكر بديل
SIM = Path(tempfile.mkdtemp(prefix="sp_d1101w_"))
BIN = SIM / "bin"
BIN.mkdir()
(BIN / "docker").write_text(r'''#!/usr/bin/env python3
import json, os, sys
sim, a = os.environ["SIM"], sys.argv[1:]
s = " ".join(a)
open(sim + "/calls", "a").write(s[:160] + "\n")
st = json.load(open(sim + "/state.json"))
env = dict(l.split("=", 1) for l in open(".env").read().splitlines() if "=" in l)
if a[0] == "logs":
    print("2026 IBC: Login as " + st["user"] + " · Trader U1234567"); print(st.get("log", ""))
elif a[:2] == ["ps", "-q"]:
    print("abc")
elif a[:2] == ["compose", "up"] and "ibgw" in a:
    json.dump(env, open(sim + "/gw.json", "w"))                   # الحاويةُ على بيئة قيامها، لا على ما كُتب في .env بعدها
    open(sim + "/ups", "a").write(env.get("IBKR_MODE", "-") + ":" + env.get("IBKR_LIVE_ORDERS", "-") + ":" + ("acct" if env.get("IBKR_ACCT") else "none") + ":" + open(".ibkr/creds").read().split("\n")[0] + "\n")
elif a[0] == "exec":
    if os.path.exists(sim + "/gw.json"):
        env = json.load(open(sim + "/gw.json"))
    live = env.get("IBKR_MODE") == "live"
    if "ibkr_ready.py" in s:
        print("ready?"); sys.exit(st["ready"])
    if "/health" in s:
        ok = st["up"] if live else True
        d = {"connected": ok, "paper": ok and not live, "live": live, "account": ("U1•••67" if live else "DU•••67") if ok else None, "readonly": env.get("IBKR_LIVE_ORDERS") != "yes" if live else False, "err": None}
        if ok and live and not env.get("IBKR_ACCT"):
            d["fp"] = "f" * 32
        print(json.dumps(d))
    elif "/snapshot" in s:
        print(json.dumps({"account": "DU•••67", "paper": True, "ccy": "USD", "summary": {"NetLiquidation": 512.4}}))
    elif "python3 -" in s:
        print("CHECK" if "ibkr" in sys.stdin.read() else "?"); sys.exit(st.get("check", 0))
''')
for n, body in {"free": "echo 'Mem: 2000'", "df": "echo '/dev 10G'", "sleep": ":"}.items():
    (BIN / n).write_text(f"#!/bin/sh\n{body}\n")
for f in BIN.iterdir():
    f.chmod(0o755)
W = SIM / "app"
(W / "scripts/ops").mkdir(parents=True)
for f in ("scripts/ops/ibkr_setup.sh", "scripts/ops/ibkr_live_check.py", "docker-compose.yml"):
    shutil.copy(ROOT / f, W / f)
(W / "scripts/ops/mem_gate.sh").write_text("exit 0\n")
SEC = {"IBKR_PAPER_USER": "demoUser7", "IBKR_PAPER_PASS": "demoPass7!", "IBKR_LIVE_USER": "realUser9", "IBKR_LIVE_PASS": "realPass9!"}


def reset(env_="X=1\nIBKR_BRIDGE_TOKEN=abc\nCOMPOSE_PROFILES=ibkr\n", creds="IBKR_USER=demoUser7\nIBKR_PASS=demoPass7!\n"):
    shutil.rmtree(W / ".ibkr", ignore_errors=True)
    (W / ".ibkr").mkdir()
    (W / ".ibkr/creds").write_text(creds)
    (W / ".env").write_text(env_)


def state():
    e = dict(x.split("=", 1) for x in (W / ".env").read_text().splitlines() if "=" in x)
    return e.get("IBKR_MODE"), e.get("IBKR_LIVE_ORDERS"), bool(e.get("IBKR_ACCT")), (W / ".ibkr/creds").read_text().split("\n")[0][10:]


def setup(mode, secrets=SEC, **kw):
    (SIM / "state.json").write_text(json.dumps({"ready": 0, "up": True, "user": "REALUSER9", **kw}))
    for n in ("calls", "ups"):
        (SIM / n).write_text("")
    r = subprocess.run(["bash", "scripts/ops/ibkr_setup.sh", mode], cwd=W, capture_output=True, text=True, timeout=120,
                       env={"PATH": f"{BIN}:{os.environ['PATH']}", "SIM": str(SIM), "HOME": str(SIM), "IBGW_WAIT_S": "0", **secrets})
    return r.returncode, r.stdout + r.stderr, (SIM / "ups").read_text().split()


reset()
before = (W / ".env").read_text(), (W / ".ibkr/creds").read_text()
no1 = setup("live", {k: v for k, v in SEC.items() if "PAPER" in k})
no2 = setup("live", ready=1)
no3, no4 = setup("live-orders"), setup("live-readonly")
same = ((W / ".env").read_text(), (W / ".ibkr/creds").read_text()) == before
check([x[0] for x in (no1, no2, no3, no4)] == [1] * 4 and same and not any(x[2] for x in (no1, no2, no3, no4)) and "سرّا الحساب الأساسيّ" in no1[1] and "لا يُبدَّل الحسابُ" in no2[1],
      "٥ بلا سرَّيه، أو قبل أن يجوز التبديل، أو بأوامرَ قبل الربط: لا يتغيّر شيءٌ ولا تُعاد البوّابة")
late = setup("live", up=False)
s1 = state()
wrong = setup("live", up=False, log="Unrecognized Username or Password")
hs = sum("/health" in x for x in (SIM / "calls").read_text().split("\n"))
check(late[0] == wrong[0] == 1 and s1 == state() == (None, None, False, "demoUser7") and late[2] == ["live:no:none:IBKR_USER=realUser9", "-:-:none:IBKR_USER=demoUser7"] and hs == 1
      and "realPass9!" not in (W / ".ibkr/creds").read_text() and "كما كانت" in late[1],
      "٥ب أوّلُ دخولٍ لم يكتمل يعيد التجريبيَّ ببياناته كما كان — وكلمةٌ خاطئةٌ لا تُجرَّب إلا مرّة", f"{s1} · {hs}")
a1 = setup("live")
s2 = state()
a2 = setup("live-orders")
s3 = state()
a3 = setup("live-readonly")
s4 = state()
a4 = setup("live-orders", up=False)
a5 = setup("live-orders", check=1)
a6 = setup("link", ready=1)
s5 = state()
a7 = setup("link")
s6 = state()
check((a1[0], s2) == (0, ("live", "no", True, "realUser9")) and "قراءةٌ فقط: نعم" in a1[1] and (a2[0], s3) == (0, ("live", "yes", True, "realUser9")) and "CHECK" in a2[1] and "قراءةٌ فقط: لا" in a2[1]
      and (a3[0], s4) == (0, ("live", "no", True, "realUser9")) and "CHECK" not in a3[1],
      "٥ج الدخولُ قراءةً وحفظُ البصمة، ثمّ الأوامرُ بقرارٍ مستقلٍّ ومعها سؤالُ الصلاحية، ثمّ القراءةُ متى أراد", f"{s2} · {s3} · {s4}")
check(a4[0] == a5[0] == 1 and "جوال" in a4[1] and a6[0] == 1 and s5[0] == "live" and (a7[0], s6) == (0, ("paper", "no", True, "demoUser7")),
      "٥د دخولٌ فات بعد الربط يُقال ما يُفعل، والعودةُ إلى التجريبيّ لا تكون ولصقر سهمٌ في الأساسيّ", f"{s6}")
out = "\n".join(x[1] for x in (no1, no2, no3, no4, late, wrong, a1, a2, a3, a4, a5, a6, a7))
left = [p.name for p in (W / ".ibkr").iterdir() if "realPass9!" in p.read_text()]
leak = [w for w in ("realUser9", "realPass9!", "demoUser7", "demoPass7!", "U1234567", "f" * 32, "U1•••67") if w.lower() in out.lower()]
check(not leak and not left and not re.search(r"\d[\d,]*\.\d", "\n".join(x[1] for x in (a1, a2, a3, a4, a5))), "٥ه لا اسمَ ولا كلمةَ ولا بصمةَ ولا مبلغَ من الأساسيّ في السجلّ، ولا نسخةَ من كلمته بعد العودة", leak or left)
READY = mod("sp_ready", "scripts/ops/ibkr_ready.py")
full = {"clean": 30, "nights": [1] * 5, "done": True}
held = {"positions": [{"bk": {"state": "held"}}]}
why = [READY.reasons(*x, True, True) for x in (("live", {}, full), ("live", {}, {"clean": 29, "nights": [1] * 5}), ("live", {}, {}), ("live", held, full), ("live", {"dip_q": {"side": "BUY"}}, full), ("paper", held, {}), ("paper", {}, {}),
                                   ("live", {"closed": [{"bk": {"state": "closing"}}]}, full), ("live", {"closed": [{"bk": {"state": "closed"}}]}, full))]
check([bool(x) for x in why] == [False, True, True, True, True, True, False, True, False] and why[1] == ["امتحانُ العقد اليوميّ 29 من 30 في 5 من 5 ليالٍ"], "٥و لا يُربط الأساسيُّ قبل ثلاثين عمليّةً من العقد اليوميّ بلا خطأ (‏D1133)، ولا يُبدَّل حسابٌ وفيه لصقر سهمٌ أو أمر", why[1])
from app.services import broker_drill as BS          # noqa: E402
from app.services import broker_drill_idx as BD      # noqa: E402
import contextlib                                    # noqa: E402
import io                                            # noqa: E402


def ready(idx, shares):
    BD.save({**BD.load(), **idx})
    READY._write("live_word", {})                                # ‏D1158: والكلمةُ والمراجعةُ حاضرتان — فالمقيسُ هنا الامتحانان
    READY._write("live_review", {"done": idx.get("done", "2026-12-31")})
    BS.save({**BS.load(), **shares})
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = READY.main("live")
    return rc, buf.getvalue().strip()


r0, r1, r2 = ready({"clean": 4, "nights": ["2026-12-23"]}, {"clean": 10, "done": "2026-12-20"}), ready({"clean": 30, "nights": ["1", "2", "3", "4", "5"], "done": "2026-12-31"}, {"clean": 6, "done": None, "hold": {"TQQQ": {}}}), ready({}, {"clean": 10, "done": "2027-01-07", "hold": {}})
check(r0[0] == 1 and "امتحانُ العقد اليوميّ 4 من 30 في 1 من 5 ليالٍ" in r0[1] and r1[0] == r2[0] == 0 and "امتحانُ مزاد الأسهم 6 من 10" in r1[1] and "الارتداد" in r1[1] and "مزاد" not in r2[1],
      "٥ز والامتحانُ امتحانُ العقد اليوميّ: اكتمالُ امتحان الأسهم وحده لا يفتح الربط، ونقصُه لا يمنعه ويُقال ما ينتظره", [r0, r1, r2])

# ٦ مهامُّ الخادم
ops = rd(".github/workflows/ops.yml")
sec = re.findall(r"^\s*(IBKR_LIVE_\w+):\s*\$\{\{\s*(.+?)\s*\}\}\s*$", ops, re.M)
check(len(sec) == 2 and all(f"inputs.task == 'ibkr_setup' && (inputs.probe_name == 'live' || inputs.probe_name == 'live-ask') && secrets.{k} || ''" == v for k, v in sec) and ops.count("secrets.IBKR_LIVE_") == 2,
      "٦ سرّا الأساسيّ لا يصلان إلا خطوةَ ربطه وسؤالِه (‏D1151) وحدهما", [k for k, _ in sec])
i = ops.index('          # ‏D1101: ومتى رُبط الحسابُ الأساسيّ لا يخرج')
blk = re.sub(r"^ {10}", "", ops[i:ops.index("          set -u\n", i)], flags=re.M)
(W / "job.sh").write_text(blk + "\necho 'النقد 867.42$ · مراكز 2 · +4.3% · 2026-12-22 16:01 · رأسُ المال 1000'\nexit 3\n")
shutil.copy(ROOT / "scripts/ops/mask_money.py", W / "scripts/ops/mask_money.py")


def job(task):
    r = subprocess.run(["bash", "-e", str(W / "job.sh")], cwd=W, capture_output=True, text=True, env={"PATH": os.environ["PATH"], "T": task})
    return r.returncode, r.stdout.strip()


p0 = job("probe")
(W / ".env").write_text("IBKR_MODE=live\n")
p1, p2 = job("probe"), job("ibkr_measure")
check(p0[0] == p1[0] == p2[0] == 3 and "867.42$" in p0[1] and "867.42$" in p2[1] and p1[1] == "النقد •••$ · مراكز 2 · +4.3% · 2026-12-22 16:01 · رأسُ المال •••",
      "٦ب والأساسيُّ مربوطٌ يُحجب كلُّ مبلغٍ من سجلّ كلِّ مهمّة — وتبقى النِّسبُ والعدُّ والتاريخُ وحالُ الانتهاء", p1[1])
MM = mod("sp_mask", "scripts/ops/mask_money.py")
pairs = {'{"cash":867.42,"qty":2}': '{"cash":•••,"qty":2}', "شراء 2 أسهم بسعر 54.19": "شراء ••• أسهم بسعر •••", "على 50$ أو $50": "على •••$ أو $•••", "1,046 دولار": "••• دولار", "إيداع ae15bbe7 · D1098 · 91%": "إيداع ae15bbe7 · D1098 · 91%"}
check(all(MM.mask(k) == v for k, v in pairs.items()), "٦ج الحجبُ يمسك المبلغَ بأيّ صيغة", [MM.mask(k) for k in pairs if MM.mask(k) != pairs[k]] or "")

# ٧ سؤالٌ بلا أمر
LC = mod("sp_livecheck", "scripts/ops/ibkr_live_check.py")
src = rd("scripts/ops/ibkr_live_check.py")


TODAY = LC.dt.datetime.now(LC.dt.timezone.utc).date()
EXP = (TODAY + LC.dt.timedelta(days=2)).strftime("%Y%m%d")         # وغداً عطلةٌ لا أجلَ له
ASKED: list = []


def ask(fee, reject=None, ccy="USD", but=(), say={}, per=False):
    class Ev(list):
        def __iadd__(self, f):
            self.append(f)
            return self

    class I:
        def __init__(self):
            self.errorEvent = Ev()

        async def connectAsync(self, *a, **k): ...

        async def accountSummaryAsync(self, acct=""):
            return [] if ccy is None else [NS(account=ME, tag="SettledCash", value="200.55", currency=ccy), NS(account=ME, tag="NetLiquidation", value="200.55", currency=ccy)]

        async def reqContractDetailsAsync(self, c):
            if getattr(c, "secType", "") == "OPT":                # ‏D1139: سلّمُ بوت XSP لأجلٍ واحد غيرُ مرتَّب، وفيه درجةٌ بلا جارتها
                ASKED.append(c.lastTradeDateOrContractMonth)
                if c.lastTradeDateOrContractMonth != EXP:
                    for f in self.errorEvent:                     # ‏D1152: كما يردّ IBKR على يومٍ بلا عقود
                        f(1, 200, "No security definition has been found for the request")
                    return []
                return [NS(contract=NS(**{**vars(c), "strike": k, "conId": int(k) + 1000 * (c.right == "C")})) for k in (727.0, 720.0, 726.0, 728.0)]
            return [NS(contract=c)]

        async def reqHistoricalDataAsync(self, c, *a):
            return [NS(close=54.0 if c.symbol == "TQQQ" else 123.0)]

        async def whatIfOrderAsync(self, c, o):
            ASKED.append((c.symbol, c.secType if hasattr(c, "comboLegs") else "", [(x.conId, x.action) for x in getattr(c, "comboLegs", [])], o.lmtPrice < 0, o.action, o.totalQuantity, o.orderType, o.tif))
            kind = "one" if not hasattr(c, "comboLegs") else "call" if c.comboLegs[0].conId > 1000 else "put"
            if c.symbol in (reject if isinstance(reject, tuple) else (reject,)) and kind not in but:
                for f in self.errorEvent:
                    f(1, 201, say.get(c.symbol, "Order rejected - reason: No trading permission. Settled cash 200.55 USD"))
                return NS(status="", commission=None, minCommission=None)
            return NS(status="PreSubmitted", commission=1.7976931348623157e308, minCommission=fee * o.totalQuantity if per else fee)

        def disconnect(self): ...
    fake.IB = I
    import contextlib
    import io
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = asyncio.run(LC.main())
    return rc, buf.getvalue()


t, asked_ = ask(2.29), list(ASKED)
twice = ask(4.58)                                                  # ‏D1143: ولو حُسبت لكلّ عقدٍ من العقدين لوقف الفتحُ
cheap, f_, n, x_, sar, mute = ask(0.35), ask(4.7), ask(2.29, "UPRO"), ask(2.29, "XSP"), ask(2.29, ccy="SAR"), ask(None)
bare = ask(2.29, ccy=None)
check(cheap[1].count("كما حُسبت أو أقلّ — صغيرةٌ كالتجريبيّ") == 2 and "صغيرةٌ" not in t[1] + mute[1], "٧ ويقول أصغيرةٌ عمولةُ السهم كالتجريبيّ — بها يعمل الارتدادُ في الأساسيّ من 250$ (‏H278)")
from app.services import saqr_range as RG, saqr_spread as SS_  # noqa: E402

check(t[0] == cheap[0] == 0 and t[1].count("كما حُسبت") == 3 and "✘" not in t[1] + cheap[1] and f_[0] == 1 and "✘ عمولةُ هذا الأمر أعلى" in f_[1] and x_[0] == 1 and "✘ العقدان" in x_[1] and twice[0] == 1 and "✘ عمولةُ هذا الأمر أعلى" in twice[1] and "permission" in x_[1]
      and sar[0] == 1 and "ليست الدولار" in sar[1] and mute[0] == 0 and "لم تُعرف عمولةُ" in mute[1] and not any(re.search(r"200|2\.29|4\.7|4\.58|0\.35", y[1]) for y in (t, cheap, f_, n, x_, sar, mute)) and "placeOrder" not in src
      and (LC.FEE, LC.PAIR_FEE) == (RG.MAIN_FEE, SS_.MAIN_FEE),
      "٧ قبل أوّل إشارة: هل العملةُ الدولار، وهل يقبل الحسابُ العقدين معاً، وهل عمولتُهما كما حُسبت (‏D1133 · ‏D1139) — بلا أمرٍ ولا رقمٍ من الحساب", x_[1].replace("\n", " ⏎ "))
check(n[0] == 0 and "• UPRO: لا يقبله" in n[1] and "✔ TQQQ" in n[1] and asked_[:2] == [(TODAY + LC.dt.timedelta(days=1)).strftime("%Y%m%d"), EXP] and asked_[2] == ("XSP", "BAG", [(727, "BUY"), (728, "SELL")], True, "BUY", 1, "LMT", "DAY") and [(y[0], y[6]) for y in asked_[3:]] == [("TQQQ", "LOC"), ("UPRO", "LOC")],
      "٧ب والمسؤولُ عنه بوتا XSP المتجاوران لأقرب جلسةٍ بعد اليوم (يُباع الأعلى)، ونقصُ صلاحية صندوقٍ يُقال ولا يمنع البداية — الارتدادُ لا يعمل قبل 400$", asked_[2])
check("No security definition" not in x_[1] and "permission" in x_[1] and bare[0] == 1 and "لم يذكر الحسابُ عملةَ نقده" in bare[1] and "ليست الدولار" not in bare[1],
      "٧ج سببُ الرفض المطبوع ردُّ الحساب نفسِه لا أيّامُ البحث بلا عقود، وحسابٌ لم يذكر عملتَه لا يُقال إنّها غيرُ الدولار (‏D1152)", bare[1].splitlines()[0])
# ٧د ‏D1187 (المالك 2026-12-26: «لم تحاول أن تختبره بنفسك»): رُفض العقدان ⇒ يُسأل عمّا دونهما فيُعرف الناقص — ولا يُسأل شيءٌ منه وهما مقبولان
ASKED.clear()
lv = {n: ask(2.29, "XSP", but=b) for n, b in (("كول", ("one", "call")), ("واحد", ("one",)), ("لا شيء", ()))}
sub = [y for y in ASKED if isinstance(y, tuple) and y[0] == "XSP"][:3]
check(all(y[0] == 1 and "✘ العقدان" in y[1] for y in lv.values()) and "ينقصه الثالثُ من مستويات الخيارات" in lv["كول"][1] and "تُراجَع درجةُ صلاحية الخيارات" in lv["واحد"][1] and "صلاحيةُ الخيارات غيرُ مفعَّلة" in lv["لا شيء"][1]
      and [(y[1], y[2], y[3]) for y in sub] == [("BAG", [(727, "BUY"), (728, "SELL")], True), ("", [], False), ("BAG", [(1727, "BUY"), (1728, "SELL")], False)] and "عقدا الكول" not in t[1] and not any(re.search(r"200\.55|2\.29", y[1]) for y in lv.values())
      and all("• شراءُ عقد الغد اليوميّ وحدَه: يقبله الحساب · وعمولتُه كما حُسبت أو أقلّ" in y[1] for y in lv.values()) and [y[1:] for y in ASKED if isinstance(y, tuple) and y[0] == "XSPBW"] == [("", [], False, "BUY", n_, "LMT", "DAY") for n_ in (1, 6)] * 3 and "عقد الغد" not in t[1],
      "٧د رفضُ العقدين يُتبع بما يسمّي الناقص: شراءُ عقدٍ واحد، ثمّ عقدا الكول بالربح والخسارة أنفسِهما (‏D1187) — ثمّ عقدُ الغد اليوميُّ وحدَه (‏D1205)", {n: y[1].split("← ")[-1].splitlines()[0][:60] for n, y in lv.items()})

# ٧هـ سؤالُ 2026-12-29 بإذن المالك: رُدّ عقدُ الغد لخلوّ الحساب أم لصلاحيته؟ وعمولتُه صغيرةٌ أم كبيرة، للأمر أم للعقد؟ — كلماتٌ لا أرقام
no_ = "No margin allowed. Cash 200.55 USD"
q_ = {"خالٍ": ask(2.29, ("XSP", "XSPBW", "TQQQ", "UPRO"), say=dict.fromkeys(("XSPBW", "TQQQ", "UPRO"), no_)), "صلاحية": ask(2.29, ("XSP", "XSPBW", "TQQQ"), say={"TQQQ": no_}), "سهمٌ يُقبل": ask(2.29, ("XSP", "XSPBW")),
      "صغيرة": ask(0.35, "XSP"), "لكلّ عقد": ask(0.35, "XSP", per=True), "أعلى": ask(4.7, "XSP")}
want_ = {"خالٍ": "المانعُ خلوُّ الحساب من الرصيد لا صلاحيةُ عقد الغد", "صلاحية": "رُدّ عقدُ الغد بغير ما رُدّ به السهمُ العاديّ", "سهمٌ يُقبل": "← قُبل السهمُ العاديُّ ورُدّ عقدُ الغد", "صغيرة": "صغيرةٌ كالتجريبيّ\n• وعمولةُ عقد الغد للأمر كلِّه", "لكلّ عقد": "• وعمولةُ عقد الغد تزيد بعدد العقود", "أعلى": "وعمولتُه أعلى ممّا حُسبت\n"}
check(all(want_[k] in y[1] and sum(w in y[1] for w in want_.values()) == 1 for k, y in q_.items()) and not any(re.search(r"\d", re.sub("S&P 500|[(]201,", "", y[1])) for y in q_.values()),
      "٧هـ وعقدُ الغد: يُفصل خلوُّ الحساب من الصلاحية بسهمٍ عاديٍّ شاهدٍ عليه، وعمولتُه بالكلمات (صغيرةٌ أو كما حُسبت أو أعلى، وللأمر أو للعقد) — بلا رقمٍ واحد", {k: [w for w in want_ if want_[w] in y[1]] for k, y in q_.items()})

# ٨ التطبيق
from app.core.config import settings          # noqa: E402
from app.services import broker_ibkr as BK    # noqa: E402

defaults = type(settings).model_fields["IBKR_MODE"].default, type(settings).model_fields["IBKR_LIVE_ORDERS"].default
settings.IBKR_BRIDGE_TOKEN = "t0k"


def app(mode, body, orders="no"):
    settings.IBKR_MODE, settings.IBKR_LIVE_ORDERS = mode, orders

    async def get(path, timeout):
        return dict(body), None
    BK._get = get
    return asyncio.run(BK.view())


L = {"connected": True, "paper": False, "live": True, "account": "U1•••67", "fp": FP, "readonly": True, "summary": {}}
D = {"connected": True, "paper": True, "live": False, "account": "DU•••67", "readonly": False, "summary": {}}
v = [app("live", L), app("live", D), app("paper", L), app("paper", D)]
dc = rd("docker-compose.yml")
check(defaults == ("paper", "no") and [x["connected"] for x in v] == [True, False, False, True] and "fp" not in v[0]["health"] and v[1]["snapshot"] is None and v[2]["snapshot"] is None
      and all(x in dc for x in ("IBKR_MODE=${IBKR_MODE:-paper}", "IBKR_LIVE_ORDERS=${IBKR_LIVE_ORDERS:-no}", "IBKR_ACCT=${IBKR_ACCT:-}")),
      "٨ الأصلُ تجريبيٌّ وبلا أوامر، والتطبيقُ لا يقبل حساباً مكانَ الآخر، والبصمةُ لا تصل إلى الشاشة", [x["connected"] for x in v])
print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)

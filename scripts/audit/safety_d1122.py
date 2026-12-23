#!/usr/bin/env python3
"""‏D1122 — مفتاحا الأمان لحساب الوسيط (المالك 2026-12-23: «ضع خيارَ أمانٍ سويتش لفكّ الربط عندما أدخل بنفسي أو سويتش لوقف الأوامر ذاتية القيادة للحساب»).

  ١ الفكُّ في البوّابة: يُكتب ثمّ تخرج الجلسة، ولا أمرَ ولا إعادةَ اتّصالٍ بعده، ويبقى بعد إعادة الحاوية   ٢ والبوّابةُ لا تدخل الحسابَ حتى يعيده المالك، في الوضعين
  ٣ الإعادةُ بلا إعادة حاوية، وفي الأساسيّ يُطلب الدخولُ في الحال   ٤ في التطبيق: يُلغى الشراءُ المعلّق، ولا شراءَ ولا بيعَ إلى الحساب، ويُقال السبب   ٥ ولا يُقال «مفصول» ما لم تؤكّده البوّابة
  ٦ ويُذكَّر المالكُ مرّةً في الجلسة، ويُعاد الفكُّ إن فقدته البوّابة   ٧ ومحفظةُ التجارب لا يمسّها   ٨ والمجلّدُ محفوظٌ في دوكر، والمسارُ للمالك وحده
"""
import asyncio
import datetime as dt
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import time

TMP = tempfile.mkdtemp(prefix="sp_d1122_")
os.environ["LASTGOOD_PATH"] = os.path.join(TMP, "l.json")
os.environ["SP_STATE_DIR"] = TMP
os.environ.update(IBGW_HOLD=os.path.join(TMP, "gw", "hold"), IBGW_NOW=os.path.join(TMP, "now"), IBGW_ASKED=os.path.join(TMP, "asked"), IBKR_BRIDGE_TOKEN="t0k", IBKR_READONLY="no", IBKR_MODE="paper")
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [os.path.join(ROOT, "backend")]
spec = importlib.util.spec_from_file_location("bridge", os.path.join(ROOT, "docker", "ibgw", "bridge.py"))
BR = importlib.util.module_from_spec(spec)
spec.loader.exec_module(BR)
rd = lambda p: open(os.path.join(ROOT, p), encoding="utf-8").read()      # noqa: E731
fail = 0


def check(ok, name, got=""):
    global fail
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f" — {str(got)[:500]}"))
    fail |= not ok


class IB:
    def __init__(self):
        self.on, self.dials = True, 0

    def isConnected(self):
        return self.on

    async def connectAsync(self, *a, **k):
        self.dials += 1

    def disconnect(self):
        self.on = False


H = {"x-bridge-token": "t0k"}
ask = lambda ln, path, b=None, h=H: BR.route(ln, "POST" if b is not None else "GET", path, h, json.dumps(b or {}).encode())      # noqa: E731
ORDER = {"sec": "STK", "acct": "paper", "sym": "TQQQ", "ref": "saqr:main:x:in", "side": "BUY", "qty": 1, "kind": "LMT", "lmt": 50.0}


async def bridge():
    r, ln, kills = {}, BR.Link(IB()), []
    ln.accts, ln.kill = ["DU1234567"], lambda: kills.append(BR.freed_at())
    r["before"] = (await ask(ln, "/health"))[1]
    r["noauth"] = (await ask(ln, "/hold", {"on": True}, {}))[0]
    r["bad"] = [(await ask(ln, "/hold", x))[0] for x in ({}, {"on": "yes"}, {"on": 1})]
    r["off"] = await ask(ln, "/hold", {"on": True})
    await asyncio.sleep(1.1)
    r["again"] = await ask(ln, "/hold", {"on": True})
    await asyncio.sleep(1.1)
    r["kills"] = list(kills)
    r["health"], r["order"], r["re"], r["snap"] = (await ask(ln, "/health"))[1], await ask(ln, "/order", ORDER), await ask(ln, "/reconnect", {}), (await ask(ln, "/snapshot"))[0]
    ln.ib.on = False
    k = asyncio.ensure_future(ln.keep())
    await asyncio.sleep(.2)
    r["dials"] = ln.ib.dials
    ln.bad_since = 1.0
    r["watch"] = await ln.watch_step(time.time(), dt.datetime(2026, 12, 22, 12, 0), 9e9)
    r["kills2"] = len(kills)
    k.cancel()
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    gate = subprocess.Popen([sys.executable, os.path.join(ROOT, "docker", "ibgw", "bridge.py"), "hold-gate"], env=env)
    await asyncio.sleep(1.2)
    r["waits"] = gate.poll()
    os.environ["IBKR_MODE"] = "live"
    r["on"], r["now"] = await ask(ln, "/hold", {"on": False}), os.path.exists(BR.NOW)
    os.environ["IBKR_MODE"] = "paper"
    r["opens"] = await asyncio.get_running_loop().run_in_executor(None, lambda: gate.wait(6))
    r["kills3"], ln.ib.on = len(kills), True
    r["after"] = (await ask(ln, "/health"))[1]
    return r
B = asyncio.run(bridge())
at = B["off"][1]["held"]
check(B["before"]["held"] is None and B["before"]["connected"] and B["noauth"] == 401 and B["bad"] == [400] * 3 and B["off"][0] == 200 and dt.datetime.fromisoformat(at) and B["kills"] == [at] and B["again"][1]["held"] == at
      and B["health"]["connected"] is False and B["health"]["held"] == at and B["order"][0] == B["re"][0] == 409 and "مفصول" in B["order"][1]["error"] and B["snap"] == 503,
      "١ الفكُّ يُكتب ثمّ تخرج الجلسةُ مرّةً واحدة، وبعده لا أمرَ ولا إعادةَ اتّصالٍ بالزرّ", {k: B[k] for k in ("bad", "off", "kills", "order", "re")})
st_sh = rd("docker/ibgw/start.sh")
check(B["dials"] == 0 and B["watch"] == "held" and B["kills2"] == 1 and B["waits"] is None and st_sh.index("bridge.py; echo") < st_sh.index("\npython3 /opt/bridge/bridge.py hold-gate\n") < st_sh.index("login-gate; fi") < st_sh.index("exec /opt/ibc/"),
      "٢ والبوّابةُ تنتظر قبل الدخول في الوضعين، والوسيطُ والحارسُ لا يعيدان شيئاً", {k: B[k] for k in ("dials", "watch", "kills2", "waits")})
check(B["on"] == (200, {"held": None}) and B["opens"] == 0 and B["now"] and B["kills3"] == 1 and B["after"]["held"] is None and B["after"]["connected"], "٣ والإعادةُ تفتحها بلا إعادة حاوية، وفي الأساسيّ يُطلب الدخولُ في الحال", {k: B[k] for k in ("on", "opens", "now", "kills3")})

from app.core.config import settings                                       # noqa: E402
from app.services import advisor_memory as AM, broker_drill as BD, broker_ibkr as BK, broker_mirror as BM, saqr_rebound as RB, saqr_trader as T  # noqa: E402
settings.IBKR_BRIDGE_TOKEN, settings.IBKR_MODE = "t0k", "paper"
CALLS, SENT, GW = [], [], {"held": None, "up": True}


async def post(path, payload, timeout=30.0):
    CALLS.append((path, payload))
    if not GW["up"]:
        return None, "تعذّر الوصولُ إلى وسيط IBKR"
    if path == "/hold":
        GW["held"] = "2026-12-23T15:00:00+00:00" if payload["on"] else None
        return {"held": GW["held"]}, None
    return {"cancelled": 1}, None


async def get(path, timeout):
    return {"connected": not GW["held"], "held": GW["held"], "paper": True, "account": "DU•••11"}, None


async def notify(title, lines, *a, **k):
    SENT.append((title, lines))
BK._post, BK._get, AM.notify, BD.halted = post, get, notify, lambda: None
NOW = dt.datetime(2026, 12, 23, 16, 0, tzinfo=dt.timezone.utc)
T._now = lambda: NOW


def link(on):
    T._LOCK = asyncio.Lock()
    try:
        return asyncio.run(BM.link(on))
    except ValueError as e:
        return str(e)


st = T.fresh(1000.0, True, "us")
st["dip_q"] = {"ref": "saqr:main:dip:in", "side": "BUY", "fund": "TQQQ", "qty": 3, "date": "2026-12-23", "bk": {"state": "sent"}}
T.save(st)
lab = T.fresh(200.0, True, "lab")
T.save(lab)
GW["up"] = False
no = link(False)
s0 = T.load("us")
check(isinstance(no, str) and "لم يُفصل الربط" in no and not BM.held(s0) and BM.channel(s0, "BUY") == "broker", "٥ بوّابةٌ لا تجيب ⇐ يُقال إنّه لم يُفصل، والحالُ كما كانت", no)
GW["up"], CALLS[:] = True, []
yes = link(False)
s1 = T.load("us")
pos = {"bk": {"state": "open"}}
m = {}
asyncio.run(RB._queue(s1, T, m, {"side": "SELL", "fund": "TQQQ", "kind": "sell", "date": "2026-12-23"}, pos))
paths = [c[0] for c in CALLS]
check(isinstance(yes, list) and paths.index("/cancel") < paths.index("/hold") and any(c[1].get("prefix") == "saqr:main:dip:in" for c in CALLS if c[0] == "/cancel") and s1["dip_q"]["halted"] and BM.held(s1)
      and BM.channel(s1, "BUY") == BM.channel(s1, "SELL", pos) == "held" and not BM.enabled(s1) and m["do"] == "blocked" and "مفصول بطلبك" in m["why"] and "/order" not in paths and T.view("us")["sleeves"]["held"] and not T.view("us")["sleeves"]["on"]
      and link(False) == [], "٤ يُلغى الشراءُ المعلّقُ ثمّ يُفصل الربط، ولا شراءَ ولا بيعَ إلى الحساب، والسببُ مقول", [yes, paths, m])
GW["held"], CALLS[:], SENT[:] = None, [], []
s2 = T.load("us")
for h in (13, 16, 17, 18):
    asyncio.run(BM.waiting(s2, dt.datetime(2026, 12, 23, h, 0, tzinfo=dt.timezone.utc)))
check([c for c in CALLS if c[0] == "/hold"] == [("/hold", {"on": True})] and len(SENT) == 1 and "مفصول بطلبك" in SENT[0][1][0], "٦ يُعاد الفكُّ إن فقدته البوّابة، ويُذكَّر المالكُ مرّةً في الجلسة وهي مفتوحة", [CALLS, SENT])
l2 = T.load("lab")
check(not BM.held(l2) and BM.channel(l2, "BUY") == "ledger" and l2["capital"] == 200.0, "٧ ومحفظةُ التجارب تعمل كما هي")
T.save(s2)
back = link(True)
s3 = T.load("us")
check(isinstance(back, list) and "أعاد المالك" in back[0] and not BM.held(s3) and BM.channel(s3, "BUY") == "broker" and not GW["held"] and any("ربط الحساب" in e["text"] for e in s3["log"]), "٤ب والإعادةُ تعيد الأوامرَ كما كانت، وتُكتب في السجلّ", back)
dc, mk = rd("docker-compose.yml"), rd("backend/app/api/v1/endpoints/market.py")
gw = re.search(r"\n  ibgw:\n(.*?)(?=\n  [a-z_]+:\n|\nvolumes:)", dc, re.S).group(1)
check("- ibgw_state:/var/lib/ibgw" in gw and re.search(r"\nvolumes:\n(  .*\n)*?  ibgw_state:\n", dc) and '@router.post("/saqr/broker/link", dependencies=[Depends(require_owner)])' in mk, "٨ والفكُّ محفوظٌ في مجلّد دوكر باقٍ، ومسارُه للمالك وحده")
print("\nالنتيجة:", "نظيف ✔" if not fail else "عطب ✖")
sys.exit(fail)

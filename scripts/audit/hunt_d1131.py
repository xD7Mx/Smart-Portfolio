#!/usr/bin/env python3
"""حارسُ D1131 — صيدُ العقود الرخيصة على الحساب التجريبيّ (المالك 2026-12-23: «المنافس أعطانا عقوداً حقيقيّة… يقتنص عقوداً وتنجح بكلّ ثقة»).

حسابٌ وهميٌّ كحساب IBKR أمامه حدودُ الوسيط الحقيقيّة، وتنبيهاتٌ كما يكتبها الرادار، ويُدار كلَّ خمس دقائق على جلساتٍ حقيقيّة الموعد:

  ١ الصيغةُ كما قيست (‏uoa_pick_probe القسم ٤): أوّلُ تنبيهٍ يستوفيها، وما خالف شرطاً واحداً لا يُختار
  ٢ عقدٌ واحدٌ في اليوم بسعرٍ محدَّدٍ فوق العرض بـ3٪ — وما بعد الأوّل لا يُشترى، والقديمُ يُسجَّل «فات وقته» بلا أمر
  ٣ ما نُفّذ يُودَع هدفُه عند IBKR في الدورة نفسِها، وبلوغُه يُغلقه بربحه بعد العمولتين
  ٤ وما هبط إلى نصف ثمنه يُباع بسعر السوق ويُلغى أمراه، ولا يُعاد البيعُ إلا إن رُفض — فلا تُستنفد به أوامرُ اليوم
  ٥ ما لم يُنفَّذ في عشر دقائق يُلغى — وما نُفّذ بين اللقطة والإلغاء لا يبقى بلا خروج
  ٦ لا يبقى عقدٌ بعد يوم انتهائه: يُباع قبل الإغلاق ولو كانت الجلسةُ نصفَ يوم
  ٧ إيقافُ المالك أو فكُّ الربط أو الحسابُ الأساسيّ: لا أمرَ شراء، والمعلَّقُ يُلغى بزرّ الإيقاف
  ٨ لا يمسّ محفظةَ صقر ولا عدّادَ أخطائها، والبوّابةُ إن انقطعت فلا أمرَ مكرَّر
  ٩ يعمل بعد مسح الرادار وبعد دورة صقر في محاولةٍ مستقلّة، وتقرؤه شاشةُ الوسيط، وفرضيّتُه في السجلّ

    python3 scripts/audit/hunt_d1131.py
"""
import asyncio
import copy
import datetime as dt
import importlib.util
import json
import os
import re
import sys
import tempfile
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d1131_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
from app.core.config import settings                # noqa: E402
from app.services import broker_hunt as HU          # noqa: E402
from app.services import broker_ibkr as BK          # noqa: E402
from app.services import broker_mirror as BM        # noqa: E402
from app.services import saqr_trader as T           # noqa: E402
from app.services import uoa as U                   # noqa: E402

spec = importlib.util.spec_from_file_location("sp_bridge", ROOT / "docker/ibgw/bridge.py")
BR = importlib.util.module_from_spec(spec)
spec.loader.exec_module(BR)
NY, UTC = ZoneInfo("America/New_York"), dt.timezone.utc
settings.IBKR_BRIDGE_TOKEN = "t0k"
BM.LOOK_S = 0
fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}{' — ' + str(detail) if detail != '' else ''}")


def at(day, hm):
    h, m = map(int, hm.split(":"))
    return dt.datetime(*map(int, day.split("-")), h, m, 5, tzinfo=NY).astimezone(UTC)


def alert(sym="QCOM", hm="10:37", day="2026-12-28", **k):
    return {"contract": f"{sym}C", "type": "call", "strike": 170.0, "vol": 20000, "oi": 900, "prem": 2_500_000, "entry": 1.25, "last": 1.2, "symbol": sym, "date": day,
            "at": at(day, hm).isoformat(), "expiry": "2026-12-31", "t": 1, "dte": 3, "S": 168.0, "src": "live", "status": "مستمرة", "path": [], **k}


class Account:
    """يُنفَّذ الشراءُ متى كان العرضُ في حدّه، والبيعُ متى بلغ الطلبُ حدَّه، والمؤجَّلُ بوقته — وتنفيذُ أحد أمرَي المجموعة يلغي الآخر."""

    def __init__(self, ask=1.25, bid=1.20):
        self.ask, self.bid, self.now = ask, bid, None
        self.own, self.orders, self.fills, self.log, self.cancelled = {}, [], [], [], []
        self.down = self.freeze = self.refuse = False
        self.after = None                                         # ما يقع بين اللقطة والإلغاء

    async def place(self, o):
        self.log.append(o)
        q, err = BR.check_order(o)
        if err:
            return None, err
        if self.down:
            return None, "البوّابةُ غيرُ متّصلة"
        if any(x["ref"] == o["ref"] for x in self.orders + self.fills):
            return {"ref": o["ref"], "again": True}, None
        if q["side"] == "SELL" and self.own.get(q["sym"], 0) < q["qty"] + sum(x["qty"] for x in self.orders if x["side"] == "SELL" and x["sym"] == q["sym"] and x["oca"] != q["oca"]):
            return None, "البيعُ يتجاوز ما يملكه الحساب"
        if self.refuse and q["side"] == "SELL":
            return None, "رفضته IBKR"
        self.orders.append(dict(q))
        self.trade()
        return {"ref": o["ref"], "again": False}, None

    def fill(self, o, px):
        self.orders = [x for x in self.orders if x is not o and not (o["oca"] and x["oca"] == o["oca"])]
        self.own[o["sym"]] = self.own.get(o["sym"], 0) + (1 if o["side"] == "BUY" else -1) * o["qty"]
        self.fills.append({"sec": "OPT", "sym": o["sym"], "ref": o["ref"], "side": "BOT" if o["side"] == "BUY" else "SLD", "qty": float(o["qty"]), "px": px, "fee": 0.65})

    def trade(self):
        for o in list(self.orders):
            if self.freeze or not any(x is o for x in self.orders):
                continue
            if o["side"] == "BUY" and self.ask <= o["lmt"]:
                self.fill(o, self.ask)
            elif o["side"] == "SELL" and o["kind"] == "LMT" and self.bid >= o["lmt"]:
                self.fill(o, max(self.bid, o["lmt"]))
            elif o["kind"] == "MKT" and self.now and self.now.astimezone(NY).strftime("%Y%m%d %H:%M:%S") >= o["gat"][:17]:
                self.fill(o, self.bid)

    async def cancel(self, prefix):
        if self.after:
            self.after, f = None, self.after
            f()
        self.cancelled.append(prefix)
        n = len(self.orders)
        self.orders = [o for o in self.orders if not o["ref"].startswith(prefix)]
        return {"cancelled": n - len(self.orders)}, None

    async def snapshot(self, wait=30.0):
        return (None, "البوّابةُ غيرُ متّصلة") if self.down else ({"paper": True, "account": "DU•••67", "positions": [], "orders": copy.deepcopy(self.orders), "fills": copy.deepcopy(self.fills),
                                                                   "history": [], "summary": {}}, None)


KEEP = T.load, T._now, U.load, HU._prev, BM._bid


def ledger(**kw):
    st = T.fresh(1000.0, True, "us")
    st["settings"] = {"dip": True, "rng": True, **kw}
    return st


def run(day, A, alerts, st=None, start="10:36", stop="16:00", before=None, fresh=True):
    """جلسةٌ كلَّ خمس دقائق: مسحُ الرادار في الدقيقتين 7 و37 ثمّ دورةُ صقر — وأوّلُ الأمر بالوقت الذي يكتبه الرادار."""
    if fresh and os.path.exists(HU._path()):
        os.remove(HU._path())
    st = st if st is not None else ledger()
    T.load = lambda market="us": st
    BK.place, BK.cancel, BK.snapshot = A.place, A.cancel, A.snapshot

    async def bid(_r, _st):
        return A.bid or None
    BM._bid = bid
    HU._prev = prev
    now, end = at(day, start), at(day, stop)
    while now < end:
        A.now = now
        T._now = lambda: now
        U.load = lambda: {"alerts": [a for a in alerts if dt.datetime.fromisoformat(a["at"]) <= now]}
        if before:
            before(now.astimezone(NY).strftime("%H:%M"))
        A.trade()
        if now.astimezone(NY).minute in (7, 8, 37, 38):
            asyncio.run(HU.seek())
        asyncio.run(HU.tick())
        now += dt.timedelta(minutes=1)
    return HU.load()["rows"]


async def prev(syms, day):
    return {s: 166.0 for s in syms}

# ١ الصيغةُ كما قيست
day, base = "2026-12-28", {"QCOM": 166.0, "COIN": 166.0}
bad = {"المال": {"prem": 1_999_999}, "الأجل": {"dte": 8}, "السعر": {"entry": 2.01}, "صندوق": {"symbol": "SPY"}, "مؤشّر": {"symbol": "^SPX"}, "يومٌ آخر": {"date": "2026-12-24"}, "من الماضي": {"src": "hist"},
       "قبل 10:15": {"at": at(day, "10:14").isoformat()}, "بعد 15:00": {"at": at(day, "15:01").isoformat()}, "ضدّ السهم": {"type": "put"}, "السهمُ لم يتحرّك": {"S": 166.8}, "بلا سعر سهم": {"S": None}}
got = {k: HU.pick([alert(**v)], {**base, "SPY": 166.0, "^SPX": 166.0}, day) for k, v in bad.items()}
two = [alert("COIN", "10:38"), alert("QCOM", "10:37"), alert("AMD", "10:37", prem=9_000_000)]
check(not any(got.values()) and HU.pick([alert()], base, day) and HU.pick([alert()], {}, day) is None and HU.pick(two, base, day)["symbol"] == "QCOM" and HU.pick(two, {**base, "AMD": 160.0}, day)["symbol"] == "AMD"
      and HU.pick([alert(type="put", S=165.0)], base, day), "١ أوّلُ تنبيهٍ يستوفي الصيغة، والأكبرُ مالاً إن اجتمعا، وما خالف شرطاً واحداً لا يُختار", [k for k, v in got.items() if v])
probe = (ROOT / "scripts/audit/uoa_pick_probe.py").read_text(encoding="utf-8")
check('a["ws"] and a["prem"] >= 2e6 and a["d"] <= 7 and a["entry"] <= 2 and 615 <= a["ny"] <= 900 and a["r"][(1.5, .5)]' in probe and (HU.PREM, HU.DTE, HU.ASK, HU.FROM, HU.TO, HU.MOVE, HU.TAKE, HU.STOP) == (2_000_000, 7, 2.0, 615, 900, 0.5, 1.5, 0.5)
      and "a[\"own\"] * a[\"sg\"] >= .5" in probe, "١ب وهي أرقامُ القياس نفسُها")

# ٢ عقدٌ واحد
A, st = Account(), ledger()
frozen = copy.deepcopy({k: v for k, v in st.items() if k != "bk_meta"})
rows = run(day, A, [alert(), alert("COIN", "11:07"), alert("AMD", "13:37")], st, stop="15:30")
buys = [o for o in A.log if o["side"] == "BUY"]
check(len(rows) == 1 and len(buys) == 1 and buys[0] == {"sym": "QCOM", "expiry": "20261231", "strike": 170.0, "right": "C", "ref": "saqr:hunt:2026-12-28-QCOM:in", "side": "BUY", "qty": 1, "kind": "LMT", "lmt": 1.29},
      "٢ عقدٌ واحدٌ في اليوم بحدٍّ فوق العرض بـ3٪، وما بعده لا يُشترى", buys)

# ٣ الهدف
b = rows[0]["bk"]
exits = [(o["ref"].rsplit(":", 1)[1], o["kind"], o.get("lmt"), o.get("gat"), o["tif"], o["oca"]) for o in A.log[1:]]
check(b["state"] == "exits" and exits == [("tp", "LMT", 1.88, None, "GTC", "saqr:hunt:2026-12-28-QCOM:x"), ("tx", "MKT", None, "20261231 15:45:00 US/Eastern", "GTC", "saqr:hunt:2026-12-28-QCOM:x")]
      and b["filled"][:16] == rows[0]["opened"][:16], "٣ هدفُه وبيعُه المؤجَّل عند IBKR في الدقيقة التي اشتُري فيها", exits)
A.ask, A.bid = 1.95, 1.90
rows = run(day, A, [], st, start="15:31", fresh=False)
b, v = rows[0]["bk"], HU.view()
check(b["state"] == "closed" and b["exit_px"] == 1.9 and b["pl"] == round((1.9 - 1.25) * 100 - 1.3, 2) and v["n"] == v["wins"] == 1 and v["pl"] == b["pl"] and v["rows"][0]["sym"] == "QCOM" and not A.orders and A.own["QCOM"] == 0,
      "٣ب وبلوغُ الهدف يُغلقه بربحه بعد العمولتين، والشاشةُ تقوله", v)
check({k: v for k, v in st.items() if k != "bk_meta"} == frozen and not (st.get("bk_meta") or {}).get("errors"), "٣ج ومحفظةُ صقر وعدّادُ أخطائها كما كانا")
late = Account()
r2 = run(day, late, [alert(hm="10:37")], start="10:58", stop="12:00")
check([r["bk"]["state"] for r in r2] == ["skipped"] and not late.log, "٢ب وتنبيهٌ فات سعرُه يُسجَّل بلا أمر، ولا يُشترى غيرُه مكانَه", [r["bk"].get("why") for r in r2])

# ٤ الوقف
A = Account()


def drop(hm):
    if hm == "11:30":
        A.ask, A.bid = 0.60, 0.55


rows = run(day, A, [alert()], before=drop)
b, outs = rows[0]["bk"], [o for o in A.log if o["ref"].endswith(":out")]
check(b["state"] == "closed" and b["exit_px"] == 0.55 and b["pl"] == round((0.55 - 1.25) * 100 - 1.3, 2) and [(o["ref"], o["kind"], o["gat"]) for o in outs] == [("saqr:hunt:2026-12-28-QCOM-x1:out", "MKT", "20261228 11:31:05 US/Eastern")]
      and dt.datetime.fromisoformat(b["closed"]).astimezone(NY).strftime("%H:%M") <= "11:32" and not A.orders and HU.view()["wins"] == 0, "٤ ما هبط إلى نصف ثمنه يُباع بسعر السوق في دقيقتين ويُلغى هدفُه", b)


def stuck(hm):
    drop(hm)
    A.freeze = "11:30" <= hm < "13:10"                            # لا مشتريَ ساعةً وأربعين دقيقة


A = Account()
rows = run(day, A, [alert()], before=stuck)
one, once = [o for o in A.log if o["ref"].endswith(":out")], sum(f["side"] == "SLD" for f in A.fills)
A = Account()


def no(hm):
    drop(hm)
    A.refuse = "11:30" <= hm < "11:33"


rows2 = run(day, A, [alert()], before=no)
outs = [o["ref"][-6:] for o in A.log if o["ref"].endswith(":out")]
check(rows[0]["bk"]["state"] == "closed" and len(one) == 1 and once == 1 and rows2[0]["bk"]["state"] == "closed" and outs == ["x1:out", "x2:out"] and A.own["QCOM"] == 0 and sum(f["side"] == "SLD" for f in A.fills) == 1,
      "٤ب وما لم يجد مشترياً ينتظر بأمره الواحد، وما رُفض يُعاد بعلامةٍ جديدة — ويُباع مرّةً واحدة", [len(one), outs])

# ٥ لم يُنفَّذ
A = Account(ask=1.50, bid=1.45)
rows = run(day, A, [alert(), alert("COIN", "11:07")])
check([r["bk"]["state"] for r in rows] == ["unfilled"] and len(A.log) == 1 and "saqr:hunt:2026-12-28-QCOM:in" in A.cancelled and not A.orders and HU.view()["n"] == 0, "٥ ما لم يُنفَّذ في عشر دقائق يُلغى، ولا محاولةَ ثانيةً في يومه")
A = Account(ask=1.50, bid=1.45)


def cross():
    A.ask, A.bid = 1.28, 1.22
    A.trade()


A.after = cross
rows = run(day, A, [alert()], stop="15:00")
check(rows[0]["bk"]["state"] == "exits" and rows[0]["bk"]["fill_px"] == 1.28 and len(A.orders) == 2, "٥ب وما نُفّذ بين اللقطة والإلغاء يُعرف ويُودَع خروجُه", rows[0]["bk"])

# ٦ يومُ الانتهاء
half = "2026-12-24"
A = Account()
rows = run(half, A, [alert(day=half, expiry=half, dte=0)], stop="13:00")
b = rows[0]["bk"]
check(T.us_clock(at(half, "11:00"))[1].hour == 13 and b["state"] == "closed" and dt.datetime.fromisoformat(b["closed"]).astimezone(NY).strftime("%H:%M") in ("12:45", "12:46") and A.own["QCOM"] == 0,
      "٦ في نصف الجلسة يُباع قبل إغلاقها، ولا ينتظر 15:45", b.get("closed"))
A = Account()
rows = run(day, A, [alert(expiry=day, dte=0)])
check(rows[0]["bk"]["state"] == "closed" and A.own["QCOM"] == 0 and sum(f["side"] == "SLD" for f in A.fills) == 1, "٦ب وفي اليوم المعتاد يبيعه الأمرُ المودَع عند 15:45 مرّةً واحدة", [f["ref"] for f in A.fills])
A = Account()
run(day, A, [alert(expiry="2026-12-29", dte=1)], stop="15:59")
rows = run("2026-12-30", A, [], fresh=False, stop="11:00")
check(rows[0]["bk"]["state"] == "error" and HU.view()["n"] == 0 and rows[0]["bk"].get("pl") is None, "٦ج وعقدٌ انقضى ولم يُعرف خروجُه لا تُكتب له نتيجة", rows[0]["bk"].get("err"))

# ٧ المفاتيح
out = []
for kw, held, live in (({"broker": False}, None, False), ({}, "x", False), ({}, None, True)):
    A, s2 = Account(), ledger(**kw)
    BM.meta(s2)["held"] = held
    keep, BK.live = BK.live, (lambda: True) if live else BK.live
    out.append((run(day, A, [alert()], s2, stop="12:00"), len(A.log), HU.view() is None))
    BK.live = keep
check([x[:2] for x in out] == [([], 0)] * 3 and out[2][2], "٧ لا شراءَ والأوامرُ موقوفةٌ أو الربطُ مفكوك، ولا أمرَ إلى الحساب الأساسيّ", out)
A, s3 = Account(ask=1.50, bid=1.45), ledger()
run(day, A, [alert()], s3, stop="10:40")
asyncio.run(BM.halt(s3))
check("saqr:hunt:2026-12-28-QCOM:in" in A.cancelled and not A.orders, "٧ب وزرُّ الإيقاف يلغي الشراءَ المعلَّق")

# ٨ الانقطاع
A = Account()


def cut(hm):
    A.down = "10:37" <= hm < "10:41" or "12:00" <= hm < "13:00"


rows = run(day, A, [alert()], before=cut, stop="15:30")
check([r["bk"]["state"] for r in rows] == ["exits"] and sum(f["side"] == "BOT" for f in A.fills) == 1 and len(A.orders) == 2, "٨ انقطاعُ البوّابة لا يكرّر أمراً، ويُكمَل ما بدأ متى عادت", [o["ref"] for o in A.orders])

# ٩ في مواعيده وعلى الشاشة وفي السجلّ
T.load, T._now, U.load, HU._prev, BM._bid = KEEP
from app.scheduler import scheduler as SC           # noqa: E402
from app.services import live_quote as LQ            # noqa: E402
ran = []


def fake(name, bad=False):
    async def f(*_a, **_k):
        ran.append(name)
        if bad:
            raise RuntimeError("عطل")
        return {"us": {"state": "open"}}
    return f


keep = T.cycle, T.beside, U.run, HU.seek, HU.tick, LQ.sessions
T.cycle, T.beside, U.run, HU.seek, HU.tick, LQ.sessions = fake("cycle", True), fake("lab"), fake("scan", True), fake("seek", True), fake("tick", True), fake("ses")
for j in (SC.job_uoa, SC.job_uoa_wide, SC.job_saqr_cycle):
    asyncio.run(j())
T.cycle, T.beside, U.run, HU.seek, HU.tick, LQ.sessions = keep
check(ran == ["ses", "scan", "seek", "ses", "scan", "seek", "cycle", "tick", "lab"], "٩ بعد مسحَي الرادار وبعد دورة صقر، وعطلُ أحدها لا يمسّ ما بعده", ran)
sl = T._sleeves(ledger())
ui = (ROOT / "frontend/src/components/saqr/SaqrBroker.tsx").read_text(encoding="utf-8")
src = (ROOT / "backend/app/services").joinpath("broker_mirror.py").read_text(encoding="utf-8") + (ROOT / "backend/app/services/broker_hunt.py").read_text(encoding="utf-8")
states = set(re.findall(r'state(?:"\])?\s*=\s*"([a-z-]+)"|"state": "([a-z-]+)"', src))
states = {a or b for a, b in states} - {"closed", "held"}
said = set(re.findall(r'"?([a-z-]+)"?: "', re.search(r"const HUNT[^{]*\{(.*?)\};", ui, re.S).group(1)))
check(sl and sl["hunt"] == HU.view() and 'data-role="sqb-hunt"' in ui and states <= said, "٩ب وتقرؤه شاشةُ الوسيط بحال كلّ عقد", sorted(states - said))
hyp = [h for h in json.loads((ROOT / "docs/saqr_hypotheses.json").read_text(encoding="utf-8"))["hypotheses"] if h.get("lab") == "hunt"]
check(len(hyp) == 1 and hyp[0]["status"] == "lab" and hyp[0]["recorded"] == "2026-12-23" and "392" in hyp[0]["evidence"], "٩ج وفرضيّتُه في السجلّ بيوم تجميدها وعدد ما جُرّب معها")
print("نظيف ✔" if not fail else "✘ أخفق")
sys.exit(fail)

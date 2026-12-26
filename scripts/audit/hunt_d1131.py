#!/usr/bin/env python3
"""حارسُ D1131 — صيدُ العقود الرخيصة على الحساب التجريبيّ (المالك 2026-12-23: «المنافس أعطانا عقوداً حقيقيّة… يقتنص عقوداً وتنجح بكلّ ثقة»).

حسابٌ وهميٌّ كحساب IBKR أمامه حدودُ الوسيط الحقيقيّة، وتنبيهاتٌ كما يكتبها الرادار، ويُدار كلَّ خمس دقائق على جلساتٍ حقيقيّة الموعد:

  ١ الصيغةُ كما قيست (‏D1164: ‏radar_open_probe القسم ٦): بترتيب وصولها والسهمُ مرّةً واحدة، وما خالف شرطاً واحداً لا يُختار
  ٢ حتى ثلاث شركاتٍ في اليوم، عقدٌ من كلٍّ بسعرٍ محدَّدٍ فوق العرض بـ3٪ — والرابعةُ لا تُشترى، والقديمُ يُسجَّل «فات وقته» بلا أمرٍ ولا يأخذ مكاناً
  ٣ ما نُفّذ يُودَع بيعُه يوم انتهائه عند IBKR في الدورة نفسِها، ومتى ربح نصفَ ثمنه تُرك حتى تنعكس شموعُ هايكن آشي على سهمه (‏D1165: ‏radar_exit_probe) فبِيع بربحه
  ٤ والخاسرُ لا يقطعه انعكاسُ الشموع ولا نصفُ ثمنه؛ وما اشتُري بالقاعدة السابقة يُباع عنده بسعر السوق ويُلغى أمراه، ولا يُعاد البيعُ وهو معلَّق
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
from app.services.market_data import market_service as MK  # noqa: E402
from app.services import plan_gate as PG  # noqa: E402

PG.allowed = lambda key: True                                          # ‏D1185: هذا الحارسُ يمتحن طريقَ الشراء نفسَه، والبوّابةُ كما تُنشر في gate_d1185.py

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
            "at": at(day, hm).isoformat(), "expiry": "2026-12-31", "t": 1, "dte": 3, "S": 170.0, "src": "live", "status": "مستمرة", "path": [], **k}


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
OFF0, HU.OFF = HU.OFF, None                                             # ‏D1175: ما يلي يمتحن الطريقَ نفسَه وهو يعمل، وإيقافُه في ٩ د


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


def five(turn="16:00", up=True):
    """شموعُ سهمٍ يصعد في كلّ خمس دقائق حتى turn ثمّ يهبط (أو العكس) — جلسةُ أمس كلُّها واليومُ إلى الآن، بتوقيت الرياض كما يكتبها get_bars."""
    async def bars(_sym, tf):
        now, out, px, sg = T._now(), [], 100.0, 1 if up else -1
        day = now.astimezone(NY).strftime("%Y-%m-%d")
        for d in ((dt.date.fromisoformat(day) - dt.timedelta(days=1)).isoformat(), day):
            for k in range(78):
                t = at(d, f"{(570 + 5 * k) // 60}:{(570 + 5 * k) % 60:02d}").replace(second=0)
                if t > now:
                    break
                step = sg * (.1 if d != day or t.astimezone(NY).strftime("%H:%M") < turn else -.3)
                out.append({"date": t.astimezone(ZoneInfo("Asia/Riyadh")).strftime("%Y-%m-%d %H:%M"), "open": px, "high": max(px, px + step) + .02, "low": min(px, px + step) - .02, "close": px + step})
                px += step
        assert tf == "5m"
        return out
    return bars


MK.get_bars = five()


async def prev(syms, day):
    return {s: 166.0 for s in syms}

# ١ الصيغةُ كما قيست
day, base = "2026-12-28", {"QCOM": 166.0, "COIN": 166.0}
bad = {"المال": {"prem": 999_999}, "الأجل": {"dte": 15}, "السعر": {"entry": 3.51}, "صندوق": {"symbol": "SPY"}, "مؤشّر": {"symbol": "^SPX"}, "يومٌ آخر": {"date": "2026-12-24"}, "من الماضي": {"src": "hist"},
       "قبل 10:15": {"at": at(day, "10:14").isoformat()}, "بعد 15:00": {"at": at(day, "15:01").isoformat()}, "ضدّ السهم": {"type": "put"}, "السهمُ لم يتحرّك": {"S": 169.0}, "بلا سعر سهم": {"S": None}}
got = {k: HU.picks([alert(**v)], {**base, "SPY": 166.0, "^SPX": 166.0}, day) for k, v in bad.items()}
two = [alert("COIN", "10:38"), alert("QCOM", "10:37"), alert("AMD", "10:37", prem=9_000_000)]
names = lambda v, b: [a["symbol"] for a in HU.picks(v, b, day)]                  # noqa: E731
check(not any(got.values()) and names([alert()], base) == ["QCOM"] and names([alert()], {}) == [] and names(two, base) == ["QCOM", "COIN"] and names(two, {**base, "AMD": 160.0}) == ["AMD", "QCOM", "COIN"]
      and names([alert(hm="11:07", entry=1.0), alert()], base) == ["QCOM"] and HU.picks([alert(hm="11:07", entry=1.0), alert()], base, day)[0]["entry"] == 1.25 and names([alert(type="put", S=162.0)], base) == ["QCOM"]
      and names([alert(entry=3.5, dte=14, prem=1_000_000)], base) == ["QCOM"], "١ ما يستوفي الصيغةَ بترتيبه، والأكبرُ مالاً إن اجتمعا، والسهمُ بأوّل تنبيهاته، وما خالف شرطاً واحداً لا يُختار", [k for k, v in got.items() if v])
probe = (ROOT / "scripts/audit/radar_open_probe.py").read_text(encoding="utf-8")
check("def rule(ask=3.5, d=14, prem=2e6, mv=2.0, k=3, side=None)" in probe and "for pm in (2.5e5, 5e5, 7.5e5, 1e6, 2e6)" in probe and "say(rule(prem=pm, mv=mv, k=k), 2.0)" in probe and '615 <= a["ny"] <= 900' in probe
      and (HU.PREM, HU.DTE, HU.ASK, HU.FROM, HU.TO, HU.MOVE, HU.RUN, HU.FRAME, HU.DAY) == (1_000_000, 14, 3.5, 615, 900, 2.0, 1.5, 30, 3), "١ب وهي أرقامُ القياس نفسُها")

# ٢ ثلاثُ شركاتٍ في اليوم
A, st = Account(), ledger()
frozen = copy.deepcopy({k: v for k, v in st.items() if k != "bk_meta"})
rows = run(day, A, [alert(), alert("COIN", "11:07"), alert("QCOM", "12:07"), alert("AMD", "13:37"), alert("MU", "14:07")], st, stop="15:30")
buys = [o for o in A.log if o["side"] == "BUY"]
check([r["symbol"] for r in rows] == ["QCOM", "COIN", "AMD"] == [o["sym"] for o in buys] and buys[0] == {"sym": "QCOM", "expiry": "20261231", "strike": 170.0, "right": "C", "ref": "saqr:hunt:2026-12-28-QCOM:in", "side": "BUY", "qty": 1, "kind": "LMT", "lmt": 1.29}
      and [r["bk"]["state"] for r in rows] == ["exits"] * 3 and len(A.orders) == 3, "٢ ثلاثُ شركاتٍ في اليوم، عقدٌ من كلٍّ بحدٍّ فوق العرض بـ3٪، والرابعةُ وتكرارُ السهم لا يُشتريان", [o["ref"] for o in buys])
B = Account()
one = run(day, B, [alert(), alert("COIN"), alert("AMD"), alert("MU")], stop="11:30")
check([r["symbol"] for r in one] == ["QCOM", "COIN", "AMD"] and all(r["bk"]["state"] == "exits" for r in one) and len({r["id"] for r in one}) == 3 and len(HU.view()["rows"]) == 3, "٢ج وما وصل في مسحٍ واحدٍ يُشترى معاً حتى الثلاثة")
d6 = HU.load()
d6["rows"] = [{**d6["rows"][0], "date": f"2026-12-{x}", "id": f"2026-12-{x}-QCOM"} for x in range(20, 28)] + [{**d6["rows"][0], "bk": {**d6["rows"][0]["bk"], "state": "closed", "pl": 1.0}} for _ in range(5)]
HU.save(d6)
check(len(HU.view()["rows"]) == 13 and HU.view()["n"] == 5, "٢د والشاشةُ تعرض كلَّ عقدٍ لم يُغلق ولو كثُر ما بعده")

# ٣ الهدف
A, st = Account(), ledger()
frozen = copy.deepcopy({k: v for k, v in st.items() if k != "bk_meta"})
rows = run(day, A, [alert()], st, stop="15:30")
b = rows[0]["bk"]
exits = [(o["ref"].rsplit(":", 1)[1], o["kind"], o.get("lmt"), o.get("gat"), o["tif"], o["oca"]) for o in A.log[1:]]
check(b["state"] == "exits" and exits == [("tx", "MKT", None, "20261231 15:45:00 US/Eastern", "GTC", "saqr:hunt:2026-12-28-QCOM:x")] and rows[0]["run_x"] == 1.5 and "ran" not in b
      and b["filled"][:16] == rows[0]["opened"][:16], "٣ بيعُه يوم انتهائه عند IBKR في الدقيقة التي اشتُري فيها، ولا هدفَ يسقف ربحَه", exits)


def climb(hm):
    if hm in RISE:
        A.bid = RISE[hm]
        A.ask = A.bid + .05


A, st = Account(), ledger()
frozen = copy.deepcopy({k: v for k, v in st.items() if k != "bk_meta"})
RISE = {"11:40": 1.95, "12:30": 3.10, "13:20": 4.40, "13:50": 4.10}               # بلغ النصفَ 11:40، وتضاعف 12:30، والسهمُ ينقلب 13:30
MK.get_bars = five("13:30")
rows = run(day, A, [alert()], st, before=climb)
b, v = rows[0]["bk"], HU.view()
sold = dt.datetime.fromisoformat(b["closed"]).astimezone(NY).strftime("%H:%M") if b.get("closed") else None
check(b["state"] == "closed" and b["exit_px"] == 4.10 and sold in ("14:02", "14:03") and b["pl"] == round((4.10 - 1.25) * 100 - 1.3, 2) and v["n"] == v["wins"] == 1 and v["pl"] == b["pl"] and v["rows"][0]["sym"] == "QCOM" and not A.orders
      and A.own["QCOM"] == 0 and dt.datetime.fromisoformat(b["ran"]).astimezone(NY).strftime("%H:%M") == "11:40", "٣ب والرابحُ تجاوز الضعفَ ولم يُبع حتى أغلقت نصفُ ساعةٍ على سهمه ضدَّه، والشاشةُ تقوله", [sold, b["exit_px"], v["pl"]])
check({k: v for k, v in st.items() if k != "bk_meta"} == frozen and not (st.get("bk_meta") or {}).get("errors"), "٣ج ومحفظةُ صقر وعدّادُ أخطائها كما كانا")
A = Account()
RISE = {"13:40": 1.95}                                             # انقلب السهمُ 11:00 والعقدُ لم يربح نصفَه إلا 13:40
MK.get_bars = five("11:00")
rows = run(day, A, [alert()], before=climb, stop="13:40")
kept = rows[0]["bk"]["state"]
rows = run(day, A, [], before=climb, start="13:40", fresh=False)
b = rows[0]["bk"]
check(kept == "exits" and b["state"] == "closed" and dt.datetime.fromisoformat(b["closed"]).astimezone(NY).strftime("%H:%M") in ("14:02", "14:03") and b["exit_px"] == 1.95, "٣د وانعكاسٌ سبق ربحَه لا يبيعه، بل أوّلُ شمعةٍ تُغلق بعده", b.get("closed"))
A = Account()
RISE = {"11:40": 1.95}
MK.get_bars = five("13:30", up=False)
put = run(day, A, [alert(type="put", S=162.0)], before=climb)[0]["bk"]
A = Account()
MK.get_bars = five(up=False)
hold = run(day, A, [alert(type="put", S=162.0)], before=climb)[0]["bk"]


async def none(_s, _tf):
    raise RuntimeError("لا شموع")


A = Account()
MK.get_bars = none
blind = run(day, A, [alert()], before=climb)[0]["bk"]
check(put["state"] == "closed" and dt.datetime.fromisoformat(put["closed"]).astimezone(NY).strftime("%H:%M") in ("14:02", "14:03") and hold["state"] == blind["state"] == "exits" and blind.get("ran"),
      "٣هـ والبوتُ بعكسه، وما لم تصل شموعُه لا يُباع بها ويبقى بيعُه يومَ انتهائه", [put.get("closed"), hold["state"], blind["state"]])
code = (ROOT / "scripts/audit/radar_exit_probe.py").read_text(encoding="utf-8")
box: dict = {"ZoneInfo": ZoneInfo, "datetime": dt.datetime, "timedelta": dt.timedelta, "timezone": dt.timezone, "NY": NY, "RY": ZoneInfo("Asia/Riyadh")}
exec(code[code.index("def heikin("):code.index("def turn(")], box)                  # noqa: S102 — دالّةُ القياس من ملفّنا
import random                                        # noqa: E402
rnd, px, walk = random.Random(7), 100.0, []
for k in range(78 * 6):
    t = at(f"2026-12-{14 + k // 78:02d}", f"{(570 + 5 * (k % 78)) // 60}:{(570 + 5 * (k % 78)) % 60:02d}").replace(second=0)
    o, px = px, px + rnd.gauss(0, .4)
    walk.append({"date": t.astimezone(ZoneInfo("Asia/Riyadh")).strftime("%Y-%m-%d %H:%M"), "open": o, "high": max(o, px) + .1, "low": min(o, px) - .1, "close": px})
mine, his = [(t.astimezone(UTC).strftime("%Y-%m-%dT%H:%M"), c) for t, c in HU.heikin(walk, at("2026-12-28", "09:00"))], box["heikin"](walk, 30)
half_way = HU.heikin(walk, at("2026-12-16", "11:15"))
check(mine == his and len(mine) == 78 and {c for _, c in mine} == {1, -1} and half_way[-1][0].astimezone(NY).strftime("%d %H:%M") == "16 11:00", "٣و وشموعُه شموعُ القياس نفسُها، والمكتملُ منها وحدَه", [len(mine), str(half_way[-1][0])])
MK.get_bars = five()
late = Account()
r2 = run(day, late, [alert(hm="10:37"), alert(hm="11:07"), *(alert(x, "11:07") for x in ("COIN", "AMD", "MU"))], start="10:58", stop="12:00")
check([(r["symbol"], r["bk"]["state"]) for r in r2] == [("QCOM", "skipped"), ("COIN", "exits"), ("AMD", "exits"), ("MU", "exits")] and not any(o["sym"] == "QCOM" for o in late.log), "٢ب وتنبيهٌ فات سعرُه يُسجَّل بلا أمرٍ ولا يُلاحَق سهمُه، ولا يأخذ مكاناً من الثلاثة", [r["bk"].get("why") for r in r2])

# ٤ الوقف
A = Account()


def fall(hm):
    if hm == "11:30":
        A.ask, A.bid = 0.60, 0.55
    if hm == "14:00":
        A.ask, A.bid = 2.60, 2.52


MK.get_bars = five("11:00")
rows = run(day, A, [alert()], before=fall)
MK.get_bars = five()
b = rows[0]["bk"]
check(rows[0]["stop_x"] == 0.0 and b["state"] == "closed" and b["exit_px"] == 2.52 and dt.datetime.fromisoformat(b["closed"]).astimezone(NY).strftime("%H:%M") in ("14:32", "14:33") and sum(o["ref"].endswith(":out") for o in A.log) == 1, "٤ج ما هبط إلى نصف ثمنه وانعكست شموعُ سهمه يبقى، ومتى ربح بِيع بانعكاسها بعد ربحه", b)
A = Account()


def drop(hm):
    if hm == "10:40":                                              # صفٌّ اشتُري قبل ‏D1164: بلا stop_x فوقفُه عند النصف
        d = HU.load()
        for k in ("stop_x", "run_x"):
            d["rows"][0].pop(k, None)
        HU.save(d)
    if hm == "11:30":
        A.ask, A.bid = 0.60, 0.55


rows = run(day, A, [alert()], before=drop)
b, outs = rows[0]["bk"], [o for o in A.log if o["ref"].endswith(":out")]
check(b["state"] == "closed" and b["exit_px"] == 0.55 and b["pl"] == round((0.55 - 1.25) * 100 - 1.3, 2) and [(o["ref"], o["kind"], o["gat"]) for o in outs] == [("saqr:hunt:2026-12-28-QCOM-x1:out", "MKT", "20261228 11:31:05 US/Eastern")]
      and dt.datetime.fromisoformat(b["closed"]).astimezone(NY).strftime("%H:%M") <= "11:32" and not A.orders and HU.view()["wins"] == 0, "٤ وما اشتُري بالقاعدة السابقة يُباع عند نصف ثمنه بسعر السوق في دقيقتين ويُلغى هدفُه", b)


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
rows = run(day, A, [alert(), alert(hm="11:07")])
check([r["bk"]["state"] for r in rows] == ["unfilled"] and len(A.log) == 1 and "saqr:hunt:2026-12-28-QCOM:in" in A.cancelled and not A.orders and HU.view()["n"] == 0, "٥ ما لم يُنفَّذ في عشر دقائق يُلغى، ولا محاولةَ ثانيةً على سهمه في يومه")
A = Account(ask=1.50, bid=1.45)


def cross():
    A.ask, A.bid = 1.28, 1.22
    A.trade()


A.after = cross
rows = run(day, A, [alert()], stop="15:00")
check(rows[0]["bk"]["state"] == "exits" and rows[0]["bk"]["fill_px"] == 1.28 and len(A.orders) == 1, "٥ب وما نُفّذ بين اللقطة والإلغاء يُعرف ويُودَع خروجُه", rows[0]["bk"])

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
check([r["bk"]["state"] for r in rows] == ["exits"] and sum(f["side"] == "BOT" for f in A.fills) == 1 and len(A.orders) == 1, "٨ انقطاعُ البوّابة لا يكرّر أمراً، ويُكمَل ما بدأ متى عادت", [o["ref"] for o in A.orders])

# ٩ في مواعيده وعلى الشاشة وفي السجلّ
T.load, T._now, U.load, HU._prev, BM._bid = KEEP
from app.scheduler import scheduler as SC           # noqa: E402
from app.services import live_quote as LQ            # noqa: E402
ran = []
# ‏D1175: أوقف المالكُ الشراءَ به 2026-12-25 — لا قراءةَ ولا أمرَ في الموضعين، وما اشتُري قبله يُتابَع حتى بيعه، والراصدُ يعمل
from app.services import saqr_plans as SP           # noqa: E402
SHIPPED, asked = OFF0, []


async def ask_(d, day):
    asked.append(day)
    return []
keep_w, HU.wanted = HU.wanted, ask_
noon = at("2026-12-29", "11:07")
T.load, T._now, HU.OFF = lambda market="us": ledger(), lambda: noon, SHIPPED
asyncio.run(HU.seek(noon))
asyncio.run(SP.seek(noon))
n_off = len(asked)
HU.OFF = None
asyncio.run(HU.seek(noon))
asyncio.run(SP.seek(noon))
HU.wanted = keep_w
T.load, T._now = KEEP[:2]
body = re.search(r"async def follow\(.*?(?=\nasync def )", (ROOT / "backend/app/services/broker_hunt.py").read_text(encoding="utf-8"), re.S).group(0)
check(SHIPPED == "2026-12-25" and n_off == 0 and len(asked) == 2 and "OFF" not in body and HU.told({"n": 1})["off"] is None and HU.told(None) is None, "٩ د أُوقف الشراءُ بإذن المالك في الحساب التجريبيّ ومحفظة صقر، والمتابعةُ لا يوقفها", (SHIPPED, asked))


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
ui = "".join((ROOT / f"frontend/src/components/saqr/{f}.tsx").read_text(encoding="utf-8") for f in ("SaqrBroker", "SaqrPlans"))
src = (ROOT / "backend/app/services").joinpath("broker_mirror.py").read_text(encoding="utf-8") + (ROOT / "backend/app/services/broker_hunt.py").read_text(encoding="utf-8")
states = set(re.findall(r'state(?:"\])?\s*=\s*"([a-z-]+)"|"state": "([a-z-]+)"', src))
states = {a or b for a, b in states} - {"closed", "held"}
said = set(re.findall(r'"?([a-z-]+)"?: "', re.search(r"const HUNT[^{]*\{(.*?)\};", ui, re.S).group(1)))
check(sl and sl["hunt"] == {**HU.view(), "off": HU.OFF} and 'role={`${id}-hunt`}' in ui and '<PlanBooks d={sl} id="sqb"' in ui and "`${r.date}-${r.sym}`" in ui and states <= said, "٩ب وتقرؤه شاشةُ الوسيط بحال كلّ عقد", sorted(states - said))
hyp = [h for h in json.loads((ROOT / "docs/saqr_hypotheses.json").read_text(encoding="utf-8"))["hypotheses"] if h.get("lab") == "hunt"]
check(len(hyp) == 1 and hyp[0]["status"] == "rejected" and hyp[0]["id"] == "H187" and hyp[0]["recorded"] == "2026-12-24" and "صيغة" in hyp[0]["evidence"] and "H205" in hyp[0]["evidence"], "٩ج وفرضيّتُه في السجلّ بيوم تجميدها وعدد ما جُرّب معها، وبما رفضها")
print("نظيف ✔" if not fail else "✘ أخفق")
sys.exit(fail)

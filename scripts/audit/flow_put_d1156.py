#!/usr/bin/env python3
"""حارسُ D1156 — بوتُ التدفّق المؤكَّد على الحساب التجريبيّ (المالك 2026-12-24: «أكمل بناء الخطة السريعة وبوت التدفق المؤكد قبل الاثنين»).

شموعٌ مصنوعةٌ تُسأل بها دالّةُ الخادم وملفُّ القياس معاً، وحسابٌ وهميٌّ أمامه حدودُ البوّابة:

  ١ الأسئلةُ السبعة كما في القياس شمعةً شمعة: أوّلُ اتّفاقٍ على الهبوط بين 10:00 و14:00 هو نفسُه في الاثنين
  ٢ ثمنُ العقد المحسوب هو ثمنُ القياس
  ٣ عقدٌ واحدٌ في اليوم دون السعر بـ0.3٪، وبيعُه 15:55 مودَعٌ في الدورة نفسِها، بلا هدفٍ ولا وقف (‏D1163)
  ٤ يومُ الصعود واليومُ المختلط ونصفُ الجلسة: لا شراء — ولا كولَ في القاعدة
  ٥ الشموعُ الناقصةُ أو المتأخرة لا يُقرَّر عليها، وما فات سعرُه يُسجَّل بلا أمر
  ٦ إيقافُ المالك أو فكُّ الربط أو الحسابُ الأساسيّ: لا أمر، والمعلَّقُ يُلغى
  ٧ وظيفةٌ مستقلّةٌ كلَّ خمس دقائق، ودفترٌ وحدَه، وتعرضه شاشةُ الوسيط، والصيدُ على حاله

    python3 scripts/audit/flow_put_d1156.py
"""
import asyncio
import copy
import datetime as dt
import importlib.util
import json
import os
import random
import re
import sys
import tempfile
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d1156_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
from app.core.config import settings                # noqa: E402
from app.services import broker_flow as FL          # noqa: E402
from app.services import broker_hunt as HU          # noqa: E402
from app.services import broker_ibkr as BK          # noqa: E402
from app.services import broker_mirror as BM        # noqa: E402
from app.services import live_quote as LQ           # noqa: E402
from app.services import market_data as MD          # noqa: E402
from app.services import saqr_rebound as RB         # noqa: E402
from app.services import saqr_trader as T           # noqa: E402
from app.services import plan_gate as PG  # noqa: E402

PG.allowed = lambda key: True                                          # ‏D1185: هذا الحارسُ يمتحن طريقَ الشراء نفسَه، والبوّابةُ كما تُنشر في gate_d1185.py

spec = importlib.util.spec_from_file_location("sp_bridge", ROOT / "docker/ibgw/bridge.py")
BR = importlib.util.module_from_spec(spec)
spec.loader.exec_module(BR)
NY, UTC, RYD = ZoneInfo("America/New_York"), dt.timezone.utc, ZoneInfo("Asia/Riyadh")
settings.IBKR_BRIDGE_TOKEN = "t0k"
BM.LOOK_S = 0
fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}{' — ' + str(detail) if detail != '' else ''}")


def days_to(last, n):
    d, out = dt.date.fromisoformat(last), []
    while len(out) < n:
        out.append(d)
        d = RB._next_day(d, -1)
    return out[::-1]


def at(day, hm):
    h, m = map(int, hm.split(":"))
    return dt.datetime(*map(int, str(day).split("-")), h, m, 5, tzinfo=NY).astimezone(UTC)


def walk(seed, last="2026-12-29", n=45, drift=0.0, tail=None):
    """شموعُ خمس دقائق لـ‏n جلسةً كاملة — و‏tail مسارُ اليوم الأخير."""
    r, px, out = random.Random(seed), 690.0, []
    for d in days_to(last, n):
        px *= 1 + r.gauss(0, .003)
        for k in range(78):
            o = px
            px *= 1 + (tail(k) if tail and str(d) == last else drift + r.gauss(0, .0006))
            t = (dt.datetime(d.year, d.month, d.day, 9, 30, tzinfo=NY) + dt.timedelta(minutes=5 * k)).astimezone(RYD)
            w = abs(r.gauss(0, .0003)) * px
            out.append({"date": t.strftime("%Y-%m-%d %H:%M"), "open": o, "high": max(o, px) + w, "low": min(o, px) - w, "close": px, "volume": 1e5 * (1 + r.random())})
    return out


# ١ القياسُ والخادم على الشموع نفسِها
res = importlib.util.spec_from_file_location("flow_agree", ROOT / "scripts/research/saqr_paths/flow_agree.py")
sys.argv = ["x"]
FG = importlib.util.module_from_spec(res)
res.loader.exec_module(FG)
np = FG.np
same, said, diff = 0, 0, []
for seed in range(60):
    b = walk(seed, n=30, tail=(lambda k: -.0011 if k < 9 else .0002) if seed % 3 == 0 else (lambda k: (.001 if k < 7 else -.0012 if k < 30 else .0)) if seed % 3 == 1 else None)
    A = np.array([[x["open"], x["high"], x["low"], x["close"], x["volume"]] for x in b]).reshape(-1, 78, 5)
    m = FG.agree(A)[-1].sum(1)
    k = next((k for k in range(5, 54) if m[k] <= -7), None)
    want = None if k is None else at("2026-12-29", "09:30").replace(second=0) + dt.timedelta(minutes=5 * (k + 1))
    t, c, err = FL.first(b, at("2026-12-29", "16:00"))
    said += want is not None
    if t == want and (k is None or abs(c - A[-1, k, 3]) < 1e-9):
        same += 1
    else:
        diff.append((seed, want, t, err))
check(same == 60 and 15 <= said <= 55, "١ أوّلُ اتّفاقٍ على الهبوط هو نفسُه في القياس والخادم", f"{same} من 60 يوماً، اتّفقت في {said}" + (f" — {diff[:2]}" if diff else ""))
src = lambda p: (ROOT / p).read_text(encoding="utf-8")                # noqa: E731
fg = src("scripts/research/saqr_paths/flow_agree.py")
check((FG.FAR, FG.SLOW, FG.HOURS, FG.DAYS, FG.BACK) == (FL.FAR, FL.SLOW, FL.HOURS, FL.DAYS, FL.BACK) and "range(5, 54)" in fg and (FL.FROM, FL.TO) == (570 + 30, 570 + 54 * 5), "١ب وثوابتُها واحدة")

# ٢ الثمن
bad = []
for h in (.5, .75, 1, 1.6, 2.5, 3.9, 4.5):
    for v in (9.0, 14.0, 27.0):
        s = v / 100 / FG.math.sqrt(252) * np.interp(h, *FL.CURVE)
        if abs(FL.price(735.0, 733.0, v, h) - (FG.put(735.0, 733.0, s) + .015)) > 1e-9:
            bad.append((h, v))
check(not bad and str(list(FL.CURVE[0])).replace("0.", ".") in fg and str(list(FL.CURVE[1])).replace("0.", ".") in fg, "٢ والثمنُ المحسوب ثمنُ القياس", round(FL.price(735.0, 733.0, 14.0, 1.0), 2))


class Account:
    """يُنفَّذ الشراءُ متى كان العرضُ في حدّه، والهدفُ متى بلغه الطلب، والمؤجَّلُ بوقته — وتنفيذُ أحد أمرَي الخروج يُلغي أخاه."""

    def __init__(self, ask=1.0, bid=.95):
        self.ask, self.bid, self.now = ask, bid, None
        self.orders, self.fills, self.log, self.cancelled, self.own = [], [], [], [], 0

    async def place(self, o):
        self.log.append(o)
        q, err = BR.check_order(o)
        if err:
            return None, err
        old = next((x for x in self.orders if x["ref"] == o["ref"]), None)
        if old and o["kind"] == "STP" and q["stop"] > old["stop"]:      # ‏D1252: العلامةُ نفسُها بسعرٍ أعلى ترفع الأمرَ نفسَه
            old["stop"] = q["stop"]
            self.trade()
        elif not old and not any(x["ref"] == o["ref"] for x in self.fills):
            self.orders.append({k: v for k, v in q.items() if k != "with"} | {"born": self.now})
            self.orders += [{**k, "wait": q["ref"]} for k in q.get("with") or []]      # ‏D1254: أوامرُ خروجٍ مع الشراء — تقوم بتنفيذه وتسقط بسقوطه
            self.trade()
        return {"ref": o["ref"]}, None

    def trade(self):
        late = {o["ref"] for o in self.orders if o.get("ttl") and o.get("born") and self.now and (self.now - o["born"]).total_seconds() >= o["ttl"]}
        self.orders = [o for o in self.orders if o["ref"] not in late and o.get("wait") not in late]      # ‏D1249: ينقضي عند الوسيط وحدَه، ومعه أوامرُ خروجه
        for o in list(self.orders):
            if o not in self.orders or o.get("wait"):
                continue
            if o["kind"] == "TRAIL":                      # ‏D1238: يصعد مع الطلب ولا ينزل
                o["stop"] = max(o["stop"], round(self.bid * (1 - o["pct"] / 100), 4))
            px = self.bid if o["kind"] in ("STP", "TRAIL") and self.bid <= o["stop"] else self.ask if o["side"] == "BUY" and self.ask <= o["lmt"] else max(self.bid, o["lmt"]) if o["side"] == "SELL" and o["kind"] == "LMT" and self.bid >= o["lmt"] \
                else self.bid if o["kind"] == "MKT" and self.now.astimezone(NY).strftime("%Y%m%d %H:%M:%S") >= o["gat"][:17] else None
            if px is not None:
                self.orders = [x for x in self.orders if x is not o and not (o["oca"] and x["oca"] == o["oca"])]
                self.own += o["qty"] if o["side"] == "BUY" else -o["qty"]
                for x in self.orders:
                    if x.get("wait") == o["ref"]:
                        x["wait"] = None
                self.fills.append({"sec": "OPT", "sym": o["sym"], "ref": o["ref"], "side": "BOT" if o["side"] == "BUY" else "SLD", "qty": float(o["qty"]), "px": px, "fee": .65})

    async def cancel(self, prefix):
        self.cancelled.append(prefix)
        groups = {o["oca"] for o in self.orders if o["ref"].startswith(prefix) and o["oca"]}      # ‏D1252: قِيس في الحساب التجريبيّ — إلغاءُ أمرٍ من مجموعةٍ يُلغيها كلَّها
        gone = {o["ref"] for o in self.orders if o["ref"].startswith(prefix)}
        self.orders = [o for o in self.orders if o["ref"] not in gone and o["oca"] not in groups and o.get("wait") not in gone]
        return {"cancelled": 1}, None

    feed = 3                                              # ‏D1253: نوعُ السعر — 1 مباشرٌ باشتراك، و3 متأخّرٌ ربعَ ساعة

    async def quotes(self, legs):
        got, err = BR.check_quotes({"legs": legs})
        self.asked = getattr(self, "asked", []) + [legs[0]]
        return (None, err) if err else ([{**g, "bid": self.bid, "ask": self.ask, "type": self.feed} for g in got], None)

    async def snapshot(self, wait=30.0):
        return {"paper": True, "account": "DU•••67", "positions": [], "orders": [{**o, "type": o["kind"], "status": "PreSubmitted"} for o in copy.deepcopy(self.orders)], "fills": copy.deepcopy(self.fills), "history": [], "summary": {}}, None


def ledger(**kw):
    st = T.fresh(250.0, True, "us")
    st["settings"] = {"dip": True, "rng": True, "broker": True, **kw}
    return st


def run(A, bars, day="2026-12-29", start="09:31", stop="16:00", st=None, before=None, fresh=True, vol=14.0, lag=0):
    if fresh and os.path.exists(FL._path()):
        os.remove(FL._path())
    st = st or ledger()
    T.load = lambda market="us": st
    BK.place, BK.cancel, BK.snapshot = A.place, A.cancel, A.snapshot
    now, end = at(day, start), at(day, stop)

    async def get(sym, tf):
        assert (sym, tf) == ("SPY", "5m")
        return [b for b in bars if dt.datetime.strptime(b["date"], "%Y-%m-%d %H:%M").replace(tzinfo=RYD) <= now - dt.timedelta(minutes=lag)]

    async def quotes(syms):
        b = (await get("SPY", "5m"))[-1]
        return {"SPY": {"regularMarketPrice": b["open"]}, "^VIX1D": {"regularMarketPrice": vol}}
    MD.market_service.get_bars, LQ.must_quotes = get, quotes
    while now < end:
        A.now, T._now = now, lambda: now
        if before:
            before(now.astimezone(NY).strftime("%H:%M"))
        A.trade()
        asyncio.run(FL.step())
        now += dt.timedelta(minutes=5)
    return FL.load()["rows"]


down = walk(3, tail=lambda k: -.0011 if k < 12 else -.0001)
t0, c0, _ = FL.first(down, at("2026-12-29", "16:00"))

# ٣ عقدٌ واحد
A, st = Account(), ledger()
frozen = copy.deepcopy({k: v for k, v in st.items() if k != "bk_meta"})
A.ask = .9
rows = run(A, down, st=st, stop="12:00")
r, buys = rows[0], [o for o in A.log if o["side"] == "BUY"]
exits = [(o["ref"].rsplit(":", 1)[1], o["kind"], o.get("lmt"), o.get("gat"), o["tif"]) for o in A.log if o["side"] == "SELL"]
check(len(rows) == len(buys) == 1 and r["type"] == "put" and r["at"] == t0.isoformat() and r["strike"] == round(r["S"] * .997) and buys[0]["ref"] == "saqr:flow:2026-12-29-SPY:in" and buys[0]["right"] == "P" and buys[0]["qty"] == 1
      and buys[0]["expiry"] == "20261229" and r["est"] < buys[0]["lmt"] <= r["est"] * 1.25 + .031, "٣ أوّلُ اتّفاقٍ يُشترى به عقدٌ واحدٌ ليومه", (r["at"][11:16], r["strike"], r["est"], buys[0]["lmt"]))
check(exits == [("tx", "MKT", None, "20261229 15:55:00 US/Eastern", "GTC")] and "C[i, 76], sg[i, 76]" in src("scripts/research/saqr_paths/both_old.py") and r["bk"]["filled"][:16] == r["opened"][:16], "٣ب وبيعُه 15:55 عند IBKR في الدقيقة نفسِها، بلا هدف", exits)
A.bid = .05
rows = run(A, down, st=st, start="12:01", stop="15:40", fresh=False)
check(rows[0]["bk"]["state"] == "exits" and len(A.log) == 2, "٣ج ولا وقف: ما هبط ثمنُه يبقى حتى آخر اليوم")
A.bid = .4
rows = run(A, down, st=st, start="15:41", fresh=False)
b = rows[0]["bk"]
check(b["state"] == "closed" and b["exit_px"] == .4 and b["pl"] == round((.4 - .9) * 100 - 1.3, 2) and A.own == 0 and FL.view()["pl"] == b["pl"] and FL.view()["rows"][0]["sym"] == "SPY", "٣د ويُباع ما بقي قبل الإغلاق ويُسجَّل بعمولتيه", b["pl"])
A2 = Account(ask=.9)
run(A2, down, stop="12:00")
A2.bid = 3.7
rows = run(A2, down, start="12:01", stop="15:50", fresh=False)
kept = (rows[0]["bk"]["state"], len(A2.log))
A2.orders.clear()                                                 # أسقط الوسيطُ البيعَ المودَع
for hm in ("15:55", "15:56", "15:57", "15:58"):
    A2.now = at("2026-12-29", hm)
    A2.trade()
    asyncio.run(FL.tick(A2.now))
b = FL.load()["rows"][0]["bk"]
check(kept == ("exits", 2) and b["state"] == "closed" and b["exit_px"] == 3.7 and A2.own == 0, "٣هـ وأربعةُ أمثال ثمنه لا تُخرجه، وبيعٌ أُسقط يُعاد كلَّ دقيقةٍ قبل الإغلاق", (kept, b["pl"]))
check("FL.tick()" in src("backend/app/scheduler/scheduler.py").split("async def job_saqr_auction")[1].split("async def job_saqr_levels")[0], "٣ز ودقائقُ الإغلاق موصولةٌ به")
check({k: v for k, v in st.items() if k != "bk_meta"} == frozen and not (st.get("bk_meta") or {}).get("errors") and not HU.load()["rows"], "٣و ولا يمسّ محفظةَ صقر ولا دفترَ الصيد")

# ٤ لا شراء
up, mix = walk(3, tail=lambda k: .0011), walk(3, tail=lambda k: -.0011 if k < 4 else .002 if k < 9 else (-.0004 if k % 2 else .0004))
none = {}
for name, b in (("صعود", up), ("مختلط", mix)):
    A = Account()
    none[name] = (len(run(A, b)), len(A.log))
A = Account()
half = walk(3, last="2026-12-24", tail=lambda k: -.0011)
none["نصفُ جلسة"] = (len(run(A, half, day="2026-12-24", stop="13:00")), len(A.log))
body = src("backend/app/services/broker_flow.py")
check(all(v == (0, 0) for v in none.values()) and '"type": "put"' in body and '"call"' not in body, "٤ ولا شراءَ في الصعود ولا المختلط ولا نصفِ الجلسة، ولا كول", none)

# ٥ الشموع
day_, no = [b for b in down], at("2026-12-29", "11:00")
gap = [b for b in down if not b["date"].startswith("2026-12-29")]
check(FL.first(gap, no)[2] and FL.first(down[-78 * 12:], no)[2] and FL.first([b for b in down if not (b["date"].startswith("2026-12-29") and b["date"] > "2026-12-29 18:20")], no)[2]
      and FL.first([], no)[2], "٥ وما نقص من الشموع أو تأخّر لا يُقرَّر عليه", FL.first(gap, no)[2])
A = Account()
rows = run(A, down, start="12:31", stop="13:00")
check(len(rows) == 1 and rows[0]["bk"]["state"] == "skipped" and not A.log, "٥ب وما فات سعرُه يُسجَّل بلا أمر", rows[0]["bk"].get("why"))

# ٦ الإيقاف
off = {}
for name, s_ in (("أوقف", ledger(broker=False)), ("فُكّ", {**ledger(), "bk_meta": {"held": "x"}})):
    A = Account()
    off[name] = len(run(A, down, st=s_, stop="13:00")) + len(A.log)
A, live = Account(), BK.live
BK.live = lambda: True
off["الأساسي"] = len(run(A, down, stop="13:00")) + len(A.log) + (FL.view() is not None)
BK.live = live
A = Account(ask=9.0)
run(A, down, stop=(t0.astimezone(NY) + dt.timedelta(minutes=4)).strftime("%H:%M"))
hang = [o["ref"] for o in A.orders]
asyncio.run(BM.halt(T.load()))
check(not any(off.values()) and hang == ["saqr:flow:2026-12-29-SPY:in"] and not A.orders, "٦ لا أمرَ وقد أوقفه المالك أو فكّ الربط أو في الأساسيّ، والمعلَّقُ يُلغى بزرّ الإيقاف", (off, hang))

# ٧ الوصل
sch = src("backend/app/scheduler/scheduler.py")
job = sch[sch.index("async def job_flow_put"):sch.index("async def _saqr_lab")]
scr = src("frontend/src/components/saqr/SaqrBroker.tsx") + src("frontend/src/components/saqr/SaqrPlans.tsx")
hu = src("backend/app/services/broker_hunt.py")
check("FL.step()" in job and "except Exception" in job and 'minute="1-59/5", timezone="America/New_York"), id="flow_put"' in sch and '"flow_put": PG.seen(FL.view(), "flow")' in src("backend/app/services/saqr_trader.py") and "T.save" not in body
      and 'role={`${id}-flow`}' in scr and '<PlanBooks d={sl} id="sqb"' in scr and re.search(r"flow_put\?: HuntView", src("frontend/src/components/saqr/saqr.ts")) is not None, "٧ وظيفةٌ مستقلّةٌ كلَّ خمس دقائق، وتعرضه شاشةُ الوسيط")
check(hu.count('BM.ref("hunt"') == 0 and '"take_x": 0, "stop_x": 0.0, "run_x": RUN' in hu and 'r.get("stop_x", STOP)' in hu and (HU.RUN, HU.STOP) == (1.5, .5), "٧ب والصيدُ بخروجه هو كما قيس")
rows = next(v for v in json.loads(src("docs/saqr_hypotheses.json")).values() if isinstance(v, list))
check(any(h["id"] == "H160" and "D1156" in str(h) for h in rows), "٧ج وفرضيّتُه في السجلّ")
print("\nالنتيجة:", "نظيف ✔" if not fail else "فيها عيب ✘")
sys.exit(fail)

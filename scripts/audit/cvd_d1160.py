#!/usr/bin/env python3
"""حارسُ D1160 — مسارُ CVD D7M على الحساب التجريبيّ (المالك 2026-12-24: «ابنِ مسار CVD D7M»).

شموعٌ مصنوعةٌ تُسأل بها دالّةُ الخادم وملفُّ القياس معاً، وحسابٌ وهميٌّ أمامه حدودُ البوّابة:

  ١ لونُ اليوم هو نفسُه في القياس والخادم شمعةً شمعة: الوقتُ والجهةُ والسعر؛ والقراءاتُ السبع واحدةٌ للمسارين
  ٢ الحدُّ والثمنُ ثمنُ القياس، والعرضُ نقطتان ثمّ نقطةٌ ثمّ لا شيء بقدر الرصيد
  ٣ الأخضر: أمرٌ واحدٌ بعقدي XSP لليوم نفسِه، ويُحسم بالإغلاق الرسميّ بلا بيع، والرصيدُ يزيد وينقص بقدره
  ٤ الأحمر: بوتٌ واحدٌ على SPY بلا هدفٍ ولا وقف، ويُباع 15:55، ولا يمسّ رصيدَ الأخضر
  ٥ ما زاد ثمنُه لا يُدفع، وما تأخّر خبرُه لا يُختلق، ومتى نفد الرصيدُ طُويت الدورة
  ٦ لا شراءَ بلا لونٍ مكتمل ولا بعد فواته ولا في نصف الجلسة ولا بشموعٍ ناقصة ولا بسعرٍ قديم
  ٧ إيقافُ المالك أو فكُّ الربط أو الحسابُ الأساسيّ: لا أمر، والمعلَّقُ يُلغى
  ٨ عقداه المنتهيان اليومَ لا يُربكان الامتحانَ ولا الخطّةَ السريعة ولا محفظةَ صقر
  ٩ وظيفةٌ مستقلّة، ودفترٌ وحدَه، وتعرضه شاشةُ الوسيط، والصيدُ والتدفّقُ على حالهما
  ١١ (‏D1162) والدايفرجنسُ الخفيُّ مع الترند يشتري كالأخضر: شموعُه هي نفسُها في القياس والخادم، في أسبوعٍ صاعدٍ وحدَه وحتى 13:55، وأوّلُ إشارةٍ وحدَها
  ١٠ (‏D1161) والأحمرُ لا يُشترى إلا وأسبوعُ المؤشّر هابط: لونُ الأسبوع هو نفسُه في القياس والخادم، والأخضرُ على حاله

    python3 scripts/audit/cvd_d1160.py
"""
import asyncio
import copy
import datetime as dt
import importlib.util
import json
import os
import random
import sys
import tempfile
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d1160_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
from app.core.config import settings                # noqa: E402
from app.services import broker_cvd as CV           # noqa: E402
from app.services import broker_drill_idx as BX     # noqa: E402
from app.services import broker_fast as FA          # noqa: E402
from app.services import broker_flow as FL          # noqa: E402
from app.services import broker_hunt as HU          # noqa: E402
from app.services import broker_ibkr as BK          # noqa: E402
from app.services import broker_mirror as BM        # noqa: E402
from app.services import live_quote as LQ           # noqa: E402
from app.services import market_data as MD          # noqa: E402
from app.services import saqr_range as RG           # noqa: E402
from app.services import saqr_rebound as RB         # noqa: E402
from app.services import saqr_spread as SS          # noqa: E402
from app.services import saqr_trader as T           # noqa: E402

spec = importlib.util.spec_from_file_location("sp_bridge", ROOT / "docker/ibgw/bridge.py")
BR = importlib.util.module_from_spec(spec)
spec.loader.exec_module(BR)
NY, UTC, RYD, DAY = ZoneInfo("America/New_York"), dt.timezone.utc, ZoneInfo("Asia/Riyadh"), "2026-12-29"
settings.IBKR_BRIDGE_TOKEN = "t0k"
BM.LOOK_S = 0
fail = 0
src = lambda p: (ROOT / p).read_text(encoding="utf-8")                # noqa: E731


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
    return dt.datetime(*map(int, str(day).split("-")), h, m, 20, tzinfo=NY).astimezone(UTC)


def walk(seed, last=DAY, n=62, tail=None, drift=0.0):
    """شموعُ خمس دقائق لـ‏n جلسةً كاملة — و‏tail مسارُ اليوم الأخير."""
    r, px, out = random.Random(seed), 690.0, []
    for d in days_to(last, n):
        px *= 1 + drift + r.gauss(0, .003)
        for k in range(78):
            o = px
            px *= 1 + (tail(k) + r.gauss(0, .0002) if tail and str(d) == last else r.gauss(0, .0006))
            t = (dt.datetime(d.year, d.month, d.day, 9, 30, tzinfo=NY) + dt.timedelta(minutes=5 * k)).astimezone(RYD)
            w = abs(r.gauss(0, .0003)) * px
            out.append({"date": t.strftime("%Y-%m-%d %H:%M"), "open": o, "high": max(o, px) + w, "low": min(o, px) - w, "close": px, "volume": 1e5 * (.5 + r.random())})
    return out


# ١ القياسُ والخادم على الشموع نفسِها
sys.path.insert(0, str(ROOT / "scripts/research/saqr_paths"))
sys.argv = ["x"]
import cvd_pair as W                                 # noqa: E402
import flow_agree as FG                              # noqa: E402
np = W.np
SHAPE = {0: lambda k: .0009, 1: lambda k: -.0009, 2: lambda k: -.0008 if k < 6 else .0011, 3: lambda k: .0008 if k < 6 else -.0011, 4: lambda k: .0006 if k % 2 else -.0006}
same, diff, said = 0, [], {1: 0, -1: 0, 0: 0}
for seed in range(60):
    b = walk(seed, tail=SHAPE[seed % 5])
    A = np.array([[x["open"], x["high"], x["low"], x["close"], x["volume"]] for x in b]).reshape(-1, 78, 5)
    sig = W.signal(A, FG.agree(A).sum(2), back=CV.BACK, start=61)[-1]
    k = next((k for k in range(W.LO, W.HI) if sig[k]), None)
    want = (None, 0) if k is None else (at(DAY, "09:30").replace(second=0) + dt.timedelta(minutes=5 * (k + 1)), int(sig[k]))
    t, s, c, err = CV.look(b, at(DAY, "16:00"))
    said[want[1]] += 1
    if (t, s) == want and (k is None or abs(c - A[-1, k, 3]) < 1e-9):
        same += 1
    else:
        diff.append((seed, want, t, s, err))
check(same == 60 and min(said.values()) >= 8, "١ لونُ اليوم ووقتُه وسعرُه هي نفسُها في القياس والخادم", f"{same} من 60 · أخضر {said[1]} أحمر {said[-1]} بلا لون {said[0]}" + (f" — {diff[:2]}" if diff else ""))
check((CV.NEED, CV.TIMES) == W.signal.__defaults__[:2] and (CV.FROM, CV.TO) == (570 + 5 * (W.LO + 1), 570 + 5 * W.HI) and W.pair.__defaults__[0] == CV.FAR and "round(px * .9975)" in src("scripts/research/saqr_paths/cvd_pair.py") and CV.RED == .0025,
      "١ب وثوابتُها واحدة")
b = walk(7)
A = np.array([[x["open"], x["high"], x["low"], x["close"], x["volume"]] for x in b]).reshape(-1, 78, 5)
G, mine = FG.agree(A)[-1].sum(1), [sum(s) for _, _, s in FL.reads(FL.days(b, at(DAY, "16:00")))]
check([int(x) for x in G] == mine, "١ج والقراءاتُ السبع هي قراءاتُ القياس في كلّ شمعةٍ من اليوم")
ts = src("frontend/src/lib/indicators.ts")
i = ts.index("cvdCum")
check("0.5 * (tw + bw + (cond ? 2 * body : 0)) / (tw + bw + body)" in ts[i:i + 1500] and abs(CV.delta(10, 12, 9, 11, 100) - 100 * .5 * (2 + 2) / 3) < 1e-9 and abs(CV.delta(11, 12, 9, 10, 100) + 100 * .5 * (2 + 2) / 3) < 1e-9 and CV.delta(5, 5, 5, 5, 8) == 4,
      "١د ودلتا الشمعة بنصّ مؤشّر المالك في التطبيق")

# ٢ الثمن
bad = []
for h in (.7, 1.0, 1.7, 2.5):
    for v in (9.5, 14.0, 27.0):
        w, x = FL.span(v, h), 738.0
        k = round(x * np.exp(-.5 * w))
        for wd in (1, 2):
            c, _ = W.pair(np.array([[[x] * 5] * 78]), np.full((1, 78), x), np.full((1, 78), w), np.array([0]), np.array([10]), x, wd)
            if abs((c[0] - W.FEE) / 100 - CV.pair(x, k, w, wd)) > 1e-9 or CV.choose(7380.0, v, h, 250.0)["k"] != k:
                bad.append((h, v, wd))
g2, g1, g0 = (CV.choose(7380.0, 11.0, 1.0, c) for c in (250.0, 120.0, 60.0))
check(not bad and (g2["w"], g1["w"], g0) == (2, 1, None) and g2["cap"] <= g2["est"] + .051 and g1["cap"] <= g1["est"] + .031, "٢ والحدُّ والثمنُ ثمنُ القياس، والعرضُ بقدر الرصيد", (g2, g1))


class Account:
    """حسابٌ أمامه حدودُ البوّابة: الشراءُ يُنفَّذ متى كان العرضُ في حدّه، والبيعُ المؤجَّلُ بوقته — ولكلّ عقدٍ مركزُه."""

    def __init__(self, ask=1.0, bid=.95, pair=None, lag=0):
        self.ask, self.bid, self.pair, self.lag, self.now = ask, bid, pair, lag, None
        self.orders, self.fills, self.log, self.cancelled, self.pos, self.down = [], [], [], [], {}, False

    async def place(self, o):
        self.log.append(o)
        q, err = BR.check_order(o)
        if err or self.down:
            return None, err or "انقطاع"
        if not any(x["ref"] == o["ref"] for x in self.orders + self.fills):
            self.orders.append(dict(q))
            self.trade()
        return {"ref": o["ref"]}, None

    def _add(self, sym, exp, k, n):
        self.pos[(sym, exp, k)] = self.pos.get((sym, exp, k), 0) + n

    def trade(self):
        for o in list(self.orders):
            if o.get("sec") == "SPR":
                cost = self.pair if self.pair is not None else round(o["lmt"] - .02, 2)
                if cost > o["lmt"]:
                    continue
                hi = 2.0
                for k, side, px in ((o["strike"], "SLD", hi), (o["low"], "BOT", round(hi - (o["strike"] - o["low"]) + cost, 4))):
                    self.fills.append({"sec": "OPT", "sym": "XSP", "right": "P", "strike": k, "ref": o["ref"], "side": side, "qty": float(o["qty"]), "px": px, "fee": None if self.lag else 1.2})
                    self._add("XSP", o["expiry"], k, o["qty"] if side == "BOT" else -o["qty"])
            else:
                px = self.ask if o["side"] == "BUY" and self.ask <= o["lmt"] else self.bid if o["kind"] == "MKT" and self.now.astimezone(NY).strftime("%Y%m%d %H:%M:%S") >= o["gat"][:17] else None
                if px is None:
                    continue
                self.fills.append({"sec": "OPT", "sym": o["sym"], "ref": o["ref"], "side": "BOT" if o["side"] == "BUY" else "SLD", "qty": float(o["qty"]), "px": px, "fee": .65})
                self._add(o["sym"], o["expiry"], o["strike"], o["qty"] if o["side"] == "BUY" else -o["qty"])
            self.orders.remove(o)

    async def cancel(self, prefix):
        self.cancelled.append(prefix)
        self.orders = [o for o in self.orders if not o["ref"].startswith(prefix)]
        return {"cancelled": 1}, None

    async def snapshot(self, wait=30.0):
        if self.down:
            return None, "انقطاع"
        pos = [{"sym": s, "sec": "OPT", "right": "P", "expiry": e, "strike": float(k), "qty": float(n), "avg": 100.0, "px": 1.0} for (s, e, k), n in self.pos.items() if n]
        return {"paper": True, "account": "DU•••67", "positions": pos, "orders": copy.deepcopy(self.orders), "fills": copy.deepcopy(self.fills), "history": [], "summary": {}}, None


def ledger(**kw):
    st = T.fresh(250.0, True, "us")
    st["settings"] = {"dip": True, "rng": True, "broker": True, **kw}
    return st


def run(A, bars, day=DAY, start="09:31", stop="16:00", st=None, before=None, fresh=True, vol=11.0, close=None, lag=0, old=0):
    """يومٌ كامل: وظيفةُ الخمس دقائق، ثمّ دقائقُ الإغلاق وما بعده بوظيفتها."""
    if fresh and os.path.exists(CV._path()):
        os.remove(CV._path())
    st = st or ledger()
    T.load = lambda market="us": st
    BK.place, BK.cancel, BK.snapshot = A.place, A.cancel, A.snapshot
    now, end = at(day, start), at(day, stop)

    async def get(sym, tf):
        assert (sym, tf) == ("SPY", "5m")
        return [b for b in bars if dt.datetime.strptime(b["date"], "%Y-%m-%d %H:%M").replace(tzinfo=RYD) <= now - dt.timedelta(minutes=lag)]

    async def quotes(syms):
        px, t = (await get("SPY", "5m"))[-1]["open"], now.timestamp() - 5 - old
        if now >= at(day, "16:00") and close:
            px = close / 10
        return {"SPY": {"regularMarketPrice": px, "regularMarketTime": t}, "^GSPC": {"regularMarketPrice": px * 10, "regularMarketTime": t}, "^VIX1D": {"regularMarketPrice": vol, "regularMarketTime": t - 900}}
    MD.market_service.get_bars, LQ.must_quotes = get, quotes
    while now < end:
        hm = now.astimezone(NY)
        A.now, T._now = now, lambda: now
        if before:
            before(hm.strftime("%H:%M"))
        A.trade()
        if hm.hour < 16 and hm.minute % 5 == 1:
            asyncio.run(CV.step())
        if hm.hour in (12, 15, 16):
            asyncio.run(CV.tick())
        now += dt.timedelta(minutes=1)
    return CV.load()


up, down, flat = walk(3, tail=SHAPE[0]), walk(3, tail=SHAPE[1], drift=-.0008), walk(3, tail=lambda k: .0006 if k % 2 else -.0006)
tg, sg, cg, _ = CV.look(up, at(DAY, "16:00"))
tr, sr, cr, _ = CV.look(down, at(DAY, "16:00"))
check((sg, sr) == (1, -1), "٣ يومُ صعودٍ أخضر ويومُ هبوطٍ أحمر", (tg.astimezone(NY).strftime("%H:%M"), tr.astimezone(NY).strftime("%H:%M")))

# ٣ الأخضر
A, st = Account(), ledger()
frozen = copy.deepcopy({k: v for k, v in st.items() if k != "bk_meta"})
d = run(A, up, st=st, stop="15:00")
r, buys = d["pairs"][0], [o for o in A.log if o["side"] == "BUY"]
check(len(A.log) == len(buys) == len(d["pairs"]) == 1 and not d["rows"] and buys[0]["sec"] == "SPR" and buys[0]["ref"] == f"saqr:cvd:{DAY}-g:in" and buys[0]["expiry"] == "20261229" and buys[0]["qty"] == 1 and buys[0]["strike"] - buys[0]["low"] == 2
      and r["at"] == tg.isoformat() and dt.datetime.fromisoformat(r["opened"]) - tg == dt.timedelta(seconds=80) and r["state"] == "held" and d["cash"] == round(250 - 100 * r["px"] - 2.4, 2), "٣ب أمرٌ واحدٌ بعقدي XSP لليوم نفسِه، في الدقيقة التالية للّون", (r["k"], r["est"], r["cap"], r["px"], d["cash"]))
v = CV.view()
check(v["value"] == 250.0 and v["green"]["n"] == 0 and v["rows"][0]["side"] == "green" and v["rows"][0]["k"] == r["k"] * 10, "٣ج ورصيدُه في الشاشة لا ينقص بما دُفع في عقدين قائمين")
win = run(A, up, st=st, start="15:01", stop="16:50", fresh=False, close=(r["k"] + 3) * 10)
w = win["pairs"][0]
check(w["state"] == "done" and w["paid"] == 200 and w["pl"] == round(200 - 100 * r["px"] - 2.4, 2) and win["cash"] == round(250 + w["pl"], 2) and len(A.log) == 1, "٣د ويُحسم بالإغلاق الرسميّ بلا أمر بيع، ويزيد الرصيد", (w["pl"], win["cash"]))
A = Account()
run(A, up, stop="15:00")
mid = run(A, up, start="15:01", stop="16:45", fresh=False, close=(r["k"] - 1) * 10)["pairs"][0]["state"]
mid2 = run(A, up, start="16:46", stop="16:59", fresh=False, close=(r["k"] - 1) * 10)["pairs"][0]
check(mid == "held" and mid2["paid"] == 100, "٣هـ وبين الحدّين يُنتظر الرقمُ النهائيّ ويُدفع بقدره", mid2["pl"])
check({k: v for k, v in st.items() if k != "bk_meta"} == frozen and not HU.load()["rows"] and not FL.load()["rows"] and not FA.load()["rows"], "٣و ولا يمسّ محفظةَ صقر ولا الدفاترَ الأخرى")

# ٤ الأحمر
A = Account(ask=.8, bid=.02)
d = run(A, down, stop="15:50")
r = d["rows"][0]
sells = [(o["ref"].rsplit(":", 1)[1], o["kind"], o.get("gat")) for o in A.log if o["side"] == "SELL"]
check(len(d["rows"]) == 1 and not d["pairs"] and r["type"] == "put" and r["strike"] == round(r["S"] * .9975) and r["at"] == tr.isoformat() and sells == [("tx", "MKT", "20261229 15:55:00 US/Eastern")] and r["bk"]["state"] == "exits" and d["cash"] == 250,
      "٤ بوتٌ واحدٌ على SPY بلا هدفٍ ولا وقف، وبيعُه 15:55 مودَعٌ عند IBKR", (r["strike"], r["est"], r["ask"], sells))
keep, kept = CV.load(), FL.load()                                 # ‏D1167: وبوتُ التدفّق على العقد نفسِه وبيعُه مودَع ⇐ الدرجةُ التي تليه، ومتى خرج فالعقدُ نفسُه
flow = {"symbol": "SPY", "expiry": "2026-12-29", "strike": r["strike"], "date": "2026-12-29", "type": "put", "id": "x"}
got = []
for state in ("exits", "sent", "closed", "skipped"):
    FL.save({**kept, "rows": [{**flow, "bk": {"sleeve": "flow", "state": state}}]})
    CV.save({**keep, "rows": []})
    got.append((HU.free("SPY", "2026-12-29", r["strike"]), HU.free("SPY", "2026-12-30", r["strike"])))
FL.save({**kept, "rows": [{**flow, "bk": {"sleeve": "flow", "state": "exits"}}, {**flow, "strike": r["strike"] - 1, "bk": {"sleeve": "flow", "state": "open"}}]})
got.append(HU.free("SPY", "2026-12-29", r["strike"]))
FL.save(kept)
CV.save(keep)
K = r["strike"]
check(got == [(K - 1, K), (K - 1, K), (K, K), (K, K), K - 2] and "free=HU.free)" in Path(CV.__file__).read_text(encoding="utf-8") and "free=HU.free)" in Path(FL.__file__).read_text(encoding="utf-8"),
      "٤أ وما اختاره بوتُ التدفّق وبيعُه مودَعٌ لا يُشترى ثانيةً: لا يقبل الوسيطُ أمرين على جهتي عقدٍ واحد — فالدرجةُ التي تليه", got)
A.bid = 2.4
d = run(A, down, start="15:51", fresh=False)
b = d["rows"][0]["bk"]
check(b["state"] == "closed" and b["exit_px"] == 2.4 and b["pl"] == round(160 - 1.3, 2) and not any(A.pos.values()) and d["cash"] == 250 and CV.view()["red"] == {"n": 1, "wins": 1, "pl": b["pl"]} and CV.view()["value"] == 250,
      "٤ب ويُسجَّل بيعُه ونتيجتُه وحدَها، ورصيدُ الأخضر كما هو", CV.view()["rows"][0])
A = Account(ask=.8, bid=2.4)
run(A, down, stop="15:50")
A.orders.clear()                                                  # أسقط الوسيطُ البيعَ المودَع
d = run(A, down, start="15:51", fresh=False)
check(d["rows"][0]["bk"]["state"] == "closed" and not any(A.pos.values()), "٤ج وإن أُسقط البيعُ المودَع أُعيد قبل الإغلاق — فلا يُسلَّم أسهماً", d["rows"][0]["bk"].get("outs"))

# ٥ الثمنُ والانقطاع
A = Account(pair=1.99)
d = run(A, up, stop="13:00")
check(d["pairs"][0]["state"] == "missed" and d["cash"] == 250 and A.cancelled == [f"saqr:cvd:{DAY}-g:in"] and "فوق حد السعر" in d["why"], "٥ وما زاد ثمنُه لا يُدفع، ويُلغى بعد عشر دقائق", d["why"])
A = Account(lag=1)
d = run(A, up, stop="13:00")
check(d["pairs"][0]["state"] == "held" and d["pairs"][0]["fee"] == SS.FEE and d["pairs"][0]["fee_est"], "٥ب وعمولةٌ لم يصل خبرُها تُسجَّل المفروضةُ وتُوسَم")
A = Account()


def cut(hm, a=A):
    a.down = hm > (tg.astimezone(NY) + dt.timedelta(minutes=1)).strftime("%H:%M")


A.pair = 9.0
run(A, up, stop="16:00", before=cut)
nxt = "2026-12-30"
d = run(A, walk(3, last=nxt, tail=lambda k: 0.0), day=nxt, start="09:31", stop="10:00", fresh=False)
check(d["pairs"][0]["state"] == "lost" and d["past"] == [{"n": 1, "end": DAY, "value": None, "how": "lost"}] and d["cash"] == 250 and d["n"] == 2 and "pl" not in d["pairs"][0], "٥ج وما انقطع خبرُه حتى انتهى لا تُختلق له نتيجة", d["past"])
A = Account()
os.path.exists(CV._path()) and os.remove(CV._path())
CV.save({**CV.load(), "cash": 175.0})
run(A, up, stop="15:00", fresh=False)
d = run(A, up, start="15:01", stop="16:50", fresh=False, close=6000.0)
check(d["pairs"][0]["paid"] == 0 and d["past"][0]["how"] == "out" and d["past"][0]["value"] < CV.LOW and (d["n"], d["cash"]) == (2, 250.0), "٥د ومتى نفد الرصيدُ سُجّلت الدورةُ وبدأت التالية من 250$", d["past"])

# ٦ لا شراء
none = {}
A = Account()
d = run(A, flat, stop="13:00")
none["بلا لون"] = (len(A.log), d["days"][0]["side"], d["why"])
A = Account()
half = walk(3, last="2026-12-24", tail=SHAPE[0])
none["نصفُ جلسة"] = (len(A.log), len(run(A, half, day="2026-12-24", stop="13:00")["days"]))
A = Account()
none["متأخّرة"] = (len(A.log), len(run(A, up, stop="13:00", lag=30)["pairs"]))
A = Account()
d = run(A, up, stop="13:00", old=600)
none["سعرٌ قديم"] = (len(A.log), len(d["pairs"]), d["why"])
A = Account()
late = (tg.astimezone(NY) + dt.timedelta(minutes=16)).strftime("%H:%M")
d = run(A, up, start=late, stop="13:00")
none["فات سعرُها"] = (len(A.log), len(d["pairs"]), d["why"])
A = Account()
none["تاريخٌ قصير"] = (len(A.log), len(run(A, up[-78 * 18:], stop="13:00")["pairs"]))
check(all(v[0] == 0 for v in none.values()) and none["بلا لون"][1] == 0 and none["نصفُ جلسة"][1] == 0 and "فات" in none["فات سعرُها"][2], "٦ ولا شراءَ بلا لونٍ مكتمل، ولا بعد فواته، ولا بشموعٍ أو سعرٍ قديم، ولا في نصف الجلسة", none)
A = Account()
d = run(A, up)
check(len(A.log) == 1 and len(d["days"]) == 1, "٦ب وأوّلُ لونٍ في اليوم وحدَه — أمرٌ واحدٌ ولو بقي اللونُ ساعاتٍ")

# ٧ الإيقاف
off = {}
for name, s_ in (("أوقف", ledger(broker=False)), ("فُكّ", {**ledger(), "bk_meta": {"held": "x"}})):
    A = Account()
    off[name] = len(run(A, up, st=s_, stop="13:00")["pairs"]) + len(A.log)
A, live = Account(), BK.live
BK.live = lambda: True
off["الأساسي"] = len(run(A, up, stop="13:00")["pairs"]) + len(A.log) + (CV.view() is not None)
BK.live = live
hang = {}
for name, bars_, t in (("أخضر", up, tg), ("أحمر", down, tr)):
    A = Account(ask=9.0, pair=9.0)
    run(A, bars_, stop=(t.astimezone(NY) + dt.timedelta(minutes=4)).strftime("%H:%M"))
    was = [o["ref"] for o in A.orders]
    asyncio.run(BM.halt(T.load()))
    d = run(A, bars_, start=(t.astimezone(NY) + dt.timedelta(minutes=4)).strftime("%H:%M"), stop="13:00", fresh=False, st=ledger(broker=False))
    hang[name] = (was, len(A.orders), d["cash"], [r["state"] for r in d["pairs"]] or [r["bk"]["state"] for r in d["rows"]])
check(not any(off.values()) and all(len(v[0]) == 1 and v[1] == 0 and v[2] == 250 for v in hang.values()) and hang["أخضر"][3] == ["missed"], "٧ لا أمرَ وقد أوقفه المالك أو فكّ الربط أو في الأساسيّ، والمعلَّقُ يُلغى بزرّ الإيقاف", (off, hang))

# ٨ وعقودُ الدفاتر الأخرى المنتهيةُ اليوم
A = Account()
d = run(A, up, stop="13:00")
r = d["pairs"][0]
got = {}
for off_ in (-1, 0, 1, 2):                                        # الامتحانُ عند الحدّ نفسِه وجيرانِه: يتقاصّ العقدان في الحساب
    k = r["k"] + off_
    B = Account()
    for kk, n in ((r["k"], -1), (r["k"] - r["w"], 1), (k, -1), (k - 1, 1)):
        B._add("XSP", "20261229", kk, n)
    BX.save({**BX.load(), "rows": [{"k": k, "exp": DAY, "state": "held"}]})
    snap = asyncio.run(B.snapshot())[0]
    got[off_] = (sorted(SS.inside(SS.without(snap, DAY, SS.others("test", DAY)), DAY, [k])) == [float(k)], (r["k"], 2, 1) in SS.others("fast", DAY), (r["k"], 2, 1) in SS.others("main", DAY))
check(all(all(v) for v in got.values()) and "CV.tick()" in src("backend/app/scheduler/scheduler.py").split("job_saqr_auction")[1].split("BX.tick()")[0], "٨ وعقداه لا يُخفيان عقودَ الامتحان ولا الخطّة ولا محفظة صقر، ويُعرفان قبل أن يقرأ الامتحانُ مراكزَه", got)
os.remove(BX._path()) if os.path.exists(BX._path()) else None

# ١٠ الأسبوع
same, told = 0, {1: 0, -1: 0, 0: 0}
for seed in range(60):
    b = walk(seed, n=62 + seed % 5, last=str(days_to(DAY, 5)[seed % 5]), drift=(-.003, 0, .003)[seed % 3])
    ds, A = sorted({x["date"][:10] for x in b}), np.array([[x["open"], x["high"], x["low"], x["close"], x["volume"]] for x in b]).reshape(-1, 78, 5)
    want = W.chart([dt.date.fromisoformat(d) for d in ds], A, A[:, :, 3], np.full(len(A), .01))["هايكن آشي الأسبوع"][-1]
    got = CV.week(b, at(ds[-1], "11:00"))
    same, told[got] = same + (got == want), told[got] + 1
check(same == 60 and min(told[1], told[-1]) >= 15, "١٠ لونُ الأسبوع حتى إغلاق أمس هو نفسُه في القياس والخادم، في كلّ أيّام الأسبوع", f"{same} من 60 · {told}")
A, rise = Account(ask=.8, bid=.02), walk(3, tail=SHAPE[1], drift=.004)
d = run(A, rise)
check(CV.look(rise, at(DAY, "16:00"))[1] == -1 and CV.week(rise, at(DAY, "11:00")) == 1 and CV.week(down, at(DAY, "11:00")) == -1 and not A.log and not d["rows"] and len(d["days"]) == 1 and d["why"] == "اللون أحمر والأسبوع صاعد، فلا شراء.", "١٠ب والأحمرُ في أسبوعٍ صاعدٍ لا يُشترى، ويُقال سببُه مرّة", d["why"])
got = []
for g in (-.004, .004):
    A = Account()
    got.append((len(run(A, walk(3, tail=SHAPE[0], drift=g), stop="13:00")["pairs"]), len(A.log)))
check(got == [(1, 1), (1, 1)] and CV.week(up[-78 * 30:], at(DAY, "11:00")) == 0, "١٠ج والأخضرُ يُشترى في الأسبوعين، وتاريخٌ أقصرُ من ثمانية أسابيع لا يُقرأ منه لون", got)

# ١١ الدايفرجنس الخفيّ مع الترند
import rsi_trend as RT                               # noqa: E402
import inspect                                       # noqa: E402
Kof = lambda t: (t.astimezone(NY).hour * 60 + t.astimezone(NY).minute - 575) // 5   # noqa: E731
same, hits, pick, seen = 0, 0, {}, []
for seed in range(36):
    d_ = (.002, -.002)[seed % 4 == 3]
    b = walk(seed, drift=d_)
    X = np.array([[x["open"], x["high"], x["low"], x["close"], x["volume"]] for x in b])
    F, _ = RT.read(X[:, 1], X[:, 2], X[:, 3], np.sign(X[:, 3] - RT.ema(X[:, 3], 200)), L=3, keep=1)
    want, end = [k for k in range(78) if F["DH2"][-78:][k] > 0], at(DAY, "16:00")
    got = CV.hidden(b, end)
    ok = [Kof(t) for t, _ in got] == want and all(abs(c - X[-78 + k, 3]) < 1e-9 for (_, c), k in zip(got, want))
    same, hits = same + ok, hits + len(want)
    seen += [] if ok else [(seed, want, [Kof(t) for t, _ in got])]
    if not want or len(pick) == 3:
        continue
    (t_, s_, _, _), w_, in_ = CV.look(b, end), CV.week(b, end), [k for k in want if W.LO <= k < 53]
    kind = "بعد الظهر" if in_ and in_[0] > 31 and not s_ and w_ > 0 else "بعد أحمر" if in_ and s_ < 0 and w_ > 0 and in_[0] > Kof(t_) else "فات" if not in_ and max(want) >= 53 and not s_ and w_ > 0 else None
    if kind and kind not in pick:
        pick[kind] = (b, in_[0] if in_ else None)
check(same == 36 and hits >= 15, "١١ شموعُ الدايفرجنس هي نفسُها في القياس والخادم", f"{same} من 36 يوماً، فيها {hits}" + (f" — {seen[:2]}" if seen else ""))
sg_, rs_ = inspect.signature(RT.read).parameters, src("scripts/research/saqr_paths/cvd_pair.py")
rs_ = rs_[rs_.index("def path()"):rs_.index("def main()")]
check((CV.RSI, CV.RIGHT, CV.GAP) == (sg_["p"].default, sg_["R"].default, sg_["gap"].default) and "RT.ema(X[:, 3], 200)), L=3, keep=1)" in rs_ and (CV.TREND, CV.LEFT) == (200, 3) and "dv[:, 53:] = False" in rs_ and CV.DIV_TO == 570 + 5 * 53
      and not CV.hidden(walk(1)[:150], at(DAY, "16:00")), "١١ب وثوابتُه واحدة، وتاريخٌ قصيرٌ لا يُقرأ منه")
got = {}
for kind in ("بعد الظهر", "بعد أحمر", "فات"):
    b, k = pick.get(kind, (None, None))
    if b is None:
        got[kind] = None
        continue
    A = Account()
    d = run(A, b, stop="14:30")
    p = d["pairs"][0] if d["pairs"] else {}
    got[kind] = (len(A.log), p.get("by"), None if not p else Kof(dt.datetime.fromisoformat(p["at"])) - k, len(d["days"]), d["why"])
    if kind == "بعد الظهر":
        got["الشاشة"], keep_w = CV.view()["rows"][0]["by"], CV.week
        CV.week = lambda bars, now: -1                            # الشموعُ نفسُها والأسبوعُ هابط
        A = Account()
        d = run(A, b, stop="12:12")
        got["هابط"], CV.week = (len(A.log), len(d["pairs"]), len(d["days"]), d["why"]), keep_w
check(got["بعد الظهر"] == (1, "div", 0, 1, None) and got["بعد أحمر"] == (1, "div", 0, 1, None) and got["الشاشة"] == "div", "١١ج ويشتري أمراً واحداً ولو بعد الظهر أو بعد أحمرِ أسبوعٍ صاعد", {k: got[k] for k in ("بعد الظهر", "بعد أحمر")})
check(got["هابط"][:3] == (0, 0, 1) and got["فات"] and got["فات"][:2] == (0, None) and got["فات"][3] == 1, "١١د ولا شراءَ به في أسبوعٍ هابطٍ ولا بعد 13:55، ولا يُنتظر في الهابط", {k: got[k] for k in ("هابط", "فات")})

# ٩ الوصل
sch, body, scr = src("backend/app/scheduler/scheduler.py"), src("backend/app/services/broker_cvd.py"), src("frontend/src/components/saqr/SaqrBroker.tsx") + src("frontend/src/components/saqr/SaqrPlans.tsx")
job = sch[sch.index("async def job_cvd_day"):sch.index("async def _saqr_lab")]
check("CV.step()" in job and "except Exception" in job and 'second=20, timezone="America/New_York"), id="cvd_day"' in sch and '"cvd": CV.view()' in src("backend/app/services/saqr_trader.py") and "T.save" not in body and 'role={`${id}-cvd`}' in scr and '<PlanBooks d={sl} id="sqb"' in scr
      and "cvd?: CvdView" in src("frontend/src/components/saqr/saqr.ts"), "٩ وظيفةٌ مستقلّةٌ كلَّ خمس دقائق، وتعرضه شاشةُ الوسيط")
check(BM.gat_of("2026-12-29") == "20261229 15:45:00 US/Eastern" and 'r.get("last_min", LAST_MIN)' in src("backend/app/services/broker_hunt.py") and HU.LAST_MIN == 15 and '"take_x": 0, "stop_x": 0.0, "gat": SELL_AT, "last_min": LAST' in src("backend/app/services/broker_flow.py"), "٩ب والصيدُ والتدفّقُ بهدفهما ووقت بيعهما كما كانا")
rows = next(v for v in json.loads(src("docs/saqr_hypotheses.json")).values() if isinstance(v, list))
check(any(h["id"] == "H178" and "D1160" in str(h) for h in rows), "٩ج وفرضيّتُه في السجلّ")
print("\nالنتيجة:", "نظيف ✔" if not fail else "فيها عيب ✘")
sys.exit(fail)

#!/usr/bin/env python3
"""حارسُ D1130 — امتحانُ العقد اليوميّ على الحساب التجريبيّ (المالك 2026-12-23: «نعم أقبل… لا تتردّد الآن»).

حسابٌ وهميٌّ كحساب IBKR أمامه حدودُ الوسيط الحقيقيّة وشيفرةُ صقر نفسُها، ويُدار دقيقةً دقيقةً على أيّام التداول الآتية — وبينها جلسةٌ مختصرةٌ وعطلتان:

  ١ عقدان في الليلة بدرجتين مختلفتين، بأمرين يقبلهما الوسيط، حتى عشر عملياتٍ نظيفة ثمّ ينتهي وحده — والربحُ والخسارةُ بما نُفّذ وما دُفع
  ٢ الأمرُ والدرجةُ وحدُّ السعر هي ما يرسله مسارُ صقر — لا طريقَ ثانياً
  ٣ ما طلب السوقُ فيه أكثرَ من الحدّ لا يُعدّ خطأً ولا عملية، ويُلغى أمرُه بعد الإغلاق
  ٤ أمرٌ لم يصل، وعقدٌ نُفّذ وليس في الحساب، وعقدٌ بقي بعد انتهائه: يبدأ العدُّ من جديدٍ بسببه
  ٥ ردٌّ ضاع أو بوّابةٌ انقطعت ⇐ لا أمرَ ثانياً، ويُعرف التنفيذُ في اليوم التالي
  ٦ ينتظر قرارَ صقر ولا يشتري درجتَه، ولا يمسّ محفظتَه
  ٧ إيقافُ المالك الأوامرَ أو فكُّه الربطَ يوقفه ويلغي المعلَّق بلا خطأ، ولا يعمل على الأساسيّ ولا على حسابٍ غير تجريبيّ
  ٨ في عمل الدقيقة نفسِه بعد صقر، في محاولةٍ مستقلّة — وتقرؤه شاشةُ الوسيط

    python3 scripts/audit/drill_d1130.py
"""
import asyncio
import datetime as dt
import importlib.util
import os
import sys
import tempfile
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d1130_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
from app.core.config import settings                # noqa: E402
from app.services import broker_drill as BD         # noqa: E402
from app.services import broker_drill_idx as BX     # noqa: E402
from app.services import broker_ibkr as BK          # noqa: E402
from app.services import broker_mirror as BM        # noqa: E402
from app.services import saqr_range as RG           # noqa: E402
from app.services import saqr_trader as T           # noqa: E402

spec = importlib.util.spec_from_file_location("sp_bridge", ROOT / "docker/ibgw/bridge.py")
BR = importlib.util.module_from_spec(spec)
spec.loader.exec_module(BR)
NY, UTC = ZoneInfo("America/New_York"), dt.timezone.utc
settings.IBKR_BRIDGE_TOKEN = "t0k"
fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}{' — ' + str(detail) if detail != '' else ''}")


class Account:
    """العقدُ يُنفَّذ بسعر السوق متى كان دون حدّ الأمر، ويخرج من الحساب ليلةَ انتهائه — وكلُّ أمرٍ وكلُّ قراءةِ عرضٍ تمرّ بحدود الوسيط."""

    def __init__(self, ask=0.80):
        self.ask, self.own, self.orders, self.fills, self.log, self.cancelled = ask, {}, [], [], [], []
        self.down = self.fee_late = self.keep = False
        self.lose, self.refuse, self.name, self.paper = 0, False, "DU•••67", True

    async def place(self, o):
        self.log.append(o)
        q, err = BR.check_order(o)
        if err:
            return None, err
        if self.down:
            return None, "البوّابةُ غيرُ متّصلة"
        if any(x["ref"] == o["ref"] for x in self.orders + self.fills):
            return {"ref": o["ref"], "again": True}, None
        if self.refuse:
            return None, "رفضته IBKR (الرمز 201)"
        self.orders.append(dict(q))
        self.trade()
        if self.lose:
            self.lose -= 1
            return None, "لم تردّ البوّابةُ في وقتها"
        return {"ref": o["ref"], "again": False}, None

    def trade(self):
        for o in list(self.orders):
            if self.ask is not None and self.ask <= o["lmt"]:
                self.orders.remove(o)
                self.own[(o["expiry"], o["right"], o["strike"])] = self.ask * 100 + 0.178
                self.fills.append({"sec": "OPT", "sym": "XSPBW", "ref": o["ref"], "side": "BOT", "qty": 1.0, "px": self.ask, "fee": None if self.fee_late else 0.178})

    async def cancel(self, prefix):
        self.cancelled.append(prefix)
        n = len(self.orders)
        self.orders = [o for o in self.orders if not o["ref"].startswith(prefix)]
        return {"cancelled": n - len(self.orders)}, None

    async def quotes(self, legs):
        g, err = BR.check_quotes({"legs": legs})
        return (None, err) if err else ([{**x, "ask": 0.81, "bid": 0.78, "ask_size": 9, "type": 3} for x in g], None)

    async def snapshot(self, wait=30.0):
        if self.down:
            return None, "البوّابةُ غيرُ متّصلة"
        pos = [{"sec": "OPT", "sym": "XSPBW", "expiry": e, "right": r, "strike": k, "qty": 1.0, "avg": v, "px": 0.8} for (e, r, k), v in self.own.items()]
        return {"paper": self.paper, "account": self.name, "positions": pos, "orders": [dict(o) for o in self.orders], "fills": [dict(f) for f in self.fills], "history": [], "summary": {}}, None

    def night(self, day):
        self.fills, self.orders = [], []
        if not self.keep:
            self.own = {k: v for k, v in self.own.items() if k[0] > day.strftime("%Y%m%d")}


BOX, KEEP = {}, (RG.read, RG.close_of, T.load, T._now)


async def rd(now, end=None):
    BOX["asked"] = BOX.get("asked", 0) + 1
    return BOX["d"], BOX.get("err", "")


async def official(day, end, now):
    return BOX["close"].get(day, 7310.0) if BOX.get("close") is not None else None
RG.read, RG.close_of = rd, official
DAYS = [x for x in (dt.date(2026, 12, 23) + dt.timedelta(days=i) for i in range(30)) if T.us_clock(dt.datetime(x.year, x.month, x.day, 12, tzinfo=NY))]


def ledger(cash=1000.0, **kw):
    st = T.fresh(cash, True, "us")
    st["settings"] = {"dip": True, "rng": True, **kw}
    return st


def run(days, A, st=None, before=None, saqr=True, fresh=True):
    """أيّامٌ متتاليةٌ دقيقةً دقيقةً من عشر دقائق قبل الإغلاق إلى خمسٍ وعشرين بعده؛ وصقرُ يقرّر قبله في الدقيقة نفسِها."""
    if fresh and os.path.exists(BX._path()):
        os.remove(BX._path())
    st = st or ledger()
    T.load = lambda market="us": st
    BK.place, BK.cancel, BK.snapshot, BK.quotes = A.place, A.cancel, A.snapshot, A.quotes
    BOX.setdefault("d", {"closes": [7000.0] * 260, "px": 7310.0, "seen": 7310.0, "vol": 12.0, "fear": None})
    for i, x in enumerate(days):
        end = T.us_clock(dt.datetime(x.year, x.month, x.day, 12, tzinfo=NY))[1]
        for m in range(-10, 26):
            now = end + dt.timedelta(minutes=m, seconds=2)
            T._now = lambda: now.astimezone(UTC)
            if before:
                before(i, m)
            if saqr and m == -5:
                st["rng_meta"] = {"date": x.isoformat(), "done": True, "do": "none"}
            A.trade()
            asyncio.run(BX.tick())
        A.night(x)
    return BX.load()


# ١ عشرُ عمليات
BOX["close"] = {"2026-12-29": 7100.0}                            # ليلةٌ خاسرة: أُغلق المؤشّرُ دون الدرجتين
A, st = Account(), ledger()
d = run(DAYS[:9], A, st)
rows = d["rows"]
by = {r["exp"]: [y["pl"] for y in rows if y["exp"] == r["exp"]] for r in rows}
v = BX.view()
check(d["clean"] == 10 and d["done"] and len(rows) == 10 and all(r["state"] == "done" for r in rows) and [r["date"] for r in rows] == [x.isoformat() for x in DAYS[:5] for _ in (0, 1)] and rows[0]["exp"] == "2026-12-24"
      and rows[2]["date"] == "2026-12-24" and rows[2]["exp"] == "2026-12-28" and by["2026-12-24"] == [19.82, 19.82] and by["2026-12-29"] == [-80.18, -80.18] and not A.own and not A.orders,
      "١ عقدان كلَّ ليلةٍ حتى عشر عملياتٍ نظيفة ثمّ ينتهي وحده — والربحُ والخسارةُ بما نُفّذ وما دُفع، والخاسرُ عمليةٌ نظيفة", f"{DAYS[0]} إلى {rows[-1]['exp']} · {by}")
check(all(len({y["k"] for y in rows if y["date"] == r["date"]}) == 2 for r in rows) and all(r["ask"] == 0.81 and r["bid"] == 0.78 and r["fee"] == 0.18 for r in rows) and v["clean"] == 10 and v["done"] and len(v["rows"]) == 4
      and v["rows"][0]["exp"] == rows[-1]["exp"] and v["rows"][0]["k"] == rows[-1]["k"] * 10, "١ب ودرجتان مختلفتان، وعرضُ السوق وطلبُه وقتَ الشراء محفوظان، والأحدثُ أوّلاً في الشاشة", v["rows"][0])

# ٢ الطريقُ نفسُه
o, r = A.log[0], rows[0]
want = RG.one(7310.0, 12.0, down=RG.HOT_DOWN)
q = {"exp": "2026-12-24", "acct": "paper", "legs": []}
leg = {"id": "C", "right": "C", "k": r["k"], "cap": r["cap"], "qty": 1, "ref": o["ref"]}
src = (ROOT / "backend/app/services/saqr_range.py").read_text(encoding="utf-8")
mine = (ROOT / "backend/app/services/broker_drill_idx.py").read_text(encoding="utf-8")
check(o == RG.order(q, leg) and (r["k"], r["cap"]) == (want["k"], want["cap"]) and o["ref"] == "saqr:test:idx-2026-12-23-b:in" and o["qty"] == 1 and o["lmt"] == want["cap"] and "BK.place(order(q, g))" in src and mine.count("BK.place(") == 1
      and "BK.place(RG.order(" in mine and all(f"RG.{f}(" in mine for f in ("read", "one", "filled", "close_of", "paid")) and '"XSPBW"' not in mine,
      "٢ الأمرُ والدرجةُ وحدُّ السعر والقراءةُ والحسمُ من مسار صقر نفسِه", o)

# ٣ السوقُ أغلى من الحدّ
BOX["close"] = {}
A = Account(ask=0.97)
d = run(DAYS[:1], A)
check(d["clean"] == 0 and [r["state"] for r in d["rows"]] == ["missed"] * 2 and "طلب السوق فوق حدّ السعر" in d["why"] and "من جديد" not in d["why"] and A.cancelled == ["saqr:test:idx-2026-12-23"] and not A.orders and len({o["ref"] for o in A.log}) == 2,
      "٣ ما طلب السوقُ فيه أكثرَ من الحدّ يُلغى بعد الإغلاق، ولا يُعدّ خطأً ولا عملية", d["why"])
A.ask = 0.80
d = run(DAYS[1:3], A, fresh=False)
check(d["clean"] == 2 and d["why"] is None, "٣ب والليلةُ التالية تُعاد المحاولة", d["clean"])
two = [r["cap"] for r in d["rows"][-2:]]
A = Account(ask=round(sum(two) / 2, 2))
d = run(DAYS[:2], A)
check(two[0] < A.ask <= two[1] and [r["state"] for r in d["rows"]] == ["missed", "done", "missed", "held"] and d["clean"] == 1 and "7,270" in d["why"], "٣ج وإن بلغ أحدُ العقدين حدَّه وحده سُجّل وحده وعُدّ وحده", [two, A.ask, d["why"]])


# ٤ الأخطاء
def broken(**kw):
    A = Account()
    run(DAYS[:2], A)                                             # عمليتان نظيفتان وعقدا الليلة الثانية قائمان
    return A


A = broken()
c0 = BX.load()["clean"]
A.refuse = True
d = run(DAYS[2:3], A, fresh=False)
a4 = d["clean"], d["why"], [r["state"] for r in d["rows"][-2:]]
A = broken()
A.own = {}
d = run(DAYS[2:3], A, fresh=False)
b4 = d["why"], [r["state"] for r in d["rows"]]
A = Account()
A.keep = True
d = run(DAYS[:3], A)
c4 = d["why"]
check(c0 == 2 and a4[2] == ["missed"] * 2 and "لم يصل أمره إلى الوسيط (رفضته IBKR (الرمز 201))، فبدأ العدّ من جديد." in a4[1] and "نُفّذ وليس في الحساب، فبدأ العدّ من جديد." in b4[0] and b4[1][2:4] == ["lost"] * 2 and "باقٍ في الحساب بعد انتهائه، فبدأ العدّ من جديد." in c4,
      "٤ أمرٌ رُفض، وعقدٌ نُفّذ وليس في الحساب، وعقدٌ بقي بعد انتهائه: يبدأ العدُّ من جديدٍ ويُقال السبب", [a4, b4[0], c4])

# ٥ الانقطاع
A = Account()
A.lose, A.fee_late = 1, True
d = run(DAYS[:1], A)
e5 = len({o["ref"] for o in A.log}), len(A.own), [r["state"] for r in d["rows"]], [r["fee"] for r in d["rows"]]
A = Account()


def cut(i, m):
    A.down = i == 0 and m > -5 or i == 1 and m < 22                # أُرسل الأمران ثمّ انقطعت البوّابةُ حتى حُسم العقدان
d = run(DAYS[:2], A, before=cut)
f5 = [r["state"] for r in d["rows"]], d["why"]
A = Account()


def back(i, m):
    A.down = i == 0 and m > -5
A.fee_late = False
d = run(DAYS[:2], A, before=back)
g5 = d["clean"], [(r["state"], r["px"], r["fee"]) for r in d["rows"][:2]]
A = Account()
A.down = True
d = run(DAYS[:1], A)
check(e5 == (2, 2, ["held"] * 2, [RG.FEE] * 2) and f5[0][:2] == ["missed"] * 2 and "ولا يُعرف ما نُفّذ منه، فبدأ العدّ من جديد" in f5[1] and g5 == (2, [("done", 0.8018, 0.0)] * 2) and not d["rows"] and "ينتظر الاتصال بالوسيط" in d["why"] and d["day"] is None,
      "٥ ردٌّ ضاع لا يُنشئ أمراً ثانياً، والتنفيذُ يُعرف في اليوم التالي بعد الانقطاع، وما لا يُعرف يُقال، وبلا اتّصالٍ يُنتظر", [e5, f5, g5, d["why"]])

# ٦ صقرُ أوّلاً
A = Account()
none = run(DAYS[:1], A, saqr=False)
st = ledger()
st["rng_q"] = {"exp": "2026-12-24", "legs": [{"id": "C", "right": "C", "k": want["k"]}, {"id": "P", "right": "P", "k": want["k"] - 1}]}
BM.meta(st)
was = {k: str(x) for k, x in st.items() if k != "rng_meta"}
A = Account()
d = run(DAYS[:1], A, st)
ks = [r["k"] for r in d["rows"]]
check(not none["rows"] and none["day"] is None and want["k"] not in ks and ks == [want["k"] - 1, want["k"] - 2] and {k: str(x) for k, x in st.items() if k != "rng_meta"} == was,
      "٦ ينتظر قرارَ صقر، ولا يشتري درجةً اشتراها، ولا يمسّ محفظتَه", ks)

# ٧ الإيقاف
A = Account(ask=0.97)
st = ledger()


def off(i, m):
    if m == -3:
        st["settings"]["broker"] = False
        asyncio.run(BM.halt(st))
d = run(DAYS[:1], A, st, before=off)
h7 = [r["state"] for r in d["rows"]], d["why"], d["clean"], "saqr:test" in A.cancelled, len(A.log)
A = Account()
no = run(DAYS[:1], A, ledger(broker=False))["rows"], len(A.log)
hold = ledger()
BM.meta(hold)["held"] = "x"
no2 = run(DAYS[:1], A, hold)["rows"], len(A.log)
A.name, A.paper = "U•••67", False
no3 = run(DAYS[:1], A)["rows"], len(A.log)
live0, BK.live = BK.live, lambda: True
no4 = run(DAYS[:1], Account())["rows"], BX.view()
BK.live = live0
check(h7 == (["missed"] * 2, None, 0, True, 2) and no == no2 == no3 == ([], 0) and no4 == ([], None), "٧ إيقافُ الأوامر أو فكُّ الربط يوقفه ويلغي المعلَّق بلا خطأ، ولا أمرَ إلى الأساسيّ ولا إلى حسابٍ غير تجريبيّ", [h7, no, no2, no3, no4])

# ٨ في العمل نفسِه
from app.scheduler import scheduler as SC           # noqa: E402
ran = []


def fake(name, bad=False):
    async def f(*_a, market="us", **_k):
        ran.append(name)
        if bad:
            raise RuntimeError("عطل")
    return f


keep = T.auction, T.after_close, BD.tick, BX.tick
T.auction, T.after_close, BD.tick, BX.tick = fake("saqr"), fake("levels"), fake("shares", True), fake("idx", True)
asyncio.run(SC.job_saqr_auction())
T.auction, T.after_close, BD.tick, BX.tick = keep
first = [x for i, x in enumerate(ran) if x not in ran[:i]]
T.load = KEEP[2]
sl = T._sleeves(ledger())
check(first == ["saqr", "shares", "idx", "levels"] and sl and "drill" in sl and sl["drill_idx"] == BX.view(), "٨ في عمل الدقيقة نفسِه بعد صقر، وعطلُه لا يمسّ ما بعده — وتقرؤه شاشةُ الوسيط", first)
RG.read, RG.close_of, T.load, T._now = KEEP
ui = (ROOT / "frontend/src/components/saqr/SaqrBroker.tsx").read_text(encoding="utf-8")
check('data-role="sqb-drill-idx"' in ui and "sl?.drill_idx" in ui and all(f'{k}: "' in ui for k in ("retry", "sent", "held", "missed", "lost")), "٨ب وشاشتُه تقول حالَ كلّ عقد")
print("نظيف ✔" if not fail else "✘ أخفق")
sys.exit(fail)

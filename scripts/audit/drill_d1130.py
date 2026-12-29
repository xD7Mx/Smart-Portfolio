#!/usr/bin/env python3
"""حارسُ D1130 — امتحانُ العقد اليوميّ على الحساب التجريبيّ (المالك 2026-12-23: «نعم أقبل… لا تتردّد الآن»).

حسابٌ وهميٌّ كحساب IBKR أمامه حدودُ الوسيط الحقيقيّة وشيفرةُ صقر نفسُها، ويُدار دقيقةً دقيقةً على أيّام التداول الآتية — وبينها جلسةٌ مختصرةٌ وعطلتان:

  ١ خمسةُ أوامرَ في الليلة (‏D1136 · ‏D1137) وسادسٌ يعوّض ما لم يُشترَ في التي قبلها (‏D1145) بحدودٍ متجاورة، في كلٍّ عقدان يقبلهما الوسيط، حتى يكتمل العددُ ثمّ ينتهي وحده — والربحُ والخسارةُ بما نُفّذ وبالإغلاق الرسميّ
  ٢ القراءةُ والدرجةُ والأمرُ والحسمُ من ‏saqr_range و‏saqr_spread — لا طريقَ ثانياً، وحدُّ المسار محفوظٌ مع كلّ أمر
  ٣ ما طلب السوقُ فيه أكثرَ من الحدّ لا يُعدّ خطأً ولا عملية، ويُلغى أمرُه بعد الإغلاق
  ٤ أمرٌ لم يصل، وعقدٌ نُفّذ وليس في الحساب، وعقدٌ بقي بعد انتهائه: يبدأ العدُّ من جديدٍ بسببه
  ٥ ردٌّ ضاع أو بوّابةٌ انقطعت ⇐ لا أمرَ ثانياً، ويُعرف التنفيذُ في اليوم التالي — وسعرُه غيرُ متوفّر فلا ربحَ يُقال
  ٦ ينتظر قرارَ صقر ولا يمسّ محفظتَه
  ٧ إيقافُ المالك الأوامرَ أو فكُّه الربطَ يوقفه ويلغي المعلَّق بلا خطأ، ولا يعمل على الأساسيّ ولا على حسابٍ غير تجريبيّ
  ٨ في عمل الدقيقة نفسِه بعد صقر، في محاولةٍ مستقلّة — وتقرؤه شاشةُ الوسيط

    python3 scripts/audit/drill_d1130.py
"""
import asyncio
import datetime as dt
import importlib.util
import os
import re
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
from app.services import broker_big as BG           # noqa: E402
from app.services import broker_drill as BD         # noqa: E402
from app.services import broker_drill_idx as BX     # noqa: E402
from app.services import broker_fast as FA          # noqa: E402
from app.services import broker_goal as GO          # noqa: E402
from app.services import broker_ibkr as BK          # noqa: E402
from app.services import broker_mirror as BM        # noqa: E402
from app.services import saqr_range as RG           # noqa: E402
from app.services import saqr_spread as SS          # noqa: E402
from app.services import saqr_trader as T           # noqa: E402

spec = importlib.util.spec_from_file_location("sp_bridge", ROOT / "docker/ibgw/bridge.py")
BR = importlib.util.module_from_spec(spec)
spec.loader.exec_module(BR)
NY, UTC = ZoneInfo("America/New_York"), dt.timezone.utc
settings.IBKR_BRIDGE_TOKEN = "t0k"
SS.LOOK_S = 0
REAL = BX.NEED, BX.NIGHTS
BX.NEED, BX.NIGHTS, BX.NIGHT, BX.SPARE, BX.WAYS = 10, 2, 5, 0, BX.WAYS[:6]   # ‏D1158 · ‏D1223: العددُ ثلاثون في خمس ليالٍ وتسعةٌ في الليلة (‏exam_d1158.py) — وهنا الآليّةُ نفسُها بليلتين
fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}{' — ' + str(detail) if detail != '' else ''}")


class Account:
    """العقدان يُنفَّذان معاً متى كانت كلفتُهما دون حدّ الأمر، ويتقاصّ ما بيع في أمرٍ وما اشتُري في جاره، ويخرج ما بقي ليلةَ انتهائه — وكلُّ أمرٍ وكلُّ قراءةِ عرضٍ تمرّ بحدود الوسيط."""

    def __init__(self, ask=0.78):
        self.ask, self.own, self.orders, self.fills, self.log, self.cancelled = ask, {}, [], [], [], []
        self.down = self.fee_late = self.keep = False
        self.lose, self.refuse, self.name, self.paper = 0, False, "DU•••67", True
        self.full = None                                          # ‏D1181: أقائمةُ المراكز كاملة؟ (‏None لم يُقل)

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
            ask = self.ask(o["strike"]) if callable(self.ask) else self.ask
            if ask is None or ask > o["lmt"]:
                continue
            self.orders.remove(o)
            row = {"sym": "XSP", "expiry": o["expiry"], "ref": o["ref"], "qty": 1.0}
            self.fills.append({**row, "sec": "BAG", "right": None, "strike": None, "side": "BOT", "px": round(ask - 1, 2), "fee": None})
            for k, side, n, px in ((o["low"], "BOT", 1, 0.2), (o["strike"], "SLD", -1, round(1.2 - ask, 2))):
                key = o["expiry"], k
                self.own[key] = self.own.get(key, 0) + n
                self.fills.append({**row, "sec": "OPT", "right": "P", "strike": k, "side": side, "px": px, "fee": None if self.fee_late else 1.1})
            self.own = {k: v for k, v in self.own.items() if v}

    async def cancel(self, prefix):
        self.cancelled.append(prefix)
        n = len(self.orders)
        self.orders = [o for o in self.orders if not o["ref"].startswith(prefix)]
        return {"cancelled": n - len(self.orders)}, None

    async def quotes(self, legs):
        g, err = BR.check_quotes({"legs": legs})
        return (None, err) if err else ([{**x, "bid": round((x["strike"] - 700) / 5 + 0.05, 2), "ask": round((x["strike"] - 700) / 5 + 0.06, 2), "ask_size": 9, "type": 3} for x in g], None)

    async def snapshot(self, wait=30.0):
        if self.down:
            return None, "البوّابةُ غيرُ متّصلة"
        pos = [{"sec": "OPT", "sym": "XSP", "expiry": e, "right": "P", "strike": k, "qty": float(n), "avg": 30.0, "px": 0.3} for (e, k), n in self.own.items()]
        return {"paper": self.paper, "account": self.name, "positions": pos, "orders": [dict(o) for o in self.orders], "fills": [dict(f) for f in self.fills], "history": [], "summary": {}, **({} if self.full is None else {"full": self.full})}, None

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
                for b in (FA, GO, BG):                            # ‏D1213: والخططُ قرّرت ليلتَها — وترتيبُها مع الامتحان في ‏rehearsal_d1213.py
                    b.save({**b.load(), "day": x.isoformat()})
            A.trade()
            asyncio.run(BX.tick())
        A.night(x)
    return BX.load()


# ١ عشرُ عمليات
BOX["close"] = {"2026-12-28": 7265.0}                            # ليلةٌ بين الحدود: ما فوقه يُخسر، وعقدا 7,270 يدفعان نصفَهما، وما دونه يربح
A, st = Account(), ledger()
d = run(DAYS[:9], A, st)
rows = d["rows"]
by = {r["exp"]: {y["k"]: y["pl"] for y in rows if y["exp"] == r["exp"]} for r in rows}
v = BX.view()
check(d["clean"] == 10 and d["done"] and len(rows) == 10 and all(r["state"] == "done" for r in rows) and [r["date"] for r in rows] == [x.isoformat() for x in DAYS[:2] for _ in range(5)] and rows[0]["exp"] == "2026-12-24"
      and rows[5]["date"] == "2026-12-24" and rows[5]["exp"] == "2026-12-28" and by["2026-12-24"] == {k: 19.8 for k in (727, 726, 728, 725, 729)} and by["2026-12-28"] == {727: -30.2, 726: 19.8, 728: -80.2, 725: 19.8, 729: -80.2}
      and not A.own and not A.orders and all("out" in r and r["out"] for r in rows[:5]),
      "١ خمسةُ أوامرَ كلَّ ليلةٍ حتى عشر عملياتٍ نظيفةٍ في ليلتين ثمّ ينتهي وحده — والربحُ والخسارةُ بما نُفّذ وعمولتِه وبالإغلاق الرسميّ، وما بين الحدّين بقدره", [d["clean"], by])
check([r["k"] for r in rows[:5]] == [727, 726, 728, 725, 729] and all(r["quote"]["ask"] == 0.81 and r["quote"]["bid"] == 0.79 and r["quote"]["live"] is False and r["fee"] == 2.2 and r["px"] == 0.78 for r in rows) and v["clean"] == 10 and v["done"] and len(v["rows"]) == 5
      and v["rows"][0]["exp"] == rows[-1]["exp"] and v["rows"][0]["k"] == rows[-1]["k"] * 10, "١ب وخمسةُ حدودٍ متجاورة، وكلفةُ السوق وقتَ الشراء محفوظة، والأحدثُ أوّلاً في الشاشة", [(r["k"], r.get("quote"), r["fee"]) for r in rows[:5]])

# ٢ الطريقُ نفسُه
o, r = A.log[0], rows[0]
want = RG.one(7310.0, 12.0, down=RG.HOT_DOWN)
src = (ROOT / "backend/app/services/saqr_spread.py").read_text(encoding="utf-8")
mine = (ROOT / "backend/app/services/broker_drill_idx.py").read_text(encoding="utf-8")
check(o == SS.order(r, r) and r["k"] == want["k"] and o["ref"] == "saqr:test:idx-2026-12-23-a:in" and o["qty"] == 1 and o["lmt"] == BX.LIMIT == 0.95 and REAL == (30, 5) and r["rule"] == SS.one(7310.0, 12.0, down=RG.HOT_DOWN)["cap"] < BX.LIMIT
      and rows[4]["rule"] == SS.limit(7310.0, 12.0, 729) < r["rule"] and mine.count("BK.place(") == 1 and "BK.place(SS.order(" in mine and all(f"RG.{f}(" in mine for f in ("read", "one", "close_of")) and all(f"SS.{f}(" in mine for f in ("filled", "inside", "held", "paid", "limit"))
      and '"XSP' not in mine and "RG.one(" in src, "٢ القراءةُ والدرجةُ والإغلاقُ من مسار صقر، والأمرُ والتنفيذُ والحسمُ من عقديه — وحدُّ المسار محفوظٌ مع الأمر", [o, r["rule"]])

# ٣ السوقُ أغلى من الحدّ
BOX["close"] = {}
A = Account(ask=0.97)
d = run(DAYS[:1], A)
check(d["clean"] == 0 and [r["state"] for r in d["rows"]] == ["missed"] * 5 and "طلب السوق فوق حدّ السعر" in d["why"] and "من جديد" not in d["why"] and A.cancelled == ["saqr:test:idx-2026-12-23"] and not A.orders and [o["strike"] for o in A.log] == [727, 729, 725]
      and [r.get("err") for r in d["rows"]] == [None, SS.BUSY, SS.BUSY, None, None] and all(r["miss"] == "price" and "wait" not in r for r in d["rows"]),
      "٣ ما طلب السوقُ فيه أكثرَ من الحدّ يُلغى بعد الإغلاق، وجارُه الذي ينتظره لا يُرسل (‏D1166)، وأغلاها يخرج آخراً (‏D1213) — ولا تُعدّ خطأً ولا عملية", d["why"])
A.ask = 0.78
d = run(DAYS[1:3], A, fresh=False)
check(d["clean"] == 6 and d["why"] is None, "٣ب والليلةُ التالية تُعاد المحاولة", d["clean"])
A = Account(ask=lambda k: 0.97 if k in (725, 727) else 0.9)      # الأبعدُ والأوسطُ فوق الحدّ
d = run(DAYS[:2], A)
check([(r["k"], r["state"]) for r in d["rows"][:5]] == [(727, "missed"), (726, "missed"), (728, "missed"), (725, "missed"), (729, "done")] and [r["state"] for r in d["rows"][5:]] == ["missed"] * 4 + ["held"] * 2
      and d["clean"] == 1 and "7,250" in d["why"] and A.own == {("20261228", 730.0): -1, ("20261228", 728.0): 1},
      "٣ج وما بلغ حدَّه يُشترى وحده، وما تقاصّ من عقود الأوامر المتجاورة في الحساب لا يُظنّ غائباً", [[(r["k"], r["state"]) for r in d["rows"]], d["clean"], A.own])
A = Account(ask=lambda k: 0.97 if k == 725 else 0.78)             # ‏D1145: ليلةُ 23 ديسمبر نفسُها — أربعةٌ من خمسة، والفائتُ أعمقُها وأغلاها (‏D1213)
d = run(DAYS[:1], A)
A.ask = 0.78
d = run(DAYS[1:9], A, fresh=False)
six = [r for r in d["rows"] if r["date"] == "2026-12-24"]
check(d["clean"] == 10 and d["done"] and len(d["rows"]) == 11 and [r["k"] for r in six] == [727, 726, 728, 725, 729, 730] and all(r["state"] == "done" for r in six) and all(r["quote"] for r in six)
      and len(BX.view()["rows"]) == 6 and len({r["date"] for r in d["rows"]}) == 2, "٣د وما لم يُشترَ في ليلةٍ يُعوَّض بسادسٍ في التالية — فتكتمل العشرُ في ليلتين", [d["clean"], [(r["date"], r["k"], r["state"]) for r in d["rows"]]])


# ٤ الأخطاء
def broken(**kw):
    A = Account()
    run(DAYS[:2], A)                                             # خمسُ عملياتٍ نظيفة وعقودُ الليلة الثانية قائمة
    return A


A = broken()
c0 = BX.load()["clean"]
A = Account()
A.refuse = True
d = run(DAYS[:1], A)
a4 = d["clean"], d["why"], [r["state"] for r in d["rows"][-5:]]
A = broken()
A.own = {("20261228", 729.0): -1, ("20261228", 728.0): 1, ("20261228", 727.0): -1, ("20261228", 724.0): 1}   # غاب عقدا 7,280 وحدهما
d = run(DAYS[2:3], A, fresh=False)
b4 = d["why"], [(r["k"], r["state"]) for r in d["rows"][5:10]]
A = broken()                                                     # ‏D1181: ليلةُ 25 ديسمبر — القائمةُ «مراكز 0» والعقودُ في الحساب، ويقول الجسرُ إنّها ناقصة
A.own, A.full = {}, False
d = run(DAYS[2:3], A, fresh=False)
e4 = [r["state"] for r in d["rows"][:10]], d["clean"], d["why"], sum("out" in r for r in d["rows"][:10])
check(e4 == (["done"] * 10, 10, None, 0), "٤ب ‏D1181 وقائمةٌ ناقصةٌ لا يُحكم بها على عقدٍ أنّه غاب ولا أنّه خرج: لا يبدأ العدُّ من جديدٍ ويُحسم بالإغلاق الرسميّ", e4)
A = Account()
A.keep = True
d = run(DAYS[:3], A)
c4 = d["why"]
check(c0 == 5 and a4[0] == 0 and a4[2] == ["missed"] * 5 and "لم يصل أمره إلى الوسيط (رفضته IBKR (الرمز 201))، فبدأ العدّ من جديد." in a4[1] and "نُفّذ وليس في الحساب، فبدأ العدّ من جديد." in b4[0] and "7,280" in b4[0] and dict(b4[1])[728] == "lost" and [s for k, s in b4[1] if k != 728] == ["done"] * 4 and "باقٍ في الحساب بعد انتهائه، فبدأ العدّ من جديد." in c4,
      "٤ أمرٌ رُفض، وعقدٌ نُفّذ وليس في الحساب، وعقدٌ بقي بعد انتهائه: يبدأ العدُّ من جديدٍ ويُقال السبب", [a4, b4[0], c4])

# ٥ الانقطاع
A = Account()
A.lose, A.fee_late = 1, True
d = run(DAYS[:1], A)
e5 = len({o["ref"] for o in A.log}), len(A.own), [r["state"] for r in d["rows"]], [r["fee"] for r in d["rows"]]
A = Account()


def cut(i, m):
    A.down = i == 0 and m > -5 or i == 1 and m < 22                # أُرسلت الأوامرُ ثمّ انقطعت البوّابةُ حتى حُسمت العقود
d = run(DAYS[:2], A, before=cut)
f5 = [r["state"] for r in d["rows"]], d["why"]
A = Account()


def back(i, m):
    A.down = i == 0 and m > -5
A.fee_late = False
d = run(DAYS[:2], A, before=back)
g5 = d["clean"], [(r["state"], r["px"], r["fee"], r["pl"]) for r in d["rows"][:5]]
A = Account()
A.down = True
d = run(DAYS[:1], A)
check(e5 == (5, 2, ["held"] * 5, [SS.FEE] * 5) and f5[0][:5] == ["missed"] * 5 and "ولا يُعرف ما نُفّذ منه، فبدأ العدّ من جديد" in f5[1] and g5 == (5, [("done", None, None, None)] * 5) and not d["rows"] and "ينتظر الاتصال بالوسيط" in d["why"] and d["day"] is None,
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
check(not none["rows"] and none["day"] is None and ks == [727, 726, 728, 725, 729] and {k: str(x) for k, x in st.items() if k != "rng_meta"} == was,
      "٦ ينتظر قرارَ صقر، ولا يمسّ محفظتَه", ks)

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
check(h7 == (["missed"] * 5, None, 0, True, 2) and no == no2 == no3 == ([], 0) and no4 == ([], None), "٧ إيقافُ الأوامر أو فكُّ الربط يوقفه ويلغي المعلَّق بلا خطأ، ولا أمرَ إلى الأساسيّ ولا إلى حسابٍ غير تجريبيّ", [h7, no, no2, no3, no4])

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
ui = "".join((ROOT / f"frontend/src/components/saqr/{f}.tsx").read_text(encoding="utf-8") for f in ("SaqrBroker", "SaqrDeal"))      # ‏D1215: أسماءُ الأحوال في بطاقة العقد، وشاشةُ الوسيط تستوردها منها
check('data-role="sqb-drill-idx"' in ui and "sl?.drill_idx" in ui and re.search(r'import \{[^}]*\bNIGHT\b[^}]*\} from "\./SaqrDeal"', ui) and all(f'{k}: "' in ui for k in ("retry", "sent", "held", "missed", "lost")), "٨ب وشاشتُه تقول حالَ كلّ عقد")
print("نظيف ✔" if not fail else "✘ أخفق")
sys.exit(fail)

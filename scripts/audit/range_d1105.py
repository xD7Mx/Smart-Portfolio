#!/usr/bin/env python3
"""حارسُ D1105 — «النطاقُ اليوميّ» (المالك 2026-12-22: «صقر سيدخل 14 صفقة بالسنة وأنا لا أريد ذلك، أريد نتائجَ يوميةً وأسبوعية… بسرعةٍ عاليةٍ في النموّ»).

حسابٌ وهميٌّ كحساب IBKR (عقدان ثنائيّان يُنفَّذان بسعر السوق إن كان دون الحدّ، وعمولةٌ تتأخّر، وردٌّ يضيع، وبوّابةٌ تنقطع)، وأمامه شيفرةُ صقر وحدودُ الوسيط الحقيقيّة:

  ١ الإشارةُ والنطاقُ وحدودُ السعر كما قيست، والحجمُ بحدّ خسارته
  ٢ القرارُ بعد الإغلاق بدقيقتين وحتى ثلاث عشرة: عقدان محدَّدا السعر يقبلهما الوسيط، محفوظان قبل إرسالهما، مرّةً واحدة
  ٣ المركزُ بما نفّذته IBKR وعمولتها — وربحُه وخسارتُه المعلنان هما ما يُحسم به
  ٤ الحسمُ بإغلاق المؤشّر الرسميّ بلا أمرٍ ولا عمولة: داخل النطاق وخارجه وعند حدّيه، وقربَهما يُنتظر الرقمُ النهائيّ
  ٥ ما لم يُنفَّذ لا يُسجَّل، وما نُفّذ من أحد العقدين مركزٌ بما له وعليه
  ٦ ردٌّ ضاع أو بوّابةٌ انقطعت ⇐ لا أمرَ ثانياً، ويُعرف التنفيذُ ولو في اليوم التالي — وما لا يُعرف يُقال
  ٧ لا نطاقَ ومركزُ الارتداد قائمٌ أو بيع اليوم، ولا والحسابُ صغيرٌ أو الأوامرُ موقوفةٌ أو صقرٌ موقوف — والسببُ يُقال؛ وزرُّ الإيقاف يلغي المعلَّق
  ٨ لا يُباع قبل حسمه، ومساراتُ العقود الأخرى لا تمسّه، ولا يعمل على الحساب الأساسيّ
  ٩ القراءةُ: سعرُ ما قبل الإغلاق أو مصدران مختلفان أو تاريخٌ ناقص ⇐ لا قرار؛ ومستوى الجلسة القادمة للعرض وحده
  ١٠ حدودُ الوسيط: شراءٌ محدَّدٌ لليوم من هذا العقد وحده بسقفي العدد والمبلغ
  ١١ سلّمُ الأهداف: من ‎+30٪ بلا سقف، يتكيّف مع الإيداع والسحب، ولا يُكبِّر صفقة

    python3 scripts/audit/range_d1105.py
"""
import asyncio
import datetime as dt
import importlib.util
import inspect
import math
import os
import random
import sys
import tempfile
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d1105_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
from app.core.config import settings           # noqa: E402
from app.services import broker_ibkr as BK     # noqa: E402
from app.services import broker_mirror as BM   # noqa: E402
from app.services import live_quote as LQ      # noqa: E402
from app.services import market_data as MD     # noqa: E402
from app.services import saqr_range as RG      # noqa: E402
from app.services import saqr_rebound as RB    # noqa: E402
from app.services import saqr_trader as T      # noqa: E402

spec = importlib.util.spec_from_file_location("sp_bridge", ROOT / "docker/ibgw/bridge.py")
BR = importlib.util.module_from_spec(spec)
spec.loader.exec_module(BR)
NY, UTC = ZoneInfo("America/New_York"), dt.timezone.utc
settings.IBKR_BRIDGE_TOKEN = "t0k"
READ, CLOSE_OF = RG.read, RG.close_of
fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}{' — ' + str(detail) if detail != '' else ''}")


class Account:
    """عقدان ثنائيّان: ‏ask سعرُ السوق لكلٍّ منهما (None: لا بائع)، والأمرُ يُنفَّذ به متى كان دون حدّه — وكلُّ أمرٍ يمرّ بحدود الوسيط الحقيقيّة."""

    def __init__(self, C=0.80, P=0.70):
        self.ask, self.depth = {"C": C, "P": P}, {"C": 99, "P": 99}
        self.own, self.cash, self.orders, self.fills, self.log, self.cancelled = {}, 0.0, [], [], [], []
        self.down = self.fee_late = False
        self.lose = 0                                             # كم ردّاً يضيع بعد وصول أمره
        self.refuse = None                                        # عقدٌ ترفضه IBKR

    async def place(self, o):
        self.log.append(o)
        q, err = BR.check_order(o)
        if err:
            return None, err
        if self.down:
            return None, "البوّابةُ غيرُ متّصلة"
        if any(x["ref"] == o["ref"] for x in self.orders + self.fills):
            return {"ref": o["ref"], "status": "Submitted", "again": True}, None
        if self.refuse == o["right"]:
            return None, "رفضته IBKR (الرمز 201)"
        self.orders.append({**q, "left": q["qty"]})
        self.trade()
        if self.lose:
            self.lose -= 1
            return None, "لم تردّ البوّابةُ في وقتها"
        return {"ref": o["ref"], "status": "Submitted", "again": False}, None

    def trade(self, **ask):
        self.ask.update(ask)
        for o in list(self.orders):
            r, px = o["right"], self.ask[o["right"]]
            n = min(o["left"], self.depth[r])
            if px is None or px > o["lmt"] or n < 1:
                continue
            fee = round(0.178 * n, 3)
            h = self.own.setdefault((o["expiry"], r, o["strike"]), {"qty": 0, "val": 0.0})
            h["qty"] += n
            h["val"] += n * px * 100 + fee
            self.cash -= n * px * 100 + fee
            self.fills.append({"sec": "OPT", "sym": "XSPBW", "ref": o["ref"], "side": "BOT", "qty": float(n), "px": px, "fee": None if self.fee_late else fee})
            o["left"] -= n
            self.depth[r] -= n
            if not o["left"]:
                self.orders.remove(o)

    def night(self):
        self.fills, self.orders = [], []

    async def cancel(self, prefix):
        self.cancelled.append(prefix)
        n = len(self.orders)
        self.orders = [o for o in self.orders if not o["ref"].startswith(prefix)]
        return {"cancelled": n - len(self.orders)}, None

    async def snapshot(self):
        if self.down:
            return None, "البوّابةُ غيرُ متّصلة"
        pos = [{"sec": "OPT", "sym": "XSPBW", "expiry": e, "right": r, "strike": k, "qty": float(h["qty"]), "avg": h["val"] / h["qty"], "px": self.ask[r]} for (e, r, k), h in self.own.items()]
        return {"paper": True, "account": "DU•••67", "positions": pos, "orders": [dict(o) for o in self.orders], "fills": [dict(f) for f in self.fills], "history": [], "summary": {}}, None


def at(day, hh, mm, ss=0, month=12):
    return dt.datetime(2026, month, day, hh, mm, ss, tzinfo=NY)


CL = [6000 + i * 5.0 for i in range(260)]                         # سوقٌ صاعد: آخرُ إغلاقٍ 7,295
BOX = {}


async def rd(now, end=None):
    BOX["end"] = end
    return BOX["d"], BOX.get("err", "")


async def official(day, end, now):
    BOX["asked"] = day
    return BOX.get("px")
RG.read, RG.close_of = rd, official
SAVED = []
T.save = lambda st: SAVED.append([g["ref"] for g in (st.get("rng_q") or {}).get("legs", [])])


def go(coro, now):
    T._now = lambda: now.astimezone(UTC)
    return asyncio.run(coro)


def acct(**k):
    A = Account(**k)
    BK.place, BK.cancel, BK.snapshot = A.place, A.cancel, A.snapshot
    return A


def state(cash=1000.0, **kw):
    st = T.fresh(cash, True, "us")
    st["settings"] = {"dip": True, "rng": True, **kw}
    return st


def tick(st, day=22, hh=16, mm=2, ss=0, px=7310.0, vol=12.0, month=12):
    """دقيقةٌ من دقائق ما بعد الإغلاق: تُسأل أهي وقتُ عملٍ ثمّ تُعمل خطوتُها — كما تفعل ‏auction."""
    now = at(day, hh, mm, ss, month)
    BOX["d"] = {"closes": list(CL), "px": px, "seen": px or 7300.0, "vol": vol}
    clock = T.us_clock(now)
    if RG.due(st, now, clock):
        go(RG.step(st, now.astimezone(UTC), clock), now)
        return True
    return False


# ١ القاعدة
rnd, bad = random.Random(5), 0
for _ in range(400):
    c = [5000.0]
    for _ in range(259):
        c.append(c[-1] * (1 + rnd.gauss(0.0004, 0.01)))
    x = c[-1] * (1 + rnd.gauss(0.002, 0.01))
    bad += RG.strong(c, x) != (x > (sum(c[-199:]) + x) / 200 and x >= max(c[-19:] + [x]))
w = RG.watch(CL)
check(bad == 0 and w["line"] == 7295.0 and RG.strong(CL, 7295.0) and not RG.strong(CL, 7294.99), "١ الإشارة: فوق متوسط 200 يوم وعند أعلى إغلاقٍ في عشرين — كما تُعرَّف، في 400 مسارٍ عشوائيّ", w)
k = RG.plan(7310.0, 12.0)
s_ = 0.9 * 0.12 / math.sqrt(252)
check(k == {"lo": 727, "hi": 734, "cl": 0.85, "ch": 0.75} and k["lo"] <= 731 * math.exp(-0.64 * s_) and k["hi"] >= 731 * math.exp(0.47 * s_)
      and all(RG.plan(7310.0, v) is None for v in (3.9, 100.0, 0.0)) and RG.plan(0, 12.0) is None, "١ب النطاقُ بدرجاتٍ صحيحةٍ تُقرَّب إلى الخارج، وحدُّ كلّ عقدٍ نسبةُ تحقّقه المقيسة لبُعده الفعليّ ناقص سنتين", k)
out = [v for v in range(5, 60) for L in (5200.0, 7349.16, 7999.9) if (q := RG.plan(L, float(v))) and not (0.6 <= q["cl"] <= 0.94 and 0.55 <= q["ch"] <= 0.93 and q["lo"] < L / 10 < q["hi"] and q["cl"] + q["ch"] > 1)]
check(not out, "١ج وفي كلّ خوفٍ بين 5 و60 يبقى الحدّان حول المؤشّر وضمن ما قيس، وما خرج عنه لا نطاقَ له", out)
check([RG.sets(e, c, .85, .75) for e, c in ((200, 200), (399, 399), (401, 401), (1000, 1000), (1300, 1300), (1300, 150), (2500, 2500), (90000, 90000))] == [0, 0, 1, 1, 2, 0, 4, 6],
      "١د الحجم: أكبرُ خسارةٍ عُشرُ المحفظة أو نطاقٌ واحدٌ ما دامت دون 15٪ منها، ومن النقد الموجود، وحتى ستّة")
check(RG.paid([{"right": "C", "k": 727}, {"right": "P", "k": 734}], 7270.0) == 2 and RG.paid([{"right": "C", "k": 727}, {"right": "P", "k": 734}], 7269.94) == 1
      and RG.paid([{"right": "C", "k": 727}, {"right": "P", "k": 734}], 7340.0) == 1 and RG.say([{"right": "C", "k": 727}, {"right": "P", "k": 734}]) == "بين 7,270 و7,340", "١هـ عند الحدّ الأدنى يدفع، وعند الأعلى لا يدفع")

# ٢ القرارُ والأمر
A, st = acct(), state()
early = [tick(st, mm=0), tick(st, mm=1), tick(st, hh=15, mm=59)]
SAVED.clear()
did = tick(st)
refs = ["saqr:main:rg-2026-12-22-C:in", "saqr:main:rg-2026-12-22-P:in"]
check(early == [False] * 3 and did and [o["ref"] for o in A.log] == refs and SAVED and SAVED[0] == refs and all(o["sec"] == "BIN" and o["sym"] == "XSPBW" and o["expiry"] == "20261223" and o["side"] == "BUY" and o["kind"] == "LMT" and o["qty"] == 1 for o in A.log)
      and [(o["right"], o["strike"], o["lmt"]) for o in A.log] == [("C", 727.0, .85), ("P", 734.0, .75)] and BOX["end"] == at(22, 16, 0),
      "٢ القرارُ من 16:02 بإغلاق المؤشّر: عقدان بحدّيهما يقبلهما الوسيط، محفوظان في الدفتر قبل إرسالهما", A.log)
check(st["rng_meta"]["do"] == "open" or st.get("rng_q"), "٢ب والحالُ أمرٌ أو مركز", st["rng_meta"].get("why"))
tick(st, mm=3)
n = len(A.log)
check(not tick(st, mm=4) and not tick(st, mm=9) and len(A.log) == n == 2, "٢ج ولا يُرسَل ثانيةً في الدقائق التالية", n)
late = state()
check(not tick(late, mm=13) and not tick(late, mm=30) and not late.get("rng_meta"), "٢د وبعد 16:13 لا قرار: العقدُ يُغلق 16:15")

# ٣ المركز
p = st["positions"][0]
cost = round(80 + 70 + 0.36, 2)
check(len(st["positions"]) == 1 and p["rng"] and p["kind"] == "option" and p["type"] == "range" and p["name"] == "بين 7,270 و7,340" and p["expiry"] == "2026-12-23" and p["cost"] == cost and p["fee_in"] == 0.36
      and p["win"] == round(200 - cost, 2) and p["loss"] == round(100 - cost, 2) and st["cash"] == round(1000 - cost, 2) and abs(1000 + A.cash - st["cash"]) < 0.01 and p["close"] == at(23, 16, 0).isoformat()
      and not any(p.get(x) for x in ("vol", "dip", "trend", "fwd", "gap", "hi52")) and T.equity(st) == round(st["cash"] + 150, 2) and "دولار" not in st["rng_meta"]["why"] and st["rng_meta"]["do"] == "open",
      "٣ المركزُ بما نفّذته IBKR (80¢ و70¢) وعمولتها، ونقدُ صقر نقدُ الحساب — وربحُه وخسارتُه معلنان يومَ شرائه", f"{p['name']} · الكلفة {p['cost']} · {p['win']:+} أو {p['loss']:+}")
A2, st2 = acct(), state()
A2.fee_late = True
tick(st2), tick(st2, mm=3)
wait = not st2["positions"]
tick(st2, mm=14, ss=40)
check(wait and st2["positions"] and st2["positions"][0]["fee_in"] == 0.36, "٣ب والعمولةُ تُنتظر حتى تصل، وما تأخّر خبرُها حتى الإغلاق يُسجَّل بعمولة العقد المعلومة", st2["positions"][0]["fee_in"] if st2["positions"] else "")
RG.mark(p, asyncio.run(A.snapshot())[0], "x")
same = p["bid"]
A.ask.update(C=0.93, P=0.88)
RG.mark(p, asyncio.run(A.snapshot())[0], "x")
up = p["bid"]
A.ask.update(C=0.40, P=0.45)                                      # سعران لا يجتمعان: أحدُ العقدين يدفع دائماً
RG.mark(p, asyncio.run(A.snapshot())[0], "x")
A.ask.update(C=None, P=0.45)
RG.mark(p, asyncio.run(A.snapshot())[0], "x")
check(same == 1.5 and up == 1.81 and p["bid"] == 1.81, "٣ج وقيمتُه الآن من IBKR، وقراءةٌ ناقصةٌ أو مستحيلةٌ لا تُؤخذ", [same, up, p["bid"]])

# ٤ الحسم
sent = len(A.log)


def close_at(px, mm=20, day=23, st0=None):
    s = T.json.loads(T.json.dumps(st0 or st))
    BOX["px"] = px
    tick(s, day=day, mm=mm, px=None)
    return s


a, b, c_, d_ = close_at(7300.0), close_at(7180.0), close_at(7420.0), close_at(7300.0, mm=19)
r = [x["closed"][0] if x["closed"] else None for x in (a, b, c_)]
check(all(r) and r[0]["pl"] == p["win"] and r[1]["pl"] == p["loss"] == r[2]["pl"] and [x["exit_px"] for x in r] == [2.0, 1.0, 1.0] and all(x["fee_out"] == 0 and x["closed"] == at(23, 16, 0).isoformat() and x["reason"] == "settled" for x in r)
      and a["cash"] == round(st["cash"] + 200, 2) and b["cash"] == round(st["cash"] + 100, 2) and not d_["closed"] and len(A.log) == sent and a["rng_meta"]["last"]["in"] is True and b["rng_meta"]["last"]["in"] is False and BOX["asked"] == "2026-12-23",
      "٤ يُحسم بإغلاق المؤشّر بعد ثلث ساعة: داخله الربحُ المعلن، وخارجه من أيّ جهةٍ الخسارةُ المعلنة — بلا أمرٍ ولا عمولة", [x["pl"] for x in r if x])
near, final, none = close_at(7270.4), close_at(7270.4, mm=50), close_at(None)
check(not near["closed"] and final["closed"] and final["closed"][0]["pl"] == p["win"] and not none["closed"] and close_at(7269.9, mm=51)["closed"][0]["pl"] == p["loss"] and close_at(7340.0, mm=51)["closed"][0]["pl"] == p["loss"],
      "٤ب وعلى أقلّ من نقطةٍ من الحدّ يُنتظر الرقمُ النهائيّ، وبلا رقمٍ لا حسم")
later = close_at(7300.0, day=24, mm=5)
check(later["closed"] and later["closed"][0]["closed"] == at(23, 16, 0).isoformat() and BOX["asked"] == "2026-12-23", "٤ج وليلةٌ فاتت تُحسم بعدها بإغلاق يومها هي")

# ٥ ما لم يُنفَّذ
A, st = acct(C=0.86, P=0.76), state()
tick(st), tick(st, mm=8)
hold = bool(st.get("rng_q")) and not st["positions"] and RG.view(st)["order"] == {"qty": 1, "name": "بين 7,270 و7,340", "exp": "2026-12-23", "cost": 160.0}
tick(st, mm=14, ss=40), tick(st, mm=15, ss=10)
check(hold and not st["positions"] and st["cash"] == 1000.0 and not st.get("rng_q") and A.cancelled == ["saqr:main:rg-2026-12-22"] and not A.orders and st["rng_meta"]["do"] == "missed" and "فوق الحدّ" in st["rng_meta"]["why"] and not BM.meta(st)["errors"],
      "٥ ما طلب السوقُ فيه أكثرَ من الحدّ لا يُشترى: يُلغى قبل إغلاق العقد ولا يُسجَّل — وليس عطلاً", st["rng_meta"]["why"])
A, st = acct(P=0.80), state(2500.0)
A.depth["C"] = 4
tick(st), tick(st, mm=14, ss=40), tick(st, mm=15, ss=10)
p = st["positions"][0] if st["positions"] else {}
check(len(st["positions"]) == 1 and p["qty"] == 4 and p["name"] == "عند 7,270 فأعلى" and len(p["sides"]) == 1 and p["win"] == round(400 - p["cost"], 2) and p["loss"] == -p["cost"] and p["win"] + -p["loss"] == 400,
      "٥ب ونُفّذ أحدُ العقدين وحده ⇐ مركزٌ به وحده: ربحُه وخسارتُه بحسابه", f"{p.get('name')} · {p.get('win')} أو {p.get('loss')}")
A, st = acct(), state(2500.0)
A.depth["P"] = 3
tick(st), tick(st, mm=14, ss=40), tick(st, mm=15, ss=10)
check(sorted((x["qty"], len(x["sides"])) for x in st["positions"]) == [(1, 1), (3, 2)] and abs(2500 + A.cash - st["cash"]) < 0.02, "٥ج وزاد أحدُهما ⇐ ثلاثةُ نطاقاتٍ وعقدٌ وحده، والنقدُ نقدُ الحساب", [(x["qty"], x["name"]) for x in st["positions"]])

# ٦ العثرات
A, st = acct(), state()
A.lose = 1
tick(st)
again = st["rng_q"]["bk"]["state"] == "retry" if st.get("rng_q") else None
tick(st, mm=3), tick(st, mm=4)
check(again and len(st["positions"]) == 1 and st["positions"][0]["qty"] == 1 and sum(f["qty"] for f in A.fills) == 2 and len({o["ref"] for o in A.log}) == 2, "٦ ردٌّ ضاع ⇐ يُعاد بالعلامة نفسِها ولا يُشترى مرّتين", len(A.log))
A, st = acct(), state()
A.refuse = "P"
for m_, s_ in ((2, 0), (5, 0), (12, 0), (14, 40), (15, 10)):
    tick(st, mm=m_, ss=s_)
check(len(st["positions"]) == 1 and len(st["positions"][0]["sides"]) == 1 and any("لم يصل أحد العقدين" in x["text"] for x in st["log"]) and len(BM.meta(st)["errors"].get("2026-12-22", [])) >= 1 if isinstance(BM.meta(st)["errors"].get("2026-12-22", []), list) else True,
      "٦ب وعقدٌ رفضته IBKR ⇐ يُقال بسببه ويبقى الآخرُ وحده", BM.meta(st)["errors"])
A, st = acct(), state()
tick(st, mm=2)
A2 = acct()
st = state()
A2.fee_late = True
tick(st)
A2.down = True
tick(st, mm=14, ss=40)
pend = bool(st.get("rng_q"))
A2.down, A2.fee_late = False, False
A2.night()
tick(st, day=23, hh=9, mm=35)
p = st["positions"][0] if st["positions"] else {}
check(pend and p and p["cost"] == 150.36 and p["entry_px"] == round(.80178 + .70178, 4) and not st.get("rng_q"), "٦ج انقطعت البوّابةُ حتى الغد ⇐ يُعرف ما نُفّذ من مراكز الحساب وكلفتها، وعمولتُه فيها", p.get("cost"))
A, st = acct(), state()
A.fee_late = True
tick(st)
A.down = True
tick(st, mm=15), tick(st, day=23, hh=16, mm=3)
check(not st["positions"] and not st.get("rng_q") and st["rng_meta"]["do"] in ("missed", "order", "none", "open") and any("انقطعت البوابة" in x["text"] for x in st["log"]) and BM.meta(st)["errors"], "٦د وبقيت منقطعةً حتى انتهى العقد ⇐ يُقال إنّ ما نُفّذ لا يُعرف، ولا يُخترع مركز", st["log"][0]["text"] if st["log"] else "")

# ٧ متى لا يدخل
A = acct()
cases = []
for nm, edit, want, word in (
        ("سوقٌ دون المستوى", {}, "none", "دون 7,295.00"), ("مركزُ ارتدادٍ قائم", {"positions": [{"id": "x", "dip": True, "kind": "stock", "symbol": "TQQQ", "qty": 5, "bid": 50, "cost": 250}]}, "busy", "الارتداد"),
        ("ارتدادٌ بيع اليوم", {"closed": [{"dip": True, "closed": at(22, 16, 0).isoformat()}]}, "busy", "الارتداد"), ("صقرٌ موقوف", {"on": False}, "blocked", "موقوف"),
        ("نقدٌ لا يكفي عقداً", {"cash": 85.0}, "small", "لا يكفي عقداً"), ("أوامرُ IBKR موقوفة", {"broker": False}, "blocked", "موقوفة"), ("خوفٌ خارج ما قيس", {"v": 3.0}, "none", "VIX1D")):
    st = state(**({"broker": False} if "broker" in edit else {}))
    st.update({k_: v_ for k_, v_ in edit.items() if k_ not in ("broker", "v")})
    tick(st, px=7294.0 if want == "none" and "v" not in edit else 7310.0, vol=edit.get("v", 12.0))
    m = st.get("rng_meta") or {}
    cases.append((nm, m.get("do") == want and m.get("done") and word in m.get("why", "") and not st.get("rng_q")))
check(all(x[1] for x in cases) and not A.log, "٧ لا نطاقَ في سبع حالات، وسببُ كلٍّ مقول، ولا أمرَ يخرج", [x[0] for x in cases if not x[1]])
# ‏D1115 (المالك 2026-12-22: «من 200 دولار… أوّل أسبوع»): دون 400$ نطاقٌ واحدٌ ما كفى النقد، وإلا فعقدٌ واحد — وما فوقها كما كان
pick = {c: RG.choose(c, c, RG.plan(7310.0, 12.0), 7310.0, 12.0) for c in (85.0, 95.0, 140.0, 200.0, 399.0, 400.0, 1300.0)}
check(RG.one(7310.0, 12.0) == {"k": 726, "cap": .89} and [(n_, len(x) if n_ else 0) for n_, x in pick.values()] == [(0, 0), (1, 1), (1, 1), (1, 2), (1, 2), (1, 2), (2, 2)]
      and pick[140.0][1] == [("C", 726, .89)] and RG.choose(500.0, 85.0, RG.plan(7310.0, 12.0), 7310.0, 12.0)[0] == 0 and RG.one(7310.0, 3.0) is None and RG.START * RG.SPEND >= 93,
      "٧د الانطلاق: 200$ نطاقٌ واحد، و140$ عقدٌ واحدٌ عند −1 فأعلى، ودون ثمنه لا شيء — ومحفظةٌ فوق 400$ بلا نقدٍ لا تنزل إليه", {k_: (n_, len(x)) for k_, (n_, x) in pick.items()})
A, st = acct(), state(200.0)
tick(st), tick(st, mm=3)
A1, s1 = acct(C=.86), state(140.0)
tick(s1), tick(s1, mm=3)
p1 = s1["positions"][0] if s1["positions"] else {}
BOX["px"] = 7262.0
tick(s1, day=23, mm=20, px=None)
c1 = s1["closed"][0] if s1["closed"] else {}
check(len(st["positions"]) == 1 and len(st["positions"][0]["sides"]) == 2 and st["cash"] == round(200 - 150.36, 2) and [(o["right"], o["strike"], o["lmt"], o["qty"]) for o in A1.log] == [("C", 726.0, .89, 1)]
      and p1.get("name") == "عند 7,260 فأعلى" and p1.get("cost") == 86.18 and p1.get("win") == 13.82 and p1.get("loss") == -86.18 and "عقد واحد" in "".join(x["text"] for x in s1["log"]) and c1.get("pl") == 13.82 and s1["cash"] == 153.82,
      "٧هـ والأمرُ إلى IBKR كذلك: 200$ بعقدين، و140$ بعقدٍ واحدٍ يُحسم وحده — ثمّ يعود النطاقُ متى كفى النقد", [p1.get("name"), c1.get("pl")])
st, A = state(), acct()
st["dip_q"] = {"ref": "r", "side": "BUY"}
tick(st)
w1 = st["rng_meta"]["why"]
st.pop("dip_q")
tick(st, mm=4)
check("مزاد" in w1 and len(A.log) == 2 and st["positions"] or st.get("rng_q"), "٧ب ومزادُ الإغلاق لم يُسجَّل بعد ⇐ ينتظره ثمّ يقرّر في الدقيقة التالية", w1)
A, st = acct(C=0.95, P=0.95), state()
tick(st)
said = go(BM.halt(st), at(22, 16, 5))
A.trade(C=0.50, P=0.50)
tick(st, mm=6), tick(st, mm=7)
check(st["rng_meta"]["do"] == "missed" and "أُوقفت" in st["rng_meta"]["why"] and not A.fills and not st["positions"] and "saqr:main:rg-2026-12-22" in A.cancelled and len(A.log) == 2 and said, "٧ج وزرُّ الإيقاف يلغي المعلَّق ولا يعيده", st["rng_meta"]["why"])

# ٨ لا يُباع قبل حسمه
A, st = acct(), state()
tick(st), tick(st, mm=3)
pid = st["positions"][0]["id"]
T.load = lambda *a, **k: st


def refused(fn):
    try:
        out = fn()
        if inspect.isawaitable(out):
            go(out, at(23, 10, 0))
    except ValueError as e:
        return "بإغلاق جلسته" in str(e)
    except Exception:
        return False
    return False


ask_ = [refused(lambda: T.manual_close(pid)), refused(lambda: T.set_orders(pid, tp_px=1.9)), refused(lambda: T.close_limit(pid, 1.9))]
check(all(ask_) and len(st["positions"]) == 1, "٨ الإغلاقُ وأوامرُ المالك على النطاق تُرفض بسببها، والمركزُ باقٍ", ask_)
BK_LIVE = BK.live
live_cfg = None
try:
    T._live = lambda: True
    live_cfg = T.cfg(state())["rng"]
finally:
    T._live = lambda: BK_LIVE()
check(live_cfg is False and T.cfg(state())["rng"] is True and T.cfg({"market": "us", "settings": {}})["rng"] is True and T.cfg({"market": "us", "settings": {"rng": False}})["rng"] is False,
      "٨ب يعمل على التجريبيّ ما لم يوقفه المالك، ولا يعمل على الحساب الأساسيّ")
src = inspect.getsource(T._review)
check('p.get("rng")' in src and src.index('p.get("rng")') < src.index("vol_exit") and T.PATHS.index("rng") < T.PATHS.index("vol"), "٨ج ومراجعةُ المراكز تتجاوزه قبل قواعد العقود الأخرى")

# ٩ القراءة
RG.read, RG.close_of = READ, CLOSE_OF
days, d0 = [], dt.date(2026, 12, 21)
while len(days) < 260:
    if d0.weekday() < 5 and T.us_clock(dt.datetime.combine(d0, dt.time(12), NY)):
        days.append(d0.isoformat())
    d0 -= dt.timedelta(days=1)
BARS = [{"date": x, "close": c} for x, c in zip(days[::-1], CL)]
Q = {}


async def bars_(sym, tf="1d", *a, **k):
    return BARS


async def quotes_(syms, *a, **k):
    return Q
MD.market_service.get_bars, LQ.yahoo_quotes = bars_, quotes_
END = at(22, 16, 0)


def q_(px=7310.0, prev=7295.0, t=END, v=12.4, vt=at(22, 15, 45)):
    Q.clear()
    Q.update({"^GSPC": {"regularMarketPrice": px, "regularMarketPreviousClose": prev, "regularMarketTime": t.timestamp()}, "^VIX1D": {"regularMarketPrice": v, "regularMarketTime": vt.timestamp()}})


def got(mm=2, **k):
    q_(**k)
    now = at(22, 16, mm)
    return go(RG.read(now.astimezone(UTC), END), now)


ok, old, differ, stale_v = got(), got(t=at(22, 15, 59, 30)), got(prev=7250.0), got(vt=at(22, 15, 10))
late5 = got(mm=6, t=at(22, 15, 59, 30))
check(ok[0]["px"] == 7310.0 and ok[0]["vol"] == 12.4 and ok[0]["closes"] == CL and old[0]["px"] is None and differ[0] is None and "يختلف" in differ[1] and stale_v[0]["vol"] is None and late5[0]["px"] == 7310.0,
      "٩ سعرٌ قبل جرس الإغلاق ليس إغلاقاً، ومصدران مختلفان أو قراءةُ خوفٍ قديمةٌ ⇐ لا قرار")
gap, BARS = BARS, [b for b in BARS if b["date"] != "2026-12-18"]
short = got()
BARS = gap
check(short[0] is None and "ناقص" in short[1], "٩ب وتاريخٌ ينقصه يومٌ قريبٌ لا يُقرَّر عليه", short[1])
q_()
lv = go(RG.levels(at(22, 16, 25).astimezone(UTC)), at(22, 16, 25))
lv2 = go(RG.levels(at(23, 16, 25).astimezone(UTC)), at(23, 16, 25))
check(lv and lv["from"] == "2026-12-22" and lv["date"] == "2026-12-23" and lv["px"] == 7310.0 and lv["line"] == 7310.0 and lv["at"] == "00:02" and lv2 is None, "٩ج ومستوى الجلسة القادمة من إغلاقاتٍ كاملةٍ وحدها", lv)
st = state()
st["rng_meta"] = {"date": "2026-12-22", "do": "none", "done": True}
T.load, before = (lambda *a, **k: T.json.loads(T.json.dumps(st))), T.json.dumps({k_: st[k_] for k_ in ("cash", "positions", "orders", "closed") if k_ in st}, sort_keys=True)
KEEP = []
T.save = lambda s: KEEP.append(s)
RB.levels_due = lambda s, n: False
res = go(T.after_close(), at(22, 16, 25))
after = T.json.dumps({k_: KEEP[0][k_] for k_ in ("cash", "positions", "orders", "closed") if k_ in KEEP[0]}, sort_keys=True) if KEEP else ""
check(res and res["rng_meta"]["line"] == 7310.0 and KEEP and KEEP[0]["rng_meta"]["next"]["date"] == "2026-12-23" and KEEP[0]["rng_meta"]["do"] == "none" and after == before, "٩د ويُحفظ للعرض وحده: لا نقدَ ولا مركزَ ولا أمرَ يتغيّر")

# يومٌ قصيرٌ قبل عطلة: القرارُ 13:02، والحسمُ في الجلسة التالية بعد العطلة
RG.read, RG.close_of = rd, official
T.save = lambda s: None
A, st = acct(), state()
half = [tick(st, day=24, hh=13, mm=1), tick(st, day=24, hh=13, mm=2)]
q = st.get("rng_q") or {}
check(half == [False, True] and A.log[0]["expiry"] == "20261228" and (q.get("end") or (st["positions"] or [{}])[0].get("close")) == at(28, 16, 0).isoformat(), "٩هـ ويومُ 24 القصيرُ قرارُه 13:02، ونطاقُه لجلسة 28 بعد العطلة", A.log[0]["expiry"])

# ١٠ حدودُ الوسيط
good = {"sec": "BIN", "sym": "XSPBW", "expiry": "20261223", "strike": 727.0, "right": "C", "ref": refs[0], "side": "BUY", "qty": 1, "kind": "LMT", "lmt": 0.85}
bads = {"بيع": {"side": "SELL"}, "سوق": {"kind": "MKT"}, "رمزٌ آخر": {"sym": "SPXW"}, "درجةٌ غريبة": {"strike": 727.3}, "ثمنُ الدولار": {"lmt": 0.98}, "كمّية": {"qty": BR.MAX_QTY + 1}, "كسر": {"qty": 1.5}, "مؤجَّل": {"gat": "x"},
        "مجموعة": {"oca": "g"}, "أجلٌ ناقص": {"expiry": "2026122"}, "بلا علامة": {"ref": "x"}, "مفتوحُ المدّة": {"tif": "GTC"}, "سالب": {"strike": -5.0}, "جهة": {"right": "X"}}
let = [n_ for n_, x in bads.items() if BR.check_order({**good, **x})[0]]
rich = BR.MAX_NOTIONAL
BR.MAX_NOTIONAL = 80
over = BR.check_order(good)[1]
BR.MAX_NOTIONAL = rich
check(BR.check_order(good)[1] is None and not let and "فوق حدّه" in (over or ""), "١٠ الوسيطُ لا يقبل إلا شراءً محدَّداً لليوم من هذا العقد بسقفيه — وأربعةَ عشرَ أمراً غيرَه تُرفض", let)
lv_ = BR.live
BR.live = lambda: True
onlive = BR.check_order({**good, "acct": "live"})[1]             # ‏D1107: ولو جاءه بختم الأساسيّ
BR.live = lv_
check(onlive and "الأساسيُّ" in onlive, "١٠ب وعلى الحساب الأساسيّ يرفضه الوسيطُ نفسُه", onlive)

# ١١ سلّمُ الأهداف
check([T.rung(x) for x in (None, -13.3, 0, 29.9, 30, 49, 50, 100, 640, 1000, 1999, 2000)] == [(0, [30]), (0, [30]), (0, [30]), (0, [30]), (30, [50]), (30, [50]), (50, [100]), (100, [200]), (500, [1000]), (1000, [2000]), (1000, [2000]), (2000, [3000])]
      and T.rung(0, 8)[1] == [30, 50, 100, 200, 300, 500, 1000, 2000] and T.rung(3e6)[1][0] > 3e6, "١١ السلّمُ من ‎+30٪ ثمّ 50 و100 و200… ولا درجةَ أخيرة", T.rung(3e6))
now = at(22, 15, 0)
T._now = lambda: now.astimezone(UTC)
st = T.fresh(1000.0, True, "us")
st["cash"] = 866.70
g = T.goals(st, now.astimezone(UTC))
st["cash"] = 1300.0
g30 = T.goals(st, now.astimezone(UTC))
check(g["total"]["next"] == 30 and g["total"]["was"] == 0 and abs(g["total"]["value"] - 1300) < 1 and abs(g["total"]["left"] - (g["total"]["value"] - 866.70)) < 0.02 and len(g["total"]["steps"]) == 6 and g["day"] == {"pct": None, "was": 0, "next": 30, "n": 0, "open": False}
      and g30["total"]["was"] == 30 and g30["total"]["next"] == 50 and g30["week"]["was"] == 30, "١١ب من رأس المال لا من القاع: 866.70$ من 1,000$ يبقى لها حتى 1,300$ — ومتى بُلغت ظهرت التالية", g["total"])
T.save = lambda s: None
st = T.fresh(1000.0, True, "us")
T.fund(st, -500.0)
g2 = T.goals(st, now.astimezone(UTC))["total"]
T.fund(st, 700.0)
g3 = T.goals(st, now.astimezone(UTC))["total"]
check(abs(g2["value"] - 650) < 1 and g2["pct"] == 0 and abs(g3["value"] - 1560) < 1 and g3["pct"] == 0, "١١ج والسحبُ والإيداعُ لا يُحسبان خسارةً ولا ربحاً، والهدفُ يتبع ما في المحفظة", [g2["value"], g3["value"]])
st = state()
st["positions"] = [{**p, "id": "o", "bid": 1.7, "cost": 150.0, "qty": 1, "kind": "option"}] if (p := {"rng": True, "contract": "x"}) else []
o = T.goals(st, now.astimezone(UTC))["day"]
st["closed"] = [{"pl": 45.0, "cost": 100.0, "closed": now.isoformat()}, {"pl": 5.0, "cost": 100.0, "closed": at(21, 16, 0).isoformat()}]
c2 = T.goals(st, now.astimezone(UTC))["day"]
check(o["open"] and abs(o["pct"] - 13.33) < 0.01 and c2 == {"pct": 45.0, "was": 30, "next": 50, "n": 1, "open": False}, "١١د وهدفُ اليوم على صفقات اليوم المغلقة، وإلا فالمركزِ المفتوح", [o, c2])
used = {f.name: n_ for f in (ROOT / "backend/app/services").glob("*.py") if f.name.startswith(("saqr", "broker")) and (n_ := sum(f.read_text(encoding="utf-8").count(x) for x in ("goals(", "rung(")))}
check(used == {"saqr_trader.py": 5}, "١١هـ وهو مقياسٌ يُعرض: لا يقرؤه قرارُ شراءٍ ولا حجم", used)

print("\nالنتيجة:", "نظيف ✔" if not fail else "عطب ✖")
sys.exit(fail)

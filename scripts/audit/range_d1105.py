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
  ١٢ المرحلتان (‏D1116): دون نحو 400$ عقدُ الحدّ الأدنى وحده، ثمّ النطاقُ ومعه عقودُه — ومالُ عقد الليلة لا يُشترى به في ليلته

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
from app.services import saqr_spread as SS     # noqa: E402
from app.services import saqr_trader as T      # noqa: E402

spec = importlib.util.spec_from_file_location("sp_bridge", ROOT / "docker/ibgw/bridge.py")
BR = importlib.util.module_from_spec(spec)
spec.loader.exec_module(BR)
NY, UTC = ZoneInfo("America/New_York"), dt.timezone.utc
settings.IBKR_BRIDGE_TOKEN = "t0k"
READ, CLOSE_OF = RG.read, RG.close_of
RG.PAIR = False                                                   # ‏D1139: هنا العقدُ اليوميُّ وحده — ومسارُ العقدين معاً في ‏pair_d1139.py
CALLS, RG.CALLS = RG.CALLS, 0.0                                   # ‏D1116: من ١ إلى ١١ النطاقُ وحده — وعقودُه معه في ١٢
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
        self.dear = {}                                            # ‏D1116: سعرُ درجةٍ بعينها غيرُ سعر جهتها
        self.fee = lambda n: round(0.178 * n, 3)
        self.two = {}                                             # ‏D1139: العقدان معاً — كلفتُهما سعرُ «C»، والنقدُ يزيد بما حُصِّل

    async def place(self, o):
        self.log.append(o)
        q, err = BR.check_order(o)
        if err:
            return None, err
        if self.down:
            return None, "البوّابةُ غيرُ متّصلة"
        if any(x["ref"] == o["ref"] for x in self.orders + self.fills):
            return {"ref": o["ref"], "status": "Submitted", "again": True}, None
        if self.refuse in (o["right"], o["strike"]):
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
            r = "C" if o["sec"] == "SPR" else o["right"]
            px = self.dear.get(o["strike"], self.ask[r])
            n = min(o["left"], self.depth[r])
            if px is None or px > o["lmt"] or n < 1:
                continue
            fee = self.fee(n)
            if o["sec"] == "SPR":
                w = o["strike"] - o["low"]
                self.two[(o["expiry"], o["strike"], o["low"])] = n
                self.cash += n * (w - px) * 100 - fee
                self.fills += [{"sec": "OPT", "sym": "XSP", "right": "P", "strike": k, "ref": o["ref"], "side": s, "qty": float(n), "px": p, "fee": None if self.fee_late else fee / 2} for k, s, p in ((o["strike"], "SLD", w), (o["low"], "BOT", px))]
                self.orders.remove(o)
                continue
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
        pos += [{"sec": "OPT", "sym": "XSP", "expiry": e, "right": "P", "strike": k, "qty": float(q), "avg": 0.0, "px": p} for (e, hi, lo), n in self.two.items() for k, q, p in ((hi, -n, 1.0), (lo, n, self.ask["C"] or 0.0))]
        return {"paper": True, "account": "DU•••67", "positions": [] if self.hide else pos, "full": not self.hide, "orders": [dict(o) for o in self.orders], "fills": [dict(f) for f in self.fills], "history": [], "summary": {}}, None

    hide = False                                                 # ‏D1181: القائمةُ لم تكتمل ويقول الجسرُ ذلك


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
    st["settings"] = {"dip": True, "rng": True, "guard": False, **kw}   # ‏D1261: المسارُ بقاعدته وحدها — وإدارةُ المخاطر عليه في guard_d1261
    return st


def tick(st, day=22, hh=15, mm=55, ss=0, px=7310.0, vol=12.0, month=12, fear=None):
    """دقيقةٌ حول الإغلاق: تُسأل أهي وقتُ عملٍ ثمّ تُعمل خطوتُها — كما تفعل ‏auction."""
    now = at(day, hh, mm, ss, month)
    BOX["d"] = {"closes": list(CL), "px": px, "seen": px or 7300.0, "vol": vol, "fear": fear}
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
early = [tick(st, mm=50), tick(st, mm=54), tick(st, hh=16, mm=2)]
SAVED.clear()
did = tick(st)
refs = ["saqr:main:rg-2026-12-22-C:in", "saqr:main:rg-2026-12-22-P:in"]
check(early == [False] * 3 and did and [o["ref"] for o in A.log] == refs and SAVED and SAVED[0] == refs and all(o["sec"] == "BIN" and o["sym"] == "XSPBW" and o["expiry"] == "20261223" and o["side"] == "BUY" and o["kind"] == "LMT" and o["qty"] == 1 for o in A.log)
      and [(o["right"], o["strike"], o["lmt"]) for o in A.log] == [("C", 727.0, .85), ("P", 734.0, .75)] and BOX["end"] == at(22, 16, 0),
      "٢ القرارُ من 15:55 بسعر المؤشّر (‏D1117): عقدان بحدّيهما يقبلهما الوسيط، محفوظان في الدفتر قبل إرسالهما", A.log)
check(st["rng_meta"]["do"] == "open" or st.get("rng_q"), "٢ب والحالُ أمرٌ أو مركز", st["rng_meta"].get("why"))
tick(st, mm=56)
n = len(A.log)
check(not tick(st, mm=57) and not tick(st, mm=58) and len(A.log) == n == 2, "٢ج ولا يُرسَل ثانيةً في الدقائق التالية", n)
late = state()
check(not tick(late, mm=59) and not tick(late, hh=16, mm=2) and not tick(late, hh=16, mm=12) and not late.get("rng_meta"), "٢د ومن 15:59 لا قرار، ولا بعد الإغلاق: لا عرضَ لعقد الغد حينها")

# ٣ المركز
p = st["positions"][0]
cost = round(80 + 70 + 0.36, 2)
check(len(st["positions"]) == 1 and p["rng"] and p["kind"] == "option" and p["type"] == "range" and p["name"] == "بين 7,270 و7,340" and p["expiry"] == "2026-12-23" and p["cost"] == cost and p["fee_in"] == 0.36
      and p["win"] == round(200 - cost, 2) and p["loss"] == round(100 - cost, 2) and st["cash"] == round(1000 - cost, 2) and abs(1000 + A.cash - st["cash"]) < 0.01 and p["close"] == at(23, 16, 0).isoformat()
      and not any(p.get(x) for x in ("vol", "dip", "trend", "fwd", "gap", "hi52")) and T.equity(st) == round(st["cash"] + 150, 2) and "دولار" not in st["rng_meta"]["why"] and st["rng_meta"]["do"] == "open",
      "٣ المركزُ بما نفّذته IBKR (80¢ و70¢) وعمولتها، ونقدُ صقر نقدُ الحساب — وربحُه وخسارتُه معلنان يومَ شرائه", f"{p['name']} · الكلفة {p['cost']} · {p['win']:+} أو {p['loss']:+}")
A2, st2 = acct(), state()
A2.fee_late = True
tick(st2), tick(st2, mm=56)
wait = not st2["positions"]
tick(st2, hh=16, mm=0)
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
    tick(s, day=day, hh=16, mm=mm, px=None)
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
tick(st), tick(st, mm=58)
hold = bool(st.get("rng_q")) and not st["positions"] and RG.view(st)["order"] == {"qty": 1, "name": "بين 7,270 و7,340", "exp": "2026-12-23", "cost": 160.0}
tick(st, hh=16, mm=0), tick(st, hh=16, mm=1)
check(hold and not st["positions"] and st["cash"] == 1000.0 and not st.get("rng_q") and A.cancelled == ["saqr:main:rg-2026-12-22"] and not A.orders and st["rng_meta"]["do"] == "missed" and "فوق الحدّ" in st["rng_meta"]["why"] and not BM.meta(st)["errors"],
      "٥ ما طلب السوقُ فيه أكثرَ من الحدّ لا يُشترى: يُلغى عند الإغلاق ولا يُسجَّل — وليس عطلاً", st["rng_meta"]["why"])
A, st = acct(P=0.80), state(2500.0)
A.depth["C"] = 4
tick(st), tick(st, hh=16, mm=0), tick(st, hh=16, mm=1)
p = st["positions"][0] if st["positions"] else {}
check(len(st["positions"]) == 1 and p["qty"] == 4 and p["name"] == "عند 7,270 فأعلى" and len(p["sides"]) == 1 and p["win"] == round(400 - p["cost"], 2) and p["loss"] == -p["cost"] and p["win"] + -p["loss"] == 400,
      "٥ب ونُفّذ أحدُ العقدين وحده ⇐ مركزٌ به وحده: ربحُه وخسارتُه بحسابه", f"{p.get('name')} · {p.get('win')} أو {p.get('loss')}")
A, st = acct(), state(2500.0)
A.depth["P"] = 3
tick(st), tick(st, hh=16, mm=0), tick(st, hh=16, mm=1)
check(sorted((x["qty"], len(x["sides"])) for x in st["positions"]) == [(1, 1), (3, 2)] and abs(2500 + A.cash - st["cash"]) < 0.02, "٥ج وزاد أحدُهما ⇐ ثلاثةُ نطاقاتٍ وعقدٌ وحده، والنقدُ نقدُ الحساب", [(x["qty"], x["name"]) for x in st["positions"]])

# ٦ العثرات
A, st = acct(), state()
A.lose = 1
tick(st)
again = st["rng_q"]["bk"]["state"] == "retry" if st.get("rng_q") else None
tick(st, mm=56), tick(st, mm=57)
check(again and len(st["positions"]) == 1 and st["positions"][0]["qty"] == 1 and sum(f["qty"] for f in A.fills) == 2 and len({o["ref"] for o in A.log}) == 2, "٦ ردٌّ ضاع ⇐ يُعاد بالعلامة نفسِها ولا يُشترى مرّتين", len(A.log))
A, st = acct(), state()
A.refuse = "P"
for h_, m_ in ((15, 55), (15, 57), (15, 58), (16, 0), (16, 1)):
    tick(st, hh=h_, mm=m_)
check(len(st["positions"]) == 1 and len(st["positions"][0]["sides"]) == 1 and any("لم يصل أحد العقدين" in x["text"] for x in st["log"]) and len(BM.meta(st)["errors"].get("2026-12-22", [])) >= 1 if isinstance(BM.meta(st)["errors"].get("2026-12-22", []), list) else True,
      "٦ب وعقدٌ رفضته IBKR ⇐ يُقال بسببه ويبقى الآخرُ وحده", BM.meta(st)["errors"])
A, st = acct(), state()
tick(st)
A2 = acct()
st = state()
A2.fee_late = True
tick(st)
A2.down = True
tick(st, hh=16, mm=0)
pend = bool(st.get("rng_q"))
A2.down, A2.fee_late = False, False
A2.night()
A2.hide = True
tick(st, day=23, hh=9, mm=33)
pend = pend and bool(st.get("rng_q")) and not st["positions"]     # ‏D1181: وقائمةٌ ناقصةٌ تُنتظر
A2.hide = False
tick(st, day=23, hh=9, mm=35)
p = st["positions"][0] if st["positions"] else {}
check(pend and p and p["cost"] == 150.36 and p["entry_px"] == round(.80178 + .70178, 4) and not st.get("rng_q"), "٦ج انقطعت البوّابةُ حتى الغد ⇐ يُعرف ما نُفّذ من مراكز الحساب وكلفتها، وعمولتُه فيها", p.get("cost"))
A, st = acct(), state()
A.fee_late = True
tick(st)
A.down = True
tick(st, hh=16, mm=1), tick(st, day=23, hh=16, mm=3)
check(not st["positions"] and not st.get("rng_q") and st["rng_meta"]["do"] in ("missed", "order", "none", "open") and any("انقطعت البوابة" in x["text"] for x in st["log"]) and BM.meta(st)["errors"], "٦د وبقيت منقطعةً حتى انتهى العقد ⇐ يُقال إنّ ما نُفّذ لا يُعرف، ولا يُخترع مركز", st["log"][0]["text"] if st["log"] else "")

# ٧ متى لا يدخل
A = acct()
cases = []
for nm, edit, want, word in (
        ("سوقٌ دون المستوى", {}, "none", "دون 7,295.00"), ("مركزُ ارتدادٍ أخذ النقدَ كلَّه", {"cash": 6.0, "positions": [{"id": "x", "dip": True, "kind": "stock", "symbol": "TQQQ", "qty": 5, "bid": 50, "cost": 250}]}, "small", "لا يكفي"),
        ("ارتدادٌ بيع اليوم وثمنُه لم يُسوَّ", {"cash": 206.0, "closed": [{"dip": True, "proceeds": 200.0, "closed": at(22, 16, 0).isoformat()}]}, "small", "لا يكفي"), ("صقرٌ موقوف", {"on": False}, "blocked", "موقوف"),
        ("نقدٌ لا يكفي عقداً", {"cash": 85.0}, "small", "لا يكفي عقداً"), ("أوامرُ IBKR موقوفة", {"broker": False}, "blocked", "موقوفة"), ("خوفٌ خارج ما قيس", {"v": 3.0}, "none", "VIX1D")):
    st = state(**({"broker": False} if "broker" in edit else {}))
    st.update({k_: v_ for k_, v_ in edit.items() if k_ not in ("broker", "v")})
    tick(st, px=7294.0 if want == "none" and "v" not in edit else 7310.0, vol=edit.get("v", 12.0))
    m = st.get("rng_meta") or {}
    cases.append((nm, m.get("do") == want and m.get("done") and word in m.get("why", "") and not st.get("rng_q")))
check(all(x[1] for x in cases) and not A.log, "٧ لا نطاقَ في سبع حالات، وسببُ كلٍّ مقول، ولا أمرَ يخرج", [x[0] for x in cases if not x[1]])
st, A = state(), acct()
st["dip_q"] = {"ref": "r", "side": "BUY"}
tick(st)
w1 = st["rng_meta"]
st.pop("dip_q")
check(w1["do"] == "busy" and w1["done"] and "الارتداد" in w1["why"] and not tick(st, mm=56) and not A.log, "٧ب وأمرُ شراءٍ للارتداد في مزاد الإغلاق ⇐ لا نطاق: مالُه مرصودٌ له", w1["why"])
A, st = acct(C=0.95, P=0.95), state()
tick(st)
said = go(BM.halt(st), at(22, 15, 56))
A.trade(C=0.50, P=0.50)
tick(st, mm=57), tick(st, mm=58)
check(st["rng_meta"]["do"] == "missed" and "أُوقفت" in st["rng_meta"]["why"] and not A.fills and not st["positions"] and "saqr:main:rg-2026-12-22" in A.cancelled and len(A.log) == 2 and said, "٧ج وزرُّ الإيقاف يلغي المعلَّق ولا يعيده", st["rng_meta"]["why"])

# ٨ لا يُباع قبل حسمه
A, st = acct(), state()
tick(st), tick(st, mm=56)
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
check(live_cfg is True and T.cfg(state())["rng"] is True and T.cfg({"market": "us", "settings": {}})["rng"] is True and T.cfg({"market": "us", "settings": {"rng": False}})["rng"] is False,
      "٨ب يعمل على التجريبيّ وعلى الأساسيّ (‏D1133) ما لم يوقفه المالك")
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


def q_(px=7310.0, prev=7295.0, t=at(22, 15, 54, 50), v=12.4, vt=at(22, 15, 39)):
    Q.clear()
    Q.update({"^GSPC": {"regularMarketPrice": px, "regularMarketPreviousClose": prev, "regularMarketTime": t.timestamp()}, "^VIX1D": {"regularMarketPrice": v, "regularMarketTime": vt.timestamp()}})


def got(mm=55, **k):
    q_(**k)
    now = at(22, 15, mm)
    return go(RG.read(now.astimezone(UTC), END), now)


ok, old, differ, stale_v = got(), got(t=at(22, 15, 51, 30)), got(prev=7250.0), got(vt=at(22, 15, 10))
late5 = got(mm=57, t=at(22, 15, 54, 30))
check(ok[0]["px"] == 7310.0 and ok[0]["vol"] == 12.4 and ok[0]["closes"] == CL and old[0]["px"] is None and differ[0] is None and "يختلف" in differ[1] and stale_v[0]["vol"] is None and late5[0]["px"] == 7310.0,
      "٩ سعرٌ أقدمُ من ثلاث دقائق لا يُقرَّر عليه، ومصدران مختلفان أو قراءةُ خوفٍ قديمةٌ ⇐ لا قرار")
gap, BARS = BARS, [b for b in BARS if b["date"] != "2026-12-18"]
short = got()
BARS = gap
check(short[0] is None and "ناقص" in short[1], "٩ب وتاريخٌ ينقصه يومٌ قريبٌ لا يُقرَّر عليه", short[1])
fears = []
for x_, x0_, t_ in ((15.0, 16.0, at(22, 15, 39)), (15.0, 16.0, at(22, 15, 10)), (15.0, 16.0, at(21, 15, 39)), (15.0, None, at(22, 15, 39)), (None, 16.0, at(22, 15, 39))):   # ‏D1118: هبوطُ VIX اليوم من إغلاق أمس — وقراءةٌ قديمةٌ أو ناقصةٌ لا تُحسب
    q_()
    Q["^VIX"] = {"regularMarketPrice": x_, "regularMarketPreviousClose": x0_, "regularMarketTime": t_.timestamp()}
    fears.append(go(RG.read(at(22, 15, 55).astimezone(UTC), END), at(22, 15, 55))[0]["fear"])
check(fears == [-.0625, None, None, None, None] and ok[0]["fear"] is None and ok[0]["px"] == 7310.0 and [RG.hot(x_) for x_ in (-.05, -.0625, -.049, .02, None)] == [True, True, False, False, False],
      "٩ح ‏(‏D1118) وهبوطُ مؤشّر الخوف من إغلاق أمس: القديمُ والناقصُ لا يجعلان اليومَ أقوى، ولا يمنعان قراره", fears)
q_(t=END)
lv = go(RG.levels(at(22, 16, 25).astimezone(UTC)), at(22, 16, 25))
lv2 = go(RG.levels(at(23, 16, 25).astimezone(UTC)), at(23, 16, 25))
check(lv and lv["from"] == "2026-12-22" and lv["date"] == "2026-12-23" and lv["px"] == 7310.0 and lv["line"] == 7310.0 and lv["at"] == "23:55" and lv2 is None, "٩ج ومستوى الجلسة القادمة من إغلاقاتٍ كاملةٍ وحدها", lv)
st = state()
st["rng_meta"] = {"date": "2026-12-22", "do": "none", "done": True}
T.load, before = (lambda *a, **k: T.json.loads(T.json.dumps(st))), T.json.dumps({k_: st[k_] for k_ in ("cash", "positions", "orders", "closed") if k_ in st}, sort_keys=True)
KEEP = []
T.save = lambda s: KEEP.append(s)
RB.levels_due = lambda s, n: False
res = go(T.after_close(), at(22, 16, 25))
after = T.json.dumps({k_: KEEP[0][k_] for k_ in ("cash", "positions", "orders", "closed") if k_ in KEEP[0]}, sort_keys=True) if KEEP else ""
check(res and res["rng_meta"]["line"] == 7310.0 and KEEP and KEEP[0]["rng_meta"]["next"]["date"] == "2026-12-23" and KEEP[0]["rng_meta"]["do"] == "none" and after == before, "٩د ويُحفظ للعرض وحده: لا نقدَ ولا مركزَ ولا أمرَ يتغيّر")

# يومٌ قصيرٌ قبل عطلة: القرارُ 12:55، والحسمُ في الجلسة التالية بعد العطلة
RG.read, RG.close_of = rd, official
T.save = lambda s: None
A, st = acct(), state()
half = [tick(st, day=24, hh=12, mm=54), tick(st, day=24, hh=12, mm=55)]
q = st.get("rng_q") or {}
check(half == [False, True] and A.log[0]["expiry"] == "20261228" and (q.get("end") or (st["positions"] or [{}])[0].get("close")) == at(28, 16, 0).isoformat(), "٩هـ ويومُ 24 القصيرُ قرارُه 12:55، ونطاقُه لجلسة 28 بعد العطلة", A.log[0]["expiry"])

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
onlive = [BR.check_order({**good, "acct": "live", **kw})[1] for kw in ({"sec": "SPR", "sym": "XSP", "right": "P", "low": 726.0}, {}, {"right": "P", "ref": refs[1]}, {"sec": "SPR", "sym": "XSP", "right": "P", "low": 726.0, "qty": 2}, {"sec": "SPR", "sym": "XSP", "right": "P", "low": 725.0},
                                                                          {"sec": "SPR", "sym": "XSP", "right": "P", "low": 726.0, "ref": "saqr:test:idx-2026-12-22-b:in"})]   # ‏D1107: ولو جاءه بختم الأساسيّ
BR.live = lv_
check(onlive[0] is None and all(x and "الأساسيُّ" in x or x and "الأساسيّ" in x for x in onlive[1:]), "١٠ب وعلى الحساب الأساسيّ لا يقبل الوسيطُ نفسُه إلا أمراً واحداً بعقدَي XSP بينهما نقطة (‏D1133 · ‏D1139)", onlive)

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
      and g30["total"]["was"] == 30 and g30["total"]["next"] == 50 and g30["week"]["was"] == 21, "١١ب من رأس المال لا من القاع: 866.70$ من 1,000$ يبقى لها حتى 1,300$ — ومتى بُلغت ظهرت التالية", g["total"])
st["cash"] = 1000.0
g0, st["cash"] = T.goals(st, now.astimezone(UTC)), 1070.0
g7 = T.goals(st, now.astimezone(UTC))
jan = dt.datetime(2027, 1, 4, 15, 0, tzinfo=now.tzinfo).astimezone(UTC)          # شهرٌ جديدٌ يبدأ من قيمتها في آخر سابقه
st["equity"] = [[at(23, 15, 0).astimezone(UTC).isoformat(), 1070.0]]
st["cash"] = 1155.6
gj = T.goals(st, jan)
check((g0["week"]["next"], g0["month"]["next"], g0["total"]["next"]) == (10, 8, 30) and abs(g0["week"]["left"] - 100) < .02 and abs(g0["month"]["left"] - 80) < .02 and (g7["week"]["was"], g7["week"]["next"], g7["month"]["was"], g7["month"]["next"]) == (0, 10, 0, 8)
      and abs(gj["month"]["pct"] - 8) < .01 and (gj["month"]["was"], gj["month"]["next"]) == (8, 15) and abs(gj["total"]["pct"] - 15.56) < .01, "١١و ‏D1144 هدفا الأسبوع والشهر ممّا يُبلغ (‎+10٪ ثمّ ‎+10٪ فوقها · ‎+8٪ ثمّ ‎+15٪)، والشهرُ يبدأ من قيمتها في آخر سابقه", [g0["week"], g7["month"], gj["month"]])
# ‏D1179 · ‏D1180 (المالك 2026-12-25: «هدف الأسبوع ارفعه تدريجياً كلّما تحقّق»، ثمّ «ولنجعل النموّ الأسبوعيّ 10٪»)
from app.services import broker_big as BG              # noqa: E402
ups = []
for eq in (250.0, 274.9, 275.0, 302.4, 302.51, 180.0):
    st = T.fresh(250.0, True, "us")
    st["cash"] = eq
    w = T.goals(st, now.astimezone(UTC))["week"]
    ups.append((w["value"], w["was"], w["next"]))
mon = BG._monday(BG.RG._today(T._now()))
book = lambda v, base=250.0, week=mon: BG.board({**BG.load("/nonexistent"), "week": week, "base": base, "cash": v})["aim"]      # noqa: E731
aims = [book(250.0), book(286.0), book(303.3), book(180.0), book(286.0, week="2026-01-05"), book(286.0, base=286.0)]
check(all(abs(a - b) < .02 for (a, _, _), b in zip(ups, (275, 275, 302.5, 302.5, 332.75, 275))) and [b for _, b, _ in ups] == [0, 0, 10, 10, 21, 0] and ups[0][2] == 10
      and aims == [{"value": 275.0, "left": 25.0, "was": None}, {"value": 302.5, "left": 16.5, "was": 275.0}, {"value": 332.75, "left": 29.45, "was": 302.5}, {"value": 275.0, "left": 95.0, "was": None}, {"value": 314.6, "left": 28.6, "was": None}, {"value": 314.6, "left": 28.6, "was": None}],
      "١١ز ‏D1180 هدفُ الأسبوع 275$ من 250$، ومتى تحقّق صار 302.5 ثمّ 332.75$، وأسبوعٌ جديدٌ يبدأ من رصيده — في محفظة صقر وفي دفتر الخطّة المعتمدة", [ups, aims])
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
aimed = {f.name: n_ for f in (ROOT / "backend/app/services").glob("*.py") if (n_ := f.read_text(encoding="utf-8").count("week_goal("))}
check(used == {"saqr_trader.py": 5} and aimed == {"saqr_trader.py": 2, "broker_big.py": 1} and (ROOT / "backend/app/services/broker_big.py").read_text(encoding="utf-8").count(" aim(") == 2, "١١هـ وهو مقياسٌ يُعرض: لا يقرؤه قرارُ شراءٍ ولا حجم", used)

# ١٢ المرحلتان (‏D1116 · المالك 2026-12-22: «صقر من مرحلتين: الوصولُ بالمبلغ الابتدائيّ إلى المبلغ المناسب ثمّ النموّ التراكميّ») — بالقاعدة كاملةً
RG.CALLS = CALLS
RG.read, RG.close_of = rd, official
K0 = RG.plan(7310.0, 12.0)
pick = {c: [(g_["id"], g_["k"], g_["cap"], g_["qty"]) for g_ in RG.choose(c, c, K0, 7310.0, 12.0)] for c in (85.0, 95.0, 200.0, 399.0, 400.0, 1000.0, 2500.0, 90000.0)}
one_, box = ("C", 727, .85, 1), lambda n_, m_=0: [("C", 727, .85, n_), ("P", 734, .75, n_)] + ([("X", 726, .89, m_)] if m_ else [])
check(pick == {85.0: [], 95.0: [one_], 200.0: [one_], 399.0: [one_], 400.0: box(1), 1000.0: box(1, 1), 2500.0: box(4, 2), 90000.0: box(6, 6)} and RG.ONE_DOWN == .8 and RG.one(7310.0, 3.0) is None and RG.START * RG.SPEND >= 90,
      "١٢ ما لم يتّسع حدُّ الخسارة لنطاقٍ (دون 400$) فعقدٌ واحدٌ عند −0.8 فأعلى، ثمّ النطاقُ ومعه عقودُه بعُشر المحفظة", pick)
tight = [(g_["id"], g_["qty"]) for g_ in RG.choose(1000.0, 200.0, K0, 7310.0, 12.0)], [(g_["id"], g_["qty"]) for g_ in RG.choose(1000.0, 100.0, K0, 7310.0, 12.0)], RG.choose(1000.0, 80.0, K0, 7310.0, 12.0)
low = [(v, k_["lo"], o_["k"]) for v in range(5, 60) for L in (5200.0, 7349.16, 7999.9) if (k_ := RG.plan(L, float(v))) and (o_ := RG.one(L, float(v), k_["lo"])) and not (o_["k"] < k_["lo"] and .55 <= o_["cap"] <= .94)]
check(tight == ([("C", 1), ("P", 1)], [("X", 1)], []) and not low, "١٢ب والنقدُ للنطاق أوّلاً ثمّ لعقوده بما بقي، ودرجتُها دون درجته دائماً فلا يختلط عقدٌ بعقد", [tight, low[:3]])
A, st = acct(), state(200.0)
tick(st), tick(st, mm=56)
p = st["positions"][0] if st["positions"] else {}
sent1 = [(o["right"], o["strike"], o["lmt"], o["qty"], o["ref"]) for o in A.log]
BOX["px"] = 7300.0
tick(st, day=23), tick(st, day=23, mm=56)                    # يومُ قوّةٍ آخرُ وعقدُ أمس لم يُحسم بعد: يُشترى بما بقي من النقد وحده
second = [(x["name"], x["expiry"]) for x in st["positions"]], round(st["cash"], 2)
tick(st, day=23, hh=16, mm=20, px=None)
c1 = st["closed"][0] if st["closed"] else {}
check(sent1 == [("C", 727.0, .85, 1, "saqr:main:rg-2026-12-22-C:in")] and p.get("name") == "عند 7,270 فأعلى" and p.get("cost") == 80.18 and p.get("win") == 19.82 and p.get("loss") == -80.18
      and second[0] == [("عند 7,270 فأعلى", "2026-12-23"), ("عند 7,270 فأعلى", "2026-12-24")] and second[1] == round(200 - 2 * 80.18, 2) and c1.get("pl") == 19.82 and st["cash"] == round(200 - 2 * 80.18 + 100, 2) and len(st["positions"]) == 1,
      "١٢ج من 200$: عقدٌ بـ80.18$ يربح 19.82$، وفي يومِ قوّةٍ يليه عقدٌ ثانٍ بما بقي من النقد", [second, c1.get("pl")])
A, st = acct(), state(120.0)
tick(st), tick(st, mm=56)
tick(st, day=23)
m1 = dict(st["rng_meta"])
tick(st, day=23, hh=16, mm=20, px=None)
back = round(st["cash"], 2)
tick(st, day=24, hh=12, mm=55)
check(m1["do"] == "small" and "39.82$" in m1["why"] and "عقداً واحداً" in m1["why"] and back == 139.82 and len(A.log) == 2 and A.log[1]["expiry"] == "20261228",
      "١٢د ومالُ عقد اليوم لا يُشترى به في يومه كالحساب النقديّ: 120$ تنتظر جلسةً ثمّ تعود", [m1["why"], back])
A, st = acct(), state(200.0)
RG.ONE_DOWN = 1.2
tick(st, px=7304.0, vol=4.1)                                      # درجةُ العقد أبعدُ ممّا قيس: السببُ الخوفُ لا النقد
check(RG.plan(7304.0, 4.1) and RG.one(7304.0, 4.1) is None and not A.log and st["rng_meta"]["do"] == "none" and "VIX1D (4.10)" in st["rng_meta"]["why"], "١٢د٢ وخوفٌ أدنى ممّا قيس ⇐ لا صفقة، والسببُ مقولٌ بحقيقته", st["rng_meta"]["why"])
RG.ONE_DOWN = .8
A, st = acct(), state(1000.0)
A.dear = {726.0: .84}
tick(st)
mid = RG.view(st).get("order") or {}
tick(st, mm=56)
P3 = st["positions"]
pay = round(1000 - (80 + 70 + .36) - (84 + .18), 2)
check([(o["right"], o["strike"], o["qty"], o["ref"][-4:]) for o in A.log] == [("C", 727.0, 1, "C:in"), ("P", 734.0, 1, "P:in"), ("C", 726.0, 1, "X:in")] and [(x["name"], len(x["sides"]), x["cost"]) for x in P3] == [("بين 7,270 و7,340", 2, 150.36), ("عند 7,260 فأعلى", 1, 84.18)]
      and round(st["cash"], 2) == pay and abs(1000 + A.cash - st["cash"]) < .01 and "نطاق واحد بين 7,270 و7,340 وعقد واحد عند 7,260 فأعلى" in st["rng_meta"]["why"] and "234.54$" in st["rng_meta"]["why"] and len({x["id"] for x in P3}) == 2,
      "١٢هـ ومن 1,000$ نطاقٌ وعقدٌ معه: ثلاثةُ أوامر وصفقتان، ونقدُ صقر نقدُ الحساب", st["rng_meta"]["why"])
snap3 = asyncio.run(A.snapshot())[0]
snap3["positions"][2]["px"] = .97
for x in P3:
    RG.mark(x, snap3, "x")
A3 = acct(C=.99, P=.99)
wait3 = state(1000.0)
tick(wait3)
name3 = RG.view(wait3)["order"]
check([x["bid"] for x in P3] == [1.5, .97] and name3 == {"qty": 1, "name": "بين 7,270 و7,340، وعند 7,260 فأعلى", "exp": "2026-12-23", "cost": 249.0}, "١٢و وقيمةُ كلٍّ من عقوده هو، والأمرُ المعلَّق يُعرض كلُّه بكلفته", [[x["bid"] for x in P3], name3])
said = go(BM.halt(wait3), at(22, 15, 56))
tick(wait3, mm=57), tick(wait3, mm=58)
check(not A3.orders and "saqr:main:rg-2026-12-22" in A3.cancelled and not wait3["positions"] and wait3["cash"] == 1000.0, "١٢ز وزرُّ الإيقاف يلغي الثلاثةَ ببادئتها الواحدة", A3.cancelled)
res = {}
for nm, px_ in (("داخله", 7300.0), ("فوقه", 7400.0), ("بين الحدّين", 7265.0), ("دونهما", 7200.0)):
    s_ = close_at(px_, st0=st)
    res[nm] = [x["pl"] for x in sorted(s_["closed"], key=lambda x: -len(x["sides"]))]
    ok_ = not s_["positions"] and abs(s_["cash"] - (pay + sum(100 * x["exit_px"] * x["qty"] for x in s_["closed"]))) < .01
    res[nm] += [ok_]
check(res == {"داخله": [49.64, 15.82, True], "فوقه": [-50.36, 15.82, True], "بين الحدّين": [-50.36, 15.82, True], "دونهما": [-50.36, -84.18, True]}, "١٢ح والحسمُ لكلٍّ بحسابه عند أربعة إغلاقات", res)
A, st = acct(), state(1000.0)
A.refuse = 726.0
for h_, m_ in ((15, 55), (15, 57), (16, 0), (16, 1)):
    tick(st, hh=h_, mm=m_)
B, s2 = acct(), state(1000.0)
B.dear = {726.0: .93}
for h_, m_ in ((15, 55), (15, 57), (16, 0), (16, 1)):
    tick(s2, hh=h_, mm=m_)
check([len(x["sides"]) for x in st["positions"]] == [2] and any("لم يصل أحد العقود إلى IBKR" in x["text"] for x in st["log"]) and [len(x["sides"]) for x in s2["positions"]] == [2] and not B.orders and not BM.meta(s2)["errors"] and not s2.get("rng_q"),
      "١٢ط ورُفض عقدُه أو طلب السوقُ فيه فوق حدّه ⇐ يبقى النطاقُ وحده، والرفضُ يُقال والغلاءُ ليس عطلاً")
old = {"date": "2026-12-22", "close": at(22, 16, 0).isoformat(), "exp": "2026-12-23", "end": at(23, 16, 0).isoformat(), "px": 7310.0, "vol": 12.0, "line": 7295.0, "qty": 1, "acct": "paper", "bk": {"state": "sent"},
       "legs": [{"right": "C", "k": 727, "cap": .85, "ref": refs[0], "sent": "x"}, {"right": "P", "k": 734, "cap": .75, "ref": refs[1], "sent": "x"}]}
A, st = acct(), state(1000.0)
for g_ in old["legs"]:
    go(A.place({"sec": "BIN", "sym": "XSPBW", "expiry": "20261223", "strike": float(g_["k"]), "right": g_["right"], "ref": g_["ref"], "side": "BUY", "qty": 1, "kind": "LMT", "lmt": g_["cap"]}), at(22, 15, 55))
st["rng_q"] = T.json.loads(T.json.dumps(old))
seen = RG.view({**st, "rng_q": T.json.loads(T.json.dumps(old))})["order"]["cost"]
tick(st, mm=56)
check(len(st["positions"]) == 1 and st["positions"][0]["cost"] == 150.36 and seen == 160.0, "١٢ي وأمرٌ كُتب قبل هذه القاعدة يُقرأ تنفيذُه كما كان", seen)


def sim(asks, cash=1000.0, sizes=None):
    """ليلةُ محاكاةٍ بعرض IBKR لكلّ عقد — والعرضُ مرتّبٌ كعقود الأمر."""
    s_, ask_n = state(cash), []
    s_["acct"] = "sim"

    async def quotes3(legs):
        ask_n.append([(x["right"], x["strike"]) for x in legs])
        return [{"ask": a_, "ask_size": n_, "type": 3} for a_, n_ in zip(asks, sizes or [9] * 9)][:len(legs)], None
    keep_ = BK.quotes, BM.channel, BM.acct_of
    BK.quotes, BM.channel, BM.acct_of = quotes3, (lambda *a_, **k_: "ledger"), (lambda s: "sim")
    try:
        for h_, m_ in [(15, x) for x in range(55, 60)] + [(16, x) for x in range(31)]:
            tick(s_, hh=h_, mm=m_)
    finally:
        BK.quotes, BM.channel, BM.acct_of = keep_
    return s_, ask_n


a1, n1 = sim([.80, .70, .84])
a2, _ = sim([.80, .70, .93])
a3, _ = sim([.80, .70, .40])
a4, _ = sim([.80], 200.0)
a5, _ = sim([.93], 200.0)
view_ = [[(len(x["sides"]), x["cost"]) for x in s_["positions"]] for s_ in (a1, a2, a3, a4, a5)]
check(view_ == [[(2, 150.36), (1, 84.18)], [(2, 150.36)], [], [(1, 80.18)], []] and n1[0] == [("C", 727.0), ("P", 734.0), ("C", 726.0)] and "غير متسقة" in a3["rng_meta"]["why"] and "0.93$ للعقد فوق الحدّ 0.85$" in a5["rng_meta"]["why"]
      and "محاكاة على S&P 500 لجلسة 23/12: نطاق واحد بين 7,270 و7,340 وعقد واحد عند 7,260 فأعلى" in "".join(x["text"] for x in a1["log"]),
      "١٢ك ومحفظةُ التجارب كذلك بعرض IBKR لكلّ عقد: ما زاد على حدّه وحده لا يُسجَّل، وعرضٌ ليس سوقاً لا يُؤخذ", view_)

# ١٣ أقوى الأيّام (‏D1118 · ‏H096 · المالك 2026-12-23: «هدف 30% كل أسبوع بنجاح 90% لا تتنازل عنه»): يومُ قوّةٍ هبط فيه VIX خمسةً بالمئة ⇐ عقدُ الصعود أقربُ وبثلاثة أعشار المحفظة
pick = {c: [(g_["id"], g_["k"], g_["cap"], g_["qty"]) for g_ in RG.choose(c, c, K0, 7310.0, 12.0, True)] for c in (85.0, 95.0, 200.0, 600.0, 1000.0, 90000.0)}
near = [(L, v) for v in range(5, 60) for L in (5200.0, 7349.16, 7999.9) if not (RG.one(L, float(v))["k"] <= RG.one(L, float(v), down=RG.HOT_DOWN)["k"] < L / 10)]
check(pick == {85.0: [], 95.0: [one_], 200.0: [one_], 600.0: [("C", 727, .85, 2)], 1000.0: [("C", 727, .85, 3)], 90000.0: [("C", 727, .85, 6)]} and not near and RG.choose(1000.0, 200.0, K0, 7310.0, 12.0, True)[0]["qty"] == 2,
      "١٣ عقدُه بـ30٪ من المحفظة — وواحدٌ على الأقلّ ما كفى النقد، وستّةٌ على الأكثر — ولا نطاقَ معه", [pick, near[:3]])
A, st = acct(), state(1000.0)
tick(st, fear=-.06), tick(st, mm=56, fear=-.06)
hot_ = [(o["right"], o["strike"], o["qty"], o["ref"][-4:]) for o in A.log], [(x["name"], x["qty"], x["cost"]) for x in st["positions"]], round(st["cash"], 2), st["rng_meta"]["fear"]
up_, down_ = [[c_["pl"] for c_ in close_at(px_, st0=st)["closed"]] for px_ in (7400.0, 7200.0)]
B, s2 = acct(), state(1000.0)
tick(s2, fear=-.049), tick(s2, mm=56, fear=-.049)
C_, s3 = acct(), state(82.0)
tick(s3, fear=-.06)
check(hot_ == ([("C", 727.0, 3, "C:in")], [("عند 7,270 فأعلى", 3, 240.53)], 759.47, -.06) and up_ == [59.47] and down_ == [-240.53] and [o["right"] for o in B.log] == ["C", "P", "C"] and not C_.log and "لا يكفي عقداً واحداً" in s3["rng_meta"]["why"],
      "١٣ب والأمرُ واحدٌ بثلاثة عقود يربح 59.47$ أو يخسر ثمنَه وحده، وهبوطٌ دون الحدّ يومٌ كغيره، ونقدٌ لا يكفي يُقال", [hot_, up_, down_, s3["rng_meta"]["why"]])

# ١٤ العودةُ في ليلةٍ واحدة (‏D1132 · المالك 2026-12-23: «أنا أتكلّم يوم يومين تداول»): بأمر المالك وحده، وفي أقوى الليالي وحدها، وثمنُها دون سبعة أعشار المحفظة
size = {eq: [(g_["id"], g_["k"], g_["cap"], g_["qty"]) for g_ in RG.regain(7310.0, 14.0, 1000.0 - eq, eq, eq)] for eq in (300.0, 866.7, 950.0, 1000.0, 1100.0)}
over = []
for v in range(5, 60):
    for L in (5200.0, 7349.16, 7999.9):
        for eq in (120.0, 300.0, 500.0, 700.0, 866.7, 950.0, 995.0):
            z = RG.regain(L, float(v), 1000.0 - eq, eq, eq)
            back_ = sum(g_["qty"] * (100 * (1 - g_["cap"]) - RG.FEE) for g_ in z)
            full = RG.cost_of(z) + 100 > RG.BACK_SHARE * eq or all(g_["qty"] == RG.MAX_SETS for g_ in z) and len(z) == 2
            if RG.cost_of(z) > RG.BACK_SHARE * eq + 1e-6 or any(not 1 <= g_["qty"] <= RG.MAX_SETS or g_["right"] != "C" for g_ in z) or len({g_["k"] for g_ in z}) != len(z) or not (back_ >= 1000.0 - eq - 1e-6 or full or not z):
                over.append((L, v, eq, z))
check(size[1000.0] == size[1100.0] == [] and size[866.7] and sum(x[3] for x in size[866.7]) > sum(x[3] for x in size[950.0]) and not over,
      "١٤ عددُ العقود بقدر ما ينقص المحفظةَ، وستّةٌ على الأكثر لكلّ درجة، وثمنُها دون سبعة أعشارها في كلّ خوفٍ وكلّ قيمة", [size, over[:2]])


def back_day(on_, fear, cash=866.7, vol=14.0, px_=7310.0):
    z, s_ = acct(C=.80), state(cash, **({"back": True} if on_ else {}))
    s_["capital"] = 1000.0
    tick(s_, fear=fear, vol=vol, px=px_), tick(s_, mm=56, fear=fear, vol=vol, px=px_)
    return z, s_


(on_a, on_s), (off_a, off_s), (cold_a, cold_s), (near_a, near_s) = back_day(True, -.06), back_day(False, -.06), back_day(True, -.04), back_day(True, -.06, 995.0)
got_ = [(o["strike"], o["qty"]) for o in on_a.log]
won = close_at(7400.0, st0=on_s)
lost = close_at(7000.0, st0=on_s)
check(got_ == [(float(k_), n_) for _, k_, _, n_ in size[866.7]] and sum(o["qty"] for o in on_a.log) > sum(o["qty"] for o in off_a.log) and all(o["right"] == "C" for o in on_a.log)
      and [o["qty"] for o in cold_a.log] == [o["qty"] for o in back_day(False, -.04)[0].log] and [o["qty"] for o in near_a.log] == [o["qty"] for o in back_day(False, -.06, 995.0)[0].log]
      and T.equity(won) > 966 and T.equity(lost) > .28 * 866.7 and any("بأمر المالك" in x for p_ in on_s["positions"] for x in p_["why"]) and not any("بأمر المالك" in x for p_ in off_s["positions"] for x in p_["why"]),
      "١٤ب بأمره وفي أقوى الليالي وحدها، ويبقى الحجمُ المعتادُ في غيرها ومتى كان ما ينقصها قليلاً", [got_, [o["qty"] for o in off_a.log], [o["qty"] for o in cold_a.log], round(T.equity(won), 2), round(T.equity(lost), 2)])
OLD_LOAD, no_ = T.load, []
for mk, live_ in (("lab", False), ("sa", False), ("us", True), ("us", False)):
    T._live = lambda _v=live_: _v
    s_ = T.fresh(1000.0, True, mk)
    T.load = lambda *a, _s=s_, **k: _s
    try:
        go(T.settings({"back": True}, mk), at(23, 10, 0))
        no_.append(bool(T.cfg(s_).get("back")))
    except ValueError as e:
        no_.append(str(e))
T.load, T._live = OLD_LOAD, (lambda: BK_LIVE())
check(all(isinstance(x, str) and "محفظة صقر الأمريكية وحدها" in x for x in no_[:3]) and no_[3] is True and not T.cfg(state()).get("back"), "١٤ج والمفتاحُ لمحفظة صقر الأمريكية وحدها — لا للتجارب ولا للسعوديّ ولا للحساب الأساسيّ — وموقوفٌ حتى يأمر به المالك", no_)

# ١٥ الحسابُ الأساسيّ (‏D1133 — المالك 2026-12-23: «عمولة أمر التنفيذ أو الإلغاء 2.29 لكل أمر» ثمّ «نعم أقبل»): أمرٌ واحدٌ بعقدَي XSP في الليلة من النقد المسوّى (‏D1139). ونقدُ الحساب يزيد
# بما حُصِّل يومَ الشراء، والخسارةُ تُخصم بعد مقاصّة الليل — ولا يُحسب شيءٌ منهما سحباً ولا إيداعاً
RG.PAIR = True


async def _past(_now):                                             # ‏D1147: آخرُ ستّين أمراً رابحة — وحكمُها في ‏tired_d1147.py
    return {"n": 60, "sum": 257.0, "won": 50, "to": "2026-12-22"}

from app.services import saqr_replay as RP  # noqa: E402
RP.past = _past
MODE, ORDERS = settings.IBKR_MODE, settings.IBKR_LIVE_ORDERS
settings.IBKR_MODE, settings.IBKR_LIVE_ORDERS = "live", "yes"
BR.live, T._live = (lambda: True), (lambda: BK_LIVE())


class Main(Account):
    """الحسابُ الأساسيُّ عند IBKR: نقدُه ومسوّاه بالدولار، وعمولتُه للأمر لا للعقد."""

    def __init__(self, cash=200.0, settled=None, **k):
        super().__init__(**k)
        self.cash, self.hold, self.fee = cash, None if settled is None else cash - settled, lambda n: 2.29

    async def snapshot(self):
        s, e = await super().snapshot()
        return (s and {**s, "paper": False, "live": True, "account": "U•••21", "ccy": "USD", "summary": {"TotalCashValue": round(self.cash, 2), "SettledCash": round(self.cash - (self.hold or 0.0), 2)}}), e


class Cut(Main):
    """ويخصم عمولةَ الإلغاء كعمولة التنفيذ (المالك: «عمولة أمر التنفيذ أو الإلغاء 2.29 لكل أمر»)."""

    async def cancel(self, prefix):
        r = await super().cancel(prefix)
        self.cash = round(self.cash - 2.29 * r[0]["cancelled"], 2)
        return r


def main_day(cash=200.0, fear=None, settled=None, down=(), kind=Main, **k):
    """ليلةُ قوّةٍ في الأساسيّ: القرارُ 15:55 ثمّ دقائقُه حتى يُسجَّل ما نُفّذ."""
    z = kind(cash, settled, **{"C": .80, **k})
    BK.place, BK.cancel, BK.snapshot = z.place, z.cancel, z.snapshot
    s_ = T.fresh(cash, True, "us")
    s_["settings"] = {"dip": True, "rng": True}
    for hh, mm in ((15, 55), (15, 56), (15, 57), (15, 58), (16, 1), (16, 2)):
        z.down = mm in down
        tick(s_, hh=hh, mm=mm, fear=fear)
    return z, s_


m1, r1 = main_day()
sent1 = [(o["sec"], o["right"], o["strike"], o["qty"], o["lmt"], o["acct"], o["ref"]) for o in m1.log]
paper_cap = SS.one(7310.0, 12.0)                                  # ‏D1143: وحدُّ الأساسيّ هو حدُّ محفظة صقر — فما يُمتحن فيها هو ما يعمل فيه
main_cap = paper_cap["cap"]
check(sent1 == [("SPR", "P", float(paper_cap["k"]), 1, main_cap, "live", "saqr:main:rg-2026-12-22-C:in")] and [(x["name"], x["qty"], x["cost"], x["win"]) for x in r1["positions"]] == [(f"عند {paper_cap['k'] * 10:,.0f} فأعلى", 1, 82.29, 17.71)]
      and round(r1["cash"], 2) == round(m1.cash - 100, 2) == 117.71 and BM.pledged(r1) == 100.0 and RG.MAIN_FEE == 2.29 and T.MAIN_OFF.keys() >= {"trend", "fwd", "vol", "gap", "auto", "back"},
      "١٥ أمرٌ واحدٌ بعقديه، وحدُّه حدُّ محفظة صقر نفسُه، وفي الدفتر عمولةُ أمره كما خصمها الوسيط — ونقدُه نقدُ الحساب ناقصَ النقطة المحجوزة", [sent1, r1["cash"]])
shapes = {k_: [(o["strike"], o["qty"]) for o in main_day(**kw)[0].log] for k_, kw in {"أقوى الليالي": dict(fear=-.06), "تسعون ألفاً": dict(cash=90000.0), "ألف وليلةٌ قوية": dict(cash=1000.0, fear=-.06)}.items()}
need_, low_ = round(100 * main_cap + SS.MAIN_FEE, 2), math.ceil(100 * (100 * paper_cap["cap"] + SS.FEE) / RG.SPEND) / 100
small = {k_: (lambda z, s_: (len(z.log), s_["rng_meta"]["do"]))(*main_day(**kw)) for k_, kw in {"يكفي": dict(settled=low_), "ينقصه سنت": dict(settled=low_ - .01), "نقدٌ لم يُسوَّ": dict(cash=200.0, settled=10.0)}.items()}
leg_ = [{"id": "C", "right": "C", "k": 728, "w": 3, "cap": 2.5, "qty": 3}]
care = [[(x["id"], x["k"], x["cap"], x["w"], x["qty"]) for x in SS.careful(leg_, 7310.0, 12.0, c_)] for c_ in (need_, need_ - .01)] + [SS.careful([{**leg_[0], "k": 731}], 7310.0, 12.0, 500.0), SS.careful([], 7310.0, 12.0, 500.0)]
check(care == [[("C", 728, main_cap, 1, 1)], [], [], []] and SS.one(7310.0, 12.0)["k"] == 728 and SS.one(7310.0, 12.0, down=SS.HOT_DOWN)["k"] == 729 and shapes == {"أقوى الليالي": [(729.0, 1)], "تسعون ألفاً": [(728.0, 1)], "ألف وليلةٌ قوية": [(729.0, 1)]} and small == {"يكفي": (1, "open"), "ينقصه سنت": (0, "small"), "نقدٌ لم يُسوَّ": (0, "small")},
      "١٥ب وأمرٌ واحدٌ بعرض نقطةٍ مهما كبر الحسابُ وفي أقوى الليالي، ومن النقد المسوّى وحده بعد عمولته — وما نقص سنتاً لا يُشترى به، وعند حدّ محفظة صقر نفسِه، ولا شيءَ لحدٍّ أقربَ إلى السعر ممّا قيس", [shapes, small, care])
(z1, s1), (z2, s2), (z3, s3) = main_day(down=(55, 56, 57, 58)), main_day(down=(55, 56)), main_day(C=round(main_cap + .01, 2))
check(not z1.log and s1["rng_meta"]["do"] == "failed" and "النقد المسوّى" in s1["rng_meta"]["why"] and len(z2.log) == 1 and s2["positions"] and len(z3.log) == 1 and z3.cancelled and not s3["positions"] and s3["cash"] == 200.0 and s3["rng_meta"]["do"] == "missed" and not BM.meta(s3).get("errors"),
      "١٥ج وبلا قراءةٍ لنقد الحساب لا أمر — ويُعاد في الدقيقة التالية ما دام الوقت — وما طلب السوقُ فيه أكثرَ من الحدّ لا يُشترى ولا يُعدّ خطأ", [s1["rng_meta"]["why"], s3["rng_meta"]["why"]])


def nights(pay=None, take=0.0, px=7100.0, cut=0.0):
    """من إغلاق الجلسة إلى التي بعدها: الدفترُ يكتب النتيجةَ في الحال، ونقدُ الحساب تُخصم منه الخسارةُ ‏pay (اليوم، الساعة) — والمالكُ يسحب ‏take صباحاً قبل الافتتاح."""
    z = Main(217.71)
    BK.place, BK.cancel, BK.snapshot = z.place, z.cancel, z.snapshot
    s_ = T.json.loads(T.json.dumps(r1))
    s_["log"] = []
    BOX["px"] = px
    tick(s_, day=23, hh=16, mm=20, px=None)
    if not s_["closed"]:                                          # بين الحدّين — يُنتظر الرقمُ النهائيّ
        tick(s_, day=23, hh=16, mm=50, px=None)
    seen = {}
    if cut:                                                       # وأمرُ ليلته الثانية أُلغي بلا تنفيذٍ فخُصمت عمولتُه
        BM.sent(s_, at(23, 15, 55).astimezone(UTC))
        z.cash -= cut
    for d_, hh, mm in ((23, 16, 25), (23, 16, 31), (23, 20, 0), (24, 4, 0), (24, 8, 0), (24, 8, 6), (24, 9, 29), (24, 9, 31), (24, 9, 36), (24, 11, 0), (24, 11, 6), (28, 10, 0), (28, 10, 6)):
        if pay and (d_, hh) >= pay:
            z.cash, pay = z.cash - 100.0, None
        if take and (d_, hh) >= (24, 8):
            z.cash, take = z.cash - take, 0.0
        go(BM.funded(s_, at(d_, hh, mm).astimezone(UTC)), at(d_, hh, mm))
        seen[(d_, hh, mm)] = round(s_["cash"], 2)
    return z, s_, seen, [round(x["delta"], 2) for x in s_.get("fundings") or []], [x["text"] for x in s_["log"] if x["kind"] == "alert"]


zz = {k_: nights(**kw) for k_, kw in {"بعد المقاصّة": dict(pay=(24, 4)), "وسحبٌ قبل الافتتاح": dict(pay=(24, 4), take=50.0), "تأخّرت إلى الظهر": dict(pay=(24, 11)), "ربح": dict(px=7300.0), "وبين الحدّين": dict(px=7274.0), "لم تُخصم": dict()}.items()}
res = {k_: (round(x[1]["cash"], 2), x[3], len(x[4])) for k_, x in zz.items()}
check(res == {"بعد المقاصّة": (117.71, [], 0), "وسحبٌ قبل الافتتاح": (67.71, [-50.0], 0), "تأخّرت إلى الظهر": (117.71, [], 1), "ربح": (217.71, [], 0), "وبين الحدّين": (157.71, [], 1), "لم تُخصم": (117.71, [], 1)}
      and [zz[x][1]["closed"][0]["pl"] for x in ("ربح", "وبين الحدّين", "بعد المقاصّة")] == [17.71, -42.29, -82.29] and "لم تُخصم خسارةُ العقدين" in zz["لم تُخصم"][4][0],
      "١٥د والخسارةُ تُكتب عند الإغلاق وتُخصم من الحساب بعد مقاصّة الليل: ما بينهما لا يُسجَّل إيداعاً ثمّ سحباً، وما تأخّر يُقال مرّةً واحدة، وسحبُ المالك يُسجَّل بمبلغه", res)
late_ = nights()[1]
clk = [BM.owed(late_, 100.0, at(d_, 11, 0).astimezone(UTC)) for d_ in (28, 29)]
check(clk == [None, None] or clk == ["wait", None], "١٥هـ وبعد خمسة أيّامٍ يعود الفرقُ إلى قاعدته ولا يُنتظر بلا نهاية", clk)


def looks(z, s_, *whens):
    """نظراتُ نقد الحساب بعد الليلة: ما صار إليه النقدُ ورأسُ المال، وما سُجّل تمويلاً."""
    BK.snapshot = z.snapshot
    for d_, hh, mm in whens:
        go(BM.funded(s_, at(d_, hh, mm).astimezone(UTC)), at(d_, hh, mm))
    return round(s_["cash"], 2), round(float(s_["capital"]), 2), [round(x["delta"], 2) for x in s_.get("fundings") or []]


same = ((22, 16, 10), (22, 16, 15), (22, 16, 20))
(zc, sc), (zf, sf) = main_day(kind=Cut, C=round(main_cap + .01, 2)), main_day()
zf.cash -= 1.5                                                    # والعمولةُ التي بلّغها الوسيطُ أقلُّ ممّا خصم
charged = {"أمرٌ أُلغي": looks(zc, sc, *same), "عمولةٌ أكبر ممّا بُلّغ": looks(zf, sf, *same)}
zc.cash -= 50.0
charged["ثمّ سحبَ المالك"] = looks(zc, sc, (23, 11, 0), (23, 11, 5))
zo, so = main_day(kind=Cut, C=round(main_cap + .01, 2))
charged["وبعد ثلاثة أيّام"] = looks(zo, so, (28, 11, 0), (28, 11, 5))
both_ = nights(pay=(24, 11), cut=2.29)
charged["ومع خسارةٍ تأخّرت"] = (round(both_[1]["cash"], 2), round(float(both_[1]["capital"]), 2), both_[3])
check(charged == {"أمرٌ أُلغي": (197.71, 200.0, []), "عمولةٌ أكبر ممّا بُلّغ": (116.21, 200.0, []), "ثمّ سحبَ المالك": (147.71, 150.0, [-50.0]), "وبعد ثلاثة أيّام": (197.71, 197.71, [-2.29]), "ومع خسارةٍ تأخّرت": (115.42, 200.0, [])}
      and [x["text"] for x in sc["log"] if "عمولة" in x["text"]] == ["الوسيط: خُصمت 2.29$ عمولةً لأوامر صقر — سُجّلت كلفةً لا سحباً، والنقدُ الآن 197.71$."] and not BM.meta(T.fresh(9.0, True, "own")).get("sent"),
      "١٥ز وعمولةُ الأمر الذي أُلغي — أو ما زاد على ما بلّغه الوسيط — كلفةٌ تُنقص الأداء لا سحبٌ يُنقص رأس المال، وسحبُ المالك بعدها يبقى سحباً", charged)
from app.services import saqr_rebound as RB        # noqa: E402
free_ = []
for cash_, settled_, down_ in ((500.0, 300.0, False), (1.5, None, False), (500.0, None, True)):
    z_ = Main(cash_, settled_)
    z_.down = down_
    BK.snapshot = z_.snapshot
    free_.append(go(RB._free(T.fresh(cash_, True, "us")), at(22, 15, 50)))
free_.append(go(RB._free(T.fresh(500.0, True, "own")), at(22, 15, 50)))
check(free_ == [297.71, 0.0, None, 500.0], "١٥و وأسهمُ الارتداد في الأساسيّ من النقد المسوّى بعد عمولة أمرها — ومحفظةُ صقر من نقد دفترها", free_)
settings.IBKR_MODE, settings.IBKR_LIVE_ORDERS = MODE, ORDERS
BR.live = lv_

# ١٦ ما يُكتب في شاشة المسارات هو قياسُ القاعدة العاملة لا قاعدةٍ قبلها (‏D1135: كُتب 92٪ لحدٍّ أبعد، والعقدُ عند ‎−0.8 نجح 90.3٪ من 1,601 يوم — ‏rate في scripts/research/saqr_paths/range_daily.py)
# ‏D1139 · ‏D1143: وبالعقدين معاً — ‏python scripts/research/saqr_paths/put_spread.py rule: للمحافظ عند ‎−0.5/−0.4، وللأساسيّ مثلُها بعرض نقطةٍ وعمولته
SAID = {(0.9, 0.5, 0.4, 2.4, 2.29, 3): (("1,601 ليلةً منذ 1991", "نجح 83% منها بعرض نقطةٍ واحدة", "+5.3% من كلفتها", "84% بعرض ثلاث", "+7.0%"), ("1,601 ليلةً منذ 1991", "نجح 83% منها", "+5.4% من كلفتها"))}
tsx = (ROOT / "frontend/src/components/saqr/SaqrPaths.tsx").read_text(encoding="utf-8")
own_, main_ = tsx.split('k: "rng"', 1)[1].split("},", 1)[0], tsx.split("PATHS_MAIN", 1)[1].split("];", 1)[0]
want_ = SAID.get((RG.VOL_K, SS.DOWN, SS.HOT_DOWN, SS.FEE, SS.MAIN_FEE, SS.WIDTHS[0]), ())
check(want_ and all(x in own_ for x in want_[0]) and all(x in main_ for x in want_[1]) and "النطاق" not in main_.split("proof:")[1].split('"', 2)[1], "١٦ ‏(‏D1135) ونسبةُ النجاح المكتوبةُ قياسُ القاعدة العاملة بثوابتها — ومتى تغيّر ثابتٌ وجب قياسٌ جديد", want_)
print("\nالنتيجة:", "نظيف ✔" if not fail else "عطب ✖")
sys.exit(fail)

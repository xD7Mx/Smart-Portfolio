#!/usr/bin/env python3
"""حارسُ D1154 — الخطّةُ السريعة على الحساب التجريبيّ (المالك 2026-12-24: «شغّل الخطة السريعة على الحساب التجريبي»).

حسابٌ وهميٌّ كحساب IBKR أمامه حدودُ البوّابة الحقيقيّة: يُحاصّ العقودَ بين الدفاتر، ويُدار دقيقةً دقيقةً حول الإغلاق ليالي متتابعة:

  ١ الجدولُ كما تعلّمه ملفُّ القياس: 21 جلسةً ومئةُ خطوة، ولا أمرَ فيه تردّه البوّابة
  ٢ يُشترى أوّلُ ما يكفيه النقد، بحدٍّ لا يتجاوز ما في اليد، وعند حدودٍ قيست
  ٣ ما دخل الليلةَ لا يُشترى به في الغد، ومالُ الدفتر يساوي ما يقوله الحساب بعد كلّ حسم
  ٤ الدورةُ تُطوى ببلوغ الهدف أو بنفاد المال أو بانتهاء جلساتها، وتبدأ التاليةُ من 250$
  ٥ ما لم يُنفَّذ يُلغى ولا يُنقص المال، والمنفَّذُ بعضُه يُسجَّل وحده، والأمرُ لا يُكرَّر بضياع ردّه
  ٦ انقطاعُ البوّابة ليلتَها: يُعرف ما اشتُري من مركزه، وما لا يُعرف لا تُختلق له نتيجة
  ٧ إيقافُ المالك أو فكُّ الربط أو الحسابُ الأساسيّ أو عطلةٌ طويلة: لا أمر
  ٨ عقودُ الدفاتر المتجاورة لا تُفسد عدَّ الامتحان ولا قراءةَ محفظة صقر — ودفترُ صقر لا يُمسّ
  ٩ يعمل بعد صقر والامتحان في محاولةٍ مستقلّة، وتقرؤه شاشةُ الوسيط، وفرضيّتُه في السجلّ

    python3 scripts/audit/fast_d1154.py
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
_SB = tempfile.mkdtemp(prefix="sp_d1154_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
from app.core.config import settings                # noqa: E402
from app.services import broker_drill_idx as BX     # noqa: E402
from app.services import broker_fast as FA          # noqa: E402
from app.services import broker_ibkr as BK          # noqa: E402
from app.services import broker_mirror as BM        # noqa: E402
from app.services import saqr_range as RG           # noqa: E402
from app.services import saqr_rebound as RB         # noqa: E402
from app.services import saqr_replay as RP          # noqa: E402
from app.services import saqr_spread as SS          # noqa: E402
from app.services import saqr_trader as T           # noqa: E402
from app.services import plan_gate as PG  # noqa: E402

PG.allowed = lambda key: True                                          # ‏D1185: هذا الحارسُ يمتحن طريقَ الشراء نفسَه، والبوّابةُ كما تُنشر في gate_d1185.py

spec = importlib.util.spec_from_file_location("sp_bridge", ROOT / "docker/ibgw/bridge.py")
BR = importlib.util.module_from_spec(spec)
spec.loader.exec_module(BR)
NY, UTC = ZoneInfo("America/New_York"), dt.timezone.utc
settings.IBKR_BRIDGE_TOKEN = "t0k"
SS.LOOK_S = 0
fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}{' — ' + str(detail) if detail != '' else ''}")


def at(day, hm):
    h, m = map(int, hm.split(":"))
    return dt.datetime(*map(int, day.split("-")), h, m, 5, tzinfo=NY).astimezone(UTC)


def after(day, n=1):
    x = dt.date.fromisoformat(day)
    for _ in range(n):
        x = RB._next_day(x, 1)
    return x.isoformat()


class Account:
    """مراكزُ الحساب صافيةٌ لكلّ درجةٍ كما عند IBKR، والأمرُ يُنفَّذ متى كان السوقُ في حدّه، والتنفيذاتُ ليومها وحده."""

    def __init__(self, extra=0.0, part=None):
        self.extra, self.part, self.now = extra, part, None
        self.pos, self.orders, self.fills, self.log, self.paid, self.cash = {}, [], [], [], [], 0.0
        self.down = self.deaf = self.hide = False
        self.vol, self.px = 11.0, 7400.0

    def hold(self, exp, k, n):
        q, avg = self.pos.get((exp, k), (0, 0.0))
        self.pos[exp, k] = (q + n, avg or 100.0)

    async def place(self, o):
        q, err = BR.check_order(o)
        self.log.append((dict(o), err))
        if err or self.down:
            return None, err or "البوّابةُ غيرُ متّصلة"
        if not any(x["ref"] == o["ref"] for x in self.orders + self.fills):
            cost = round(RP.ask(self.px / 10, q["strike"], self.vol, "C", int(q["strike"] - q["low"])) + self.extra, 2)
            n = 0 if cost > q["lmt"] else min(q["qty"], self.part or q["qty"])
            if n:
                self.fill(q, n, cost)
            if n < q["qty"]:
                self.orders.append(dict(q))
        return (None, "انتهت المهلة") if self.deaf else ({"ref": o["ref"]}, None)

    def fill(self, q, n, cost):
        day, w = self.now.astimezone(NY).date().isoformat(), q["strike"] - q["low"]
        lo, hi = 1.0, round(1.0 + w - cost, 4)
        exp = f"{q['expiry'][:4]}-{q['expiry'][4:6]}-{q['expiry'][6:]}"
        for k, side, px, s in ((q["strike"], "SLD", hi, -1), (q["low"], "BOT", lo, 1)):
            self.fills.append({"day": day, "sec": "OPT", "sym": "XSP", "right": "P", "strike": k, "ref": q["ref"], "side": side, "qty": float(n), "px": px, "fee": 1.2 * n})
            old = self.pos.get((exp, k), (0, 0.0))[0]
            self.pos[exp, k] = (old + s * n, px * 100)
        self.fills.append({"day": day, "sec": "BAG", "sym": "XSP", "ref": q["ref"], "side": "BOT", "qty": float(n), "px": -(w - cost), "fee": 0.0})
        self.cash += 100 * (w - cost) * n - 2.4 * n                  # يُقبض المحصَّلُ الآن، ويُدفع ما يخسره المبيعُ عند الحسم
        self.paid.append(cost)

    async def cancel(self, prefix):
        self.orders = [o for o in self.orders if not o["ref"].startswith(prefix)]
        return {"cancelled": 1}, None

    async def snapshot(self, wait=30.0):
        if self.down:
            return None, "البوّابةُ غيرُ متّصلة"
        day = self.now.astimezone(NY).date().isoformat()
        return {"paper": True, "account": "DU•••67", "orders": [], "history": [], "summary": {}, "full": not self.hide, "fills": [f for f in self.fills if f["day"] == day],
                "positions": [{"sec": "OPT", "sym": "XSP", "right": "P", "expiry": e.replace("-", ""), "strike": k, "qty": q, "avg": a, "px": None} for (e, k), (q, a) in self.pos.items() if q and not self.hide]}, None

    def expire(self, day, px):
        """ما يدفعه الحسابُ فعلاً: كلُّ بوتٍ بقيمته عند الإغلاق الرسميّ."""
        x = round(px / 10, 2)
        for (e, k), (q, _) in list(self.pos.items()):
            if e == day:
                self.cash += 100 * q * max(k - x, 0)
                del self.pos[e, k]


def ledger(**kw):
    st = T.fresh(250.0, True, "us")
    st["settings"] = {"dip": True, "rng": True, "broker": True, **kw}
    return st


CLOSES = [7000 + i * .5 for i in range(320)]


def run(A, start, path, st=None, vols=None, exam=False, strong=False, fresh=True, before=None):
    """كلُّ ليلةٍ من 15:54 إلى 16:59: قراءةٌ ثابتةٌ قبل الإغلاق، ثمّ الإغلاقُ الرسميّ. ‏path إغلاقُ كلّ جلسة — وسعرُ القرار هو الإغلاق نفسُه."""
    if fresh:
        for f in ("broker_fast.json", "broker_drill_idx.json"):
            if os.path.exists(os.path.join(_SB, "saqr", f)):
                os.remove(os.path.join(_SB, "saqr", f))
        if not exam:
            BX.save({**BX.load(), "done": "x"})
    st = ledger() if st is None else st
    T.load = lambda market="us": st
    BK.place, BK.cancel, BK.snapshot = A.place, A.cancel, A.snapshot
    day, days = start, {}
    for i, px in enumerate(path):
        A.px, A.vol, days[day] = px, (vols or [11.0] * len(path))[i], px
        A.orders = []
        st["rng_meta"] = {"date": day, "done": True}

        async def read(now, end=None, px=px):
            c = CLOSES if strong else [8000.0] * 320
            return {"closes": c, "px": px, "seen": px, "vol": A.vol, "fear": None}, ""

        async def close_of(d, end, now):
            return days.get(d)
        RG.read, RG.close_of = read, close_of
        clock = T.us_clock(at(day, "12:00"))
        now, stop = clock[1] - dt.timedelta(minutes=6), clock[1] + dt.timedelta(minutes=59)
        gone = False
        while now < stop:
            A.now, T._now = now, lambda now=now: now
            if before:
                before(day, now.astimezone(NY).strftime("%H:%M"))
            if not gone and now >= clock[1] + dt.timedelta(minutes=5):
                A.expire(day, px)
                gone = True
            asyncio.run(BX.tick())
            asyncio.run(FA.tick())
            now += dt.timedelta(minutes=1)
        day = after(day)
    return FA.load()


KEEP = RG.read, RG.close_of
P, SRC = FA.plan(), (ROOT / "scripts/research/saqr_paths/fast_plan.py").read_text(encoding="utf-8")

# ١ الجدول
acts = [(m, w, q) for m in range(7) for w in (1, 2, 3) for q in range(1, 7)]
cells = [c for k in ("strong", "plain") for h in P[k] for c in h]
check(P["start"] == 250 and P["goal"] == 1000 and P["days"] == 21 and P["step"] == 10 and [tuple(a) for a in P["acts"]] == acts and len(P["strong"]) == len(P["plain"]) == 21
      and all(len(h) == 101 for k in ("strong", "plain") for h in P[k]) and any(cells) and not any(c for k in ("strong", "plain") for h in P[k] for c in h[99:] + h[:int(FA.LOW / 10)]), "١ الجدولُ بأبعاد القياس: 21 جلسةً ومئةُ خطوةٍ بعشرة دولارات، ولا شراءَ بعد الهدف ولا دون أصغر أمر")
check(f"M, WIDE, QTY = ({', '.join(f'{x:g}' if x % 1 else f'{x:g}.' for x in P['times'])}), (1, 2, 3), (1, 2, 3, 4, 5, 6)" in SRC and "(d.min(1) < .06) & OPEN" in SRC and "np.arange(704, 700" in SRC and "FEE, STEP = 250., 2.4, 10" in SRC
      and FA.NEAR == .06 and SS.FEE == 2.4 and FA.REACH == (704 / 733, 740 / 733) and "GOAL * .985" in SRC and FA.DONE == .985, "١ب وثوابتُ التنفيذ هي ثوابتُ القياس نفسُها")
bad = []
for vol in (7.0, 11.0, 16.0, 28.0):
    for h in (1, 5, 10, 21):
        for cash in range(20, 985, 35):
            for s in (True, False):
                if g := FA.pick(h, s, cash, cash, 7400.0, vol):
                    q, err = BR.check_order(SS.order({"exp": "2026-12-29"}, {**g, "ref": "saqr:fast:2026-12-28:in"}))
                    if err or g["qty"] * (100 * g["cap"] + SS.FEE) > cash + 1e-6 or g["cap"] < g["est"] or not 704 / 733 <= g["k"] / 740 <= 740 / 733:
                        bad.append((vol, h, cash, s, g, err))
check(not bad, "٢ كلُّ ما يختاره الجدولُ يكفيه النقدُ بعمولته، وتقبله البوّابة، وعند حدٍّ مقيس", bad[:2])
g = FA.pick(21, False, 250, 250, 7400.0, 11.0)
row = next(a for a in P["plain"][20][25])
check(g and [P["acts"][row][1], P["acts"][row][2]] == [g["w"], g["qty"]] and abs(g["est"] / g["w"] - 1 / P["times"][P["acts"][row][0]]) < .06 and FA.pick(21, False, 250, 15, 7400.0, 11.0) is None,
      "٢ب ويبدأ بأوّل ما في خانته، ودون ثمنه لا شيء", g)

# ٣ ليالٍ متتابعة: المالُ يساوي ما يقوله الحساب
D0, A = "2026-12-28", Account()
path = [7400, 7412, 7431, 7420, 7455, 7449, 7470, 7466]
d = run(A, D0, path)
got = [r for r in d["rows"]]
seen, u, ok3 = {}, 250.0, True
for r in got:                                                     # النقدُ في كلّ ليلة: ما حُسم قبلها وحده
    back = sum(x["paid"] for x in got if x["exp"] < r["date"] and x["state"] == "done" and x["n"] == r["n"])
    out = sum(FA._cost(x) for x in got if x["date"] < r["date"] and x["n"] == r["n"])
    ok3 &= r["state"] not in ("held", "done") or FA._cost(r) <= 250 - out + back + 1e-6
value = sum(x["value"] - 250 for x in d["past"]) + d["cash"] - 250
check(len(got) >= 3 and ok3 and abs(value - A.cash + sum(100 * r["w"] * r["qty"] for r in got if r["state"] == "held")) < .02 and all(len([o for o, _ in A.log if o["ref"] == r["ref"]]) == 1 for r in got), "٣ ما اشتُري الليلةَ لا يعود إلى اليد قبل إغلاق الغد، ومالُ الدفتر مالُ الحساب",
      [round(value, 2), round(A.cash, 2), [(r["date"][5:], r["k"], r["w"], r["qty"], r["px"], r["paid"]) for r in got if r["state"] == "done"]])
check(all(BR.check_order(o)[1] is None and o["ref"] == f"saqr:fast:{o['ref'].split(':')[2]}:in" for o, _ in A.log), "٣ب وكلُّ أمرٍ بعلامة الخطّة وحدها، وقبلته البوّابة")

# ٤ نهايات الدورة
up = run(Account(), D0, [7400 * 1.012 ** i for i in range(15)])
check(up["past"] and up["past"][0]["how"] == "goal" and up["past"][0]["value"] >= 985 and up["n"] == len(up["past"]) + 1 and next(r for r in up["rows"] if r["n"] == 2)["worth"] == 250, "٤ بلوغُ الهدف يطوي الدورة، والتاليةُ من 250$", up["past"][:2])
dn = run(Account(), D0, [7400 * .99 ** i for i in range(12)])
check(dn["past"] and dn["past"][0]["how"] == "out" and dn["past"][0]["value"] < FA.LOW, "٤ب ونفادُ المال يطويها", dn["past"][:2])
FA_pick = FA.pick
FA.pick = lambda h, s, worth, cash, px, vol: {"k": 733, "w": 1, "qty": 1, "est": .9, "cap": .97} if h in (21, 20) else None
tm = run(Account(), D0, [7400] * 24)
FA.pick = FA_pick
check([x["how"] for x in tm["past"]] == ["time"] and tm["past"][0]["from"] == D0 and tm["past"][0]["end"] == after(D0, 20), "٤ج وانتهاءُ جلساتها الإحدى والعشرين يطويها بما فيها", tm["past"])

# ٥ التنفيذ
A = Account(extra=.30)
d = run(A, D0, [7400, 7400])
check(all(r["state"] == "missed" for r in d["rows"]) and len(d["rows"]) == 2 and d["cash"] == 250 and not A.orders and "لم يُنفَّذ" in d["why"], "٥ ما طلب السوقُ فيه فوق الحدّ يُلغى ولا يُنقص المال", d["why"])
FA.pick = lambda *a: {"k": 735, "w": 1, "qty": 3, "est": .75, "cap": .99}
A = Account(part=1)
d = run(A, D0, [7400])
check(d["rows"][0]["state"] == "held" and d["rows"][0]["qty"] == 1 and round(d["cash"], 2) == round(250 + A.cash - 100, 2), "٥ب والمنفَّذُ بعضُه يُسجَّل وحده", d["rows"][0]["qty"])
A = Account()
A.deaf = True
d = run(A, D0, [7400])
check(d["rows"][0]["state"] == "held" and round(d["cash"], 2) == round(250 + A.cash - 300, 2) and len({o["ref"] for o, _ in A.log}) == 1, "٥ج وضياعُ ردّ البوّابة لا يكرّر الأمر")

# ٦ الانقطاع
A = Account()


def cut(day, hm):
    A.down = day == D0 and hm >= "15:56"


d = run(A, D0, [7400, 7390], before=cut)
r = d["rows"][0]
check(r["state"] == "done" and r["qty"] == 3 and abs(r["px"] - A.paid[0]) < .001 and r["fee"] == 0, "٦ انقطعت ليلتَها فعُرف ما اشتُري من مركزه بكلفته", (r["px"], r["qty"]))
A = Account()


def late(day, hm):                                               # ‏D1181: وعادت في اليوم التالي وقائمةُ مراكزها فارغةٌ دقائق
    cut(day, hm)
    A.hide = day != D0 and hm < "15:58"
    if A.hide:
        SEEN.append(FA.load()["rows"][0]["state"])


SEEN: list = []
d = run(A, D0, [7400, 7390], before=late)
r = d["rows"][0]
check(set(SEEN) == {"sent"} and r["state"] == "done" and r["qty"] == 3 and abs(r["px"] - A.paid[0]) < .001, "٦أ ‏D1181 وقائمةٌ ناقصةٌ بعد العودة لا تقول «لم يُنفَّذ»: يُنتظر حتى تكتمل", (sorted(set(SEEN)), r["state"], r["qty"]))
A = Account()


def dead(day, hm):
    A.down = not (day == D0 and hm <= "15:55")


d = run(A, D0, [7400, 7390, 7390], before=dead)
check(d["rows"][0]["state"] == "lost" and d["past"][0]["how"] == "lost" and d["past"][0]["value"] is None and d["n"] == 2 and d["cash"] == 250, "٦ب وما لا يُعرف لا تُختلق له نتيجة: تُطوى الدورةُ بلا رقم", d["past"])

# ٧ لا أمر
off = {}
for name, st in (("أوقف الأوامر", ledger(broker=False)), ("فكّ الربط", {**ledger(), "bk_meta": {"held": "x"}})):
    A = Account()
    run(A, D0, [7400], st=st)
    off[name] = len(A.log)
A, live = Account(), BK.live
BK.live = lambda: True
d = run(A, D0, [7400])
off["الأساسي"] = len(A.log) + (FA.view() is not None) + len(SS.others("main", D0))
BK.live = live
A = Account()
d = run(A, "2026-12-24", [7400])
check(not any(off.values()) and not A.log and "عطلة" in d["why"] and d["from"] is None, "٧ لا أمرَ وقد أوقفه المالك أو فكّ الربط أو في الأساسيّ أو قبل عطلةٍ طويلة", off)
A = Account(extra=.40)
run(A, D0, [7400], before=lambda day, hm: hm == "15:57" and (asyncio.run(BM.halt(T.load())), None)[1])
check(FA.load()["rows"][0]["state"] == "missed" and FA.load()["rows"][0].get("halted") and "أُوقفت" in FA.load()["why"] and not A.orders, "٧ب وزرُّ الإيقاف يُلغي أمرَها المعلَّق", FA.load()["why"])

# ٨ عقودٌ متجاورة: يشتري الامتحانُ والخطّةُ وصقر لليوم نفسِه
FA.pick = lambda *a: {"k": 736, "w": 2, "qty": 2, "est": 1.2, "cap": 1.99}
A = Account()
st = ledger()
frozen = copy.deepcopy({k: v for k, v in st.items() if k not in ("rng_meta", "bk_meta")})
d = run(A, D0, [7400, 7405, 7402, 7399], st=st, exam=True)
bx = BX.load()
check(bx["clean"] >= 9 and bx["why"] is None and not any(r["state"] == "lost" for r in bx["rows"]), "٨ الامتحانُ يعدّ عملياتِه كما كان والخطّةُ تشتري إلى جانبه", (bx["clean"], bx["why"]))
raw = {"positions": [{"sec": "OPT", "sym": "XSP", "right": "P", "expiry": "20261229", "strike": k, "qty": q, "avg": 100.0} for k, q in ((737.0, -1), (735.0, 1))]}
two = [(737, 1, 1), (736, 1, 1)]
check(SS.held(SS.without(raw, "2026-12-29", [(736, 1, 1)]), "2026-12-29") == {737.0: -1.0, 736.0: 1.0} and SS.held(SS.without(raw, "2026-12-29", two), "2026-12-29") == {}
      and SS.without(raw, "2026-12-29", []) is raw and raw["positions"][0]["qty"] == -1, "٨ب وما تقاصّ بين دفترين يُردّ إلى كلٍّ منهما ما له")
st["positions"] = [{"rng": True, "bk": {}, "expiry": "2026-12-29", "qty": 2, "sides": [{"right": "C", "k": 735, "w": 1, "px": .8}]}, {"rng": True, "expiry": "2026-12-29", "qty": 9, "sides": [{"k": 700, "w": 1}]}]
FA.save({**FA.load(), "rows": [{"n": 1, "exp": "2026-12-29", "state": "held", "k": 736, "w": 2, "qty": 2}]})
BX.save({**BX.load(), "rows": [{"exp": "2026-12-29", "state": "held", "k": 734}]})
want = {"main": {(734, 1, 1), (736, 2, 2)}, "test": {(736, 2, 2)}, "fast": {(734, 1, 1)}}
st["positions"][0]["bk"] = {"state": "held"}
want["test"] |= {(735, 1, 2)}
want["fast"] |= {(735, 1, 2)}
check({k: set(SS.others(k, "2026-12-29")) for k in want} == want and not SS.others("main", "2026-12-30"), "٨ج ولكلّ دفترٍ ما لغيره وحده")
st["positions"] = []
check({k: v for k, v in st.items() if k not in ("rng_meta", "bk_meta")} == frozen and not (st.get("bk_meta") or {}).get("errors"), "٨د ومحفظةُ صقر كما كانت")
FA.pick = FA_pick
RG.read, RG.close_of = KEEP

# ٩ الوصل
src = lambda p: (ROOT / p).read_text(encoding="utf-8")                # noqa: E731
sch, body = src("backend/app/scheduler/scheduler.py"), src("backend/app/services/broker_fast.py")
job = sch[sch.index("async def job_saqr_auction"):sch.index("async def job_saqr_levels")]
check(job.index("BD.tick()") < job.index("BX.tick()") < job.index("FA.tick()") < job.index('_saqr_lab("auction")') and job.count("try:") == 6 and job.index("CV.tick()") < job.index("FL.tick()") < job.index("BX.tick()") and '"fast": PG.seen(FA.view(), "fast")' in src("backend/app/services/saqr_trader.py")
      and "*FA.halted()" in src("backend/app/services/broker_mirror.py") and "T.save" not in body and "BM.fault" not in body, "٩ بعد صقر والامتحان في محاولةٍ مستقلّة، وزرُّ الإيقاف يشمله، ولا يكتب في محفظة صقر")
scr = src("frontend/src/components/saqr/SaqrBroker.tsx") + src("frontend/src/components/saqr/SaqrPlans.tsx")
check('role={`${id}-fast`}' in scr and "d.fast &&" in scr and '<PlanBooks d={sl} id="sqb"' in scr and re.search(r"fast\?: FastView", src("frontend/src/components/saqr/saqr.ts")) is not None, "٩ب وتعرضه شاشةُ الوسيط")
hy = json.loads(src("docs/saqr_hypotheses.json"))
rows = next(v for v in hy.values() if isinstance(v, list))
check(any(h["id"] == "H159" and "D1154" in str(h) for h in rows), "٩ج وفرضيّتُه في السجلّ")
print("\nالنتيجة:", "نظيف ✔" if not fail else "فيها عيب ✘")
sys.exit(fail)

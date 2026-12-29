#!/usr/bin/env python3
"""حارسُ D1158 — امتحانُ التنفيذ ثلاثون عمليةً في خمس ليالٍ، بسجلٍّ كاملٍ لكلّ أمرٍ وكشفٍ يقابل النظريَّ بالفعليّ (المالك 2026-12-24).

  ١ لا يكتمل قبل ثلاثين عمليةً ولا قبل خمس ليالٍ، ولا يسقط من الدفتر أمر
  ٢ لكلّ أمرٍ: السعرُ المحسوب، والعرضُ والطلبُ لحظةَ إرساله، وحدُّه، وثمنُه، ووقتُ تنفيذه، وعمولتُه، وتسويتُه، ونتيجتُه
  ٣ المرفوضُ وما لم يُنفَّذ وما أسقطه الوسيطُ بعد قبوله: يبقى بسببه ووقته، ويُحسم نظريّاً، ويدخل التقييم — وما أوقفه المالكُ ليس منه
  ٤ الفرقُ بين النظريّ والفعليّ = السعر + العمولة + ما لم يُنفَّذ، والتوزيعُ كاملٌ لا متوسّطٌ وحده، وما لا يُعرف لا يُقدَّر
  ٢د ‏D1159: العرضُ والطلبُ يُقرآن في ثواني الإرسال ولا يؤخّرانه؛ والمتأخّرُ موسومٌ باسمه ولا يدخل حساباً ولو قال نوعُه غيرَ ذلك بلا اشتراك، ولا لحظيٌّ قُرئ بعيداً عن الإرسال؛ وتعذّرُ القراءة لا يمنع الأمر
  ٣د وكلُّ تصفيرٍ وكلُّ ليلةٍ بلا أمرٍ في سجلٍّ لا يُقصّ · ٤و والليلةُ هي العيّنةُ المستقلّة، وكلُّ سعرٍ صافٍ لعقدين معاً
  ٥ البوّابة: ‏live وorders لا تُفتحان إلا بالامتحان والمراجعة وكلمة المالك معاً — ومراجعةُ امتحانٍ لا تصلح لغيره، ولا شيءَ في التطبيق يكتبها
  ٣ز-ط ‏D1166: لا أمران مفتوحان على جهتي عقدٍ واحد: تخرج المتجاورةُ دفعتين، والخطّةُ السريعةُ تنتظر الامتحان، وأمرُ صقر أوّلاً

    python3 scripts/audit/exam_d1158.py
"""
import asyncio
import contextlib
import datetime as dt
import importlib.util
import io
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d1158_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
from app.core.config import settings                # noqa: E402
from app.services import broker_big as BG           # noqa: E402
from app.services import broker_drill_idx as BX     # noqa: E402
from app.services import broker_exam as EX          # noqa: E402
from app.services import broker_fast as FA          # noqa: E402
from app.services import broker_goal as GO          # noqa: E402
from app.services import broker_ibkr as BK          # noqa: E402
from app.services import saqr_range as RG           # noqa: E402
from app.services import saqr_replay as RP          # noqa: E402
from app.services import saqr_spread as SS          # noqa: E402
from app.services import saqr_trader as T           # noqa: E402


def mod(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


BR, READY = mod("sp_bridge58", "docker/ibgw/bridge.py"), mod("sp_ready58", "scripts/ops/ibkr_ready.py")
NY, UTC = ZoneInfo("America/New_York"), dt.timezone.utc
settings.IBKR_BRIDGE_TOKEN = "t0k"
SS.LOOK_S = 0
fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}{' — ' + str(detail) if detail != '' else ''}")


class Account:
    """حسابٌ تجريبيٌّ وهميّ: ينفّذ العقدين معاً بعد ثوانٍ من قبول الأمر، ويحفظ وقتَ التنفيذ وعمولتَه، وتمرّ أوامرُه وقراءاتُه بحدود الوسيط الحقيقيّة."""

    def __init__(self, ask=0.8, refuse=(), drop=(), first=0, kind=3, fee=1.15, hang=False):
        self.ask, self.refuse, self.drop, self.first, self.kind, self.fee, self.hang = ask, refuse, drop, first, kind, fee, hang
        self.own, self.orders, self.fills, self.history, self.log, self.reads = {}, [], [], [], [], []
        self.busy, self.early = False, 0
        self.crossed: list = []

    async def place(self, o):
        q, err = BR.check_order(o)
        self.log.append(o)
        self.early += not self.busy                            # أمرٌ خرج والقراءةُ لم تُطلب بعد أو قد انتُظرت
        await asyncio.sleep(0)
        if err:
            return None, err
        if o["strike"] in self.refuse:
            return None, "رفضته IBKR (الرمز 201)"
        if self.first:
            self.first -= 1
            return None, "البوّابةُ غيرُ متّصلة"
        if o["strike"] in self.drop:
            self.history.append({"ref": o["ref"], "status": "Inactive", "filled": 0.0})
            return {"ref": o["ref"]}, None
        if any(x["expiry"] == q["expiry"] and (x["low"] == q["strike"] or x["strike"] == q["low"]) for x in self.orders):      # ‏D1166: كما ترفضها IBKR — بعد أن يُقبل الإرسال
            self.crossed.append(o["ref"])
            self.history.append({"ref": o["ref"], "status": "Cancelled", "filled": 0.0})
            return {"ref": o["ref"]}, None
        self.orders.append(dict(q))
        return {"ref": o["ref"]}, None

    def trade(self):
        for o in list(self.orders):
            ask = self.ask(o["strike"]) if callable(self.ask) else self.ask
            if ask > o["lmt"]:
                continue
            self.orders.remove(o)
            at = (T._now() + dt.timedelta(seconds=7)).isoformat()
            for k, side, n, px in ((o["low"], "BOT", 1, 0.2), (o["strike"], "SLD", -1, round(1.2 - ask, 2))):
                self.own[o["expiry"], k] = self.own.get((o["expiry"], k), 0) + n
                self.fills.append({"sym": "XSP", "expiry": o["expiry"], "ref": o["ref"], "qty": 1.0, "sec": "OPT", "right": "P", "strike": k, "side": side, "px": px, "fee": self.fee, "t": at})
            self.own = {k: v for k, v in self.own.items() if v}

    async def cancel(self, prefix):
        self.orders = [o for o in self.orders if not o["ref"].startswith(prefix)]
        return {"cancelled": 0}, None

    async def quotes(self, legs):
        g, err = BR.check_quotes({"legs": legs})
        self.reads.append((T._now().isoformat(timespec="seconds"), len(legs), len(self.log)))
        self.busy = True
        try:
            await asyncio.sleep(60 if self.hang else 0.01)
        finally:
            self.busy = False
        return (None, err) if err else ([{**x, "bid": round((x["strike"] - 700) / 5 + 0.05, 2), "ask": round((x["strike"] - 700) / 5 + 0.09, 2), "ask_size": 9, "type": self.kind} for x in g], None)

    async def snapshot(self, wait=30.0):
        pos = [{"sec": "OPT", "sym": "XSP", "expiry": e, "right": "P", "strike": k, "qty": float(n), "avg": 30.0, "px": 0.3} for (e, k), n in self.own.items()]
        got = {"paper": True, "account": "DU•••67", "positions": pos, "orders": [dict(o) for o in self.orders], "fills": [dict(f) for f in self.fills], "history": [dict(h) for h in self.history], "summary": {}}
        self.trade()                                              # والتنفيذُ بعد ثوانٍ: يُرى في القراءة التالية
        return got, None


NOW: dict = {}
CLOSE: dict = {}


async def rd(now, end=None):
    return {"closes": NOW["closes"], "px": 7310.0, "seen": 7310.0, "vol": 12.0, "fear": None}, ""


async def official(day, end, now):
    return CLOSE.get(day, 7310.0)
RG.read, RG.close_of = rd, official
DAYS = [x for x in (dt.date(2026, 12, 23) + dt.timedelta(days=i) for i in range(40)) if T.us_clock(dt.datetime(x.year, x.month, x.day, 12, tzinfo=NY))]


def run(days, A, start=None, before=None, closes=None):
    """أيّامٌ متتاليةٌ دقيقةً دقيقةً حول الإغلاق — وصقرُ قرّر قبلها."""
    if start is not None:
        if os.path.exists(BX._path()):
            os.remove(BX._path())
        if start:
            BX.save({**BX.load(), **start})
    NOW["closes"] = closes or [7000.0] * 260
    st = T.fresh(250.0, True, "us")
    st["settings"] = {"rng": True}
    T.load = lambda market="us": st
    BK.place, BK.cancel, BK.snapshot, BK.quotes = A.place, A.cancel, A.snapshot, A.quotes
    for i, x in enumerate(days):
        end = T.us_clock(dt.datetime(x.year, x.month, x.day, 12, tzinfo=NY))[1]
        for m in range(-10, 26):
            now = end + dt.timedelta(minutes=m, seconds=2)
            T._now = lambda: now.astimezone(UTC)
            if before:
                before(i, m)
            if m == -5:
                st["rng_meta"] = {"date": x.isoformat(), "done": True, "do": "none"}
                for b in (FA, GO, BG):                            # ‏D1213: والخططُ قرّرت ليلتَها — وترتيبُها مع الامتحان في ‏rehearsal_d1213.py
                    b.save({**b.load(), "day": x.isoformat()})
            A.trade()
            asyncio.run(BX.tick())
        A.fills, A.orders, A.history = [], [], []
        A.own = {k: v for k, v in A.own.items() if k[0] > x.strftime("%Y%m%d")}
    return BX.load()


# ١ العدد والليالي
check((BX.NEED, BX.NIGHTS) == (30, 5), "١ ثلاثون عمليةً في خمس ليالٍ")
# ‏D1223 (المالك 2026-12-29: «لماذا لا ينتهي الامتحان خلال يوم او يومين»): من حالِه تلك الليلة — سبعٌ في ليلتين وستٌّ تُحسم — تكتمل الثلاثون بليلتَي شراءٍ أخريين
FAST = BX.NIGHT, BX.SPARE
held = [{"id": c, "date": "2026-12-23", "exp": "2026-12-24", "close": "2026-12-23T21:00:00+00:00", "end": "2026-12-24T18:00:00+00:00", "k": 724 + i, "right": "P", "qty": 1, "cap": 0.95, "state": "held", "px": 0.8, "paid": None, "fee": 2.3, "ref": f"saqr:test:h-{c}:in", "spx": 7310.0, "vol": 12.0, "strong": True} for i, c in enumerate("abcdef")]


def soon(per, miss=(), last=()):
    """من حال ليلة 28 ديسمبر بليلتَي شراءٍ بعدها: كم اشتُري في كلٍّ منهما وأتمّ العددُ — و‏miss وlast عقودٌ يطلب السوقُ فيها فوق حدّها في الأولى والثانية."""
    BX.NIGHT, BX.SPARE = per
    A = Account()
    for r in held:
        for k, n in ((r["k"], -1), (r["k"] - 1, 1)):
            A.own["20261224", k] = A.own.get(("20261224", k), 0) + n
    A.own = {k: v for k, v in A.own.items() if v}

    def ask(i, m):
        A.ask = lambda k: 0.97 if k in ((miss, last, ())[min(i, 2)]) else min(0.8, round(RP.ask(731.0, k, 12.0, "C", 1) + .03, 2))      # ‏D1231: والأبعدُ أرخص
    CLOSE.update({x.isoformat(): 7405.0 for x in DAYS[:5]})
    d = run(DAYS[1:4], A, {"clean": 7, "nights": ["2026-12-21", "2026-12-22"], "rows": [dict(r) for r in held], "day": "2026-12-23"}, ask)
    n = {}
    for r in d["rows"][len(held):]:
        n[r["date"]] = n.get(r["date"], 0) + 1
    CLOSE.clear()
    return d["clean"], len(d["nights"]), bool(d["done"]), list(n.values())


got = [soon(FAST), soon(FAST, miss=(730,)), soon(FAST, last=(730,)), soon((5, 0))]
check(FAST == (9, 1) and got[:3] == [(30, 5, True, [9, 9]), (30, 5, True, [9, 10]), (30, 5, True, [9, 9])] and got[3][0] < 30 and not got[3][2],
      "١هـ ‏D1223: من سبعٍ في ليلتين وستٍّ تُحسم تكتمل الثلاثون بليلتَي شراءٍ في خمس ليالٍ — ولو لم يُشترَ في إحداهما أمر", got)
BX.NIGHT, BX.SPARE, BX.WAYS = 5, 0, BX.WAYS[:6]      # وما يلي آليّةُ الامتحان نفسُها بخمسةٍ في الليلة
A = Account()
seen = []


def note(i, m):
    if m == 25:
        d = BX.load()
        seen.append((d["clean"], len(d["nights"]), bool(d["done"])))
d = run(DAYS[:9], A, {}, note)
check(d["clean"] == 30 and len(d["nights"]) == 6 and d["done"] and len(d["rows"]) == 30 and all(x[2] == (x[0] == 30) for x in seen) and not A.own and [s[0] for s in seen][:3] == [0, 5, 10],
      "١ب خمسةٌ كلَّ ليلةٍ حتى تكتمل الثلاثون ثمّ يقف وحده", seen)
A = Account()
d = run(DAYS[:9], A, {"clean": 30, "nights": ["2026-12-18"], "day": "2026-12-22"})
check(d["done"] and len(d["nights"]) == 5 and len(d["rows"]) == 4 and all(sum(1 for r in d["rows"] if r["date"] == x) == 1 for x in d["nights"][1:]), "١ج وثلاثون في ليلةٍ لا تكفي: أمرٌ واحدٌ كلَّ ليلةٍ حتى تكتمل خمسُ ليالٍ", [d["nights"], len(d["rows"])])
BX.save({**BX.load(), "rows": [{**d["rows"][0], "ref": str(i)} for i in range(300)]})
check(len(BX.load()["rows"]) == 300, "١د ولا يسقط من الدفتر أمرٌ قبل التقييم")

# ٢ السجلُّ الكامل
A = Account(ask=lambda k: 0.97 if k == 725 else 0.8)                 # أعمقُها أغلاها — وهو الذي يخرج آخراً (‏D1213)
CLOSE["2026-12-28"] = 7265.0
run(DAYS[:1], A, {})
A.ask = 0.8
d = run(DAYS[1:3], A)
rows = d["rows"]
got = [r for r in rows if r["state"] == "done"]                  # وعقدا 7,270 بين حدّيهما ينتظران الرقمَ النهائيّ
gap = [(dt.datetime.fromisoformat(r["sent_at"]) - dt.datetime.fromisoformat(r["quote"]["at"])).total_seconds() for r in rows if r["quote"]]
need = ("est", "sent_at", "quote", "after", "legs", "cap", "px", "filled_at", "fee", "official", "paid", "pl", "strong")
hole = [(r["k"], k) for r in got for k in need if r.get(k) is None]
six = [r for r in rows if r["date"] == "2026-12-24"]
check(len(got) == 9 and not hole and gap == [0.0] * len(rows) and len(six) == 6 and max(x[1] for x in A.reads) <= 6 and all(r["est"] == RP.ask(731.0, r["k"], 12.0, "C", 1) for r in rows)
      and all(EX._secs(r) in (7, 67) for r in got) and not A.crossed and all((r["quote"]["ask"], r["quote"]["bid"], r["fee"]) == (0.84, 0.76, 2.3) and not r["quote"]["live"] for r in got),
      "٢ لكلّ أمرٍ منفَّذٍ حقولُه كلُّها — والعرضُ والطلبُ مقروءان عند إرساله لا بعده، ولستّة أوامر", [hole, gap, len(A.reads)])
one = rows[3]
check(one["state"] == "missed" and one["miss"] == "price" and one["quote"]["ask"] == 0.84 and one["official"] == 7310.0 and one["would"] == 100.0 and one["est"] and "pl" not in one and all(r["strong"] for r in rows),
      "٢ب وما لم يُنفَّذ بمثلها: سعرُه المحسوبُ والعرضُ لحظتَه وما كان سيدفعه — ولا نتيجةَ له", {k: one.get(k) for k in ("miss", "quote", "would")})
weak = run(DAYS[:1], Account(), {}, closes=[7400.0] * 260)["rows"]
check(weak and not any(r["strong"] for r in weak), "٢ج وليلةٌ ليست ليلةَ قوّةٍ تُعرف من غيرها")

# ٢د اللحظيُّ والمتأخّر
late = EX.report(rows)
leg = got[0]["quote"]["legs"]
net = all(r["quote"]["ask"] == round(1 - r["quote"]["legs"][0][0] + r["quote"]["legs"][1][1], 2) and r["quote"]["bid"] == round(1 - r["quote"]["legs"][0][1] + r["quote"]["legs"][1][0], 2) and r["px"] == round(1 - r["legs"][0] + r["legs"][1], 2) for r in got)
check(late["live"] == 0 and late["late"] == len(rows) and late["mid"] is None and late["wide"] is None and late["gaps"]["العرض والطلب اللحظيان عند الإرسال"] == len(rows) and net and all(r["after"]["live"] is False for r in rows),
      "٢د المتأخّرُ موسومٌ ولا يُقاس به شيء، ويُعدّ اللحظيُّ ناقصاً — وكلُّ سعرٍ صافٍ لعقدين معاً، وثمنُ كلٍّ منهما إثباتٌ محفوظ", [late["live"], late["late"], leg])
A = Account(kind=1)
lie = EX.report(run(DAYS[:1], A, {})["rows"])
settings.IBKR_LIVE_QUOTES = "yes"
A = Account(kind=1)
d = run(DAYS[:1], A, {})
true = EX.report(d["rows"])
settings.IBKR_LIVE_QUOTES = "no"
check(lie["live"] == 0 and lie["mid"] is None and true["live"] == 5 and true["mid"]["p50"] == 0.0 and true["wide"]["p50"] == 8.0 and not any("after" in r for r in d["rows"]) and [x[2] for x in A.reads] == [0, 2, 4] and A.early == 0,
      "٢هـ ونوعٌ يقول «لحظيّ» بلا اشتراكٍ معلَنٍ لا يُصدَّق، وباشتراكٍ يُقاس به ويُطلب قبل أوّل أمرٍ ولا يُقرأ بعده", [lie["live"], true["live"], A.reads])
far = [{**r, "quote": {**r["quote"], "at": (dt.datetime.fromisoformat(r["sent_at"]) + dt.timedelta(seconds=s)).isoformat()}} for r, s in zip(d["rows"], (5, 6, -5, -6, 900))]
check([EX.live(r) is not None for r in far] == [True, False, True, False, False], "٢هـ٢ ولحظيٌّ قُرئ أبعدَ من خمس ثوانٍ عن الإرسال ليس سعرَ لحظته")
BX.QUOTE_WAIT, keep_wait = 0.05, BX.QUOTE_WAIT
A = Account(hang=True)
real_after, BX._after = BX._after, (lambda d, now: asyncio.sleep(0))
d = run(DAYS[:1], A, {})
BX.QUOTE_WAIT, BX._after = keep_wait, real_after
check(keep_wait == 20.0 and A.early == 0 and [r["state"] for r in d["rows"]] == ["held"] * 5 and all(r["quote"] is None for r in d["rows"]) and EX.report(d["rows"])["late"] == 0, "٢و وقراءةٌ لم تكتمل لا تؤخّر أمراً ولا تمنعه — ويبقى حقلُها غيرَ متوفّر", A.early)
A = Account(fee=None)


def slow(i, m):
    if m == 8:
        for f in A.fills:
            f["fee"] = 1.2
d = run(DAYS[:1], A, {}, slow)
check(all(r["fee"] == 2.4 and "fee_est" not in r for r in d["rows"]) and EX.report(d["rows"])["fee"] == 12.0, "٢ز وعمولةٌ تأخّر خبرُها تُقرأ متى وصلت بدل المفروضة", [(r["fee"], r.get("fee_est")) for r in d["rows"]])

# ٣ المرفوض وما أسقطه الوسيط
A = Account(refuse=(728,), drop=(725,))
d = run(DAYS[:2], A, {})
by = {r["k"]: r for r in d["rows"] if r["date"] == "2026-12-23"}
rep = EX.report(d["rows"])
v = BX.view()
check(by[728]["miss"] == "refused" and "201" in by[728]["err"] and len(by[728]["log"]) == 4 and all(x["at"] and "201" in x["err"] for x in by[728]["log"]) and by[728]["would"] == 100.0
      and by[725]["miss"] == "refused" and "Inactive" in by[725]["err"] and rep["refused"] == 4 and rep["price"] == 0 and rep["filled"] == 7 and rep["sent"] == 11 and rep["tries"] >= 8 and rep["all"]["n"] == 5 and rep["all"]["filled"] == 3,
      "٣ الرفضُ عند الإرسال وما أسقطه الوسيطُ بعد قبوله: كلٌّ بسببه ومحاولاته، في التقييم لا خارجه", [rep["refused"], rep["sent"], rep["filled"], by[725]["err"]])
check(sum(1 for r in v["rows"] if r["state"] == "refused") == 2 and v["cmp"]["refused"] == 4 and v["cmp"]["sent"] == rep["sent"] and v["need"] == 30 and v["need_nights"] == 5 and all(r["est"] for r in v["rows"]), "٣ب وتقوله شاشةُ الوسيط", v["cmp"])
A = Account(first=1)
d = run(DAYS[:1], A, {})
r = d["rows"][0]
check(r["state"] == "held" and len(r["log"]) == 1 and dt.datetime.fromisoformat(r["sent_at"]) - dt.datetime.fromisoformat(r["log"][0]["at"]) == dt.timedelta(minutes=1), "٣ج ورفضٌ قُبل الأمرُ بعده يبقى مسجَّلاً، ووقتُ الإرسال وقتُ القبول", [r["log"], r["sent_at"]])

A = Account()
send, look = A.place, A.quotes


async def stop(o):
    x = await send(o)
    if len(A.log) == 1:                                           # ضغط المالكُ الإيقافَ بعد أوّلها وجارتُه في الدفعة لم تخرج
        BX.halted()
        A.orders.clear()
    return x


async def press(legs):
    x = await look(legs)
    if len(legs) > 1 and len(B.log) == 2 and not any(r.get("halted") for r in BX.load()["rows"]):
        BX.halted()                                               # أو وقراءةُ العرض والطلب لم تصل بعد
        B.orders.clear()
    return x
A.place = stop
d = run(DAYS[:1], A, {"clean": 12, "nights": ["a"], "day": "2026-12-22"})
B = Account()
look, B.quotes = B.quotes, press
d2 = run(DAYS[:1], B, {"clean": 12, "nights": ["a"], "day": "2026-12-22"})
check([len(A.log), len(B.log)] == [1, 2] and all(r["halted"] and r["state"] == "missed" for r in d["rows"] + d2["rows"]) and len(d["rows"]) == len(d2["rows"]) == 5 and d["clean"] == d2["clean"] == 12 and not d["events"] and EX.report(d["rows"])["halted"] == 5,
      "٣و وزرُّ الإيقاف في منتصف الإرسال أو القراءة: لا يخرج أمرٌ بعده، ولا تُمحى علامتُه، ولا يُعدّ خطأ", [len(A.log), len(B.log), [(r["state"], r.get("halted")) for r in d["rows"]], [(r["state"], r.get("halted")) for r in d2["rows"]]])

# ٣ز ‏D1166 — ليلةُ 24 ديسمبر: ستّةُ أوامرَ متجاورةٌ خرجت معاً فأسقطت IBKR ثلاثةً منها (الرمز 201)
base = {"rows": [{**x, "date": "2026-12-22", "state": "missed", "miss": "price", "exp": "2026-12-23", "official": 1.0, "would": 0.0} for x in weak[:1]], "day": "2026-12-22"}
A, keep_go = Account(), BX._go
BX._go = lambda d, rows, snap=None: BX._batch(d, rows)
was = run(DAYS[:1], A, base)["rows"][1:]
BX._go = keep_go
k0 = was[0]["k"]
B = Account()
now6 = run(DAYS[:1], B, base)["rows"][1:]
check(len(was) == len(now6) == 6 and [r["k"] - k0 for r in was if r.get("miss") == "refused"] == [-1, 1, 3] and len(A.crossed) == 3 and not B.crossed and all(r["state"] in ("held", "done") and "wait" not in r for r in now6)
      and [o["strike"] - k0 for o in B.log] == [0, 2, -1, 1, 3, -2], "٣ز الأوامرُ المتجاورةُ تخرج دفعاتٍ وأغلاها آخرُها فتُنفَّذ الستّةُ كلُّها — ومعاً تسقط ثلاثةٌ كما سقطت ليلتَها", [len(A.crossed), [o["strike"] - k0 for o in B.log]])
B = Account(ask=0.99)
run(DAYS[:1], B, {}, before=None)
exp, row = now6[0]["exp"], {"exp": now6[0]["exp"], "k": k0 + 1, "w": 2, "qty": 1, "cap": 1.5, "ref": "saqr:fast:x:in", "state": "retry", "n": 1, "right": "P"}
B.orders = [{"ref": now6[2]["ref"], "expiry": exp.replace("-", ""), "strike": k0 + 1, "low": k0, "lmt": .95}, {"ref": now6[1]["ref"], "expiry": exp.replace("-", ""), "strike": k0 - 1, "low": k0 - 2, "lmt": .95}]
BX.save({**BX.load(), "rows": now6})
B.log.clear()
FA.save({**FA.load(), "rows": [row]})
asyncio.run(FA._send(d1 := FA.load(), d1["rows"][0]))
stay = d1["rows"][0]["state"], d1["rows"][0]["err"], len(B.log)
B.orders, B.crossed = B.orders[:1], []                             # نُفّذ الذي يشترك معه في عقد — وبقي الذي يبيع ما يبيعه هو
asyncio.run(FA._send(d1, d1["rows"][0]))
went = d1["rows"][0]["state"], len(B.log), len(B.crossed)
FA.save({**d1, "rows": [{**row, "halted": True}]})
asyncio.run(FA._send(d1, d1["rows"][0]))
check(stay == ("retry", SS.BUSY, 0) and went == ("sent", 1, 0) and d1["rows"][0]["halted"] and len(B.log) == 1, "٣ح والخطّةُ السريعةُ تنتظر أمرَ الامتحان الذي يشاركها عقداً حتى يُنفَّذ، وما أوقفه المالكُ وهو ينتظر لا يخرج", [stay, went])
st = {"rng_q": {"exp": exp, "bk": {"state": "retry"}, "legs": [{"ref": "saqr:main:x:in", "k": k0 + 1, "w": 1}]}}
T.load = lambda market="us": st
first = [SS.clash({"orders": []}, exp, k0 + i) for i in (-1, 0, 1, 2, 3)]
st["rng_q"]["bk"]["state"] = "sent"
check(first == [False, True, False, True, False] and not SS.clash({"orders": []}, exp, k0) and SS.clash({"orders": [{"ref": "saqr:main:x:in"}]}, exp, k0) and not SS.clash({"orders": [{"ref": "saqr:main:x:in"}]}, "2027-01-04", k0),
      "٣ط وأمرُ صقر أوّلاً: ما لم يصل بعدُ أو لم يُنفَّذ ينتظره جارُه، وجلسةٌ أخرى لا تعنيه", first)
FA.save({**FA.load(), "rows": []})

A = Account(refuse=tuple(range(700, 741)))
d = run(DAYS[:1], A, {"clean": 12, "nights": ["a", "b"], "day": "2026-12-22"})
ev = d["events"]
A = Account()


async def deaf(wait=30.0):
    return None, "البوّابةُ غيرُ متّصلة"
A.snapshot = deaf
d2 = run(DAYS[1:3], A)
check(d["clean"] == 0 and d["nights"] == [] and len(d["rows"]) == 5 and [e["kind"] for e in ev] == ["reset"] * 5 and ev[0]["clean"] == 12 and ev[0]["nights"] == 2 and "201" in ev[0]["text"] and all(len(r["log"]) == 4 and all("quote" in x for x in r["log"]) for r in d["rows"])
      and [r["ref"] for r in d2["rows"]] == [r["ref"] for r in d["rows"]] and [(e["date"], e["kind"]) for e in d2["events"][5:]] == [("2026-12-24", "wait"), ("2026-12-24", "none"), ("2026-12-28", "wait"), ("2026-12-28", "none")],
      "٣د عدّادٌ عاد إلى الصفر لا يمحو أمراً ولا محاولة: كلُّ تصفيرٍ بسببه وما بلغه، وكلُّ ليلةٍ مرّت بلا أمرٍ وسببُها", [(e["date"], e["kind"], e["text"][:40]) for e in d2["events"][4:]])
BX.save({**BX.load(), "rows": [{**d["rows"][0], "ref": str(i)} for i in range(1500)], "events": [{"date": str(i), "kind": "wait", "text": "x"} for i in range(1500)]})
check(len(BX.load()["rows"]) == len(BX.load()["events"]) == 1500, "٣هـ ولا حدَّ يُقصّ عنده السجلّ")

# ٤ الكشف
base = {"date": "2026-12-23", "exp": "2026-12-24", "end": "x", "spx": 7310.0, "vol": 12.0, "k": 727, "cap": 0.95, "rule": 0.85, "sent_at": "2026-12-23T20:55:00+00:00", "strong": True}
mk = lambda est, px, fee, paid, **kw: {**base, "state": "done", "est": est, "px": px, "fee": fee, "paid": paid, "official": 7310.0, "quote": {"live": True, "at": "2026-12-23T20:55:01+00:00", "ask": px + .03, "bid": px - .05}, "filled_at": "2026-12-23T20:55:04+00:00", "pl": round(paid - 100 * px - fee, 2), **kw}   # noqa: E731
rs = [mk(.80, .82, 2.4, 100.0), mk(.80, .79, 2.29, 100.0), mk(.70, .76, 2.4, 0.0, strong=False, date="2026-12-28"), mk(.90, .90, 2.4, 100.0, fee_est=True),
      {**base, "state": "missed", "miss": "price", "est": .85, "would": 100.0, "official": 7310.0, "quote": {"live": True, "at": "2026-12-23T20:55:01+00:00", "ask": .97, "bid": .9}}, {**base, "state": "missed", "miss": "refused", "est": .6, "would": 0.0, "official": 7200.0, "log": [{}, {}]},
      {**base, "state": "missed", "miss": "unknown", "est": .8, "would": 100.0, "official": 7310.0}, {**base, "state": "missed", "halted": True, "est": .8}, {**mk(.8, .8, 2.4, 100.0), "px": None, "pl": None, "fee": None},
      {**base, "state": "lost", "est": .8, "px": .8, "fee": 2.4, "would": 100.0}, {**base, "state": "held", "est": .8, "px": .83, "fee": 2.4}]
x = EX.report(rs)
th = 17.6 + 17.6 - 72.4 + 7.6 + 12.6 - 62.4
ac = 15.6 + 18.71 - 78.4 + 7.6
g = x["gap"]
check(abs(x["all"]["theory"] - th) < .01 and abs(x["all"]["actual"] - ac) < .01 and abs(x["all"]["theory"] + sum(g.values()) - x["all"]["actual"]) < .011 and g == {"price": -7.0, "fee": .11, "unfilled": 49.8} and x["all"]["n"] == 6 and x["dark"] == 3,
      "٤ النظريُّ + السعر + العمولة + ما لم يُنفَّذ = الفعليّ، وما لا يُعرف خارج المقابلة ويُقال عددُه", [x["all"], g, x["dark"]])
check(x["dev"] == {"min": -1.0, "p10": -.5, "p25": 0.0, "p50": 1.0, "p75": 2.75, "p90": 4.5, "max": 6.0, "mean": 1.67, "n": 6} and x["mid"]["p50"] == 1.0 and x["wide"]["p50"] == 8.0 and x["secs"]["max"] == 4.0 and x["fees"]["n"] == 5 and x["over"] == 3,
      "٤ب والتوزيعُ كلُّه: أدناه وأعشارُه وأرباعُه ووسيطُه وأعلاه — لا المتوسّطُ وحده", x["dev"])
check((x["sent"], x["filled"], x["price"], x["refused"], x["unknown"], x["lost"], x["halted"], x["tries"]) == (10, 7, 1, 1, 1, 1, 1, 2) and x["strong"]["n"] == 5 and [b["date"] for b in x["by"]] == ["2026-12-23", "2026-12-28"] and [(b["sent"], b["took"], b["price"], b["refused"], b["unknown"], b["n"]) for b in x["by"]] == [(9, 6, 1, 1, 1, 5), (1, 1, 0, 0, 0, 1)]
      and x["nightly"]["n"] == 2 and x["nightly"]["won"] == 1 and x["nightly"]["actual"]["n"] == 2 and x["nightly"]["dev"]["max"] == 6.0
      and x["gaps"]["العمولة"] == 2 and x["gaps"]["السعر المنفّذ"] == 1 and x["gaps"]["النتيجة الصافية"] == 1, "٤ج وكلُّ أمرٍ معدودٌ في بابه، وليالي القوّة وحدها، وكلُّ ليلة، وما نقص من السجلّ", [x["gaps"], x["strong"]])
b = EX.brief(rs)
check(b["dev"] == {"mean": 1.67, "p50": 1.0, "p90": 4.5} and (b["refused"], b["unfilled"], b["fee"]) == (2, 1, 11.89) and [y["date"] for y in b["by"]] == ["2026-12-28", "2026-12-23"] and b["by"][0]["actual"] == -78.4 and b["live"] == 6,
      "٤و وللشاشة: المتوسّطُ والوسيطُ والمئينُ التسعون، والرفضُ وعدمُ التنفيذ والعمولات، وكلُّ ليلةٍ وحدها", b)
check(EX.brief([base | {"state": "held", "est": .8, "px": .8, "fee": 2.4}]) is None and EX.report([])["dev"] is None, "٤د ولا مقارنةَ قبل أن تُحسم ليلة")
old = {k: v for k, v in base.items() if k not in ("sent_at", "strong")} | {"state": "held", "px": .85, "fee": 2.4}
check(EX.est(old) == RP.ask(731.0, 727, 12.0, "C", 1) and EX.report([old])["gaps"].get("وقت التنفيذ") == 1, "٤هـ وأوامرُ ما قبل هذا السجلّ: سعرُها المحسوبُ من قراءتيها المحفوظتين، وما لم يُحفظ يُقال غائباً", EX.est(old))

# ٥ البوّابة
half, full = {"clean": 29, "nights": ["a"] * 4, "rows": []}, {"clean": 30, "nights": ["a"] * 5, "done": "2027-01-04T21:20:00+00:00", "rows": []}
R = READY.reasons
combos = {(e, s, w): bool(R("live", {}, full if e else half, w, s)) for e in (0, 1) for s in (0, 1) for w in (0, 1)}
orders = {(e, s, w): bool(R("orders", {"positions": [{"bk": {"state": "held"}}]}, full if e else half, w, s)) for e in (0, 1) for s in (0, 1) for w in (0, 1)}
check([k for k, bad in combos.items() if not bad] == [(1, 1, 1)] == [k for k, bad in orders.items() if not bad] and "29 من 30 في 4 من 5 ليالٍ" in R("live", {}, half)[0], "٥ لا يُربط الأساسيُّ ولا تُفتح أوامرُه إلا بالثلاثة معاً", R("live", {}, half))
check(not R("ask", {}, half, True) and R("ask", {}, half) and not R("paper", {}, {}) and not R("ask", {}, full), "٥ب وسؤالُه بلا أمرٍ بكلمة المالك كما كان، والعودةُ إلى التجريبيّ لا يمنعها امتحان")


def say(mode, d):
    BX.save({**BX.load(), "clean": 0, "nights": [], "done": None, "rows": [], **d})
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = READY.main(mode)
    return rc, buf.getvalue().strip()


a = say("review", half)
b = READY.reviewed(half), say("live", full)
c = say("review", full), say("word", full), say("live", full), say("orders", full)
z = say("live", {**full, "done": "2027-02-01T21:20:00+00:00"})
check(a[0] == 1 and "قبل اكتمال" in a[1] and not b[0] and b[1][0] == 1 and "المراجعة" in b[1][1] and [y[0] for y in c] == [0, 0, 0, 0] and z[0] == 1 and "المراجعة" in z[1],
      "٥ج المراجعةُ لا تُسجَّل قبل اكتمال الامتحان، ولا تصلح لامتحانٍ بعده", [a, b[1], [y[0] for y in c], z[0]])
hits = [str(p.relative_to(ROOT)) for d in ("backend", "scripts/ops", "docker") for p in (ROOT / d).rglob("*") if p.suffix in (".py", ".sh") and "live_review" in p.read_text(encoding="utf-8", errors="ignore")]
sh = (ROOT / "scripts/ops/ibkr_setup.sh").read_text(encoding="utf-8")
i = sh.index("ibkr_ready.py orders")
check(hits == ["scripts/ops/ibkr_ready.py"] and i < sh.index("write_env ") and re.search(r'WHAT="\$TO"; \[ "\$ASK" = ask \] && WHAT=ask', sh) and subprocess.run(["bash", "-n", str(ROOT / "scripts/ops/ibkr_setup.sh")]).returncode == 0
      and "|word|review|live|" in (ROOT / ".github/workflows/ops.yml").read_text(encoding="utf-8"), "٥د ولا يكتبها شيءٌ في التطبيق — وفحصُ الأوامر قبل أن يتغيّر شيء", hits)
ui = (ROOT / "frontend/src/components/saqr/SaqrBroker.tsx").read_text(encoding="utf-8")
check('role="sqb-cmp"' in ui and "لا ينتقل صقر إلى الحساب الأساسي إلا بموافقتك" in ui and "d.need_nights" in ui and all(w in ui for w in ("المتوسط", "الوسيط", "المئين 90", "نتيجة كل ليلة وحدها", "الليالي المستقلة", "متأخران ربع ساعة", "لحظيان")), "٥هـ وتقوله الشاشة: اكتمالُ الامتحان تليه مراجعة، ولا انتقالَ إلا بموافقته")
print("نظيف ✔" if not fail else "✘ أخفق")
sys.exit(fail)

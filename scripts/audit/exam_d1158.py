#!/usr/bin/env python3
"""حارسُ D1158 — امتحانُ التنفيذ ثلاثون عمليةً في خمس ليالٍ، بسجلٍّ كاملٍ لكلّ أمرٍ وكشفٍ يقابل النظريَّ بالفعليّ (المالك 2026-12-24).

  ١ لا يكتمل قبل ثلاثين عمليةً ولا قبل خمس ليالٍ، ولا يسقط من الدفتر أمر
  ٢ لكلّ أمرٍ: السعرُ المحسوب، والعرضُ والطلبُ لحظةَ إرساله، وحدُّه، وثمنُه، ووقتُ تنفيذه، وعمولتُه، وتسويتُه، ونتيجتُه
  ٣ المرفوضُ وما لم يُنفَّذ وما أسقطه الوسيطُ بعد قبوله: يبقى بسببه ووقته، ويُحسم نظريّاً، ويدخل التقييم — وما أوقفه المالكُ ليس منه
  ٤ الفرقُ بين النظريّ والفعليّ = السعر + العمولة + ما لم يُنفَّذ، والتوزيعُ كاملٌ لا متوسّطٌ وحده، وما لا يُعرف لا يُقدَّر
  ٥ البوّابة: ‏live وorders لا تُفتحان إلا بالامتحان والمراجعة وكلمة المالك معاً — ومراجعةُ امتحانٍ لا تصلح لغيره، ولا شيءَ في التطبيق يكتبها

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
from app.services import broker_drill_idx as BX     # noqa: E402
from app.services import broker_exam as EX          # noqa: E402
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
fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}{' — ' + str(detail) if detail != '' else ''}")


class Account:
    """حسابٌ تجريبيٌّ وهميّ: ينفّذ العقدين معاً بعد ثوانٍ من قبول الأمر، ويحفظ وقتَ التنفيذ وعمولتَه، وتمرّ أوامرُه وقراءاتُه بحدود الوسيط الحقيقيّة."""

    def __init__(self, ask=0.8, refuse=(), drop=(), first=0):
        self.ask, self.refuse, self.drop, self.first = ask, refuse, drop, first
        self.own, self.orders, self.fills, self.history, self.log, self.reads = {}, [], [], [], [], []

    async def place(self, o):
        q, err = BR.check_order(o)
        self.log.append(o)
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
                self.fills.append({"sym": "XSP", "expiry": o["expiry"], "ref": o["ref"], "qty": 1.0, "sec": "OPT", "right": "P", "strike": k, "side": side, "px": px, "fee": 1.15, "t": at})
            self.own = {k: v for k, v in self.own.items() if v}

    async def cancel(self, prefix):
        self.orders = [o for o in self.orders if not o["ref"].startswith(prefix)]
        return {"cancelled": 0}, None

    async def quotes(self, legs):
        g, err = BR.check_quotes({"legs": legs})
        self.reads.append(len(legs))
        return (None, err) if err else ([{**x, "bid": round((x["strike"] - 700) / 5 + 0.05, 2), "ask": round((x["strike"] - 700) / 5 + 0.09, 2), "ask_size": 9, "type": 3} for x in g], None)

    async def snapshot(self, wait=30.0):
        pos = [{"sec": "OPT", "sym": "XSP", "expiry": e, "right": "P", "strike": k, "qty": float(n), "avg": 30.0, "px": 0.3} for (e, k), n in self.own.items()]
        return {"paper": True, "account": "DU•••67", "positions": pos, "orders": [dict(o) for o in self.orders], "fills": [dict(f) for f in self.fills], "history": [dict(h) for h in self.history], "summary": {}}, None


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
            A.trade()
            asyncio.run(BX.tick())
        A.fills, A.orders, A.history = [], [], []
        A.own = {k: v for k, v in A.own.items() if k[0] > x.strftime("%Y%m%d")}
    return BX.load()


# ١ العدد والليالي
check((BX.NEED, BX.NIGHTS) == (30, 5), "١ ثلاثون عمليةً في خمس ليالٍ")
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
A = Account(ask=lambda k: 0.97 if k == 726 else 0.8)
CLOSE["2026-12-28"] = 7265.0
run(DAYS[:1], A, {})
A.ask = 0.8
d = run(DAYS[1:3], A)
rows = d["rows"]
got = [r for r in rows if r["state"] == "done"]                  # وعقدا 7,270 بين حدّيهما ينتظران الرقمَ النهائيّ
gap = [abs((dt.datetime.fromisoformat(r["quote_at"]) - dt.datetime.fromisoformat(r["sent_at"])).total_seconds()) for r in rows if "quote_at" in r]
need = ("est", "sent_at", "ask", "bid", "cap", "px", "filled_at", "fee", "official", "paid", "pl", "strong")
hole = [(r["k"], k) for r in got for k in need if r.get(k) is None]
six = [r for r in rows if r["date"] == "2026-12-24"]
check(len(got) == 9 and not hole and max(gap) <= 60 and len(gap) == len(rows) and len(six) == 6 and A.reads.count(6) >= 1 and max(A.reads) <= 6 and all(r["est"] == RP.ask(731.0, r["k"], 12.0, "C", 1) for r in rows)
      and all(EX._secs(r) == 67 for r in got) and all(r["ask"] == 0.84 and r["bid"] == 0.76 and r["fee"] == 2.3 for r in got), "٢ لكلّ أمرٍ منفَّذٍ حقولُه كلُّها — والعرضُ والطلبُ يخصّان دقيقةَ إرساله، ولستّة أوامر", [hole, max(gap), A.reads])
one = rows[1]
check(one["state"] == "missed" and one["miss"] == "price" and one["ask"] == 0.84 and one["official"] == 7310.0 and one["would"] == 100.0 and one["est"] and "pl" not in one and all(r["strong"] for r in rows),
      "٢ب وما لم يُنفَّذ بمثلها: سعرُه المحسوبُ والعرضُ لحظتَه وما كان سيدفعه — ولا نتيجةَ له", {k: one.get(k) for k in ("miss", "ask", "would")})
weak = run(DAYS[:1], Account(), {}, closes=[7400.0] * 260)["rows"]
check(weak and not any(r["strong"] for r in weak), "٢ج وليلةٌ ليست ليلةَ قوّةٍ تُعرف من غيرها")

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

# ٤ الكشف
base = {"date": "2026-12-23", "exp": "2026-12-24", "end": "x", "spx": 7310.0, "vol": 12.0, "k": 727, "cap": 0.95, "rule": 0.85, "sent_at": "2026-12-23T20:55:00+00:00", "strong": True}
mk = lambda est, px, fee, paid, **kw: {**base, "state": "done", "est": est, "px": px, "fee": fee, "paid": paid, "official": 7310.0, "ask": px + .03, "bid": px - .05, "filled_at": "2026-12-23T20:55:04+00:00", "pl": round(paid - 100 * px - fee, 2), **kw}   # noqa: E731
rs = [mk(.80, .82, 2.4, 100.0), mk(.80, .79, 2.29, 100.0), mk(.70, .76, 2.4, 0.0, strong=False, date="2026-12-28"), mk(.90, .90, 2.4, 100.0, fee_est=True),
      {**base, "state": "missed", "miss": "price", "est": .85, "would": 100.0, "official": 7310.0, "ask": .97, "bid": .9}, {**base, "state": "missed", "miss": "refused", "est": .6, "would": 0.0, "official": 7200.0, "log": [{}, {}]},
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
check((x["sent"], x["filled"], x["price"], x["refused"], x["unknown"], x["lost"], x["halted"], x["tries"]) == (10, 7, 1, 1, 1, 1, 1, 2) and x["strong"]["n"] == 5 and [b["date"] for b in x["by"]] == ["2026-12-23", "2026-12-28"]
      and x["gaps"]["العمولة"] == 2 and x["gaps"]["السعر المنفّذ"] == 1 and x["gaps"]["النتيجة الصافية"] == 1, "٤ج وكلُّ أمرٍ معدودٌ في بابه، وليالي القوّة وحدها، وكلُّ ليلة، وما نقص من السجلّ", [x["gaps"], x["strong"]])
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
check('role="sqb-cmp"' in ui and "لا ينتقل صقر إلى الحساب الأساسي إلا بموافقتك" in ui and "d.need_nights" in ui, "٥هـ وتقوله الشاشة: اكتمالُ الامتحان تليه مراجعة، ولا انتقالَ إلا بموافقته")
print("نظيف ✔" if not fail else "✘ أخفق")
sys.exit(fail)

#!/usr/bin/env python3
"""حارسُ D1185 — لا تشتري خطّةٌ لم تنجح في اختبارها (المالك 2026-12-26: «لماذا تسللت إلى الحساب التجريبي؟ هذه مشكلة. لا نريد أن نجرب إلا الأنماط الناجحة والرابحة»).

كانت خطّةٌ تُشغَّل «للتجربة» ونتيجتُها الضعيفةُ مكتوبةٌ في وصفها ولا شيءَ يقرؤها. ويُمتحن هنا ما يُنشر، بلا فتحٍ للبوّابة:

  ١ لكلّ خطّةٍ لها أوامرُ في الحسابين سجلٌّ في البوّابة، وما لا سجلَّ له لا يشتري
  ٢ أرقامُ السجلّ هي أرقامُ الفرضية المسجَّلة حرفاً، ولا تمرّ إلا فرضيّةٌ معتمدة
  ٣ إشارةٌ مكتملةٌ في كلّ خطّة: الموقوفةُ لا تكتب أمراً في الموضعين، والناجحةُ تكتبه — والمدخلُ واحد
  ٤ ما اشتُري من قبلُ يُتابَع حتى بيعه، وتبقى لوحتُه ما دام مفتوحاً
  ٥ والموقوفةُ بلا مركزٍ لا سطرَ لها في المقارنة ولا لوحة، في الموضعين
  ٦ ‏D1232 (المالك 2026-12-30: «تقدمنا السابق يكون بالأرشيف للاستفادة منه… الآن انطلاقة وبداية جديدة»): الخططُ السابقةُ كلُّها في الأرشيف لا تشتري في الموضعين، ولا لوحةَ لها
    بلا مركز، ونتيجتُها محفوظةٌ تُقرأ؛ والعاملُ وحدَه المضاربةُ اليومية بإذن المالك باسمها — والمعيارُ (١ إلى ٥) باقٍ لما يعود من الأرشيف

    python3 scripts/audit/gate_d1185.py
"""
import asyncio
import datetime as dt
import json
import os
import re
import sys
import tempfile
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d1185_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
from app.services import broker_big as BG           # noqa: E402
from app.services import broker_buy as BU           # noqa: E402
from app.services import broker_cvd as CV           # noqa: E402
from app.services import broker_fast as FA          # noqa: E402
from app.services import broker_flow as FL          # noqa: E402
from app.services import broker_goal as GO          # noqa: E402
from app.services import broker_hunt as HU          # noqa: E402
from app.services import broker_ibkr as BK          # noqa: E402
from app.services import broker_plans as PL         # noqa: E402
from app.services import live_quote as LQ           # noqa: E402
from app.services import plan_gate as PG            # noqa: E402
from app.services import saqr_plans as SP           # noqa: E402
from app.services import saqr_range as RG           # noqa: E402
from app.services import saqr_trader as T           # noqa: E402
from app.services import uoa as U                   # noqa: E402
from app.services.market_data import market_service as M   # noqa: E402

NY = ZoneInfo("America/New_York")
DAY = "2026-12-28"
SHIPPED, STOPPED, WORKS = PG.allowed, {"green", "red", "fast", "flow", "hunt", "firm", "firm50"}, {"big", "goal", "buy", "buy3", "rng", "dip"}
ASKED: set[str] = set()                             # ‏D1220: ما أذن به المالكُ باسمه دون المعيار — ولا يُزاد إلا بكلمةٍ مثلِها. ‏D1229: وأوقف المالكُ وحيدَه (‏firm50)
src = lambda p: (ROOT / p).read_text(encoding="utf-8")                # noqa: E731
run = asyncio.run
fail = 0


def check(ok, label, detail=""):
    global fail
    fail |= not ok
    print(f"{'PASS' if ok else 'FAIL'} {label}{' — ' + str(detail) if detail != '' else ''}")


def at(hm):
    return dt.datetime(2026, 12, 28, *map(int, hm.split(":")), 20, tzinfo=NY).astimezone(dt.timezone.utc)


# ٦ أوّلاً: البوّابةُ كما تُنشر
DATE, RUN = PG.ARCHIVED, dict(PG.OWNER_RUN)
check(DATE == "2026-12-30" and RUN == {"day": DATE} and {k for k in PG.RECORD if PG.allowed(k)} == {"day"}, "٦ الخططُ السابقةُ كلُّها في الأرشيف، ولا يشتري إلا المضاربةُ اليومية بإذن المالك باسمها", sorted(k for k in PG.RECORD if PG.allowed(k)))
aged = T.fresh(250.0)
aged.pop("_d1232")
T.save(aged)
paths = {k for k in ("trend", "fwd", "gap", "vol", "hi52", "dip", "rng", "auto", "back") if T.cfg(T.load("us")).get(k)}
check(paths == {"fwd"}, "٦ ومحفظةُ صقر للمضاربة اليومية وحدَها، وعقدُ المؤشر والارتدادُ موقوفان مع الخطط", sorted(paths))
os.remove(T._path("us"))
PG.ARCHIVED = None                                  # وما بعده المعيارُ نفسُه: ما يعود من الأرشيف يمرّ منه
RULED = [k for k in PG.RECORD if k not in RUN]

# ١
check({k for k in RULED if PG.allowed(k)} == WORKS | ASKED and set(PG.RECORD) == STOPPED | WORKS | ASKED | set(RUN) and PG.WIN == 80, "١ يشتري ما بلغ نجاحُه 80٪ في أضعف عهوده وربح في كلّها، والسبعُ الباقيةُ موقوفة", sorted(WORKS))
was, PG.OWNER_OK = PG.OWNER_OK, {}
check(set(was) == ASKED and {k for k in RULED if PG.allowed(k)} == WORKS and all(PG.RECORD[k][2] for k in ASKED), "١ وما دون المعيار يُشترى بإذن المالك باسمه وحدَه، وهو رابحٌ في كلّ عهد", was)
PG.OWNER_OK = {"green": DAY, "firm50": DAY}
check(PG.allowed("green") and not PG.allowed("firm50"), "١ والإذنُ لا يفتح ما لم يربح في كلّ عهد")
PG.OWNER_OK = was
check(not PG.allowed("new-plan") and not PG.allowed(""), "١ وخطّةٌ بلا سجلٍّ لا تشتري")
new = {k: PG.RECORD[k][0] for k in WORKS - {"big", "goal", "buy", "rng", "dip"}}
check(new and min(new.values()) >= 85, "١ وما أُضيف منذ 2026-12-29 نجاحُه 85٪ فأكثر في كلّ عهد (معيارُ المالك)", new)
keys = {"cvd": ("green", "red")}
need = {x for k in SP.OWNER for x in keys.get(k, (k,))} | {m.group(1) for p in (ROOT / "backend/app/services").glob("broker_*.py") for m in re.finditer(r'"sleeve": "(\w+)"', p.read_text(encoding="utf-8")) if m.group(1) not in ("cvd", "main")}         # ‏main دفترُ محفظة صقر نفسِها، ومساراتُه في السطر التالي
check(need <= set(PG.RECORD), "١ ولكلّ دفترٍ يشتري في الحسابين سجلُّه", sorted(need - set(PG.RECORD)) or len(need))
files = {k: src(f"backend/app/services/broker_{k}.py") for k in ("fast", "goal", "big", "buy", "flow", "cvd", "hunt", "firm")}
check("PG." not in src("backend/app/services/broker_firm50.py") and "await FM.turn(KIND" in src("backend/app/services/broker_firm50.py"), "١ وخطّةُ هدف 50٪ بدالّة عقد الشركات، فتمرّ من بوّابتها")
check(all("PG.allowed(" in x for x in files.values()) and files["big"].count("PG.allowed(") == 2, "١ والبوّابةُ في دالّة القرار نفسِها، فتشمل الموضعين")

# ٢
box = json.loads(src("docs/saqr_hypotheses.json"))
rows = {x["id"]: x for v in box.values() if isinstance(v, list) for x in v}
bad = []
for k, (lo, hi, won, h) in PG.RECORD.items():
    nums = {int(float(n)) for n in re.findall(r"\d+(?:\.\d+)?", rows[h]["evidence"] + rows["H133"]["evidence"] * (k == "rng"))}
    if not {lo, hi} <= nums or (PG.allowed(k) and rows[h]["status"] != ("lab" if k in RUN else "adopted")):
        bad.append((k, h, sorted({lo, hi} - nums), rows[h]["status"]))
check(not bad, "٢ أرقامُ السجلّ من الفرضيات المسجَّلة، والعاملةُ منها معتمدة — وما شغّله المالكُ بلا اختبارٍ «في المختبر» لا معتمد", bad or {k: r[3] for k, r in PG.RECORD.items()})

# ٣ إشارةٌ مكتملةٌ لكلّ خطّة
closes = [6000 + 5 * i for i in range(260)]


async def read(now, close=None):
    return {"px": closes[-1] + 40.0, "vol": 11.0, "closes": closes}, None


async def quotes(syms):
    return {s: {"regularMarketPrice": 11.0 if s.startswith("^VIX") else 740.0} for s in syms}


async def bars(sym, tf, *a, **k):
    return [{"date": DAY, "close": 740.0}] if tf == "1d" else []


async def prices(now):
    return 11.0, 740.0, 7400.0


async def prev(syms, day):
    return {}
RG.read, LQ.must_quotes, M.get_bars, CV.prices, HU._prev = read, quotes, bars, prices, prev
BK.configured = lambda: False
T.save(T.load("us")) if not os.path.exists(T._path("us")) else None
FL.first = lambda b, now: (now - dt.timedelta(seconds=20), 740.0, None)
SIDE = {"v": 1}
CV.first = lambda b, now, nq=None: (now - dt.timedelta(seconds=20), SIDE["v"], 740.0, "SPY", -1, None)
alert = {"symbol": "COIN", "contract": "COIN261231C00300000"}
U.load, HU.fits, HU.picks = lambda: {"alerts": [alert]}, lambda a, d: True, lambda al, p, d: al


def ask(hm):
    """ما تقرّره كلُّ خطّةٍ على المدخل نفسِه: أمرٌ أو لا."""
    now, out = at(hm), {}
    clock = T.us_clock(now)
    out["flow"] = bool(run(FL.decide(FL.load(), now, clock)))
    for k, s in (("green", 1), ("red", -1)):
        SIDE["v"] = s
        out[k] = bool((run(CV.decide(CV.load(), now, clock)) or (0, 0, {}))[2])
    out["hunt"] = bool(run(HU.wanted(HU.load(), DAY)))
    late = at("15:56")
    for k, m in (("fast", FA), ("goal", GO), ("big", BG), ("buy", BU)):
        out[k] = bool(run(m.decide(m.load(), late, T.us_clock(late)))[2])
    return out


PG.allowed = lambda key: True
free = ask("11:01")
PG.allowed = SHIPPED
got = ask("11:01")
check(all(free.values()), "٣ وبلا بوّابةٍ كانت الثماني تشتري كلُّها على هذا المدخل", free)
check({k for k, v in got.items() if v} == {"goal", "big", "buy"}, "٣ وبالبوّابة لا يشتري منها إلا المعتمدةُ وخطّةُ الأهداف وخطّةُ عقد الغد", got)
for step, hm in (("flow", "11:01"), ("cvd", "11:01"), ("seek", "11:01"), ("night", "15:56")):
    run(getattr(SP, step)(at(hm)))
wrote = {k: len(SP.load(k)["rows"]) + len(SP.load(k).get("pairs") or []) for k in SP.OWNER}
check(wrote == {"fast": 0, "cvd": 0, "flow": 0, "hunt": 0, "goal": 1, "big": 1, "buy": 1, "firm": 0}, "٣ ودفاترُ محفظة صقر بعد يومٍ كاملٍ كذلك", wrote)

closes = closes[:-12] + [closes[-12] - 9 * i for i in range(12)]       # أسبوعٌ بلا ليلة إشارة: نمطُ النهار في الخطّة المعتمدة
SIDE["v"] = 1
FL.short = lambda b, now: False
CV.wave = lambda b, now, sym=None: [(at("10:31").astimezone(NY), 1)] if sym == FL.SYM else []
SP.save("big", {**SP.load("big"), "rows": [], "pairs": [], "cash": 250.0})
run(SP.cvd(at("10:31")))
b, c = SP.load("big")["pairs"], SP.load("cvd")
check(len(b) == 1 and b[0]["state"] == "held" and not c["pairs"] and not c["rows"], "٣ وأمرُ نهار الخطّة المعتمدة يُشترى وإن أُوقف النمطُ وحدَه", len(b))

# ٤ · ٥
BK.configured, BK.live = lambda: True, lambda: False
st = T.load("us")
v = SP.view(st)
names = sorted(r["key"] for r in v["plans"]["rows"])
sl = T._sleeves(st)
check(names == ["big", "buy", "goal", "own"] and sorted(r["key"] for r in PL.view()["rows"]) == ["big", "buy", "goal"], "٥ لوحةُ المقارنة للعاملة وحدَها في الموضعين", names)
check(all(x[k] is None for x in (v, sl) for k in ("fast", "cvd", "flow_put", "hunt")) and all(x[k] for x in (v, sl) for k in ("big", "weekly", "buy")), "٥ ولا لوحةَ لخطّةٍ موقوفةٍ بلا مركز")
row = {"id": "x", "date": DAY, "contract": "SPY261228P00739000", "symbol": "SPY", "type": "put", "strike": 739.0, "expiry": DAY, "t": None, "qty": 1, "ask": 1.0, "take_x": 0, "stop_x": 0.0, "gat": "15:55", "last_min": 4,
       "opened": at("11:00").isoformat(), "bk": {"state": "open", "fill_px": .9, "fill_qty": 1, "fee_in": 1.2, "filled": at("11:01").isoformat()}}
for save, load, tail in ((SP.save, SP.load, True), (None, None, False)):
    (SP.save("flow", {**SP.load("flow"), "rows": [row]}) if tail else FL.save({**FL.load(), "rows": [row]}))
v, sl = SP.view(st), T._sleeves(st)
check(v["flow_put"]["rows"] and sl["flow_put"]["rows"] and "flow" in [r["key"] for r in v["plans"]["rows"]] and "flow" in [r["key"] for r in PL.view()["rows"]], "٤ ومركزٌ مفتوحٌ من خطّةٍ أُوقفت يبقى معروضاً حتى يُباع")


async def quote(r):
    return 1.5, 1.6
SP.quote = quote
run(SP.tick(at("15:56")))
b = SP.load("flow")["rows"][0]["bk"]
check(b["state"] == "closed" and b["exit_px"] == 1.5 and SP.view(st)["flow_put"] is None and len(SP.load("flow")["rows"]) == 1, "٤ ويُباع في وقته، ثمّ يغيب عن الشاشة وصفُّه باقٍ في دفتره", b["pl"])

# ٦ وعودةُ الأرشيف: لا شراءَ في موضعٍ ولا لوحةَ بلا مركز، والنتائجُ باقية
PG.ARCHIVED, sums = DATE, {k: (r["n"], r["pl"]) for r in SP.view(st)["plans"]["rows"] if (k := r["key"]) != "own"}
before = {k: json.dumps(SP.load(k), sort_keys=True) for k in SP.OWNER}
got = ask("11:01")
for step, hm in (("flow", "11:01"), ("cvd", "11:01"), ("seek", "11:01"), ("night", "15:56")):
    run(getattr(SP, step)(at(hm)))
check(not any(got.values()) and before == {k: json.dumps(SP.load(k), sort_keys=True) for k in SP.OWNER}, "٦ ولا تكتب خطّةٌ سابقةٌ أمراً على إشارتها المكتملة، ودفاترُها كما هي حرفاً", got)
for k in ("big", "goal", "buy"):
    b = SP.load(k)
    b["rows"], b["pairs"] = [{**r, "state": "done", "pl": 5.0, "paid": 100.0} for r in b["rows"]], [{**r, "state": "done", "pl": 5.0, "paid": 100.0} for r in b.get("pairs") or []]
    SP.save(k, b)
v = SP.view(st)
check([r["key"] for r in v["plans"]["rows"]] == ["own"] and {r["key"] for r in v["plans"]["past"]} >= {"big", "goal", "buy", "flow"} and all(r["n"] for r in v["plans"]["past"]) and all(v[k] is None for k in ("big", "weekly", "buy", "flow_put")),
      "٦ وبعد حسم مراكزها لا لوحةَ لها ولا سطر، ونتيجتُها في الأرشيف", [(r["key"], r["n"], r["pl"]) for r in v["plans"]["past"]])

sys.exit(1 if fail else 0)

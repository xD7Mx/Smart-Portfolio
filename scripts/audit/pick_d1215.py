#!/usr/bin/env python3
"""حارسُ D1215 · D1216 — العقدُ المرشّح يُكتب قبل جلسته ويُحكم عليه بإغلاقها، ومسارُ الجاهزية يُقرأ من دفاتره.

المالك 2026-12-29: «كل ما لدينا بيانات سابقة لنتائج تحققت وانتهت للاختبار فقط» · «لنضع له مسار نسبة حتى 100% الجاهزية الكاملة».

  ١ سطرٌ واحدٌ لكلّ جلسةٍ في دقائق القرار وحدَها، لا يُعدَّل بعد كتابته — ولا ترشيحَ بأثرٍ رجعيّ ولا قبل عطلةٍ طويلة
  ٢ العقدُ عقدُ الخطّة نفسُه: ما اشترته يُرشَّح كما اشترته، ويُنتظر قرارُها حتى دقيقتين قبل الإغلاق
  ٣ الحكمُ بالإغلاق الرسميّ: عند الحدّ فأعلى أصاب، ودونه لم يُصب، وما قارب حدَّه يُنتظر رقمُه النهائيّ
  ٤ ما يُعرض: حصيلةٌ ممّا حُسم وحدَه، ونجاحُ الاختبار من سجلّ البوّابة، ومع كلّ ترشيحٍ ما اشتُري به
  ٥ والسوقُ مفتوح: ما يُعرض هو ما كان ليُكتب، ومستوى ثالث يومٍ هابطٍ مع مستوى الإشارة
  ٦ لا يشتري ولا يكتب في دفترٍ غير سجلّه، وتعثّرُه لا يكسر اللوحة ولا يعطّل ما بعده في دقائق الإغلاق
  ٧ الجاهزيةُ متوسّطُ مراحلها، والمرحلةُ متوسّطُ شروطها، ومئةٌ لا تُبلغ إلا باكتمالها كلِّها
  ٨ وأرقامُها الثابتةُ أرقامُ البوّابة والفرضيات، ولا يفتح الحسابَ الأساسيَّ شيءٌ منها

    python3 scripts/audit/pick_d1215.py
"""
import asyncio
import datetime as dt
import json
import math
import os
import re
import sys
import tempfile
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d1215_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
from app.services import broker_buy as BU           # noqa: E402
from app.services import broker_drill_idx as BX     # noqa: E402
from app.services import broker_fast as FA          # noqa: E402
from app.services import plan_gate as PG            # noqa: E402
from app.services import saqr_pick as PK            # noqa: E402
from app.services import saqr_plans as SP           # noqa: E402
from app.services import saqr_range as RG           # noqa: E402
from app.services import saqr_ready as RD           # noqa: E402
from app.services import saqr_rebound as RB         # noqa: E402
from app.services import saqr_trader as T           # noqa: E402

NY, UTC = ZoneInfo("America/New_York"), dt.timezone.utc
src = lambda p: (ROOT / p).read_text(encoding="utf-8")                # noqa: E731
go = asyncio.run
FILE = os.path.join(_SB, "saqr", "picks.json")
fail = 0


def check(ok, label, detail=""):
    global fail
    fail |= not ok
    print(f"{'PASS' if ok else 'FAIL'} {label}{' — ' + str(detail) if detail != '' else ''}")


def at(day, hm, s=5):
    return dt.datetime(*map(int, day.split("-")), *map(int, hm.split(":")), s, tzinfo=NY).astimezone(UTC)


FLAT = [6000 + 5 * i for i in range(260)]                             # أعلى إغلاقٍ 7,295
CALM = FLAT[:-3] + [7290.0, 7280.0, 7288.0]                           # لا إشارةَ ولا ثالثَ هابط
DIP = FLAT[:-3] + [7290.0, 7280.0, 7270.0]                            # هابطان متتاليان، واليومُ دونهما ثالث
W = {"px": 7285.0, "closes": CALM, "vol": 11.0, "down": False, "ends": {}, "reads": 0}


async def read(now, end=None):
    W["reads"] += 1
    return (None, "تعذّر") if W["down"] else ({"closes": W["closes"], "px": W["px"], "seen": W["px"], "vol": W["vol"], "fear": -.01}, "")


async def close_of(day, end, now):
    return W["ends"].get(day)
RG.read, RG.close_of = read, close_of


def fresh(**kw):
    W.update(px=7285.0, closes=CALM, vol=11.0, down=False, ends={}, reads=0, **kw)
    for f in (FILE, SP._path("buy") if hasattr(SP, "_path") else os.path.join(_SB, "saqr", "plan_buy.json"), os.path.join(_SB, "saqr", "plan_buy.json")):
        if os.path.exists(f):
            os.remove(f)


def minutes(day, a, b, decided=True, each=None):
    """دقيقةً دقيقة كما يفعل المجدول — وقرارُ الخطّة مكتوبٌ من أوّلها أو لم يُكتب."""
    t, out = at(day, a), {}
    if decided:
        SP.save("buy", {**SP.load("buy"), "day": day})
    while t <= at(day, b):
        if each:
            each(t)
        go(PK.tick(t))
        out[t.astimezone(NY).strftime("%H:%M")] = json.dumps(PK.load()["rows"])
        t += dt.timedelta(minutes=1)
    return out


# ١
D0, D1, D2 = "2026-12-28", "2026-12-29", "2026-12-30"
fresh()
W["px"] = 7255.0
seen = minutes(D0, "15:40", "16:12", each=lambda t: W.update(px=W["px"] + 1))
rows = PK.load()["rows"]
first = next((k for k, v in seen.items() if v != "[]"), None)
r = rows[0]
s = .9 * 11 / 100 / math.sqrt(252)
check(first == "15:55" and len(rows) == 1 and len({v for v in seen.values()}) == 2 and r["date"] == D0 and r["exp"] == D1 and r["ok"] is None and r["close"] is None, "١ سطرٌ واحدٌ في أوّل دقيقة القرار، ولا يتغيّر بعدها وإن تحرّك السعر", (first, len(rows), r["k"]))
check(r["k"] == math.floor(r["px"] / 10 * math.exp(-s) + 1e-9) and r["kind"] is None and r["at"] == at(D0, "15:55").isoformat() and dt.datetime.fromisoformat(r["end"]) == at(D1, "16:00", 0), "١ حدُّه على حركةٍ كاملةٍ تحت السعر ساعتَها، ومعه وقتُ كتابته وإغلاقُ جلسته", {k: r[k] for k in ("k", "px", "at", "end")})
got = {}
fresh()
got["قبل الوقت"] = len(json.loads(minutes(D0, "15:30", "15:54")["15:54"]))
fresh()
got["بعد الإغلاق"] = len(json.loads(minutes(D0, "15:59", "16:30")["16:30"]))
fresh(); W["down"] = True
got["تعذّرت القراءةُ حتى فات الوقت"] = len(json.loads(minutes(D0, "15:50", "16:05", each=lambda t: W.update(down=t < at(D0, "15:59")))["16:05"]))
for name, day, a, b in (("عشيّة عطلةٍ طويلة", "2026-12-31", "15:50", "16:05"), ("ليلة عيدهم، إغلاقٌ مبكر", "2026-12-24", "12:50", "13:05"), ("يومُ عطلة", "2027-01-01", "15:50", "16:00")):
    fresh()
    minutes(day, a, b)
    got[name] = len(PK.load()["rows"])
check(not any(got.values()), "١ ولا ترشيحَ قبل وقته ولا بأثرٍ رجعيّ ولا قبل عطلةٍ طويلة", got)
fresh(); W["down"] = True
seen = minutes(D0, "15:50", "16:02", each=lambda t: W.update(down=t < at(D0, "15:57")))
check(json.loads(seen["15:56"]) == [] and len(json.loads(seen["15:57"])) == 1, "١ وما تعذّرت قراءتُه يُعاد في الدقيقة التالية ما بقي وقتُه")

# ٢
fresh()
seen = minutes(D0, "15:50", "16:02", decided=False)
check(json.loads(seen["15:57"]) == [] and len(json.loads(seen["15:58"])) == 1, "٢ خطّةٌ لم تقرّر بعد يُنتظر قرارُها حتى دقيقتين قبل الإغلاق")
bought = {}
for name, closes, px in (("strong", FLAT, 7310.0), ("dip", DIP, 7260.0)):
    fresh()
    W.update(closes=closes, px=px)
    d, clock = SP.load("buy"), T.us_clock(at(D0, "15:56"))
    d["day"] = D0
    row = go(BU.decide(d, at(D0, "15:56"), clock))[2]
    SP.save("buy", {**d, "rows": [{**row, "state": "held", "px": row["est"], "fee": 2.29}]})
    W["px"] = px + 40                                                  # تحرّك المؤشّرُ بعد الشراء: الترشيحُ عقدُ الخطّة لا عقدُ الساعة
    minutes(D0, "15:56", "15:58", decided=False)
    p = PK.load()["rows"]
    bought[name] = (len(p) == 1 and (p[0]["k"], p[0]["kind"], p[0]["px"]) == (row["k"], name, row["spx"]) and row["kind"] == name, p and p[0]["k"], row["qty"])
check(all(v[0] for v in bought.values()) and W["reads"] == 1, "٢ وما اشترته الخطّةُ هو الترشيحُ نفسُه بحدّه ونوع ليلته، بلا قراءةٍ ثانية", bought)

# ٣
out = {}
for name, px in (("فوق", 7300.0), ("عند الحدّ", None), ("دونه بقليل", -.2), ("دونه", 7100.0)):
    fresh()
    minutes(D0, "15:55", "15:56")
    k = PK.load()["rows"][0]["k"] * 10
    W["ends"][D1] = k if px is None else k + px if px < 0 else px
    seen = minutes(D1, "16:00", "17:10", decided=False)
    done = next((m for m, v in seen.items() if json.loads(v)[0]["ok"] is not None), None)
    x = PK.load()["rows"][0]
    out[name] = (done, x["ok"], x["close"] == round(W["ends"][D1], 2))
check(out["فوق"] == ("16:20", True, True) and out["دونه"] == ("16:20", False, True), "٣ يُحكم عليه بعد عشرين دقيقةً من إغلاق جلسته بالرقم الرسميّ", out)
check(out["عند الحدّ"] == ("16:50", True, True) and out["دونه بقليل"] == ("16:50", False, True), "٣ وما قارب حدَّه يُنتظر رقمُه النهائيّ، وعند الحدّ نفسِه أصاب")
fresh()
minutes(D0, "15:55", "15:56")
go(PK.tick(at(D1, "18:00")))
late = PK.load()["rows"][0]["ok"]
W["ends"][D1] = 7300.0
go(PK.tick(at(D2, "09:00")))
check(late is None and PK.load()["rows"][0]["ok"] is True, "٣ وإغلاقٌ لم يصل يومَه يُحكم به متى وصل، ولا يُخمَّن")

# ٤
fresh()
for day, nxt, px, end in ((D0, D1, 7285.0, 7300.0), (D1, D2, 7300.0, 7100.0), ("2027-01-04", "2027-01-05", 7320.0, 7330.0)):
    W["px"] = px
    minutes(day, "15:55", "15:56")
    W["ends"][nxt] = end
    go(PK.tick(at(nxt, "16:55")))
W["px"] = 7331.0
minutes("2027-01-05", "15:55", "15:56")
SP.save("buy", {**SP.load("buy"), "rows": [{"date": "2027-01-05", "exp": "2027-01-06", "k": 724, "w": 0, "qty": 2, "state": "held", "px": .88, "kind": "strong"}]})
v = PK.view()
check((v["n"], v["ok"], v["need"], len(v["rows"])) == (3, 2, PK.NEED, 4) and [x["ok"] for x in v["rows"]] == [None, True, False, True] and v["rows"][0]["buy"]["px"] == .88 and v["rows"][1]["buy"] is None and v["rows"][0]["k"] % 10 == 0, "٤ الحصيلةُ ممّا حُسم وحدَه، والأحدثُ أوّلاً ومعه ما اشتُري به", (v["n"], v["ok"], [x["ok"] for x in v["rows"]]))
check(v["test"] == {"strong": list(PG.RECORD["buy"][:2]), "dip": list(PG.RECORD["buy3"][:2])}, "٤ ونجاحُ الاختبار من سجلّ البوّابة نفسِه", v["test"])
d = PK.load()
PK.save({"rows": [{**d["rows"][0], "date": f"x{i}"} for i in range(PK.KEEP + 30)]})
check(len(PK.load()["rows"]) == PK.KEEP and PK.load()["rows"][-1]["date"] == f"x{PK.KEEP + 29}", "٤ والسجلُّ لا يكبر بلا حدّ، ويبقى أحدثُه")

# ٥
bad = []
for closes, px in ((CALM, 7285.0), (FLAT, 7310.0), (DIP, 7260.0), (DIP, 7275.0)):
    fresh()
    W.update(closes=closes, px=px)
    now = at(D0, "15:55")
    x, _ = go(read(now))
    a = PK.soon(x, now)
    minutes(D0, "15:55", "15:55")
    b = PK.load()["rows"][0]
    if (a["k"], a["kind"]) != (b["k"], b["kind"]):
        bad.append((px, a, b))
x = {"closes": CALM, "seen": 7285.0, "vol": 11.0}
check(not bad and PK.soon({**x, "vol": None}, now) is None and PK.soon({**x, "seen": None}, now) is None and PK.soon(x, at("2026-12-31", "12:00")) is None, "٥ ما يُعرض والسوقُ مفتوحٌ هو ما كان ليُكتب الآن، ولا شيءَ بلا قراءةٍ أو قبل عطلةٍ طويلة", bad)
rg, st = src("backend/app/services/saqr_range.py"), {"rng_meta": {}}
W.update(closes=DIP, px=7265.0)
look = rg[rg.index("async def look("):rg.index("def levels_due(")]
check("PK.soon(d, now)" in look and 'BU.fall(d["closes"])' in look and '"fall": low and round(low, 2)' in rg[rg.index("async def levels("):], "٥ ومستوى ثالث يومٍ هابطٍ يصل الشاشةَ مع مستوى الإشارة")

# ٦
code = re.sub(r'""".*?"""|#[^\n]*', "", src("backend/app/services/saqr_pick.py"), flags=re.S)
check(not re.search(r"place|_send|order|T\.save|SP\.save|BK\.|BM\.|telegram|notify", code) and code.count("save_json") == 2, "٦ لا يشتري ولا يكتب في دفترٍ غير سجلّه")
sch = src("backend/app/scheduler/scheduler.py")
one = sch[sch.index("async def _pick("):sch.index("async def _hunt(")]
job = sch[sch.index("async def job_saqr_auction"):sch.index("async def job_saqr_levels")]
check(job.index('_saqr_plans("night")') < job.index("await _pick()") < job.index('_saqr_lab("auction")') and one.count("try:") == 1 and "PK.tick()" in one and "except Exception" in one, "٦ بعد قرار الخطط في دقائق الإغلاق، في محاولةٍ مستقلّة")
keep = PK.view
us, sa = T._path_view({"market": "us"}), T._path_view({"market": "sa"})
PK.view = lambda: 1 / 0
broken = T._path_view({"market": "us"})
PK.view = keep
check(set(us) == {"pick", "ready"} and sa == {} and broken == {} and "**_path_view(st)" in src("backend/app/services/saqr_trader.py"), "٦ للأمريكيّ وحدَه، وتعثّرُ قراءته يُسقط لوحتَه لا الشاشة")

# ٧
fresh()


def ledger(clean, nights, held):
    BX.save({**BX.load(), "clean": clean, "nights": nights, "rows": [{"state": "held"}] * held + [{"state": "missed"}]})


def picks(n, ok):
    PK.save({"rows": [{"date": f"2027-01-{i + 1:02d}", "exp": "2027-02-01", "k": 700, "est": .9, "kind": None, "px": 7100.0, "at": "", "end": "", "close": 1.0, "ok": i < ok} for i in range(n)]})


ledger(7, [1, 2], 6)
v = RD.view()
by = {s["k"]: s for s in v["steps"]}
items = {i["k"]: i for s in v["steps"] for i in s["items"]}
check([s["k"] for s in v["steps"]] == ["way", "deal", "exit"] and [s["pct"] for s in v["steps"]] == [58, 48, 41] and v["pct"] == 49, "٧ ليلةَ 2026-12-29: الاتّجاهُ 58 والعقدُ 48 والخروجُ 41، والكلُّ 49٪", [s["pct"] for s in v["steps"]] + [v["pct"]])
check((items["fill"]["n"], items["paid"]["n"], items["nights"]["n"]) == (13, 7, 2) and items["fill"]["of"] == items["paid"]["of"] == BX.NEED and items["nights"]["of"] == BX.NIGHTS, "٧ وما يتغيّر كلَّ ليلةٍ من دفتر الامتحان نفسِه")
live = {}
for n, ok in ((0, 0), (5, 5), (5, 3), (10, 9), (10, 8), (14, 12)):
    picks(n, ok)
    live[n, ok] = next(i for i in RD.view()["steps"][0]["items"] if i["k"] == "live")["pct"]
check(live == {(0, 0): 0, (5, 5): 50, (5, 3): 35, (10, 9): 100, (10, 8): 94, (14, 12): 100}, "٧ والترشيحاتُ بعددها ونجاحها معاً: ما أصاب دون 85٪ ينقص بقدره", live)
ledger(30, [1, 2, 3, 4, 5], 0)
picks(12, 11)
most = RD.view()["pct"]
old = RD.ACCEPTS, RD.REVIEWS, RD.MATCHED, RD.OFTEN
RD.ACCEPTS, RD.REVIEWS, RD.MATCHED, RD.OFTEN = True, (2, 2), True, (52, 60)
full = RD.view()["pct"]
one_less = {}
for k, v_ in (("ACCEPTS", False), ("REVIEWS", (1, 2)), ("MATCHED", False), ("OFTEN", old[3])):
    keep = getattr(RD, k)
    setattr(RD, k, v_)
    one_less[k] = RD.view()["pct"]
    setattr(RD, k, keep)
RD.ACCEPTS, RD.REVIEWS, RD.MATCHED, RD.OFTEN = old
check(full == 100 and most < 100 and max(one_less.values()) < 100, "٧ ومئةٌ لا تُبلغ إلا باكتمالها كلِّها: قبولُ الأساسيّ والمراجعةُ والمطابقةُ والانتظامُ معها", (most, one_less, full))

# ٨
h = {x["id"]: x for x in json.loads(src("docs/saqr_hypotheses.json"))["hypotheses"]}
test = items["test"]
check((test["lo"], test["hi"]) == (min(PG.RECORD[k][0] for k in RD.KINDS), max(PG.RECORD[k][1] for k in RD.KINDS)) and test["lo"] >= RD.SURE == 85 and all(PG.allowed(k) for k in RD.KINDS), "٨ نجاحُ الاختبار أضعفُه وأقواه من البوّابة، وأضعفُه لا يقلّ عن معيار المالك", (test["lo"], test["hi"]))
check(all(f"{x}٪" in h["H277"]["evidence"] for x in RD.OFTEN) and (items["often"]["lo"], items["often"]["pct"]) == (RD.OFTEN[0], round(100 * min(1, RD.OFTEN[0] / RD.HALF))) and h["H276"]["status"] == "rejected" and "‏H276" in src("backend/app/services/saqr_ready.py"), "٨ وانتظامُ الشراء من ‏H277، واتّجاهُ الشركات رُفض في ‏H276 فليس من البنود")
check("dip" not in RD.KINDS and T.DIP_MAIN == 400 and h["H278"]["status"] == "rejected" and "‏H278" in src("backend/app/services/saqr_ready.py"), "٨ والارتدادُ لا يُحسب للأساسيّ من 250$: لا يعمل فيه دون 400$")
use = [p.name for p in (ROOT / "backend/app").rglob("*.py") if "saqr_ready" in p.read_text(encoding="utf-8") and p.name not in ("saqr_ready.py", "saqr_pick.py")]
check(use == ["saqr_trader.py"], "٨ تُعرض ولا يقرؤها غيرُ الشاشة: لا تفتح أمراً ولا حساباً", use)
sys.exit(1 if fail else 0)

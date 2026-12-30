#!/usr/bin/env python3
"""حارسُ D1171 و‏D1172 و‏D1180 — خطّةُ الأهداف، وحدُّ أمر عقدَي المؤشّر (المالك 2026-12-25: «أبغى أربح حسب بنك أهداف التطبيق»، ثمّ «أفكاراً أكثر جرأةً … ولنجعل النموّ الأسبوعيّ 10٪»).

حسابُ الوسيط الوهميّ هو حسابُ حارس الخطّة السريعة نفسُه (‏fast_d1154) بحدود البوّابة الحقيقيّة:

  ١ الهدفُ هدفُ الأسبوع في التطبيق، وبعد خسارةٍ لا يُطلب ما نقص
  ٢ يُشترى أبعدُ حدٍّ يكفي ربحُه للهدف بـ85٪ من الرصيد على الأكثر — كما قيس حرفاً — وكلُّ أمرٍ تقبله البوّابة ويكفيه النقد
  ٣ متى بُلغ الهدفُ وقف الشراءُ حتى الأسبوع القادم، ويبدأ الأسبوعُ الجديدُ من رصيده، ويُحفظ ما قبله بنتيجته
  ٤ الخاسرُ بخسارته، ومالُ الدفتر يساوي ما يقوله الحساب، ونفادُه يبدأ دورةً من 250$
  ٥ لا أمرَ بلا إشارة ولا قبل عطلةٍ طويلة ولا وقد أوقفه المالك ولا في الأساسيّ، وما لم يُنفَّذ لا يُنقص المال
  ٦ دفترُها لها وحدَها: لا تفسد عدَّ غيرها ولا تمسّ محفظةَ صقر، وزرُّ الإيقاف يشملها
  ٧ نسخةُ محفظة صقر بالقرار نفسِه، وسطرٌ في لوحة المقارنة في الموضعين
  ٨ حدُّ الأمر يبلغ سعرَ السوق: يُرفع ولا يُخفَض، ولا يتجاوز ما في اليد، ولا يتغيّر العقدُ ولا العدد، ولا يمسّ الأساسيّ

    python3 scripts/audit/goal_d1171.py
"""
import asyncio
import datetime as dt
import importlib.util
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
_SB = tempfile.mkdtemp(prefix="sp_d1171_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
from app.core.config import settings                # noqa: E402
from app.services import broker_big as BG           # noqa: E402
from app.services import broker_drill_idx as BX     # noqa: E402
from app.services import broker_fast as FA          # noqa: E402
from app.services import broker_goal as GO          # noqa: E402
from app.services import broker_ibkr as BK          # noqa: E402
from app.services import broker_mirror as BM        # noqa: E402
from app.services import broker_plans as PL         # noqa: E402
from app.services import saqr_plans as SP           # noqa: E402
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
src = lambda p: (ROOT / p).read_text(encoding="utf-8")                # noqa: E731
_f = src("scripts/audit/fast_d1154.py")
exec(_f[_f.index("def at(day, hm):"):_f.index("def run(A,")])         # الحسابُ الوهميّ وتقويمُه من حارس الخطّة السريعة — لا نسخةَ ثانية تفترق
fail = 0


def check(ok, label, detail=""):
    global fail
    fail |= not ok
    print(f"{'PASS' if ok else 'FAIL'} {label}{' — ' + str(detail) if detail != '' else ''}")


STRONG = [5000 + i * .5 for i in range(320)]                          # إشارةُ الشراء قائمةٌ ولو هبط السوقُ أياماً متتابعة


def run(A, start, path, st=None, vols=None, strong=True, before=None, copy=False):          # noqa: F811
    """كلُّ ليلةٍ حول الإغلاق: قراءةٌ ثابتةٌ ثمّ الإغلاقُ الرسميّ. ‏path إغلاقُ كلّ جلسة. ‏copy: نسخةُ محفظة صقر معها."""
    for f in ("broker_goal.json", "plan_goal.json", "plan_fast.json"):
        if os.path.exists(p := os.path.join(_SB, "saqr", f)):
            os.remove(p)
    BX.save({**BX.load(), "done": "x"})
    st = ledger() if st is None else st                               # noqa: F821
    T.load = lambda market="us": st
    BK.place, BK.cancel, BK.snapshot = A.place, A.cancel, A.snapshot
    day, days = start, {}
    for i, px in enumerate(path):
        A.px, A.vol, days[day], A.orders = px, (vols or [11.0] * len(path))[i], px, []
        st["rng_meta"] = {"date": day, "done": True}                  # قرارُ محفظة صقر قبلها دائماً

        async def read(now, end=None, px=px):
            return {"closes": STRONG if strong else [9000.0] * 320, "px": px, "seen": px, "vol": A.vol, "fear": None}, ""

        async def close_of(d, end, now):
            return days.get(d)
        RG.read, RG.close_of = read, close_of
        clock = T.us_clock(at(day, "12:00"))                          # noqa: F821
        gone = False
        for m in (*range(-5, 9), 20, 40, 58):
            now = clock[1] + dt.timedelta(minutes=m)
            A.now, T._now = now, lambda now=now: now
            if before:
                before(day, now.astimezone(NY).strftime("%H:%M"))
            if not gone and m >= 5:
                A.expire(day, px)
                gone = True
            asyncio.run(GO.tick())
            if copy:
                asyncio.run(SP.night(now))
        day = after(day)                                              # noqa: F821
    return GO.load()


KEEP = RG.read, RG.close_of
Account = globals()["Account"]
D0 = "2026-12-28"

# ١
check(GO.GOAL * 100 == T.WEEK_STEP == 10 and round(T.week_goal(0)[1], 6) == 10 and GO.START == 250 and GO.SHARE == .85, "١ الهدفُ ‎+10٪ في الأسبوع كما تعرضه الشاشة، والبدايةُ 250$ والحصّةُ 85٪")
check(abs(GO.need(250, 250) - 25) < 1e-9 and abs(GO.need(262, 250) - 13) < 1e-9 and abs(GO.need(190, 250) - 19) < 1e-9 and GO.need(276, 250) < 0,
      "١ يُطلب ما بقي من الهدف، وبعد خسارة 60$ يُطلب 19$ من الليلة لا 85$")

def room(w):                                                            # ‏D1186: أكثرُ ما يدخل صفقةً من هذا الرصيد — حسابٌ مستقلٌّ بالدولار لا بالحصّة
    pts = [(0, 300), (500, 300), (1000, 400), (2500, 750), (5000, 1000), (1e9, 1000)]
    return min([.85 * w] + [a + (b - a) * (w - x) / (y - x) for (x, a), (y, b) in zip(pts, pts[1:]) if x <= w <= y])


# ٢ الاختيارُ مقابل حسابٍ مستقلٍّ يُعدّد كلَّ ما يمكن
bad, n = [], 0
for vol in (7.0, 11.0, 16.0, 24.0, 40.0):
    s = RG.VOL_K * vol / 100 / math.sqrt(252)
    for px in (6805.0, 7400.0, 7913.7):
        for worth in (60, 95, 130, 180, 250, 320, 480, 700, 990, 3000):
            for gap in (3, 9, .1 * worth, 40, 90):
                for cash in (worth, worth * .4):
                    n += 1
                    g, opts = GO.pick(gap, worth, cash, px, vol), []
                    for z in (.5, .75, 1.0, 1.25):
                        k = math.floor(px / 10 * math.exp(-z * s) + 1e-9)
                        for w in (1, 2, 3):
                            c = RP.ask(px / 10, k, vol, "C", w)
                            top = min(w - .01, round(c + .05 * w, 2))
                            for q in range(1, 7):
                                one = 100 * (c + .02 * w) + 2.4
                                win = q * (100 * w - one)
                                if win > 0 and q * one <= room(worth) + 1e-6 and q * (100 * top + 2.4) <= cash + 1e-6 and q * 100 * top <= 1500:
                                    opts.append((win >= gap - 1e-6, z, win, q * one, (k, w, q)))
                    good = [o for o in opts if o[0]]
                    if good:
                        far = max(o[1] for o in good)
                        ks = {o[4][0] for o in good if o[1] == far}
                        want = {o[4] for o in good if o[1] == far and abs(o[3] - min(x[3] for x in good if x[1] == far)) < 1e-6}
                    elif opts:
                        want = {o[4] for o in opts if abs(o[2] - max(x[2] for x in opts)) < 1e-6}
                    else:
                        k = math.floor(px / 10 * math.exp(-.5 * s) + 1e-9)
                        c = RP.ask(px / 10, k, vol, "C", 1)
                        want = {(k, 1, 1)} if 100 * min(.99, round(c + .05, 2)) + 2.4 <= cash and 100 * (1 - c - .02) > 2.4 else {None}
                    got = g and (g["k"], g["w"], g["qty"])
                    if got not in want:
                        bad.append((vol, px, worth, gap, cash, got, want))
                    if g:
                        q, err = BR.check_order(SS.order({"exp": "2026-12-29"}, {**g, "ref": "saqr:goal:2026-12-28:in"}))
                        if err or g["qty"] * (100 * g["cap"] + SS.FEE) > cash + 1e-6 or not g["est"] <= g["cap"] < g["w"]:
                            bad.append(("رُدّ", g, err))
check(not bad, f"٢ {n} حالةً: الأبعدُ حدّاً ممّا يكفي بـ85٪ من الرصيد، ثمّ الأقلُّ كلفةً، وإلا فالأكبرُ ربحاً — وتقبله البوّابةُ ويكفيه النقد", bad[:2])
rs = src("scripts/research/saqr_paths/aim10.py")
check("ZS = (-1.25, -1.0, -.75, -.5, -.25)" in rs and "min(need, rule[\"aim\"] * worth)" in rs and "got.append(((ok, -z if ok else q * win, -q * one), (z, w, q, cap)))" in rs and "cap, one = min(w - .01, round(e + SS.REACH * w, 2)), 100 * (e + .02 * w) + SS.FEE" in rs
      and '{"aim": .1, "f": .85, "z": -.5}' in rs and GO.DOWN == (1.25, 1.0, .75, .5) and BG.OVER == .02, "٢ والقاعدةُ هي المقيسةُ في ملفّها: الأبعادُ والحصّةُ وما يُطلب وترتيبُ الاختيار")

# ٣ ثمانيةُ أسابيع صاعدة من الاثنين 28 ديسمبر
A = Account()
path = [7400 * 1.0012 ** i for i in range(38)]
d = run(A, D0, path, copy=True)
mon, days_ = lambda x: BG._monday(x), [after(D0, i) for i in range(len(path))]          # noqa: E731,F821
seen, idle, hits = {}, [], 0
for w in sorted({mon(x) for x in days_}):
    got = [r for r in d["rows"] if mon(r["date"]) == w]
    rec = next((x for x in d["weeks"] if x["w"] == w), None)
    seen[w] = (rec and rec["pct"], len(got))
    if rec and rec["pct"] >= 10 and got:
        hits += 1
        # ليلةَ بلوغه وبعدها إلى آخر الأسبوع لا أمر — إلا ما اشتُري قبل أن يُعرف
        idle += [x for x in days_ if mon(x) == w and x >= got[-1]["exp"]]
check(hits >= 2 and idle and not any(r["date"] in idle for r in d["rows"]), "٣ أسابيعُ بلغت ‎+10٪ فلا شراءَ في بقيّة جلساتها", (hits, len(idle), list(seen.values())))
check(len({x["w"] for x in d["weeks"]}) == len(d["weeks"]) >= 5 and d["week"] == mon(days_[-1]) and len({mon(r["date"]) for r in d["rows"]}) >= 6, "٣ ويعود مع الأسبوع التالي من رصيده، ويُحفظ كلُّ أسبوعٍ مرّةً بنتيجته", (d["week"], d["base"], d["weeks"][:3]))
A2 = Account()
why = {}
stop = run(A2, D0, path[:3], before=lambda day, hm: why.__setitem__((day, hm), (GO.load()["why"], GO.board(GO.load()))))
told = why[after(D0, 2), "15:58"]                                     # noqa: F821
check(told[0].startswith("تحقق هدف الأسبوع") and told[1]["week"]["hit"] and told[1]["week"]["left"] == 0 and told[1]["week"]["aim"] == 275 and told[1]["share"] == .85 and told[1]["odds"] == [70, 84], "٣ والشاشةُ تقول إنّه تحقّق", (told[0], told[1]["week"]))
bk = GO.board({**GO.load(), "week": "2026-12-14", "weeks": [{"w": "2026-12-07", "pct": 10.4}, {"w": "2026-12-14", "pct": -71.0}], "rows": [{**stop["rows"][0], "date": "2026-12-15"}]})["weeks"]
check([(x["hit"], x["bought"]) for x in bk] == [(False, True), (True, False)] or [(x["w"], x["hit"], x["bought"]) for x in bk] == [("2026-12-14", False, True), ("2026-12-07", True, False)], "٣ وكلُّ أسبوعٍ سابقٍ يقول: تحقّق، أو لم يتحقّق، أو بلا شراء", bk)

# ٤
held = sum(100 * r["w"] * r["qty"] for r in d["rows"] if r["state"] == "held")
check(abs(d["cash"] - 250 - (A.cash - held)) < .02 and all(o["ref"] == f"saqr:goal:{o['ref'].split(':')[2]}:in" and err is None for o, err in A.log) and len({o["ref"] for o, _ in A.log}) == len(A.log), "٤ مالُ الدفتر يساوي ما يقوله الحساب، وكلُّ أمرٍ بعلامته مرّةً واحدة",
      (round(d["cash"], 2), len(A.log)))
A = Account()
dn = run(A, D0, [7400 * .985 ** i for i in range(12)])
first = [r for r in dn["rows"] if r["n"] == 1]
costs = [FA._cost(r) for r in first]
check(dn["past"] and dn["past"][0]["how"] == "out" and dn["past"][0]["value"] < BG.LOW and all(r["pl"] < 0 for r in first) and all(b <= a + 1e-6 for a, b in zip(costs, costs[1:])) and dn["n"] >= 2, "٤ خسائرُ متتابعة: لا يكبر أمرٌ بعد خسارة، ونفادُ المال يبدأ دورةً من 250$",
      ([round(c) for c in costs], dn["past"][:1]))
row = PL.goal(dn)
check(row["key"] == "goal" and row["pl"] < 0 and row["pl"] == round(sum(r["pl"] for r in dn["rows"] if r.get("pl") is not None), 2), "٤ وخسارةُ الدورة المنتهية باقيةٌ في سطر اللوحة", row)

# ٥
off = {}
for name, kw, st in (("بلا إشارة", {"strong": False}, None), ("أوقف الأوامر", {}, ledger(broker=False)), ("فكّ الربط", {}, {**ledger(), "bk_meta": {"held": "x"}})):          # noqa: F821
    A = Account()
    run(A, D0, [7400], st=st, **kw)
    off[name] = len(A.log)
A, live = Account(), BK.live
BK.live = lambda: True
run(A, D0, [7400])
off["الأساسي"] = len(A.log) + (GO.view() is not None)
BK.live = live
A = Account()
d = run(A, "2026-12-24", [7400])
check(not any(off.values()) and not A.log and "عطلة" in d["why"], "٥ لا أمرَ بلا إشارةٍ ولا وقد أوقفه المالك أو فكّ الربط ولا في الأساسيّ ولا قبل عطلةٍ طويلة", off)
A = Account(extra=.60)
d = run(A, D0, [7400, 7400])
check(all(r["state"] == "missed" for r in d["rows"]) and len(d["rows"]) == 2 and d["cash"] == 250 and not A.orders, "٥ وما طلب السوقُ فيه فوق الحدّ يُلغى ولا يُنقص المال", d["why"])

# ٦
A = Account(extra=.60)
run(A, D0, [7400], before=lambda day, hm: hm == "15:57" and (asyncio.run(BM.halt(T.load())), None)[1])
r = GO.load()["rows"][0]
check(r["state"] == "missed" and r.get("halted") and not A.orders, "٦ زرُّ الإيقاف يُلغي أمرَها المعلَّق", GO.load()["why"])
GO.save({**GO.load(), "rows": [{"n": 1, "exp": D0, "state": "held", "k": 736, "w": 2, "qty": 2, "ref": "saqr:goal:x:in"}]})
FA.save({**FA.load(), "rows": [{"n": 1, "date": D0, "exp": D0, "state": "held", "k": 734, "w": 1, "qty": 1, "px": .7, "fee": 2.4, "ref": "saqr:fast:x:in"}]})
st = ledger()                                                         # noqa: F821
T.load = lambda market="us": st
check((736, 2, 2) in SS.others("fast", D0) and (736, 2, 2) in SS.others("main", D0) and (736, 2, 2) in SS.others("test", D0) and SS.others("goal", D0) == [(734, 1, 1)], "٦ ولكلّ دفترٍ ما لغيره وحده", SS.others("goal", D0))
check(not set(re.findall(r"T\.save|BM\.fault|telegram|notify", src("backend/app/services/broker_goal.py"))), "٦ ولا تكتب في محفظة صقر")

# ٧
A = Account()
d = run(A, D0, path[:9], copy=True)
c = SP.load("goal")
pair = lambda b: [(r["date"], r["k"], r["w"], r["qty"], r["state"]) for r in b["rows"]]                        # noqa: E731
check(pair(c) and pair(c)[0] == pair(d)[0] and os.path.exists(os.path.join(_SB, "saqr", "plan_goal.json")) and SP.load("fast")["rows"], "٧ نسخةُ محفظة صقر بالقرار نفسِه في دفترها، والسريعةُ معها", (pair(c)[0], len(pair(c)), len(pair(d))))
v = SP.view({**st, "market": "us"})
check(v["weekly"]["value"] == GO.total(c) and any(r["key"] == "goal" for r in v["plans"]["rows"]) and any(r["key"] == "goal" for r in PL.view()["rows"]) and GO.view()["rows"], "٧ وسطرُها في اللوحتين", v["weekly"]["week"])
RG.read, RG.close_of = KEEP
sch, ui, ts = src("backend/app/scheduler/scheduler.py"), src("frontend/src/components/saqr/SaqrPlans.tsx"), src("frontend/src/components/saqr/saqr.ts")
job = sch[sch.index("async def job_saqr_auction"):sch.index("async def job_saqr_levels")]
one = sch[sch.index("async def _goal_plan"):sch.index("async def job_saqr_auction")]
check(job.index("FA.tick()") < job.index("await _goal_plan()") < job.index('_saqr_plans("night")') and "GO.tick()" in one and one.count("try:") == 1 and '"weekly": PG.seen(GO.view(), GO.KEY)' in src("backend/app/services/saqr_trader.py"), "٧ بعد غيرها في محاولةٍ مستقلّة، وتصل الشاشة")
check('goal: { name: "عقدا المؤشر بهدف أسبوعي"' in ui and "d.weekly && <Goal" in ui and ts.count("weekly?: GoalView") == 2 and "<Nights rows={d.rows}" in ui, "٧ ولها لوحةٌ في الموضعين")

# ٨ حدُّ الأمر
bad = []
for vol in (7.0, 11.0, 18.0, 30.0):
    for eq in (100.0, 250.0, 600.0, 2000.0):
        for best in (False, True):
            old = SS.choose(eq, eq, 7400.0, vol, best)
            new = SS.lift(old, 7400.0, vol, eq)
            for a, b in zip(old, new):
                m = min(b["w"] - .01, round(RP.ask(740.0, b["k"], vol, "C", b["w"]) + .05 * b["w"], 2))
                if {k: x for k, x in a.items() if k != "cap"} != {k: x for k, x in b.items() if k != "cap"} or b["cap"] < a["cap"] or b["cap"] > max(m, a["cap"]) + 1e-9 or b["qty"] * (100 * b["cap"] + SS.FEE) > max(eq, b["qty"] * (100 * a["cap"] + SS.FEE)) + 1e-6 \
                        or BR.check_order(SS.order({"exp": "2026-12-29"}, {**b, "ref": "saqr:main:rg-x-a:in"}))[1]:
                    bad.append((vol, eq, a, b))
up = SS.lift(SS.choose(250.0, 250.0, 7400.0, 11.0), 7400.0, 11.0, 250.0)[0]
check(not bad and up["cap"] >= RP.ask(740.0, up["k"], 11.0, "C", up["w"]) + .04, "٨ يُرفع الحدُّ إلى سعر السوق والعقدُ والعددُ كما هما، ولا يتجاوز ما في اليد", bad[:1] or up)
tight = SS.lift([{"k": 736, "w": 1, "qty": 1, "cap": .80}], 7400.0, 11.0, 85.0)[0]["cap"]
check(.80 <= tight <= .85, "٨ ومتى ضاق النقدُ وقف الحدُّ عنده", tight)
rg = src("backend/app/services/saqr_range.py")
check('_pair().careful(pick, px, d["vol"], cash) if real(st) else _pair().lift(pick, px, d["vol"], cash)' in rg, "٨ والأساسيُّ على حدّه القديم حتى تأتي كلمةُ المالك")
hy = json.loads(src("docs/saqr_hypotheses.json"))
rows = next(v for v in hy.values() if isinstance(v, list))
check(any(h["id"] == "H221" and "D1180" in str(h) and h["status"] == "adopted" and h["path"].endswith("aim10.py") for h in rows) and any(h["id"] == "H200" and "D1171" in str(h) for h in rows) and any(h["id"] == "H201" and "D1172" in str(h) for h in rows), "٨ وفرضيّاتُها في السجلّ")
print("\nالنتيجة:", "نظيف ✔" if not fail else "فيها عيب ✘")
sys.exit(fail)

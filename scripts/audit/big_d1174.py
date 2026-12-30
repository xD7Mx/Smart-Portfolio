#!/usr/bin/env python3
"""حارسُ D1174 · D1176 — القاعدةُ الأكبر، الخطّةُ المعتمدة (المالك 2026-12-25: «شغّل القاعدة الأكبر على الحساب التجريبي»، ثمّ «طبّق الخطة التي وصلت إليها أعلى نسبة»).

حسابُ الوسيط الوهميّ هو حسابُ حارس الخطّة السريعة نفسُه (‏fast_d1154) بحدود البوّابة الحقيقيّة:

  ١ العقدُ والعددُ هما المقيسان: حدُّ ‎−0.75 و85٪ من الرصيد، وتقبلهما البوّابةُ ويكفيهما النقد
  ٢ مالُ الليلة محجوزٌ إلى إغلاق الغد: ليلتا إشارةٍ متتابعتان تشتري الثانيةُ بما بقي، ومالُ الدفتر يساوي ما يقوله الحساب
  ٣ بعد الخسارة يصغر الأمرُ ولا يكبر، ونفادُ الرصيد يبدأ دورةً من 250$، والخسارةُ باقيةٌ في نموّ أسبوعها وفي سطر المقارنة
  ٤ لا أمرَ بلا إشارة ولا قبل عطلةٍ طويلة ولا وقد أوقفه المالك ولا في الأساسيّ، وما لم يُنفَّذ لا يُنقص المال
  ٥ مع سائر الدفاتر في حسابٍ واحد وعقودُها متقاصّة: لكلّ دفترٍ ماله، ومجموعُها ما في الحساب، وزرُّ الإيقاف يشملها
  ٦ على الحساب التجريبيّ وفي محفظة صقر بالقرار نفسِه ولكلٍّ دفترُه من 250$: لا تمسّ نقدَ صقر ولا صفقاتِه، ولوحتُها بخطواتها فوق المقارنة
  ٧ والرقمُ المسجَّل هو المصحَّح لا الأوّل

    python3 scripts/audit/big_d1174.py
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
_SB = tempfile.mkdtemp(prefix="sp_d1174_")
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
exec(_f[_f.index("def at(day, hm):"):_f.index("def run(A,")])         # الحسابُ الوهميّ وتقويمُه من حارس الخطّة السريعة
fail = 0
STRONG = [5000 + i * .5 for i in range(320)]                          # إشارةُ الشراء قائمةٌ ولو هبط السوقُ أياماً متتابعة
D0 = "2026-12-28"


def check(ok, label, detail=""):
    global fail
    fail |= not ok
    print(f"{'PASS' if ok else 'FAIL'} {label}{' — ' + str(detail) if detail != '' else ''}")


def run(A, start, path, st=None, vols=None, strong=True, before=None, books=(BG,)):          # noqa: F811
    """كلُّ ليلةٍ حول الإغلاق بترتيب المجدول، ثمّ الإغلاقُ الرسميّ. ‏path إغلاقُ كلّ جلسة."""
    for f in ("broker_big.json", "broker_goal.json", "broker_fast.json", "broker_drill_idx.json"):
        if os.path.exists(p := os.path.join(_SB, "saqr", f)):
            os.remove(p)
    if BX not in books:
        BX.save({**BX.load(), "done": "x"})
    st = ledger() if st is None else st                               # noqa: F821
    T.load = lambda market="us": st
    BK.place, BK.cancel, BK.snapshot = A.place, A.cancel, A.snapshot
    day, days = start, {}
    for i, px in enumerate(path):
        A.px, A.vol, days[day], A.orders = px, (vols or [11.0] * len(path))[i], px, []
        st["rng_meta"] = {"date": day, "done": True}

        async def read(now, end=None, px=px):
            return {"closes": STRONG if strong else [9000.0] * 320, "px": px, "seen": px, "vol": A.vol, "fear": None}, ""

        async def close_of(d, end, now):
            return days.get(d)
        RG.read, RG.close_of = read, close_of
        clock = T.us_clock(at(day, "12:00"))                          # noqa: F821
        gone = False
        for m in (*range(-6, 9), 20, 40, 58):
            now = clock[1] + dt.timedelta(minutes=m)
            A.now, T._now = now, lambda now=now: now
            if before:
                before(day, now.astimezone(NY).strftime("%H:%M"))
            if not gone and m >= 5:
                A.expire(day, px)
                gone = True
            for b in books:
                asyncio.run(b.tick())
        day = after(day)                                              # noqa: F821
    return BG.load()


KEEP = RG.read, RG.close_of
Account = globals()["Account"]
locked = lambda d: sum(100 * r["w"] * r["qty"] for r in d["rows"] if r["state"] == "held")                # noqa: E731

def room(w):                                                            # ‏D1186: أكثرُ ما يدخل صفقةً من هذا الرصيد — حسابٌ مستقلٌّ بالدولار لا بالحصّة
    pts = [(0, 300), (500, 300), (1000, 400), (2500, 750), (5000, 1000), (1e9, 1000)]
    return min([.85 * w] + [a + (b - a) * (w - x) / (y - x) for (x, a), (y, b) in zip(pts, pts[1:]) if x <= w <= y])


# ١ الاختيارُ مقابل حسابٍ مستقلّ
bad, n = [], 0
for vol in (7.0, 11.0, 16.0, 24.0, 40.0):
    s = RG.VOL_K * vol / 100 / math.sqrt(252)
    for px in (6805.0, 7400.0, 7913.7):
        for worth in (60, 95, 130, 180, 250, 320, 480, 700, 990, 2600, 4100, 7000, 12000):
            for cash in (worth, worth * .6, worth * .25):
                n += 1
                g, k, want = BG.pick(worth, cash, px, vol), math.floor(px / 10 * math.exp(-.75 * s) + 1e-9), None
                for w in (3, 2, 1):
                    c = RP.ask(px / 10, k, vol, "C", w)
                    top = min(w - .01, round(c + .05 * w, 2))
                    fits = [q for q in range(1, 7) if q * (100 * (c + .02 * w) + 2.4) <= room(worth) + 1e-6 and q * (100 * top + 2.4) <= cash + 1e-6 and q * 100 * top <= 1500]
                    if 100 * (w - c) > 2.4 and (fits or (w == 1 and 100 * top + 2.4 <= cash)):
                        want = (k, w, max(fits, default=1))
                        break
                if (g and (g["k"], g["w"], g["qty"])) != want:
                    bad.append((vol, px, worth, cash, g, want))
                if g:
                    q, err = BR.check_order(SS.order({"exp": "2026-12-29"}, {**g, "ref": "saqr:big:2026-12-28:in"}))
                    if err or not g["est"] <= g["cap"] < g["w"]:
                        bad.append(("رُدّ", g, err))
g = BG.pick(250, 250, 7400.0, 11.0)
check(not bad and (g["w"], g["qty"]) == (2, 1) and .6 <= (100 * g["est"] + 2.4) / 250 <= .85, f"١ {n} حالةً: أعرضُ عقدين بـ85٪ من الرصيد وبمبلغ السلّم متى كبر، وتقبلهما البوّابةُ ويكفيهما النقد — ومن 250$ أمرٌ بعرض نقطتين", bad[:2] or g)
rs = src("scripts/research/saqr_paths/big_rule.py")
check((BG.START, BG.SHARE, BG.DOWN) == (250, .85, .75) and '("القاعدةُ الأكبر: ‎−0.75 و85٪", -.75, .85)' in rs and "q = min(int(f * worth / one + 1e-9), int(free / ((100 * cap if server else ck) + SS.FEE) + 1e-9), 6)" in rs
      and "cap = min(w - .01, round(e + SS.REACH * w, 2))" in rs and f"100 * (e + {BG.OVER:.2f} * w)".replace("0.02", ".02") in rs, "١ والقاعدةُ هي المقيسةُ في ملفّها بحجمها وحدّ أمرها")

# ٢ عشرُ ليالٍ صاعدةٍ متتابعة
A = Account()
d = run(A, D0, [7400 * 1.0012 ** i for i in range(24)])
rows = [r for r in d["rows"] if r["state"] in ("done", "held")]
two = [(a, b) for a, b in zip(rows, rows[1:]) if a["exp"] == b["date"]]
dates = [after(D0, i) for i in range(24)]                             # noqa: F821
seq, spent = 250.0, []
for x in dates:
    seq += sum(r["paid"] for r in rows if r["exp"] < x and r.get("paid") is not None and r["exp"] == dates[max(0, dates.index(x) - 1)])
    for r in (r for r in rows if r["date"] == x):
        spent.append(FA._cost(r) <= seq + 1e-6)
        seq -= FA._cost(r)
check(rows[0]["exp"] == dates[1] and FA._cost(rows[0]) > 150 and rows[1]["date"] == dates[2] and all(spent) and "2026-12-29" not in [r["date"] for r in rows], "٢ وليلةٌ بعد ليلة إشارةٍ لا تشتري إلا بما بقي في اليد — ومن 250$ لا يكفي الباقي فتُترك", [(r["date"][5:], round(FA._cost(r))) for r in rows[:4]])
check(abs(d["cash"] - 250 - (A.cash - locked(d))) < .02 and d["cash"] > 250 and all(err is None for _, err in A.log) and len({o["ref"] for o, _ in A.log}) == len(A.log), "٢ ومالُ الدفتر يساوي ما يقوله الحساب، وكلُّ أمرٍ بعلامته مرّةً واحدة", (d["cash"], len(A.log), len(two)))
why = {}
A = Account()
run(A, D0, [7400, 7410], before=lambda day, hm: why.__setitem__((day, hm), BG.load()["why"]))
check(why[after(D0), "15:59"] == "لا شراء الليلة: الرصيد في صفقة تُحسم بعد الإغلاق.", "٢ ويقول السببَ على الشاشة", why[after(D0), "15:59"])                # noqa: F821

# ٣ خسائرُ متتابعة
A = Account()
dn = run(A, D0, [7400 * .985 ** i for i in range(12)])
first = [r for r in dn["rows"] if r["n"] == 1 and r["state"] == "done"]
costs = [FA._cost(r) for r in first]
check(dn["past"] and dn["past"][0]["how"] == "out" and dn["past"][0]["value"] < BG.LOW and all(r["pl"] < 0 for r in first) and all(b < a for a, b in zip(costs, costs[1:])) and dn["n"] >= 2, "٣ لا يكبر أمرٌ بعد خسارة، ونفادُ الرصيد يبدأ دورةً من 250$", ([round(c) for c in costs], dn["past"][:1]))
cost = [(g["qty"] * (100 * g["est"] + 2.4) if (g := BG.pick(w, w, 7400.0, 11.0)) else 0) for w in range(80, 12000, 7)]
check(all(a <= b for a, b in zip(cost, cost[1:])), "٣ وكلّما نقص الرصيدُ نقص الأمرُ أو بقي، من 12,000$ إلى 80$", [round(c) for c in cost[::120]])
check(all(abs(BG.share(w) * w - room(w)) < 1e-6 for w in range(1, 30000, 3)) and [round(BG.share(w), 2) for w in (250, 500, 1000, 2500, 5000, 10000, 20000)] == [.85, .6, .4, .3, .2, .1, .05]
      and BG.board({**BG.load(), "cash": 5000.0, "rows": [], "pairs": []})["share"] == .2 and [round(y, 2) for _, y in BG.board(BG.load())["ladder"]] == [.6, .4, .3, .2, .1], "٣ وتقلّ الحصّةُ كلّما كبر الرصيد، والشاشةُ تقول حصّةَ الرصيد الآن (‏D1186)")
ld = src("scripts/research/saqr_paths/share_ladder.py")
check(str(list(BG.AMOUNT)) in ld, "٣ والسلّمُ هو المقيسُ في ملفّه", BG.AMOUNT)
row = PL.big(dn)
check(row["key"] == "big" and row["pl"] == round(sum(r["pl"] for r in dn["rows"] if r.get("pl") is not None), 2) < 0, "٣ وخسارةُ الدورة المنتهية باقيةٌ في سطر المقارنة", row)
grew = 1.0
for w in dn["weeks"]:
    grew *= 1 + w["pct"] / 100
now_w = BG._monday(RG._today(T._now()))
grew *= 1 + (BG.board(dn)["week"] / 100 if now_w not in [w["w"] for w in dn["weeks"]] else 0)
real = (dn["cash"] + sum(FA._cost(r) for r in FA._of(dn, "held"))) / 250
for p in dn["past"]:
    real *= p["value"] / 250
check(len({w["w"] for w in dn["weeks"]}) == len(dn["weeks"]) and dn["weeks"][0]["w"] == "2026-12-28" and dn["weeks"][0]["pct"] < -50 and abs(grew - real) < .02, "٣ ونموُّ كلّ أسبوعٍ بما خسرته دورةٌ انتهت فيه: حاصلُ الأسابيع هو حاصلُ الدورات", (dn["weeks"], round(grew, 3), round(real, 3)))

# ٤
off = {}
for name, kw, st in (("بلا إشارة", {"strong": False}, None), ("أوقف الأوامر", {}, ledger(broker=False)), ("فكّ الربط", {}, {**ledger(), "bk_meta": {"held": "x"}})):          # noqa: F821
    A = Account()
    run(A, D0, [7400], st=st, **kw)
    off[name] = len(A.log)
A, live = Account(), BK.live
BK.live = lambda: True
run(A, D0, [7400])
off["الأساسي"] = len(A.log) + (BG.view() is not None) + len(SS.others("main", D0))
BK.live = live
A = Account()
d = run(A, "2026-12-24", [7400])
check(not any(off.values()) and not A.log and "عطلة" in d["why"], "٤ لا أمرَ بلا إشارةٍ ولا وقد أوقفه المالك أو فكّ الربط ولا في الأساسيّ ولا قبل عطلةٍ طويلة", off)
A = Account(extra=.60)
d = run(A, D0, [7400, 7400])
check(all(r["state"] == "missed" for r in d["rows"]) and len(d["rows"]) == 2 and d["cash"] == 250 and not A.orders, "٤ وما طلب السوقُ فيه فوق الحدّ يُلغى ولا يُنقص المال", d["why"])

# ٥ الدفاترُ الأربعةُ في حسابٍ واحد
A = Account()
run(A, D0, [7400 * x for x in (1, 1.002, 1.001, .992, .996, 1.003, .985, .99, .999, 1.004)], books=(BX, FA, GO, BG))
bx, L = BX.load(), {b.KEY: b.load() for b in (FA, GO, BG)}
flow = lambda d: sum((r["paid"] if r["state"] == "done" else 0) - FA._cost(r) for r in d["rows"] if r["state"] in ("done", "held"))                # noqa: E731
mine = {k: round(flow(d), 2) for k, d in L.items()}
drill = sum((r.get("paid") or 0) - 100 * r["px"] - (r.get("fee") or 0) for r in bx["rows"] if r["state"] in ("done", "held"))
lock = sum(locked(d) for d in L.values()) + sum(100 for r in bx["rows"] if r["state"] == "held")
check(L["big"]["rows"] and L["goal"]["rows"] and L["fast"]["rows"] and bx["rows"] and abs(sum(mine.values()) + drill + lock - A.cash) < .05, "٥ عقودُ الامتحان والخطط الثلاث متقاصّةٌ في حسابٍ واحد، ومجموعُ دفاترها ما في الحساب",
      (mine, round(drill, 2), round(A.cash - lock, 2)))
A = Account(extra=.60)
run(A, D0, [7400], before=lambda day, hm: hm == "15:57" and (asyncio.run(BM.halt(T.load())), None)[1])
r = BG.load()["rows"][0]
check(r["state"] == "missed" and r.get("halted") and not A.orders, "٥ وزرُّ الإيقاف يُلغي أمرَها المعلَّق", BG.load()["why"])
BG.save({**BG.load(), "rows": [{"n": 1, "exp": D0, "state": "held", "k": 735, "w": 2, "qty": 1, "px": 1.7, "fee": 2.4, "date": D0, "ref": "saqr:big:x:in"}]})
FA.save({**FA.load(), "rows": []})
GO.save({**GO.load(), "rows": []})
st = ledger()                                                         # noqa: F821
T.load = lambda market="us": st
snap = {"orders": [{"ref": "saqr:big:x:in"}]}
check(all((735, 2, 1) in SS.others(x, D0) for x in ("fast", "goal", "main", "test")) and not SS.others("big", D0) and SS.clash(snap, D0, 733, 1, "saqr:goal:x:in") and not SS.clash(snap, D0, 735, 2, "saqr:goal:x:in"), "٥ ويعرف كلُّ دفترٍ ما لها، ولا يتقابل أمران على العقد نفسه")

# ٦
code = re.sub(r'""".*?"""', "", src("backend/app/services/broker_big.py"), flags=re.S)
check(SP.OWNER["big"] is BG and not re.findall(r"T\.save|BM\.(?!ref\(|enabled\()|saqr_plans|telegram|notify", code), "٦ والقرارُ واحدٌ للموضعين، ولا يكتب في محفظة صقر ولا يُشعِر")
own0 = {"us": {**ledger(), "market": "us", "on": True}}                  # noqa: F821
T.load, T.has_own, CONF, BK.configured = lambda market="us": own0["us"], lambda: False, BK.configured, lambda: False
if os.path.exists(SP._path("big")):
    os.remove(SP._path("big"))
SP.save("fast", {**SP.load("fast"), "day": "9"})
W, seen_cash = [7400 * 1.004 ** i for i in range(3)], []
days = {D0: W[0], after(D0): W[1], after(D0, 2): W[2]}                   # noqa: F821
for i, px in enumerate(W):
    day = after(D0, i) if i else D0                                      # noqa: F821

    async def read(now, end=None, px=px):
        return {"closes": STRONG, "px": px, "seen": px, "vol": 11.0, "fear": None}, ""

    async def close_of(d, end, now):
        return days.get(d)
    RG.read, RG.close_of = read, close_of
    clock = T.us_clock(at(day, "12:00"))                                 # noqa: F821
    for m in (-4, -2, -1, 58):
        now = clock[1] + dt.timedelta(minutes=m)
        T._now = lambda now=now: now
        asyncio.run(SP.night(now))
    seen_cash.append(SP.load("big")["cash"])
pb = SP.load("big")
a, b = pb["rows"][0], BG.pick(250, 250, W[0], 11.0)
got = round(250 + sum((r.get("paid") or 0) - FA._cost(r) for r in pb["rows"]), 2)
check((a["k"], a["w"], a["qty"], a["px"]) == (b["k"], b["w"], b["qty"], b["est"]) and a["state"] == "done" and a["pl"] > 0 and abs(pb["cash"] - got) < .01 and len({r["date"] for r in pb["rows"]}) == len(pb["rows"]), "٦ وفي محفظة صقر تشتري ما يشتريه الوسيطُ بسعره المحسوب من 250$، ويُحسم بالإغلاق الرسميّ", (a["k"], a["w"], a["qty"], a["pl"], seen_cash))
BK.configured = CONF
BG.save({**BG.load(), "rows": []})
check(BG.view() and any(r["key"] == "big" for r in PL.view()["rows"]) and (BG.view()["start"], BG.view()["share"], BG.view()["rate"]) == (250, .85, [2.8, 6.7]), "٦ وتظهر بلوحتها وسطرها في المقارنة، ومعها حصّتُها ونموُّها المقيس")
RG.read, RG.close_of = KEEP
sch, ui, ts = src("backend/app/scheduler/scheduler.py"), src("frontend/src/components/saqr/SaqrPlans.tsx"), src("frontend/src/components/saqr/saqr.ts")
job = sch[sch.index("async def job_saqr_auction"):sch.index("async def job_saqr_levels")]
one = sch[sch.index("async def _big_plan"):sch.index("async def _goal_plan")]
check(job.index("await _goal_plan()") < job.index("await _big_plan()") < job.index('_saqr_plans("night")') and "BG.tick()" in one and one.count("try:") == 1 and '"big": PG.seen(BG.view(), BG.KEY)' in src("backend/app/services/saqr_trader.py"), "٦ بعد غيرها في محاولةٍ مستقلّة، وتصل الشاشة")
check('big: { name: "عقدا المؤشر"' in ui and "d.big && bare && <Big" in ui and "big?: BigView" in ts and ui.count("عقدا المؤشر <Tag />") == 2, "٦ واسمُها واحدٌ في الموضعين")
# ‏D1225 (المالك 2026-12-29: «لا أريد كثرة المسميات»): الخطّةُ تُسمّى بما تشتريه، ولا يبقى اسمٌ خاصٌّ في ما يُقرأ على الشاشة ولا في سجلّ الأوامر
shown = "".join(re.sub(r"/\*.*?\*/", "", x.read_text(encoding="utf-8"), flags=re.S) for x in sorted((ROOT / "frontend/src/components/saqr").glob("*.tsx"))) + src("backend/app/services/broker_mirror.py")
old = [w for w in ("القاعدة الأكبر", "خطة الأهداف", "خطة عقد الغد", "عقد الشركات") if w in shown]
check(not old and all(w in shown for w in ("عقدا المؤشر", "عقد المؤشر المفرد", "عقدا المؤشر بهدف أسبوعي", "عقد شركة بهدف")), "٦ب ‏D1225 كلُّ خطّةٍ باسم ما تشتريه", old)
home, brk = src("frontend/src/components/saqr/SaqrHome.tsx"), src("frontend/src/components/saqr/SaqrBroker.tsx")
check("<Lead " not in home and "<Plans " not in home and 0 < brk.index("<Lead ") < brk.index("<Plans ") < brk.index("<PlanBooks ") and "rngLevels(m)" in ui, "٦ ولوحتُها بخطواتها فوق المقارنة في حساب الوسيط، وليست في «المحفظة» (‏D1232)، ومستوى إشارتها مستوى صقر نفسُه")

# ٧
hy = json.loads(src("docs/saqr_hypotheses.json"))
h = next(x for v in hy.values() if isinstance(v, list) for x in v if x["id"] == "H199")
ar = src("docs/SAQR_ARCHIVE.md")
check("D1174" in str(h["ref"]) and h["status"] == "adopted" and h["path"].endswith("big_rule.py") and "محجوز" in h["evidence"] and "big_rule.py" in ar and "‎+3.7٪ منذ نوفمبر 2022" in src("backend/app/services/broker_big.py") and "85٪" in h["evidence"], "٧ والسجلُّ بالرقم المصحَّح وسببِ التصحيح")
check("rng.choice(S[:-bl]" in src("scripts/research/saqr_paths/big_boot.py") and "big_boot.py" in h["evidence"] and "big_boot.py" in ar and "‎+3.7٪" in ar, "٧ب ‏D1177 والنموُّ المعروضُ مقيسٌ على ترتيبات الليالي كلِّها لا على ترتيبٍ واحد")
print("\nالنتيجة:", "نظيف ✔" if not fail else "فيها عيب ✘")
sys.exit(fail)

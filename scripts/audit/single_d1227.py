#!/usr/bin/env python3
"""حارسُ D1227 — امتحانُ العقد المفرد: ما يقبله الحسابُ الأساسيُّ يُشترى كلَّ ليلةٍ على التجريبيّ بطريق خطّته.

رفض الأساسيُّ كلَّ أمرٍ فيه بيعُ عقد، وامتحانُ الثلاثين أوامرُه عقدان معاً — فبقي ما سيشتريه الأساسيُّ بلا امتحان. وهنا بحسابٍ وهميٍّ وحدود البوّابة الحقيقيّة:

  ١ عقودُ الليلة: أوّلُها عقدُ الخطّة نفسُه بثمنه وحدِّ أمره، وما حوله بحسابها، واحدٌ من كلّ درجة — وكلُّ أمرٍ شراءٌ تقبله البوّابةُ ولا بيعَ فيه
  ٢ تُنفَّذ وتُحسم: مئةٌ عند الحدّ فأعلى ولا شيءَ دونه، بعمولة الحساب الأساسيّ، وما أخذه التجريبيُّ محفوظٌ معها
  ٣ وما لم يُنفَّذ أو رُدّ يبقى في المقابلة بما كان سيدفعه، والفرقُ بين النظريّ والفعليّ يجتمع إلى ثلاثته تماماً
  ٤ ولا يمسّ امتحانَ الثلاثين ولا دفترَ خطّة، ولا أمرَ بعد الثلاثين في خمس ليالٍ ولا قبل عطلةٍ طويلة ولا وقد أوقفه المالك ولا في الأساسيّ
  ٥ وانقطعت البوّابةُ ليلتَها: يُعرف ما نُفّذ من المركز، وعقدُ الخطّة عند الدرجة نفسِها لا يُحسب له
  ٦ ويُقرأ طلبُ العقد وعرضُه دقيقةَ الإرسال متى وصل خبرُهما المتأخّر — فيُعرف أكان له بائع
  ٧ وخطوتُه في المجدول بعد أوامر الخطط كلِّها وفي محاولةٍ مستقلّة

    python3 scripts/audit/single_d1227.py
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
_SB = tempfile.mkdtemp(prefix="sp_d1227_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
from app.core.config import settings                # noqa: E402
from app.services import broker_buy as BU           # noqa: E402
from app.services import broker_drill_idx as BX     # noqa: E402
from app.services import broker_exam as EX          # noqa: E402
from app.services import broker_ibkr as BK          # noqa: E402
from app.services import broker_single as SI        # noqa: E402
from app.services import saqr_range as RG           # noqa: E402
from app.services import saqr_rebound as RB         # noqa: E402,F401
from app.services import saqr_replay as RP          # noqa: E402
from app.services import saqr_spread as SS          # noqa: E402
from app.services import saqr_trader as T           # noqa: E402

spec = importlib.util.spec_from_file_location("sp_bridge", ROOT / "docker/ibgw/bridge.py")
BR = importlib.util.module_from_spec(spec)
spec.loader.exec_module(BR)
NY, UTC = ZoneInfo("America/New_York"), dt.timezone.utc
settings.IBKR_BRIDGE_TOKEN = "t0k"
src = lambda p: (ROOT / p).read_text(encoding="utf-8")                # noqa: E731
_f, _b = src("scripts/audit/fast_d1154.py"), src("scripts/audit/buy_d1205.py")
exec(_f[_f.index("def at(day, hm):"):_f.index("def run(A,")])         # الحسابُ الوهميُّ وتقويمُه من حارس الخطّة السريعة
Base, at, after, ledger = (globals()[k] for k in ("Account", "at", "after", "ledger"))
exec(_b[_b.index("class Account(Base):"):_b.index("STRONG, KEEP")])   # ومعه العقدُ اليوميُّ من حارس خطّته
Account = globals()["Account"]
fail = 0


def check(ok, label, detail=""):
    global fail
    fail |= not ok
    print(f"{'PASS' if ok else 'FAIL'} {label}{' — ' + str(detail)[:700] if detail != '' else ''}")


ASKED: list = []


class Desk(Account):
    """ويردّ ما في ‏no من الدرجات، ولا بائعَ لما في ‏dry."""
    no, dry = (), ()

    async def place(self, o):
        if o["strike"] in self.no:
            self.log.append((dict(o), "رُدّ"))
            return None, "رفضه الوسيط"
        if o["strike"] in self.dry and not any(x["ref"] == o["ref"] for x in self.orders):
            self.log.append((dict(o), None))
            self.orders.append(dict(o))
            return {"ref": o["ref"]}, None
        return await super().place(o)

    async def quotes(self, legs):
        if (e := BR.check_quotes({"legs": legs})[1]):                      # ‏D1231: يردّها الجسرُ فوق أربعة — وكانت تُطلب ستّةً فبقيت كلُّها بلا قراءة
            return None, e
        ASKED.append((self.now, legs))
        return [{"bid": .8, "ask": None if x["strike"] in self.dry else .88, "bid_size": 5, "ask_size": 0 if x["strike"] in self.dry else 7, "type": 3} for x in legs], None


def run(A, start, path, st=None, before=None, clean=True, strong=False):          # noqa: F811
    if clean and os.path.exists(p := SI._path()):
        os.remove(p)
    st = ledger() if st is None else st
    T.load = lambda market="us": st
    BK.place, BK.cancel, BK.snapshot, BK.quotes = A.place, A.cancel, A.snapshot, A.quotes
    day, days = start, {}
    for px in path:
        A.px, days[day], A.orders = px, px, []

        async def read(now, end=None, px=px):
            return {"closes": [(5000 if strong else 9000) + i * .5 for i in range(320)], "px": px, "seen": px, "vol": A.vol, "fear": -.01}, ""

        async def close_of(d, end, now):
            return days.get(d)
        RG.read, RG.close_of = read, close_of
        clock, gone = T.us_clock(at(day, "12:00")), False
        for m in (*range(-32, 16), 21, 40, 58):
            now = clock[1] + dt.timedelta(minutes=m)
            A.now, T._now = now, lambda now=now: now
            if before:
                before(day, now.astimezone(NY).strftime("%H:%M"))
            if not gone and m >= 5:
                A.expire(day, px)
                gone = True
            asyncio.run(SI.tick())
        day = after(day)
    return SI.load()


# ١
bad, sizes = [], []
for vol in (7.0, 9.0, 11.0, 16.0, 24.0, 40.0):
    for px in (6805.0, 7392.5, 7913.7):
        A = Desk()
        A.vol = vol
        d = run(A, "2027-01-04", [px])
        rows, plan = d["rows"], BU.pick(3000, 3000, px, vol)
        sizes.append(len(rows))
        if not rows or (rows[0]["k"], rows[0]["est"], rows[0]["cap"]) != (plan["k"], plan["est"], plan["cap"]) or len({r["k"] for r in rows}) != len(rows) or any(r["qty"] != 1 or r["w"] != 0 or not SI.LOW <= r["est"] <= SI.HIGH for r in rows):
            bad.append(("العقود", vol, px, [(r["k"], r["est"], r["cap"]) for r in rows]))
        bad += [("الثمن", vol, px, r["k"]) for r in rows if (r["est"], r["cap"]) != BU.price(px, vol, r["k"]) or not r["est"] <= r["cap"] <= BU.TOP]
        for o, err in A.log:
            q, e = BR.check_order(o)
            if err or e or o["sec"] != "BIN" or o["side"] != "BUY" or o["right"] != "C" or "low" in o or not re.fullmatch(r"saqr:one:2027-01-04-[a-j]:in", o["ref"]):
                bad.append(("الأمر", o, err or e))
check(not bad and min(sizes) >= 3 and max(sizes) == SI.NIGHT, "١ أوّلُها عقدُ الخطّة بثمنه وحدّه، وكلُّ أمرٍ شراءٌ واحدٌ تقبله البوّابة", bad[:3] or f"{len(sizes)} ليلة، من {min(sizes)} إلى {max(sizes)} عقود")
code = re.sub(r'""".*?"""|#[^\n]*', "", src("backend/app/services/broker_single.py"), flags=re.S)
check("async def _buy(" in code and not re.findall(r"\"side\"|\"low\"|SPR|T\.save|telegram|notify|BX\.|broker_drill", code), "١ ولا بيعَ في ملفّه ولا كتابةَ في دفتر غيره")

# ٢
A = Desk()
path = [7400 * 1.001 ** i for i in range(11)]
path[2] = path[1] * .97                                               # ليلةٌ تنزل دون الحدود كلِّها
d = run(A, "2027-01-04", path)
done = [r for r in d["rows"] if r["state"] == "done"]
check(len(done) >= SI.NEED and all(r["paid"] == (100 if round(r["official"] / 10, 2) >= r["k"] else 0) and r["pl"] == round(r["paid"] - 100 * r["px"] - RG.MAIN_FEE, 2) and r["paper_fee"] == .15 and r["fee"] == RG.MAIN_FEE for r in done)
      and any(r["paid"] == 0 for r in done) and d["cash"] == round(sum(r["pl"] for r in done), 2), "٢ مئةٌ عند الحدّ فأعلى ولا شيءَ دونه، بعمولة الأساسيّ، وعمولةُ التجريبيّ معها", [(r["k"], r["px"], r["paid"], r["pl"]) for r in done[:3]])
n = len({r["date"] for r in d["rows"]})
check(bool(d["done"]) and SI.NIGHTS <= n < len(path) - 1 and SI.NEED <= len(done) < SI.NEED + 2 * SI.NIGHT and len(done) == len(d["rows"]), "٢ ويقف وحدَه بعد الثلاثين المحسومة", (len(done), n))

# ٣
A = Desk()
k = BU.strike(7400.0, A.vol)
A.dry, A.no = (float(k - 1),), (float(k + 1),)
d = run(A, "2027-01-04", [7400.0, 7410.0])
one = {r["k"]: r for r in d["rows"] if r["date"] == "2027-01-04"}
x = EX.report([r for r in d["rows"] if r["date"] == "2027-01-04"])
lost, off = one[k - 1], one[k + 1]
check(lost["state"] == off["state"] == "missed" and lost["miss"] == "price" and off["miss"] == "refused" and len(off["log"]) >= 3 and lost["would"] == off["would"] == 100.0, "٣ ما لا بائعَ له «لم يُنفَّذ» وما رُدّ «مرفوض»، ولكلٍّ ما كان سيدفعه", (lost["miss"], off["miss"], len(off["log"])))
check(x["sent"] == len(one) and x["refused"] == x["price"] == 1 and x["all"]["n"] == len(one) and abs(x["all"]["actual"] - x["all"]["theory"] - sum(x["gap"].values())) < .02 and x["gap"]["fee"] == 0,
      "٣ والمرفوضُ وما لم يُنفَّذ في المقابلة، والفرقُ مجموعُ أسبابه", (x["all"], x["gap"]))

# ٤
BX.save({**BX.load(), "clean": 7, "nights": ["2026-12-24"]})
BU.save({**BU.load(), "cash": 250.0})
was = [open(p, encoding="utf-8").read() for p in (BX._path(), BU._path())]
d = run(Desk(), "2027-01-04", [7400.0, 7410.0])
check(d["rows"] and was == [open(p, encoding="utf-8").read() for p in (BX._path(), BU._path())], "٤ امتحانُ الثلاثين ودفترُ الخطّة كما هما")
quiet = {}
d = run(A := Desk(), "2026-12-31", [7400.0])
quiet["عطلة طويلة"] = (len(A.log), "عطلة" in (d["why"] or ""))
d = run(A := Desk(), "2027-01-04", [7400.0], st=ledger(broker=False))
quiet["أوقفه المالك"] = (len(A.log), True)
SI.save({**SI.load(), "done": "x", "day": None})
run(A := Desk(), "2027-01-05", [7400.0], clean=False)
quiet["اكتمل"] = (len(A.log), True)
keep, BK.live = BK.live, lambda: True
run(A := Desk(), "2027-01-04", [7400.0])
quiet["الأساسيّ"] = (len(A.log), SI.load()["rows"] == [])
BK.live = keep
check(all(n == 0 and ok for n, ok in quiet.values()), "٤ ولا أمرَ قبل عطلةٍ طويلة ولا وقد أوقفه المالك ولا بعد اكتماله ولا في الأساسيّ", quiet)
seen: dict = {}


def stop(day, hm):
    if day == "2027-01-04" and hm == "15:57" and not seen:
        seen["refs"] = SI.halted()


A = Desk()
A.dry = tuple(float(k + i) for i in range(-9, 9))
d = run(A, "2027-01-04", [7400.0], before=stop)
check(len(seen["refs"]) == len(d["rows"]) and all(r.get("halted") and r["state"] == "missed" for r in d["rows"]) and "*SI.halted()" in src("backend/app/services/broker_mirror.py"), "٤ وزرُّ الإيقاف يشمله", len(seen["refs"]))

# ٥
A = Desk()


def cut(day, hm):
    A.deaf = False
    if day == "2027-01-04" and hm == "15:56" and "cut" not in seen:
        seen["cut"] = True
        A.bin = {**A.bin, ("2027-01-05", float(k)): (3, 85.0)}          # وللخطّة عقدان عند الحدّ نفسِه
        BU.save({**BU.load(), "rows": [{"n": 1, "k": k, "w": 0, "qty": 2, "exp": "2027-01-05", "state": "held", "ref": "saqr:buy:2027-01-04:in"}]})
        A.bin.pop(("2027-01-05", float(k + 1)), None)                     # وهذا لم يُنفَّذ
    A.down = day == "2027-01-04" and hm >= "15:56"


d = run(A, "2027-01-04", [7400.0, 7410.0], before=cut)
got = {r["k"]: (r["state"], r["qty"]) for r in d["rows"] if r["date"] == "2027-01-04"}
check(got[k] == ("done", 1) and got[k + 1][0] == "missed" and SS.others("one", "2027-01-05") == [(k, 0, 2)] and not SS.others("test", "2027-01-05"), "٥ انقطعت البوّابةُ فعُرف ما نُفّذ من المركز، وما للخطّة لا يُحسب له", got)
BU.save({**BU.load(), "rows": []})

# ٦
ASKED.clear()
A = Desk()
A.dry = (float(k),)
d = run(A, "2027-01-04", [7400.0])
rows = d["rows"]
lag = (ASKED[0][0] - dt.datetime.fromisoformat(rows[0]["sent_at"])).total_seconds() / 60 if ASKED else 0
check(len(rows) == SI.NIGHT and len(ASKED) == 2 and 14 <= lag <= 19 and [(x["strike"], x["right"], x["sym"]) for q in ASKED for x in q[1]] == [(float(r["k"]), "C", "XSPBW") for r in rows] and all("after" in r for r in rows) and rows[0]["after"]["ask"] is None and rows[1]["after"]["ask"] == .88
      and not any(r["after"]["live"] for r in rows), "٦ طلبُ العقد وعرضُه دقيقةَ الإرسال: ما لا بائعَ له يُعرف", (round(lag, 1), rows[0]["after"]))

# ٦ب ‏D1231 (2026-12-29): خمسةٌ آخرَ الجلسة لم يُنفَّذ منها شيءٌ وعرضُها دون حدّها — فمنها اثنان قبل الإغلاق بنصف ساعة
left = [(dt.datetime.fromisoformat(r["close"]) - dt.datetime.fromisoformat(r["sent_at"])).total_seconds() / 60 for r in rows]
check([r["early"] for r in rows] == [True] * 2 + [False] * 4 and all(25 < m <= 30 for m in left[:2]) and all(0 < m <= 5 for m in left[2:]) and rows[0]["k"] == k and len({r["ref"] for r in rows}) == len({r["k"] for r in rows}) == SI.NIGHT, "٦ب اثنان مبكّران أوّلُهما عقدُ الخطّة، والباقي في دقائقها، ولا يتكرّر حدٌّ ولا علامة", [round(m) for m in left])
SI.save({**SI.load(), "rows": [], "day": None, "early": None})
T._now = lambda: at("2027-01-04", "15:12")
asyncio.run(SI.tick(at("2027-01-04", "15:12")))
check(SI.load()["rows"] == [], "٦ب ولا شيءَ قبل ذلك")

# ٧
sch = src("backend/app/scheduler/scheduler.py")
job = sch[sch.index("async def job_saqr_auction():"):sch.index("async def job_saqr_levels():")]
step = sch[sch.index("async def _single_exam():"):].split("\n\n\n")[0]
check(all(job.index(x) < job.index("await _single_exam()") for x in ("await BX.tick()", "await FA.tick()", "await _goal_plan()", "await _big_plan()", "await _buy_plan()", 'await _saqr_plans("night")')) and step.count("try:") == 1 and "SI.tick()" in step, "٧ بعد أوامر الخطط كلِّها وفي محاولةٍ مستقلّة")
print("\nالنتيجة:", "فيه ما يُصلَح ✖" if fail else "نظيف ✔")
sys.exit(int(fail))

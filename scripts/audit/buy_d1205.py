#!/usr/bin/env python3
"""حارسُ D1205 — خطّةُ عقد الغد: ليلةُ الإشارة بلا بيع عقد (المالك 2026-12-28: «بامكانك عمل امرين بدل امر واحد مركب لحل المشكلة»).

الحسابُ الأساسيُّ رفض البيعَ نفسَه، فلا يحلّه تقسيمُ الأمر. وهنا بحسابٍ وهميٍّ وحدود البوّابة الحقيقيّة:

  ١ العقدُ وعددُه وحدُّ أمره كما قيس، وكلُّ أمرٍ شراءٌ تقبله البوّابةُ ويكفيه النقد — ولا بيعَ في طريقٍ منها
  ٢ يُنفَّذ ويُحسم: عند الحدّ فأعلى مئةٌ للعقد، ودونه لا شيء، ومالُ الدفتر بعمولة الحساب الأساسيّ
  ٣ لا أمرَ بلا إشارةٍ ولا قبل عطلةٍ طويلة ولا وقد أوقفه المالك ولا في الأساسيّ، وما فوق الحدّ يُلغى ولا يُنقص المال
  ٤ انقطعت البوّابةُ ليلتَها: يُعرف ما نُفّذ من مركز الحساب
  ٥ دفترُها لها وحدَها: لا تدخل في عقود غيرها ولا يوقفها أمرُ غيرها، وزرُّ الإيقاف يشملها
  ٦ محفظةُ صقر بالقرار نفسِه، وتصل الشاشةَ في الموضعين
  ٧ وأرقامُها أرقامُ الفرضية وملفِّ قياسها
  ٨ ‏D1209: ليلةٌ صعد فيها مؤشّرُ الخوف — أو لم يُقرأ — بنصف المبلغ، والتي لم يصعد فيها بمبلغها، في الدفترين معاً
  ٩ ‏D1214 · ‏D1219: ليلةُ تراجعِ السوق الصاعد — «قوّةُ السوق» دون 30 — بعقدٍ واحدٍ لا غير، بسجلّها وحدَها في البوّابة، في الدفترين معاً؛ وما لم تُقرأ
    القوّةُ يُعاد في الدقيقة التالية ولا يُشترى به

    python3 scripts/audit/buy_d1205.py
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
_SB = tempfile.mkdtemp(prefix="sp_d1205_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
from app.core.config import settings                # noqa: E402
from app.services import broker_big as BG           # noqa: E402
from app.services import broker_buy as BU           # noqa: E402
from app.services import broker_drill_idx as BX     # noqa: E402
from app.services import broker_fast as FA          # noqa: E402
from app.services import broker_firm as FM          # noqa: E402
from app.services import broker_ibkr as BK          # noqa: E402
from app.services import broker_mirror as BM        # noqa: E402
from app.services import broker_plans as PL         # noqa: E402
from app.services import plan_gate as PG            # noqa: E402
from app.services import saqr_plans as SP           # noqa: E402
from app.services import saqr_range as RG           # noqa: E402
from app.services import saqr_rebound as RB         # noqa: E402
from app.services import saqr_replay as RP          # noqa: E402
from app.services import saqr_spread as SS          # noqa: E402
from app.services import saqr_trader as T           # noqa: E402

spec = importlib.util.spec_from_file_location("sp_bridge", ROOT / "docker/ibgw/bridge.py")
BR = importlib.util.module_from_spec(spec)
spec.loader.exec_module(BR)
NY, UTC = ZoneInfo("America/New_York"), dt.timezone.utc
settings.IBKR_BRIDGE_TOKEN = "t0k"
PG.ARCHIVED = None                                                   # ‏D1232: الخططُ في الأرشيف — وهنا تُمتحن آليّتُها، والبوّابةُ كما تُنشر في gate_d1185.py
SS.LOOK_S = 0
src = lambda p: (ROOT / p).read_text(encoding="utf-8")                # noqa: E731
_f = src("scripts/audit/fast_d1154.py")
exec(_f[_f.index("def at(day, hm):"):_f.index("def run(A,")])         # الحسابُ الوهميُّ وتقويمُه من حارس الخطّة السريعة
Base, at, after, ledger = (globals()[k] for k in ("Account", "at", "after", "ledger"))
fail = 0


def check(ok, label, detail=""):
    global fail
    fail |= not ok
    print(f"{'PASS' if ok else 'FAIL'} {label}{' — ' + str(detail) if detail != '' else ''}")


class Account(Base):
    """ومعه العقدُ اليوميّ: يُشترى بعرضه، ومركزُه موجبٌ بحرف ‏C ورمزِه، ويدفع مئةً عند حدّه فأعلى."""
    bin, cost = None, 0.0

    async def place(self, o):
        if o.get("sec") != "BIN":
            return await super().place(o)
        q, err = BR.check_binary(o)
        self.log.append((dict(o), err))
        if err or self.down:
            return None, err or "البوّابةُ غيرُ متّصلة"
        self.bin = self.bin or {}
        px = round(RP.ask(self.px / 10, q["strike"], self.vol, "C") + self.extra, 2)
        if any(x["ref"] == o["ref"] for x in self.orders + self.fills):
            return {"ref": o["ref"]}, None
        if px > q["lmt"]:
            self.orders.append(dict(q))
        else:
            e = f"{q['expiry'][:4]}-{q['expiry'][4:6]}-{q['expiry'][6:]}"
            self.fills.append({"day": self.now.astimezone(NY).date().isoformat(), "sec": "OPT", "sym": "XSPBW", "right": "C", "strike": q["strike"], "ref": q["ref"], "side": "BOT", "qty": float(q["qty"]), "px": px, "fee": .15 * q["qty"]})
            self.bin[e, q["strike"]] = (self.bin.get((e, q["strike"]), (0,))[0] + q["qty"], px * 100)
            self.cost += 100 * px * q["qty"]
            self.cash -= 100 * px * q["qty"] + 2.29 * q["qty"]
        return ({"ref": o["ref"]}, None)

    async def snapshot(self, wait=30.0):
        s, e = await super().snapshot(wait)
        if s:
            s["positions"] += [{"sec": "OPT", "sym": "XSPBW", "right": "C", "expiry": x.replace("-", ""), "strike": k, "qty": n, "avg": a, "px": None} for (x, k), (n, a) in (self.bin or {}).items() if not self.hide]
        return s, e

    def expire(self, day, px):
        super().expire(day, px)
        for (e, k), (n, _) in list((self.bin or {}).items()):
            if e == day:
                self.cash += 100 * n * (round(px / 10, 2) >= k)
                del self.bin[e, k]


STRONG, KEEP = [5000 + i * .5 for i in range(320)], (RG.read, RG.close_of)
MOOD = {"st": 80.0, "over": True, "reads": 0}                          # ‏D1219: قوّةُ السوق كما يقرؤها عقدُ الشركات


async def mood(now):
    MOOD["reads"] += 1
    if callable(MOOD["st"]):
        return MOOD["st"](now)
    return MOOD["st"], MOOD["over"]
FM.mood = mood
D0 = "2026-12-28"


def run(A, start, path, st=None, strong=True, before=None, copy=False, extra=0, fear=-.01, closes=None):          # noqa: F811
    for f in ("broker_buy.json", "plan_buy.json"):
        if os.path.exists(p := os.path.join(_SB, "saqr", f)):
            os.remove(p)
    BX.save({**BX.load(), "done": "x"})
    st = ledger() if st is None else st
    T.load = lambda market="us": st
    BK.place, BK.cancel, BK.snapshot = A.place, A.cancel, A.snapshot
    day, days = start, {}
    for px in path:
        A.px, days[day], A.orders = px, px, []
        st["rng_meta"] = {"date": day, "done": True}

        async def read(now, end=None, px=px):
            return {"closes": closes or (STRONG if strong else [9000.0] * 320), "px": px + extra, "seen": px, "vol": A.vol, "fear": fear}, ""

        async def close_of(d, end, now):
            return days.get(d)
        RG.read, RG.close_of = read, close_of
        clock, gone = T.us_clock(at(day, "12:00")), False
        for m in (*range(-5, 9), 20, 40, 58):
            now = clock[1] + dt.timedelta(minutes=m)
            A.now, T._now = now, lambda now=now: now
            if before:
                before(day, now.astimezone(NY).strftime("%H:%M"))
            if not gone and m >= 5:
                A.expire(day, px)
                gone = True
            asyncio.run(BU.tick())
            if copy:
                asyncio.run(SP.night(now))
        day = after(day)
    return BU.load()


# ١
bad, n = [], 0
for vol in (7.0, 11.0, 16.0, 24.0, 40.0):
    s = .9 * vol / 100 / math.sqrt(252)
    for px in (6805.0, 7392.5, 7913.7):
        k = math.floor(px / 10 * math.exp(-s) + 1e-9)
        c = RP.ask(px / 10, k, vol, "C")
        for worth in (60, 95, 130, 180, 250, 320, 480, 700, 990, 3000):
            for cash in (worth, worth * .4):
                n += 1
                top, share = min(.96, round(c + .04, 2)), min(.85 * worth, BG.share(worth) * worth)
                q = max([q for q in range(1, 7) if q * (100 * c + 2.29) <= share + 1e-6 and q * (100 * top + 2.29) <= cash + 1e-6], default=1 if 100 * top + 2.29 <= cash else 0)
                g = BU.pick(worth, cash, px, vol)
                if (g and (g["k"], g["qty"], g["cap"], g["w"])) != ((k, q, top, 0) if q and top >= c else None):
                    bad.append((vol, px, worth, cash, g, (k, q, top)))
                if g:
                    o = SS.order({"exp": "2026-12-29"}, {**g, "ref": "saqr:buy:2026-12-28:in"})
                    _, err = BR.check_order(o)
                    if err or o["sec"] != "BIN" or o["side"] != "BUY" or o["right"] != "C" or "low" in o:
                        bad.append(("رُدّ", o, err))
check(not bad and n == 300, f"١ {n} حالة: الحدُّ على حركةٍ كاملةٍ تحت السعر، والعددُ ما تتّسع له الحصّةُ والنقد، وكلُّ أمرٍ شراءٌ واحدُ العقد تقبله البوّابة", bad[:2])
code = re.sub(r'""".*?"""|#[^\n]*', "", src("backend/app/services/broker_buy.py"), flags=re.S)
check("async def decide(" in code and not re.findall(r"SELL|sell|\"low\"|T\.save|BM\.|telegram|notify", code), "١ ولا بيعَ في ملفّها ولا كتابةَ في محفظة صقر")

# ٢
A = Account()
path = [7400 * 1.001 ** i for i in range(8)]
path[3] = path[2] * .97                                               # ليلةٌ تنزل دون الحدّ
d = run(A, "2027-01-04", path)
done = [r for r in d["rows"] if r["state"] == "done"]
check(len(done) >= 3 and all(r["paid"] == (100 * r["qty"] if round(r["official"] / 10, 2) >= r["k"] else 0) for r in done) and any(r["paid"] == 0 and r["pl"] == round(-100 * r["px"] * r["qty"] - 2.29 * r["qty"], 2) for r in done) and any(r["pl"] > 0 for r in done),
      "٢ عند الحدّ فأعلى مئةٌ للعقد، ودونه ثمنُه خسارتُه كلُّها", [(r["k"], r["qty"], r["px"], r["paid"], r["pl"]) for r in done])
lost = sum(x["value"] - 250 for x in d["past"])                        # ليلةٌ خاسرةٌ واحدةٌ أنزلت الرصيدَ دون 90$ فطُويت دورتُه
check(len(d["past"]) == 1 and d["past"][0]["how"] == "out" and abs(d["cash"] - 250 + lost - A.cash) < .02 and all(o["sec"] == "BIN" and err is None for o, err in A.log) and len({o["ref"] for o, _ in A.log}) == len(A.log), "٢ ومالُ الدفتر بدورتيه يساوي ما يقوله الحساب بعمولة 2.29$ للعقد، وكلُّ أمرٍ مرّةً", (round(d["cash"], 2), d["past"], len(A.log)))
check(SS.paid(740, 7400.0, 0) == 1 and SS.paid(740, 7399.94, 0) == 0 and SS.paid(740, 7399.96, 0) == 1 and SS.paid(740, 7395.0, 1) == .5, "٢ والحسمُ بإغلاق XSP بخانتين: 740.00 يدفع و739.99 لا يدفع، والعقدان كما كانا")

# ٣
off = {}
for name, kw, st in (("بلا إشارة", {"strong": False}, None), ("أوقف الأوامر", {}, ledger(broker=False)), ("فكّ الربط", {}, {**ledger(), "bk_meta": {"held": "x"}})):
    A = Account()
    run(A, D0, [7400], st=st, **kw)
    off[name] = len(A.log)
A, live = Account(), BK.live
BK.live = lambda: True
run(A, D0, [7400])
off["الأساسي"] = len(A.log) + (BU.view() is not None)
BK.live = live
A = Account()
d = run(A, "2026-12-24", [7400])
check(not any(off.values()) and not A.log and "عطلة" in d["why"], "٣ لا أمرَ بلا إشارةٍ ولا وقد أوقفه المالك أو فكّ الربط ولا في الأساسيّ ولا قبل عطلةٍ طويلة", off)
A = Account(extra=.30)
d = run(A, D0, [7400, 7400])
check(len(d["rows"]) == 2 and all(r["state"] == "missed" for r in d["rows"]) and d["cash"] == 250 and not A.orders, "٣ وما طلب السوقُ فيه فوق الحدّ يُلغى ولا يُنقص المال", d["why"])

# ٤
A = Account()
drop = lambda day, hm: setattr(A, "down", day == D0 and hm >= "15:58")                  # noqa: E731
d = run(A, D0, [7400, 7405], before=drop)
r = d["rows"][0]
check(r["state"] == "done" and r["px"] and r["fee"] == round(2.29 * r["qty"], 2) and r["pl"] == round(100 * r["qty"] - 100 * r["px"] * r["qty"] - r["fee"], 2), "٤ انقطعت بعد الإرسال فعُرف العددُ والثمنُ من مركز الحساب في الغد", (r["qty"], r["px"], r["pl"]))

# ٥
A = Account(extra=.30)
run(A, D0, [7400], before=lambda day, hm: hm == "15:57" and (asyncio.run(BM.halt(T.load())), None)[1])
r = BU.load()["rows"][0]
check(r["state"] == "missed" and r.get("halted") and not A.orders, "٥ زرُّ الإيقاف يُلغي أمرَها المعلَّق", BU.load()["why"])
BU.save({**BU.load(), "rows": [{"n": 1, "date": D0, "exp": D0, "state": "held", "k": 736, "w": 0, "qty": 2, "px": .88, "fee": 4.58, "ref": "saqr:buy:x:in"}]})
snap = {"orders": [{"ref": "saqr:buy:x:in"}, {"ref": "saqr:goal:x:in"}], "positions": [{"sym": "XSPBW", "sec": "OPT", "right": "C", "expiry": "20261228", "strike": 736.0, "qty": 2.0, "avg": 88.0}]}
check(not any(SS.others(x, D0) for x in ("fast", "goal", "big", "main", "test")) and not SS.held(snap, D0) and not SS.clash(snap, D0, 737, 1, "saqr:goal:y:in") and asyncio.run(SS.clear(D0, 736, 0, "saqr:buy:z:in")), "٥ ولا يدخل عقدُها في عقود غيرها ولا يوقف أحدُهما الآخر")

# ٦
A = Account()
d = run(A, "2027-01-04", [7400 * 1.001 ** i for i in range(5)], copy=True)
c = SP.load("buy")
key = lambda b: [(r["date"], r["k"], r["w"], r["qty"], r["fee"]) for r in b["rows"]]                       # noqa: E731
check(key(d) and key(c)[0] == key(d)[0] and os.path.exists(os.path.join(_SB, "saqr", "plan_buy.json")), "٦ نسخةُ محفظة صقر بالقرار والعمولة نفسِهما في دفترها", (key(c)[0], len(key(c)), len(key(d))))
v, lb = SP.view({**T.load(), "market": "us"}), PL.view()
b = v["buy"]
check(b["value"] == BU.total(c) and b["start"] == 250 and b["rate"] == [1.4, 3.9] and any(r["key"] == "buy" for r in v["plans"]["rows"]) and any(r["key"] == "buy" for r in lb["rows"]) and BU.view()["rows"] and "buy" in SP.OWNER, "٦ وسطرُها في لوحتَي المقارنة", {k: b[k] for k in ("value", "share", "week", "pct")})
RG.read, RG.close_of = KEEP
sch, ui, ts = src("backend/app/scheduler/scheduler.py"), src("frontend/src/components/saqr/SaqrPlans.tsx"), src("frontend/src/components/saqr/saqr.ts")
job, one = sch[sch.index("async def job_saqr_auction"):sch.index("async def job_saqr_levels")], sch[sch.index("async def _buy_plan"):sch.index("async def _big_plan")]
check(job.index("await _big_plan()") < job.index("await _buy_plan()") < job.index('_saqr_plans("night")') and "BU.tick()" in one and one.count("try:") == 1 and '"buy": PG.seen(BU.view(), BU.KEY)' in src("backend/app/services/saqr_trader.py"), "٦ بعد غيرها في محاولةٍ مستقلّة، وتصل الشاشة")
check('buy: { name: "عقد المؤشر المفرد"' in ui and "d.buy && <Buy" in ui and ts.count("buy?: BigView") == 2, "٦ ولها لوحةٌ في الموضعين")

# ٧
h = {x["id"]: x for v_ in json.loads(src("docs/saqr_hypotheses.json")).values() if isinstance(v_, list) for x in v_}
rs = src("scripts/research/saqr_paths/binary_night.py")
check(PG.allowed("buy") and PG.RECORD["buy"][3] == "H253" and h["H253"]["status"] == "adopted" and "نُقض في 2026-12-28 (‏H253)" in h["H121"]["evidence"] and all(x in h["H253"]["evidence"] for x in ("93 ‖ 95٪", "‎+1.7 ‖ ‎+3.1٪", "Dubach")), "٧ سجلُّها في البوّابة من فرضيّةٍ معتمدة، وصُحّح الحكمُ القديم")
check("ROOM, TOP, FEE1 = .04, .96, 2.29" in rs and (BU.ROOM, BU.TOP, BU.FEE, BU.DOWN) == (.04, .96, 2.29, 1.0) and "math.exp(-RG.VOL_K * _v" in rs and "from app.services.broker_big import share" in rs, "٧ وما قيس هو ما يعمل: الحدُّ والسقفُ والعمولةُ والحصّة")

# ٨ ‏D1209
half = []
for vol in (9.0, 14.0, 22.0):
    for worth in (130, 250, 480, 990, 3000):
        full, part = BU.pick(worth, worth, 7400.0, vol), BU.pick(worth, worth, 7400.0, vol, BU.HALF)
        want = max(1, min(6, int(.5 * BG.share(worth) * worth / (100 * part["est"] + 2.29) + 1e-9)))
        half.append((worth, full["qty"], part["qty"], want, full["k"] == part["k"] and full["cap"] == part["cap"]))
check(all(b == w and b <= a and same for _, a, b, w, same in half) and any(b < a for _, a, b, _, _ in half), "٨ نصفُ الحصّة ينقص العددَ وحدَه لا العقدَ ولا حدَّ أمره، وأقلُّه عقدٌ واحد", half[:5])
check([BU.size(x) for x in (-.08, -.0001, 0.0, .0001, .2, None)] == [1, 1, 1, .5, .5, .5], "٨ لم يصعد الخوفُ ⇐ المبلغُ كاملاً، وصعد أو لم يُقرأ ⇐ نصفُه")
got = {}
for name, f in (("نزل", -.03), ("صعد", .04), ("لم يُقرأ", None)):
    A = Account()
    d = run(A, D0, [7400, 7405], fear=f, copy=True)
    got[name] = (d["rows"][0]["qty"], d["rows"][0]["part"], SP.load("buy")["rows"][0]["qty"])
RG.read, RG.close_of = KEEP
check(got["نزل"][0] == got["نزل"][2] > got["صعد"][0] == got["صعد"][2] == got["لم يُقرأ"][0] and got["نزل"][1] == 1 and got["صعد"][1] == got["لم يُقرأ"][1] == .5, "٨ وفي الليلة نفسِها ينقص أمرُ الوسيط ونسخةُ محفظة صقر معاً", got)
fs = src("scripts/research/saqr_paths/fear_size.py")
check(h["H257"]["status"] == "adopted" and h["H257"]["ref"] == ["D1209"] and all(x in h["H257"]["evidence"] for x in ("‎+1.6 ‖ ‎+3.0٪", "21 ‖ 14٪", "Dubach")) and "BU.HALF" in fs and "fear_size.py" in h["H257"]["path"]
      and "BU.size" not in src("backend/app/services/broker_big.py") and "إذا ارتفع مؤشر الخوف" in ui, "٨ ورقمُها رقمُ قياسها، والقاعدةُ الأكبر على حالها")

# ٩ ‏D1214 · ‏D1219
UP, LOW = [6000 + 5 * i for i in range(320)], [9000.0] * 320          # متوسّطُ 200 يومٍ نحو 7,100 وأعلى إغلاقٍ 7,595
kinds = {"تراجعٌ قويّ": (UP, 7450.0, 12.0), "دون الحدّ بقليل": (UP, 7450.0, 29.9), "عند الحدّ": (UP, 7450.0, 30.0), "فوقه": (UP, 7450.0, 55.0), "لم تُقرأ": (UP, 7450.0, None),
         "دون متوسّط 200": (LOW, 7450.0, 12.0), "نزل دونه اليوم": (UP, 7000.0, 12.0), "ليلةُ إشارة": (UP, 7700.0, 12.0)}
said = {k: BU.kind(*v) for k, v in kinds.items()}
check(said == {**{k: None for k in kinds}, "تراجعٌ قويّ": "dip", "دون الحدّ بقليل": "dip", "ليلةُ إشارة": "strong"}, "٩ نوعُ الليلة: قوّةُ السوق دون 30 وS&P 500 فوق متوسّط 200 يوم، وما سواه لا يُشترى", said)
check((BU.weak(7450.0, 7100.0), BU.weak(7000.0, 7100.0)) == (FM.BUY, None) and FM.BUY == 30, "٩ وحدُّها حدُّ خطّة عقد الشركات نفسُه، وهو ما يُعرض قبل الجلسة")
now, asks = at(D0, "15:56"), {}


def fails(now):
    raise RuntimeError("لا شموع")
for name, closes, px, st, over in (("ليلةُ إشارة", UP, 7700.0, 12.0, True), ("تُقرأ", UP, 7450.0, 12.0, True), ("صندوقٌ دون متوسّطه", UP, 7450.0, 12.0, False), ("شموعٌ ناقصة", UP, 7450.0, None, False), ("تعذّر المصدر", UP, 7450.0, fails, True)):
    MOOD.update(st=st, over=over, reads=0)
    asks[name] = (asyncio.run(BU.mood(closes, px, now)), MOOD["reads"])
check(asks == {"ليلةُ إشارة": ((True, None), 0), "تُقرأ": ((True, 12.0), 1), "صندوقٌ دون متوسّطه": ((True, None), 1), "شموعٌ ناقصة": ((False, None), 1), "تعذّر المصدر": ((False, None), 1)}, "٩ وما لم يصل غيرُ ما وصل وليس تراجعاً، وليلةُ الإشارة لا تنتظره", asks)
size1 = []
for vol in (9.0, 14.0, 22.0):
    for worth in (95, 250, 990, 3000):
        g = BU.pick(worth, worth, 7450.0, vol, 0.0)
        size1.append((g["qty"], g["k"] == math.floor(745 * math.exp(-.9 * vol / 100 / math.sqrt(252)) + 1e-9), g["w"], g["cap"] == min(.96, round(g["est"] + .04, 2))))
check(set(size1) == {(1, True, 0, True)} and BU.pick(90, 40, 7450.0, 14.0, 0.0) is None, "٩ عقدٌ واحدٌ مهما كبر الرصيد، حدُّه حدُّ ليلة الإشارة، ولا شراءَ بما لا يكفيه النقد")
MOOD.update(st=12.0, over=True)
A = Account()
d = run(A, D0, [7450, 7460], closes=UP, copy=True, fear=.05)
r, c = d["rows"][0], SP.load("buy")["rows"][0]
want = ("dip", 1, False, 0.0, "done", 12.0)
check((r["kind"], r["qty"], r["strong"], r["part"], r["state"], r["st"]) == want == (c["kind"], c["qty"], c["strong"], c["part"], c["state"], c["st"]) and r["k"] == c["k"] and r["fee"] == 2.29 and len({o["ref"] for o, _ in A.log if o["ref"].startswith("saqr:buy:2026-12-28")}) == 1 and FA.told(d["rows"])[-1]["kind"] == "dip",
      "٩ تُشترى وتُحسم في حساب الوسيط ومحفظة صقر معاً، ويصل نوعُها الشاشةَ", (r["k"], r["qty"], r["px"], r["paid"], r["pl"]))
got = {}
for name, st in (("وصلت متأخّرة", lambda t: (12.0, True) if t >= at(D0, "15:57") else (None, False)), ("لم تصل", fails)):
    MOOD["st"] = st
    A = Account()
    d = run(A, D0, [7450], closes=UP, copy=True)
    got[name] = (len(d["rows"]), len(SP.load("buy")["rows"]), len({o["ref"] for o, _ in A.log}), d["why"] if not d["rows"] else None)
check(got == {"وصلت متأخّرة": (1, 1, 1, None), "لم تصل": (0, 0, 0, "لم تصل قراءة قوة السوق بعد.")}, "٩ وقراءةٌ تأخّرت دقيقةً لا تُفوّت الليلة، وما لم تصل لا يُشترى بها", got)
MOOD["st"] = 12.0
keep, PG.RECORD["buy3"] = PG.RECORD["buy3"], (79, 96, True, "H288")
A = Account()
d = run(A, D0, [7450], closes=UP, copy=True)
shut = (len(A.log), d["why"], len(SP.load("buy")["rows"]), BU.kind(UP, 7700.0, 12.0), BU.weak(7450.0, 7100.0))
PG.RECORD["buy3"] = keep
RG.read, RG.close_of = KEEP
check(shut == (0, "لا إشارة شراء الليلة.", 0, "strong", None), "٩ ونزولُ نجاحها دون حدّ البوّابة يوقفها وحدَها، وليلةُ الإشارة على حالها", shut)
sn = src("scripts/research/saqr_paths/steady_nights.py")
check(PG.RECORD["buy3"] == (90, 96, True, "H288") and h["H288"]["status"] == "adopted" and h["H288"]["ref"] == ["D1219"] and all(x in h["H288"]["evidence"] for x in ("‎+1.4 ‖ ‎+3.9٪", "20 · 41 · 71", "Dubach")) and BU.RATE == (1.4, 3.9)
      and "DIP, LOW = (st < 30) & base, -1.0" in sn and "إذا تراجع السوق الصاعد ونزلت قوته دون" in ui, "٩ وما قيس هو ما يعمل، والرقمُ المعروضُ رقمُ قياسه")
sys.exit(1 if fail else 0)

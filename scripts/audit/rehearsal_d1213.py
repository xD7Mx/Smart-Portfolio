#!/usr/bin/env python3
"""حارسُ D1213 — بروفةُ دقائق الإغلاق بالدفاتر كلِّها معاً: أمرُ صقر ثمّ الامتحان ثمّ خططُ الحساب التجريبيّ، بزمنٍ محاكًى.

كلُّ دفترٍ يمتحنه حارسُه وحدَه بوسيطٍ ينفّذ فوراً — وما يقع بينها لا يظهر هناك. فهنا الشبكةُ تأخذ ثوانيَها، وقراءةُ المؤشّر متأخّرة، والأمرُ يُنفَّذ بعد بلوغ
سعره عرضَ السوق، والوسيطُ يرفض جهتين مفتوحتين على عقدٍ واحد (الرمز 201)، والسعرُ المتدرّج يصعد كما في البوّابة.

  ١ أمرُ امتحانٍ طلبُ السوق فيه فوق حدّه لا يمنع أمرَ خطّةٍ ولا جارَه من الامتحان
  ٢ وقفز المؤشّرُ بعد قراءته: كلُّ دفترٍ يشتري ليلتَه، والحدُّ يلحق به
  ٣ والحدُّ لا يُخفَض ولا يجاوز النقد، وبلا قراءةٍ كما هو، والأساسيُّ على حدّه
  ٤ والامتحانُ بعقوده وعددها وحدّه: ليلةً بلا إشارةٍ يخرج كلُّه في دقيقةٍ ونصف، والذي قد لا يُنفَّذ آخرُه
  ٥ ولا أمرَ يرفضه الوسيطُ أو تردّه البوّابة
  ٦ ‏D1227: وعقودُ الامتحان المفردةُ بعد أوامر الامتحان والخطط كلِّها، وتخرج كلُّها قبل الإغلاق بدقيقة

    python3 scripts/audit/rehearsal_d1213.py
"""
import asyncio
import collections
import datetime as dt
import importlib.util
import itertools
import os
import sys
import tempfile
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d1213_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
for k in ("IBKR_MODE", "IBKR_LIVE_ORDERS"):
    os.environ.pop(k, None)
from app.core.config import settings                # noqa: E402
from app.services import broker_big as BG           # noqa: E402
from app.services import broker_buy as BU           # noqa: E402
from app.services import broker_drill_idx as BX     # noqa: E402
from app.services import broker_fast as FA          # noqa: E402
from app.services import broker_goal as GO          # noqa: E402
from app.services import broker_ibkr as BK          # noqa: E402
from app.services import broker_single as SI        # noqa: E402
from app.services import saqr_range as RG           # noqa: E402
from app.services import saqr_replay as RP          # noqa: E402
from app.services import saqr_spread as SS          # noqa: E402
from app.services import saqr_trader as T           # noqa: E402

spec = importlib.util.spec_from_file_location("sp_bridge", ROOT / "docker/ibgw/bridge.py")
BR = importlib.util.module_from_spec(spec)
spec.loader.exec_module(BR)
NY, UTC = ZoneInfo("America/New_York"), dt.timezone.utc
settings.IBKR_BRIDGE_TOKEN = "t0k"
from app.services import plan_gate as PG             # noqa: E402
PG.ARCHIVED = None                                                   # ‏D1232: الخططُ في الأرشيف — وهنا يُمتحن اجتماعُ أوامرها إن عادت، والبوّابةُ كما تُنشر في gate_d1185.py
DAY, NOW = "2026-12-29", [dt.datetime(2026, 12, 29, 15, 0, tzinfo=UTC)]
_real, fail = asyncio.sleep, 0


async def nap(s, result=None):
    NOW[0] += dt.timedelta(seconds=s)
    await _real(0)
    return result

asyncio.sleep = nap
T._now = lambda: NOW[0]
T.save = lambda st: None


def check(ok, label, detail=""):
    global fail
    fail |= not ok
    print(f"{'PASS' if ok else 'FAIL'} {label}{' — ' + str(detail)[:600] if detail != '' else ''}")


class Market:
    """الوسيطُ والسوق: عرضُ العقد من سعر المؤشّر لحظتَها وفوق المحسوب بـ‏extra لكلّ نقطة، والتنفيذُ بعد ‏wait ثانيةً من بلوغه."""

    def __init__(self, px, vol, extra, jump, rise, t0, wait=4):
        self.px, self.vol, self.extra, self.jump, self.rise, self.t0, self.wait = px, vol, extra, jump, rise, t0, wait
        self.open, self.fills, self.log, self.pos = {}, [], [], collections.Counter()

    def at(self, t):
        s = (t - self.t0).total_seconds()
        return self.px + (self.jump if s >= -30 else 0) + self.rise * min(1.0, max(0.0, s / 300))

    def ask(self, q, t):
        w = 0 if q["sec"] == "BIN" else int(q["strike"] - q["low"])
        return round(RP.ask(self.at(t) / 10, q["strike"], self.vol, "C", w) + self.extra * max(1, w), 2)

    def price(self, q, t):
        if not q.get("start"):
            return q["lmt"]
        n = max(1, q["secs"] // BR.CLIMB_S)
        return round(q["start"] + (q["lmt"] - q["start"]) * min(n, int((t - q["t"]).total_seconds() // BR.CLIMB_S)) / n, 2)

    def step(self):
        for ref, q in list(self.open.items()):
            t = q["t"]
            while t <= NOW[0]:
                if self.price(q, t) >= self.ask(q, t) - 1e-9:
                    if (done := t + dt.timedelta(seconds=self.wait)) <= NOW[0]:
                        self.fill(q, self.ask(q, t), done)
                        del self.open[ref]
                    break
                t += dt.timedelta(seconds=1)

    def fill(self, q, c, t):
        n, base = float(q["qty"]), {"day": t.astimezone(NY).date().isoformat(), "sec": "OPT", "ref": q["ref"], "t": t.isoformat()}
        if q["sec"] == "BIN":
            self.fills.append({**base, "sym": "XSPBW", "right": "C", "strike": q["strike"], "side": "BOT", "qty": n, "px": c, "fee": .15 * n})
        else:
            for k, side, px in ((q["strike"], "SLD", round(1 + q["strike"] - q["low"] - c, 4)), (q["low"], "BOT", 1.0)):
                self.fills.append({**base, "sym": "XSP", "right": "P", "strike": k, "side": side, "qty": n, "px": px, "fee": 1.2 * n})
                self.pos[q["expiry"], k] += n if side == "BOT" else -n
        self.log.append(("نُفّذ", q["ref"], t, c))

    async def place(self, o):
        await nap(.6)
        self.step()
        q, err = BR.check_binary(o) if o.get("sec") == "BIN" else BR.check_order(o)
        if err:
            self.log.append(("رُدّ", o["ref"], NOW[0], err))
            return None, err
        q = {**q, "sec": o["sec"], "t": NOW[0]}
        if any(f["ref"] == o["ref"] for f in self.fills):
            return {"ref": o["ref"], "again": True}, None
        if old := self.open.get(o["ref"]):
            if q["sec"] == "SPR" and not q.get("start") and q["lmt"] > self.price(old, NOW[0]) + 1e-9:      # كما ترفعه البوّابةُ (‏_lift)
                self.open[o["ref"]] = q
                self.log.append(("رُفع", o["ref"], NOW[0], q["lmt"]))
            return {"ref": o["ref"], "again": True}, None
        if q["sec"] == "SPR" and any(x["sec"] == "SPR" and (x["low"] == q["strike"] or x["strike"] == q["low"]) for x in self.open.values()):
            self.log.append(("رُدّ", o["ref"], NOW[0], "201"))
            return None, "201"
        if q["sec"] == "SPR" and q["strike"] - q["low"] == 1 and q["lmt"] >= self.ask(q, NOW[0]) + FAR:      # ‏D1231: كما أسقطها الوسيطُ ليلة 2026-12-29
            self.log.append(("رُدّ", o["ref"], NOW[0], "202"))
            return {"ref": o["ref"]}, None
        self.open[o["ref"]] = q
        self.log.append(("أُرسل", o["ref"], NOW[0], q["lmt"]))
        return {"ref": o["ref"]}, None

    async def cancel(self, prefix):
        await nap(.6)
        self.step()
        self.open = {r: q for r, q in self.open.items() if not r.startswith(prefix)}
        return {"cancelled": 1}, None

    async def snapshot(self, wait=30.0):
        await nap(.8)
        self.step()
        return {"paper": True, "account": "DU•••67", "orders": [{"ref": r} for r in self.open], "history": [], "summary": {}, "full": True,
                "fills": [f for f in self.fills if f["day"] == NOW[0].astimezone(NY).date().isoformat()],
                "positions": [{"sec": "OPT", "sym": "XSP", "right": "P", "expiry": e, "strike": k, "qty": n, "avg": 100.0, "px": None} for (e, k), n in self.pos.items() if n]}, None

    async def quotes(self, cs):
        await nap(3)
        return [], None


def night(px=7440.0, vol=11.0, extra=.01, jump=0.0, rise=0.0, strong=True, real=False):
    """ليلةٌ واحدةٌ بترتيب المجدول، وما فات من الدقائق والعملُ جارٍ لا يُعاد ⇐ (السوق، صفوفُ كلّ دفتر، حالُ صقر)."""
    for f in (Path(_SB) / "saqr").glob("*.json"):
        f.unlink()
    clock = T.us_clock(dt.datetime(2026, 12, 29, 17, 0, tzinfo=UTC))
    M = Market(px, vol, extra, jump, rise, clock[1] - dt.timedelta(minutes=5))
    NOW[0] = clock[1] - dt.timedelta(minutes=8)
    st = T.fresh(250.0, True, "us")
    st["settings"] = {"dip": False, "rng": True, "broker": True}
    T.load = lambda market="us": st
    BK.place, BK.cancel, BK.snapshot, BK.quotes = M.place, M.cancel, M.snapshot, M.quotes

    async def read(now, end=None):                                      # سعرُ المؤشّر كما يصل متأخّراً
        await nap(.3)
        x = M.at(NOW[0] - dt.timedelta(seconds=45))
        return {"closes": [5000 + i * .5 for i in range(320)] if strong else [9000.0] * 320, "px": x, "seen": x, "vol": vol, "fear": -.01}, ""

    async def run(st, now):
        return {"n": 60, "sum": 100.0, "to": DAY}
    RG.read, RG._run, RP.tired = read, run, lambda r: False
    keep, RG.real = RG.real, (lambda st: True) if real else RG.real
    try:
        while NOW[0] < clock[1] + dt.timedelta(minutes=5):
            if RG.due(st, NOW[0], clock):
                if real:                                                # القرارُ بحدّه كما في التجريبيّ، والرفعُ وحدَه ما يُمتحن
                    RG.real = keep if not st.get("rng_q") else (lambda st: True)
                asyncio.run(RG.step(st, NOW[0], clock))
            for b in (BX, FA, GO, BG, BU, SI):
                asyncio.run(b.tick())
            NOW[0] = NOW[0].replace(second=0, microsecond=0) + dt.timedelta(minutes=1)
            M.step()
    finally:
        RG.real = keep
    return M, {b: [r for r in m.load()["rows"] if r["date"] == DAY] for b, m in (("exam", BX), ("goal", GO), ("big", BG), ("buy", BU), ("one", SI))}, st


FAR = .325                                                                  # أبعدُ ما يعلو به حدُّ الأمر سعرَ السوق عند الوسيط: قالها في ثلاثة أوامر (0.61 · 0.56 · 0.58 وحدودُها 0.935 · 0.885 · 0.905)
took = lambda M: {f["ref"] for f in M.fills}                                # noqa: E731
sent = lambda M, p: [x for x in M.log if x[0] == "أُرسل" and x[1].startswith(p)]      # noqa: E731
PLANS = "goal", "big", "buy"
refused, seen = [], []


def go(**kw):
    M, R, st = night(**kw)
    refused.extend((kw, x) for x in M.log if x[0] == "رُدّ")
    seen.append(R["exam"])
    return M, R, st


# ١ أمرٌ واقفٌ لأنّ السوق فوق حدّه
stuck, missed, blocked = 0, [], []
for vol, px, extra in itertools.product((8.0, 11.0), (7431.0, 7434.5, 7438.0), (.01, .03)):
    M, R, st = go(vol=vol, px=px, extra=extra)
    stuck += (off := [r["k"] for r in R["exam"] if r["state"] == "missed" and r["err"] is None]) != []
    missed += [(vol, px, extra, b, r["err"]) for b in PLANS for r in R[b] if r["state"] != "held"] + [(vol, px, extra, b) for b in PLANS if not R[b]]
    blocked += [(vol, px, extra, r["k"]) for r in R["exam"] if r["err"] == SS.BUSY]
check(stuck >= 4 and not missed and not blocked, "١ أمرُ امتحانٍ وقف فوق حدّه لا يمنع أمرَ خطّةٍ ولا جارَه", f"ليالٍ وقف فيها {stuck} · {missed[:4]} · {blocked[:4]}" if missed or blocked or stuck < 4 else f"ليالٍ وقف فيها أمرٌ {stuck}")

# ٢ القفزة
missed, up = [], collections.Counter()
for vol, px, (jump, rise) in itertools.product((8.0, 11.0, 15.0), (7431.0, 7438.0), ((8, 0), (8, 8), (4, 8), (0, 14), (8, -4))):
    M, R, st = go(vol=vol, px=px, extra=.02, jump=jump, rise=rise)
    missed += [(vol, px, jump, rise, b, r["err"]) for b in PLANS for r in R[b] if r["state"] != "held"]
    missed += [(vol, px, jump, rise, "صقر")] if not any(x.startswith("saqr:main") for x in took(M)) else []
    up.update(x[1].split(":")[1] for x in M.log if x[0] == "رُفع")
check(not missed and up["main"] and up["goal"] and up["big"] and not up["test"], "٢ قفز المؤشّرُ بعد قراءته فاشترى كلُّ دفترٍ ليلتَه، ولم يُرفع حدُّ أمر امتحان", missed[:5] or dict(up))

# ٣ حدودُ الرفع
g, x = {"k": 741, "w": 1, "qty": 2, "cap": .85}, lambda px: {"px": px, "vol": 11.0}      # noqa: E731
same = [SS.chase(g, None, 250), SS.chase(g, {"px": None, "vol": 11.0}, 250), SS.chase(g, x(7400.0), 250), SS.chase(g, x(7440.0), 250) >= .85]
rich, poor = SS.chase(g, x(7452.0), 250.0), SS.chase(g, x(7452.0), 182.0)
M, R, st = go(vol=11.0, px=7431.0, extra=.02, jump=8, real=True)
check(same == [.85, .85, .85, True] and rich > poor >= .85 and 2 * (100 * poor + SS.FEE) <= 182 and not any(x[0] == "رُفع" and x[1].startswith("saqr:main") for x in M.log),
      "٣ لا يُخفَض الحدُّ ولا يجاوز النقد، وبلا قراءةٍ كما هو، والأساسيُّ لا يُرفع", [same, rich, poor])

# ٤ الامتحانُ كما هو
M, R, st = go(vol=8.0, px=7431.0, extra=.01, strong=False)
e, order = R["exam"], [x[1] for x in sent(M, "saqr:test")]
span = (sent(M, "saqr:test")[-1][2] - sent(M, "saqr:test")[0][2]).total_seconds()
last = [r["ref"] for r in e if r.get("last")]
o = RG.one(7431.0, 8.0, down=RG.HOT_DOWN)["k"]
M2, R2, _ = go(vol=8.0, px=7431.0, extra=.01)
big = next(t for a, ref, t, _ in M2.log if a == "أُرسل" and ref.startswith("saqr:big"))
late = [t for a, ref, t, _ in M2.log if a == "أُرسل" and ref in last]
check([r["k"] for r in e] == [o + d for _, d in BX.WAYS[:BX.NIGHT]] and all(r["cap"] == min(BX.LIMIT, round(r["est"] + BX.ROOM, 2)) for s in seen for r in s) and {len(s) for s in seen} == {BX.NIGHT} and all(r["qty"] == 1 for s in seen for r in s)
      and len(order) == BX.NIGHT and span < 90 and last and order[-len(last):] == last and all(t > big for t in late)
      and not any(R[b] for b in PLANS), "٤ عقودُ الامتحان وعددُها وحدُّها كما كانت، والذي قد لا يُنفَّذ آخرُها، وليلةَ الإشارة بعد أوامر الخطط", [round(span), last, [str(t)[11:19] for t in [big, *late]]])

# ٦
end = T.us_clock(dt.datetime(2026, 12, 29, 17, 0, tzinfo=UTC))[1]
when = []
for m, r in ((M, R), (M2, R2)):
    early = {x["ref"] for x in r["one"] if x["early"]}                      # ‏D1231: اثنان خرجا قبل دقائق الخطط
    mine, rest = [x for x in sent(m, "saqr:one") if x[1] not in early], [x for x in m.log if x[0] == "أُرسل" and not x[1].startswith("saqr:one") and x[1] not in {e["ref"] for e in r["exam"] if e.get("last")}]      # وما قد لا يُنفَّذ من الامتحان دورُه بعدها
    when.append((len(r["one"]) - len(early), len(mine), {x["state"] for x in r["one"]}, all(x[2] > y[2] for x in mine for y in rest), max(x[2] for x in mine) < end - dt.timedelta(minutes=1), len(rest)))
check(all(n == k >= 1 and st == {"held"} and last and soon for n, k, st, last, soon, _ in when) and when[1][5] > when[0][5] >= BX.NIGHT - 2, "٦ العقودُ المفردةُ آخرُ ما يُرسل، وكلُّها نُفّذ قبل الإغلاق بدقيقة — ليلةَ الإشارة وغيرِها", when)

# ٥ ومعها ليلةٌ كليلة 2026-12-29: من التسعة عقودٌ رخيصةٌ بعيدةٌ عن الحدّ الأعلى
cheap = [r["est"] for px, vol in itertools.product((7353.0, 7358.0), (9.0, 11.0)) for r in go(vol=vol, px=px, extra=.04, strong=False)[1]["exam"] if r["est"] < .6]
check(len(cheap) >= 4 and all(r["state"] == "held" for s in seen[-4:] for r in s if r["est"] < .6), "٥ والرخيصُ من عقود الامتحان يُنفَّذ ولا يُسقطه الوسيط", cheap[:6])
check(not refused, "٥ لا أمرَ رفضه الوسيطُ لجهتين على عقدٍ ولا ردّته البوّابةُ لحدودها", refused[:3] or f"{len(seen)} ليلة")
print("\nالنتيجة:", "فيه ما يُصلَح ✖" if fail else "نظيف ✔")
sys.exit(int(fail))

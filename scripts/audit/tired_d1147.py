#!/usr/bin/env python3
"""‏D1147 · ‏H142 — ليلةُ القوّة تتوقّف متى خسرت آخرُ ستّين أمراً حُسمت: ففي 2003–2007 نزلت 60٪ من المحافظ البادئة بـ250$ دون 95$، وبهذا الحدّ لم تنزل واحدة.

  ١ المجموعُ بقاعدة صقر نفسِها: حدُّها وثمنُها وعمولتُها   ٢ ولا يرى ما لم يُحسم قبل اليوم   ٣ خاسرةٌ ⇐ لا أمرَ ويُقال السبب، ورابحةٌ ⇐ الأمرُ كما كان
  ٤ وقراءةٌ لم تصل ⇐ آخرُ ما قُرئ في شهر، وإلا فلا شراء   ٥ وناقصُ مؤشّرٍ لا يُحكم به   ٦ والقاعدةُ نفسُها على تاريخ السوق   ٧ وفي الحساب الأساسيّ كذلك
"""
import asyncio
import copy
import datetime as dt
import os
import re
import sys
import tempfile
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d1147_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
for k in ("IBKR_MODE", "IBKR_READONLY", "IBKR_LIVE_ORDERS"):
    os.environ.pop(k, None)
from app.core.config import settings               # noqa: E402
from app.services import broker_ibkr as BK          # noqa: E402
from app.services import market_data as MD          # noqa: E402
from app.services import saqr_range as RG           # noqa: E402
from app.services import saqr_replay as RP          # noqa: E402
from app.services import saqr_spread as SS          # noqa: E402
from app.services import saqr_trader as T           # noqa: E402

NY, UTC = ZoneInfo("America/New_York"), dt.timezone.utc
settings.IBKR_BRIDGE_TOKEN = "t0k"
T.save = lambda st: None
PAST, fail = RP.past, 0


def check(ok, label, detail=""):
    global fail
    fail |= not ok
    print(f"{'PASS' if ok else 'FAIL'} {label}{' — ' + str(detail)[:500] if detail != '' and not ok else ''}")


def world(drop: float, until="2026-12-21") -> dict:
    """سوقٌ يصعد جلستين ثمّ يتحرّك في الثالثة بقدر ‏drop: ففي كلّ دورةٍ ليلتا قوّة، تتبع ثانيتَهما الحركةُ المختارة."""
    data, x, d, i = {RG.IDX: {}, RG.VOL: {}, RG.FEAR: {}}, 5000.0, dt.date(2025, 1, 2), 0
    while d.isoformat() <= until:
        if T.us_clock(dt.datetime.combine(d, dt.time(12), UTC)):
            x *= 1 + (.006 if i % 3 else drop)
            data[RG.IDX][d.isoformat()], data[RG.VOL][d.isoformat()], data[RG.FEAR][d.isoformat()] = round(x, 2), 12.0, 16.0
            i += 1
        d += dt.timedelta(days=1)
    return data


GOOD, BAD, DAY = world(.001), world(-.0105), "2026-12-22"
good, bad = RP.lately(GOOD, DAY), RP.lately(BAD, DAY)

# ١ الحسابُ باليد
days, want = sorted(BAD[RG.IDX]), []
px = [BAD[RG.IDX][x] for x in days]
for i in range(RG.SMA_N, len(days) - 1):
    if px[i] >= max(px[i - 19:i]) and px[i] > sum(px[i - 199:i]) / 199:
        g = SS.choose(100.0, 100.0, px[i], 12.0)[0]
        up = min(1.0, max(0.0, px[i + 1] / 10 - (g["k"] - 1)))
        want.append(100 * up - 100 * RP.ask(px[i] / 10, g["k"], 12.0, "C", g["w"]) - SS.FEE)
        assert g["w"] == 1
check(good["n"] == bad["n"] == RP.LAST == 60 and abs(bad["sum"] - sum(want[-60:])) < .01 and bad["won"] == sum(x > 0 for x in want[-60:]) and good["sum"] > 0 > bad["sum"] and RP.tired(bad) and not RP.tired(good)
      and not RP.tired({"n": 59, "sum": -500.0}) and not RP.tired(None) and RP.tired({"n": 60, "sum": 0.0}), "١ مجموعُ ستّين أمراً بحدّ صقر وثمنه وعمولته كما يُحسب باليد، وما دون الستّين لا يُحكم به", [good, bad, sum(want[-60:])])

# ٢ لا نظرَ إلى الغد
pg = [GOOD[RG.IDX][x] for x in days]
nxt = days[[i for i in range(RG.SMA_N, len(days)) if RG.strong(pg[i - RG.SMA_N:i], pg[i])][-3] + 1]
late = copy.deepcopy(GOOD)
for s in late:
    for x in late[s]:
        if x >= nxt:
            late[s][x] = round(late[s][x] * .8, 2)
a, b, c = RP.lately(GOOD, nxt), RP.lately(late, nxt), RP.lately(late, days[days.index(nxt) + 1])
check(a == b and c["won"] < RP.lately(GOOD, days[days.index(nxt) + 1])["won"], "٢ أمرٌ يُحسم مساءَ اليوم لا يدخل حكمَ اليوم، ويدخل حكمَ الغد", [a, b, c])


# ٣ الليلة
class Account:
    def __init__(self):
        self.log = []

    async def place(self, o):
        self.log.append(o)
        return {"ref": o["ref"], "status": "Submitted", "again": False}, None

    async def cancel(self, prefix):
        return {"cancelled": 1}, None

    async def snapshot(self):
        return {"paper": True, "account": "DU•••67", "orders": [], "fills": [], "history": [], "summary": {}, "positions": []}, None


CL, BOX = [6000 + i * 5.0 for i in range(260)], {}


async def rd(_now, end=None):
    return {"closes": list(CL), "px": 7310.0, "seen": 7310.0, "vol": 12.0, "fear": None}, ""


async def past(_now):
    if isinstance(BOX["run"], Exception):
        raise BOX["run"]
    return copy.deepcopy(BOX["run"])

RG.read, RP.past = rd, past


def night(run, old=None, mins=(55, 56, 57, 58)):
    A, st = Account(), T.fresh(250.0, True, "us")
    BK.place, BK.cancel, BK.snapshot = A.place, A.cancel, A.snapshot
    st["settings"] = {"dip": True, "rng": True}
    if old:
        st["rng_run"] = old
    BOX["run"] = run
    for m in mins:
        now = dt.datetime(2026, 12, 22, 15, m, tzinfo=NY)
        T._now = lambda now=now: now.astimezone(UTC)
        clock = T.us_clock(now)
        if RG.due(st, now, clock):
            asyncio.run(RG.step(st, now.astimezone(UTC), clock))
    return A.log, st, [x["msg"] if "msg" in x else str(x) for x in st["log"]]


sent, st, _ = night(good)
stop, st2, said = night(bad)
m2 = st2["rng_meta"]
check(len(sent) == 1 and sent[0]["sec"] == "SPR" and st["rng_run"] == good and not stop and m2["do"] == "tired" and m2["done"] and st2["cash"] == 250.0 and not st2.get("rng_q") and "خسرت آخر 60 أمراً" in m2["why"] and not re.search(r"[A-Za-z]{3,}", m2["why"])
      and sum("خسرت آخر 60" in x for x in said) == 1, "٣ خسرت آخرُ ستّين أمراً ⇐ لا أمرَ إلى الوسيط، ويُقال السببُ مرّةً واحدة — ورابحةٌ ⇐ أمرُ الليلة كما كان", [len(sent), len(stop), m2, said])

# ٤ قراءةٌ لم تصل
none, s0, l0 = night(None)
wait, s1, _ = night(None, mins=(55,))
boom, s2, _ = night(TimeoutError(), old={**good, "to": "2026-12-10"})
stale, s3, _ = night(None, old={**good, "to": "2026-11-01"})
hold, s4, _ = night(None, old={**bad, "to": "2026-12-10"})
check(not none and s0["rng_meta"]["do"] == "failed" and sum("لم تصل نتيجة آخر أوامر" in x for x in l0) == 1 and not wait and not s1["rng_meta"].get("done") and len(boom) == 1 and not stale and s3["rng_meta"]["do"] == "failed" and not hold and s4["rng_meta"]["do"] == "tired",
      "٤ لم تصل القراءة ⇐ تُعاد في الدقيقة التالية وبآخر ما قُرئ في شهر، وإلا فلا شراء", [len(none), s0["rng_meta"], len(boom), len(stale), s4["rng_meta"].get("do")])


# ٥ القراءةُ نفسُها
async def bars(sym, tf):
    if sym == BOX.get("gone"):
        raise TimeoutError
    return [{"date": x, "close": v} for x, v in BAD[sym].items()]

KEEP, MD.market_service.get_bars = MD.market_service.get_bars, bars
when = dt.datetime(2026, 12, 22, 20, 55, tzinfo=UTC)
full, holes = asyncio.run(PAST(when)), []
for s in (RG.IDX, RG.VOL, RG.FEAR):
    BOX["gone"] = s
    holes.append(asyncio.run(PAST(when)))
BOX["gone"] = None
short = {s: {x: v for x, v in y.items() if x >= "2025-11-01"} for s, y in BAD.items()}
keep_bad, BAD = BAD, short
few = asyncio.run(PAST(when))
BAD = keep_bad
MD.market_service.get_bars = KEEP
check(full == bad and holes == [None] * 3 and few is None, "٥ من التاريخ اليوميّ لثلاثة مؤشّرات، وما غاب أحدُها أو قصُر تاريخُه لا يُحكم به", [full, holes, few])

# ٦ تاريخُ السوق
got = {}
for nm, w in (("رابح", GOOD), ("خاسر", BAD)):
    data = {**copy.deepcopy(w), **{f: {x: v / (10 if f in ("QQQ", "SPY") else 100) for x, v in w[RG.IDX].items()} for f in RP.FUNDS}}
    h = T.fresh(250.0, True, "lab")
    h["settings"] = {**T.LAB_START, "dip": False}
    T._now = lambda: dt.datetime(2026, 12, 22, 23, 0, tzinfo=UTC)
    RP._dip, keep = (lambda *_a: False), RP._dip
    RP.walk(h, data, "2026-12-01")
    RP._dip = keep
    got[nm] = len([x for x in [*h["closed"], *h["positions"]] if x.get("rng")])
check(got["رابح"] >= 5 and got["خاسر"] == 0, "٦ والقاعدةُ نفسُها حين تمشي المحفظةُ على تاريخ السوق", got)

# ٧ الموضعُ والواجهة
src = (ROOT / "backend/app/services/saqr_range.py").read_text()
body = src[src.index("async def decide("):src.index("def order(q")]
ui = (ROOT / "frontend/src/components/saqr/saqr.ts").read_text()
check(0 < body.index("RP.tired(run)") < body.index("if real(st) and not BM.mismatch(st)") < body.index("_send(st, meta, q)") and '"tired"' in ui, "٧ والحكمُ قبل المال في كلّ محفظة — ومنها الحسابُ الأساسيّ — وحالُه معروفةٌ في الواجهة")
print("\nالنتيجة:", "نظيف ✔" if not fail else "عطب ✖")
sys.exit(int(fail))

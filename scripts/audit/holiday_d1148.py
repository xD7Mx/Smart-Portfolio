#!/usr/bin/env python3
"""‏D1148 · ‏H143 — لا شراءَ لليلة القوّة قبل عطلةٍ طويلة (أربعةُ أيّامٍ فأكثر إلى الجلسة القادمة): كُسر حدُّها في 34٪ من هذه الليالي منذ 1990 مقابل 26٪ في غيرها.

  ١ أيُّ ليلةٍ طويلة   ٢ في مسائها لا أمرَ ولا قراءةَ ويُقال السببُ مرّة، وقبلها وبعدها الأمرُ كما كان   ٣ ومستوى الجلسة القادمة يقول إنّها تُترك — وما حُفظ قبل ‏D1148 يُعاد حسابُه
  ٤ ولا تدخل هذه الليالي حكمَ آخر ستّين أمراً (‏D1147) ولا محفظةً على تاريخ السوق   ٥ والامتحانُ على الحساب التجريبيّ يشتري فيها ليُقرأ ثمنُها
"""
import asyncio
import datetime as dt
import inspect
import os
import sys
import tempfile
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d1148_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
for k in ("IBKR_MODE", "IBKR_READONLY", "IBKR_LIVE_ORDERS"):
    os.environ.pop(k, None)
from app.core.config import settings               # noqa: E402
from app.services import broker_drill_idx as DI      # noqa: E402
from app.services import broker_ibkr as BK          # noqa: E402
from app.services import market_data as MD          # noqa: E402
from app.services import saqr_range as RG           # noqa: E402
from app.services import saqr_replay as RP          # noqa: E402
from app.services import saqr_trader as T           # noqa: E402

NY, UTC = ZoneInfo("America/New_York"), dt.timezone.utc
settings.IBKR_BRIDGE_TOKEN = "t0k"
T.save = lambda st: None
fail, reads = 0, []


def check(ok, label, detail=""):
    global fail
    fail |= not ok
    print(f"{'PASS' if ok else 'FAIL'} {label}{' — ' + str(detail)[:500] if not ok else ''}")


# ١
days = {("2026-12-24", "2026-12-28"): True, ("2026-12-31", "2027-01-04"): True, ("2027-01-15", "2027-01-19"): True, ("2026-12-18", "2026-12-21"): False, ("2026-12-22", "2026-12-23"): False, ("2026-11-25", "2026-11-27"): False}
check(all(RG.far(a, b) is v for (a, b), v in days.items()), "١ ليلةُ الميلاد ورأسِ السنة وعطلةُ الاثنين طويلة، ونهايةُ الأسبوع ويومُ الشكر ليسا منها", {k: RG.far(*k) for k in days})


# ٢ المساء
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


CL = [6000 + i * 5.0 for i in range(260)]


async def rd(_now, end=None):
    reads.append(1)
    return {"closes": list(CL), "px": 7310.0, "seen": 7310.0, "vol": 12.0, "fear": None}, ""


async def past(_now):
    return {"n": 60, "sum": 257.0, "won": 50, "to": "2026-12-22"}

READ, RG.read, RP.past = RG.read, rd, past


def night(day):
    A, st = Account(), T.fresh(250.0, True, "us")
    BK.place, BK.cancel, BK.snapshot = A.place, A.cancel, A.snapshot
    st["settings"] = {"dip": True, "rng": True}
    end = T.us_clock(dt.datetime(2026, 12, day, 12, tzinfo=NY))[1]
    del reads[:]
    for m in (5, 4, 3, 2):
        now = end - dt.timedelta(minutes=m)
        T._now = lambda now=now: now.astimezone(UTC)
        clock = T.us_clock(now)
        if RG.due(st, now, clock):
            asyncio.run(RG.step(st, now.astimezone(UTC), clock))
    return A.log, st, end


a, sa, ea = night(24)
seen = len(reads)
b, sb, _ = night(23)
c, sc, _ = night(28)
m = sa["rng_meta"]
check(not a and not seen and ea.hour == 13 and m["do"] == "holiday" and m["done"] and m["why"] == "الجلسة القادمة بعد عطلة طويلة: لا شراء اليوم." and sa["cash"] == 250.0 and not sa.get("rng_q") and sum("عطلة طويلة" in x["text"] for x in sa["log"]) == 1
      and [x["expiry"] for x in b + c] == ["20261224", "20261229"], "٢ مساءَ 24 ديسمبر (إغلاقٌ مبكّر) لا أمرَ، ويُقال السببُ مرّةً واحدة — ومساءَ 23 و28 أمرُ الليلة كما كان", [a, seen, m, len(b), len(c)])


# ٣ الجلسةُ القادمة
async def bars(sym, tf):
    d, out, x = dt.date(2025, 6, 2), [], 6000.0
    while d <= dt.date(2026, 12, 28):
        if T.us_clock(dt.datetime.combine(d, dt.time(12), UTC)):
            x += 3
            out.append({"date": d.isoformat(), "close": x})
        d += dt.timedelta(days=1)
    return out


async def close(day, end, now):
    return next(x["close"] for x in await bars("", "") if x["date"] == day)

KEEP, RG.close_of, MD.market_service.get_bars = MD.market_service.get_bars, close, bars
lv = {d: asyncio.run(RG.levels(dt.datetime(2026, 12, d, 23, 0, tzinfo=UTC))) for d in (22, 23, 24, 28)}
MD.market_service.get_bars = KEEP
st = T.fresh(250.0, True, "us")
st["settings"] = {"dip": True, "rng": True}
when, due = dt.datetime(2026, 12, 23, 23, 0, tzinfo=UTC), []
for n in (lv[23], {k: v for k, v in lv[23].items() if k != "skip"}, lv[22], None):
    st["rng_meta"] = {"date": "2026-12-23", "next": n}
    due.append(RG.levels_due(st, when))
check({d: (x["date"], x["skip"]) for d, x in lv.items()} == {22: ("2026-12-23", False), 23: ("2026-12-24", True), 24: ("2026-12-28", False), 28: ("2026-12-29", False)} and due == [False, True, True, True],
      "٣ مستوى جلسة 24 ديسمبر موسومٌ بأنّ ليلتَها تُترك، وما بعدها كالمعتاد، وما حُفظ بلا وسمٍ يُعاد حسابُه مرّةً واحدة", [lv, due])

# ٤ التاريخ
data, x, d, i = {s: {} for s in RP.SYMS}, 5000.0, dt.date(2025, 1, 2), 0
while d <= dt.date(2026, 12, 28):
    if T.us_clock(dt.datetime.combine(d, dt.time(12), UTC)):
        x *= 1.001
        for s in RP.SYMS:
            data[s][d.isoformat()] = 12.0 if s == RG.VOL else 16.0 if s == RG.FEAR else round(x, 2) if s == RG.IDX else round(x / 10, 2)
    d += dt.timedelta(days=1)
T._now = lambda: dt.datetime(2026, 12, 28, 23, 0, tzinfo=UTC)
h = T.fresh(250.0, True, "lab")
h["settings"] = {**T.LAB_START, "dip": False}
RP._dip, keep = (lambda *_a: False), RP._dip
RP.walk(h, data, "2026-10-01")
RP._dip = keep
bought = sorted({p["opened"][:10] for p in [*h["closed"], *h["positions"]] if p.get("rng")})
ds = sorted(data[RG.IDX])
long_ = [a for a, b in zip(ds, ds[1:]) if RG.far(a, b)]
full, RG.LONG_D = RP.lately(data, "2026-12-29", 9999)["n"], 99
every = RP.lately(data, "2026-12-29", 9999)["n"]
RG.LONG_D = 4
inside = [a for a, b in zip(ds, ds[1:]) if RG.far(a, b) and ds.index(a) >= RG.SMA_N]
check(len(bought) > 40 and "2026-12-24" not in bought and "2026-12-23" in bought and not set(bought) & set(long_) and every - full == len(inside) >= 5, "٤ لا تُشترى على تاريخ السوق ولا تدخل حكمَ آخر الأوامر", [len(bought), every, full, inside])

# ٥
check("far(" not in inspect.getsource(DI), "٥ والامتحانُ على الحساب التجريبيّ يشتري فيها — فيُقرأ ثمنُها الحقيقيّ")
print("\nالنتيجة:", "نظيف ✔" if not fail else "عطب ✖")
sys.exit(int(fail))

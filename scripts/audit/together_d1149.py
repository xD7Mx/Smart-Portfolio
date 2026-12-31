#!/usr/bin/env python3
"""‏D1149 · ‏H146 — المالك 2026-12-24: «المعيارُ مظلّةٌ وأسفلها جميعُ ما يؤدّي إليه ولو كانت عدّةَ صفقات»: ليلةُ القوّة تعمل بما بقي من النقد ومركزُ الارتداد قائم.

  ١ سهمٌ واحدٌ من الارتداد لا يمنع أمرَ الليلة، وثمنُه من النقد الباقي وحده   ٢ وثمنُ ما بيع اليومَ لا يُشترى به قبل الغد
  ٣ وأمرُ شراءٍ للارتداد في المزاد يمنعه، وأمرُ البيع لا يمنعه   ٤ وعلى تاريخ السوق كما في الحيّ
"""
import asyncio
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d1149_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
for k in ("IBKR_MODE", "IBKR_READONLY", "IBKR_LIVE_ORDERS"):
    os.environ.pop(k, None)
from app.core.config import settings               # noqa: E402
from app.services import broker_ibkr as BK          # noqa: E402
from app.services import saqr_rebound as RB         # noqa: E402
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

RG.read, RP.past = rd, past


def night(**edit):
    A, st = Account(), T.fresh(250.0, True, "us")
    BK.place, BK.cancel, BK.snapshot = A.place, A.cancel, A.snapshot
    st["settings"] = {"dip": True, "rng": True, "guard": False}   # ‏D1261: المسارُ بقاعدته وحدها — وإدارةُ المخاطر عليه في guard_d1261
    st.update(edit)
    end = T.us_clock(dt.datetime(2026, 12, 22, 12, tzinfo=NY))[1]
    for m in (5, 4, 3, 2):
        now = end - dt.timedelta(minutes=m)
        T._now = lambda now=now: now.astimezone(UTC)
        clock = T.us_clock(now)
        if RG.due(st, now, clock):
            asyncio.run(RG.step(st, now.astimezone(UTC), clock))
    return A.log, st, sum(100 * x["lmt"] * x["qty"] + RG._pair().FEE * x["qty"] for x in A.log if x.get("side") == "BUY")


HELD = {"id": "x", "dip": True, "kind": "stock", "symbol": "TQQQ", "qty": 1, "bid": 54.0, "ask": 54.0, "S": 54.0, "entry_px": 54.0, "cost": 54.4, "mode": "calm", "idx": "QQQ", "n": 1, "plan": 250.0,
        "spent": 54.0, "last": 700.0, "opened": "2026-12-21T21:00:00+00:00"}
SOLD = {**HELD, "proceeds": 160.0, "closed": dt.datetime(2026, 12, 22, 16, 0, tzinfo=NY).isoformat(), "pl": 5.0}

# ١
free, _, c0 = night()
a, sa, ca = night(cash=195.6, positions=[dict(HELD)])
none, sn, _ = night(cash=20.0, positions=[dict(HELD)])
check(len(free) == len(a) == 1 and 0 < ca <= RG.SPEND * 195.6 and sa["rng_meta"]["do"] == "order" and not none and sn["rng_meta"]["do"] == "small",
      "١ مع سهمٍ واحدٍ من الارتداد يخرج أمرُ الليلة من النقد الباقي، ومتى أخذ الارتدادُ النقدَ فلا أمر", [len(free), len(a), ca, sa["rng_meta"].get("why"), sn["rng_meta"].get("why")])

# ٢
b, sb, cb = night(cash=250.0, closed=[dict(SOLD)])
b2, sb2, _ = night(cash=170.0, closed=[dict(SOLD)])
b3, _, c3 = night(cash=170.0, closed=[{**SOLD, "closed": "2026-12-21T21:00:00+00:00"}])
check(RG.unsettled({"closed": [SOLD]}, "2026-12-22") == 160.0 and RG.unsettled({"closed": [SOLD]}, "2026-12-23") == 0 and cb <= RG.SPEND * 90 and not b2 and sb2["rng_meta"]["do"] == "small" and len(b3) == 1,
      "٢ ثمنُ ما بيع اليومَ (160$) لا يدخل نقدَ الليلة، ويدخل في الغد", [cb, sb["rng_meta"].get("why"), sb2["rng_meta"].get("why"), len(b3)])

# ٣
buy, sq, _ = night(cash=195.6, dip_q={"ref": "r", "side": "BUY"})
sell, ss, _ = night(cash=195.6, positions=[dict(HELD)], dip_q={"ref": "r", "side": "SELL"})
check(not buy and sq["rng_meta"]["do"] == "busy" and "الارتداد" in sq["rng_meta"]["why"] and len(sell) == 1, "٣ أمرُ شراءٍ للارتداد في المزاد يحجز مالَه فلا أمرَ لليلة، وأمرُ البيع لا يمنعها", [sq["rng_meta"].get("why"), ss["rng_meta"].get("why")])

# ٤
data, x, d, i = {s: {} for s in RP.SYMS}, 5000.0, dt.date(2025, 1, 2), 0
while d <= dt.date(2026, 12, 21):
    if T.us_clock(dt.datetime.combine(d, dt.time(12), UTC)):
        i, x = i + 1, x * 1.001
        for s in RP.SYMS:
            data[s][d.isoformat()] = 12.0 if s == RG.VOL else 16.0 if s == RG.FEAR else round(x, 2) if s == RG.IDX else round(x / (100 if s in ("TQQQ", "UPRO") else 10), 2)
    d += dt.timedelta(days=1)
days = sorted(data[RG.IDX])
low = days[-30:-26]                                                 # ‏QQQ يهبط أربعةَ أيّامٍ وS&P 500 عند قمّته: مركزُ ارتدادٍ وليلةُ قوّةٍ معاً
for k, day in enumerate(low, 1):
    data["QQQ"][day] = round(data["QQQ"][day] * (1 - .004 * k), 2)
T._now = lambda: dt.datetime(2026, 12, 21, 23, 0, tzinfo=UTC)
h = T.fresh(250.0, True, "lab")
h["settings"] = {**T.LAB_START, "dip": True}
RP.walk(h, data, days[-40])
allp = [*h["closed"], *h["positions"]]
dips = [p for p in allp if p.get("dip")]
own = [(p["opened"][:10], (p.get("closed") or "9999")[:10]) for p in dips]
both = [p["opened"][:10] for p in allp if p.get("rng") and any(a_ < p["opened"][:10] <= z_ for a_, z_ in own)]
new = [p["opened"][:10] for p in allp if p.get("rng") and any(a_ == p["opened"][:10] for a_, _ in own)]
check(dips and both and not new and all(e[1] > 0 for e in h["equity"]) and h["cash"] >= 0, "٤ على تاريخ السوق: أمرُ الليلة يعمل ومركزُ الارتداد قائم، ولا يُشترى الاثنان في مساءٍ واحد", [own, both, new, h["cash"]])

T._now = lambda: dt.datetime.now(UTC)
sys.exit(1 if fail else 0)

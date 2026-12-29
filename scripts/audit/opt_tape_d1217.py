#!/usr/bin/env python3
"""حارسُ D1217 — سجلُّ أسعار العقود القصيرة داخل الجلسة (المالك 2026-12-29: «انتبه للنقطة أن تجعل الاختبار واقعي وحقيقي ومنطقي»).

بسلاسلَ وهميّةٍ لا بالشبكة:

  ١ دورةُ المسح تحفظ ما قرأته: الانتهاءان لكلّ رمز، وبعدد الطلبات نفسِه لا يزيد
  ٢ السطرُ ما قُرئ حرفاً: درجاتٌ حول السعر بحدّها، والعقودُ القائمةُ مرّةً في اليوم، وما لا عرضَ له لا يُسجَّل
  ٣ المسحُ الواسع بستّ درجاتٍ لانتهاءٍ واحد
  ٤ عطلُ السجلّ لا يُسقط المسحَ ولا التنبيهات
  ٥ قراءةُ الإغلاق لا تعمل بلا قراءةٍ في آخر ساعة (عطلةٌ أو نصفُ يوم)، وصناديقُ المؤشّر أربعةُ انتهاءات، وبلا حصّةٍ لا طلب
  ٦ موعدا القراءتين بتوقيت نيويورك، والافتتاحيّةُ لا تعمل والسوقُ مغلق
  ٧ الأقدمُ من المدّة يُحذف، وملفُّ اليوم يُلحق به ولا يُستبدل

    python3 scripts/audit/opt_tape_d1217.py
"""
import asyncio
import datetime as dt
import os
import re
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d1217_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
from app.services import opt_tape as OT            # noqa: E402
from app.services import options_chain as OC       # noqa: E402
from app.services import uoa as U                  # noqa: E402

fail = 0


def check(ok, title, seen=""):
    global fail
    if not ok:
        fail += 1
    print(("  ✔ " if ok else "  ✖ ") + title + ("" if ok else f" — {seen}"))


CALLS = []
S0 = {"NVDA": 142.0, "SPY": 730.0, "AAPL": 250.0, "ZZZ": 20.0, "DEAD": 50.0}
STEP = {"NVDA": 1.0, "SPY": 1.0, "AAPL": 2.5, "ZZZ": 0.5, "DEAD": 1.0}
EXP = [{"t": 1000 + i, "date": f"2026-12-{29 + i}" if i < 3 else f"2027-01-0{i + 1}", "dte": i} for i in range(6)]


def rows(sym, side, t):
    s, st, out = S0[sym], STEP[sym], []
    for i in range(-60, 61):
        k = s + i * st
        if k <= 0:
            continue
        v = max((s - k) if side == "C" else (k - s), 0) + 1 + (t - 1000) * 0.1
        dead = sym == "DEAD"
        out.append({"contract": f"{sym}{side}{t}{i}", "strike": k, "bid": 0 if dead else round(v - 0.05, 2), "ask": 0 if dead else round(v + 0.05, 2), "last": v,
                    "volume": 10 + i % 7, "oi": 1000 + i})
    return out


async def chain(sym, t=None):
    CALLS.append((sym, t))
    t = t or EXP[0]["t"]
    return {"symbol": sym, "price": S0[sym], "expirations": EXP, "expiry": t, "calls": rows(sym, "C", t), "puts": rows(sym, "P", t)}


async def reg():
    return {}


OC.chain, U.regime_map, U.CORE = chain, reg, ["SPY", "NVDA", "AAPL", "DEAD"]
go = lambda x: asyncio.run(x)                       # noqa: E731
day = OT.today()

r = go(U.run())
L = list(OT.read(day))
want = sorted((s, EXP[i]["date"]) for s in ("SPY", "NVDA", "AAPL") for i in (0, 1))
check(sorted((x["s"], x["e"]) for x in L) == want and len(CALLS) == 8 and r["calls"] == 8, "١ دورةُ المسح تحفظ انتهاءَي كلّ رمزٍ بعدد الطلبات نفسِه", (len(L), len(CALLS), r))

nv = next(x for x in L if x["s"] == "NVDA" and x["e"] == EXP[1]["date"])
src = {x["strike"]: x for x in rows("NVDA", "C", 1001)}
put = {x["strike"]: x for x in rows("NVDA", "P", 1001)}
ks = [k[0] for k in nv["k"]]
same = all(k[1:7] == [src[k[0]]["bid"], src[k[0]]["ask"], src[k[0]]["volume"], put[k[0]]["bid"], put[k[0]]["ask"], put[k[0]]["volume"]] and k[7:] == [src[k[0]]["oi"], put[k[0]]["oi"]] for k in nv["k"])
sp = [k[0] for k in next(x for x in L if x["s"] == "SPY")["k"]]
check(same and ks == sorted(ks) and max(abs(k / 142 - 1) for k in ks) <= 0.10 and min(ks) == 128 and max(ks) == 156 and max(abs(k / 730 - 1) for k in sp) <= 0.025 and len(sp) == 37
      and nv["S"] == 142.0 and re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d", nv["t"]), "٢ السطرُ ما قُرئ حرفاً، ودرجاتُه حول السعر بحدّها", (ks[:3], ks[-3:], len(sp), nv["k"][0]))
go(U.run())
L2 = list(OT.read(day))
check(len(L2) == 12 and all(len(k) == 9 for x in L2[:6] for k in x["k"]) and all(len(k) == 7 for x in L2[6:] for k in x["k"]) and not any(x["s"] == "DEAD" for x in L2),
      "٢ العقودُ القائمةُ مرّةً في اليوم، والقراءةُ الثانيةُ تُلحق، وما لا عرضَ له لا يُسجَّل", (len(L2), [len(x["k"][0]) for x in L2]))
check(OT.line("NVDA", None, "2026-12-30", {"calls": rows("NVDA", "C", 1000)}) is None and OT.line("NVDA", 142.0, "2026-12-30", {}) is None, "٢ وبلا سعرٍ أو بلا سلسلةٍ لا سطر")

n0 = len(CALLS)
go(U.run(symbols=["ZZZ"], wide=True))
w = [x for x in OT.read(day) if x["s"] == "ZZZ"]
check(len(w) == 1 and len(w[0]["k"]) == 6 and len(CALLS) - n0 == 1, "٣ المسحُ الواسع بستّ درجاتٍ لانتهاءٍ واحدٍ وطلبٍ واحد", (len(w), len(CALLS) - n0))

keep_open, keep_line = OT.gzip.open, OT.line


def boom(*a, **k):
    raise OSError("disk")


OT.gzip.open = boom
a = go(U.run())
OT.gzip.open = keep_open
OT.line = boom
b = go(U.run())
OT.line = keep_line
check(a.get("calls") == 8 and b.get("calls") == 8 and U._JOB["on"] is False and "total" in a and "total" in b, "٤ عطلُ السجلّ لا يُسقط المسحَ ولا التنبيهات", (a, b))

f = OT.path(day)
os.utime(f, (time.time() - 2 * 3600,) * 2)
n0 = len(CALLS)
s1 = go(OT.sweep(True))
n1 = len(CALLS)
os.rename(f, f + ".x")
s2 = go(OT.sweep(True))
os.rename(f + ".x", f)
os.utime(f, None)
n2 = len(CALLS)
s3 = go(OT.sweep(True))
got = [x for x in OT.read(day)][-8:]
check("skip" in s1 and "skip" in s2 and n0 == n1 == n2 and s3 == {"lines": 8} and sum(x["s"] == "SPY" for x in got) == 4 and len(CALLS) - n2 == 10,
      "٥ قراءةُ الإغلاق تلزمها قراءةٌ في آخر ساعة، وصندوقُ المؤشّر أربعةُ انتهاءات", (s1, s2, s3, len(CALLS) - n2))
keep_room = U.room
U.room = lambda n: 0
n3 = len(CALLS)
s4 = go(OT.sweep())
U.room = keep_room
check("skip" in s4 and len(CALLS) == n3, "٥ وبلا حصّةٍ لا طلب", s4)

sc = (ROOT / "backend/app/scheduler/scheduler.py").read_text(encoding="utf-8")
job = sc[sc.index("async def job_opt_tape("):sc.index("async def job_presession(")]
one = lambda i: next((x for x in sc.splitlines() if f'id="{i}"' in x), "")          # noqa: E731
check('hour=9, minute=52, timezone="America/New_York"' in one("opt_tape_open") and 'hour=16, minute=8, timezone="America/New_York"' in one("opt_tape_close") and "args=[True]" in one("opt_tape_close")
      and "US_TRADING_DAYS" in one("opt_tape_open") and 'if not closing and ((await sessions()).get("us") or {}).get("state") != "open":' in job, "٦ موعدا القراءتين بتوقيت نيويورك، والافتتاحيّةُ والسوقُ مفتوح", job[:200])

keep_days, OT.KEEP_DAYS = OT.KEEP_DAYS, 3
for x in ("2026-01-05", "2026-01-06", "2026-01-07"):
    OT.write(['{"s":"A"}'], dt.datetime.fromisoformat(x + "T18:00:00+00:00"))
left = OT.days()
OT.write(['{"s":"B"}'], dt.datetime(2026, 1, 8, 2, 0, tzinfo=dt.timezone.utc))      # الثانيةُ فجراً بالعالميّ هي مساءُ السابع في نيويورك
OT.KEEP_DAYS = keep_days
check(left == ["2026-01-06", "2026-01-07", day] and [x["s"] for x in OT.read("2026-01-07")] == ["A", "B"] and keep_days >= 250, "٧ الأقدمُ يُحذف، وملفُّ اليوم بتاريخ نيويورك يُلحق به", left)
sys.exit(1 if fail else 0)

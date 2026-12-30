#!/usr/bin/env python3
"""حارسُ ‏D1257 — ثمنُ العقد المحسوب لا يعدّ كلفةَ التمويل هبوطاً في السهم.

العروضُ متأخّرةٌ ربعَ ساعة، فيقرأ صقر سعرَ السهم ساعتَها من تساوي الكول والبوت ثمّ يحرّك العقدَ إلى سعره الآن. والتساوي يحمل كلفةَ التمويل
حتى التسوية (‏39 سنتاً على SPY في 2026-12-30)، فكان العقدُ يُحسب كأنّ السهم هبط بقدرها: الكولُ أرخصَ من سوقه فلا يُنفَّذ أمرُه، والبوتُ أغلى.

    python3 scripts/audit/carry_d1257.py
"""
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TMP = tempfile.mkdtemp()
os.environ["LASTGOOD_PATH"] = os.path.join(TMP, "lastgood.json")
os.environ["SP_STATE_DIR"] = os.path.join(TMP, "state")
sys.path.insert(0, str(ROOT / "backend"))
from app.services import saqr_day as DY  # noqa: E402
from app.services import saqr_trader as T  # noqa: E402

fail = 0


def check(ok, label, detail=""):
    global fail
    fail = fail or (0 if ok else 1)
    print(f"{'OK  ' if ok else 'FAIL'} {label}{'' if ok else f' — {detail}'}")


ts = lambda d: int(datetime.fromisoformat(d + "T00:00:00+00:00").timestamp())      # noqa: E731


def days(now: str, exp: str) -> float:
    T._now = lambda: datetime.fromisoformat(now).astimezone(timezone.utc)
    return round(DY.carry({"price": 360.0, "expiry": ts(exp)}) / DY.RATE, 6)


got = [days(f"2026-{a}T12:00:00-05:00", b) for a, b in (("12-28", "2026-12-29"), ("12-29", "2026-12-30"), ("12-30", "2026-12-31"), ("12-29", "2026-12-31"), ("12-10", "2026-12-11"), ("12-11", "2026-12-14"), ("12-30", "2026-12-30"))]
check(got == [1, 1, 4, 5, 3, 1, 0], "١ أيّامُ التسوية: يومٌ في وسط الأسبوع، وثلاثةٌ من الخميس إلى الجمعة، وأربعةٌ قبل عطلة رأس السنة، ولا شيءَ في يوم الانتهاء", got)
check(DY.carry({"price": 700.0}) == 0 and DY.carry({"price": None, "expiry": ts("2026-12-31")}) == 0, "١ب وسلسلةٌ بلا تاريخٍ أو بلا سعرٍ لا كلفةَ لها")


def chain(S_then: float, S_now: float, c: float, s: float) -> dict:
    row = lambda K, g: (lambda m: {"strike": float(K), "bid": round(m - .01, 3), "ask": round(m + .01, 3), "volume": 9000, "contract": "x"})(DY.worth(S_then + c, K, s, g))      # noqa: E731
    Ks = range(720, 737)
    return {"price": S_now, "expiry": ts("2026-12-31"), "calls": [row(K, 1) for K in Ks], "puts": [row(K, -1) for K in Ks]}


T._now = lambda: datetime.fromisoformat("2026-12-30T14:39:00-05:00").astimezone(timezone.utc)
s, c = .0072, 727.2 * DY.RATE * 4 / 360
for name, then, now in (("السهمُ ثابت", 727.2, 727.2), ("هبط", 728.4, 727.2), ("ارتفع", 726.1, 727.2)):
    ch, off = chain(then, now, c, s), []
    for K, g, side in ((729, 1, "calls"), (725, -1, "puts"), (727, 1, "calls"), (727, -1, "puts"), (712, -1, "puts")):
        r = next((x for x in ch[side] if x["strike"] == K), None)
        if r:
            off.append(round(DY.at_spot(ch, r, g)[1] - DY.worth(now + c, K, s, g) - .01, 3))
    check(off and max(map(abs, off)) <= .011, f"٢ {name}: عرضُ الكول والبوت كما يُسعّرهما السوقُ الآن", off)
RATE, DY.RATE = DY.RATE, 0.0
ch = chain(727.2, 727.2, c, s)
was = [round(DY.at_spot(ch, next(x for x in ch[k] if x["strike"] == K), g)[1] - DY.worth(727.2 + c, K, s, g) - .01, 2) for K, g, k in ((729, 1, "calls"), (725, -1, "puts"))]
DY.RATE = RATE
check(was[0] <= -.1 and was[1] >= .1, "٣ والعطبُ القديم يُرى إن أُسقطت: الكولُ أرخصُ من سوقه والبوتُ أغلى", was)

print("\nالنتيجة:", "✘ لم يجتز" if fail else "✔ سليم")
sys.exit(fail)

#!/usr/bin/env python3
"""حارسُ D1082 — التمويلُ لا يظهر ربحاً في منحنى صقر (المالك 2026-12-17 رفع المحفظةَ 195.35$ ⇐ 1,000$ من «قيمة المحفظة»:
فقفز المنحنى عموديّاً وصار أخضرَ وصافي الربح ‏−54.65$).

  ١ كلُّ نقطةٍ قبل التمويل تُرفع بقدره: أوّلُ المنحنى 250 + 804.65 = 1,054.65 (صافي المساهمات) وآخرُه 1,000 — فهو أحمرُ هابطٌ كصافي الربح
  ٢ النقاطُ بعد التمويل كما هي، والسحبُ (تمويلٌ سالب) يُخفض ما قبله بقدره
  ٣ بلا تمويلٍ فالمنحنى كما كان بايتاً ببايت — والدفترُ نفسُه لا يُمسّ (التعديلُ في العرض وحده)
"""
import copy
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d1082_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
from app.services import saqr_trader as T          # noqa: E402

fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}{' — ' + detail if detail else ''}")


# ١
st = T.fresh(250, True, "us")
st["cash"] = 195.35
st["equity"] = [["2026-12-15T15:00:00+00:00", 250.0], ["2026-12-16T15:00:00+00:00", 230.0], ["2026-12-16T20:00:00+00:00", 195.35]]
T.apply_settings(st, {"equity_to": 1000})
st["fundings"][-1]["at"] = "2026-12-17T14:00:00+00:00"           # وقتُ التمويل ثابتٌ في الحارس — لا يتبع ساعةَ التشغيل
st["equity"].append(["2026-12-17T15:00:00+00:00", 1000.0])
raw = copy.deepcopy(st["equity"])
T.save(st)
c = T.view("us")["equity_curve"]
check([p[1] for p in c] == [1054.65, 1034.65, 1000.0, 1000.0] and c[-1][1] == round(T.equity(T.load("us")), 2) and c[0][1] > c[-1][1],
      "١ ما قبل التمويل يُرفع بقدره (250 ⇐ 1,054.65 = صافي المساهمات) وآخرُه القيمةُ الآن 1,000 — المنحنى هابطٌ كصافي الربح ‏−54.65", str([p[1] for p in c]))

# ٢
fl = [{"at": "2026-12-16T00:00:00+00:00", "delta": 500.0}, {"at": "2026-12-17T00:00:00+00:00", "delta": -100.0}]
pts = [["2026-12-15T15:00:00+00:00", 100.0], ["2026-12-16T15:00:00+00:00", 600.0], ["2026-12-17T15:00:00+00:00", 500.0]]
check(T.net_curve(pts, fl) == [["2026-12-15T15:00:00+00:00", 500.0], ["2026-12-16T15:00:00+00:00", 500.0], ["2026-12-17T15:00:00+00:00", 500.0]],
      "٢ ما بعد التمويل كما هو، والسحبُ يُخفض ما قبله — منحنى بلا ربحٍ ولا خسارةٍ يبقى مستوياً", str(T.net_curve(pts, fl)))

# ٣
check(T.net_curve(pts, []) is pts and T.load("us")["equity"] == raw,
      "٣ بلا تمويلٍ فالمنحنى كما كان، والدفترُ نفسُه لا يُمسّ — التعديلُ في العرض وحده")

# ٤ ‏D1104: الأسابيعُ — مركَّبةٌ بين التمويلات، فلا يُحسب الإيداعُ ربحاً ولا السحبُ خسارة، ولا يُخترع أسبوعٌ بلا نقطة
import datetime as dt                                             # noqa: E402
st = T.fresh(1000, True, "us")
st["started"], st["cash"] = "2026-11-30T15:00:00+00:00", 1360.0
st["equity"] = [["2026-11-30T15:00:00+00:00", 1000.0], ["2026-12-04T20:59:00+00:00", 900.0], ["2026-12-08T20:00:00+00:00", 1400.0], ["2026-12-11T20:59:00+00:00", 1540.0], ["2026-12-15T20:00:00+00:00", 1360.0]]
st["fundings"], st["capital"] = [{"at": "2026-12-07T15:00:00+00:00", "delta": 500.0, "eq": 900.0}, {"at": "2026-12-14T15:00:00+00:00", "delta": -180.0, "eq": 1540.0}], 1320.0
now = dt.datetime(2026, 12, 30, 18, 0, tzinfo=dt.timezone.utc)
w = T.weeks(st, now)
check([(x["from"], x["pct"], x["pl"]) for x in w] == [("2026-11-30", -10.0, -100.0), ("2026-12-07", 10.0, 140.0), ("2026-12-14", 0.0, 0.0), ("2026-12-28", 0.0, 0.0)] and [bool(x.get("now")) for x in w] == [False, False, False, True] and w[0]["to"] == "2026-12-04",
      "٤ الأسبوعُ بعائده وحده: −10٪ ثمّ ‎+10٪ بعد إيداع 500$، والسحبُ لا يُنقصه، وأسبوعٌ بلا قراءةٍ لا يُذكر", str([(x["from"], x["pct"]) for x in w]))
T._now, keep = (lambda: now), T._now
comp = round((0.9 * 1.1 - 1) * 100, 2)
check(abs((T.twr(st) or 0) - comp) < 0.011 and round(sum(x["pl"] for x in w), 2) == round(T.equity(st) - st["capital"], 2) == 40.0, "٤ب ومركَّبُها عائدُ المحفظة نفسُه، ومجموعُ أرباحها صافي ربحها", f"{T.twr(st)} = {comp}")

# ٥ ‏D1104: المنحنى منذ بداية المحفظة — لا يُقصّ أوّلُه، وما مضى قيمةٌ لكلّ يوم، وما قَرُب بتفصيله
t0 = dt.datetime(2026, 9, 1, 14, 30, tzinfo=dt.timezone.utc)
pts = []
for d in range(120):
    for k in range(40):
        pts.append([(t0 + dt.timedelta(days=d, minutes=10 * k)).isoformat(timespec="seconds"), 1000.0 + d + k / 100])
st = {"market": "us", "equity": pts, "fundings": []}
c = T._curve(st)
cut = (now - dt.timedelta(days=5)).isoformat(timespec="seconds")
old = [p for p in c if p[0] < cut]
check(len(pts) == 4800 and len(c) <= 600 and c[0] == pts[0] and c[-1] == pts[-1] and all(round(p[1] % 1, 2) == 0.39 for p in old[1:-1]) and len([p for p in c if p[0] >= cut]) == len([p for p in pts if p[0] >= cut]) > 100,
      "٥ من 4,800 نقطةٍ يبقى أوّلُها وآخرُها، وقيمةٌ أخيرةٌ لكلّ يومٍ مضى، وآخرُ خمسة أيّامٍ كاملة", f"{len(c)} نقطة")
T._now = keep

print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)

#!/usr/bin/env python3
"""حارسُ D909 — صقرٌ السعوديّ لا يصطاد أبداً وتاسي هابط (قِيس على الخادم 2026-12-04: 585 دورةً منذ 18 نوفمبر بلا صيدٍ واحد، وبوّابتُه كلَّ دورة
«تاسي هابط (10,213 دون متوسّطيه) — الشركاتُ تتبعه: لا دخول»). والمالكُ قضى في ‏D809: «هبوطُ تاسي والخطرُ العامُّ تحفّظٌ يُنقص الدرجةَ ويقول
الشراءُ في الصاعد وحده وبحجمٍ أصغر — لا رفض»، وطلب ‏D908 «التداولَ الآليَّ… للسعوديّ وأيضاً للأمريكيّ».

  ١ تاسي الهابطُ ليس بوّابة: لا يُمنع الصيد به — ويومُ الهلع (−1.5٪) وتاسي غيرُ المقروء والخطرُ الجيوسياسيّ المرتفع يمنعون كما كانوا
  ٢ تاسي الهابطُ نصفُ الحجم و«الصاعدُ وحده» في سببه — كالعرضيّ
  ٣ «انقلب تاسي هابطاً»: مركزٌ اشتُري وتاسي صاعدٌ يُباع إن خسر بعد انقلابه؛ ومركزٌ اشتُري وتاسي هابطٌ أصلاً لا يُباع بخسارة فارقه لحظةَ الشراء
  ٤ الصيدُ يحفظ حالَ تاسي لحظةَ الشراء في المركز (‏reg0) — وقواعدُ الواجهة تقول ما يفعله المحرّك (لا «لا مراكزَ جديدة»)

    python3 scripts/audit/saqr_sa_d909.py
"""
import asyncio
import os
import pathlib
import sys
import tempfile
from datetime import datetime, timedelta

_SB = tempfile.mkdtemp(prefix="sp_d909_")
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
os.environ["SP_STATE_DIR"] = _SB
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
fail = 0


def check(ok, label, det=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {det}" if det else ""))


from app.services import saqr_sa as SA  # noqa: E402
from app.services import saqr_trader as SQ  # noqa: E402

RY = __import__("zoneinfo").ZoneInfo("Asia/Riyadh")
clock = (datetime(2026, 12, 3, 10, 0, tzinfo=RY), datetime(2026, 12, 3, 15, 0, tzinfo=RY))
mid = datetime(2026, 12, 3, 12, 0, tzinfo=RY)
UP = {"verdict": "صاعد", "state": "صاعد", "close": 11500, "sma50": 11300, "sma200": 11000, "ret3m": 4.0, "chg": 0.4}
DOWN = {**UP, "verdict": "هابط", "state": "هابط", "close": 10213, "sma50": 10150, "sma200": 10777, "ret3m": -3.0, "chg": 0.15}
st = SQ.fresh(market="sa")

# ١ البوّابات
g_down = SA.gates(st, mid, clock, DOWN, {"level": "منخفض"})
g_panic = SA.gates(st, mid, clock, {**DOWN, "chg": -1.9}, {"level": "منخفض"})
g_none = SA.gates(st, mid, clock, None, {"level": "منخفض"})
g_geo = SA.gates(st, mid, clock, DOWN, {"level": "مرتفع", "why": "تصعيد"})
check(g_down == [] and any("هلع" in x for x in g_panic) and any("غيرُ متوفّر" in x for x in g_none) and any("جيوسياسيّ" in x for x in g_geo),
      "١ تاسي الهابطُ لا يمنع الصيد — ويومُ الهلع وتاسي غيرُ المقروء والخطرُ المرتفعُ يمنعون كما كانوا", f"{g_down} · {g_panic[:1]}")

# ٢ نصفُ الحجم
fd, fs, fu = SA.size_factor(DOWN, {"level": "منخفض"}), SA.size_factor({**UP, "verdict": "عرضي"}, {"level": "منخفض"}), SA.size_factor(UP, {"level": "منخفض"})
check(fd[0] == 0.5 and "الصاعدُ وحده" in fd[1] and fs[0] == 0.5 and fu == (1.0, ""),
      "٢ تاسي الهابطُ نصفُ الحجم و«الصاعدُ وحده» في سببه — كالعرضيّ، والصاعدُ حجمٌ كامل", f"{fd} · {fs[0]} · {fu[0]}")


# ٣ «انقلب»: المراجعةُ بتاسي هابط ومركزان خاسران — واحدٌ اشتُري وتاسي صاعد، وآخرُ وتاسي هابط
def pos(sym, reg0):
    p = {"id": f"p-{sym}", "symbol": sym, "contract": sym, "kind": "stock", "type": "stock", "qty": 10, "entry_px": 50.0, "cost": 500.8, "stop": 47.0,
         "stop0": 47.0, "peak": 50.0, "target": 58.0, "opened": (SQ._now() - timedelta(days=1)).isoformat(), "auto": True, "name": sym}
    if reg0:
        p["reg0"] = reg0
    return p


async def review():
    o_tr, o_res, o_algo = SA.trend, SA.results_of, SQ.algo_exit

    async def no_trend(sym):
        return None

    async def no_algo(p, m):
        return None
    SA.trend, SA.results_of, SQ.algo_exit = no_trend, (lambda s, t: ("neutral", "", None)), no_algo
    try:
        s = SQ.fresh(market="sa")
        s["positions"] = [pos("1111", "صاعد"), pos("2222", "هابط"), pos("3333", None)]
        snap = {x: {"bid": 49.6, "ask": 49.7, "price": 49.65} for x in ("1111", "2222", "3333")}
        out = await SA._review(s, SQ._now(), snap, DOWN, {"level": "منخفض"})
        return {c["symbol"]: c["reason"] for c in out}, [p["symbol"] for p in s["positions"]]
    finally:
        SA.trend, SA.results_of, SQ.algo_exit = o_tr, o_res, o_algo
sold, kept = asyncio.run(review())
check(sold == {"1111": "regime", "3333": "regime"} and kept == ["2222"],
      "٣ «انقلب تاسي هابطاً»: مركزُ تاسي الصاعد (ومركزٌ قديمٌ بلا حالٍ محفوظ) يُباع إن خسر — ومركزٌ اشتُري وتاسي هابطٌ أصلاً لا يُباع بفارق لحظة الشراء",
      f"بيع {sold} · بقي {kept}")

# ٤ الصيدُ يحفظ الحال، والواجهةُ تقول ما يفعله المحرّك
sas = (ROOT / "backend/app/services/saqr_sa.py").read_text(encoding="utf-8")
hunt = sas[sas.index("async def _hunt("):sas.index("def _reg_view(")]
desk = (ROOT / "frontend/src/components/saqr/SaqrDesk.tsx").read_text(encoding="utf-8")
check('pos["reg0"] = reg.get("verdict")' in hunt and "لا مراكزَ جديدة" not in desk and "نصفُ الحجم والصاعدُ وحده" in desk
      and "انقلب تاسي هابطاً بعد الدخول" in desk and "انقلبت الخوارزمية" in desk,
      "٤ الصيدُ يحفظ حالَ تاسي في المركز، وقواعدُ الواجهة تقول ما يفعله المحرّك — بلا «لا مراكزَ جديدة»")

print("\nالنتيجة:", "نظيف ✔" if not fail else "عطب ✖")
sys.exit(fail)

#!/usr/bin/env python3
"""حارسُ D1030 — التدفّقُ غيرُ الاعتياديّ مسارٌ ثانٍ بجانب قاعدة الاتّجاه (المالك 2026-12-15: «نعم أضِفه مساراً ثانياً وابدأ»).

  ١ الإعداد: تشغيلُ القاعدة ثمّ التدفّق (وبالعكس) يُبقي الاثنين معاً، والصيدُ المعتادُ موقوف
  ٢ الدورة: المساران في كتلةٍ واحدة — يُصاد الاثنان في الدورة نفسِها لا أحدُهما
  ٣ القاعدة: ‏200$ للصفقة مستقلّةً عن حدّ القاعدة، وجنيٌ عند ‏+100٪ بلا وقف، والبيعُ قبل إغلاق يوم الانتهاء
  ٤ الواجهة: بطاقاتُ «الصفقات» لمساري القاعدة والتدفّق معاً، باسم المسار

    python3 scripts/audit/flow_d1030.py
"""
import asyncio
import os
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d1030_")
os.environ["SP_STATE_DIR"] = _SB
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {detail}" if detail else ""))


from app.services import saqr_trader as T  # noqa: E402

NOW = datetime.now(timezone.utc)
st = T.fresh(5000, True, "us")
st["settings"] = {**(st.get("settings") or {}), "auto": True}
T.save(st, "us") if "market" in T.save.__code__.co_varnames else T.save(st)
asyncio.run(T.settings({"trend": True}, "us"))
asyncio.run(T.settings({"fwd": True}, "us"))
a = T.cfg(T.load("us"))
asyncio.run(T.settings({"trend": True}, "us"))
b = T.cfg(T.load("us"))
check(a.get("trend") is True and a.get("fwd") is True and not a.get("auto") and b.get("trend") is True and b.get("fwd") is True,
      "١ القاعدةُ والتدفّقُ يعملان معاً (بأيّ ترتيبٍ شُغّلا)، والصيدُ المعتادُ موقوف", str({k: (a.get(k), b.get(k)) for k in ("trend", "fwd", "auto")}))

src = (ROOT / "backend/app/services/saqr_trader.py").read_text(encoding="utf-8")
_K = 'if not g and due and (cfg(st).get("trend") or flow'   # ‏D1032: والكتلةُ نفسُها تضمّ زخمَ الحجم بعدهما
blk = src[src.index(_K):src.index("pos = await _hunt(st, now)")] if _K in src else ""
check(blk and 'if cfg(st).get("trend"):' in blk and 'if flow:' in blk and "elif flow" not in blk and 'flow = market == "lab" and cfg(st).get("fwd")' in src
      and blk.index("_trend_hunt(st, now)") < blk.index("_fwd_hunt(st, now)"),
      "٢ الدورةُ تصيد المسارين معاً في كتلةٍ واحدة — القاعدةُ ثمّ التدفّق")

p = {"entry_px": 1.0, "expiry": (NOW + timedelta(days=2)).date().isoformat()}
check(T.FWD_BUDGET == 200.0 and T.FWD_SL is None and T.fwd_exit(p, 2.0, NOW)[0] == "take" and T.fwd_exit(p, 0.05, NOW) is None
      and 'budget = fwd_budget(equity(st))' in src and T.fwd_budget(5000) == T.FWD_BUDGET,   # ‏D1056: وربعُ المحفظة الصغيرة
      "٣ ‏200$ للصفقة مستقلّةً عن حدّ القاعدة، وجنيٌ عند الضعف بلا وقف (العقدُ عند 0.05 لا يُباع)")

# ٥ ‏D1034 (المالك 2026-12-15: «التحسّنُ دلالةٌ على الطريق الصحيح»): هدفُ البيع ثلاثةُ أضعاف، والشراءُ ضعف، والخروجُ بهدف المركز نفسِه
pp = {"entry_px": 1.0, "expiry": (NOW + timedelta(days=2)).date().isoformat(), "take_x": 3.0}
pp["take_x"] = T.fwd_tp("put")
check(T.fwd_tp("put") == 4.0 and T.fwd_tp("call") == 2.0 and T.fwd_exit(pp, 3.5, NOW) is None and T.fwd_exit(pp, 4.0, NOW)[0] == "take"   # ‏D1041: +300%
      and '"take_x": fwd_tp(a["type"])' in src,
      "٥ ‏D1034 · ‏D1041 هدفُ البيع ‏+300٪ والشراء ‏+100٪، والمركزُ يخرج بهدفه نفسِه (البيعُ عند 3.5 لا يُباع، وعند 4.0 يُجنى)")

# ٦ ‏D1041: عيّناتُ الراصد تُحفظ بوقتها (لتُقاس قراءةُ الانعكاس داخل اليوم لاحقاً) بسقفٍ لا يُثقل المخزن، والشمعةُ اليوميةُ كما كانت
from app.services import uoa as U  # noqa: E402
al = {"entry": 1.0}
for i in range(U.TICKS_MAX + 10):
    U._sample(al, 1.0 + i / 100, "2026-12-15")
check(len(al["ticks"]) == U.TICKS_MAX and abs(al["ticks"][-1][1] - (1.0 + (U.TICKS_MAX + 9) / 100)) < 1e-9 and len(al["ticks"][-1][0]) == 16
      and al["path"] == [["2026-12-15", al["ticks"][-1][1], 1.0, al["ticks"][-1][1]]],
      "٦ ‏D1041 عيّناتُ الراصد تُحفظ بوقتها بسقفها، والشمعةُ اليوميةُ كما كانت", str(al["path"]))

# ٧ ‏D1047 (أوّلُ جلسةٍ حيّة 2026-12-15: أربعةُ عقود SPY بيعت عند ‏+200٪ وسُمّيت «تضاعف العقد»): سببُ الجني «بلغ الهدف» — صادقٌ لكلّ هدف،
#    والمحفوظُ القديمُ يُعرض بالعبارة نفسِها دون أن يُكتب عليه
check(T.REASON_AR["take"] == "بلغ الهدف — جنيُ الربح" and "تضاعف" not in T.REASON_AR["take"]
      and '{**c, "reason_ar": REASON_AR["take"]} if c.get("reason") == "take" else c' in src and 'f"تضاعف العقد:' not in src,
      "٧ ‏D1047 سببُ الجني «بلغ الهدف» لا «تضاعف العقد» (الهدفُ ×3 أو ‏+50٪ ليس ضعفاً) — والمحفوظُ يُعرض بها ولا يُمسّ")

# ٨ ‏D1048 (المالك 2026-12-15: «لو وضعتُ رأسَ المال غداً 200 دولار…»): عقودُ المسار لا تتجاوز النقدَ مع العمولة — والحدُّ كما كان
BARE = {"positions": [], "settings": {"guard": False}}   # ‏D1261: المسارُ بقاعدته وحدها — وإدارةُ المخاطر عليه في guard_d1261
check(T.path_qty({"cash": 200.3, **BARE}, 2.0, 200.0) == 0 and T.path_qty({"cash": 200.65, **BARE}, 2.0, 200.0) == 1 and T.path_qty({"cash": 5000.0, **BARE}, 0.52, 200.0) == 3
      and T.path_qty({"cash": 5000.0, **BARE}, 0.0, 200.0) == 0 and src.count("qty = path_qty(st, ask, budget)") == 2 and "qty = path_qty(st, ask, left)" in src and "qty = path_qty(st, ask, VOL_BUDGET)" in src
      and "qty = int(budget // (ask * 100))" not in src,
      "٨ ‏D1048 المساراتُ الثلاثة: عقدٌ بـ200$ والنقدُ 200.30$ لا يُشترى (العمولةُ تُسيله سالباً)، و200.65$ يكفيه، والحدُّ نفسُه كما كان")

# ٩ ‏D1049 (أوّلُ جلسةٍ حيّة: ‏QQQ Put 630 بِيع بـ0.00 والراصدُ يسعّره 0.43): غيابُ الطلب عند خروج الأجل لا يبيع بالصفر
from datetime import timezone as _tz  # noqa: E402
_n = datetime(2026, 12, 15, 20, 45, tzinfo=_tz.utc)
_p = {"type": "put", "strike": 630.0, "expiry": "2026-12-15"}
_e = ("expiry", "يومُ الانتهاء")
check(T.exit_px(_p, None, 629.57, _e, _n) == 0.43 and T.exit_px(_p, 0.41, 629.57, _e, _n) == 0.41 and T.exit_px(_p, None, None, _e, _n) is None
      and T.exit_px({**_p, "expiry": "2026-12-14"}, None, None, ("expiry", "انتهى"), _n) == 0.0 and T.exit_px(_p, None, 631.0, _e, _n) == 0.0
      and T.exit_px({**_p, "type": "call"}, None, 633.5, _e, _n) == 3.5 and T.exit_px(_p, None, 629.0, ("take", "x"), _n) is None
      and src.count("px = exit_px(p, bid, S, r, now)") == 3 and "bid or 0.0, r[0], r[1]" not in src,
      "٩ ‏D1049 خروجُ الأجل بلا طلبٍ حيّ: القيمةُ الذاتيةُ من سعر السهم (0.43 لا 0.00)، وبلا سعرٍ يُعاد في الدورة التالية، وما انتهى بلا سعرٍ يُحسم بالصفر")

# ١٠ ‏D1050: المخزنُ لا يمحو — ما يخرج منه (المحسومُ الأقدمُ أوّلاً) يُلحق بالأرشيف، والقياسُ يقرأ الاثنين
import json as _js  # noqa: E402
_d = tempfile.mkdtemp()
_old = os.environ.get("SP_STATE_DIR"); os.environ["SP_STATE_DIR"] = _d
_k = U.KEEP; U.KEEP = 3
_al = [{"contract": f"C{i}", "date": "2026-12-1%d" % i, "status": "منتهية" if i in (1, 3) else "مستمرة"} for i in range(5)]
U.save({"alerts": list(_al)})
_kept = [a["contract"] for a in U.load()["alerts"]]; _arch = [_js.loads(x)["contract"] for x in open(U._archive_path(), encoding="utf-8")]
_hist = sorted(a["contract"] for a in U.history())
U.KEEP = _k
if _old is None:
    os.environ.pop("SP_STATE_DIR", None)
else:
    os.environ["SP_STATE_DIR"] = _old
check(_kept == ["C0", "C2", "C4"] and _arch == ["C1", "C3"] and _hist == ["C0", "C1", "C2", "C3", "C4"],
      "١٠ ‏D1050 المخزنُ بحجمه، وما يخرج منه (المحسومُ الأقدمُ أوّلاً) يُلحق بالأرشيف ولا يُمحى، والقياسُ يقرأ الاثنين", f"{_kept} · {_arch} · {_hist}")

# ١١ ‏D1051: مؤشّرُ S&P 500 يُرصد، ومسارُ التدفّق لا يشتريه
check("^SPX" in U.CORE and "^SPX" in T.FWD_SKIP and 'a.get("symbol") not in FWD_SKIP' in src,
      "١١ ‏D1051 مؤشّرُ S&P 500 في الراصد للقياس، ومسارُ التدفّق لا يشتريه (عقدُه في حدّ 200$ بعيدٌ عن السعر — أضعفُ الشرائح المقيسة)")

# ١٢ ‏D1052: مسارُ التدفّق عقودُ بيعٍ والسوقُ هابط وحده — عقودُ الشراء في الصاعد دون الدخول العشوائيّ على 22 سنة
_jr = (ROOT / "frontend/src/components/saqr/SaqrJourney.tsx").read_text(encoding="utf-8")
check('want = "put" if reg == "down" else None' in src and 'want = "call" if reg == "up"' not in src and "عقودُ الشراء لم تجتز القياس" in src
      and "عقود الشراء لم تجتز القياس" in _jr and 'fm.want === "call"' not in _jr,
      "١٢ ‏D1052 مسارُ التدفّق: عقودُ البيع والسوقُ هابط وحده، والصاعدُ بلا دخولٍ بسببه المقيس — والواجهةُ تقوله")

# ١٥ ‏D1055: سجلُّ المسارات مستقلٌّ عن المحفظة — المحفظةُ الجديدة تبدأ بسجلٍّ نظيف، ونسبُ كلّ مسارٍ باقيةٌ منذ بدأ؛ ولا تبدأ ومراكزُها قائمة
_d5 = tempfile.mkdtemp(); _old5 = os.environ.get("SP_STATE_DIR"); os.environ["SP_STATE_DIR"] = _d5
_s5 = T.fresh(5000, True, "us"); _s5["settings"] = {"fwd": True, "per_trade": 1500}
_s5["closed"] = [{"id": "x1", "fwd": True, "symbol": "SPY", "type": "put", "opened": "2026-12-15T15:10:00+00:00", "closed": "2026-12-15T18:10:00+00:00",
                  "pl": 407.7, "pl_pct": 213.8, "reason": "take", "cost": 190.65}]
T.save(_s5)
_n5 = asyncio.run(T.set_capital(1000, "us"))
_v5 = T.view("us")
_mk5 = (ROOT / "backend/app/api/v1/endpoints/market.py").read_text(encoding="utf-8")
if _old5 is None:
    os.environ.pop("SP_STATE_DIR", None)
else:
    os.environ["SP_STATE_DIR"] = _old5
check(not _n5["closed"] and _n5["capital"] == 1000 and _n5["settings"].get("per_trade") == 1500 and _v5["record"].get("flow", {}).get("n") == 1
      and _v5["record"]["flow"]["avg"] == 213.8 and "أغلقِ المراكزَ المفتوحة أوّلاً" in _mk5 and 'not (payload or {}).get("force")' in _mk5
      and '"force": True' in (ROOT / "scripts/ops/saqr_restart.py").read_text(encoding="utf-8")
      and "force" not in (ROOT / "frontend/src/services/api.ts").read_text(encoding="utf-8").split("saqrCapital:")[1].split("\n")[0],
      "١٥ ‏D1055 محفظةٌ جديدة: السجلُّ نظيفٌ والأوامرُ كما هي، ونسبُ المسار باقيةٌ منذ بدأ (تنبيهاتُ التدفّق: 1 · +213.8٪ — ‏D1259 باسمها لا باسم المضاربة اليومية)، ولا تبدأ ومراكزُها قائمة", str(_v5.get("record")))

# ١٦ ‏D1056: العقدُ لا يتجاوز 200$ ولا ربعَ المحفظة — والمحفظةُ الجديدة تُعرض بصفقاتها وحدها
_pf = (ROOT / "frontend/src/components/saqr/SaqrPerf.tsx").read_text(encoding="utf-8")
check(T.fwd_budget(200) == 50 and T.fwd_budget(500) == 125 and T.fwd_budget(800) == 200 and T.fwd_budget(6200) == 200 and "budget = fwd_budget(equity(st))" in src
      and "s.record" not in _pf,
      "١٦ ‏D1056 حدُّ عقد التدفّق: 200$ أو ربعُ المحفظة أيّهما أقلّ (200$ ⇐ 50$ · 500$ ⇐ 125$ · 800$ فأعلى ⇐ 200$)، والواجهةُ لا تُظهر سجلَّ ما قبل المحفظة الجديدة")

# ١٤ ‏D1054: أجلُ عقد التدفّق يومٌ أو أقلّ
from datetime import timezone as _tz2  # noqa: E402
_nw = datetime(2026, 12, 15, 15, 10, tzinfo=_tz2.utc)
check(T.fwd_dte_ok({"expiry": "2026-12-15"}, _nw) and T.fwd_dte_ok({"expiry": "2026-12-16"}, _nw) and not T.fwd_dte_ok({"expiry": "2026-12-18"}, _nw)
      and not T.fwd_dte_ok({"expiry": "2026-12-14"}, _nw) and not T.fwd_dte_ok({}, _nw) and "fwd_dte_ok(a, now)" in src,
      "١٤ ‏D1054 مسارُ التدفّق: عقدُ البيع لأجل يومٍ أو أقلّ (0DTE و1DTE) — والأطولُ خارجه")

# ١٣ ‏D1053: صفقاتُ اليوم بقدر قيمة المحفظة — عقدٌ لكلّ 2,000$ (1–6)
check(T.fwd_day_cap(200) == 1 and T.fwd_day_cap(1999) == 1 and T.fwd_day_cap(4000) == 2 and T.fwd_day_cap(6200) == 3 and T.fwd_day_cap(50000) == 6
      and "day_n >= cap" in src and "day_n >= FWD_MAX_DAY" not in src,
      "١٣ ‏D1053 صفقاتُ التدفّق في اليوم بقدر قيمة المحفظة: 200$ ⇐ 1 · 4,000$ ⇐ 2 · 6,200$ ⇐ 3 · 50,000$ ⇐ 6")

jr = (ROOT / "frontend/src/components/saqr/SaqrJourney.tsx").read_text(encoding="utf-8")
pf = (ROOT / "frontend/src/components/saqr/SaqrPerf.tsx").read_text(encoding="utf-8")
# ‏D1098: البطاقةُ من مسار مركزها (‏pathOf) واسمُها من القائمة الواحدة — فلا يغيب مسارٌ عن «الصفقات» ولا يُسمّى باسم غيره
check('s.positions.filter(p => pathOf(p) !== "other")' in jr and 's.closed.filter(c => pathOf(c) !== "other")' in jr and "{PATH_NAMES[pathOf(p)]}" in jr
      and 'fwd: "المضاربة اليومية"' in pf and 'trend: "قاعدة الاتّجاه"' in pf and 'p.fwd ? "fwd"' in pf and 'p.trend ? "trend"' in pf,
      "٤ «الصفقات» تعرض مساري القاعدة والتدفّق معاً، وكلُّ بطاقةٍ باسم مسارها")
check("p.take_x || 2" in jr, "٥ب ‏D1034 بطاقةُ التدفّق تعرض الخروجَ بهدف المركز نفسِه")
print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)

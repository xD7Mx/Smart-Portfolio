"""المنظومةُ كما تعمل من 2026-12-18 محفظةً واحدةً من 1,000$ على 22 سنة (المالك 2026-12-17: «نبني من الغد محفظةً خضراءَ رصينةً ضدّ تقلّبات
المستقبل — خططٌ استراتيجيّة وخططُ دعمٍ وخططُ تعظيم القيمة»). لا صفقةً صفقة بل المحفظةُ يوماً يوماً: كم يوماً وأسبوعاً وشهراً أخضر، وأعمقُ
هبوط، وما يُبقي المحفظةَ حيّةً في أسوأ السنوات — ثمّ خططُ الدعم مقيسةً عليها لا مفترضة.

المساراتُ بهياكلها المقيسة على SPY وQQQ وIWM (بلاك-شولز بتقلّب مؤشّر الخوف × ‏IVM، فارقٌ 3٪ لكلّ جهة، عمولة 0.65$، والأسعارُ بمستوى اليوم):
  التدفّق ‏(H001 · D1084): السوقُ هابطٌ عند إغلاق الأمس ولم يفتح SPY صاعداً 0.5٪ ⇐ عقدُ بيعٍ لأجل اليوم، أقربُ سعر تنفيذٍ يتّسع له حدُّ الصفقة
     (‏min(200$, ربع المحفظة)) — عقدٌ لكلّ 2,000$ من المحفظة حتى ستّة، ×4 وإلا الإغلاق
  الفجوة ‏(H024): أعمقُ فجوةٍ هابطة ≥ 1٪ ⇐ عقدُ شراءٍ فوق الافتتاح بـ1٪ بحدّ الصفقة نفسِه، مرّةً في اليوم
(زخمُ الحجم وقاعدةُ الاتّجاه على الأسهم والقطاعات خارج هذا القياس — فهو المنظومةُ اليوميّةُ وحدها.)

    IVM=1.6 python3 scripts/research/saqr_paths/system.py
"""
import os
import sys
from collections import defaultdict

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from load import bars        # noqa: E402
from paths import bs         # noqa: E402
import paths2 as p2          # noqa: E402

COST, FEE = 0.03, 0.65
T0, TEND = 6.0 / 8760, 0.25 / 8760
IVM = float(os.environ.get("IVM", "1.6"))
START = float(os.environ.get("START", "1000"))
TGT = float(os.environ.get("TGT", "4"))              # هدفُ الخروج (×4 المعتمد · ×11 «ربحُ ألفٍ بالمئة»)
vix, reg, _a, _v = p2.market()
vx = {d: v / 100 for d, v in vix.items()}
vxn = {b["date"]: b["close"] / 100 for b in bars("VXN")}
B = {s: {b["date"]: b for b in bars(s)} for s in ("SPY", "QQQ", "IWM")}
NOW = {s: bars(s)[-1]["close"] for s in B}
days = sorted(set(B["SPY"]) & set(B["QQQ"]) & set(B["IWM"]))
prev = {days[i]: days[i - 1] for i in range(1, len(days))}


def iv_of(sym, dp):
    v = (vxn.get(dp) if sym == "QQQ" else None) or ((vx.get(dp) or 0) * (1.25 if sym != "SPY" else 1.0))
    return v * IVM if v else None


def option(sym, d, call, K_rel):
    """(كلفةُ العقد بمستوى اليوم، العائدُ بالهدف ×4 وإلا الإغلاق) — أو None."""
    dp = prev[d]
    iv = iv_of(sym, dp)
    if not iv:
        return None
    b = B[sym][d]
    S0, H, L, C = b["open"], b["high"], b["low"], b["close"]
    K = S0 * K_rel
    p0 = float(bs(S0, K, T0, iv, call))
    if p0 <= S0 * 0.0002:
        return None
    ph = float(bs(H if call else L, K, T0 / 2, iv, call))
    end = float(bs(C, K, TEND, iv, call))
    r = ((TGT * p0 if ph >= TGT * p0 else end) * (1 - COST)) / (p0 * (1 + COST)) - 1
    return p0 * 100 * NOW[sym] / S0 * (1 + COST), r


def trades_for(d):
    """ترشيحاتُ اليوم بأولويّتها: [(مسار, رمز, خيارات العقد من الأقرب إلى السعر)]."""
    dp = prev.get(d)
    if not dp:
        return []
    gaps = {s: B[s][d]["open"] / B[s][dp]["close"] - 1 for s in B}
    out = []
    if reg.get(dp) == "down" and gaps["SPY"] < 0.005:
        out.append(("fwd", [option("SPY", d, False, k) for k in (1.0, 0.997, 0.994, 0.99)]))
    deep = min(gaps.items(), key=lambda x: x[1])
    if deep[1] <= -0.01:
        out.append(("gap", [option(deep[0], d, True, k) for k in (1.01, 1.015, 1.02)]))
    return out


WEEK_STOP = float(os.environ.get("WEEK_STOP", "0"))   # خطّةُ دعم: لا دخولَ بقيّةَ الأسبوع بعد خسارة هذه النسبة منه
FRAC = float(os.environ.get("FRAC", "0"))             # تعظيمُ القيمة: حدُّ الصفقة نسبةٌ من المحفظة فوق 200$ متى كبرت
ONE = os.environ.get("ONE") == "1"                    # صفقةٌ واحدةٌ في اليوم (الفجوةُ أوّلاً)
OTM = os.environ.get("OTM") == "1"                    # التدفّقُ من الأبعد عن السعر إلى الأقرب
LIVE = os.environ.get("LIVE", "1") == "1"             # الحجمُ كما يعمل الحيّ (افتراضاً)
DAYB = os.environ.get("DAYB") == "1"                  # ‏D1089: حدُّ المسار لليوم كلِّه


def simulate(d0, d1, start=START, day_stop=None):
    import datetime as _dt
    eq, pts, n = start, [], defaultdict(int)
    wk, wk_start, wk_pl = None, start, 0.0
    for d in (x for x in days if d0 <= x <= d1):
        pl = 0.0
        w = _dt.date.fromisoformat(d).isocalendar()[:2]
        if w != wk:
            wk, wk_start, wk_pl = w, eq, 0.0
        cand = trades_for(d)
        if ONE:
            cand = sorted(cand, key=lambda x: x[0] != "gap")[:1]
        if WEEK_STOP and wk_pl <= -WEEK_STOP * wk_start:
            cand = []
            n["week_stop"] += 1
        for path, opts in cand:
            if OTM and path == "fwd":
                opts = list(reversed(opts))
            budget = min(200.0, max(0.0, eq * 0.25))
            if FRAC:
                budget = max(budget, eq * FRAC)
            cap = min(6, max(1, int(eq // 2000))) if path == "fwd" else 1
            o = next((x for x in opts if x and x[0] <= budget), None)
            if not o:
                n[path + "_skip"] += 1
                continue
            cost, r = o
            per = int(budget // cost)
            # الحجمُ كما في الحيّ: التدفّقُ حتى ‏cap صفقةً في اليوم (عقدٌ لكلّ 2,000$) لكلٍّ منها ‏budget//cost — وصفقاتُ اليوم متلازمة (‏H009)
            # فتُحسب بعائدٍ واحد؛ و‏LIVE=0 يعيد الحجمَ القديم في القياس (‏min(cap, budget//cost) عقداً في اليوم)
            if DAYB:                                      # ‏D1089 المقترح: حدُّ المسار لليوم كلِّه (لا لكلّ صفقة) — عقودُه ‏budget//cost
                q = max(1, per)
            else:
                q = (cap * per if LIVE else max(1, min(cap, per))) if path == "fwd" else max(1, per if LIVE else 1)
            if q * cost + 2 * FEE * q > eq:
                continue
            pl += q * cost * r - 2 * FEE * q
            n[path] += 1
        eq = max(0.0, eq + pl)
        wk_pl += pl
        pts.append((d, eq, pl))
        if eq < 20:
            break
    return pts, n


def report(name, pts, n):
    if not pts:
        return
    traded = [x for x in pts if x[2] != 0]
    wk, mo = defaultdict(float), defaultdict(float)
    for d, _, pl in pts:
        y, w, _ = __import__("datetime").date.fromisoformat(d).isocalendar()
        wk[(y, w)] += pl
        mo[d[:7]] += pl
    eqs = np.array([p[1] for p in pts])
    dd = float(np.min(eqs / np.maximum.accumulate(eqs) - 1))
    tw = [v for v in wk.values() if v != 0]; tm = [v for v in mo.values() if v != 0]
    print(f"  {name:28s} نهاية {pts[-1][1]:>10,.0f}$ · أيّامٌ بصفقات {len(traded)}: خضراء {np.mean([x[2] > 0 for x in traded]) * 100 if traded else 0:3.0f}%"
          f" · أسابيعُ خضراء {np.mean([v > 0 for v in tw]) * 100 if tw else 0:3.0f}% · شهورٌ خضراء {np.mean([v > 0 for v in tm]) * 100 if tm else 0:3.0f}%"
          f" · أعمقُ هبوط {dd * 100:4.0f}% · تدفّق {n['fwd']} فجوة {n['gap']} (تُرك لكلفته {n['fwd_skip'] + n['gap_skip']})")


if __name__ == "__main__":
    print(f"══ المنظومةُ اليوميّة من {START:,.0f}$ · ‏IVM={IVM} · {'أسبوعٌ يقف عند −%d٪ · ' % (WEEK_STOP * 100) if WEEK_STOP else ''}{'حدٌّ %d٪ · ' % (FRAC * 100) if FRAC else ''}{'صفقةٌ في اليوم · ' if ONE else ''}{'الأبعدُ أوّلاً' if OTM else ''}")
    pts, n = simulate(days[260], days[-1])
    report("2006→2026 كاملة", pts, n)
    print("  سنةً سنة (كلُّ سنةٍ تبدأ من جديد بـ1,000$):")
    ends = []
    for y in range(2006, 2027):
        pts, n = simulate(f"{y}-01-01", f"{y}-12-31")
        if pts:
            ends.append(pts[-1][1])
            report(f"   {y}", pts, n)
    e = np.array(ends)
    print(f"  ⇐ سنواتٌ رابحة {np.mean(e > START) * 100:.0f}% · وسيطُ نهاية السنة {np.median(e):,.0f}$ · أسوؤها {e.min():,.0f}$ · أفضلُها {e.max():,.0f}$")

"""قراءةٌ وحدها: هل يُشترى عقدا ليلة القوّة بالسعر الذي حُسبت به؟ — من عقود SPY الحقيقيّة لليوم التالي في أرشيف البوّابة (‏D1095)، بدوالّ التطبيق نفسِها.

الزوجُ «يُباع بوتُ الحدّ ويُشترى الذي تحته بدولار» كلفتُه 1 ناقصُ فرقِ سعرَيهما: وسطاً، وبما يُدفع فعلاً (طلبُ البائع وعرضُ المشتري).
ويُقابَل بوسطنا المحسوب (‏saqr_replay._odds) وبأعلى ما يدفعه المسار (‏saqr_spread.limit)، عند VIX1D كما كان في الدقيقة نفسِها.

    zcat YYYY-MM-DD.csv.gz | docker exec -i sp_backend python /app/scripts/ops/pair_price_check.py YYYY-MM-DD
"""
import csv
import json
import math
import sys
import urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, "/app")
from app.services import saqr_range as RG                          # noqa: E402
from app.services import saqr_replay as RP                         # noqa: E402
from app.services import saqr_spread as SS                         # noqa: E402

NY = ZoneInfo("America/New_York")
AT = ("15:40", "15:50", "15:56")
# ‏H153: عقدا الصباح — يُباع بوتُ اليوم نفسِه ويُشترى الذي تحته بثلاث نقاط؛ وانحرافُ ما بقي من اليوم نسبةٌ من VIX1D لحظتَها بحسب ما مضى من ساعات الجلسة
MORN = ("10:30", "11:00", "12:00", "13:00")
LEFT = ((.25, .87), (.5, .83), (1, .745), (1.5, .655), (2, .58), (3, .46), (4, .34), (5, .25))
SKEW, WIDE = -.10, 3


def fear(day: str) -> dict:
    """‏VIX1D عند نهاية كلّ خمس دقائق من ذلك اليوم."""
    u = "https://query1.finance.yahoo.com/v8/finance/chart/%5EVIX1D?range=1mo&interval=5m"
    with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=30) as r:
        x = json.load(r)["chart"]["result"][0]
    out = {}
    for t, c in zip(x["timestamp"], x["indicators"]["quote"][0]["close"]):
        e = datetime.fromtimestamp(t + 300, NY)
        if c and e.date().isoformat() == day:
            out[e.strftime("%H:%M")] = c
    return out


def read(rows, day: str) -> dict:
    """{الدقيقة: {الأجل: {(الحدّ، الجهة): (الطلب، العرض)}}} لآجال SPY: اليومُ نفسُه صباحاً، وما بعده آخرَ الجلسة."""
    q, own = {}, day.replace("-", "")
    for r in rows:
        if r and r[0] == "SPY" and len(r) > 9 and r[4] == "BID_ASK" and r[1] >= own:
            hm = datetime.fromtimestamp(int(r[5]), NY).strftime("%H:%M")
            if hm in (MORN if r[1] == own else AT) and float(r[9]) > 0:
                q.setdefault(hm, {}).setdefault(r[1], {})[(float(r[2]), r[3])] = (float(r[6]), float(r[9]))
    return q


def pairs(q: dict, v: float) -> list[dict]:
    """لكلّ حدّ: بُعدُه بالحركة المتوقَّعة، وكلفةُ الزوج وسطاً وبالطلب والعرض، ووسطُنا وحدُّ المسار."""
    mid = {k: sum(x) / 2 for k, x in q.items()}
    ks = sorted({k for k, _ in q})
    eq = sorted((abs(mid[(k, "C")] - mid[(k, "P")]), k) for k in ks if (k, "C") in q and (k, "P") in q)[:3]
    if not eq:
        return []
    f = sum(k + mid[(k, "C")] - mid[(k, "P")] for _, k in eq) / len(eq)
    s, out = RG.VOL_K * v / 100 / math.sqrt(252), []
    for k in ks:
        if (k, "P") not in q or (k - 1, "P") not in q:
            continue
        a, b = q[(k, "P")], q[(k - 1, "P")]
        ours = 1 - sum(RP._odds(f, k - (i + .5) / 4, v, "P") for i in range(4)) / 4
        out.append({"k": k, "x": math.log(k / f) / s, "mid": 1 - (mid[(k, "P")] - mid[(k - 1, "P")]), "pay": 1 - (a[0] - b[1]), "ours": ours, "cap": SS.limit(f * 10, v, k)})
    return out


def spot(q: dict) -> float | None:
    """سعرُ SPY من تعادل الكول والبوت عند أقرب ثلاثة حدود."""
    mid = {k: sum(x) / 2 for k, x in q.items()}
    eq = sorted((abs(mid[(k, "C")] - mid[(k, "P")]), k) for k, side in q if side == "C" and (k, "P") in q)[:3]
    return sum(k + mid[(k, "C")] - mid[(k, "P")] for _, k in eq) / len(eq) if eq else None


def _put(f: float, k: float, s: float) -> float:
    n = lambda x: .5 * (1 + math.erf(x / math.sqrt(2)))           # noqa: E731
    d = math.log(f / k) / s + s / 2
    return k * n(s - d) - f * n(-d)


def morning(q: dict, v: float, hm: str) -> list[dict]:
    """عقدا الصباح عند ‎−0.5 و‎−0.8 ممّا بقي من حركة اليوم: ما يدفعه السوقُ (وسطاً، وبالطلب والعرض) وما نحسبه."""
    f, h = spot(q), (int(hm[:2]) * 60 + int(hm[3:]) - 570) / 60
    if f is None:
        return []
    i = next(i for i in range(1, len(LEFT)) if h <= LEFT[i][0])
    (a, x), (b, y) = LEFT[i - 1], LEFT[i]
    s, out = v / 100 / math.sqrt(252) * (x + (y - x) * (h - a) / (b - a)), []
    own = lambda k: _put(f, k, s * max(.3, 1 + SKEW * max(-2.5, min(2.5, math.log(k / f) / s))))           # noqa: E731
    for z in (-.5, -.8):
        k = float(math.floor(f * math.exp(z * s) + 1e-9))
        up, dn = q.get((k, "P")), q.get((k - WIDE, "P"))
        if up and dn:
            out.append({"z": z, "k": k, "f": f, "mid": (sum(up) - sum(dn)) / 2, "pay": up[0] - dn[1], "ours": own(k) - own(k - WIDE)})
    return out


def main(day: str) -> None:
    q = read(csv.reader(sys.stdin), day)
    fv = fear(day)
    for hm in MORN:
        got, v = (q.get(hm) or {}).get(day.replace("-", "")), fv.get(hm)
        for r in morning(got, v, hm) if got and v else []:
            print(f"{day} {hm} · عقدا اليوم نفسِه بثلاث نقاط · بُعد {r['z']} · الحدّ {r['k']:.0f} والسعر {r['f']:.2f} · VIX1D {v:.2f} · يدفع السوقُ {100 * r['mid']:.0f}$ وسطاً و{100 * r['pay']:.0f}$ بالدفع الكامل · حسابُنا {100 * r['ours']:.0f}$")
    for hm in AT:
        near = q.get(hm) or {}
        v = fv.get(hm) or fv.get(hm[:4] + "0") or fv.get(hm[:4] + "5")
        if not near or not v:
            print(f"{day} {hm}: لا أسعار" if not near else f"{day} {hm}: لا VIX1D")
            continue
        exp = min(near)
        rows = [r for r in pairs(near[exp], v) if -1.3 <= r["x"] <= -.2]
        gap = [r["mid"] - r["ours"] for r in rows]
        print(f"{day} {hm} · أجل {exp} · VIX1D {v:.2f} · السوقُ ناقصُ حسابنا {100 * sum(gap) / max(1, len(gap)):+.1f} سنت من {len(gap)} حدّاً")
        for r in rows:
            print(f"   بُعد {r['x']:+.2f}: وسطُ السوق {r['mid']:.3f} · بالدفع الكامل {r['pay']:.2f} · وسطُنا {r['ours']:.3f} · حدُّ المسار {r['cap']}" + (" · يُشترى بالوسط" if r["cap"] is not None and r["cap"] >= r["mid"] else ""))


if __name__ == "__main__":
    main(sys.argv[1])

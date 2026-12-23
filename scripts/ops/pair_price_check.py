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
    """{الدقيقة: {الأجل: {(الحدّ، الجهة): (الطلب، العرض)}}} لآجال SPY بعد اليوم."""
    q: dict = {}
    for r in rows:
        if r and r[0] == "SPY" and len(r) > 9 and r[4] == "BID_ASK" and r[1] > day.replace("-", ""):
            hm = datetime.fromtimestamp(int(r[5]), NY).strftime("%H:%M")
            if hm in AT and float(r[9]) > 0:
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


def main(day: str) -> None:
    q = read(csv.reader(sys.stdin), day)
    fv = fear(day)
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

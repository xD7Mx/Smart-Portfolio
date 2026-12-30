"""‏H304 — كاشف (قراءةٌ فقط): بكم يبيع السوقُ عقدَ اليوم الذي يربح ما لم يرتدّ المؤشّر؟

من سجلّ الأسعار داخل الجلسة (‏D1217) يُستخرج ثمنُ الدفعة الثابتة من فرق درجتين متجاورتين لـS&P 500 وSPY، عند كلّ قراءة، ومعه نسبةُ الشركات
الصاعدة لحظتَها — ليُحكم على أيّام الهبوط الواسع بسعرٍ مقروءٍ لا محسوب. والعروضُ عند المزوّد متأخّرةٌ ربعَ ساعة فهي وسعرُها من وقتٍ واحد تقريباً."""
import math
import os
import sys

sys.path.insert(0, os.environ.get("APP_ROOT", "/app"))
from app.services import opt_tape as OT                                      # noqa: E402

COST = {.5: (73.5, 68.5), .75: (80.5, 78.0), 1.0: (86.5, 85.5)}             # ثمنُها في عروض QQQ المسجَّلة (صعوداً، هبوطاً) — المستعمَلُ في القياس


def mid(k, i):
    b, a = k[i], k[i + 1]
    return (b + a) / 2 if b is not None and a and a >= b else None


def one(x, up):
    ks = {k[0]: k for k in x["k"]}
    S = x["S"]
    z = sorted(ks)
    both = [k for k in z if mid(ks[k], 1) and mid(ks[k], 4)]
    if len(both) < 5:
        return None
    a = min(both, key=lambda k: abs(k - S))
    F = a + mid(ks[a], 1) - mid(ks[a], 4)                                   # السعرُ الذي بُنيت عليه العروضُ نفسُها
    sg = (mid(ks[a], 1) + mid(ks[a], 4)) / F / .7979
    if abs(F / S - 1) > .01 or not sg:
        return None
    out = [f"{x['t'][11:]} حركة {100 * sg:.2f}٪ صاعدة {up}"]
    for g, i in ((1, 1), (-1, 4)):
        o = []
        for m, c in COST.items():
            K = F * (1 - g * m * sg)
            lo, hi = max([k for k in z if k <= K], default=None), min([k for k in z if k > K], default=None)
            if lo is None or hi is None:
                continue
            p, q = mid(ks[lo], i), mid(ks[hi], i)
            if p is None or q is None:
                continue
            o.append(f"{m}:{100 * abs(p - q) / (hi - lo):.0f}({c[g < 0]:.0f})")
        out.append(("صعود " if g > 0 else "هبوط ") + " ".join(o))
    return " | ".join(out)


for day in OT.days()[-int(os.environ.get("DAYS", "3")):]:
    side = OT.sides(day)
    n = 0
    for x in OT.read(day):
        if x["s"] not in ("^SPX", "SPY") or x["e"] != day or not "14:40" <= x["t"][11:] <= "20:30":
            continue
        near = [f"{u}/{m}" for t, u, m in side if abs(int(t[11:13]) * 60 + int(t[14:]) - int(x["t"][11:13]) * 60 - int(x["t"][14:])) <= 6]
        if s := one(x, near[-1] if near else "—"):
            n += 1
            print(day, x["s"], s)
    print(f"{day}: {n} قراءة، وقراءاتُ جهة السوق {len(side)}")

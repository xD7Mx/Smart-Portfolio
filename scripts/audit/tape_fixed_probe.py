"""‏H304 — كاشف (قراءةٌ فقط): بكم يبيع السوقُ العقدَ الذي يربح ما لم يرتدّ المؤشّر، وهل ربحت قاعدتُه المجمَّدةُ في أيّام الهبوط؟

ثمنُ الدفعة الثابتة (100$) ميلُ أسعار الدرجات المتجاورة حول الحدّ في سجلّ الجلسة (‏D1217) لـS&P 500 وSPY — سعرٌ مقروءٌ لا محسوب، والعروضُ عند
المزوّد متأخّرةٌ ربعَ ساعة. **والقاعدةُ المجمَّدة (2026-12-30، قبل أيّ يومٍ يُحكم به):** أوّلُ قراءةٍ بين 10:25 و13:45 بتوقيت نيويورك هبطت فيها 85٪ من
الشركات فأكثر عن افتتاحها، وثمنُ العقد عندها بزيادة 3$ لا يتجاوز 78$، وحدُّه فوق السعر بـ0.85 من الحركة المتوقَّعة لما بقي من اليوم (من مؤشّر
الخوف عند إغلاق أمس). لا شراءَ فيها ولا أمر: تُقرأ حتى يجتمع لها خمسةَ عشر يوماً."""
import asyncio
import math
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.environ.get("APP_ROOT", "/app"))
from app.services import opt_tape as OT                                      # noqa: E402

COST = {.5: (73.5, 68.5), .75: (80.5, 78.0), 1.0: (86.5, 85.5)}             # ثمنُها في عروض QQQ المسجَّلة (صعوداً، هبوطاً) — المستعمَلُ في القياس
LEFT = ([0, 30, 60, 90, 150, 210, 270, 315, 360, 390], [.8, .72, .655, .6, .515, .43, .375, .31, .2, 0.])      # دقائقُ من الافتتاح، وما بقي من حركة اليوم
SHARE, FAR, CAP, OVER, FEE = .85, .85, 78.0, 3.0, 2.29


def mid(k, i):
    b, a = k[i], k[i + 1]
    return (b + a) / 2 if b is not None and a and a >= b else None


def base(x):
    """(السعرُ الذي بُنيت عليه العروض، حركةُ ما بقي كما سعّرها السوق)."""
    ks = {k[0]: k for k in x["k"]}
    both = [k for k in ks if mid(ks[k], 1) and mid(ks[k], 4)]
    if len(both) < 7:
        return None
    a = min(both, key=lambda k: abs(k - x["S"]))
    f = a + mid(ks[a], 1) - mid(ks[a], 4)
    sg = (mid(ks[a], 1) + mid(ks[a], 4)) / f / .7979
    return (f, sg) if abs(f / x["S"] - 1) < .01 and sg > 0 else None


def fixed(x, K, i):
    """ثمنُ ما يدفع 100$ عند ‏K: ميلُ أسعار أقربِ ستِّ درجاتٍ إليه (‏i = 1 كول، 4 بوت) — ولا شيءَ متى كان الحدُّ خارجها."""
    v = sorted(((k[0], m) for k in x["k"] if (m := mid(k, i)) is not None), key=lambda q: abs(q[0] - K))[:6]
    if len(v) < 4 or not min(k for k, _ in v) <= K <= max(k for k, _ in v):
        return None
    mx, my = sum(k for k, _ in v) / len(v), sum(p for _, p in v) / len(v)
    return max(0.0, min(100.0, 100 * abs(sum((k - mx) * (p - my) for k, p in v) / sum((k - mx) ** 2 for k, _ in v))))


def mins(t):
    n = datetime.fromisoformat(t).replace(tzinfo=timezone.utc).astimezone(OT.NY)
    return n.hour * 60 + n.minute - 570


def left(m):
    a, b = LEFT
    j = next((j for j in range(1, len(a)) if m <= a[j]), len(a) - 1)
    return b[j - 1] + (b[j] - b[j - 1]) * (min(m, 390) - a[j - 1]) / (a[j] - a[j - 1])


def med(v):
    v = sorted(v)
    return v[len(v) // 2]


async def daily(sym):
    from app.services.market_data import market_service as M
    b = await asyncio.wait_for(M.get_bars(sym, "1d"), 60)
    return {str(x["date"])[:10]: float(x["close"]) for x in b or [] if isinstance(x.get("close"), (int, float))}


async def main():
    vix, idx = await daily("^VIX"), await daily("^GSPC")
    tot = []
    for day in OT.days()[-int(os.environ.get("DAYS", "40")):]:
        side, got, first = OT.sides(day), {}, None
        old = [d for d in sorted(idx) if d < day]
        for x in OT.read(day):
            if x["s"] not in ("^SPX", "SPY") or x["e"] != day or not 60 <= mins(x["t"]) <= 330 or not (z := base(x)):
                continue
            f, sg = z
            for g, i in ((1, 1), (-1, 4)):
                for m in COST:
                    if (p := fixed(x, f * (1 - g * m * sg), i)) is not None:
                        got.setdefault((x["s"], g, m), []).append(p)
            near = [(u, n) for t, u, n in side if abs(mins(t) - mins(x["t"])) <= 6]
            if first or x["s"] != "^SPX" or not near or not old or old[-1] not in vix or not 55 <= mins(x["t"]) <= 255 or 1 - near[-1][0] / near[-1][1] < SHARE:
                continue
            exp = .75 * vix[old[-1]] / 1600 * math.exp(-6.1 * math.log(f / idx[old[-1]])) * left(mins(x["t"]))
            K = f * (1 + FAR * exp)
            p = fixed(x, K, 4)
            print(f"   {day} {x['t'][11:]} هبط {1 - near[-1][0] / near[-1][1]:.0%} والحدُّ فوق السعر {100 * (K / f - 1):.2f}٪ وثمنُه {'غير متوفّر' if p is None else f'{p + OVER:.0f}$'} (غلاء {sg / exp:.2f})")
            if p is not None and p + OVER <= CAP:
                first = (K, p + OVER)
        for s in ("^SPX", "SPY"):
            o = [f"{'صعود' if g > 0 else 'هبوط'} " + " ".join(f"{m}:{med(v):.0f}({COST[m][g < 0]:.0f})" for m in COST if (v := got.get((s, g, m)))) for g in (1, -1)]
            print(day, s, "وسيطُ الثمن (والمستعمَلُ في القياس) |", " | ".join(o))
        if first and day in idx:
            r = (100.0 if idx[day] < first[0] else 0.0) - first[1] - FEE
            tot.append(r)
            print(f"{day}: القاعدةُ المجمَّدة {'ربحت' if r > 0 else 'خسرت'} {r:+.0f}$")
    print(f"القاعدةُ المجمَّدة: {len(tot)} يوماً" + (f"، نجح {100 * sum(r > 0 for r in tot) / len(tot):.0f}٪ و{sum(tot) / len(tot):+.1f}$ للعقد" if tot else " — لم يأتِ بعدُ يومُ هبوطٍ واسعٍ في السجلّ"))


asyncio.run(main())

"""‏H305 — جهةُ السوق من عدّة أدواتٍ معاً، تُقرأ محدَّثةً (المالك 2026-12-30: «استخدم أدواتٍ متطوّرة لاكتشاف جهة السوق بشكلٍ محدَّث»).

الأدوات، كلُّها ممّا يُقرأ لحظةَ القرار: لصندوقَي SPY وQQQ خمسُ قراءاتٍ — فوق افتتاحه · فوق إغلاق أمس · فوق متوسّط سعر اليوم (VWAP) · فوق نطاق نصف الساعة الأوّل ·
صافي السيولة (CVD) موجب — ونصيبُ الشركات الكبرى فوق افتتاحها، وفوق متوسّط سعر يومها.
السؤال: أوّلُ لحظةٍ بين 10:30 و14:30 تتّفق فيها على جهةٍ واحدة — أيُكمل SPY إليها حتى 15:50؟ والوحدةُ حركةُ يومه المعتادة. ولا يطبع إلا الخلاصة.
يعمل على الخادم حيث الشموع (‏ibkr_measure)، ومحلّيّاً بـBARS=<مجلّد الشموع>.
"""
import sys
import warnings

warnings.filterwarnings("ignore")
import numpy as np  # noqa: E402

from side_day import CNT, DAY, F, FEW, SHARE, UP, YR, firms  # noqa: E402

N, END, SLOT = len(DAY), 76, list(range(12, 61))                             # 15:50 · وكلُّ خمس دقائق من 10:30 إلى 14:30
S = ("SPY", "QQQ")
c = {s: F[s][:, :, 3] for s in S}
hi, lo, v = ({s: F[s][:, :, k] for s in S} for k in (1, 2, 4))
r = np.log(c["SPY"][1:, -1] / c["SPY"][:-1, -1])
UNIT = np.array([np.std(r[i - 22:i - 2]) if i >= 22 else np.nan for i in range(N)])
READ = {}
for s in S:
    q = np.nan_to_num(v[s])
    READ[s, "الافتتاح"] = c[s] - F[s][:, :1, 0]
    READ[s, "أمس"] = np.vstack([np.full((1, 78), np.nan), c[s][1:] - c[s][:-1, -1:]])
    READ[s, "المتوسط"] = c[s] - np.cumsum((hi[s] + lo[s] + c[s]) / 3 * q, 1) / np.maximum(np.cumsum(q, 1), 1)
    top, low = np.nanmax(hi[s][:, :6], 1)[:, None], np.nanmin(lo[s][:, :6], 1)[:, None]
    READ[s, "النطاق"] = np.where(c[s] > top, 1, np.where(c[s] < low, -1, 0))
    wide = hi[s] - lo[s]
    READ[s, "السيولة"] = np.cumsum(np.where(wide > 0, (2 * c[s] - hi[s] - lo[s]) / np.maximum(wide, 1e-9), 0) * q, 1)
FUND = sum(np.sign(np.nan_to_num(x)) for x in READ.values())                  # ‎−10 … ‎+10
g = np.stack(firms)
q = np.nan_to_num(g[:, :, :, 4])
mean = np.nancumsum(np.nan_to_num((g[:, :, :, 1] + g[:, :, :, 2] + g[:, :, :, 3]) / 3) * q, 2) / np.maximum(np.cumsum(q, 2), 1)
ABOVE = np.where(CNT >= FEW, np.sum((g[:, :, :, 3] > mean) & ~np.isnan(UP), 0) / np.maximum(CNT, 1), np.nan)


def firm(t, h):
    """نصيبُ الشركات في آخر نصف ساعةٍ أُغلقت قبل اللحظة."""
    return t[:, h // 6 - 1]


def way(x, t):
    return np.where(x >= t, 1, np.where(x <= 1 - t, -1, 0))


def first(sig, slots, out=None):
    """(النتيجة، الجهة) لأوّل لحظةٍ اتّفقت فيها، والخروجُ آخرَ اليوم أو متى صار ‏out ضدَّها."""
    R, G = np.full(N, np.nan), np.zeros(N)
    for h in slots:
        w = sig(h)
        m = (G == 0) & (w != 0) & ~np.isnan(UNIT) & ~np.isnan(firm(SHARE, h))
        end = np.full(N, END - 1)
        if out:
            for k in range(h + 6, END, 6):
                x = (end == END - 1) & (w * out(k) < 0)
                end[x] = k - 1
        R[m] = (w * (c["SPY"][np.arange(N), end] / c["SPY"][:, h - 1] - 1) / UNIT)[m]
        G[m] = w[m]
    return R, G


def say(x):
    return f"{len(x):4d} يوماً · {100 * np.mean(x > 0):.0f}% · {np.mean(x):+.3f} (t {np.mean(x) / np.std(x) * len(x) ** .5:+.1f})" if len(x) > 9 else "—"


ERA = {"2017–2019": (YR >= 2017) & (YR <= 2019), "2020–2021": (YR >= 2020) & (YR <= 2021), "2022–2023": (YR >= 2022) & (YR <= 2023), "2024–2026": YR >= 2024}
fund = lambda k: lambda h: np.where(FUND[:, h - 1] >= k, 1, np.where(FUND[:, h - 1] <= -k, -1, 0))                             # noqa: E731
both = lambda a, b: lambda h: np.where(a(h) == b(h), a(h), 0)                                                                 # noqa: E731
opn = lambda t: lambda h: way(firm(SHARE, h), t)                                                                             # noqa: E731
avg = lambda t: lambda h: way(firm(ABOVE, h), t)                                                                             # noqa: E731
RULE = {"الشركات وحدها 60%": opn(.6), "الشركات وحدها 85%": opn(.85), "الصندوقان 8 من 10": fund(8), "الصندوقان 10 من 10": fund(10),
        "الصندوقان 8 + الشركات 60%": both(fund(8), opn(.6)), "الصندوقان 10 + الشركات 60%": both(fund(10), opn(.6)),
        "الصندوقان 10 + الشركات فوق متوسطها 60%": both(fund(10), avg(.6)), "الصندوقان 10 + الشركات فوق متوسطها 70%": both(fund(10), avg(.7)),
        "الصندوقان 10 + الاثنتان 60%": both(both(fund(10), opn(.6)), avg(.6))}
if __name__ == "__main__":
    print(f"{N} جلسة · {DAY[0]} → {DAY[-1]} · {len(firms)} شركة")
    for nm, slots in (("كلَّ نصف ساعة", SLOT[::6]), ("كلَّ خمس دقائق", SLOT)) if "all" in sys.argv[1:] else ():
        print("══", nm)
        for n, f in RULE.items():
            R, G = first(f, slots)
            ok = ~np.isnan(R) & (YR >= 2017)
            print(f"{n}: " + " ‖ ".join(f"{e} {say(R[m & ok])}" for e, m in ERA.items()) + f" ‖ الكل {say(R[ok])} ‖ شراء {say(R[ok & (G > 0)])} · بيع {say(R[ok & (G < 0)])}")
    print("══ والجهةُ ثابتةٌ قبل الدخول (الصندوقان 10 + الشركات 60%، تُقرأ كلَّ خمس دقائق)")
    base = RULE["الصندوقان 10 + الشركات 60%"]
    trend = np.full(N, np.nan)
    day = c["SPY"][:, -1]
    for i in range(20, N):
        trend[i] = np.sign(day[i - 1] - day[i - 20:i].mean())
    still = lambda k: lambda h: np.where(np.abs(sum(base(h - j) for j in range(k))) == k, base(h), 0)                           # noqa: E731
    for k in (1, 2, 3, 4, 6):
        R, G = first(still(k), [h for h in SLOT if h - k + 1 >= 12])
        ok = ~np.isnan(R) & (YR >= 2017)
        print(f"{k * 5 - 5} دقيقة: " + " ‖ ".join(f"{e} {say(R[m & ok])}" for e, m in ERA.items()) + f" ‖ الكل {say(R[ok])} ‖ مع اتجاه 20 يوماً {say(R[ok & (G == trend)])} · عكسَه {say(R[ok & (G == -trend)])}")
    for a, b in ((12, 24), (12, 36), (24, 36), (36, 60)):
        R, G = first(still(2), [h for h in range(a, b + 1)])
        ok = ~np.isnan(R) & (YR >= 2017)
        print(f"الدخولُ من {9 + (30 + a * 5) // 60}:{(30 + a * 5) % 60:02d} إلى {9 + (30 + b * 5) // 60}:{(30 + b * 5) % 60:02d}: " + " ‖ ".join(f"{e} {say(R[m & ok])}" for e, m in ERA.items()) + f" ‖ الكل {say(R[ok])}")
    sys.exit()

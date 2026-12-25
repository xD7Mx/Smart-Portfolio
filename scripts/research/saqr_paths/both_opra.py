"""‏H196 — هل يعرف السوقُ ما تعرفه إشاراتُ النهار؟ ثمنُ عقود اليوم نفسِه على QQQ من OPRA الفعليّة أمام ثمننا المحسوب، حين تكون الإشارةُ قائمة.

المصدر: ‏Ayman Amarouche، github.com/aymanokoji/0DTE_QQQ_OPTIONS (من ‏Databento OPRA)، ‏96 جلسةً من نوفمبر 2025 إلى يونيو 2026 — بلا رخصةٍ منشورة،
فيُقرأ للقياس ولا يُنسخ شيءٌ منه في المستودع. فيه ثمنُ شراء الكول وحدَه من 10:00 إلى 14:45. من كلّ لحظةٍ تُقرأ الحركةُ التي يسعّرها السوق
(أفضلُ ما يوافق كلَّ الأسعار حول السوق، مع إزاحةٍ صغيرةٍ لسعر السوق إن أُخذ في لحظةٍ أخرى)، ثمّ تُقسم على حركة نموذجنا في اللحظة نفسِها.

    BARS=<الشموع> python both_opra.py <مجلّد الملفّات>"""
import csv
import glob
import sys

SRC = sys.argv[1]
sys.argv = ["x", "QQQ"]
import numpy as np                              # noqa: E402

import both_sides as B                          # noqa: E402

G = {}
for p in glob.glob(SRC + "/**/*.csv", recursive=True):
    for r in csv.DictReader(open(p)):
        G.setdefault((r["date"], r["entry_hour"]), []).append((float(r["strike"]), float(r["entry_ask"]), float(r["qqq_entry"]), float(r["qqq_close"])))
s = B.Fund("QQQ")
ix, f = {str(d): i for i, d in enumerate(s.ds)}, s.first()
SH, M = np.meshgrid(np.arange(-.002, .00201, .0004), np.arange(.5, 2.21, .06), indexing="ij")
R = []
for (d, h), L in sorted(G.items()):
    i = ix.get(d)
    k = (int(h[:2]) * 60 + int(h[3:]) - 570) // 5 - 1
    if i is None or np.isnan(s.v1[i, k]):
        continue
    S, E = L[0][2], L[0][3]
    z = np.array(sorted((a, b) for a, b, _, _ in L if abs(a / S - 1) < .01))
    if len(z) < 8:
        continue
    v = s.v1[i, k] * np.interp((k + 1) / 12, B.HH, B.FIX[.0])
    q = B.opt((S * (1 + SH))[..., None], z[:, 0], (v * M)[..., None], True)
    e = np.abs(q + np.maximum(.01, .01 * q) - z[:, 1]).mean(-1)
    a, b = np.unravel_index(e.argmin(), e.shape)
    R.append((i, k, M[a, b], e[a, b], s.tot[i, k], v, S, E, f[i]))
A = np.array(R, float)
A = A[A[:, 3] < .12]
rt, tot = A[:, 2], A[:, 4]
print(f"{len(set(A[:, 0]))} جلسةً · {len(A)} لحظة · خطأُ المطابقة الوسيط {100 * np.median(A[:, 3]):.1f} سنت")
for nm, m in (("كلُّ اللحظات", tot > -99), ("السبعُ هابطة (‏H164 والبوت)", tot <= -7), ("خمسٌ هابطة فأكثر", tot <= -5), ("بين بين", np.abs(tot) < 3), ("خمسٌ صاعدة فأكثر (أخضرُ CVD)", tot >= 5), ("السبعُ صاعدة", tot >= 7)):
    x = rt[m]
    days = len(set(A[m, 0]))
    print(f"  {nm}: {m.sum()} لحظةً في {days} يوماً · الحركةُ المسعَّرة على حركتنا: الربع {np.percentile(x, 25):.2f} والوسيط {np.median(x):.2f} والثلاثةُ أرباع {np.percentile(x, 75):.2f}")


def back(dear, nm, sel, legs, off, ex=77):
    """النظريّةُ على كلّ التاريخ (مؤشّرُ اليوم الواحد منذ 2024) بالثمن الذي ظهر هنا."""
    i, c, p = s.trade(sel, real=True, dear=dear, legs=legs, off=off, ex=ex)
    r = p / c
    print(f"  {nm} والثمنُ ‎×{dear:.2f}: {len(r)} يوماً، {100 * r.mean():+.0f}٪ (t {r.mean() / r.std() * len(r) ** .5:+.1f})")


g = np.median(rt[tot <= -7])
print("وعلى أيّام الإشارة كلِّها منذ مارس 2024:")
for w in (1.0, g):
    back(w, "كولٌ وبوتٌ معاً", f, (True, False), .0025)
    back(w, "البوتُ وحدَه إلى 15:55", f, (False,), .0025, 76)

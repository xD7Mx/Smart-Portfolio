"""مستوى جاما صانع السوق على S&P 500 (‏H102): هل يهدأ الغدُ حين ترتفع، وهل يصير ذلك ربحاً على العقد الثنائيّ بعد سعره وعمولته؟
البياناتُ الملفُّ العامّ squeezemetrics.com/monitor/static/DIX.csv (يوميّ منذ 2011) في data/DIX.csv — لا يُرفع إلى المستودع."""
import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import range_daily as R

F = 740.0


def rank(D, lag):
    """رتبةُ الجاما (مقسومةً على مربّع المؤشّر) بين آخر 252 جلسة — ‏lag=1 قيمةُ الأمس."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "DIX.csv"), encoding="utf-8") as f:
        g = {r["date"]: float(r["gex"]) / float(r["price"]) ** 2 for r in csv.DictReader(f)}
    v = np.array([g.get(str(d), np.nan) for d in D.d])
    o = np.full(len(v), np.nan)
    for i in range(260, len(v)):
        w = v[i - 251 - lag:i + 1 - lag]
        w = w[~np.isnan(w)]
        if len(w) > 200 and not np.isnan(v[i - lag]):
            o[i] = (w < v[i - lag]).mean()
    return o


def pl(D, i, z, right, fee):
    """ربحُ عقدٍ واحدٍ بالدولار: يُشترى آخرَ الجلسة عند ‏z من الحركة المتوقَّعة ويُحسم بإغلاق الغد."""
    sg = D.v1[i] / 100 / 252 ** .5
    k = round(F * np.exp(z * sg) * 2) / 2
    s = F * np.exp(D.x1[i])
    return 100. * (s >= k if right == "C" else s < k) - 100 * R.ask(F, k, .9 * sg, -.10, right) - fee


def main():
    D = R.Days()
    ok = ~np.isnan(D.x1)
    for name, m, right, z in (("كول: جاما اليوم في أعلى عُشرٍ بلا قوّة", ~D.sig & (rank(D, 0) >= .9), "C", -.8),
                              ("بوت: جاما الأمس في أعلى عُشرٍ بلا قوّة", ~D.sig & (rank(D, 1) >= .9), "P", .8)):
        for fee in (.18, 2.5):
            a = np.array([pl(D, i, z, right, fee) for i in np.where(m & ok)[0]])
            print(name, f"· عمولة {fee}$ · {len(a)} يوماً · نجاح {(a > 0).mean() * 100:.1f}% · متوسط {a.mean():+.1f}$ · t {a.mean() / a.std() * len(a) ** .5:.2f}")


if __name__ == "__main__":
    main()

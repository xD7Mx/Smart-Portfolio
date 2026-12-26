"""‏H228 — إثباتُ شرط الإشارة على إشارات المنافس المؤرَّخة: كم شمعةً بين تلاقي المتوسّطين والشمعة المعدّة.

كلُّ سطرٍ من صوره: قمّةُ الشمعة المعدّة وقاعُها كما يخرجان من «التأكيد» و«الإلغاء»، ونوعُ شموع الرسم. والمقصودُ حين تأتي إشارةٌ جديدة: سطرٌ يُضاف ويُعاد الفحص.
«استُنتج منها» دخلت في البحث عن الطول، و«لم تدخل» ظهرت بعده. وقاعُ مصرف الريّاض والراجحي وقمّتاهما في الرسم معدَّلةٌ بتوزيعٍ لاحق، فالقمّةُ هنا من شموع Yahoo قبل التعديل.
وخارجَ الجدول أربعُ شموعٍ ليمونيّة على رسومه بلا «تأكيد» ولا «إلغاء» (‏MSTR يومَي 9 و17 ديسمبر، MU يومَ 30 نوفمبر، COIN يومَ 31 يوليو) لا يقع التلاقي عندها.
    BARS=<شموع 5 دقائق SPY وQQQ> python3 rival_when.py <مجلّد ملفّات Yahoo>
"""
import json
import os
import sys

import numpy as np
import pandas as pd

LABELS = [  # السهم، الملفّ، الإطار، هايكن؟، الجهة، الشمعةُ المعدّة، قمّتها، قاعها، دخلت في الاستنتاج؟
    ("ORCL", "ORCL_1d", "D", 0, 1, "2026-04-15", 172.56, 166.21, 1), ("مصرف الريّاض", "S1060_1d", "D", 1, 1, "2025-12-10", 32.16, 31.40, 1), ("مصرف الريّاض", "S1060_1d", "D", 1, 1, "2026-03-08", 34.76, 33.83, 1),
    ("IBIT", "IBIT_1d", "W", 1, -1, "2025-11-17", 59.21, 46.68, 1), ("QQQ", "QQQ", 15, 0, -1, "2026-06-25 10:15", 714.65, 709.68, 1), ("SPX", "GSPC_1h", 60, 0, 1, "2026-07-06 10:30", 7535.62, 7518.64, 1),
    ("LRCX", "LRCX_15x", 15, 0, 1, "2026-12-23 13:15", 178.42, 177.78, 1), ("HD", "HD_15x", 15, 0, 1, "2026-12-23 13:15", 331.09, 330.14, 1), ("AAPL", "AAPL_15x", 15, 0, 1, "2026-12-23 12:30", 342.03, 341.53, 1),
    ("QCOM", "QCOM_15x", 15, 0, 1, "2026-12-23 09:30", 163.91, 160.24, 1), ("الراجحي", "S1120_1d", "D", 1, 1, "2026-03-25", 70.13, 68.02, 1), ("SPY", "SPY", 30, 1, -1, "2026-06-17 15:00", 747.93, 741.78, 1),
    ("AMZN", "AMZN_1d", "D", 1, 1, "2026-04-10", 240.43, 222.89, 0), ("AMZN", "AMZN_1d", "D", 1, -1, "2026-06-12", 243.36, 233.59, 0), ("MSFT", "MSFT_1h", 240, 1, 1, "2026-04-13 12:30", None, None, 0)]


def load(d, f, m):
    if f in ("SPY", "QQQ"):
        q = pd.read_csv(os.path.join(os.environ["BARS"], f + ".csv.gz")).rename(columns={"o": "open", "h": "high", "l": "low", "c": "close"})
        q["t"] = pd.to_datetime(q.t, unit="s", utc=True).dt.tz_convert("America/New_York")
        q = q[q.t >= "2026-04-01"]
    else:
        r = json.load(open(os.path.join(d, f + ".json")))["chart"]["result"][0]
        q = pd.DataFrame({"t": pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("America/New_York"), **{k: r["indicators"]["quote"][0][k] for k in ("open", "high", "low", "close")}}).dropna()
    n = q.t.dt.hour * 60 + q.t.dt.minute
    if m == "D":
        return q.assign(k=q.t.dt.strftime("%Y-%m-%d")).reset_index(drop=True)
    if m == "W":
        by = [q.t.dt.strftime("%G-%V")]
    else:
        a = 570 if m in (30, 60) or f == "QQQ" else 240
        q = q[(n >= a) & (n < (960 if a == 570 else 1200))]
        by = [q.t.dt.date, ((n - a) // m)[q.index]]
    g = q.groupby(by).agg(t=("t", "first"), open=("open", "first"), high=("high", "max"), low=("low", "min"), close=("close", "last")).reset_index(drop=True)
    return g.assign(k=g.t.dt.strftime("%Y-%m-%d" if m == "W" else "%Y-%m-%d %H:%M"))


def main(d):
    sys.argv = ["x", "-", d]
    from rival_signal import cross, haiken
    near, rate = {0: [], 1: []}, []
    for nm, f, m, ha, s, at, hi, lo, used in LABELS:
        x = load(d, f, m)
        a = [x[k].to_numpy(float) for k in ("open", "high", "low", "close")]
        a = haiken(*a) if ha else a
        i = int(np.where(x.k == at)[0][0])
        ok = hi is None or (abs(a[1][i] - hi) < .012 and abs(a[2][i] - lo) < .012)
        c = np.where(cross(*a, s))[0]
        b = c[c <= i + 1]
        w = i - b[-1] if len(b) else 99
        near[used].append(w)
        rate.append(len(c) / max(1, len(x) - 42))
        print(f"{nm} {'كول' if s > 0 else 'بوت'} {at}: الشمعةُ {'بيومها فقط بلا رقمٍ واضح' if hi is None else 'مطابقة' if ok else 'غيرُ مطابقة'} · التلاقي قبلها بـ{w} شمعة")
    for u, t in ((1, "استُنتج منها"), (0, "لم تدخل في الاستنتاج")):
        print(f"{t}: {sum(0 <= w <= 2 for w in near[u])} من {len(near[u])} خلال شمعتين من التلاقي")
    print(f"والتلاقي مرّةً كلّ {1 / np.mean(rate):.0f} شمعة — فالمتوقَّعُ صدفةً {100 * 3 * np.mean(rate):.0f}٪ من الشموع")


if __name__ == "__main__":
    main(sys.argv[1])

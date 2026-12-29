"""‏H280 — «قوّةُ التراجع على الأطر»: كولٌ واحدٌ قصيرُ العمر، يُشترى آخرَ الجلسة ويُباع بأمر جني ربح (المالك 2026-12-29:
«فتحديد الاطار يجب ان يتناسب مع الخطة لزمن العقد نفسه»، «يحللها … فيخرج بخلطة»).

رقمٌ واحد: متوسّطُ ‏RSI (‏2 و5 و14) على شموع 65 و130 و195 دقيقة لصندوقَي SPY وQQQ معاً، وكلاهما فوق متوسّط 200 يوم. دون 30 = تراجعٌ اتّفقت عليه الأطر.
العقد: كولٌ عند السعر، أوّلُ انتهاءٍ بعد يومين أو ثلاثة. الخروج: ‏9:35 إن بلغ عرضُه ‎+10٪ بِيع (وإن فتح فوق ‎+25٪ حُرس بوقفٍ متحرّكٍ يعيد ربعَ ربحه إلى
الإغلاق)، وإلا أمرُ جني ربحٍ معلَّقٌ عند ‎+10٪، وإلا يُباع قبل إغلاق آخر جلسةٍ له — لا يبقى عقدٌ إلى ما بعد انتهائه.
الثمنُ هنا محسوبٌ من مؤشّر الخوف: تقلّبُ العقد = ‏K × ‏VIX، و‏K من العروض المسجَّلة في أيّام الإشارة (‏SPY ‏0.91 · ‏QQQ ‏1.17)، ويستجيب للسعر في لحظته؛ والعمولةُ 2.29$ لكلّ أمر.
يعمل على الخادم حيث شموعُ 2006–2016 التي لم تدخل الاختيار (‏ibkr_measure)، ومحلّيّاً بـBARS=<مجلّد الشموع>.
"""
import csv
import datetime as dt
import gzip
import math
import os
import sys
from zoneinfo import ZoneInfo

import numpy as np

BARS = os.environ.get("BARS", "/d")
HERE = os.path.dirname(os.path.abspath(sys.argv[0])) if os.path.exists(sys.argv[0]) else os.getcwd()
NY = ZoneInfo("America/New_York")
SYM = {"SPY": (738.0, .91, -6.1), "QQQ": (670.0, 1.17, -3.4)}               # السعرُ اليوم · ‏K · استجابةُ التقلّب للسعر
FEE, TQ = 2.29, .2418                                                       # عقدُ TQQQ ≈ 0.2418 من عقد QQQ (حركتُه ثلاثةُ أضعافٍ وسعرُه 54$)
NN = np.vectorize(lambda x: .5 * (1 + math.erf(x / 2 ** .5)), otypes=[float])


def vix():
    out = {}
    for ln in open(os.path.join(HERE, "vix_close.txt"), encoding="utf-8"):
        if ln[:1] != "#":
            y, *v = ln.split()
            out.update({dt.date(int(y), int(x[:2]), int(x[2:4])): float(x[5:]) for x in v})
    return out


def load(name):
    days = {}
    with gzip.open(os.path.join(BARS, name + ".csv.gz"), "rt") as f:
        for r in csv.DictReader(f):
            t = dt.datetime.fromtimestamp(int(r["t"]), NY)
            k = (t.hour * 60 + t.minute - 570) // 5
            if 0 <= k < 78:
                days.setdefault(t.date(), {})[k] = [float(r[x]) for x in ("o", "h", "l", "c")]
    ds = [d for d in sorted(days) if len(days[d]) >= 70 and 0 in days[d] and 77 in days[d]]
    A = np.full((len(ds), 78, 4), np.nan)
    for i, d in enumerate(ds):
        for k, v in days[d].items():
            A[i, k] = v
        for k in range(1, 78):
            if np.isnan(A[i, k, 0]):
                A[i, k] = A[i, k - 1, 3]
    return ds, A


def strength(A, at):
    """متوسّطُ RSI التسعة بسعر الشمعة ‏at (‏75 = ‏15:50 · ‏77 = الإغلاق): ما قبل اليوم بإغلاق شموعه، واليومُ بشموعه المكتملة ومعها الجارية."""
    C, n = A[:, :, 3], len(A)
    tot = np.zeros(n)
    for size in (13, 26, 39):
        z = C[:, size - 1::size].copy()
        m, flat = z.shape[1], z.ravel()
        for p in (2, 5, 14):
            up = dn = 0.0
            st = np.zeros((len(flat) + 1, 2))
            for j in range(1, len(flat)):
                ch = flat[j] - flat[j - 1]
                up, dn = up + (max(ch, 0) - up) / p, dn + (max(-ch, 0) - dn) / p
                st[j + 1] = up, dn
            k = np.arange(n) * m + m - 1                                    # الشمعةُ الأخيرةُ من اليوم: جاريةٌ حتى الإغلاق
            ch = C[:, at] - flat[np.maximum(k - 1, 0)]
            u, w = st[k, 0], st[k, 1]
            u, w = u + (np.maximum(ch, 0) - u) / p, w + (np.maximum(-ch, 0) - w) / p
            tot += 100 - 100 / (1 + u / np.maximum(w, 1e-12))
    day, now = C[:, 77], C[:, at]
    cs, ma = np.cumsum(np.r_[0, day]), np.full(n, np.nan)
    ma[199:] = (cs[199:n] - cs[:n - 199] + now[199:]) / 200
    return tot / 9, now > ma


def bs(S, K, s):
    s = np.maximum(s, 1e-5)
    d = np.log(S / K) / s + s / 2
    return np.maximum(S * NN(d) - K * NN(d - s), 0)


def trade(i, A, ds, vx, sym, days, H=3, dear=1.0, hs=.02, g=.10, G=.25, back=.25):
    """صفقةٌ واحدة: (ما دُفع، ما قُبض، جلساتُ الإمساك) بسعر صندوق اليوم."""
    px, k, beta = SYM[sym]
    end = next(d for d in (ds[i] + dt.timedelta(days=x) for x in range(days, days + 6)) if d.weekday() < 5)
    n = sum(1 for d in ds[i + 1:i + 9] if d <= end)
    if n < 1 or i + n >= len(ds) or not np.isfinite(vx[i]):
        return None
    f, K = px / A[i, 77, 3], round(px)
    sg = k * vx[i] / 100 / 252 ** .5 * dear
    a = float(bs(np.array([px]), K, np.array([sg * n ** .5]))[0]) + hs
    pv = px
    for j in range(1, min(H, n) + 1):
        b, on, pk = A[i + j] * f, False, 0.0
        left = np.maximum(n - (j - 1) - .22 - .78 * (np.arange(78) + .5) / 78, 1e-3) ** .5
        v = [np.maximum(bs(b[:, z], K, sg * np.exp(beta * np.log(b[:, z] / pv)) * left) - hs, 0) for z in range(4)]
        for h in range(78):
            if h == 0:
                if v[3][0] >= a * (1 + G):
                    on, pk = True, v[3][0]
                elif v[3][0] >= a * (1 + g):
                    return a, v[3][0], j
            elif on:
                lv = max(a * (1 + g), a + (pk - a) * (1 - back))
                if v[2][h] <= lv:
                    return a, min(v[0][h], lv), j
                pk = max(pk, v[1][h])
            elif max(v[0][h], v[1][h]) >= a * (1 + g):
                return a, max(v[0][h], a * (1 + g)), j
        if on or j == min(H, n):
            return a, v[3][76], j                                           # البيعُ 15:55 — قبل الإغلاق
        sg, pv = sg * math.exp(beta * math.log(b[77, 3] / pv)), b[77, 3]


def book(sig, A, ds, vx, sym, days, **kw):
    out, busy = [], -1
    for i in np.where(sig)[0]:
        if i >= max(busy, 200):
            r = trade(i, A, ds, vx, sym, days, **kw)
            if r:
                out.append((ds[i], *r))
                busy = i + r[2]
    return out


def say(rows, scale=1.0, spread=0.0):
    if len(rows) < 6:
        return f"{len(rows):3d} —"
    a, v = (np.array([r[k] for r in rows]) for k in (1, 2))
    a, v = a * scale + spread / 2, np.maximum(v * scale - spread / 2, 0)
    p = 100 * (v - a) - FEE - np.where(v > .02, FEE, 0)
    q = p / (100 * a + FEE)
    return f"{len(p):3d} نجح {100 * (p > 0).mean():3.0f}٪ {100 * q.mean():+5.1f}٪ t{q.mean() / q.std(ddof=1) * len(q) ** .5:+.1f} {p.mean():+4.0f}$ من {100 * np.median(a):.0f}$"


if __name__ == "__main__":
    V, D = vix(), {}
    for s in ("SPY-old", "QQQ-old", "SPY", "QQQ"):
        if os.path.exists(os.path.join(BARS, s + ".csv.gz")):
            ds, A = load(s)
            D[s] = (ds, A, {at: strength(A, at) for at in (75, 77)})
            print(s, len(ds), ds[0], ds[-1], flush=True)
    for old in ("-old", ""):
        if "SPY" + old not in D or "QQQ" + old not in D:
            continue
        eras = ((2006, 2009), (2010, 2012), (2013, 2016)) if old else ((2016, 2021), (2022, 2025), (2026, 2026))
        J = {}
        for at in (75, 77):
            m = [{d: (z if u else np.nan) for d, z, u in zip(D[s + old][0], *D[s + old][2][at])} for s in ("SPY", "QQQ")]
            J[at] = {d: (m[0][d] + m[1].get(d, np.nan)) / 2 for d in m[0]}
        for at, nm in ((77, "الإغلاق"), (75, "15:50")) if old else ():                              # الأيّامُ وحدَها — لتُسعَّر بالعروض المسجَّلة خارج الخادم
            print(f"أيّامُ الإشارة ({nm}):", " ".join(f"{d:%y%m%d}:{z:.0f}" for d, z in sorted(J[at].items()) if z < 45), flush=True)
        for s in ("QQQ", "SPY"):
            ds, A, _ = D[s + old]
            vx = np.array([V.get(d, np.nan) for d in ds])
            by = lambda r, **kw: " | ".join(f"{a}–{b} " + say([x for x in r if a <= x[0].year <= b], **kw) for a, b in eras)       # noqa: E731
            print("═", s + old)
            for at, nm in ((77, "الإغلاق"), (75, "15:50")):
                j = np.array([J[at].get(d, np.nan) for d in ds])
                for lo, hi in ((0, 30), (0, 45), (45, 70), (70, 100)) if at == 77 else ((0, 30),):
                    sig = (j >= lo) & (j < hi)
                    if (lo, hi) != (0, 30):
                        print(f"  {nm} · القوّةُ {lo}–{hi} · 3 أيّام:", by(book(sig, A, ds, vx, s, 3)))
                        continue
                    for lab, days, kw in (("3 أيّام", 3, {}), ("يومان", 2, {}), ("أسبوع، 3 جلسات", 6, {}), ("أسبوع، 5 جلسات", 6, {"H": 5}), ("3 أيّام، ثابتٌ 10٪", 3, {"G": 9}), ("3 أيّام، أغلى 15٪", 3, {"dear": 1.15})):
                        r = book(sig, A, ds, vx, s, days, **kw)
                        print(f"  {nm} · القوّةُ دون 30 · {lab}:", by(r), " ‖ بعقد TQQQ: " + by(r, scale=TQ, spread=.02) if s == "QQQ" else "", flush=True)
            j = np.array([J[77].get(d, np.nan) for d in ds])
            for nm, m in (("القوّةُ دون 30", j < 30), ("كلُّ يومٍ صاعد", np.isfinite(j))):
                x = [(100 * (A[i + 1, 0, 3] / A[i, 77, 3] - 1), 100 * (A[i + 1, 77, 3] / A[i, 77, 3] - 1), 100 * (A[i + 3, 77, 3] / A[i, 77, 3] - 1)) for i in np.where(m)[0] if i + 3 < len(ds)]
                x = np.array(x)
                print(f"  حركةُ الصندوق بعد «{nm}» ({len(x)} يوماً): " + " · ".join(f"{k} {x[:, z].mean():+.2f}٪ (صعد {100 * (x[:, z] > 0).mean():.0f}٪، t{x[:, z].mean() / x[:, z].std() * len(x) ** .5:+.1f})" for z, k in enumerate(("9:35 غداً", "إغلاقُ الغد", "بعد ثلاثة أيّام"))), flush=True)

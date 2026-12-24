"""‏H164 — «العقدان معاً»: يومَ يتّفق المحورُ والأطرُ السبعةُ على الهبوط يُشترى كولٌ وبوتٌ لليوم نفسِه، ويُمسكان إلى الإغلاق بلا وقفٍ ولا هدف.

المالك 2026-12-24: «اريد نظريات نثبتها بانفسنا تصنع الربحية بنسبة قوية». أصلُها فكرةُ وكيلٍ أرسلها المالك (عقدان بهدف 100٪ ووقف 50٪) خسرت كما كُتبت،
و‏H161 (الإشارةُ تعرف أنّ اليوم يتحرّك لا أنّه يهبط). القراءاتُ السبع من ‏flow_agree.py، والدخولُ عند افتتاح الشمعة التالية، بين 10:00 و14:00.
الثمنُ بطريقين: مؤشّرُ اليوم الواحد لحظتَها مضبوطاً على عقود 21 و22 ديسمبر الفعليّة (منذ مارس 2024)، ومؤشّرُ الخوف (منذ 2016). وفوقه سنتٌ أو 1٪ لكلّ عقد، وعمولةُ 2.29$ لكلّ أمر.

    python3 scripts/research/saqr_paths/both_sides.py [SPY QQQ …]
"""
import json
import math
import os
import sys

WHO = [x for x in sys.argv[1:] if x.isupper()] or ["SPY", "QQQ"]
sys.argv = sys.argv[:1]
import datetime as dt                            # noqa: E402

import numpy as np                              # noqa: E402

import flow_agree as F                           # noqa: E402
import flow_spread as FS                         # noqa: E402

AT, FAC = [.25, .5, 1, 1.5, 2, 3, 4, 5], [.87, .83, .745, .655, .58, .46, .34, .25]            # ما بقي من اليوم من تباين مؤشّر اليوم الواحد
HH = [.5, 1.5, 2.5, 3.5, 4.5]                                                                   # ساعاتٌ بعد الافتتاح
FIX = {.0: [1, .98, 1, 1.03, 1.08], .0025: [1.02, .98, 1.02, 1.08, 1.18], .005: [1.05, 1.05, 1.15, 1.30, 1.53]}   # الفعليُّ إلى المحسوب، بُعداً وساعةً
MULT = {"SPY": 1.0, "QQQ": 1.37, "IWM": 1.10}
F.LEVEL.setdefault("IWM", 266.0)
NN = np.vectorize(lambda x: .5 * (1 + math.erf(x / 2 ** .5)), otypes=[float])


def opt(S, K, s, call):
    s = np.maximum(s, 1e-6)
    d = np.log(S / K) / s + s / 2
    v = S * NN(d) - K * NN(d - s)
    return np.maximum(v if call else v - S + K, 0)


def hours():
    r, h = json.load(open(os.path.join(F.HERE, "data", "daily", "VIX1D_1h.json")))["chart"]["result"][0], {}
    for t, x in zip(r["timestamp"], r["indicators"]["quote"][0]["open"]):
        z = dt.datetime.fromtimestamp(t, F.NY)
        if x and z.minute == 30:
            h.setdefault(z.date(), {})[z.hour + .5] = x
    return h


class Fund:
    def __init__(s, sym):
        s.sym, s.L = sym, F.LEVEL[sym]
        s.ds, s.A, s.sg = FS.sigma(sym)
        s.tot, s.n, s.yr = F.agree(s.A).sum(2), len(s.ds), np.array([d.year for d in s.ds])
        s.v1, H, a = np.full((s.n, 78), np.nan), hours(), (np.arange(78) + 1) / 12
        for i, d in enumerate(s.ds):
            h = H.get(d) or {}
            if len(h) >= 4:
                s.v1[i] = np.interp(9.5 + a, sorted(h), [h[x] for x in sorted(h)]) / 100 / math.sqrt(252) * MULT[sym] * np.interp(a, AT, FAC)

    def first(s, need=7, lo=5, hi=54, mode="dn"):
        m = {"dn": s.tot <= -need, "up": s.tot >= need, "all": np.ones_like(s.tot, bool)}[mode].copy()
        m[:, :lo] = m[:, hi:] = False
        f = np.where(m.any(1), m.argmax(1), -1)
        f[:60] = -1
        return f

    def trade(s, f, off=.0025, delay=1, ex=77, real=True, dear=1.0, legs=(True, False)):
        """(اليوم، ثمنُ الأمر، صافي ربحه) — ‏ex=77 يعني الإمساكَ إلى الإغلاق فلا أمرَ بيع."""
        i = np.where(f >= 0)[0]
        k = f[i]
        sg = (s.v1 if real else s.sg)[i, k]
        ok = ~np.isnan(sg) & (k + delay < ex)
        i, k, sg = i[ok], k[ok], sg[ok] * dear
        if real:
            sg = sg * np.interp((k + 1) / 12, HH, FIX.get(off, FIX[.005]))
        e, c, v = k + delay, np.zeros(len(i)), np.zeros(len(i))
        S1 = s.L / s.A[i, e, 0] * s.A[i, ex, 3]
        for call in legs:
            K = np.round(s.L * (1 + off if call else 1 - off))
            s2 = sg if real else sg * (1 - .08 * np.clip(np.log(K / s.L) / sg, -2.5, 2.5))
            p = opt(s.L, K, s2 * np.sqrt((78 - e) / (77 - k)), call)
            c += p + np.maximum(.01, .01 * p)
            q = opt(S1, K, s2 * np.sqrt((77 - ex) / (77 - k)), call) if ex < 77 else np.maximum(S1 - K if call else K - S1, 0)
            v += np.maximum(q - np.maximum(.01, .01 * q), 0) if ex < 77 else q
        return i, 100 * c, 100 * (v - c) - 2.29 * len(legs) * (2 if ex < 77 else 1.5)

    def line(s, nm, t):
        i, c, p = t
        if len(i) < 20:
            return f"  {nm}: {len(i)} فقط"
        r, y = p / c, s.yr[i]
        e = lambda a, b: f"{100 * r[(y >= a) & (y <= b)].mean():+.0f}" if ((y >= a) & (y <= b)).sum() > 5 else "—"      # noqa: E731
        return (f"  {nm}: {len(r)} يوماً، ثمن {np.median(c):.0f}$، نجح {100 * (p > 0).mean():.0f}٪، {p.mean():+.0f}$ و{100 * r.mean():+.1f}٪ (t {r.mean() / r.std() * len(r) ** .5:+.1f})، "
                f"بلا أفضل 3٪ {100 * np.sort(r)[:-max(3, int(.03 * len(r)))].mean():+.0f} · حتى 2019 {e(0, 2019)} · 20–22 {e(2020, 2022)} · 23–24 {e(2023, 2024)} · 25–26 {e(2025, 2099)}")


def others(s):
    """عشرُ علاماتٍ أخرى ليومٍ «يتحرّك أكثر ممّا سُعّر» — لتُقارَن بالاتّفاق."""
    A, n, C = s.A, s.n, s.A[:, :, 3]
    pc, m20 = np.r_[np.nan, C[:-1, 77]], lambda x: np.array([np.nan] * 20 + [np.nanmean(x[i - 20:i]) for i in range(20, n)])
    rg, dr, v6 = np.log(A[:, :6, 1].max(1) / A[:, :6, 2].min(1)), np.log(A[:, :, 1].max(1) / A[:, :, 2].min(1)), A[:, :6, 4].sum(1)
    day, gap = np.r_[np.nan, np.log(C[1:, 77] / C[:-1, 77])], np.log(A[:, 0, 0] / pc)
    sd = np.array([np.nan] * 20 + [np.nanstd(day[i - 20:i]) for i in range(20, n)])

    def at(m, k=6):
        f = np.where(np.nan_to_num(m, nan=0).astype(bool), k, -1)
        f[:60] = -1
        return f
    return {"نصفُ ساعةٍ أولى أوسع 1.6 من معتادها": at(rg > 1.6 * m20(rg)), "نصفُ ساعةٍ أولى أضيق من 0.6": at(rg < .6 * m20(rg)), "حجمُها 1.5 ضعف": at(v6 > 1.5 * m20(v6)),
            "فجوةُ هبوطٍ فوق انحراف": at(gap < -sd), "فجوةُ صعودٍ فوق انحراف": at(gap > sd), "أمسِ هبط فوق انحرافين": at(np.r_[np.nan, (day / sd)[:-1]] < -2),
            "أمسِ أضيقُ يومٍ في سبعة": at(np.array([i > 7 and dr[i - 1] <= dr[i - 7:i].min() + 1e-12 for i in range(n)])), "دون قاع أمس عند 10:30": at(C[:, 12] < np.r_[np.nan, A[:-1, :, 2].min(1)], 12),
            "هبط 0.7 انحراف عند 10:30": at(np.log(C[:, 12] / pc) < -.7 * sd, 12), "صعد 0.7 انحراف عند 10:30": at(np.log(C[:, 12] / pc) > .7 * sd, 12)}


def main():
    for sym in WHO:
        s = Fund(sym)
        f = s.first()
        print(f"══ {sym} · {s.ds[0]} ← {s.ds[-1]}")
        for real, nm in ((True, "بمؤشّر اليوم الواحد"), (False, "بمؤشّر الخوف")):
            if real and np.isnan(s.v1).all():
                continue
            print(f"— {nm}")
            say = lambda a, t: print(s.line(a, t))                                               # noqa: E731
            say("النظريّة: ‎±0.25٪ إلى الإغلاق", s.trade(f, real=real))
            for d in (1.05, 1.1, 1.2):
                say(f"والثمنُ أغلى {100 * d - 100:.0f}٪", s.trade(f, real=real, dear=d))
            say("كلُّ الأيّام 10:10", s.trade(s.first(mode="all", lo=7), real=real))
            say("اتّفاقُ الصعود", s.trade(s.first(mode="up"), real=real))
            say("عند السعر", s.trade(f, off=.0, real=real))
            say("‎±0.5٪", s.trade(f, off=.005, real=real))
            say("خروج 15:15", s.trade(f, ex=68, real=real))
            say("تأخّر نصف ساعة", s.trade(f, delay=6, real=real))
            say("كولٌ وحده", s.trade(f, real=real, legs=(True,)))
            say("بوتٌ وحده", s.trade(f, real=real, legs=(False,)))
            for a, g in others(s).items():
                say(a, s.trade(g, real=real))


if __name__ == "__main__":
    main()

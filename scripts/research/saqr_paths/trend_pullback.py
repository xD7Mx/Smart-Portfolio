"""‏H163 — خطّةُ وكيلٍ خارجيّ أرسلها المالك (2026-12-24): «Trend + Pullback + Momentum» بأسهم QQQ وSPY، ومخاطرةُ 1٪ من 250$، والربحُ ضعفُ المخاطرة.

كما كُتبت: اليوميُّ صاعد (السعرُ فوق ‏EMA200، و‏EMA20 فوق ‏EMA50، و‏EMA50 يصعد)؛ وعلى الساعة تصحيحٌ يمسّ ‏EMA20 أو ‏EMA50، ثمّ شمعةٌ صاعدةٌ بحجمٍ فوق معتاده
وعودةُ ‏RSI14 فوق 50؛ والشراءُ عند تجاوز قمّتها، والوقفُ من ‏ATR14، ونصفٌ يُباع عند 1.5 من المخاطرة (ثمّ يُرفع الوقفُ إلى الدخول) والباقي عند ضعفها.
ما لم يُحدَّد في النصّ جُرّب بأكثر من قراءة. شموعُ خمس الدقائق من IBKR لعشر سنوات، والتنفيذُ عليها شمعةً شمعة، ومتى لمست الشمعةُ الوقفَ والهدفَ معاً حُسب الوقف.

    python3 trend_pullback.py
"""
import sys

sys.argv = sys.argv[:1]
import numpy as np                       # noqa: E402

import flow_agree as F                    # noqa: E402

FEES = (0.0, 0.35, 2.29)


def ema(x, n):
    y, a = np.array(x, float), 2 / (n + 1)
    for i in range(1, len(y)):
        y[i] = y[i - 1] + a * (y[i] - y[i - 1])
    return y


def wilder(x, n):
    y = np.array(x, float)
    y[:n] = np.nanmean(y[:n])
    for i in range(n, len(y)):
        y[i] = y[i - 1] + (x[i] - y[i - 1]) / n
    return y


def hours(A):
    """شموعُ الساعة من شموع الخمس: ستٌّ كاملةٌ ونصفُ ساعةٍ أخيرة."""
    n, cut = len(A), list(range(0, 78, 12))
    H = np.full((n, 7, 5), np.nan)
    for j, a in enumerate(cut):
        z = A[:, a:a + 12]
        H[:, j] = np.stack([z[:, 0, 0], z[:, :, 1].max(1), z[:, :, 2].min(1), z[:, -1, 3], z[:, :, 4].sum(1)], 1)
    return H.reshape(-1, 5), np.tile(np.array([min(a + 12, 78) for a in cut]), n) + 78 * np.repeat(np.arange(n), 7)


def run(ds, A, look, atr_x, need, hold, rsi_back):
    c = A[:, 77, 3]
    e20, e50, e200 = ema(c, 20), ema(c, 50), ema(c, 200)
    up = np.r_[False, ((c > e200) & (e20 > e50) & (e50 > np.r_[np.full(5, np.inf), e50[:-5]]))[:-1]]
    H, end = hours(A)
    o, h, lo, cl, v = H.T
    h20, h50 = ema(cl, 20), ema(cl, 50)
    d = np.diff(cl, prepend=cl[0])
    rsi = 100 - 100 / (1 + wilder(np.maximum(d, 0), 14) / np.maximum(wilder(np.maximum(-d, 0), 14), 1e-9))
    atr = wilder(np.maximum(h, np.r_[cl[0], cl[:-1]]) - np.minimum(lo, np.r_[cl[0], cl[:-1]]), 14)
    slot = np.arange(len(cl)) % 7
    vol = np.full(len(cl), np.nan)
    for s in range(7):                                                       # الحجمُ يُقاس بمثل ساعته في عشرين يوماً
        i = np.where(slot == s)[0]
        vol[i[20:]] = v[i[20:]] / np.array([v[i[k - 20:k]].mean() for k in range(20, len(i))])
    f = A.reshape(-1, 5)
    out, free = [], 0
    for i in range(1400, len(cl) - 40):
        if end[i] < free or not up[i // 7]:
            continue
        a = slice(i - look + 1, i + 1)
        touch = (lo[a] <= np.maximum(h20[a], h50[a])).any()
        candle = cl[i] > o[i] and cl[i] >= lo[i] + .5 * (h[i] - lo[i])
        if not (touch and candle and (need == 0 or vol[i] > need) and rsi[i] > 50 and (not rsi_back or rsi[a].min() < 50)):
            continue
        p, stop = h[i] + .01, None
        for j in range(end[i], min(end[i] + 24, len(f))):                    # أمرُ الشراء فوق القمّة صالحٌ ساعتين
            if f[j, 1] >= p:
                x, R = max(p, f[j, 0]), atr_x * atr[i]
                stop, left, got = x - R, 1.0, 0.0
                last = min((i // 7 + hold + 1) * 78, len(f)) - 1
                for t in range(j + 1, last + 1):
                    if f[t, 2] <= stop:
                        got += left * (min(stop, f[t, 0]) - x) / R
                        left = 0
                    elif left == 1 and f[t, 1] >= x + 1.5 * R:
                        got, left, stop = .75, .5, x
                    if left == .5 and f[t, 1] >= x + 2 * R:
                        got, left = got + 1.0, 0
                    if left == 0:
                        break
                got += left * (f[t, 3] - x) / R
                out.append((ds[i // 7].year, got, x, R))
                free = t + 1
                break
    return np.array(out)


if __name__ == "__main__":
    for sym in ("QQQ", "SPY"):
        ds, A = F.load(sym)
        yrs = len(ds) / 252 - .8
        print(f"══ {sym} {ds[0]} → {ds[-1]}")
        for nm, k in (("كما كُتبت: تصحيحٌ في 5 ساعات، وقفٌ 1 ATR، حجمٌ فوق المعتاد", (5, 1.0, 1.0, 5, True)), ("وقفٌ 1.5 ATR", (5, 1.5, 1.0, 5, True)), ("بلا شرط الحجم", (5, 1.0, 0, 5, True)),
                      ("تصحيحٌ في 10 ساعات", (10, 1.0, 1.0, 5, True)), ("وقفٌ 2 ATR حتى عشرة أيّام", (5, 2.0, 1.0, 10, True)), ("بلا عودة RSI من دون 50", (5, 1.0, 1.0, 5, False))):
            t = run(ds, A, *k)
            if len(t) < 30:
                print(f"  {nm}: {len(t)} صفقة فقط")
                continue
            g, e = t[:, 1], t[:, 0] >= 2022
            px, R = t[:, 2] * A[-1, 77, 3] / t[:, 2], t[:, 3] * A[-1, 77, 3] / t[:, 2]        # بأسعار اليوم
            q = np.minimum(2.5 / R, 250 / px)
            usd = [float((g * R * q - 2 * x).mean()) for x in FEES]                          # أمران على الأقلّ
            print(f"  {nm}: {len(t)} صفقة ({len(t) / yrs:.0f} في السنة) نجح {100 * (g > 0).mean():.0f}٪ · {g.mean():+.3f} من المخاطرة (t {g.mean() / g.std() * len(g) ** .5:+.1f}) قبل 2022 {g[~e].mean():+.3f} ومنذها {g[e].mean():+.3f}"
                  f" · من 250$ المخاطرةُ {np.median(R * q):.2f}$ والصفقةُ {usd[0]:+.2f}$ بلا عمولة، {usd[1]:+.2f}$ بعمولة 0.35، {usd[2]:+.2f}$ بعمولة 2.29")

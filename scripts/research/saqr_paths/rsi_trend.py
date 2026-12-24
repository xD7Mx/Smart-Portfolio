"""‏RSI المدمجُ مع الترند والدايفرجنس (المالك 2026-12-24: «ادخل مؤشر rsi المدمج مع الترند في الابحاث والدايفرجنس»).

كلُّ قراءةٍ ‎+1 لجهة الصعود و‏−1 للهبوط، ولا تعرف إلا ما أُغلق: القمّةُ والقاعُ يُعرفان بعد شمعتين من ظهورهما، والدايفرجنس يُقرأ عندها لا عند القاع نفسِه.
"""
import numpy as np

NAMES = {"R50": "RSI فوق 50", "RT": "RSI فوق متوسّطه", "RP": "RSI يعود من 40 مع الترند", "RX": "RSI يخرج من 30 أو 70", "RB": "RSI يكسر خطَّ ترنده", "DR": "دايفرجنس عاديّ", "DH2": "دايفرجنس خفيّ مع الترند"}


def ema(x, n):
    a, y = 2 / (n + 1), np.empty(len(x))
    y[0] = x[0]
    for i in range(1, len(x)):
        y[i] = y[i - 1] + a * (x[i] - y[i - 1])
    return y


def rsi(c, p=14):
    """بمتوسّط وايلدر المبذور بمتوسّطٍ بسيط — كدالّة التطبيق (‏frontend/src/lib/indicators.ts)."""
    d, out = np.diff(c), np.full(len(c), 50.0)
    if len(d) <= p:
        return out
    g, b = np.maximum(d, 0), np.maximum(-d, 0)
    u, v = g[:p].mean(), b[:p].mean()
    for i in range(p, len(c)):
        if i > p:
            u, v = (u * (p - 1) + g[i - 1]) / p, (v * (p - 1) + b[i - 1]) / p
        out[i] = 100 - 100 / (1 + u / v) if v > 0 else 100.0
    return out


def pivots(x, side, L=5, R=2):
    """مواضعُ القيعان (‎+1) أو القمم (‎−1): الأدنى بين خمسٍ قبله واثنتين بعده."""
    y, out = side * x, []
    for i in range(L, len(x) - R):
        if y[i] <= y[i - L:i].min() and y[i] < y[i + 1:i + R + 1].min():
            out.append(i)
    return out


def read(h, l, c, trend, p=14, keep=3, L=5, R=2, gap=(5, 40)):
    """‏trend: جهةُ الترند لكلّ شمعة. و‏keep: كم شمعةً تبقى الإشارةُ الحادثةُ قائمة."""
    n, r = len(c), rsi(c, p)
    m, F = ema(r, 9), {}
    F["R50"], F["RT"] = np.sign(r - 50), np.sign(r - m)
    ev = {k: np.zeros(n) for k in ("RP", "RX", "RB", "DR", "DH2")}
    was = np.r_[r[0], r[:-1]]
    ev["RP"][(was < 45) & (r >= 45) & (trend > 0)], ev["RP"][(was > 55) & (r <= 55) & (trend < 0)] = 1, -1
    ev["RX"][(was < 30) & (r >= 30)], ev["RX"][(was > 70) & (r <= 70)] = 1, -1
    for sd, x in ((1, l), (-1, h)):
        P, Q = pivots(x, sd, L, R), pivots(r, -sd, L, R)
        for a, b in zip(P, P[1:]):
            if gap[0] <= b - a <= gap[1]:
                if sd * x[b] < sd * x[a] and sd * r[b] > sd * r[a]:
                    ev["DR"][b + R] = sd
                elif sd * x[b] > sd * x[a] and sd * r[b] < sd * r[a] and trend[b + R] == sd:
                    ev["DH2"][b + R] = sd
        for (a, b), z in zip(zip(Q, Q[1:]), [*Q[2:], n]):                    # خطٌّ على قمّتين هابطتين في RSI (أو قاعين صاعدين) ثمّ كسرُه
            if gap[0] <= b - a <= gap[1] and sd * r[b] < sd * r[a]:
                for i in range(b + R, min(b + 30, z + R, n)):
                    if sd * r[i] > sd * (r[a] + (r[b] - r[a]) * (i - a) / (b - a)):
                        ev["RB"][i] = sd
                        break
    for k, v in ev.items():
        out, left = np.zeros(n), 0
        for i in range(n):
            if v[i]:
                left, s = keep, v[i]
            if left:
                out[i], left = s, left - 1
        F[k] = out
    return F, r

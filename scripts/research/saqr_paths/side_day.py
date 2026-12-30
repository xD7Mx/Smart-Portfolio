"""‏H295 — «جهةُ اليوم من اتفاق الشركات» على سنواتٍ لم تُختَر عليها (المالك 2026-12-29: «لأن المشكلة كانت في توقع الاتجاه… فلابد أن نطور المشكلة بدل أن
نحذف الفكرة»).

القاعدةُ جُمّدت على فبراير 2024 → ديسمبر 2026 ثمّ تُسأل السنواتُ التي قبلها: أوّلُ قراءةٍ (‏10:30 · 11:30 · 12:30 · 13:30 بتوقيت نيويورك) يكون فيها 85٪ من
أكبر الشركات فأكثر على جهةٍ واحدةٍ من سعر افتتاحها ⇐ جهةُ بقيّة اليوم — كما يقرؤها الراصد (‏uoa.agree).

- الجهة: حركةُ السوق من تلك اللحظة إلى الإغلاق بوحدة معتادها في 60 جلسةً سبقت.
- العقد: كولٌ أو بوتٌ عند السعر ينتهي اليوم، أو غداً ويُباع في يومه. الثمنُ من مؤشّر الخوف (إغلاقُ أمس بعد أثر حركة اليوم)، ومضروبٌ في كلّ سنةٍ بما يجعل شراءَ
  الجهتين كلَّ يومٍ يخسر 8٪ — فلا يربح العقدُ من سنةٍ كان الخوفُ فيها أقلَّ من الحركة — ثمّ بما يزيده السوقُ على الثمن في أيّام الاتفاق (‏DEAR). الشراءُ أمرٌ
  محدَّدٌ دون الثمن خلال ساعتين، والبيعُ بطلب المشتري.
يعمل على الخادم حيث الشموع (‏ibkr_measure)، ومحلّيّاً بـBARS=<مجلّد الشموع>. ولا يطبع إلا الخلاصة.
"""
import glob
import gzip
import math
import os
import sys
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import numpy as np

BARS = os.environ.get("BARS", "/d")
HERE = os.path.dirname(os.path.abspath(sys.argv[0])) if os.path.exists(sys.argv[0]) else os.getcwd()
NY, HRS = ZoneInfo("America/New_York"), (12, 24, 36, 48)                    # نهايةُ شمعة الخمس عند 10:30 · 11:30 · 12:30 · 13:30
FEW = 18                                                                    # أقلُّ شركاتٍ يُحكم بها على يوم
LEFT = ([5, 11, 17, 23, 29, 35, 41, 47, 53, 59, 62, 71, 77], [.948, .84, .745, .68, .624, .565, .505, .445, .386, .345, .327, .2, 0.])   # الباقي من تقلّب اليوم (من عروض QQQ المسجَّلة)
BETA = {"SPY": -6.1, "QQQ": -3.4}
DEAR = {"SPY": (1.28, 1.38), "QQQ": (1.13, 1.31)}                           # في يوم الاتفاق يسعّر السوقُ عقدَه أغلى من المعتاد بهذا القدر (صعوداً، هبوطاً) — من مؤشّر اليوم الواحد VIX1D لحظتَها، 2024–2026


def table(path):
    with gzip.open(path, "rt") as f:
        f.readline()
        a = np.loadtxt(f, delimiter=",", usecols=range(6), ndmin=2)
    off, out = {}, np.empty((len(a), 2), dtype=int)
    for u in np.unique(a[:, 0] // 86400).astype(int):
        off[u] = int(datetime.fromtimestamp(u * 86400 + 54000, timezone.utc).astimezone(NY).utcoffset().total_seconds())
    loc = a[:, 0].astype(int) + np.array([off[u] for u in (a[:, 0] // 86400).astype(int)])
    out[:, 0], out[:, 1] = loc // 86400, (loc % 86400) // 60 - 570
    return a, out


def grid(path, step, days):
    """[يوم][شمعة] ⇐ افتتاحٌ وأعلى وأدنى وإغلاقٌ وحجم؛ والشمعةُ الناقصةُ بإغلاق ما قبلها."""
    a, w = table(path)
    n, G = 390 // step, np.full((len(days), 390 // step, 5), np.nan, dtype=np.float32)
    ix = np.searchsorted(days, w[:, 0])
    ok = (ix < len(days)) & (w[:, 1] >= 0) & (w[:, 1] < 390)
    ok[ok] = days[ix[ok]] == w[ok, 0]
    G[ix[ok], w[ok, 1] // step] = a[ok, 1:6]
    for k in range(1, n):
        b = np.isnan(G[:, k, 3]) & ~np.isnan(G[:, k - 1, 3])
        G[b, k, :4], G[b, k, 4] = G[b, k - 1, 3:4], 0
    return G


a, w = table(os.path.join(BARS, "SPY.csv.gz"))
d, c = np.unique(w[(w[:, 1] >= 0) & (w[:, 1] < 390), 0], return_counts=True)
D = d[c >= 76]                                                              # جلساتٌ كاملةٌ وحدَها
DAY = [(datetime(1970, 1, 1) + timedelta(days=int(x))).date() for x in D]
YR = np.array([x.year for x in DAY])
F = {s: grid(os.path.join(BARS, s + ".csv.gz"), 5, D) for s in ("SPY", "QQQ")}
firms = [grid(p, 30, D) for p in sorted(glob.glob(os.path.join(BARS, "h30", "*.csv.gz")))]
for q, p in enumerate(sorted(glob.glob(os.path.join(BARS, "h30", "*.csv.gz")))):         # ‏H302: وسنواتُ 2024–2026 من IBKR في مجلّدها، للشركات نفسِها
    if os.path.exists(p := os.path.join(BARS, "h30new", os.path.basename(p))):
        firms[q] = np.where(np.isnan(firms[q]), grid(p, 30, D), firms[q])
UP = np.stack([np.where(np.isnan(g[:, :, 3]) | np.isnan(g[:, :1, 0]), np.nan, g[:, :, 3] > g[:, :1, 0]) for g in firms])        # [شركة][يوم][نصفُ ساعة]
CNT = np.sum(~np.isnan(UP), 0)
SHARE = np.where(CNT >= FEW, np.nansum(UP, 0) / np.maximum(CNT, 1), np.nan)
V = {}
for ln in open(os.path.join(HERE, "vix_close.txt"), encoding="utf-8"):
    if ln[:1] != "#":
        y, *v = ln.split()
        V.update({(int(y), int(x[:2]), int(x[2:4])): float(x[5:]) for x in v})
VIX = np.array([V.get((x.year, x.month, x.day), np.nan) for x in DAY])
PREV = np.r_[np.nan, VIX[:-1]]


def sides(lim, hrs=HRS):
    out = []
    for i in range(60, len(D)):
        for h in hrs:
            s = SHARE[i, h // 6 - 1]
            g = 1 if s >= lim else -1 if s <= 1 - lim else 0
            if g:
                out.append((i, h, g))
                break
    return out


def rest(s, i, h):
    x = F[s][:, 77, 3] / F[s][:, h - 1, 3] - 1
    return x[i] / math.sqrt(np.nanmean(x[i - 60:i] ** 2))


def stat(x):
    x = np.asarray(x, float)
    return f"{len(x):3d} يوماً {100 * (x > 0).mean():.0f}٪ {x.mean():+.2f} (t {x.mean() / x.std() * len(x) ** .5:+.1f})" if len(x) > 4 else f"{len(x):3d} يوماً"


COST = {.5: (73.5, 68.5), .75: (80.5, 78.), 1.: (86.5, 85.5), 1.25: (91.5, 91.)}   # ثمنُ العقد ثابت الدفعة (يدفع 100) بهامشه، صعوداً وهبوطاً: من فروق عروض QQQ المسجَّلة في 92 جلسة
OVER = 3.                                                                   # وفوقه ثلاثُ سنتاتٍ لطلب البائع
NC = np.vectorize(lambda x: .5 * (1 + math.erf(x / 2 ** .5)), otypes=[float])


def bs(S, K, s, g):
    s = np.maximum(s, 1e-9)
    q = np.log(S / K) / s + s / 2
    v = S * NC(q) - K * NC(q - s)
    return v if g > 0 else v - S + K


left = np.interp(np.arange(78), LEFT[0], np.array(LEFT[1]) ** 2) ** .5


def fear(s, i, j, k):
    """تقلّبُ الباقي من اليوم عند الشمعة ‏j: مؤشّرُ الخوف أمسِ وحركةُ اليوم منذ إغلاقه، في حصّة ما بقي."""
    r = np.log(F[s][i, j, 3] / F[s][i - 1, 77, 3])
    return k * PREV[i] / 100 / math.sqrt(252) * np.exp(BETA[s] * r) * left[j]


def scale(s):
    """لكلّ سنة: مضروبُ الثمن الذي يجعل شراءَ الجهتين معاً عند 10:30 كلَّ يومٍ يخسر 8٪."""
    K = {}
    for y in np.unique(YR):
        I = [i for i in range(61, len(D)) if YR[i] == y and not np.isnan(PREV[i])]
        if len(I) < 40:
            continue
        got = np.array([abs(F[s][i, 77, 3] / F[s][i, 11, 3] - 1) for i in I])
        base = np.array([2 * (2 * float(NC(fear(s, i, 11, 1.) / 2)) - 1) for i in I])
        K[y] = float(np.nanmean(got / base) / .92)                           # الثمنُ خطّيٌّ في التقلّب لما هو عند السعر
    return K


def trade(s, i, h, g, k, nxt, pull, tgt, trail, cash=None, gone=0.):
    """عائدُ العقد — ومع ‏cash: أقربُ درجةٍ إلى السعر يتّسع لأمرها، والنتيجةُ بالدولار بعد العمولة. ومع ‏gone: يُباع الخاسرُ عند أوّل نصف ساعةٍ ينزل فيها اتّفاقُ الشركات دونه — فقد زال سببُ الشراء."""
    a, j0, k = F[s][i], h - 1, k * DEAR[s][g < 0]
    S, one = float(a[j0, 3]), (k * PREV[i] / 100 / math.sqrt(252) if nxt else 0.)
    j = np.arange(h, 78)
    f = np.maximum(np.sqrt(np.array([fear(s, i, x, k) for x in j]) ** 2 + one ** 2), 1e-6)
    X, all_ = S, math.hypot(fear(s, i, j0, k), one)
    if cash:
        X = next((x for x in sorted((x for x in range(int(S * .98), int(S * 1.02) + 2) if -.0015 <= g * (x / S - 1) <= .013), key=lambda x: abs(x - S)) if 5 <= 100 * float(bs(S, x, all_, g)) * (1 - pull) <= cash), None)
        if X is None:
            return None
    p = float(bs(S, X, all_, g))
    out = (lambda x: round(100 * e * x - 1.3, 2)) if cash else (lambda x: x)
    H, L = (bs(a[j, x], X, f, g) for x in ((1, 2) if g > 0 else (2, 1)))
    C, e, st, lock, peak = bs(a[j, 3], X, f, g), p, 0, None, 0.
    if pull:
        w_ = np.flatnonzero(L[:24] * 1.012 <= p * (1 - pull))
        if not len(w_) or w_[0] + 1 >= len(j) - 2:
            return None
        st, e = w_[0] + 1, p * (1 - pull)
    for n in range(st, len(j)):
        if j[n] >= 76:
            return out((C[n] * .985) / e - 1)
        if gone and n > st and j[n] % 6 == 0 and C[n] < e and (SHARE[i, j[n] // 6 - 1] if g > 0 else 1 - SHARE[i, j[n] // 6 - 1]) < gone:
            return out(C[n] * .985 / e - 1)
        if lock is not None and L[n] <= lock:
            return out(min(lock, H[n]) * .985 / e - 1)
        if tgt and H[n] >= e * (1 + tgt):
            return out(tgt - .015)
        peak = max(peak, H[n] / e)
        if trail and isinstance(trail[0], tuple):
            for at, keep, part in trail:
                if peak >= 1 + at:
                    lock = max(lock or 0, e * (1 + max(keep, part * (peak - 1))))
        elif trail and peak >= 1 + trail[0]:
            lock = max(lock or 0, e * trail[1], e * peak * (1 - trail[2]))
    return None


STEPS = ((.3, .1, 0), (.5, .25, 0), (1., .5, .6))                            # ‏H299: عند ‎+30٪ يُحفظ 10٪، وعند ‎+50٪ يُحفظ 25٪، وعند ‎+100٪ يُحفظ 60٪ من القمّة


def daily():
    """‏H299 — عقدُ الغد يُشترى نهاراً في جهة الشركات بعد تراجع سعره، ويُباع في يومه بوقفٍ متحرّك. جُمّدت على فبراير 2024 → ديسمبر 2026 قبل أن تُسأل
    السنواتُ التي قبلها: اتّفاقُ 85٪ وتراجعُ 20٪ على QQQ (76 صفقةً نجح منها 74٪ و‎+19٪). وجيرانُها مطبوعون معها — فإن خسروا فهي صدفة.
    وصيغةٌ ثانيةٌ سُجّلت معها: **البوتُ وحده** — قولُ المالك في اليوم نفسِه: «فطالما أن التدفق ينجح عند الهبوط، فمعناته أن لا ندخل فيه إلا عندما يهبط السوق»؛ وفي سنواتها ‎+39$ للصفقة والكولُ ‎+5$. ومعها محفظةُ 250$ بعقدٍ كامل."""
    for s in F:
        K = scale(s)
        for lim in (.8, .85, .9):
            S = [z for z in sides(lim) if YR[z[0]] in K and not np.isnan(PREV[z[0]])]
            for pull in (0, .15, .2, .25, .3):
                o = []
                for _, f in ERA:
                    v = np.array([x for i, h, g in S if f(i) and (x := trade(s, i, h, g, K[YR[i]], 1, pull, None, STEPS)) is not None])
                    o.append(f"{len(v)} {100 * (v > 0).mean():.0f}٪ {100 * v.mean():+.0f}٪ (t {v.mean() / v.std() * len(v) ** .5:+.1f})" if len(v) > 4 else f"{len(v)}")
                print(f"{s} {lim:.0%} تراجع {pull:.0%}: " + " ‖ ".join(o))
        for lim, pull, gone, only in ((.85, .2, 0., 0), (.85, .2, .7, 0), (.85, .2, .7, -1), (.85, .2, .7, 1), (.8, .2, .7, -1), (.9, .2, .7, -1), (.85, .15, .7, -1), (.85, .25, .7, -1), (.9, .2, .7, 0)):          # بعقدٍ واحدٍ كاملٍ لا يزيد أمرُه على 212$، ثمّ محفظةُ 250$ تبدأ من جديدٍ كلَّ سنة
            S, o, all_ = [z for z in sides(lim) if YR[z[0]] in K and not np.isnan(PREV[z[0]]) and only in (0, z[2])], [], []
            for y in sorted(K):
                v = np.array([x for i, h, g in S if YR[i] == y and (x := trade(s, i, h, g, K[y], 1, pull, None, STEPS, 212., gone)) is not None])
                cash = 250.
                for i, h, g in S:
                    cash += (YR[i] == y and trade(s, i, h, g, K[y], 1, pull, None, STEPS, .85 * cash, gone)) or 0
                all_ += list(v)
                if len(v):
                    o.append(f"{y}: {(v > 0).sum()}/{len(v)} ‏{v.sum():+.0f}$ ({cash:.0f})")
            v = np.array(all_ or [0.])
            print(f"   {s} {('الجهتان', 'كول', 'بوت')[only]} {lim:.0%} تراجع {pull:.0%} وزوال {gone:.0%}: {len(v)} صفقة نجح {100 * (v > 0).mean():.0f}٪ {v.mean():+.0f}$ للصفقة (t {v.mean() / max(v.std(), 1e-9) * len(v) ** .5:+.1f}) — سنةً سنة (ومحفظة 250$): " + " · ".join(o))


# ——— ‏H302 (المالك 2026-12-30: «طريقة الاختبار متحيزة او ظالمة في اعتقادي جرب زاوية اخرى»): الاختبارُ نفسُه بلا ثمنٍ محسوب
IV = {}
for ln in open(os.path.join(HERE, "iv_next.txt"), encoding="utf-8"):
    if ln[:1] != "#":
        s_, d_, e_, v_, w_ = ln.split()
        IV.setdefault((s_, d_), {})[e_] = (float(v_), float(w_))
ISO = [x.isoformat() for x in DAY]


# ما بقي من ثمن العقد داخل اليوم إلى ثمنه عند إغلاق أمس: من عروض QQQ في 34 جلسةً (Ayman Amarouche، 0DTE_QQQ_OPTIONS)، ويوافقه ما بقي من الحركة الفعليّة في عشر سنوات.
# و‏LEFT السابقُ (‏.84 عند 10:30) كان يشتري العقدَ أغلى من سعره صباحاً ثمّ يخصم الفرقَ خسارةً على الفكرة
LEFT2 = np.interp(np.arange(78), [0, 5, 11, 17, 29, 41, 53, 62, 71, 77], np.array([.8, .72, .655, .6, .515, .43, .375, .31, .2, 0.]) ** 2) ** .5


EST = {}
for _s in F:
    _q = {}
    for _i in range(1, len(D) - 1):
        if YR[_i] in (2024, 2025) and (_b := IV.get((_s, ISO[_i]), {}).get(ISO[_i + 1])) and VIX[_i] > 0:
            _q.setdefault(DAY[_i].weekday(), []).append(_b[0] / VIX[_i])
    EST[_s] = {k: float(np.median(v)) for k, v in _q.items()} if len(_q) == 5 else None


def real(s, i):
    """(تقلّبُ باقي اليوم من عقدٍ ينتهي اليوم سُجّل أمس، تقلّبُ عقد الغد عند الإغلاق، نصفُ فارقه) — ولا يُقدَّر الناقصُ منها إلا الأوّل."""
    if i + 1 >= len(D):
        return None
    b = IV.get((s, ISO[i]), {}).get(ISO[i + 1])
    if not b and YR[i] >= 2026 and EST[s] and not np.isnan(PREV[i]) and not np.isnan(VIX[i]):      # ‏2026 بلا سجلّ: نسبةُ العقد إلى مؤشّر الخوف في 2024–2025 بحسب يوم الأسبوع
        return EST[s][DAY[i - 1].weekday()] * PREV[i], EST[s][DAY[i].weekday()] * VIX[i], .004
    if not b:
        return None
    a = IV.get((s, ISO[i - 1]), {}).get(ISO[i])
    return (a[0] if a else b[0]), b[0], b[1]


def rtrade(s, i, h, g, pull, tgt, trail, hold=0, cash=None, stop=None, dear=1., day=1):
    z = real(s, i)
    if z is None:
        return None
    sa, sb, w = z
    a = F[s][i]
    rc = math.log(a[77, 3] / F[s][i - 1, 77, 3])
    def vol(j, S):                                                          # تقلّبُ العقد عند الشمعة ‏j: يرتفع كلّما نزل المؤشّر، ومُعايَرٌ على السعرين المسجَّلين
        r = np.log(S / F[s][i - 1, 77, 3])
        return dear * np.sqrt((sa * np.exp(BETA[s] * r) * LEFT2[j]) ** 2 + day * (sb * np.exp(BETA[s] * (r - rc))) ** 2)
    j0, S = h - 1, float(a[h - 1, 3])
    v0 = float(vol(j0, S))
    X = S
    if cash:
        X = next((x for x in sorted((x for x in range(int(S * .98), int(S * 1.02) + 2) if -.0015 <= g * (x / S - 1) <= .013), key=lambda x: abs(x - S)) if 5 <= 100 * float(bs(S, x, v0, g)) * (1 - pull) <= cash), None)
        if X is None:
            return None
    p = float(bs(S, X, v0, g))
    out = (lambda x: round(100 * e * x - 1.3, 2)) if cash else (lambda x: x)
    j = np.arange(h, 78)
    hi, lo = (1, 2) if g > 0 else (2, 1)
    H, L, C = (bs(a[j, x], X, vol(j, a[j, 3]), g) for x in (hi, lo, 3))
    if hold and i + 1 < len(D):                                             # ومن الغد: العقدُ في يومه الأخير
        n = np.arange(0, 78)
        b = F[s][i + 1]
        v1 = sb * np.exp(BETA[s] * np.log(b[n, 3] / a[77, 3])) * LEFT2[n]
        H, L, C = (np.r_[q, bs(b[n, x], X, v1, g)] for q, x in ((H, hi), (L, lo), (C, 3)))
    st, e = 0, p * (1 + w)
    if pull:
        k = np.flatnonzero(L[:24] * (1 + w) <= p * (1 - pull))
        if not len(k) or k[0] + 1 >= len(j) - 2:
            return None
        st, e = k[0] + 1, p * (1 - pull)
    end, lock, peak = (len(j) - 2 if not hold else len(C) - 2), None, 0.
    for n in range(st, len(C)):
        if n >= end:
            return out(C[n] * (1 - w) / e - 1)
        if lock is not None and L[n] <= lock:
            return out(min(lock, H[n]) * (1 - w) / e - 1)
        if stop and L[n] <= e * (1 - stop):
            return out(min(e * (1 - stop), H[n]) * (1 - w) / e - 1)
        if tgt and H[n] * (1 - w) >= e * (1 + tgt):
            return out(tgt)
        peak = max(peak, H[n] / e)
        for at, keep, part in trail or ():
            if peak >= 1 + at:
                lock = max(lock or 0, e * (1 + max(keep, part * (peak - 1))))
    return None


def report(ERAS, lims=(.85,)):
    st = lambda v, u="٪", m=100: f"{len(v)} نجح {100 * (v > 0).mean():.0f}٪ {m * v.mean():+.0f}{u} (t {v.mean() / max(v.std(), 1e-9) * len(v) ** .5:+.1f})" if len(v) > 4 else f"{len(v)}"
    for s in F:
        K = scale(s)
        for lim in lims:
            S = [z for z in sides(lim) if YR[z[0]] in K and not np.isnan(PREV[z[0]]) and real(s, z[0])]
            for only in (0, 1, -1):
                T_ = [z for z in S if only in (0, z[2])]
                for nm, a in (("المحسوبُ السابق، تراجع 20٪ ووقفٌ متحرّك", None), ("المسجَّل، تراجع 20٪ ووقفٌ متحرّك", (.2, None, STEPS, 0)), ("المسجَّل، فوراً ووقفٌ متحرّك", (0, None, STEPS, 0)),
                              ("المسجَّل، فوراً إلى 15:55", (0, None, None, 0)), ("المسجَّل، تراجع 20٪ وهدف 30", (.2, .3, None, 0)), ("المسجَّل، تراجع 20٪ وهدف 50", (.2, .5, None, 0)),
                              ("المسجَّل، ويُحمل إلى الغد بوقفٍ متحرّك", (.2, None, STEPS, 1)), ("المسجَّل، ويُحمل بهدف 50", (.2, .5, None, 1))):
                    o = []
                    for _, f in ERAS:
                        v = np.array([x for i, h, g in T_ if f(i) and (x := (trade(s, i, h, g, K[YR[i]], 1, .2, None, STEPS) if a is None else rtrade(s, i, h, g, *a))) is not None])
                        o.append(st(v))
                    print(f"{s} {lim:.0%} {('الجهتان', 'كول', 'بوت')[only]} {nm}: " + " ‖ ".join(o))
                for nm, a in (("تراجع 20٪", (.2, None, STEPS, 0)), ("فوراً", (0, None, STEPS, 0))):          # بالدولار: أقربُ درجةٍ يتّسع لأمرها 212$
                    v = [(YR[i], x) for i, h, g in T_ if (x := rtrade(s, i, h, g, *a, 212.)) is not None]
                    q = np.array([x for _, x in v] or [0.])
                    print(f"   {s} {('الجهتان', 'كول', 'بوت')[only]} {nm} حتى 212$: {len(v)} نجح {100 * (q > 0).mean():.0f}٪ {q.mean():+.0f}$ (t {q.mean() / max(q.std(), 1e-9) * len(q) ** .5:+.1f}) · " + " ".join(f"{y}:{sum(x > 0 for z, x in v if z == y)}/{sum(z == y for z, _ in v)} {sum(x for z, x in v if z == y):+.0f}$" for y in sorted({z for z, _ in v})))


# ثمنُ العقد المنفَّذ يومَ الاتفاق إلى المعتاد، من عروض QQQ بعد 10:30: في اتفاق الهبوط ‏1.45 (9 أيّام) و‏1.21 عند 75٪، والكولُ لا يُخفَّض ثمنُه وإن بدا أرخص (8 أيّام)
RICH = {1: 1., -1: 1.35}


def near(ERAS):
    """‏H302: الشراءُ فوراً بوقفٍ متحرّك على حدودٍ مجاورةٍ وضوابطَ، وبغلاء البوت المقيس، ومحفظةُ 250$."""
    def st(v):
        v = np.array(v, float)
        return f"{len(v)} {100 * (v > 0).mean():.0f}٪ {100 * v.mean():+.0f}٪ (t {v.mean() / max(v.std(), 1e-9) * len(v) ** .5:+.1f})" if len(v) > 4 else f"{len(v)}"
    for s in F:
        def run(lim, hrs=HRS, only=0, flip=1, **k):
            return [(i, x) for i, h, g in sides(lim, hrs) if only in (0, g) and (x := rtrade(s, i, h, g * flip, 0, k.get("tgt"), k.get("trail", STEPS), 0, None, None, RICH[g * flip], k.get("day", 1))) is not None]
        for nm, a, k in (("75٪", (.75,), {}), ("80٪", (.8,), {}), ("85٪", (.85,), {}), ("90٪", (.9,), {}), ("85٪ عكسُ الجهة", (.85, HRS, 0, -1), {}), ("85٪ كلَّ نصف ساعة", (.85, tuple(range(12, 49, 6))), {}),
                         ("85٪ إلى 15:55", (.85,), {"trail": None}), ("85٪ عقدُ اليوم نفسِه", (.85,), {"day": 0}), ("85٪ عقدُ اليوم إلى 15:55", (.85,), {"day": 0, "trail": None})):
            for g in (0, 1, -1):
                z = run(*a[:1], a[1] if len(a) > 1 else HRS, g, a[3] if len(a) > 3 else 1, **k)
                print(f"{s} {nm} {('الجهتان', 'كول', 'بوت')[g]}: " + " ‖ ".join(st([x for i, x in z if f(i)]) for _, f in ERAS))
        for g in (0, 1, -1):
            got, low, n = [], 250., 0
            for y in np.unique(YR):
                cash = 250.
                for i, h, d in sides(.85):
                    if YR[i] != y or only_skip(g, d):
                        continue
                    x = rtrade(s, i, h, d, 0, None, STEPS, 0, .85 * cash, None, RICH[d])
                    if x is not None:
                        cash += x
                        n += 1
                        low = min(low, cash)
                got.append(f"{y % 100}:{cash:.0f}")
            print(f"   {s} {('الجهتان', 'كول', 'بوت')[g]} محفظةُ 250$ كلَّ سنة، عقدٌ واحدٌ بـ85٪: {n} صفقةً · " + " ".join(got) + f" (أدنى {low:.0f})")


def only_skip(g, d):
    return g not in (0, d)


def fixed(ERAS):
    """العقدُ ثابتُ الدفعة لليوم نفسِه في جهة الاتفاق، بهامشٍ من الحركة المسعَّرة (الأثمانُ المسجَّلة لا المحسوبة). والضابطُ: كلُّ الأيّام بالجهتين — يجب أن يخسر الفارقَ وحدَه."""
    for s in F:
        def far(i, h, g):                                                   # بُعدُ الإغلاق في جهتنا بوحدة الحركة المسعَّرة لحظةَ الشراء
            z = real(s, i)
            if z is None:
                return None
            r = math.log(F[s][i, h - 1, 3] / F[s][i - 1, 77, 3])
            return g * (F[s][i, 77, 3] / F[s][i, h - 1, 3] - 1) / (z[0] * math.exp(BETA[s] * r) * LEFT2[h - 1] * RICH[g])
        allday = [(i, h, g) for i in range(60, len(D)) for h in (12, 36) for g in (1, -1) if not np.isnan(SHARE[i, h // 6 - 1])]
        for nm, Z in (("كلُّ الأيّام بالجهتين (ضابط)", allday),) + tuple((f"اتفاق {l:.0%}", sides(l)) for l in (.75, .8, .85, .9)) + (("عكسُ اتفاق 85٪", [(i, h, -g) for i, h, g in sides(.85)]),):
            W = [(i, g, x) for i, h, g in Z if (x := far(i, h, g)) is not None]
            for m, c in COST.items():
                o = []
                for _, f in ERAS:
                    r = np.array([(100. if x > -m else 0.) - c[g < 0] - OVER - .25 for i, g, x in W if f(i)])
                    o.append(f"{len(r)} {100 * (r > 0).mean():.0f}٪ {r.mean():+.1f}$ (t {r.mean() / r.std() * len(r) ** .5:+.1f})" if len(r) > 9 else f"{len(r)}")
                two = [np.array([(100. if x > -m else 0.) - c[q < 0] - OVER - .25 for _, g, x in W if g == q] or [0.]) for q in (1, -1)]
                yr = " ".join(f"{y % 100}:{100 * np.mean(v):.0f}" for y in np.unique(YR) if len(v := [x > -m for i, g, x in W if YR[i] == y]) > 4) if "85" in nm else ""
                print(f"{s} دفعةٌ ثابتة · {nm} هامش {m}: " + " ‖ ".join(o) + f" · صعود {100 * (two[0] > 0).mean():.0f}٪ {two[0].mean():+.1f}$ هبوط {100 * (two[1] > 0).mean():.0f}٪ {two[1].mean():+.1f}$ {yr}")


def down(ERAS):
    """الهبوطُ الواسع: عقدُ اليوم الثابتُ الدفعة الذي يربح ما لم يرتدّ المؤشّر بقدر هامشه — بحدودٍ مجاورةٍ وثلاثة مستوياتٍ لغلاء اليوم."""
    for s in F:
        for lab, g, lims in (("هبوط", -1, (.8, .85, .875, .9, .925, .95)), ("صعود", 1, (.85, .9, .95))):
            for l in lims:
                Z = [(i, h) for i, h, q in sides(l) if q == g and real(s, i)]
                for rich in ((1.1, 1.35, 1.5) if g < 0 else (1., 1.2)):
                    o = []
                    X = np.array([g * (F[s][i, 77, 3] / F[s][i, h - 1, 3] - 1) / (real(s, i)[0] * math.exp(BETA[s] * math.log(F[s][i, h - 1, 3] / F[s][i - 1, 77, 3])) * LEFT2[h - 1] * rich) for i, h in Z])
                    Y = np.array([YR[i] for i, _ in Z])
                    for m in (.5, .75, 1.):
                        r = (X > -m) * 100. - COST[m][g < 0] - OVER - .25
                        e = " ".join(f"{n}:{f_.sum()}/{100 * (r[f_] > 0).mean():.0f}/{r[f_].mean():+.1f}$" for n, f_ in (("17-19", Y < 2020), ("20-21", (Y >= 2020) & (Y < 2022)), ("22-23", (Y >= 2022) & (Y < 2024)), ("24-26", Y >= 2024)) if f_.sum() > 3)
                        o.append(f"هامش {m} {len(r)} نجح {100 * (r > 0).mean():.0f}٪ {r.mean():+.1f}$ (t {r.mean() / max(r.std(), 1e-9) * len(r) ** .5:+.1f}) {e}")
                    print(f"{s} {lab} {l:.1%} غلاء {rich}: " + " ‖ ".join(o))


def broad():
    """الهبوطُ الواسع سنةً سنة: حدُّ الغلاء الذي يكفي، والقراءةُ كلَّ نصف ساعة (رأسُ الساعة ونصفُها)، والبديلُ الأبسط (هبوطُ المؤشّر وحدَه)."""
    half = tuple(range(12, 55, 6))
    def x_(s, i, h, rich):
        return -(F[s][i, 77, 3] / F[s][i, h - 1, 3] - 1) / (real(s, i)[0] * math.exp(BETA[s] * math.log(F[s][i, h - 1, 3] / F[s][i - 1, 77, 3])) * LEFT2[h - 1] * rich)
    def st(r):
        return f"{len(r)} ‏{100 * (r > 0).mean():.0f}٪ {r.mean():+.1f}$ (t {r.mean() / max(r.std(), 1e-9) * len(r) ** .5:+.1f})" if len(r) > 3 else f"{len(r)}"
    era = (("17–19", 2017, 2019), ("20–21", 2020, 2021), ("22–23", 2022, 2023), ("24–26", 2024, 2026))
    for s in F:
        for nm, l, hrs in (("90٪ كلَّ نصف ساعة", .9, half), ("87.5٪ كلَّ نصف ساعة", .875, half), ("85٪ كلَّ نصف ساعة", .85, half), ("90٪ عند 10:30 و11:30…", .9, HRS), ("90٪ عند 11:00 و12:00…", .9, half[1::2]), ("95٪ كلَّ نصف ساعة", .95, half)):
            Z = [(i, h) for i, h, g in sides(l, hrs) if g < 0 and real(s, i)]
            y = np.array([YR[i] for i, _ in Z])
            for m in (.5, .75, 1.):
                R_ = {c: (np.array([x_(s, i, h, c) for i, h in Z]) > -m) * 100. - COST[m][1] - OVER - .25 for c in (1., 1.2, 1.35)}
                print(f"{s} {nm} هامش {m}: " + " ‖ ".join(f"غلاء {c}: {st(r)} · " + " · ".join(f"{n} {st(r[(y >= a) & (y <= b)])}" for n, a, b in era) for c, r in R_.items()))
                r = R_[1.2]
                if m == .75 and len(r):
                    print("     بغلاء 1.2 سنةً سنة:", " ".join(f"{q % 100}:{(y == q).sum()}/{100 * (r[y == q] > 0).mean():.0f}" for q in sorted(set(y))), "| بالساعة:", " ".join(f"{9 + (h * 5 + 30) // 60}:{(h * 5 + 30) % 60:02d} ‏{len(v)}/{100 * np.mean(v):.0f}" for h in half if (v := [a > 0 for a, (_, k) in zip(r, Z) if k == h])))


def dist():
    """‏H304: نجاحُ عقد الهبوط ببُعدٍ يُحسب من مؤشّر الخوف عند إغلاق أمس وحدَه — بلا أيّ ثمنٍ مفترض؛ والثمنُ يحسمه سقفُ الأمر. (البُعدُ بوحدة حركة ما بقي المتوقَّعة)"""
    half = tuple(range(12, 55, 6))
    era = (("17–19", 2017, 2019), ("20–21", 2020, 2021), ("22–23", 2022, 2023), ("24–26", 2024, 2026))
    mid = {s: float(np.median(list(EST[s].values()))) if EST[s] else (.0615 if s == "SPY" else .079) / 100 for s in F}
    for s in F:
        print(f"{s} نسبةُ حركة الغد إلى مؤشّر الخوف: {mid[s] * 1600:.2f}")
        def x_(i, h):
            r = math.log(F[s][i, h - 1, 3] / F[s][i - 1, 77, 3])
            return -(F[s][i, 77, 3] / F[s][i, h - 1, 3] - 1) / (mid[s] * PREV[i] * math.exp(BETA[s] * r) * LEFT2[h - 1])
        for nm, l, hrs in (("90٪ كلَّ نصف ساعة", .9, half), ("90٪ عند 10:30 و11:30…", .9, HRS), ("90٪ عند 11:00 و12:00…", .9, half[1::2]), ("87.5٪ كلَّ نصف ساعة", .875, half), ("85٪ كلَّ نصف ساعة", .85, half), ("95٪ كلَّ نصف ساعة", .95, half), ("كلُّ الأيّام 10:30", None, None), ("كلُّ الأيّام 12:30", None, None)):
            Z = [(i, h) for i, h, g in sides(l, hrs) if g < 0 and not np.isnan(PREV[i])] if l else [(i, 12 if "10:30" in nm else 36) for i in range(60, len(D)) if not np.isnan(PREV[i])]
            x, y = np.array([x_(i, h) for i, h in Z]), np.array([YR[i] for i, _ in Z])
            print(f"{s} {nm}: " + " ‖ ".join(f"بُعد {m}: {len(x)} نجح {100 * (x > -m).mean():.0f}٪ (" + " · ".join(f"{100 * (x[q] > -m).mean():.0f}" for _, a, b in era if (q := (y >= a) & (y <= b)).sum() > 3) + ")" for m in (.7, .85, 1., 1.15, 1.3)))
            if l == .9:
                print("     ببُعد 1 سنةً سنة:", " ".join(f"{q % 100}:{(y == q).sum()}/{100 * (x[y == q] > -1).mean():.0f}" for q in sorted(set(y))), "| بالساعة:", " ".join(f"{9 + (h * 5 + 30) // 60}:{(h * 5 + 30) % 60:02d} ‏{len(v)}/{100 * np.mean(v):.0f}" for h in half if (v := [a > -1 for a, (_, k) in zip(x, Z) if k == h])))


def dear():
    """كم غلّى السوقُ عقدَه يومَ الهبوط الواسع في كلّ عهد: عقدُ الغد كما سُجّل عند إغلاق ذلك اليوم إلى مثله عند إغلاق أمس (Dubach، رخصة MIT)،
    بعد أثر يوم الأسبوع ونزولِ المؤشّر نفسِه — وضابطُه كلُّ الأيّام (‏1.00). فيُعرف أيَّ عهدٍ يصدق عليه غلاءُ 2024–2026 المقيسُ داخل اليوم."""
    half = tuple(range(12, 55, 6))
    era = (("17–19", 2017, 2019), ("20–21", 2020, 2021), ("22–23", 2022, 2023), ("24–25", 2024, 2025))
    for s in F:
        q = {i: real(s, i)[0] / PREV[i] for i in range(60, len(D)) if real(s, i) and not np.isnan(PREV[i])}
        md = {k: float(np.median(v)) for k in {(YR[i], DAY[i].weekday()) for i in q} if len(v := [x for i, x in q.items() if (YR[i], DAY[i].weekday()) == k]) > 5}
        def r_(i):
            a, b = (YR[i], DAY[i].weekday()), (YR[i + 1], DAY[i + 1].weekday())
            if i not in q or i + 1 not in q or a not in md or b not in md:
                return None
            return (real(s, i + 1)[0] / md[b]) / (real(s, i)[0] / md[a]) / math.exp(BETA[s] * math.log(F[s][i, 77, 3] / F[s][i - 1, 77, 3]))
        allv = [(YR[i], v) for i in range(60, len(D) - 1) if (v := r_(i)) is not None]
        for l in (.85, .9, .95):
            Z = [(YR[i], v) for i, h, g in sides(l, half) if g < 0 and i + 1 < len(D) and (v := r_(i)) is not None]
            print(f"{s} غلاءُ عقد الغد مساءَ هبوط {l:.0%}: " + " · ".join(f"{n} {len(v)} وسيط {np.median(v):.2f} (ربعاه {np.percentile(v, 25):.2f}–{np.percentile(v, 75):.2f})" for n, a, b in era if len(v := [x for y, x in Z if a <= y <= b]) > 2) + " | كلُّ الأيّام " + " · ".join(f"{np.median([x for y, x in allv if a <= y <= b]):.2f}" for _, a, b in era if any(a <= y <= b for y, _ in allv)))


if __name__ == "__main__":
    print(f"{len(D)} جلسة · {DAY[0]} → {DAY[-1]} · {len(firms)} شركة، والمقروءُ منها في السنة:", " ".join(f"{y}:{int(np.median(CNT[YR == y][:, 3]))}" for y in np.unique(YR)))
    def era(a, b):
        return lambda i: a <= DAY[i].isoformat() < b
    ERA = (("كلُّ ما قبل فبراير 2024 (لم تُختَر عليه)", era("2000", "2024-02")), ("2016–2019", era("2000", "2020")), ("2020–يناير 2024", era("2020", "2024-02")), ("2024–2026", era("2024-02", "2100")))
    print("— ‏H302 بالأثمان المسجَّلة: " + " ‖ ".join(n for n, _ in ERA))
    dear()
    dist()
    broad()
    if "all" in sys.argv[1:]:
        down(ERA)
    if "all" in sys.argv[1:]:
        fixed(ERA)
    if "near" in sys.argv[1:] or "all" in sys.argv[1:]:
        near(ERA)
    if "all" in sys.argv[1:]:
        report(ERA)
    if "all" not in sys.argv[1:]:                                           # وما بعده بالأثمان المحسوبة: ‏python side_day.py all
        sys.exit()
    print("— ‏H299 عقدُ الغد نهاراً: " + " ‖ ".join(n for n, _ in ERA))
    daily()
    for lim in (.75, .8, .85, .9):
        S = sides(lim)
        for nm, f in ERA:
            Z = [z for z in S if f(z[0])]
            print(f"{lim:.0%} {nm}: " + " · ".join(f"{s} {stat([g * rest(s, i, h) for i, h, g in Z])}" for s in F))
            if lim == .85 and len(Z) > 9:
                print("     كول " + stat([rest("SPY", i, h) for i, h, g in Z if g > 0]) + " · بوت " + stat([-rest("SPY", i, h) for i, h, g in Z if g < 0]))
                print("     سنةً سنة: " + " · ".join(f"{y} {stat([g * rest('SPY', i, h) for i, h, g in Z if YR[i] == y])}" for y in sorted({YR[i] for i, _, _ in Z})))
    S = sides(.85, tuple(range(12, 49, 6)))
    print("بالقراءة كلَّ نصف ساعة: " + " ‖ ".join(f"{nm} " + " · ".join(f"{s} {stat([g * rest(s, i, h) for i, h, g in S if f(i)])}" for s in F) for nm, f in ERA))
    print(f"— عقدٌ ثابتُ الدفعة لليوم نفسِه في جهة الاتفاق، بهامشٍ من حركة ما بقي (الثمنُ من COST وفوقه {OVER:.0f}$، والعمولةُ 0.25$):")
    for s in F:
        K = scale(s)
        for lim in (.8, .85, .9):
            for nm, f in ERA:
                Z = [(i, g, g * (F[s][i, 77, 3] / F[s][i, h - 1, 3] - 1) / fear(s, i, h - 1, K[YR[i]] * DEAR[s][g < 0])) for i, h, g in sides(lim) if f(i) and YR[i] in K and not np.isnan(PREV[i])]
                if len(Z) < 10:
                    continue
                o = []
                for m, c in COST.items():
                    r = np.array([(100. if x > -m else 0.) - c[g < 0] - OVER - .25 for _, g, x in Z])
                    o.append(f"{m}: نجح {100 * (r > 0).mean():.0f}٪ {r.mean():+.1f}$ (t {r.mean() / r.std() * len(r) ** .5:+.1f}) كول {100 * np.mean([x > -m for _, g, x in Z if g > 0]):.0f} بوت {100 * np.mean([x > -m for _, g, x in Z if g < 0]):.0f}")
                print(f"{s} {lim:.0%} {nm} {len(Z)} يوماً | " + " · ".join(o))
                if lim == .85:
                    print("     بالساعة، هامش 0.75:", " · ".join(f"{9 + (h * 5 + 30) // 60}:30 ‏{100 * np.mean([x > -.75 for x in q]):.0f}٪ ({len(q)})" for h in HRS if (q := [x for (i, g, x), z in zip(Z, [w for w in sides(lim) if f(w[0]) and YR[w[0]] in K and not np.isnan(PREV[w[0]])]) if z[1] == h])))
                    print("     سنةً سنة بهامش 0.75 و1:", " ".join(f"{y}:{100 * np.mean([x > -.75 for i, _, x in Z if YR[i] == y]):.0f}/{100 * np.mean([x > -1 for i, _, x in Z if YR[i] == y]):.0f}({sum(YR[i] == y for i, _, _ in Z)})" for y in sorted({YR[i] for i, _, _ in Z})))
    print("— ضوابطُ العقد الثابت الدفعة: عكسُ الجهة، وثمنٌ بلا غلاء يوم الاتفاق أو بنصفه، والقراءةُ كلَّ نصف ساعة، ومحفظةُ 250$ بعقودٍ صحيحةٍ من 85٪ منها:")
    for s in F:
        K = scale(s)
        for lab, hrs, flip, dear in (("كما هو", HRS, 1, 1.), ("عكسُ الجهة", HRS, -1, 1.), ("نصفُ الغلاء", HRS, 1, .5), ("بلا غلاء", HRS, 1, 0.), ("كلَّ نصف ساعة", tuple(range(12, 49, 6)), 1, 1.)):
            Z = [(i, h, g * flip) for i, h, g in sides(.85, hrs) if YR[i] in K and not np.isnan(PREV[i])]
            x = np.array([g * (F[s][i, 77, 3] / F[s][i, h - 1, 3] - 1) / fear(s, i, h - 1, K[YR[i]] * (1 + dear * (DEAR[s][g * flip < 0] - 1))) for i, h, g in Z])
            for m in (.75, 1.):
                c = np.array([COST[m][g < 0] for _, _, g in Z])
                r, y = (x > -m) * 100. - c - OVER - .25, np.array([YR[i] for i, _, _ in Z])
                o = [f"{nm}: {f_.sum()} ‏{100 * (r[f_] > 0).mean():.0f}٪ {r[f_].mean():+.1f}$" for nm, f_ in (("2017–19", y < 2020), ("2020–23", (y >= 2020) & (y < 2024)), ("2024–26", y >= 2024)) if f_.sum() > 9]
                w, end = c + OVER + .25, []
                for share in (.85, 0.):                                      # كما تفعل القاعدةُ بالرصيد الصغير، ثمّ عقدٌ واحدٌ لا يزيد
                    got, low = [], 250.
                    for q in sorted(set(y)):
                        cash = 250.
                        for v, k in zip(r[y == q], w[y == q]):
                            cash += v * (min(int(share * cash // k), 6) if share else int(cash >= k))
                            low = min(low, cash)
                        got.append(f"{q % 100}:{cash:.0f}")
                    end.append(" ".join(got) + f" (أدنى {low:.0f})")
                print(f"   {s} {lab} هامش {m}: " + " · ".join(o) + f" ‖ كلُّها {r.mean():+.1f}$ (t {r.mean() / r.std() * len(r) ** .5:+.1f}) | 250$ كلَّ سنة، بـ85٪: {end[0]} — بعقدٍ واحد: {end[1]}")
    print("— الليلةُ بعد يومٍ اتّفقت فيه الشركات عند 15:30: حركةُ الغد بوحدة مؤشّر الخوف عند الإغلاق (VIX)، ونجاحُ عقد الغد دون السعر بهذا البعد. ومعها كلُّ الليالي للمقارنة:")
    C = F["SPY"][:, 77, 3].astype(float)
    nx = np.r_[C[1:] / C[:-1] - 1, np.nan] / (VIX / 100 / math.sqrt(252))
    cum = np.r_[0, np.cumsum(C)]
    top = np.array([i >= 200 and C[i] >= C[i - 19:i + 1].max() and C[i] > (cum[i + 1] - cum[i - 199]) / 200 for i in range(len(C))])
    B = SHARE[:, 11]
    for nm, f in ERA:
        E_ = np.array([f(i) for i in range(len(D))]) & ~np.isnan(nx) & ~np.isnan(B)
        for lab, m in (("كلُّ الليالي", B > -1), ("دون ليالي القوّة", ~top), ("≤10٪", (B <= .10) & ~top), ("≤15٪", (B <= .15) & ~top), ("15–25٪", (B > .15) & (B <= .25) & ~top), ("25–40٪", (B > .25) & (B <= .4) & ~top), ("≥85٪", (B >= .85) & ~top), ("ليالي القوّة", top), *((f"القوّة والحصّةُ {x:.0%}–{y:.0%}", top & (B >= x) & (B < y)) for x, y in ((0, .4), (.4, .5), (.5, .6), (.6, .7), (.7, .8), (.8, 1.01))), ("القوّة والحصّةُ ≥60٪", top & (B >= .6)), ("القوّة والحصّةُ ≥70٪", top & (B >= .7))):
            z = nx[E_ & m]
            if len(z) > 7:
                print(f"   {nm} · {lab}: {len(z)} | وسط {z.mean():+.2f} (t {z.mean() / z.std() * len(z) ** .5:+.1f}) · " + " · ".join(f"−{q}: {100 * (z > -q).mean():.0f}٪" for q in (.2, .4, .6, .8, 1.)) + f" · أسوأ {z.min():.1f}")
        for y in sorted({YR[i] for i in np.flatnonzero(E_)}):
            z = nx[E_ & (YR == y) & (B <= .15) & ~top]
            if len(z):
                print(f"      {y} ≤15٪: {len(z)} · −0.8 نجح {100 * (z > -.8).mean():.0f}٪ (كلُّ الليالي {100 * (nx[E_ & (YR == y)] > -.8).mean():.0f}٪) وسط {z.mean():+.2f}")
    print("— العقد (85٪):")
    S = sides(.85)
    for s in F:
        K = scale(s)
        print(f"{s} مضروبُ الثمن:", " ".join(f"{y}:{v:.2f}" for y, v in K.items()))
        for nxt, pull, tgt, trail, nm in ((0, 0, None, None, "اليوم فوراً إلى 15:55"), (0, .25, .5, None, "اليوم، دون 25٪، هدف 50"), (0, .25, None, (.5, 1.2, .4), "اليوم، دون 25٪، وقفٌ بعد 50"),
                                          (1, .15, .3, None, "الغد، دون 15٪، هدف 30"), (1, .15, None, (.3, 1.1, .25), "الغد، دون 15٪، وقفٌ بعد 30"), (1, .15, None, None, "الغد، دون 15٪، إلى 15:55")):
            o = []
            for _, f in ERA:
                v = [trade(s, i, h, g, K[YR[i]], nxt, pull, tgt, trail) for i, h, g in S if f(i) and YR[i] in K and not np.isnan(PREV[i])]
                v = np.array([x for x in v if x is not None])
                o.append(f"{len(v)} نجح {100 * (v > 0).mean():.0f}٪ {100 * v.mean():+.0f}٪ (t {v.mean() / v.std() * len(v) ** .5:+.1f})" if len(v) > 4 else f"{len(v)}")
            print(f"   {nm}: " + " ‖ ".join(o))

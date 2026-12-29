"""‏H269 — ليالٍ أكثرُ بنجاح 85٪ فأكثر (المالك 2026-12-29: «نمط يكتشف عقود ناجحة بنسبة 85%+ … بشرط الاستمرارية»): ليلةُ الإشارة، ومعها الليلةُ التي تلي ثلاثةَ أيّامٍ هابطة.

    BARS=<مجلّد الشموع> PYTHONPATH=<duckdb>:. python steady_nights.py <e.db> <مجلّد المصفوفات> [nights|near|limit|size|rule|shift|rise|bounce|calm|weak]

‏nights: كلُّ نوعٍ وحدَه — عقدُ الغد (‏XSPBW) بثمن عرض SPY المسجَّل وفوقه سنتٌ ونصفٌ و2.29$ لكلّ عقد، وعقدا S&P 500 بعرضٍ وطلبٍ مسجَّلين.
‏near: الجيران — عددُ الأيّام الهابطة وخطُّ الاتّجاه.   ‏limit: ما يُنفَّذ منها بالسعر الذي يحسبه الخادم وحدِّ أمره.   ‏size: من 250$ في ثلاثة أشهرٍ مخلوطة بحجم الخادم أو بعقدٍ واحد.   ‏shift: كم مرّةً يبلغه المُزاحُ في الزمن.
‏rise: صعودٌ حادٌّ في يومين دون أعلى إغلاق (‏H279).   ‏bounce: أيّامُ الارتداد بعقد الغد بدل الأسهم (‏H278).   ‏calm: حركةُ الغد المتوقَّعةُ من شموع الخمس دقائق أمام المسعَّرة (‏H275).
المصدر: ‏Philipp D. Dubach، Historic Options Dataset (رخصة MIT). والجاما والمؤسّساتُ من الملفّ العامّ squeezemetrics.com (قراءةُ أمس)."""
import contextlib
import csv
import io
import math
import sys

DB, OUT, *MORE = sys.argv[1:]
WHAT = MORE[0] if MORE else "nights"
sys.argv = ["x", OUT]
import numpy as np                              # noqa: E402
import pandas as pd                             # noqa: E402

with contextlib.redirect_stdout(io.StringIO()):
    import real_ladder as L                     # noqa: E402
    import real_shapes as R                     # noqa: E402
G, D, n, DD, CUT = R.G, R.D, R.n, R.DD, R.CUT
C, MA, VIX = (np.asarray(x, float) for x in (D.c, D.ma, D.vix))
FAR, HAVE = np.r_[np.diff(DD) >= 5, False], np.isfinite(L.sg)
ERA = (("2010–15", DD < 16800), ("2016–10/22", (DD >= 16800) & (DD < CUT)), ("11/22–25", (DD >= CUT) & (DD < 20454)))
SIG = np.asarray(G.sig, bool) & ~FAR
RUN = np.zeros(n, int)
for i in range(1, n):
    RUN[i] = RUN[i - 1] + 1 if C[i] < C[i - 1] else 0
DIP = (RUN >= 3) & (C > MA) & ~SIG & ~FAR


def outside():
    """الجاما والمؤسّسات من الملفّ العامّ — قراءةُ أمس وحدها."""
    q = {r["date"]: r for r in csv.DictReader(open("data/DIX.csv", encoding="utf-8"))}
    of = lambda f: pd.Series([f(q[d]) if d in q else np.nan for d in D.d])                             # noqa: E731
    rk = lambda s, b, m: np.nan_to_num(s.rolling(b, min_periods=m).rank(pct=True).shift().to_numpy())   # noqa: E731
    g = of(lambda r: float(r["gex"]) / float(r["price"]) ** 2)
    return ((rk(g, 504, 400) >= .9) | ((rk(of(lambda r: float(r["dix"])), 252, 200) >= .6) & (rk(g, 252, 200) >= .8))) & ~SIG & ~DIP & ~FAR


GEX = outside()
L.night[:] = HAVE & ~FAR
sys.argv = ["x", DB, OUT, "250"]
with contextlib.redirect_stdout(io.StringIO()):
    import binary_night as BN                   # noqa: E402
from app.services.broker_big import share       # noqa: E402

FEE = 2.29
ROSE = np.r_[False, VIX[1:] > VIX[:-1]]
X3, _, C3 = R.load(OUT, "SPY")
LOW = -.75                                      # بُعدُ حدّ الليلة الهابطة (‏H269)
KINDS = {"ليلةُ الإشارة": SIG, "بعد ثلاثةِ أيّامٍ هابطة": DIP, "الجاما والمؤسّسات": GEX, "الإشارةُ والهابطة": SIG | DIP, "الثلاثةُ معاً": SIG | DIP | GEX, "بقيّةُ الليالي": ~(SIG | DIP | GEX) & ~FAR & HAVE}


def one(z, over=.015):
    """ما يُدفع في العقد الواحد وصافيه، بالدولار."""
    c = 100 * np.minimum(.99, np.ceil(100 * (BN.PR[z] + over) - 1e-6) / 100)
    return c, 100 * BN.WIN[z] - c - FEE


def cell(g, m):
    x = g[m & np.isfinite(g)]
    return f"{len(x):3d} ليلة {100 * (x > 0).mean():3.0f}٪ {x.mean():+5.1f}$ t{x.mean() / x.std() * len(x) ** .5:+.1f}" if len(x) > 7 else f"{len(x):3d} ليلة —"


def nights():
    for z in (-1.0, -.75):
        g, j = one(z)[1], R.NAMES.index(f"صاعد {z:+} عرض 3")
        pay = X3[:, j] * C3[:, j] - C3[:, j]
        for nm, m in KINDS.items():
            print(f"{z:+.2f} {nm:24s} عقدُ الغد: " + " | ".join(cell(g, m & e) for _, e in ERA) + "  ‖ عقدا S&P: " + " | ".join(cell(pay, m & e) for _, e in ERA))
    live = DD >= CUT
    yrs = (DD[live & HAVE].max() - DD[live & HAVE].min()) / 365.25
    print("في السنة منذ 11/2022: " + " · ".join(f"{k} {int((m & live & HAVE).sum() / yrs + .5)}" for k, m in KINDS.items()))
    f = np.r_[np.log(C[1:] / C[:-1]), np.nan] / G.u
    new = np.array([d >= "2026" for d in D.d]) & np.isfinite(f)
    print("سنةُ 2026 التي لم تدخل اختياراً — أغلق الغدُ فوق حركةٍ متوقَّعةٍ تحت السعر: " + " · ".join(f"{k} {int((m & new).sum())} ليلة {100 * (f[m & new] > -1).mean():.0f}٪" for k, m in {**KINDS, "بقيّةُ الليالي": ~(SIG | DIP | GEX) & ~FAR}.items()))


def near():
    g = one(-1.0)[1]
    sm = lambda k: pd.Series(C).rolling(k).mean().to_numpy()                                            # noqa: E731
    for nm, r in (("يومان", RUN == 2), ("ثلاثة", RUN == 3), ("أربعةٌ فأكثر", RUN >= 4), ("ثلاثةٌ فأكثر", RUN >= 3)):
        for k in (50, 100, 200):
            print(f"{nm} فوق متوسّط {k}: " + " | ".join(cell(g, r & (C > sm(k)) & ~SIG & ~FAR & e) for _, e in ERA))
    print("ثلاثةٌ فأكثر دون متوسّط 200: " + " | ".join(cell(g, (RUN >= 3) & (C <= MA) & ~FAR & e) for _, e in ERA))


def walk(N, z, ix, solo, over=.015):
    """رصيدٌ من 250$: بحجم الخادم (الحصّةُ، ونصفُها إن صعد ‏VIX) أو بعقدٍ واحد — ومالُ الليلة لا يعود قبل إغلاق الغد."""
    cash, back, p, g = 250., 0., [250.], []
    est, (c, _) = EST[z], one(z, over)
    for i in ix:
        free, cash = cash, cash + back
        back, worth, e = 0., cash, est[i]
        if N[i] and np.isfinite(e + c[i]):
            cap = min(BN.TOP, round(e + BN.ROOM, 2))
            q = 0 if cap < e else 1 if solo else min(int((.5 if ROSE[i] else 1) * share(worth) * worth / (100 * e + FEE) + 1e-9), int(free / (100 * cap + FEE) + 1e-9), 6)
            q = q or int(cap >= e)
            if q and free >= q * (100 * cap + FEE) and c[i] <= 100 * cap + 1e-6:
                cash -= q * (c[i] + FEE)
                back = 100. * q * BN.WIN[z][i]
                g.append(back - q * (c[i] + FEE))
        p.append(cash + back)
    return p, g


EST = {}


def guess(z):
    """السعرُ الذي يحسبه الخادم لهذا البُعد (‏broker_buy.pick)."""
    from app.services import saqr_range as RG
    from app.services import saqr_replay as RP
    o = np.full(n, np.nan)
    for i in np.where(HAVE & ~FAR)[0]:
        vol = G.u[i] * 100 * math.sqrt(252)
        if 4 < vol < 100:
            o[i] = RP.ask(733.0, math.floor(733.0 * math.exp(z * RG.VOL_K * vol / 100 / math.sqrt(252)) + 1e-9), vol, "C")
    return o


def limit():
    for z in (-1.0, -.75, -.5):
        c, a = one(z)
        e = guess(z)
        cap = np.minimum(BN.TOP, np.round(e + BN.ROOM, 2))
        b = np.where((cap >= e) & (c <= 100 * cap + 1e-6), a, np.nan)
        for nm, m in (("بعد ثلاثةِ أيّامٍ هابطة", DIP), ("ليلةُ الإشارة", SIG)):
            print(f"{z:+.2f} {nm}: كلُّها " + " | ".join(cell(a, m & k) for _, k in ERA) + "  ‖ بحدّ الأمر " + " | ".join(cell(b, m & k) for _, k in ERA), flush=True)


def size(paths=600, seed=11):
    last = np.where(HAVE)[0][-1] - 2
    for lab, e in ERA[1:]:
        S = np.where(e & (np.arange(n) < last))[0]
        IX = np.concatenate([(np.random.default_rng(seed + b).choice(S[:-b], size=(paths, 63 // b))[:, :, None] + np.arange(b)).reshape(paths, 63) for b in (9, 21, 63)])
        for z in (-1.0, -.75):
            EST[z] = guess(z)
            for solo in (False, True):
                for nm, N in (("الإشارة", SIG), ("الإشارةُ والهابطة", SIG | DIP)):
                    A = [walk(N, z, i, solo) for i in IX]
                    P, t = np.array([a[0] for a in A]), np.array([x for a in A for x in a[1]])
                    w = P[:, 5::5] - P[:, :-5:5][:, :P[:, 5::5].shape[1]]
                    act, m = np.abs(w) > 1e-9, np.median(P[:, 63])
                    print(f"{lab} {z:+.2f} {'عقدٌ واحد' if solo else 'حجمُ الخادم'} · {nm}: وسيطُ ثلاثة أشهر {m:.0f}$ ({100 * ((m / 250) ** (5 / 63) - 1):+.1f}٪ في الأسبوع) والعُشرُ الأدنى {np.quantile(P[:, 63], .1):.0f}$ · نجح {100 * (t > 0).mean():.0f}٪ من أوامره وربحُه {t.mean():+.1f}$ · "
                          f"{len(t) / len(A) / 12.6:.2f} في الأسبوع · أسابيعُ فيها شراء {100 * act.mean():.0f}٪ ورابحةٌ منها {100 * (w[act] > 0).mean():.0f}٪ · دون نصف الرصيد {100 * (P.min(1) < 125).mean():.0f}٪", flush=True)


def rule(paths=600, seed=11):
    """القاعدةُ كما كُتبت في الخادم (‏D1214): ليلةُ الإشارة على حركةٍ كاملةٍ بحجمها، والهابطةُ على ثلاثة أرباعها بعقدٍ واحد — وبجوارها ما كانت عليه."""
    P = {z: (guess(z), *one(z)) for z in {-1.0, LOW}}
    last = np.where(HAVE)[0][-1] - 2

    def go(ix, both):
        cash, back, p, g = 250., 0., [250.], []
        for i in ix:
            free, cash = cash, cash + back
            back, worth, z = 0., cash, -1.0 if SIG[i] else LOW if both and DIP[i] else None
            if z and np.isfinite(P[z][0][i] + P[z][1][i]):
                e, c = P[z][0][i], P[z][1][i]
                cap = min(BN.TOP, round(e + BN.ROOM, 2))
                q = 0 if cap < e or not SIG[i] else min(int((.5 if ROSE[i] else 1) * share(worth) * worth / (100 * e + FEE) + 1e-9), int(free / (100 * cap + FEE) + 1e-9), 6)
                q = q or int(cap >= e)
                if q and free >= q * (100 * cap + FEE) and c <= 100 * cap + 1e-6:
                    cash -= q * (c + FEE)
                    back = 100. * q * BN.WIN[z][i]
                    g.append((bool(SIG[i]), back - q * (c + FEE)))
            p.append(cash + back)
        return p, g
    for lab, e in ERA[1:]:
        S = np.where(e & (np.arange(n) < last))[0]
        IX = np.concatenate([(np.random.default_rng(seed + b).choice(S[:-b], size=(paths, 63 // b))[:, :, None] + np.arange(b)).reshape(paths, 63) for b in (9, 21, 63)])
        for both in (False, True):
            A = [go(i, both) for i in IX]
            Q = np.array([a[0] for a in A])
            w = Q[:, 5::5] - Q[:, :-5:5][:, :Q[:, 5::5].shape[1]]
            act, m = np.abs(w) > 1e-9, np.median(Q[:, 63])
            say = " · ".join(f"{nm} {len(t)} أمراً نجح {100 * (t > 0).mean():.0f}٪ {t.mean():+.1f}$" for nm, z in (("الإشارة", True), ("الهابطة", False)) if len(t := np.array([x for a in A for k, x in a[1] if k == z])))
            print(f"{lab} {'الإشارةُ والهابطة' if both else 'الإشارةُ وحدها'}: وسيطُ ثلاثة أشهر {m:.0f}$ ({100 * ((m / 250) ** (5 / 63) - 1):+.1f}٪ في الأسبوع) والعُشرُ الأدنى {np.quantile(Q[:, 63], .1):.0f}$ · {say} · "
                  f"{sum(len(a[1]) for a in A) / len(A) / 12.6:.2f} في الأسبوع · أسابيعُ فيها شراء {100 * act.mean():.0f}٪ · دون نصف الرصيد {100 * (Q.min(1) < 125).mean():.0f}٪ ودون بدايته في آخرها {100 * (Q[:, 63] < 250).mean():.0f}٪", flush=True)


def weak():
    """‏H288 — ليلةُ «قوّةِ السوق» دون 30 والصندوقان فوق متوسّط 200 يوم (حالُ H281) بدل ثالث يومٍ هابط، بحدٍّ على حركةٍ كاملة: جيرانُها ومُزاحُها وخطّتُها."""
    global DIP, LOW
    sys.path.insert(0, "company_flow")
    import pullback_company as PC
    st, old = pd.Series(PC.nights()).reindex(DD).to_numpy(), DIP.copy()
    base = ~SIG & ~FAR
    for z in (-1.0, -.75):
        c, a = one(z)
        e = guess(z)
        cap = np.minimum(BN.TOP, np.round(e + BN.ROOM, 2))
        b = np.where((cap >= e) & (c <= 100 * cap + 1e-6), a, np.nan)
        for nm, m in (*((f"دون {t}", st < t) for t in (25, 30, 35, 40)), ("ثالثُ هابطٍ ودون 30", old & (st < 30)), ("ثالثُ هابطٍ وفوقها", old & (st >= 30)), ("دون 30 وليس ثالثَ هابط", (st < 30) & ~old)):
            print(f"{z:+.2f} {nm}: " + " | ".join(cell(b, m & base & k) for _, k in ERA), flush=True)
    DIP, LOW = (st < 30) & base, -1.0
    shift()
    rule()


def shift(times=3000, seed=5):
    rng = np.random.default_rng(seed)
    base = HAVE & ~SIG & ~FAR & (DD >= 16800)
    for z in (-1.0, -.75):
        g = one(z)[1]
        real = np.nanmean(g[DIP & base])
        fake = np.array([np.nanmean(g[np.roll(DIP, int(k)) & base]) for k in rng.integers(60, n - 60, times)])
        print(f"{z:+.2f}: {int((DIP & base).sum())} ليلة {real:+.2f}$ للعقد · يبلغه المُزاحُ في {100 * (fake >= real).mean():.1f}٪ من {times} مرّة")


def rise(times=3000, seed=5):
    import rebound_daily as RB
    r2, up = RB.rsi2(C), (C > MA) & ~SIG & ~DIP & ~FAR
    for z in (-1.0, -.75):
        g = one(z)[1]
        for x in (80, 85, 88, 90, 92):
            print(f"{z:+.2f} ‏RSI(2) فوق {x} بلا إشارة: " + " | ".join(cell(g, up & (r2 > x) & e) for _, e in ERA))
        base, m = HAVE & up & (DD >= 16800), up & (r2 > 90)
        real = np.nanmean(g[m & base])
        fake = [np.nanmean(g[np.roll(m, int(k)) & base]) for k in np.random.default_rng(seed).integers(60, n - 60, times)]
        print(f"      فوق 90 منذ 2016: {real:+.2f}$ يبلغه المُزاحُ في {100 * np.mean(np.array(fake) >= real):.0f}٪", flush=True)


def bounce():
    import rebound_daily as RB
    T, day = RB.sim(867, [(RB.prep("QQQ"), 54.), (RB.prep("SPY"), 123.)], "2010", "2026")[1], np.array([str(x) for x in D.d])
    held = np.zeros(n, bool)
    for t in T:
        held |= (day >= t[3]) & (day < t[0])
    for z in (-1.0, -.75):
        for nm, m in (("كلُّ لياليه", held), ("ليلةُ الشراء", np.isin(day, [t[3] for t in T]))):
            print(f"{z:+.2f} الارتداد، {nm}: " + " | ".join(cell(one(z)[1], m & ~SIG & ~FAR & e) for _, e in ERA), flush=True)


def calm():
    """يُتوقَّع تقلّبُ الغد من تقلّب اليوم والأسبوع والشهر (انحدارٌ متدحرجٌ على ما سبق وحده)، ثمّ يُقسم على حركة السوق المسعَّرة: أالليلةُ التي يُتوقَّع هدوؤها أنجح؟"""
    b = pd.read_csv("data/ibkr/SPY.csv.gz")
    t = pd.to_datetime(b.t, unit="s", utc=True).dt.tz_convert("America/New_York")
    b = b.assign(d=t.dt.strftime("%Y-%m-%d"), m=t.dt.hour * 60 + t.dt.minute, r=np.log(b.c / b.o) ** 2)
    b = b[(b.m >= 570) & (b.m < 960)].groupby("d").agg(r=("r", "sum"), o=("o", "first"), c=("c", "last"))
    tot = (b.r + np.log(b.o / b.c.shift()) ** 2).dropna()
    Z = np.column_stack([np.ones(len(tot)), np.log(tot), np.log(tot.rolling(5).mean()), np.log(tot.rolling(22).mean()), 100 * np.minimum(np.log(b.c / b.c.shift()), 0).reindex(tot.index).abs()])
    y, ok, f = np.r_[np.log(tot.to_numpy()[1:]), np.nan], np.isfinite(Z).all(1), np.full(len(tot), np.nan)
    for i in range(300, len(tot)):
        if i % 5 == 0:
            k = np.where(ok[:i - 1] & np.isfinite(y[:i - 1]))[0]
            w = np.linalg.lstsq(Z[k], y[k], rcond=None)[0]
            s2 = np.var(y[k] - Z[k] @ w)
        if ok[i]:
            f[i] = math.exp((Z[i] @ w + s2 / 2) / 2)
    see = pd.Series(f, index=tot.index).reindex([str(x) for x in D.d]).to_numpy()
    paid = np.asarray(L.sg, float) / (1 if np.nanmedian(L.sg) < .05 else 100)
    size_, rank = pd.Series(np.abs(np.r_[np.log(C[1:] / C[:-1]), np.nan])).rank(), pd.Series(see / paid).rolling(252, min_periods=150).rank(pct=True).to_numpy()
    print(f"ارتباطُ حركة الغد بتوقّعنا {pd.Series(see).rank().corr(size_):.2f} وبالمسعَّرة {pd.Series(paid).rank().corr(size_):.2f}")
    rest = ~SIG & ~DIP & ~FAR & HAVE
    for z in (-1.0, -.75):
        for a in (0, .2, .4, .6, .8):
            print(f"{z:+.2f} بقيّةُ الليالي، خُمسُ المتوقَّع إلى المسعَّر {a:.1f}–{a + .2:.1f}: " + " | ".join(cell(one(z)[1], rest & (rank > a) & (rank <= a + .2001) & e) for _, e in ERA[1:]), flush=True)


if __name__ == "__main__":
    {"nights": nights, "near": near, "limit": limit, "size": size, "rule": rule, "shift": shift, "rise": rise, "bounce": bounce, "calm": calm, "weak": weak, "none": lambda: None}[WHAT]()

"""‏H148 — «ركز على اعلى نسبة نمو بمعدل ثابت حسب الاختبارات» (المالك 2026-12-24): أيُّ حجمٍ لليلة القوّة، مع الارتداد كما هو، يعطي أعلى نموٍّ لا ينكسر؟

    python steady.py [كلَّ كم جلسةٍ بداية 10] [المبلغ 250]

لكلّ حجم: وسيطُ الشهر والثلاثة والسنة، وكم ربحاً في كلّ مدّة، وأسوأُ عُشر، وكم بدايةً نزلت دون 95$ (لا تشتري بعدها)، ونموُّ الأسبوع المركَّب — في عهدين منفصلين.
الأحجام: حصّةٌ ثابتة (سائرُ الليالي · ليلةَ ينزل VIX ‏5٪)، أو أرضيّةٌ تُحفظ من أعلى رصيدٍ ويُرهن ما فوقها. وسعرُ العقدين محسوب، والعمولةُ 2.29$ للأمر، والحدودُ حدودُ الخادم (ستّةُ عقود)."""
import sys, io, contextlib
STEP = int(sys.argv[1]) if len(sys.argv) > 1 else 10
B0 = sys.argv[2] if len(sys.argv) > 2 else "250"
FINE = len(sys.argv) > 3
sys.argv = ["x", ".35", B0]
import numpy as np
with contextlib.redirect_stdout(io.StringIO()):
    import both_paths as P
G, D, n, yr, sig = P.G, P.D, P.n, P.yr, P.sig
B0 = float(B0)


def tab(a, b):
    """كلفةُ العقدين وما يدفعانه لحدٍّ عند ‎−a وليلةَ ينزل VIX ‏‎−b."""
    k = np.floor(G.F * np.exp(np.where(G.hot, -b, -a) * .9 * G.u) + 1e-9)
    C, W = np.full((n, 6), np.nan), np.full((n, 6), np.nan)
    for w in (1, 2, 3):
        i = np.where(sig & (k >= 701 + w) & (k <= 740))[0]
        kk = k[i].astype(int)
        C[i, w] = 100 * w - 100 * (G.P[i, kk - 700] - G.P[i, kk - 700 - w]) + (1.2 if w > 1 else .8)
        W[i, w] = 100 * w - 100 * np.clip(kk - G.E[i], 0, w)
    return C, W


def gate(C, W, L=60):
    """‏D1147: لا شراءَ متى خسر مجموعُ آخر ستّين أمراً حُسمت قبل اليوم."""
    I = np.where(sig & ~np.isnan(C[:, 1]))[0]
    cs, known = np.r_[0, np.cumsum(W[I, 1] - C[I, 1] - 2.29)], np.searchsorted(I + 1, I, side="left")
    a = np.ones(n, bool)
    a[I] = (cs[known] - cs[np.maximum(known - L, 0)] > 0) | (known < L)
    return a


def tier(vx=None, mv=None):
    """أيُّ الليالي تُترك: خوفٌ لم ينزل بقدر ‏vx، ويومٌ لم يتحرّك فوق ‏mv من حركته المتوقَّعة (وحدَه أو معه)."""
    v = np.r_[np.nan, D.vix[1:] / D.vix[:-1] - 1]
    z = np.r_[np.nan, np.log(D.c[1:] / D.c[:-1]) / G.Q.u[:-1]]
    a = np.zeros(n, bool)
    if vx is not None and mv is not None:
        a = (v > vx) & (z < mv)
    elif vx is not None:
        a = v > vx
    elif mv is not None:
        a = z < mv
    return ~a


def size(C, ok, share, best, keep=None, mult=1.0):
    """عقودُ الليلة: حصّةٌ من المحفظة، أو (‏keep) مضاعفُ ما فوق الأرضيّة."""
    top = [0.0]

    def f(c, j):
        top[0] = max(top[0], c)
        if not ok[j]:
            return 0, 0
        s = best if G.hot[j] else share
        b = s * c if keep is None else min(.98 * c, mult * (best / share if G.hot[j] else 1) * max(0.0, c - keep * top[0]))
        for w in (3, 2, 1):
            one = C[j, w] + 2.4
            q = min(int(b / one + .5) if w > 1 else max(1 if keep is None else 0, int(b / one)), int(.98 * c / one), 6)
            if q > 0:
                return q, w
        return 0, 0
    return f, top


def year(C, W, make, starts, H=252):
    G.C, G.W = C, W
    out = np.empty((len(starts), H))
    for i, a in enumerate(starts):
        G.calm, _ = make()
        out[i] = P.walk(a, H, 0, P.B, 1)[0]
    return out


def show(nm, Z):
    X = np.concatenate([np.full((len(Z), 1), B0), Z], 1)
    m = X[:, 21::21] / X[:, :-21:21] - 1
    q = X[:, 63::63] / X[:, :-63:63] - 1
    y = X[:, 252] / B0 - 1
    low = (X.min(1) < 95).mean()
    dd = np.median((X / np.maximum.accumulate(X, 1)).min(1) - 1)
    wk = np.exp(np.log(np.maximum(X[:, 252], 1) / B0).mean() / 50.4) - 1
    print(f"  {nm:<34} شهر {100*np.median(m):+4.0f}% متوسّط {100*m.mean():+4.0f}% رابح {100*(m > 0).mean():3.0f}% عُشر {100*np.percentile(m, 10):+4.0f}% | ربع {100*np.median(q):+4.0f}% رابح {100*(q > 0).mean():3.0f}% | سنة {100*np.median(y):+5.0f}% رابح {100*(y > 0).mean():3.0f}% عُشر {100*np.percentile(y, 10):+4.0f}% | أسبوع مركّب {100*wk:+.2f}% هبوط {100*dd:.0f}% دون95 {100*low:.0f}%", flush=True)


PLANS = [("المعتمد: ‎−0.5 · 20/30", (.5, .4), dict(share=.2, best=.3))]
PLANS += [(f"‎−{a} · {round(100*x)}/{round(100*y)}", (a, round(a - .1, 1)), dict(share=x, best=y)) for a in (1.0, .8, .65, .5, .4) for x, y in ((.2, .3), (.3, .45), (.4, .6), (.5, .75), (.65, .9)) if (a, x) != (.5, .2)]
PLANS += [("‎−0.5 · 20/60", (.5, .4), dict(share=.2, best=.6)), ("‎−0.8 · 40/60 فوق أرضيّة 50٪", (.8, .7), dict(share=.4, best=.6, keep=.5, mult=1.0))]

if len(sys.argv) > 1 and FINE:
    b = dict(share=.2, best=.3)
    PLANS = [("المعتمد", (.5, .4), b)] + [(f"أقوى الليالي بـ{h}٪", (.5, .4), dict(share=.2, best=h / 100)) for h in (40, 50)]
    PLANS += [("تُترك متى صعد VIX", (.5, .4), dict(b, skip=(0, None))), ("تُترك متى صعد واليومُ ساكن", (.5, .4), dict(b, skip=(0, .4))), ("يُترك اليومُ الساكن", (.5, .4), dict(b, skip=(None, .3))),
              ("متى صعد VIX، والأقوى 45٪", (.5, .4), dict(share=.2, best=.45, skip=(0, None))), ("متى صعد VIX، و25/45", (.5, .4), dict(share=.25, best=.45, skip=(0, None)))]

if __name__ == "__main__":
    for lab, lo, hi in (("2002–2012", 2002, 2013), ("2013–2019", 2013, 2020), ("2020–2026", 2020, 2027)):
        A = np.where((yr >= lo) & (yr < hi))[0]
        A = A[A < n - 253][::STEP]
        print(f"══ {lab} · {len(A)} بداية من {B0:.0f}$", flush=True)
        T = {}
        for nm, z, kw in PLANS:
            kw = dict(kw)
            C, W = T.setdefault(z, tab(*z))
            ok = gate(C, W) & tier(*kw.pop("skip", (None, None)))
            show(nm, year(C, W, lambda: size(C, ok, **kw), A))

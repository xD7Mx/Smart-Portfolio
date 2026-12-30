"""مسحُ الأفكار على الأسعار الفعليّة (‏H306): كلُّ شراءٍ ممكنٍ كلَّ عشر دقائق في كلّ عقدٍ حيّ، بأربعة عشر خروجاً، ثمّ يُبحث في أحدث الجلسات
ويُحكم على ما قبلها — فيُعرف ما كان حظَّ أيّامه.

    TAPE=<مجلّدُ الأسعار> python scripts/research/saqr_paths/sim_scan.py        (يلزمه numba)

- الشراءُ بالعرض في أوّل تداولٍ بعد القرار والبيعُ بالطلب وبعمولة الأمرين، كما في ‏sim.Desk. وكلُّ جلسةٍ صوتٌ واحدٌ مهما كثرت عقودُها.
- الصيغةُ شرطان من ثماني عشرة صفة. وما نجح في الحديث يُعاد بلا تعديلٍ على القديم.
"""
import itertools
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:] = [x for x in sys.path if x and Path(x).resolve() != HERE]           # في المجلّد ‏coverage.py لنا، وnumba يستورد مكتبةً بالاسم نفسِه
import numpy as np              # noqa: E402
from numba import njit          # noqa: E402

sys.path[:0] = [str(HERE), str(HERE.parents[2] / "backend")]
import sim                      # noqa: E402

N, FEE = 195, sim.FEE / 100
#     الاسم                     درجات هدف وقف آخرُ شمعة جلساتٌ بعدها
EX = [("إلى 15:50", 0, 0., 0., 190, 0), ("درجات", 1, 0., 0., 190, 0), ("درجات ووقف 40", 1, 0., .4, 190, 0), ("هدف 10", 0, .1, 0., 190, 0), ("هدف 20", 0, .2, 0., 190, 0),
      ("هدف 20 ووقف 30", 0, .2, .3, 190, 0), ("هدف 30 ووقف 40", 0, .3, .4, 190, 0), ("هدف 50 ووقف 50", 0, .5, .5, 190, 0), ("هدف 20 · يومان", 0, .2, 0., 190, 1),
      ("هدف 30 · 3 أيام", 0, .3, 0., 190, 2), ("درجات · 3 أيام", 1, 0., 0., 190, 2), ("هدف 50 · 5 أيام", 0, .5, 0., 190, 4), ("إلى 15:50 غداً", 0, 0., 0., 190, 1),
      ("هدف 100 ووقف 50 · 5 أيام", 0, 1., .5, 190, 4)]
FN = ["من الافتتاح", "من أمس", "من VWAP", "30د", "60د", "موضعه في مدى يومه", "بعد الدرجة", "أيام", "حجم", "مال", "حجمه إلى أمسه", "العقد من أمس", "العقد من قمته", "العقد من متوسطه",
      "دفعة 10د", "ميزان السوق", "الشركات معه", "الجهة"]


@njit
def half(f, px):
    return max(.005, f * px)


@njit
def buy(g, k, n, f, over):
    """(الشمعة، الثمن): حدُّه فوق عرضِ آخر شمعةٍ بـ‏over، وينتظر شمعتين."""
    c = np.nan
    for j in range(k - 1, max(k - 4, -1), -1):
        if not np.isnan(g[j, 3]):
            c = g[j, 3]
            break
    if np.isnan(c):
        return -1, 0.
    lmt = (c + half(f, c)) * (1 + over)
    for j in range(k, min(k + 2, n)):
        o, h, lo, x, v = g[j]
        if np.isnan(x) or v < 10:
            continue
        a = o + half(f, o)
        if a > lmt:
            if lo + half(f, lo) > lmt:
                continue
            a = lmt
        return j, np.ceil(a * 100 - 1e-6) / 100
    return -1, 0.


@njit
def leave(G, d0, k0, px, f, steps, tgt, stop, last, days, size, dend):
    lock, peak, seen, dl = px * (1 - stop) if stop > 0 else -1., px, px, min(d0 + days, dend)
    for d in range(d0, dl + 1):
        n = size[d]
        for k in range(k0 + 1 if d == d0 else 0, n):
            o, h, lo, c, v = G[d, k]
            if np.isnan(c):
                continue
            w = half(f, c)
            if lock > 0 and lo - w <= lock:
                return max(0., min(lock, o - w) - .01)
            if d == dl and k >= min(last, n - 3):
                return max(0., o - w - .004)
            if tgt > 0 and h > px * (1 + tgt) + 1e-9 and h - w >= px * (1 + tgt):
                return px * (1 + tgt)
            seen, peak = c, max(peak, c - w)
            if steps:
                r = peak / px - 1
                if r >= 1.:
                    lock = max(lock, px * (1 + max(.5, .6 * r)))
                elif r >= .5:
                    lock = max(lock, px * 1.25)
                elif r >= .3:
                    lock = max(lock, px * 1.10)
    return max(0., seen - half(f, seen))


@njit
def run(G, size, slots, f, dend, ex, near):
    out = []
    for d in range(max(1, near), dend + 1):
        for k in slots:
            if k >= size[d] - 6:
                break
            if np.nansum(G[d, :k, 4]) < 200:
                continue
            j, p = buy(G[d], k, size[d], f, .03)
            if j < 0 or p < .30 or p > 2.10:                             # ما يتّسع له رصيدُ 250$
                continue
            r = np.zeros(3 + len(ex))
            r[0], r[1], r[2] = d, k, p
            for i in range(len(ex)):
                e = leave(G, d, j, p, f, ex[i][0] > 0, ex[i][1], ex[i][2], int(ex[i][3]), int(ex[i][4]), size, dend)
                r[3 + i] = (e - p - FEE * (1 + (e > 0))) / (p + FEE)
            out.append(r)
    return out


def flat(B, n):
    g = np.full((len(B.days), N, 5), np.nan)
    for i, d in enumerate(B.days):
        if d in B.px[n]:
            g[i] = B.px[n][d]
    return g


def fill(a):
    a = a.copy()
    for i in range(1, a.shape[1]):
        m = np.isnan(a[:, i])
        a[m, i] = a[m, i - 1]
    return a


def past(g):
    """ما يُعرف من شموع الرمز إلى كلّ لحظة: الإغلاقُ والمتوسّطُ والأعلى والأدنى والحجم."""
    c, v = fill(g[:, :, 3]), np.nan_to_num(g[:, :, 4])
    m = np.cumsum(np.nan_to_num(g[:, :, 1:4].mean(2)) * v, 1) / np.maximum(np.cumsum(v, 1), 1)
    hi, lo = np.fmax.accumulate(np.where(np.isnan(g[:, :, 1]), -np.inf, g[:, :, 1]), 1), np.fmin.accumulate(np.where(np.isnan(g[:, :, 2]), np.inf, g[:, :, 2]), 1)
    end = np.array([x[~np.isnan(x)][-1] if (~np.isnan(x)).any() else np.nan for x in c])
    return dict(c=c, o=g[:, 0, 0], m=m, hi=hi, lo=lo, cv=np.cumsum(v, 1), was=np.r_[np.nan, end[:-1]])


def panel(B, side):
    """صفٌّ لكلّ شراء: ‏(الجلسة، الشمعة، الثمن، نتيجةُ كلّ خروج) · صفاتُه لحظتَه · ‏(الرمز، الجهة)."""
    D, size, slots = B.days, np.array([B.size(d) for d in B.days]), np.arange(5, 170, 5)
    ex, R, F, who, S = np.array([x[1:] for x in EX], float), [], [], [], {}
    for s, L in B.of.items():
        S[s] = u = past(flat(B, s))
        far = sim.NEAR if s in sim.FUNDS else sim.FAR
        for n, e, w, K in L:
            dend = max((i for i, d in enumerate(D) if d <= e), default=-1)
            near = min((i for i, d in enumerate(D) if (e - d).days <= far), default=len(D))      # قبلها درجاتُ الأرشيف ناقصةٌ بما وقع بعدها
            if dend < 1 or near > dend:
                continue
            g = flat(B, n)
            q = past(g)
            for r in run(g, size, slots, sim.HALF.get(s, .04), dend, ex, near):
                d, k = int(r[0]), int(r[1])
                j, px, c, cv = k - 1, u["c"][d, k - 1], q["c"][d, k - 1], q["cv"][d, k - 1]
                span = max(u["hi"][d, j] - u["lo"][d, j], 1e-9)
                z = side.get(D[d], {}).get(k, (None, 0, .5))
                R.append(r)
                who.append((s, w))
                F.append([w * (px / u["o"][d] - 1), w * (px / u["was"][d] - 1), w * (px / u["m"][d, j] - 1), w * (px / u["c"][d, max(0, j - 15)] - 1), w * (px / u["c"][d, max(0, j - 30)] - 1),
                          (px - u["lo"][d, j] if w > 0 else u["hi"][d, j] - px) / span, w * (K / px - 1), (e - D[d]).days, cv, cv * q["m"][d, j] * 100,
                          cv / max(q["cv"][max(0, d - 3):d, -1].mean(), 50), c / q["was"][d] - 1, c / q["hi"][d, j] - 1, c / q["m"][d, j] - 1, (cv - q["cv"][d, max(0, j - 5)]) / max(cv / k * 5, 1),
                          w * z[1], z[2] if w > 0 else 1 - z[2], 0 if not z[0] else (1 if (z[0] == "call") == (w > 0) else -1)])
    return np.array(R), np.array(F), np.array([x[0] for x in who]), np.array([x[1] for x in who])


def scan(title, base, cut, exs, R, F, w, top=6):
    day, slot, X = R[:, 0].astype(int), R[:, 1], R[:, 3:]
    ds = np.unique(day[base])
    new, old = np.isin(day, ds[-cut:]), np.isin(day, ds[:-cut])
    C = {"كول": w > 0, "بوت": w < 0, "قبل 11": slot <= 45, "11–13": (slot > 45) & (slot <= 105), "بعد 13:30": slot >= 120}
    for i, n in enumerate(FN):
        v = F[:, i]
        q = v[base & ~np.isnan(v)]
        if len(np.unique(q)) < 6:
            C |= {f"{n}={u:g}": v == u for u in np.unique(q)}
            continue
        a, b, c, d = np.quantile(q, [.1, .3, .7, .9])
        C |= {n + " أدنى10": v <= a, n + " أدنى30": v <= b, n + " أعلى30": v >= c, n + " أعلى10": v >= d}

    def votes(m, e):
        s, n = np.bincount(day[m], X[m, e]), np.bincount(day[m])
        return s[n > 0] / n[n > 0], (X[m, e] > 0).mean()
    print(f"\n{title}: {base.sum()} شراء · أحدث {cut} جلسات ثمّ {len(ds) - cut} قبلها")
    print("  كلُّها بلا شرط (حديث/قديم): " + " · ".join(f"{EX[e][0]} {100 * votes(base & new, e)[0].mean():+.0f}/{100 * votes(base & old, e)[0].mean():+.0f}٪" for e in exs))
    res = []
    for a, b in itertools.combinations_with_replacement(C, 2):
        m = base & new & C[a] & C[b]
        if m.sum() < 40 or len(np.unique(day[m])) < max(4, cut - 2):
            continue
        for e in exs:
            z, p = votes(m, e)
            res.append((z.mean() / max(z.std(), .05) * len(z) ** .5, a, b, e, z.mean(), p))
    res.sort(key=lambda r: -r[0])
    back = []
    for r in res[:200]:
        m = base & old & C[r[1]] & C[r[2]]
        back.append((*votes(m, r[3]), int(m.sum())) if m.sum() >= 15 else None)
    ok = [(z.mean(), p) for z, p, _ in filter(None, back)]
    if ok:
        t = np.array(ok)
        print(f"  أقوى 200 صيغة: نجحت في الحديث {100 * np.mean([r[5] for r in res[:200]]):.0f}٪ وربحت {100 * np.mean([r[4] for r in res[:200]]):+.0f}٪ ⇐ في القديم {100 * t[:, 1].mean():.0f}٪ و{100 * t[:, 0].mean():+.0f}٪، ورابحٌ منها {100 * (t[:, 0] > 0).mean():.0f}٪")
    for r, b in list(zip(res, back))[:top]:
        print(f"    {r[1]} + {r[2]} | {EX[r[3]][0]}: {100 * r[5]:.0f}٪ {100 * r[4]:+.0f}٪ ⇐ " + (f"{100 * b[1]:.0f}٪ {100 * b[0].mean():+.0f}٪ ({b[2]})" if b else "لا يكفي"))


if __name__ == "__main__":
    os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://x:x@localhost/x")
    from app.services import market_side as MS
    B = sim.Book()
    R, F, sym, w = panel(B, {d: sim.side_rows(B, d, MS) for d in B.days[-14:]})
    fund, left = np.isin(sym, sim.FUNDS), R[:, 0] <= len(B.days) - 3                       # ‏left: بقيت بعده جلستان، وإلا فمدّتُه مقطوعة
    print(len(R), "شراء ·", len(set(sym)), "رمزاً ·", len(np.unique(R[:, 0])), "جلسة")
    scan("الشركات في يومها", ~fund, 6, (1, 2, 5, 6, 7), R, F, w)
    scan("الصندوقان في يومهما", fund, 4, (1, 2, 5, 6, 7), R, F, w)
    scan("الشركات حتى ثلاث جلسات", ~fund & left, 4, (8, 9, 10, 11), R, F, w)

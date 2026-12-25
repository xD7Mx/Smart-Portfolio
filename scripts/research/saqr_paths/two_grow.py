"""‏H217 (تتمّة) — هل يرفع النطاقُ (عقدا الصعود ومعهما عقدان فوق السعر) نموَّ 250$ على القاعدة المعتمدة؟ وهل تصلح به ليالٍ جديدة؟ بمساراتٍ مخلوطةٍ كما في big_boot.py.

    PYTHONPATH=<duckdb> python two_grow.py <مجلّد المصفوفات>

الثمنُ الفعليُّ من لقطة الإغلاق بالعرض، وعمولةُ الأمر 2.4$ لعقدين و4.8$ لأربعة (وبـ2.4$ لو عُدّت الأربعةُ أمراً واحداً). مالُ الليلة محجوزٌ إلى ما بعد إغلاق الغد."""
import sys

ARG = sys.argv[1:]
sys.argv = ["x"]
import numpy as np  # noqa: E402

import real_shapes as R  # noqa: E402

B0, WD = 250.0, (5, 3, 2, 1)
AT = {a: j for j, a in enumerate(R.NAMES)}


def legs(X, C, z1, z2=None):
    """لكلّ عرض: (الكلفة، المدفوع) بالدولار بلا عمولة. ‏z2: موضعُ العقدين فوق السعر."""
    out = {}
    for w in WD:
        f = 2.29 / 9 * w                                                    # عمولةُ المصفوفة لعقدٍ واحد
        a = AT[f"صاعد {z1:+} عرض {w}"]
        c, v = C[:, a] - f, X[:, a] * C[:, a]
        if z2 is not None:
            b = AT[f"هابط {z2:+} عرض {w}"]
            c, v = c + C[:, b] - f - 100 * w, v + X[:, b] * C[:, b] - 100 * w
        out[w] = np.where(c > 4 * w, c, np.nan), v
    return out


def life(L, nights, f, fee, ix):
    cash, back, p, g = B0, 0.0, [B0], []
    for i in ix:
        free, cash = cash, cash + back
        back, worth = 0.0, cash
        k = nights[i]
        if k:
            for w in WD:
                c, v = L[k - 1][w][0][i], L[k - 1][w][1][i]
                if not np.isfinite(c + v):
                    continue
                q = min(int(f * worth / (c + fee[k - 1]) + 1e-9), int(free / (c + fee[k - 1]) + 1e-9), 6)
                if not q and w == 1 and free >= c + fee[k - 1]:
                    q = 1
                if q:
                    cash -= q * (c + fee[k - 1])
                    back = q * v
                    g.append(q * (v - c - fee[k - 1]))
                    break
        p.append(cash + back)
    return p, g


def main(paths=700, seed=5):
    z = np.load(f"{ARG[0]}/SPY.npz")
    X, sg, C = z["X"], z["sg"], z["C"]
    S = R.states(sg)
    sig = S["القوّة"].astype(int)
    one = legs(X, C, -.75)
    add = {"RSI2 فوق 95 بلا إشارة": S["RSI2 فوق 95"] & (sig == 0), "خمسةٌ صاعدة بلا إشارة": S["خمسةٌ صاعدة"] & (sig == 0), "ثلاثةٌ صاعدة بلا إشارة": S["ثلاثةٌ صاعدة"] & (sig == 0)}
    ok = np.isfinite(sg)
    print("ليالٍ جديدة — العائدُ على الكلفة بعرض 2 (قديم | حديث):")
    for k, m in add.items():
        for nm, L, fe in (("عقدا الصعود", one, 2.4), ("النطاق حتى +1.5", legs(X, C, -.75, 1.5), 4.8)):
            o = []
            for lo, hi in ((16800, R.CUT), (R.CUT, 99999)):
                u = m & ok & (R.DD >= lo) & (R.DD < hi) & np.isfinite(L[2][0])
                r = (L[2][1][u] - L[2][0][u] - fe) / (L[2][0][u] + fe)
                o.append(f"{u.sum()} ليلة نجح {100 * (r > 0).mean():.0f}٪ {100 * r.mean():+.1f}٪ (‏t {r.mean() / r.std() * len(r) ** .5:+.1f})")
            print(f"  {k} · {nm}: " + " | ".join(o))
    RULES = [("المعتمدة: عقدان", [one], sig, .85, [2.4])]
    for z2 in (1.0, 1.25, 1.5, 1.75):
        for fe in (4.8, 2.4):
            RULES.append((f"نطاقٌ حتى {z2:+} بعمولة {fe}$", [legs(X, C, -.75, z2)], sig, .85, [fe]))
    RULES.append(("نطاقٌ من -0.5 حتى +1.5 بعمولة 4.8$", [legs(X, C, -.5, 1.5)], sig, .85, [4.8]))
    RULES.append(("المعتمدة + RSI2 فوق 95 بعقدين", [one], np.where(sig | add["RSI2 فوق 95 بلا إشارة"], 1, 0), .85, [2.4]))
    RULES.append(("المعتمدة + خمسةٌ صاعدة بعقدين", [one], np.where(sig | add["خمسةٌ صاعدة بلا إشارة"], 1, 0), .85, [2.4]))
    last = np.where(ok)[0][-1] - 2
    for lab, lo, hi in (("2016 ⇐ 10/2022", 16800, R.CUT), ("11/2022 ⇐ 12/2025", R.CUT, 99999)):
        T = np.where((R.DD >= lo) & (R.DD < hi) & (np.arange(R.n) < last))[0]
        IX = []
        for bl in (9, 21, 63):
            a = np.random.default_rng(seed + bl).choice(T[:-bl], size=(paths, 63 // bl))
            IX.append((a[:, :, None] + np.arange(bl)).reshape(paths, 63))
        IX = np.concatenate(IX)
        print(f"══ {lab}")
        for nm, L, nights, f, fee in RULES:
            A = [life(L, nights, f, fee, i) for i in IX]
            P, t = np.array([a[0] for a in A]), np.array([x for a in A for x in a[1]])
            e = P[:, 63]
            print(f"  {nm}: الأسبوع {100 * ((np.median(e) / B0) ** (5 / 63) - 1):+.1f}٪ · نجح {100 * (t > 0).mean():.0f}٪ {t.mean():+.1f}$ · شهر {np.median(P[:, 21]):.0f} · ثلاثة {np.median(e):.0f} · ضعفُه {100 * (P.max(1) >= 500).mean():.0f}٪ · دون نصفه {100 * (P.min(1) < 125).mean():.0f}٪", flush=True)


if __name__ == "__main__":
    main()

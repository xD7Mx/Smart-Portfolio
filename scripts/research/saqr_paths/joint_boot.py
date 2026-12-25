"""‏H212 (إعادةُ حكم) — القاعدةُ الأكبر والارتدادُ في رصيدٍ واحد، على ترتيباتٍ مخلوطةٍ لا على تاريخٍ واحد (‏D1177).

    python joint_boot.py <مجلّد المصفوفات> [عمولةُ أمر الأسهم 0.35] [المبلغ 250]"""
import sys

ARG = sys.argv[1:]
sys.argv = ["x", ARG[0], ARG[1] if len(ARG) > 1 else "0.35", ARG[2] if len(ARG) > 2 else "250"]
import numpy as np  # noqa: E402

import big_joint as J  # noqa: E402

R, L, B0 = J.R, J.L, J.B0


def main(paths=600, seed=11):
    last = np.where(np.isfinite(L.sg))[0][-1] - 2
    for lab, lo, hi in (("2016 ⇐ 10/2022", 16800, R.CUT), ("11/2022 ⇐ 12/2025", R.CUT, 99999)):
        T = np.where((R.DD >= lo) & (R.DD < hi) & (np.arange(R.n) < last))[0]
        IX = []
        for bl in (21, 63):
            a = np.random.default_rng(seed + bl).choice(T[:-bl], size=(paths, 63 // bl))
            IX.append((a[:, :, None] + np.arange(bl)).reshape(paths, 63))
        IX, base = np.concatenate(IX).tolist(), None
        for nm, sh, first in (("وحدَها", 0, True), ("مع الارتداد، العقدان أوّلاً", 1.0, True), ("بنصف النقد", .5, True), ("الأسهمُ أوّلاً", 1.0, False)):
            A = [J.life(-.75, .85, 0, 0, sh, first, i) for i in IX]
            X, r = np.array([a[0] for a in A]), np.array([x for a in A for x in a[2]])
            e = X[:, 63]
            g = np.log(np.maximum(e, 1) / B0)
            base = g if base is None else base
            print(f"{lab} · {J.FEE}$ · {nm}: الأسبوع {100 * ((np.median(e) / B0) ** (5 / 63) - 1):+.1f}٪ مركَّب {100 * (np.exp(g.mean() * 5 / 63) - 1):+.2f}٪ (زاد في {100 * (g > base + 1e-9).mean():.0f}٪ ونقص في {100 * (g < base - 1e-9).mean():.0f}٪) · عقدان {np.mean([len(a[1]) for a in A]):.1f} وارتداد {len(r) / len(A):.1f}"
                  f"{f' نجح {100 * (r > 0).mean():.0f}٪ {r.mean():+.1f}$' if len(r) else ''} · شهر {np.median(X[:, 21]):.0f} · ثلاثة {np.median(e):.0f} · رابحٌ {100 * (e > B0 + .01).mean():.0f}٪ · ضعفُه {100 * (X.max(1) >= 2 * B0).mean():.0f}٪ · دون نصفه {100 * (X.min(1) < .5 * B0).mean():.0f}٪", flush=True)


if __name__ == "__main__":
    main()

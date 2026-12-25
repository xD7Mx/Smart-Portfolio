"""‏H219 — كم ليلةً رابحةً يحتاجها نموُّ 20٪ في الأسبوع؟ القاعدةُ المعتمدة نفسُها (‎−0.75 و85٪ من 250$) لو تكرّرت ليالٍ بجودة ليلة الإشارة أكثرَ ممّا في السوق.

    PYTHONPATH=<duckdb> python cap_nights.py <مجلّد المصفوفات>

ليالي كلِّ مسارٍ تُسحب من ليالي الإشارة الحقيقيّة في عهدها، وتوضع في الأسبوع بالعدد المطلوب. ليس قاعدةً تُشترى بل سقفٌ يُعرف به ما ينقص."""
import sys

ARG = sys.argv[1:]
sys.argv = ["x", ARG[0]]
import numpy as np  # noqa: E402

import big_boot as O  # noqa: E402

B, N, R = O.B, O.N, O.R


def main(paths=1000, seed=3):
    last = np.where(np.isfinite(O.L.sg))[0][-1] - 2
    idle = np.where(~N)[0][100]                                              # جلسةٌ بلا إشارة
    for lab, lo, hi in (("2016 ⇐ 10/2022", 16800, R.CUT), ("11/2022 ⇐ 12/2025", R.CUT, 99999)):
        u = (R.DD >= lo) & (R.DD < hi) & (np.arange(R.n) < last)
        S, rng = np.where(u & N)[0], np.random.default_rng(seed)
        print(f"══ {lab} · ليالي الإشارة في الأسبوع فعلاً {5 * (u & N).sum() / u.sum():.1f}")
        for per, at in ((1, (0,)), (2.5, None), (5, (0, 1, 2, 3, 4))):
            for f in (.35, .5, .65, .85, .97):
                E = []
                for _ in range(paths):
                    on = [k % 2 == 0 for k in range(63)] if at is None else [k % 5 in at for k in range(63)]
                    E.append(O.life(-.75, f, [rng.choice(S) if a else idle for a in on])[0])
                P = np.array(E)
                e = P[:, 63]
                print(f"  {per} ليالٍ في الأسبوع · حصّة {100 * f:.0f}٪: الأسبوع {100 * ((np.median(e) / B.B0) ** (5 / 63) - 1):+.1f}٪ · شهر {np.median(P[:, 21]):.0f} · ثلاثة {np.median(e):.0f} · دون نصفه {100 * (P.min(1) < .5 * B.B0).mean():.0f}٪", flush=True)


if __name__ == "__main__":
    main()

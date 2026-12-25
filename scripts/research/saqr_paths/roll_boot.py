"""‏H218 — تحريرُ المال قبل الإغلاق، على ترتيباتٍ مخلوطةٍ لا على تاريخٍ واحد: ليلتا إشارةٍ متتابعتان، يُغلق عقدا أمسِ قبيل الإغلاق فتُشترى الليلةُ الثانية بمالهما.

    PYTHONPATH=<duckdb> python roll_boot.py <مجلّد المصفوفات> <e.db>

‏H211 (‏big_roll.py) رفضها بتاريخٍ واحدٍ فاتت فيه ليالٍ ضعيفةٌ مصادفة، و‏D1177 أثبت أنّ ذلك القياسَ يضلّل. هنا مقاطعُ التاريخ مخلوطةٌ كما في big_boot.py، والبيعُ بطلب SPY الحقيقيّ في لقطة إغلاق
يوم الانتهاء (‏Philipp D. Dubach، Historic Options Dataset، رخصة MIT، عبر github.com/anahatsingh-ui/options-dataset-hist)، وعمولةُ أمرٍ ثانية، وحسمٌ على ثمن البيع لأنّ سوق XSP أوسع."""
import sys

ARG = sys.argv[1:]
sys.argv = ["x", ARG[0], ARG[1], "250"]
import numpy as np  # noqa: E402

import big_roll as O  # noqa: E402

B, L, R, SS, DD, n = O.B, O.L, O.R, O.SS, O.DD, O.n
B0 = 250.0


def life(z, f, ix, S, mode, cut=0.0, only=0.0, fee2=SS.FEE):
    """‏mode: ‏0 ينتظر الحسم · ‏1 يبيع عقدَي أمسِ متى جاءت إشارة. ‏only: لا يبيع إلا إن بلغ ثمنُهما هذه النسبةَ من عرضهما."""
    c, v = B.LEG[z]
    cash, held, p, got, miss = B0, None, [B0], [], 0
    for i in ix:
        after = cash + (held[1] if held else 0.0)
        free, worth = cash, after
        if held and mode and L.night[i]:
            j, w, q = held[0], held[2], held[3]
            x = S[z][w][j] * (1 - cut)
            if np.isfinite(x) and x * q > 3 * fee2 and x >= only * 100 * w:
                free = worth = after = cash + q * x - fee2
        cash, held = after, None
        if L.night[i]:
            done = False
            for w in B.W:
                ck, vk, e = c[w][i], v[w][i], B.EST[z][w][i]
                if not np.isfinite(ck + vk + e):
                    continue
                cap = min(w - .01, round(e + SS.REACH * w, 2))
                q = min(int(f * worth / (100 * (e + .02 * w) + SS.FEE) + 1e-9), int(free / (100 * cap + SS.FEE) + 1e-9), 6)
                if not q and w == 1 and free >= 100 * cap + SS.FEE:
                    q = 1
                if q:
                    if ck <= 100 * cap + 1e-6:
                        cash -= q * (ck + SS.FEE)
                        held = (i, q * vk, w, q)
                        got.append(q * (vk - ck - SS.FEE))
                    done = True
                    break
            miss += not done
        p.append(cash + (held[1] if held else 0))
    return p, got, miss


def main(paths=500, seed=11):
    S = O.sells()
    last = np.where(np.isfinite(L.sg))[0][-1] - 2
    HOW = [("ينتظر الحسم", 0, 0, 0), ("يبيع كلَّ مرّة", 1, 0, 0), ("يبيع ما بلغ 97٪", 1, 0, .97), ("يبيع ما بلغ 97٪ وبأقلّ 2٪", 1, .02, .95), ("يبيع بأقلّ 5٪", 1, .05, 0)]
    for lab, lo, hi in (("2016 ⇐ 10/2022", 16800, R.CUT), ("11/2022 ⇐ 12/2025", R.CUT, 99999)):
        T = np.where((DD >= lo) & (DD < hi) & (np.arange(n) < last))[0]
        IX = []
        for bl in (9, 21, 63):
            a = np.random.default_rng(seed + bl).choice(T[:-bl], size=(paths, 63 // bl))
            IX.append((a[:, :, None] + np.arange(bl)).reshape(paths, 63))
        IX = np.concatenate(IX)
        for z, f in ((-.75, .85), (-1.0, .85), (-.75, .6)):
            for nm, mode, cut, only in HOW:
                A = [life(z, f, i, S, mode, cut, only) for i in IX]
                P, t = np.array([a[0] for a in A]), np.array([x for a in A for x in a[1]])
                e = P[:, 63]
                print(f"{lab} · {z} و{100 * f:.0f}٪ · {nm}: الأسبوع {100 * ((np.median(e) / B0) ** (5 / 63) - 1):+.1f}٪ · أوامر {len(t) / len(A):.1f} فاته {np.mean([a[2] for a in A]):.1f} · شهر {np.median(P[:, 21]):.0f} · ثلاثة {np.median(e):.0f} "
                      f"· رابحٌ {100 * (e > B0 + .01).mean():.0f}٪ · ضعفُه {100 * (P.max(1) >= 2 * B0).mean():.0f}٪ · دون نصفه {100 * (P.min(1) < .5 * B0).mean():.0f}٪", flush=True)


if __name__ == "__main__":
    main()

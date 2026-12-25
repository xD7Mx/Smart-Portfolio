"""‏D1177 — نموُّ القاعدة الأكبر بلا أثرٍ لترتيب الليالي: مساراتُ ثلاثة أشهرٍ تُركَّب بالقرعة من مقاطع التاريخ نفسِه، بدل تاريخٍ واحدٍ متّصل.

    PYTHONPATH=<duckdb> python big_boot.py <مجلّد المصفوفات> [المبلغ 250]

‏big_rule.py يبدأ من كلّ جلسةٍ في تاريخٍ واحد، ونصفُ ليالي الإشارة منذ 11/2022 يلي أختَه فتفوت الثانيةُ لأنّ المال محجوز. فأيُّ الليالي فاتت وقع مرّةً واحدةً في التاريخ كلِّه، وصادف أنّ ما فات
خسر (ثانيةُ الليالي 82٪ و‎+2.8$ أمام 92٪ و‎+15.8$ لأولاها). ولو أُخذت الثانيةُ وتُركت الأولى نزل نموُّ الأسبوع من ‎+4.8 إلى نحو ‎+2٪. وهنا تتبدّل البداياتُ فيُؤخذ الوسيطُ على الترتيبات كلِّها."""
import sys

import numpy as np

import big_rule as B

L, R, SS, N = B.L, B.R, B.SS, B.L.night
RULES = [(-.75, f) for f in (.5, .6, .75, .85, .97)] + [(-.5, .75), (-.5, .85), (-1.0, .85)]


def life(z, f, ix):
    c, v = B.LEG[z]
    cash, back, p, g = B.B0, 0., [B.B0], []
    for i in ix:
        free, cash = cash, cash + back
        back, worth = 0., cash
        if N[i]:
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
                        back = q * vk
                        g.append(q * (vk - ck - SS.FEE))
                    break
        p.append(cash + back)
    return p, g


def main(paths=1200, seed=11):
    last = np.where(np.isfinite(L.sg))[0][-1] - 2
    grow = lambda e: 100 * ((np.median(e) / B.B0) ** (5 / 63) - 1)                           # noqa: E731
    for lab, lo, hi in (("2016 ⇐ 10/2022", 16800, R.CUT), ("11/2022 ⇐ 12/2025", R.CUT, 99999)):
        S = np.where((R.DD >= lo) & (R.DD < hi) & (np.arange(R.n) < last))[0]
        IX = {}
        for bl in (9, 21, 63):
            rng = np.random.default_rng(seed + bl)
            a = rng.choice(S[:-bl], size=(paths, 63 // bl))
            IX[bl] = (a[:, :, None] + np.arange(bl)).reshape(paths, 63)
        for z, f in RULES:
            out, P, t = [], [], []
            for bl, ix in IX.items():
                A = [life(z, f, i) for i in ix]
                q = np.array([a[0] for a in A])
                out.append(grow(q[:, 63]))
                P.append(q)
                t += [x for a in A for x in a[1]]
            P, t = np.concatenate(P), np.array(t)
            print(f"{lab} · {z} و{100 * f:.0f}٪: الأسبوع {grow(P[:, 63]):+.1f}٪ (مقاطعُ 9 و21 و63 جلسة: {' · '.join(f'{x:+.1f}' for x in out)}) · نجح {100 * (t > 0).mean():.0f}٪ · شهر {np.median(P[:, 21]):.0f}$ · ثلاثة {np.median(P[:, 63]):.0f}$ · "
                  f"رابحٌ {100 * (P[:, 63] > B.B0 + .01).mean():.0f}٪ · ضعفُه {100 * (P.max(1) >= 2 * B.B0).mean():.0f}٪ · دون نصفه {100 * (P.min(1) < .5 * B.B0).mean():.0f}٪", flush=True)


if __name__ == "__main__":
    main()

"""‏H212 — القاعدةُ الأكبر والارتدادُ (‏H054) في رصيدٍ واحد من 250$: هل يرفع تشغيلُ المال الخامل بين ليالي الإشارة نموَّ الأسبوع؟

    python big_joint.py <مجلّد المصفوفات> [عمولةُ أمر الأسهم 0.35] [المبلغ 250]

عقدا الليلة بعرض SPY الحقيقيّ وحجم الخادم وحدّ أمره (‏big_rule.py)، والارتدادُ بأسهمٍ صحيحةٍ من TQQQ وUPRO كما في both_paths.py. ومالُ الليلة لا يعود إلا بعد إغلاق الغد، وثمنُ ما بيع
من الأسهم لا يُستعمل في يومه. كلُّ جلسةٍ بداية، وثلاثةُ أشهرٍ لكلٍّ منها."""
import contextlib
import io
import sys

OUT, FEE, B0 = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "0.35", sys.argv[3] if len(sys.argv) > 3 else "250"
sys.argv = ["x", FEE, B0]
with contextlib.redirect_stdout(io.StringIO()):
    import both_paths as P
sys.argv = ["x", OUT, B0]
import big_rule as B  # noqa: E402
import numpy as np  # noqa: E402

L, R, SS, U, fee, CUM = B.L, B.R, B.SS, P.U, P.fee, P.B
B0 = float(B0)
assert list(P.D.d) == list(R.D.d)


def life(z, f, s, H, share, first, ix=None):
    """‏ix: جلساتٌ مخلوطةٌ بدل المتتابعة (‏joint_boot.py) — وعند كلّ انتقالٍ بين مقطعين يُباع ما بقي من الأسهم بسعره. ‏share: نصيبُ الارتداد من النقد (صفرٌ بلا ارتداد) · ‏first: ليلةَ الإشارة يُخصم للعقدين قبل الارتداد."""
    c, v = B.LEG[z]
    cash, back, pos, p, spr, reb, was = B0, 0.0, None, [B0], [], [], None
    for i in (range(s, s + H) if ix is None else ix):
        if pos and i != was + 1:
            net = pos["v"] * .9998 - fee(pos["q"])
            reb.append(net - pos["cost"])
            cash, pos = cash + net, None
        was = i
        if pos:                                                               # حركةُ اليوم على الأسهم
            pos["v"] *= 1 + U[pos["k"]]["g"][i]
            pos["age"] += 1
        free, late, done = cash, back, False                                  # ما يعود الليلةَ: حسمُ أمس، وثمنُ ما يُباع
        worth = cash + back + (pos["v"] if pos else 0)
        if pos:
            A = U[pos["k"]]
            x, m, r = A["c"][i], A["m"][i], A["r"][i]
            net = pos["v"] * .9998 - fee(pos["q"])
            if pos["up"]:
                pos["b"] |= x < m
                out = r > 70 and (pos["b"] or net > pos["cost"])
            else:
                out = net > pos["cost"] or pos["age"] >= 10
            if out:
                late += net
                reb.append(net - pos["cost"])
                pos, done = None, True
        back = 0.0

        def stock(free, pos):
            if pos and not done:
                A = U[pos["k"]]
                x = A["c"][i]
                if pos["up"] and pos["n"] < len(CUM) and x < pos["last"]:
                    q = max(0, min(int((CUM[pos["n"]] * pos["plan"] - pos["sp"]) / A["px"]), int((free - fee(1) - .5) / A["px"])))
                    if q:
                        w = q * A["px"]
                        k = fee(q)
                        free -= w + k
                        pos.update(v=pos["v"] + w * .9998, q=pos["q"] + q, cost=pos["cost"] + w + k, sp=pos["sp"] + w)
                    pos["n"] += 1
                    pos["last"] = x
            elif not pos and not done and share:
                for k, A in enumerate(U):
                    x, m, r, r0 = A["c"][i], A["m"][i], A["r"][i], A["r"][i - 1]
                    if np.isnan(x):
                        continue
                    if x > m and r < 25 and r0 < 25:
                        q, up = max(1, int(CUM[0] * share * free / A["px"])), True
                    elif x <= m and r < 10:
                        q, up = max(1, round(.5 * share * free / A["px"])), False
                    else:
                        continue
                    q = min(q, int((free - fee(1) - .5) / A["px"]))
                    if q < 1:
                        continue
                    w, g = q * A["px"], fee(q)
                    pos = dict(k=k, up=up, v=w * .9998, q=q, cost=w + g, n=1, plan=share * free, sp=w, last=x, b=False, age=0)
                    free -= w + g
                    break
            return free, pos

        if not first:
            free, pos = stock(free, pos)
        if L.night[i]:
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
                        free -= q * (ck + SS.FEE)
                        back = q * vk
                        spr.append(q * (vk - ck - SS.FEE))
                    break
        if first:
            free, pos = stock(free, pos)
        cash = free + late
        p.append(cash + back + (pos["v"] if pos else 0))
    return p, spr, reb


if __name__ == "__main__":
    last = np.where(np.isfinite(L.sg))[0][-1] - 64
    print(f"عمولةُ أمر الأسهم {FEE}$ · من {B0:.0f}$")
    for lab, lo, hi in (("2016 ⇐ 10/2022", 16800, R.CUT), ("11/2022 ⇐ 12/2025", R.CUT, 99999)):
        S = np.where((R.DD >= lo) & (R.DD < hi) & (np.arange(R.n) < last))[0]
        base = {}
        for z, f in ((-.75, .75), (-.5, .2)):
            for nm, sh, first in (("وحدَها", 0, True), ("مع الارتداد، العقدان أوّلاً", 1.0, True), ("مع الارتداد بنصف النقد", .5, True), ("مع الارتداد، الأسهمُ أوّلاً", 1.0, False)):
                A = [life(z, f, s, 63, sh, first) for s in S]
                X = np.array([a[0] for a in A])
                e, g = X[:, 63], np.log(np.maximum(X[:, 63], 1) / B0)
                base.setdefault((z, f), g)
                d = (g - base[z, f])
                blk = np.array([d[k:k + 63].mean() for k in range(0, len(d) - 62, 63)])               # كتلٌ لا تتداخل
                t = blk.mean() / blk.std(ddof=1) * len(blk) ** .5 if d.any() else 0
                r = np.array([x for a in A for x in a[2]])
                print(f"  {lab} · {z} حصّةُ {100 * f:.0f}٪ · {nm}: عقدان {np.mean([len(a[1]) for a in A]):.1f} وارتداد {len(r) / len(S):.1f}{f' نجح {100 * (r > 0).mean():.0f}٪' if len(r) else ''} · شهر {np.median(X[:, 21]):.0f}$ · ثلاثة {np.median(e):.0f}$ (المتوسّط {e.mean():.0f}) ⇐ "
                      f"الأسبوع {100 * ((np.median(e) / B0) ** (5 / 63) - 1):+.1f}٪ مركَّب {100 * (np.exp(g.mean() * 5 / 63) - 1):+.2f}٪ (t الفرق {t:+.1f}) · رابحٌ {100 * (e > B0 + .01).mean():.0f}٪ · دون نصفه {100 * (X.min(1) < .5 * B0).mean():.0f}٪")

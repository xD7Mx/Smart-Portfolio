"""‏H217 — عقودٌ من الجهتين بأسعارٍ حقيقيّة: نطاقٌ وفراشةٌ (صاعدٌ وهابطٌ معاً بعرضٍ واحد)، في كلّ حالٍ للسوق ولكلّ أجل. ‏H195 جرّب كلَّ فارقٍ وحدَه، والجمعُ يخسر من جهةٍ واحدةٍ فقط فقد يثبت حيث لا يثبت طرفُه.

    PYTHONPATH=<duckdb> python two_sided.py <مجلّد الحفظ> [SPY QQQ IWM] [أجل 1 2 3 5 10]

المصدر كما في real_shapes.py (‏Philipp D. Dubach، رخصة MIT). الكلفةُ مجموعُ الكلفتين ناقصاً العرضَ المدفوع حتماً، والعمولةُ لأمرين. ولا يُعدّ ناجحاً إلا ما ربح 4٪ فأكثر بـ‏t ‏2 في كلّ عهدٍ من العهدين،
ويُقارن العددُ بمثله على حالاتٍ أُزيحت في الزمن: ما لم يفُقه فمصادفة."""
import sys

ARG = sys.argv[1:]
sys.argv = ["x"]
import numpy as np  # noqa: E402

import real_shapes as R  # noqa: E402

WD = (1, 2, 3, 5)


def shapes(X, C):
    """(الاسم، الناتجُ لكلّ دولارٍ يُخاطَر به، الكلفةُ بالدولار) لكلّ جمعٍ: صاعدٌ عند ‏z1 وهابطٌ عند ‏z2."""
    nm, W, K = [], [], []
    at = {a: j for j, a in enumerate(R.NAMES)}
    for w in WD:
        for z1 in R.Z:
            for z2 in R.Z:
                if z2 < z1 - 1e-9 or z1 < -1.76 or z2 > 1.76:
                    continue
                a, b = at[f"صاعد {z1:+} عرض {w}"], at[f"هابط {z2:+} عرض {w}"]
                ca, cb = C[:, a], C[:, b]
                risk = ca + cb - 100 * w
                net = X[:, a] * ca + X[:, b] * cb - 100 * w
                ok = risk > 100 * w * .06
                nm.append((w, z1, z2))
                W.append(np.where(ok, net / np.where(ok, risk, 1), np.nan))
                K.append(np.where(ok, risk, np.nan))
    return nm, np.array(W).T, np.array(K).T


def tv(x):
    m, s, k = np.nanmean(x, 0), np.nanstd(x, 0), np.isfinite(x).sum(0)
    return np.where((k >= 25) & (s > 0), m / np.where(s > 0, s, 1) * np.sqrt(k), np.nan), m, k


def main():
    src, names, H = ARG[0], [a for a in ARG[1:] if a.isalpha()] or ["SPY"], [int(a) for a in ARG[1:] if a.isdigit()] or [1]
    for s in names:
        for h in H:
            z = np.load(f"{src}/{s}{h if h > 1 else ''}.npz")
            X, sg, C = z["X"], z["sg"], z["C"]
            nm, W, K = shapes(X, C)
            r = W - 1
            S = R.states(sg)
            ok = np.isfinite(sg) & (R.DD >= 14900)
            old, new = ok & (R.DD < R.CUT), ok & (R.DD >= R.CUT)

            def count(shift, show=False):
                hits = []
                for k, m in S.items():
                    m = np.roll(np.asarray(m, bool), shift)
                    (ta, ma, na), (tb, mb, nb) = tv(r[old & m]), tv(r[new & m])
                    g = (ta >= 2) & (tb >= 2) & (ma >= .04) & (mb >= .04)
                    hits += [(min(ta[j], tb[j]), k, nm[j], ma[j], mb[j], na[j], nb[j], ta[j], tb[j], float(np.nanmedian(K[new & m][:, j])), float(np.nanmean(r[ok & m][:, j] > 0))) for j in np.flatnonzero(g)]
                return sorted(hits, reverse=True)
            real = count(0)
            fake = [len(count(q)) for q in (37, 91, 173, 311, 577)]
            print(f"══ {s} أجل {h} · {len(S)} حالاً × {len(nm)} شكلاً · نجح {len(real)} · وبحالاتٍ مُزاحة {fake}", flush=True)
            seen = {}
            for q in real:
                seen[q[1]] = seen.get(q[1], 0) + 1
            print("   " + " · ".join(f"{k} {v}" for k, v in sorted(seen.items(), key=lambda x: -x[1])[:12]))
            for q in real[:8]:
                print(f"   {q[1]} · عرض {q[2][0]} من {q[2][1]:+} إلى {q[2][2]:+}: قديم {100 * q[3]:+.0f}٪ (‏t {q[7]:.1f}، {q[5]}) · حديث {100 * q[4]:+.0f}٪ (‏t {q[8]:.1f}، {q[6]}) · نجح {100 * q[10]:.0f}٪ · الكلفة {q[9]:.0f}$")


if __name__ == "__main__":
    main()

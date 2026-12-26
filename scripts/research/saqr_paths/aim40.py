"""‏H238 (ج) — هدفُ الوكيل نفسُه (‎+40٪ بنجاح 80٪) بعقدين بدل العقد الواحد: أبعدُ حدٍّ ما زال يدفع ‎+40٪ فأكثر بعد العمولة، ويُمسك إلى انتهائه.

الجانبان بشروط الوكيل طبقةً طبقة على SPY أو QQQ نفسِه، ثمّ ليلةُ إشارتنا وحدَها ومع كلّ شرطٍ من شروطه. الأسعارُ عرضٌ وطلبٌ مسجَّلان منذ 2010
(‏Philipp D. Dubach, Historic Options Dataset، رخصة MIT، عبر github.com/anahatsingh-ui/options-dataset-hist وgithub.com/Darthh/Nasdaq-QQQ-Options-Data).
    python3 aim40.py <مجلّد المصفوفات> [الربحُ الأدنى 0.4]
"""
import contextlib
import datetime as T
import io
import os
import sys

ETF, AIM = sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else .4
sys.argv = ["x", "none"]
import numpy as np  # noqa: E402

import prob_first as P  # noqa: E402

with contextlib.redirect_stdout(io.StringIO()):
    import week_goal as G
D, n = G.D, G.n
DD = np.array([(T.date.fromisoformat(d) - T.date(1970, 1, 1)).days for d in D.d])
Z, WD = np.round(np.arange(-2, 2.01, .25), 2), (1, 2, 3, 5, 10)
ERA = [(2010, 2016.0), (2016, 2022.83), (2022.83, 2030)]
yr = 1970 + DD / 365.25


def layers(f):
    """شروطُ الوكيل للكول ثمّ للبوت على شموع الصندوق، وكلُّ شرطٍ وحده."""
    f = f.set_index("dd").reindex(DD)
    out = {}
    for s in (1, -1):
        c = s > 0
        out[s] = {"متوسّطا 9 و21": f.e * s > 0, "‏RSI": f.rsi.between(50, 68) if c else f.rsi.between(32, 50), "‏MACD": f.mh * s > 0, "‏VWAP": f.vw * s > 0, "الحجم": f.vr > 1,
                  "اختراقٌ أو إعادتُه": (f.bu | f.ru) if c else (f.bd | f.rd), "لم تُستنفد": f.ext * s < 2, "فوق 200 أو تحته": f.m200 * s > 0, "خوفٌ دون 25": f.dd.notna() if "dd" in f else f.e.notna()}
        out[s]["خوفٌ دون 25"] = np.asarray(D.vix) < 25
        out[s] = {k: np.nan_to_num(np.asarray(v, float)) > 0 for k, v in out[s].items()}
    return out


def pick(X, up):
    """عائدُ أبعد حدٍّ يدفع AIM فأكثر — من كلّ عرضٍ — ونجاحُه بلوغُ ربحه كلِّه."""
    o = 0 if up else len(Z) * len(WD)
    r = np.full(n, np.nan)
    order = range(len(Z)) if up else range(len(Z) - 1, -1, -1)                             # الأبعدُ أوّلاً
    for z in order:
        for j in (2, 1, 3, 0, 4):
            full = MAXP[:, o + z * len(WD) + j]
            x = X[:, o + z * len(WD) + j]
            t = np.isnan(r) & np.isfinite(x) & (full >= 1 + AIM)
            r[t] = x[t]
    return r - 1


def cell(r, m):
    o = []
    for a, b in ERA:
        v = r[m & np.isfinite(r) & (yr >= a) & (yr < b)]
        o.append(f"{len(v)}" if len(v) < 15 else f"{len(v)} نجح{100 * (v > 0).mean():.0f}٪ {100 * v.mean():+.0f}٪ t{v.mean() / v.std() * len(v) ** .5:+.1f}")
    return " | ".join(o)


for s in ("SPY", "QQQ"):
    L = layers(P.feats(P.bars(os.path.join(P.HERE, "data", f"{s}.json"))))
    for H in (1, 2, 3, 5, 10):
        z = np.load(f"{ETF}/{s}{'' if H == 1 else H}.npz")
        X, C = z["X"], z["C"]
        w = np.tile(np.repeat(np.array(WD, float)[None], len(Z), 0).ravel(), 2) * 100
        with np.errstate(all="ignore"):
            MAXP = np.where(C[:, :len(w)] > 0, w / C[:, :len(w)], np.nan)
        for up in (True, False):
            r, l, keep = pick(X, up), L[1 if up else -1], np.ones(n, bool)
            print(f"══ {s} · {'صعود' if up else 'هبوط'} · يُحسم بعد {H} · الأعمدة 2010–15 | 2016–10/22 | منذ 11/22")
            print("  كلُّ يوم:", cell(r, keep))
            for k, m in l.items():
                keep = keep & m
                print(f"  +{k}:", cell(r, keep))
            if up:
                sg = np.asarray(G.sig, bool)
                print("  ليلةُ إشارتنا:", cell(r, sg))
                for k, m in l.items():
                    print(f"  ليلةُ إشارتنا و{k}:", cell(r, sg & m))

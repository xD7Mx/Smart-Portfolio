"""‏H276 — مسحٌ شاملٌ للشركات: هل يعرف نموذجٌ يقرأ كلَّ ما نملك جهةَ السهم غداً أو بعد أسبوع؟ (المالك 2026-12-29: «توقع الاتجاه الصحيح للسهم او العقد بعد عمل مسح شامل للسوق الامريكي»)

    LAB=<مجلّد العمل> PYTHONPATH=<sklearn>:. python scan_direction.py table | learn <جلسات> | true <جلسات>

‏table: لوحةُ كلّ شركةٍ كلَّ يوم — السعرُ من تكافؤ عقودها والتقلّبُ والأحجامُ الرسميّة (‏flow_tab) والمؤسّساتُ ومواعيدُ الأرباح.
‏learn: يتعلّم ممّا مضى وحدَه ويتوقّع ما بعده فصلاً فصلاً.   ‏true: يحكم على أقوى توقّعات كلّ يومٍ بإغلاقاتٍ حقيقيّة.
**ولا يُحكم على غدٍ بسعرٍ مستنتَج من العقود:** خطؤه (وسيطُه 0.26٪) يرتدّ في الغد فيبدو اتّجاهاً — به ظهر أقوى التوقّعات 60٪، وبالإغلاق الحقيقيّ 48٪.
المصادر: The Options Clearing Corporation (‏marketdata.theocc.com) · ‏post-no-preference/options وearnings على DoltHub (‏CC BY-SA 4.0، https://www.dolthub.com/repositories/post-no-preference/options) · FINRA · إغلاقاتُ Yahoo Finance في ‏../data."""
import glob
import json
import os
import pickle
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

import flow_tab as FT

warnings.filterwarnings("ignore")
LAB, DATA = os.environ.get("LAB", "/tmp/saqr_lab"), Path(__file__).resolve().parents[1] / "data"
FT.SP = LAB
LIQ, EPOCH = 2000, pd.Timestamp("1970-01-01")
QUARTERS = [(20270, 20362), (20362, 20454), (20454, 20543), (20543, 20635), (20635, 20727), (20727, 20820)]


def table():
    U, V, w = FT.load()
    F = FT.feats(U, V, w)
    f = pd.read_csv(f"{LAB}/finra/f.csv.gz", header=None, names=["d", "s", "sh", "v"])
    f = f[f.d >= 20241101]
    f["dd"] = (pd.to_datetime(f.d.astype(str)) - EPOCH).dt.days
    wide = lambda x: f.assign(x=x).pivot_table(index="dd", columns="s", values="x").reindex(index=U.index, columns=U.columns)      # noqa: E731
    z = lambda a, n: (a - a.shift().rolling(n, min_periods=int(n * .6)).mean()) / a.shift().rolling(n, min_periods=int(n * .6)).std()   # noqa: E731
    dark = wide(f.sh / f.v)
    F.update(dark=z(dark, 60), dark5=z(dark.rolling(5, min_periods=3).mean(), 60), dvol=z(np.log(wide(f.v + 1)), 20))
    dd, nx = U.index.to_numpy(), pd.DataFrame(np.nan, index=U.index, columns=U.columns)
    la = nx.copy()
    for k, v in json.load(open(f"{LAB}/events.json")).items():
        if k in U.columns:
            e = np.sort([(pd.Timestamp(x) - EPOCH).days for x in v])
            i = np.searchsorted(e, dd, side="right")
            nx[k] = np.where(i < len(e), e[np.minimum(i, len(e) - 1)] - dd, np.nan)
            la[k] = np.where(i > 0, dd - e[np.maximum(i - 1, 0)], np.nan)
    F.update(next=nx.where(nx <= 60), last=la.where(la <= 95))
    pickle.dump((U, V, F), open(f"{LAB}/tab.pkl", "wb"))
    print(f"{len(U)} يوماً · {U.shape[1]} شركة · {len(F)} قراءة")


def learn(H):
    from sklearn.ensemble import HistGradientBoostingClassifier as Tree
    U, V, F = pickle.load(open(f"{LAB}/tab.pkl", "rb"))
    big = F["tot"].rolling(20, min_periods=10).median().shift() > np.log(LIQ)
    f = U.shift(-H) / U - 1
    f = f.where(f.abs() < .6)
    F.update(z1=F["r1"] / (V.shift() / 252 ** .5), gap5=F["r5"] / (V.shift() * np.sqrt(5 / 252)), px=np.log(U))
    F.update({"k_" + k: F[k].where(big).rank(axis=1, pct=True) for k in ("r1", "r5", "r20", "cp", "iv", "rv", "dark")})
    X = pd.concat({k: v.where(big).stack() for k, v in F.items()}, axis=1)
    X.index.names = ["dd", "s"]
    X = X.join(pd.DataFrame({"m1": F["r1"].where(big).mean(axis=1), "m5": F["r5"].where(big).mean(axis=1), "m20": F["r20"].where(big).mean(axis=1), "br": (F["a50"] > 0).where(big).mean(axis=1),
                             "miv": F["iv"].where(big).median(axis=1), "mcp": F["cp"].where(big).mean(axis=1)}), on="dd")
    col = list(X.columns)
    y = pd.DataFrame({"f": f.stack()})
    y.index.names = ["dd", "s"]
    X = X.join(y, how="inner").dropna(subset=["f", "cp"])
    X["rel"] = X.f - X.index.get_level_values(0).map(f.where(big).mean(axis=1))
    D, out = X.index.get_level_values(0).to_numpy(), []
    print(f"المدّة {H} · {len(X):,} صفّاً · {X.index.get_level_values(1).nunique()} شركة · أساسُ الصعود {100 * (X.f > 0).mean():.1f}٪", flush=True)
    for a, b in QUARTERS:
        te, tr = X[(D >= a) & (D < b)].copy(), X[D < a - H * 2 - 1]                 # فراغٌ بين التعلّم والامتحان بطول المدّة
        if len(te) < 500:
            continue
        for nm, t in (("up", tr.f > 0), ("rel", tr.rel > 0)):
            te["p_" + nm] = sum(Tree(max_iter=160, learning_rate=.05, max_leaf_nodes=15, min_samples_leaf=250, l2_regularization=5, random_state=s, max_features=.4).fit(tr[col], t).predict_proba(te[col])[:, 1] / 2 for s in (0, 1))
        out.append(te)
    R = pd.concat(out).reset_index()
    R[["dd", "s", "f", "rel", "p_up", "p_rel"]].to_pickle(f"{LAB}/pred{H}.pkl")
    print(f"خارج التعلّم {R.dd.nunique()} يوماً · أصاب {100 * ((R.p_up > .5) == (R.f > 0)).mean():.1f}٪ · أمام السوق {100 * ((R.p_rel > .5) == (R.rel > 0)).mean():.1f}٪ · ارتباط {R.p_rel.corr(R.rel):+.3f}")


def closes(index):
    C = {}
    for f in glob.glob(str(DATA / "*.json")):
        try:
            r = json.load(open(f))["chart"]["result"][0]
            C[Path(f).stem] = pd.Series(np.array(r["indicators"]["quote"][0]["close"], float), index=np.array(r["timestamp"]) // 86400).groupby(level=0).last()
        except (KeyError, TypeError, ValueError):
            continue
    return pd.DataFrame(C).reindex(index)


def true(H):
    U, R = pickle.load(open(f"{LAB}/tab.pkl", "rb"))[0], pd.read_pickle(f"{LAB}/pred{H}.pkl")
    C = closes(U.index)
    C = C[[s for s in C if s in U]]
    f = (C.shift(-H) / C - 1).stack()
    R["real"] = f.reindex(pd.MultiIndex.from_frame(R[["dd", "s"]])).to_numpy()
    Q = R[R.real.notna() & (R.real.abs() < .6)]

    def say(v, d):
        g = v.groupby(d).mean()
        return f"{len(v):5d} · أصاب {100 * (v > 0).mean():.0f}٪ · {100 * v.mean():+.2f}٪ · t {g.mean() / (g.std() / len(g) ** .5):+.1f}"
    print(f"{Q.s.nunique()} شركةً بإغلاقها الحقيقيّ · {Q.dd.nunique()} يوماً")
    for nm, lab in (("p_up", "الجهة"), ("p_rel", "أمام السوق")):
        for N in (1, 3):
            a, b = Q.sort_values(nm, ascending=False).groupby("dd").head(N), Q.sort_values(nm).groupby("dd").head(N)
            print(f"{lab} · أقوى {N} كلَّ يوم: صاعدٌ {say(a.real, a.dd)} ‖ هابطٌ {say(-b.real, b.dd)}")


if __name__ == "__main__":
    {"table": lambda *_: table(), "learn": learn, "true": true}[sys.argv[1]](*map(int, sys.argv[2:3]))

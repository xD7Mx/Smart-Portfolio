"""المراجعةُ المستقلّة لمخاطر الحساب الأساسيّ من 250$ — كُتبت من الصفر على عروض السوق المسجَّلة ولا تستورد شيئاً من أبحاث الخطّة ولا من التطبيق.

    python review_250.py /path/e.db [سنتاتٌ تُزاد على ثمن كلّ عقد] [عمولةُ الأمر 2.29] [بُعدُ الحدّ بالحركة المتوقَّعة 1]

الليلة: ‏S&P 500 يغلق فوق متوسّط 200 يوم وعند أعلى إغلاقٍ في عشرين جلسة، والجلسةُ القادمة دون أربعة أيّام. والعقد: عقدُ الغد على حركةٍ كاملةٍ تحت السعر
(والحركةُ من ثمن الكول والبوت معاً عند السعر)، وثمنُه من بوتات SPY المسجَّلة وفوقه سنتٌ ونصف، وعمولةُ 2.29$ للأمر الواحد. ومالُ الليلة لا يعود إلا بعد إغلاق الغد.
الأسعار: ‏Philipp D. Dubach، Historic Options Dataset (‏MIT).
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import numpy as np

HERE, MORE, FEE = Path(__file__).parent, float(sys.argv[2]) / 100 if len(sys.argv) > 2 else 0.0, float(sys.argv[3]) if len(sys.argv) > 3 else 2.29
FAR = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0


def daily(name: str) -> dict[int, float]:
    r = json.load(open(HERE / "data/daily" / f"{name}.json"))["chart"]["result"][0]
    return {(datetime.fromtimestamp(t, timezone.utc).date() - datetime(1970, 1, 1).date()).days: c for t, c in zip(r["timestamp"], r["indicators"]["quote"][0]["close"]) if c}


spx, vix = daily("GSPC"), daily("VIX")
day = np.array(sorted(spx)); px = np.array([spx[d] for d in day]); fear = np.array([vix.get(d, np.nan) for d in day])
avg = np.convolve(px, np.ones(200) / 200)[: len(px)]; avg[:199] = np.inf
top = np.array([px[max(0, i - 19): i + 1].max() for i in range(len(px))])
night = np.zeros(len(px), bool); night[:-1] = (px > avg)[:-1] & (px >= top)[:-1] & (np.diff(day) < 4)

db = duckdb.connect(sys.argv[1], read_only=True)
want = [(int(day[i]), int(day[i + 1])) for i in np.flatnonzero(night) if day[i] >= 13880]
db.execute("create temp table w(dd int, ee int)"); db.executemany("insert into w values (?,?)", want)
rows = db.execute("select e.dd,e.k,e.c,e.b,e.a from e join w on e.dd=w.dd and e.ee=w.ee where e.s='SPY' and e.a>0 and e.a>=e.b order by 1,2").fetchnumpy()
spot = dict(db.execute("select dd,c from p where s='SPY'").fetchall())
at = {int(d): i for i, d in enumerate(day)}
ask, win = np.full(len(px), np.nan), np.zeros(len(px), bool)
for d in np.unique(rows["dd"]):
    m, i, S = rows["dd"] == d, at[int(d)], spot.get(int(d))
    call, k, mid = rows["c"][m], rows["k"][m].astype(float), (rows["b"][m] + rows["a"][m]).astype(float) / 2
    kc, mc, kp, mp = k[call], mid[call], k[~call], mid[~call]
    if S is None or len(kc) < 8 or len(kp) < 8:
        continue
    move = (np.interp(S, kc, mc) + np.interp(S, kp, mp)) / (0.8 * S)
    x = px[i] / 10; K = np.floor(x * np.exp(-FAR * move)); q = K * S / x
    if not kp[0] + 1 <= q <= kp[-1] - 1:
        continue
    fair = 1 - (np.interp(q + 1, kp, mp) - np.interp(q - 1, kp, mp)) / 2
    ask[i], win[i] = np.ceil(100 * (fair + .015 + MORE) - 1e-9) / 100, px[i + 1] / 10 >= K
ok = np.isfinite(ask) & (ask <= .96) & (ask >= .6)
half = ~(np.diff(fear, prepend=np.nan) <= 0)


def share(w):                                    # كما في الخطّة: 85٪ دون 350$ ثمّ مبلغٌ ينمو أبطأ من الرصيد
    return np.minimum(.85, np.interp(w, (500, 1000, 2500, 5000, 10000), (300, 400, 750, 1000, 1000)) / np.maximum(w, 1))


def walk(seq: np.ndarray, size: str, start: float = 250.0):
    """‏seq: (مسارات × جلسات) فهارسُ جلسات. يعيد الرصيدَ بعد كلّ جلسة."""
    n, T = seq.shape; cash = np.full(n, start); due = np.zeros(n); held = np.zeros(n); out = np.empty((n, T))
    for t in range(T):
        i = seq[:, t]; worth = cash + held; c = 100 * np.where(ok[i], ask[i], np.inf)
        most = np.floor((cash - FEE) / c)
        if size.isdigit() or size == "step":     # ‏step: عقدٌ واحدٌ حتى 350$ ثمّ عقدان حتى 600$ ثمّ ثلاثة — وينزل متى نزل الرصيد
            q = np.minimum(int(size) if size != "step" else np.where(worth < 350, 1, np.where(worth < 600, 2, 3)), most)
        else:
            part = share(worth) * np.where(half[i], .5, 1.0)
            q = np.minimum(np.floor((part * worth - FEE) / c), most); q = np.where((q < 1) & (most >= 1), 1, q)
        q = np.clip(np.where(np.isfinite(c), q, 0), 0, 6); cost = np.where(q > 0, q * np.where(np.isfinite(c), c, 0) + FEE, 0)
        cash = cash + due - cost; due = np.where(q > 0, 100 * q * win[i], 0); held = np.where(q > 0, cost - FEE, 0)      # ما اشتُري أمس يُدفع بعد إغلاق اليوم
        out[:, t] = cash + due
    return out


def tell(name, B, start=250.0):
    top_ = np.maximum.accumulate(np.concatenate([np.full((len(B), 1), start), B], 1), 1)[:, 1:]
    dd = 100 * (1 - B / top_).max(1); e = B[:, -1]; T = B.shape[1]
    wk = 100 * ((np.median(e) / start) ** (5 / T) - 1)
    print(f"  {name:<26} الوسيط {np.median(e):4.0f}$ · أسوأُ عُشر {np.percentile(e, 10):4.0f}$ · خاسرة {100 * (e < start).mean():3.0f}٪ · نزل دون 125$ {100 * (B.min(1) < 125).mean():3.0f}٪ · أكبرُ تراجع {np.median(dd):.0f}٪ (أسوأُ عُشر {np.percentile(dd, 90):.0f}٪) · الأسبوع {wk:+.1f}٪")


g = np.random.default_rng(7)
for lab, lo, hi in (("2016 – 10/2022", 16800, 19297), ("11/2022 – 12/2025", 19297, 20454)):
    z = np.flatnonzero((day >= lo) & (day < hi)); I = z[ok[z]]; p = 100 * win[I] - 100 * ask[I] - FEE
    print(f"\n{lab}: {len(I)} ليلة من {night[z].sum()} · نجح {100 * win[I].mean():.0f}٪ · ثمنُ العقد الوسيط {100 * np.median(ask[I]):.0f}$ · ربحُ الأمر بعقدٍ واحد {p.mean():+.2f}$ (t {p.mean() / p.std() * len(p) ** .5:+.1f}) · في الأسبوع {len(I) / len(z) * 5:.2f} ليلة")
    for nm, m in (("نزل مؤشّرُ الخوف عن أمس", ~half[I]), ("وصعد", half[I])):          # ‏H257 بكودٍ مستقلّ
        print(f" {nm}: {m.sum()} ليلة · نجح {100 * win[I][m].mean():.0f}٪ · ربحُ الأمر {p[m].mean():+.2f}$ (t {p[m].mean() / p[m].std() * m.sum() ** .5:+.1f})")
    for nm, T in (("ثلاثة أشهر", 63), ("سنة", 252)):
        st = g.integers(z[0], z[-1] - 20, (3000, T // 21)); seq = (st[:, :, None] + np.arange(21)).reshape(3000, -1)
        print(f" {nm} — 3,000 ترتيبٍ لأشهرها:")
        for s, nm2 in (("1", "عقدٌ واحد"), ("step", "واحدٌ ثمّ يزيد مع الرصيد"), ("2", "عقدان"), ("plan", "حجمُ الخطّة")):
            tell(nm2, walk(seq, s))

"""‏H221 · ‏H222 — هدفٌ أسبوعيٌّ ‎+10٪ يقود الشراء، وليلةُ الخوف الأدنى أجرأ (المالك 2026-12-25: «أريد أفكاراً أكثر جرأةً ومخاطرة لكن بنسبة نجاحٍ عالية، ولنجعل النموّ الأسبوعيّ 10٪»).

    PYTHONPATH=<duckdb> python aim10.py <مجلّد المصفوفات>

ليلةَ الإشارة يُشترى أبعدُ حدٍّ (الأنجح) يكفي ربحُه الكاملُ لِما بقي من هدف الأسبوع؛ ومتى بُلغ وقف الشراءُ حتى الأسبوع التالي أو أُكمل بالقاعدة المعتمدة. الحجمُ بالسعر المحسوب كالخادم،
ومالُ الليلة محجوزٌ إلى ما بعد إغلاق الغد. عهدان بعرض SPY الحقيقيّ (‏Philipp D. Dubach، Historic Options Dataset، رخصة MIT)، وثلاثةٌ منذ 1990 بالكلفة المحسوبة وسنتين لكلّ نقطة."""
import math

import numpy as np

import big_rule as B

L, R, SS, RG = B.L, B.R, B.SS, B.RG
G, D, n = R.G, R.D, R.n
ZS = (-1.25, -1.0, -.75, -.5, -.25)
YR = np.array([int(x[:4]) for x in D.d])
FAR = np.r_[np.diff(R.DD) >= 5, False]
LOW = np.array([i >= 20 and D.vix[i] < D.vix[i - 20:i].min() for i in range(n)])      # ‏H222: مؤشّرُ الخوف أدنى إغلاقٍ له في عشرين جلسة
WK = np.array([(d - 4) // 7 for d in R.DD])                                            # ‏1970-01-01 خميس: الأسبوعُ من الاثنين
EST = {z: {w: np.full(n, np.nan) for w in B.W} for z in ZS}
for i in np.where(G.sig & ~FAR)[0]:
    vol = G.u[i] * 100 * math.sqrt(252)
    if 4 < vol < 100:
        for z in ZS:
            k = math.floor(B.F * math.exp(z * RG.VOL_K * vol / 100 / math.sqrt(252)) + 1e-9)
            for w in B.W:
                EST[z][w][i] = B.RP.ask(B.F, k, vol, "C", w)


def model(z):
    k, c, v = np.floor(G.F * np.exp(z * .9 * G.u) + 1e-9), {}, {}
    for w in B.W:
        i = np.where(np.isfinite(k) & (k >= 701 + w) & (k <= 740))[0]
        kk = k[i].astype(int)
        c[w], v[w] = np.full(n, np.nan), np.full(n, np.nan)
        c[w][i] = 100 * w - 100 * (G.P[i, kk - 700] - G.P[i, kk - 700 - w]) + 2 * w
        v[w][i] = 100 * w - 100 * np.clip(kk - G.E[i], 0, w)
    return c, v


REAL, MODEL = {z: L.legs(z) for z in ZS}, {z: model(z) for z in ZS}


def pick(T, i, worth, free, f, need, floor):
    """أبعدُ حدٍّ يكفي ربحُه ما بقي، وإلا فأكبرُ ربحٍ تتّسع له الحصّة — وهو ‏broker_goal.pick بحصّة ‏broker_big نفسُه."""
    got, small = [], None
    for z in ZS:
        if z > floor:
            break
        for w in B.W:
            e = EST[z][w][i]
            if not np.isfinite(e + T[z][0][w][i] + T[z][1][w][i]):
                continue
            cap, one = min(w - .01, round(e + SS.REACH * w, 2)), 100 * (e + .02 * w) + SS.FEE
            win = 100 * w - one
            if win <= 0:
                continue
            if z == floor and w == 1 and free >= 100 * cap + SS.FEE:
                small = z, w, 1, cap
            most = min(int(f * worth / one + 1e-9), int(free / (100 * cap + SS.FEE) + 1e-9), 6)
            if most < 1:
                continue
            q = min(most, math.ceil(need / win - 1e-9))
            ok = q * win >= need - 1e-9
            got.append(((ok, -z if ok else q * win, -q * one), (z, w, q, cap)))
    return max(got, key=lambda a: a[0])[1] if got else small


def fixed(T, i, worth, free, f, z):
    for w in B.W:
        e = EST[z][w][i]
        if not np.isfinite(e + T[z][0][w][i] + T[z][1][w][i]):
            continue
        cap = min(w - .01, round(e + SS.REACH * w, 2))
        q = min(int(f * worth / (100 * (e + .02 * w) + SS.FEE) + 1e-9), int(free / (100 * cap + SS.FEE) + 1e-9), 6)
        if not q and w == 1 and free >= 100 * cap + SS.FEE:
            q = 1
        if q:
            return z, w, q, cap
    return None


def order(rule, T, i, worth, base, free):
    if rule.get("low") and LOW[i]:
        return order(rule["low"], T, i, worth, base, free)
    if not rule.get("aim"):
        return fixed(T, i, worth, free, rule["f"], rule["z"])
    if worth < base * (1 + rule["aim"]) - .01:
        need = base * (1 + rule["aim"]) - worth
        return pick(T, i, worth, free, rule["f"], need if rule.get("chase") else min(need, rule["aim"] * worth), rule["z"])
    return fixed(T, i, worth, free, .85, -.75) if rule.get("on") else None


def life(rule, T, N, ix, wk, b0=None):
    """رصيدٌ واحد على جلساتٍ ‏ix وأسابيعها ‏wk: (مسارُه، نتائجُ أوامره)."""
    cash, back, open_, now = b0 or B.B0, 0., 0., None
    p, got = [cash], []
    for i, g in zip(ix, wk):
        free, cash = cash, cash + back
        if g != now:
            now, base = g, free + open_                           # كما في الدفتر: المفتوحُ ليلةَ تبدّل الأسبوع بكلفته
        back, open_, worth = 0., 0., cash
        o = order(rule, T, i, worth, base, free) if N[i] else None
        if o:
            z, w, q, cap = o
            ck, vk = T[z][0][w][i], T[z][1][w][i]
            if ck <= 100 * cap + 1e-6:
                cash -= q * (ck + SS.FEE)
                back, open_ = q * vk, q * (ck + SS.FEE)
                got.append(q * (vk - ck - SS.FEE))
        p.append(cash + back)
    return p, got


OLD = {"f": .85, "z": -.75}
RULES = [("المعتمدة ‎−0.75 و85٪", OLD),
         ("هدف 10٪ حتى ‎−0.5 بـ85٪ ثمّ المعتمدة", {"aim": .1, "f": .85, "z": -.5, "on": 1}),
         ("هدف 10٪ حتى ‎−0.5 بـ97٪ ثمّ المعتمدة", {"aim": .1, "f": .97, "z": -.5, "on": 1}),
         ("هدف 10٪ حتى ‎−0.5 بـ85٪ ثمّ توقّف", {"aim": .1, "f": .85, "z": -.5}),
         ("هدف 10٪ حتى ‎−0.75 بـ97٪ ثمّ توقّف", {"aim": .1, "f": .97, "z": -.75}),
         ("المعتمدة، وليلةُ الخوف الأدنى ‎−0.5 بـ97٪", {**OLD, "low": {"f": .97, "z": -.5}}),
         ("المعتمدة، وليلةُ الخوف الأدنى ‎−0.25 بـ97٪", {**OLD, "low": {"f": .97, "z": -.25}}),
         ("هدف 10٪ بـ85٪ ثمّ المعتمدة، وليلةُ الخوف الأدنى ‎−0.5 بـ97٪", {"aim": .1, "f": .85, "z": -.5, "on": 1, "low": {"f": .97, "z": -.5}}),
         ("ليالي الخوف الأدنى وحدَها ‎−0.5 بـ97٪", {"f": 0, "z": 0, "none": 1, "low": {"f": .97, "z": -.5}})]


def main(paths=200, seed=11, eras=slice(None)):
    last = np.where(np.isfinite(L.sg))[0][-1] - 7
    real, night = L.night, G.sig & ~FAR
    for lab, m, T, N in (("حقيقيّ 2016 ⇐ 10/2022", (R.DD >= 16800) & (R.DD < R.CUT), REAL, real), ("حقيقيّ 11/2022 ⇐ 12/2025", (R.DD >= R.CUT) & (np.arange(n) < last), REAL, real),
                         ("محسوب 1990–1999", YR < 2000, MODEL, night), ("محسوب 2000–2009", (YR >= 2000) & (YR < 2010), MODEL, night), ("محسوب 2010–2015", (YR >= 2010) & (YR < 2016), MODEL, night))[eras]:
        S = np.where(m & (np.arange(n) > 21))[0]
        S1 = S[WK[S] != WK[S - 1]]                                                    # كلُّ أسبوعٍ مرّةً واحدة
        JS = {bl: np.random.default_rng(seed + bl).choice(S[:-bl], size=(paths, 63 // bl)) for bl in (9, 21, 63)}
        print(f"══ {lab}: {len(S1)} أسبوعاً · ليالي الإشارة {N[S].sum()} منها بخوفٍ أدنى {(N & LOW)[S].sum()}")
        for nm, r in RULES:
            r2 = dict(r)
            NN = N & LOW if r2.pop("none", 0) else N
            e, t = [], []
            for s in S1:
                ix = [i for i in range(s, min(s + 5, n - 1)) if WK[i] == WK[s]]
                p, g = life(r2, T, NN, ix, WK[ix])
                if g:
                    e.append(p[-1])
                    t += g
            e, t = np.array(e), np.array(t)
            P, gr = [], []
            for bl, J in JS.items():
                P.append(np.array([life(r2, T, NN, np.concatenate([np.arange(a, a + bl) for a in j]), np.concatenate([WK[a:a + bl] + 10000 * q for q, a in enumerate(j)]))[0] for j in J]))
                gr.append(100 * ((np.median(P[-1][:, -1]) / B.B0) ** (5 / 63) - 1))
            P = np.concatenate(P)
            print(f"  {nm}: أسابيعُ شراء {len(e)} · ‎+10٪ في {100 * (e >= 275).mean():.0f}٪ · خسر {100 * (e < 250).mean():.0f}٪ · الوسيط {np.median(e):.0f}$ والمتوسّط {e.mean():.0f}$ · نجح الأمر {100 * (t > 0).mean():.0f}٪ · "
                  f"النموّ {100 * ((np.median(P[:, -1]) / B.B0) ** (5 / 63) - 1):+.1f}٪ في الأسبوع (بمقاطع 9 و21 و63 جلسة: {' · '.join(f'{x:+.1f}' for x in gr)}) · شهر {np.median(P[:, 21]):.0f}$ · دون نصفه {100 * (P.min(1) < 125).mean():.0f}٪", flush=True)


if __name__ == "__main__":
    main()

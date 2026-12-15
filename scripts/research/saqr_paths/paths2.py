"""منظومةُ المسارات الموسَّعة (‏D1029) — ملايينُ المسارات المرشّحة على 2005–2026.

المسار = قاعدةُ دخول (إشارةٌ × مرشِّحُ سوق) × عائلةُ رموز (أربعُ عائلاتٍ + كلُّ رمزٍ وحده) × بُعدُ التنفيذ × الأجل × قاعدةُ الخروج.
كلُّ عقدٍ يُحسب مرّةً لكلّ رمزٍ ويومٍ وبنية، ثمّ تتقاسمه المساراتُ التي تدخل ذلك اليوم — فالقياسُ يتّسع للملايين.
التسعيرُ بلاك-شولز (تقلّبُ مؤشّر الخوف للصناديق، والمحقَّقُ ×1.15 للأسهم) وكلفةُ 3٪ لكلّ جهة — تقديرٌ لا أسعارٌ حقيقية، معلَن.
القبول: النصفُ الأوّل (2005–2016) والثاني (2017–2026) كلٌّ موجبٌ بذاته. والحظُّ يُقاس بتشغيلٍ وهميّ (دخولٌ عشوائيٌّ بالتواتر نفسه).
    python3 paths2.py [--placebo]
"""
import sys, os, json, math, random, datetime, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from load import bars
from paths import bs, ema, rsi, roll_max, roll_min

H = os.path.dirname(os.path.abspath(__file__))
COST = 0.03
Y0, NY = 2005, 22
SPLIT_Y = 2017
IDX = ["SPY", "QQQ", "IWM", "DIA"]
SECT = ["XLK", "XLF", "XLE", "XLV", "XLY", "XLI", "XLP", "XLU", "GLD", "TLT"]
SKIP = {"VIX", "VXN", "RVX"}
GAP = 10
MONEY = [0.90, 0.95, 1.00, 1.03, 1.06]
DTES = [14, 21, 30, 45, 60, 90]
EXITS = ["hold", "half", "third", "tp30", "tp50", "tp100", "tp200", "tp50sl50", "tp100sl40", "trail"]
NS, NE = len(MONEY) * len(DTES), len(EXITS)
FILTERS = ["any", "mkt_up", "mkt_down", "mkt_mixed", "vix_lo", "vix_mid", "vix_hi", "spy_a200", "spy_b200"]


def prev(a, k=1):
    return np.concatenate([np.repeat(a[:1], k), a[:-k]])


def sma(x, n):
    c = np.cumsum(np.insert(x, 0, 0.0)); out = np.full_like(x, np.nan)
    out[n - 1:] = (c[n:] - c[:-n]) / n
    return out


def rstd(x, n):
    m, m2 = sma(x, n), sma(x * x, n)
    return np.sqrt(np.maximum(m2 - m * m, 0))


def market():
    vix = {b["date"]: b["close"] for b in bars("VIX")}
    spy = bars("SPY")
    sc = np.array([b["close"] for b in spy]); e20, e50, e200 = ema(sc, 20), ema(sc, 50), ema(sc, 200)
    reg = {b["date"]: ("up" if sc[i] > e20[i] > e50[i] else "down" if sc[i] < e20[i] < e50[i] else "mixed") for i, b in enumerate(spy)}
    a200 = {b["date"]: bool(sc[i] > e200[i]) for i, b in enumerate(spy)}
    vd = sorted(vix); va = np.array([vix[d] for d in vd]); vm = sma(va, 20)
    vsp = {vd[i]: bool(va[i] > 1.25 * vm[i]) for i in range(len(vd)) if np.isfinite(vm[i])}
    return vix, reg, a200, vsp


_SPY = {}


def mk_lr(dates):
    """عوائدُ السوق (‏SPY) اللوغاريتمية على تواريخ الرمز."""
    if not _SPY:
        sb = bars("SPY"); c = np.array([x["close"] for x in sb])
        lr = np.diff(np.log(c), prepend=np.log(c[0]))
        _SPY.update({x["date"]: lr[i] for i, x in enumerate(sb)})
    return np.array([_SPY.get(x, 0.0) for x in dates])


def load_sym(sym, mk):
    vix, reg, a200, vsp = mk
    b = bars(sym)
    d = [x["date"] for x in b]
    o, h, l, c, v = (np.array([x[k] for x in b], float) for k in ("open", "high", "low", "close", "volume"))
    lr = np.diff(np.log(c), prepend=np.log(c[0]))
    rv = rstd(lr, 20) * math.sqrt(252) * math.sqrt(20 / 19)
    vx = np.array([vix.get(x, np.nan) for x in d]) / 100
    if sym in IDX + SECT and sym not in ("GLD", "TLT"):
        iv = np.where(np.isfinite(vx), vx * (1.25 if sym in ("QQQ", "IWM") else 1.0), rv * 1.15)
    elif os.environ.get("IVMODE", "fwd") == "fwd":
        # ‏D1029: التقلّبُ المحقَّقُ لعشرين يوماً يتأخّر عن الهبوط فيُرخِص العقدَ عند الدخول ثمّ يرفعه بعده (ربحٌ وهميّ) — فالتقلّبُ الضمنيُّ
        # للسهم = مؤشّرُ الخوف (يتحرّك لحظةَ الهبوط) × نسبةُ تقلّب السهم إلى السوق على سنة (‏0.8–4)، والمحقَّقُ القصيرُ حدٌّ أدنى
        rv252 = rstd(lr, 252) * math.sqrt(252)
        mlr = mk_lr(d)
        mrv = rstd(mlr, 252) * math.sqrt(252)
        ratio = np.clip(rv252 / np.maximum(mrv, 1e-6), 0.8, 4.0)
        iv = np.where(np.isfinite(vx) & np.isfinite(ratio), np.maximum(vx * ratio, rv), rv * 1.15)
    else:
        iv = rv * 1.15
    return dict(sym=sym, d=d, o=o, h=h, l=l, c=c, v=v, iv=iv, vix=vx * 100,
                ord=np.array([datetime.date.fromisoformat(x).toordinal() for x in d]), yr=np.array([int(x[:4]) - Y0 for x in d]),
                mreg=np.array([reg.get(x, "") for x in d]), a200=np.array([a200.get(x, False) for x in d]), vsp=np.array([vsp.get(x, False) for x in d]),
                grp="idx" if sym in IDX else "sect" if sym in SECT else "stk")


def signals(s):
    o, h, l, c, v = s["o"], s["h"], s["l"], s["c"], s["v"]
    e20, e50, e200 = ema(c, 20), ema(c, 50), ema(c, 200)
    r2, r14 = rsi(c, 2), rsi(c, 14)
    m20, sd20 = sma(c, 20), rstd(c, 20)
    macd = ema(c, 12) - ema(c, 26); sigl = ema(macd, 9)
    hi20, lo20, hi55, lo55, hi252 = roll_max(h, 20), roll_min(l, 20), roll_max(h, 55), roll_min(l, 55), roll_max(h, 252)
    rng = h - l; nr7 = np.array([i >= 7 and rng[i] <= rng[i - 6:i + 1].min() for i in range(len(c))])
    va20 = sma(v, 20)
    up, dn = c > prev(c), c < prev(c)
    gold = (e50 > e200) & ~(prev(e50) > prev(e200)); death = (e50 < e200) & ~(prev(e50) < prev(e200))
    inside = (h < prev(h)) & (l > prev(l))
    gap = o / prev(c) - 1
    S = {
        "trend": (c > e20) & (e20 > e50), "pullback20": (c > e50) & (c < e20) & (prev(c) >= prev(e20)), "bounce50": (c > e200) & (l <= e50) & (c > e50),
        "breakout20": c >= hi20, "breakout55": c >= hi55, "high252": c >= hi252, "rsi2_low": (c > e200) & (r2 < 10), "rsi14_low": (c > e200) & (r14 < 35),
        "down3": (c > e200) & dn & prev(dn) & prev(dn, 2), "up3": up & prev(up) & prev(up, 2) & (c > e50), "gap_up": (gap > 0.015) & (c > o),
        "gap_dn_buy": (gap < -0.015) & (c > e200), "bb_low": (c < m20 - 2 * sd20) & (c > e200), "macd_up": (macd > sigl) & (prev(macd) <= prev(sigl)) & (c > e50),
        "golden": gold, "vol_up": (v > 2 * va20) & (c > o) & (c > e50), "nr7_up": nr7 & (c > e50), "inside_up": inside & (c > e50),
        "reclaim50": (c > e50) & (prev(c) <= prev(e50)), "deep_dip": (c < e50 * 0.92) & (c > e200 * 0.97), "vix_spike": s["vsp"] & s["a200"],
        "ema_stack": (e20 > e50) & (e50 > e200) & (c > e20),
        "p_trend": (c < e20) & (e20 < e50), "p_break55": c <= lo55, "p_break20": c <= lo20, "p_rsi2_high": (c < e200) & (r2 > 90),
        "p_rsi14_high": (c < e200) & (r14 > 65), "p_up3_dn": up & prev(up) & prev(up, 2) & (c < e50), "p_lose50": (c < e50) & (prev(c) >= prev(e50)),
        "p_overext": c > e50 * 1.15, "p_death": death, "p_gap_fade": (gap > 0.015) & (c < o) & (c < e50), "p_bb_high": (c > m20 + 2 * sd20) & (c < e200),
        "p_vol_dn": (v > 2 * va20) & (c < o) & (c < e50),
    }
    # ‏D1031 (المالك 2026-12-15 بلقطات المنافس القديمة): «لولو مهمّ يتجاوز 3 مليون يومي على مؤشّر الفوليوم» · «‏MFI عند 60 ممتاز فوق الخطّ
    # الأصفر وعلى الـRSI» · مؤشّرُ الانضغاط (أحمر/أصفر ⇐ أزرق) · ‏Vol Run Rate ‏150٪ — تُقاس إشاراتٍ كغيرها، شراءً وبيعاً
    tp = (h + l + c) / 3; mf = tp * v; upm = tp > prev(tp)
    pos14 = sma(np.where(upm, mf, 0.0), 14) * 14; neg14 = sma(np.where(~upm, mf, 0.0), 14) * 14
    mfi = 100 - 100 / (1 + pos14 / np.maximum(neg14, 1e-9))
    rsig = ema(r14, 9); rsi_up = r14 > rsig
    tr = np.maximum(h - l, np.maximum(abs(h - prev(c)), abs(l - prev(c)))); atr20 = sma(tr, 20)
    sq_on = ((m20 + 2 * sd20) < (m20 + 1.5 * atr20)) & ((m20 - 2 * sd20) > (m20 - 1.5 * atr20))
    mid = (roll_max(h, 20) + roll_min(l, 20)) / 2
    val = ema(np.nan_to_num(c - (mid + m20) / 2), 5)
    fire = ~sq_on & np.array([sq_on[max(0, i - 3):i].any() for i in range(len(c))])
    dvol = c * v > 3e6
    S.update({
        "mfi60": (mfi >= 60) & rsi_up & dvol, "sqz_fire_up": fire & (val > 0) & (val > prev(val)) & dvol,
        "sqz_mom_up": (val > 0) & (prev(val) <= 0) & dvol, "vrr150_up": (v > 1.5 * va20) & (c > prev(c)) & dvol,
        "lulu": (mfi >= 60) & rsi_up & (val > prev(val)) & (v > va20) & dvol,
        "p_mfi40": (mfi <= 40) & ~rsi_up & dvol, "p_sqz_fire_dn": fire & (val < 0) & (val < prev(val)) & dvol,
        "p_lulu": (mfi <= 40) & ~rsi_up & (val < prev(val)) & (v > va20) & dvol,
    })
    # ‏D1031 (المالك: «ملاحظاتٌ متنوّعة لصقر الأمريكيّ والسعوديّ»): خريطةُ المتوسّطات التسعة · مسحُ السيولة ثمّ تحوّلُ الهيكل · نابضُ وايكوف
    e5, e8, e13, e15 = ema(c, 5), ema(c, 8), ema(c, 13), ema(c, 15)
    s100, s200 = sma(c, 100), sma(c, 200)
    stack = (e5 > e8) & (e8 > e13); dstack = (e5 < e8) & (e8 < e13)
    lo5, hi5 = roll_min(l, 5), roll_max(h, 5)
    rlo20, rhi20 = roll_min(l, 20), roll_max(h, 20)
    S.update({
        "ma_5813_up": stack & ~prev(stack) & (c > e50), "ma_8x15_up": (e8 > e15) & (prev(e8) <= prev(e15)),
        "pb_100": (c > s200) & (l <= s100) & (c > s100), "pb_200": (s50 := sma(c, 50)) is not None and (s50 > s200) & (l <= s200) & (c > s200),
        "sweep_shift": (l < lo5) & (c > prev(h)), "wyckoff_spring": (l < rlo20) & (c > rlo20) & (v > 1.5 * va20) & (c > o),
        "p_ma_5813_dn": dstack & ~prev(dstack) & (c < e50), "p_ma_8x15_dn": (e8 < e15) & (prev(e8) >= prev(e15)),
        "p_sweep_shift": (h > hi5) & (c < prev(l)), "p_wyckoff_upthrust": (h > rhi20) & (c < rhi20) & (v > 1.5 * va20) & (c < o),
    })
    only = os.environ.get("ONLY")
    if only:
        keep = set(only.split(","))
        S = {k: v_ for k, v_ in S.items() if k in keep}
    F = {"any": np.ones(len(c), bool), "mkt_up": s["mreg"] == "up", "mkt_down": s["mreg"] == "down", "mkt_mixed": s["mreg"] == "mixed",
         "vix_lo": s["vix"] < 16, "vix_mid": (s["vix"] >= 16) & (s["vix"] <= 25), "vix_hi": s["vix"] > 25, "spy_a200": s["a200"], "spy_b200": ~s["a200"] & (s["mreg"] != "")}
    ok = (np.arange(len(c)) >= 252) & np.isfinite(s["iv"])
    return {(sn, fn): (sm & fm & ok) for sn, sm in S.items() for fn, fm in F.items()}


def structs(s):
    """لكلّ يومٍ وبنية: عوائدُ قواعد الخروج العشر بعد الكلفة (NS × N × NE) وصلاحيتُها (NS × N)."""
    c, iv, od = s["c"], s["iv"], s["ord"]
    N = len(c)
    EX = np.full((2, NS, N, NE), np.nan, np.float32)                      # [شراء/بيع]
    for side in (0, 1):
        call = side == 0
        k = 0
        for m in MONEY:
            for dte in DTES:
                end = np.searchsorted(od, od + dte, "right")
                Hn = int((end - np.arange(N)).max())
                ii = np.arange(N)[:, None] + 1 + np.arange(Hn)[None, :]
                valid = ii < end[:, None]
                ii = np.minimum(ii, N - 1)
                cd = (od[ii] - od[:, None]).astype(float)
                K = c * (m if call else 2 - m)
                p0 = bs(c, K, dte / 365, iv, call)
                ivp = np.where(np.isfinite(iv[ii]), iv[ii], iv[:, None])
                P = bs(c[ii], K[:, None], (dte - cd) / 365, ivp, call)
                r = np.where(valid, P / np.maximum(p0, 1e-9)[:, None], np.nan)
                last = valid.sum(1) - 1
                okrow = (last >= 0) & (np.take_along_axis(cd, np.maximum(last, 0)[:, None], 1)[:, 0] >= dte - 6) & (p0 > c * 0.0005) & np.isfinite(p0)
                t = np.arange(Hn)[None, :]
                cdm = np.where(valid, cd, np.inf)
                def first(cond):
                    cond = cond & valid & (t <= kend[:, None])
                    has = cond.any(1)
                    return np.where(has, cond.argmax(1), kend)
                kend0 = np.where((cdm >= dte - 2).any(1), (cdm >= dte - 2).argmax(1), np.maximum(last, 0))
                kend = kend0
                rr = np.nan_to_num(r, nan=0.0)
                ks = {"hold": kend, "half": first(cdm >= dte / 2), "third": first(cdm >= dte / 3),
                      "tp30": first(rr >= 1.3), "tp50": first(rr >= 1.5), "tp100": first(rr >= 2.0), "tp200": first(rr >= 3.0),
                      "tp50sl50": first((rr >= 1.5) | (rr <= 0.5)), "tp100sl40": first((rr >= 2.0) | (rr <= 0.6))}
                rm = np.fmax.accumulate(np.where(valid, rr, -np.inf), axis=1)
                ks["trail"] = first((rm >= 1.5) & (rr <= 0.75 * rm))
                for e, name in enumerate(EXITS):
                    val = np.take_along_axis(rr, ks[name][:, None], 1)[:, 0]
                    EX[side, k, :, e] = np.where(okrow, val * (1 - COST) / (1 + COST) - 1, np.nan)
                k += 1
    return EX


def gate(mask):
    out, last = [], -10 ** 9
    for i in np.flatnonzero(mask):
        if i - last >= GAP:
            out.append(i); last = i
    return np.array(out, int)


def run(placebo=False, seed=11):
    t0 = time.time()
    mk = market()
    syms = [f[:-5] for f in sorted(os.listdir(f"{H}/data")) if f[:-5] not in SKIP]
    data = []
    for sym in syms:
        try:
            s = load_sym(sym, mk)
            if len(s["c"]) >= 300:
                data.append(s)
        except Exception:
            pass
    UNIV = ["idx", "sect", "stk", "all"] + [s["sym"] for s in data]
    uix = {u: i for i, u in enumerate(UNIV)}
    rules = None
    rnd = np.random.default_rng(seed)
    for si, s in enumerate(data):
        sg = signals(s)
        if rules is None:
            rules = list(sg)
            R = len(rules)
            SUM = np.zeros((R, len(UNIV), NS, NE, NY), np.float32)
            WIN = np.zeros((R, len(UNIV), NS, NE, NY), np.float32)
            CNT = np.zeros((R, len(UNIV), NS, NY), np.float32)
        EX = structs(s)
        pool = np.flatnonzero((np.arange(len(s["c"])) >= 252) & np.isfinite(s["iv"]))
        us = [uix[s["grp"]], uix["all"], uix[s["sym"]]]
        for ri, key in enumerate(rules):
            mask = sg[key]
            if placebo:
                k = int(mask.sum())
                mask = np.zeros_like(mask)
                if k:
                    mask[rnd.choice(pool, size=min(k, len(pool)), replace=False)] = True
            idx = gate(mask)
            if not len(idx):
                continue
            side = 1 if key[0].startswith("p_") else 0
            X = EX[side][:, idx, :]                                      # NS × E × NE
            yr = s["yr"][idx]
            okm = np.isfinite(X[:, :, 0])
            Xz = np.nan_to_num(X, nan=0.0)
            W = (X > 0).astype(np.float32)
            for y in np.unique(yr):
                sel = yr == y
                if y < 0 or y >= NY:
                    continue
                sm = Xz[:, sel, :].sum(1); wn = W[:, sel, :].sum(1); cn = okm[:, sel].sum(1)
                for u in us:
                    SUM[ri, u, :, :, y] += sm; WIN[ri, u, :, :, y] += wn; CNT[ri, u, :, y] += cn
        print(f"  {s['sym']} ({si + 1}/{len(data)}) · {time.time() - t0:.0f}s", flush=True)
    return rules, UNIV, SUM, WIN, CNT


def evaluate(rules, UNIV, SUM, WIN, CNT, min_n=30, min_n_sym=20):
    C = np.broadcast_to(CNT[:, :, :, None, :], SUM.shape)
    sp = SPLIT_Y - Y0
    n_is, n_oos = C[..., :sp].sum(-1), C[..., sp:].sum(-1)
    m_is = SUM[..., :sp].sum(-1) / np.maximum(n_is, 1); m_oos = SUM[..., sp:].sum(-1) / np.maximum(n_oos, 1)
    with np.errstate(invalid="ignore", divide="ignore"):
        ym = np.where(C > 0, SUM / np.maximum(C, 1), np.nan)
    def tstat(a):
        k = np.isfinite(a).sum(-1); mu = np.nanmean(a, -1); sd = np.nanstd(a, -1, ddof=1)
        return np.where((k > 2) & (sd > 0), mu / (sd / np.sqrt(np.maximum(k, 1))), 0.0), k
    with np.errstate(invalid="ignore", divide="ignore"):
        t_is, _ = tstat(ym[..., :sp]); t_oos, _ = tstat(ym[..., sp:])
        yrs = np.isfinite(ym).sum(-1); pos = (ym > 0).sum(-1)
    frac = pos / np.maximum(yrs, 1)
    nmin = np.full(len(UNIV), min_n); nmin[4:] = min_n_sym
    nmin = nmin[None, :, None, None]
    acc = (n_is >= nmin) & (n_oos >= nmin) & (m_is > 0.05) & (m_oos > 0.05) & (t_is >= 1.0) & (t_oos >= 1.0) & (frac >= 0.6)
    strong = acc & (t_oos >= 2.0) & (t_is >= 2.0) & (frac >= 0.7)
    n_all = n_is + n_oos
    m_all = SUM.sum(-1) / np.maximum(n_all, 1)
    win = WIN.sum(-1) / np.maximum(n_all, 1)
    return dict(acc=acc, strong=strong, n=n_all, m=m_all, m_is=m_is, m_oos=m_oos, t_is=t_is, t_oos=t_oos, frac=frac, win=win, tested=int((n_all > 0).sum()))


if __name__ == "__main__":
    pl = "--placebo" in sys.argv
    rules, UNIV, SUM, WIN, CNT = run(placebo=pl)
    ev = evaluate(rules, UNIV, SUM, WIN, CNT)
    tag = "placebo" if pl else "real"
    tag += os.environ.get("TAG", "")
    np.savez_compressed(f"{H}/p2_{tag}.npz", SUM=SUM, WIN=WIN, CNT=CNT)
    json.dump({"rules": [list(r) for r in rules], "univ": UNIV, "money": MONEY, "dtes": DTES, "exits": EXITS}, open(f"{H}/p2_axes{os.environ.get('TAG', '')}.json", "w"))
    print(f"{tag}: مساراتٌ مقيسة {ev['tested']:,} · مقبولة {int(ev['acc'].sum()):,} · قويّة {int(ev['strong'].sum()):,}")

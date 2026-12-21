"""فرصةٌ جيدةٌ كلَّ يوم — بشموع الخمس دقائق لعشر سنواتٍ من IBKR (الخطّةُ المجّانية، المالك 2026-12-21: «نعم ابدأ … على أكمل وجهٍ وأسرع إتقان»).

ما يزيده على everyday.py (الساعة سنتين):
  • عشرُ سنواتٍ لا سنتان، وخمسُ دقائق لا ساعة — فتُقاس قواعدُ منهجيّة المالك التي تحتاج الدقّة: الشمعةُ الثانية بعد أوّل ثلاثين دقيقة،
    والارتدادُ إلى VWAP، واختراقُ نطاق الافتتاح، والبوصلة (EMA200 على الخمس دقائق).
  • التقلّبُ من المعايرة الحقيقية عند ساعة الدخول (‏iv_calib_probe: عند السعر لأجل اليوم 1.33 بين 9:30 و10:30، و1.04 بين 10:30 و12:00).
  • الكلفةُ بالدولار، والحكمُ بالتفكيك: مهارةُ الجهة (القاعدة − متوسّط الجهتين في اليوم نفسِه) واختيارُ اليوم — في النصفين ولكلّ رمز (‏D1095).

    python3 scripts/research/saqr_paths/intraday5.py          # الملفّات في data/ibkr/{SPY,QQQ,IWM}.csv.gz من مهمّة ibkr_bars
"""
import csv
import datetime as dt
import gzip
import math
import os
import sys
from zoneinfo import ZoneInfo

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from load import bars, D        # noqa: E402

NY = ZoneInfo("America/New_York")
COMM = 0.0065
HS = {"حقيقيّ": 0.01, "مضاعَف": 0.02}
SYMS = ("SPY", "QQQ", "IWM")
SQ2 = math.sqrt(2)


def ncdf(x):
    """التوزيعُ الطبيعيّ التراكميّ (تقريبُ أبراموفيتز وستيغن 7.1.26 للدالّة erf — خطؤه دون 1.5×10⁻⁷)."""
    z = np.asarray(x, float) / SQ2
    t = 1 / (1 + 0.3275911 * np.abs(z))
    y = 1 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * np.exp(-z * z)
    return 0.5 * (1 + np.sign(z) * y)


def bsv(S, K, Tm, s, call):
    """سعرُ العقد لمصفوفةِ أسعارٍ ‏S وأزمنةٍ باقيةٍ بالدقائق ‏Tm (تقويمٌ سنويّ)."""
    S = np.asarray(S, float); T = np.maximum(np.asarray(Tm, float), 0.0) / 60 / 8760
    intr = np.maximum(S - K, 0) if call else np.maximum(K - S, 0)
    sq = s * np.sqrt(np.maximum(T, 1e-12))
    d1 = (np.log(S / K) + 0.5 * s * s * T) / np.where(sq > 0, sq, 1)
    d2 = d1 - sq
    v = S * ncdf(d1) - K * ncdf(d2) if call else K * ncdf(-d2) - S * ncdf(-d1)
    return np.where(T <= 1e-9, intr, np.maximum(v, intr))


def load5(sym):
    """أيّامُ الجلسة: لكلّ يومٍ مصفوفةُ شموعٍ [دقيقةُ نيويورك، فتح، أعلى، أدنى، إغلاق، حجم، متوسّطٌ مرجَّح]."""
    f = os.path.join(D, "ibkr", f"{sym}.csv.gz")
    days: dict = {}
    with gzip.open(f, "rt") as fh:
        for r in csv.DictReader(fh):
            t = dt.datetime.fromtimestamp(int(r["t"]), dt.timezone.utc).astimezone(NY)
            m = t.hour * 60 + t.minute
            if 570 <= m < 960:
                days.setdefault(t.date().isoformat(), []).append((m, float(r["o"]), float(r["h"]), float(r["l"]), float(r["c"]), float(r["v"]), float(r["vwap"] or r["c"])))
    return {d: np.array(sorted(v)) for d, v in days.items() if len(v) >= 70}


def ema(x, n):
    k, e, out = 2 / (n + 1), None, np.empty(len(x))
    for i, v in enumerate(x):
        e = v if e is None else v * k + e * (1 - k)
        out[i] = e
    return out


def ivm_at(m):
    """معايرةُ التقلّب عند السعر لأجل اليوم بحسب ساعة الدخول (‏iv_calib_probe 2026-12-21)."""
    return 1.33 if m < 630 else 1.04 if m < 720 else 1.19


def build():
    vix = {b["date"]: b["close"] / 100 for b in bars("VIX")}
    vxn = {b["date"]: b["close"] / 100 for b in bars("VXN")}
    out = []
    for sym in SYMS:
        days = load5(sym)
        ds = sorted(days)
        allc = np.concatenate([days[d][:, 4] for d in ds]); e200 = ema(allc, 200)
        k0 = 0
        for i, d in enumerate(ds):
            B = days[d]; n = len(B)
            eb = e200[k0:k0 + n]; k0 += n
            if i == 0:
                continue
            P = days[ds[i - 1]]
            prev = max((x for x in vix if x < d), default=None)
            base = (vxn.get(prev) if sym == "QQQ" else None) or ((vix.get(prev) or 0) * (1.25 if sym == "IWM" else 1.0))
            if not base or prev is None:
                continue
            piv = (P[:, 2].max() + P[:, 3].min() + P[-1, 4]) / 3
            cv = np.cumsum(B[:, 6] * B[:, 5]); vv = np.cumsum(B[:, 5])
            vwap = np.where(vv > 0, cv / np.maximum(vv, 1), B[:, 4])
            yh, yl, yc = P[:, 2].max(), P[:, 3].min(), P[-1, 4]
            rg = (yh - yl) * 1.1
            out.append({"d": d, "sym": sym, "B": B, "piv": piv, "vwap": vwap, "e200": eb, "base": base, "open": B[0, 1],
                        "orh": B[B[:, 0] < 600, 2].max(), "orl": B[B[:, 0] < 600, 3].min(),
                        "yh": yh, "yl": yl, "h3": yc + rg / 4, "h4": yc + rg / 2, "l3": yc - rg / 4, "l4": yc - rg / 2})
    return out


def at(x, m):
    """فهرسُ الشمعة التي تُغلق عند الدقيقة ‏m (أي تبدأ عند m−5)."""
    idx = np.where(x["B"][:, 0] == m - 5)[0]
    return int(idx[0]) if len(idx) else None


def signal(x, rule, m):
    """(جهة ±1 أو 0، فهرسُ شمعة الدخول) لقاعدةٍ عند الدقيقة ‏m — والسعرُ إغلاقُ الشمعة."""
    j = at(x, m)
    if j is None:
        return 0, None
    S = x["B"][j, 4]
    up = lambda c: 1 if c else 0                                   # noqa: E731
    s_open = 1 if S > x["open"] else -1
    s_piv = 1 if S > x["piv"] else -1
    s_vw = 1 if S > x["vwap"][j] else -1
    s_e = 1 if S > x["e200"][j] else -1
    c30 = x["B"][(x["B"][:, 0] >= m - 30) & (x["B"][:, 0] < m)]
    s_c30 = (1 if c30[-1, 4] > c30[0, 1] else -1) if len(c30) else 0      # شمعةُ الثلاثين دقيقة المنتهية عند الدخول
    orb = 1 if S > x["orh"] else -1 if S < x["orl"] else 0
    R = {
        "الافتتاح": s_open, "المحور": s_piv, "VWAP": s_vw, "البوصلة": s_e, "شمعةُ الثلاثين": s_c30, "اختراقُ نطاق الافتتاح": orb,
        "المحورُ والافتتاح": s_piv if s_piv == s_open else 0,
        "البوصلةُ وVWAP": s_e if s_e == s_vw else 0,
        "البوصلةُ وVWAP وشمعةُ الثلاثين": s_e if s_e == s_vw == s_c30 else 0,
        "منهجيّةُ المالك (البوصلة · VWAP · الشمعة · المحور)": s_e if s_e == s_vw == s_c30 == s_piv else 0,
        "اختراقُ النطاق وVWAP": orb if orb == s_vw else 0,
        "عكسُ الافتتاح": -s_open,
    }
    return R[rule], j


def vwap_pullback(x):
    """منهجيّةُ المالك: البوصلةُ تحدّد الجهة عند 10:00، ثمّ أوّلُ شمعةٍ بين 10:00 و13:00 تلمس VWAP وتُغلق في جهة البوصلة ⇐ الدخولُ عند إغلاقها."""
    j0 = at(x, 600)
    if j0 is None:
        return 0, None
    B = x["B"]; dr = 1 if B[j0, 4] > x["e200"][j0] else -1
    for j in range(j0 + 1, len(B)):
        if B[j, 0] >= 780:
            break
        v = x["vwap"][j - 1]
        touched = B[j, 3] <= v if dr > 0 else B[j, 2] >= v
        if touched and ((B[j, 4] > v) if dr > 0 else (B[j, 4] < v)) and (B[j, 4] > x["e200"][j]) == (dr > 0):
            return dr, j
    return 0, None


# مستوياتُ المنافس (شاشتُه 2026-12-21: «قمّةُ الأمس» · H3 كاماريلا · «دعمٌ بعد الكسر» · EMA والزخم): الحدثُ الأوّلُ بين 10:00 و14:00 على إغلاق
# شمعة الخمس دقائق — والدخولُ عند إغلاقها
def _cross(B, j, lvl, up):
    return (B[j, 4] > lvl >= B[j - 1, 4]) if up else (B[j, 4] < lvl <= B[j - 1, 4])


EVENTS = {
    "اختراقُ قمّة الأمس أو قاعه": lambda x, j: 1 if _cross(x["B"], j, x["yh"], True) else -1 if _cross(x["B"], j, x["yl"], False) else 0,
    "اختراقُ H4 أو كسرُ L4 (كاماريلا)": lambda x, j: 1 if _cross(x["B"], j, x["h4"], True) else -1 if _cross(x["B"], j, x["l4"], False) else 0,
    "اختراقُ H3 أو كسرُ L3": lambda x, j: 1 if _cross(x["B"], j, x["h3"], True) else -1 if _cross(x["B"], j, x["l3"], False) else 0,
    "ارتدادٌ عن H3 أو L3": lambda x, j: (-1 if (x["B"][j, 2] >= x["h3"] > x["B"][j, 4]) else 1 if (x["B"][j, 3] <= x["l3"] < x["B"][j, 4]) else 0),
    "اختراقُ مستوى الأمس مع البوصلة وVWAP": lambda x, j: (lambda d: d if d and (x["B"][j, 4] > x["e200"][j]) == (d > 0) and (x["B"][j, 4] > x["vwap"][j]) == (d > 0) else 0)(
        1 if _cross(x["B"], j, x["yh"], True) else -1 if _cross(x["B"], j, x["yl"], False) else 0),
    "اختراقُ نطاق الافتتاح (حدث)": lambda x, j: 1 if _cross(x["B"], j, x["orh"], True) else -1 if _cross(x["B"], j, x["orl"], False) else 0,
}


def event(x, rule):
    B = x["B"]
    for j in range(1, len(B)):
        if B[j, 0] < 595:
            continue
        if B[j, 0] >= 835:
            break
        dr = EVENTS[rule](x, j)
        if dr:
            return dr, j
    return 0, None


def touched(x, j, call, ivm, hs, lvl=0.4):
    """مقياسُ المنافس: هل لمس العقدُ +40٪ (بعد الكلفة) في أيّ وقتٍ قبل 15:45 — بلا وقف."""
    B = x["B"]; S0 = B[j, 4]; K = round(S0); s = x["base"] * ivm
    p0 = float(bsv(S0, K, 960 - (B[j, 0] + 5), s, call))
    rest = B[j + 1:]; rest = rest[rest[:, 0] < 945]
    if p0 < 0.05 or not len(rest):
        return None
    fav = bsv(rest[:, 2] if call else rest[:, 3], K, 960 - (rest[:, 0] + 2.5), s, call)
    return bool(np.max(fav) - hs - COMM >= (p0 + hs + COMM) * (1 + lvl))


def trade(x, j, call, ivm, hs, tgt=None, stp=None, inval=False):
    """عقدٌ عند السعر لأجل اليوم يُشترى عند إغلاق الشمعة ‏j ويُباع بهدفٍ أو وقفٍ أو إبطال (إغلاقٌ في الجهة الخطأ من VWAP) وإلا عند 15:45."""
    B = x["B"]; S0 = B[j, 4]; K = round(S0); s = x["base"] * ivm
    m0 = B[j, 0] + 5
    p0 = float(bsv(S0, K, 960 - m0, s, call))
    if p0 < 0.05:
        return None
    buy = p0 + hs + COMM
    rest = B[j + 1:]
    rest = rest[rest[:, 0] < 945]
    if len(rest):
        tm = 960 - (rest[:, 0] + 2.5)
        fav = bsv(rest[:, 2] if call else rest[:, 3], K, tm, s, call)
        adv = bsv(rest[:, 3] if call else rest[:, 2], K, tm, s, call)
        cl = bsv(rest[:, 4], K, 960 - (rest[:, 0] + 5), s, call)
        for i in range(len(rest)):
            if stp is not None and adv[i] - hs - COMM <= buy * (1 - stp):
                return -stp
            if tgt is not None and fav[i] - hs - COMM >= buy * (1 + tgt):
                return tgt
            if inval and ((call and rest[i, 4] < x["vwap"][j + 1 + i]) or (not call and rest[i, 4] > x["vwap"][j + 1 + i])):
                return max(float(cl[i]) - hs - COMM, 0) / buy - 1
    e = B[B[:, 0] == 940]
    Sx = e[0, 4] if len(e) else B[-1, 4]
    return max(float(bsv(Sx, K, 15, s, call)) - hs - COMM, 0) / buy - 1


_C: dict = {}


def both(x, j, ivm, hs, tgt, stp, inval):
    k = (x["sym"], x["d"], j, ivm, hs, tgt, stp, inval)
    if k not in _C:
        _C[k] = (trade(x, j, True, ivm, hs, tgt, stp, inval), trade(x, j, False, ivm, hs, tgt, stp, inval))
    return _C[k]


def run(days, rule, m, ivm_mul=1.0, hs=0.01, tgt=None, stp=None, inval=False, syms=SYMS):
    """صفوفٌ: (يوم، رمز، عائدُ القاعدة، متوسّطُ الجهتين في اليوم نفسِه، متوسّطُ الجهتين في كلّ يومٍ عند الدقيقة نفسِها)."""
    rows = []
    for x in days:
        if x["sym"] not in syms:
            continue
        if rule == "الارتدادُ إلى VWAP":
            dr, j = vwap_pullback(x)
        elif rule in EVENTS:
            dr, j = event(x, rule)
        else:
            dr, j = signal(x, rule, m)
        if j is None:
            j = at(x, m)
            if j is None:
                continue
        mm = x["B"][j, 0] + 5
        ivm = ivm_at(mm) * ivm_mul
        rc, rp = both(x, j, ivm, hs, tgt, stp, inval)
        if rc is None or rp is None:
            continue
        # ‏D1096: مهارةُ الجهة من الزوج بلا إبطال — فالإبطالُ بـVWAP يطرد الجهةَ المعاكسةَ في الشمعة التالية (96–97٪) فتبدو القاعدةُ ماهرةً آليّاً
        c0, p0 = both(x, j, ivm, hs, tgt, stp, False) if inval else (rc, rp)
        sk = ((c0 if dr > 0 else p0) - (c0 + p0) / 2) if dr else None
        rows.append((x["d"], x["sym"], (rc if dr > 0 else rp) if dr else None, (rc + rp) / 2, sk))
    return rows


def judge(rows, split):
    """(العدد، المطلق، الفوز، مهارةُ الجهة بالنصفين، اختيارُ اليوم بالنصفين، المطلقُ بالنصفين)."""
    sig = [r for r in rows if r[2] is not None]
    if len(sig) < 30:
        return None
    a = np.array([r[2] for r in sig])
    h = lambda f, k: float(np.mean([r[k] for r in sig if f(r[0])])) if any(f(r[0]) for r in sig) else float("nan")   # noqa: E731
    al = lambda f: float(np.mean([r[3] for r in rows if f(r[0])]))          # noqa: E731
    f1, f2 = (lambda d: d < split), (lambda d: d >= split)
    return (len(a), a.mean(), (a > 0).mean(), (h(f1, 4), h(f2, 4)), (h(f1, 3) - al(f1), h(f2, 3) - al(f2)), (h(f1, 2), h(f2, 2)))


def tstat(a):
    a = np.asarray(a, float)
    return float(a.mean() / (a.std(ddof=1) / math.sqrt(len(a)))) if len(a) > 2 and a.std(ddof=1) > 0 else float("nan")


def signed(days, pick, split, syms=SYMS):
    """‏D1096: الجهةُ على الأصل وحده بلا تسعيرٍ ولا خروج — حركتُه بجهة القاعدة إلى 15:45 (جزءٌ من عشرة آلاف) ودلالتُها ‏t في النصفين، لكلّ رمز.
    ‏pick(x) تعطي (الجهة، فهرسَ شمعة الدخول). ومع عشراتِ القواعد المجرَّبة لا يُعتدّ بما دون ‏t ≈ 3."""
    out = {}
    for sym in syms:
        h = ([], [])
        for x in days:
            if x["sym"] != sym:
                continue
            dr, j = pick(x)
            if dr and j is not None:
                e = x["B"][x["B"][:, 0] == 940]
                h[x["d"] >= split].append(dr * ((e[0, 4] if len(e) else x["B"][-1, 4]) / x["B"][j, 4] - 1) * 1e4)
        out[sym] = tuple((float(np.mean(a)) if a else float("nan"), tstat(a), len(a)) for a in (*h, h[0] + h[1]))
    return out


RULES = ["الافتتاح", "المحور", "VWAP", "البوصلة", "شمعةُ الثلاثين", "اختراقُ نطاق الافتتاح", "المحورُ والافتتاح", "البوصلةُ وVWAP",
         "البوصلةُ وVWAP وشمعةُ الثلاثين", "منهجيّةُ المالك (البوصلة · VWAP · الشمعة · المحور)", "اختراقُ النطاق وVWAP", "عكسُ الافتتاح",
         "الارتدادُ إلى VWAP"]

if __name__ == "__main__":
    days = build()
    ds = sorted({x["d"] for x in days}); split = ds[len(ds) // 2]
    print(f"أيّامٌ {len(ds)} · {ds[0]} ← {ds[-1]} · النصفان عند {split} · صفوفٌ {len(days)}")
    print("المعيار: مهارةُ الجهة موجبةٌ في النصفين لكلّ رمز، والمطلقُ موجبٌ في النصفين بالمعايرة ×1 و×1.15")
    for m in (600, 610, 630):
        print(f"\n══ الدخولُ عند {m // 60}:{m % 60:02d} · عقدُ اليوم عند السعر إلى 15:45 · المعايرةُ الحقيقيّة ×1")
        for rule in RULES:
            if rule == "الارتدادُ إلى VWAP" and m != 600:
                continue
            res = {s: judge(run(days, rule, m, syms=(s,)), split) for s in SYMS}
            allj = judge(run(days, rule, m), split)
            if not allj:
                continue
            n, mu, w, sk, sel, ab = allj
            ok = all(v and v[3][0] > 0 and v[3][1] > 0 for v in res.values())
            skl = " ".join(f"{s}:{v[3][0] * 100:+.1f}/{v[3][1] * 100:+.1f}" for s, v in res.items() if v)
            print(f"  {'✔' if ok else ' '} {rule:46s} n={n:5d} · {mu * 100:+6.1f}% فوز {w * 100:3.0f}% · المطلقُ {ab[0] * 100:+6.1f}/{ab[1] * 100:+6.1f}"
                  f" · الجهة {skl} · اليوم {sel[0] * 100:+.1f}/{sel[1] * 100:+.1f}")

    print("\n══ مستوياتُ المنافس (الحدثُ الأوّل بين 10:00 و14:00) · عقدُ اليوم عند السعر · المعايرةُ الحقيقيّة · لمسُ +40٪ مقياسُ المنافس")
    EXS = [(None, None, False), (0.2, 0.2, False), (0.3, 0.3, False), (0.4, 0.4, False), (0.5, 0.3, False), (1.0, 0.5, False), (0.4, None, False), (None, None, True)]
    best = []
    for rule in EVENTS:
        for ex in EXS:
            res = {s_: judge(run(days, rule, 600, tgt=ex[0], stp=ex[1], inval=ex[2], syms=(s_,)), split) for s_ in SYMS}
            allj = judge(run(days, rule, 600, tgt=ex[0], stp=ex[1], inval=ex[2]), split)
            hi = judge(run(days, rule, 600, ivm_mul=1.15, tgt=ex[0], stp=ex[1], inval=ex[2]), split)
            if not allj or not hi:
                continue
            n, mu, w, sk, sel, ab = allj
            ok_skill = all(v and v[3][0] > 0 and v[3][1] > 0 for v in res.values())
            ok_abs = ab[0] > 0 and ab[1] > 0 and hi[5][0] > 0 and hi[5][1] > 0
            tag = "✔✔" if ok_skill and ok_abs else "✔ " if ok_abs else "  "
            ex_s = f"هدف {'—' if ex[0] is None else f'+{ex[0] * 100:.0f}٪'} وقف {'—' if ex[1] is None else f'−{ex[1] * 100:.0f}٪'}{' إبطال' if ex[2] else ''}"
            skl = " ".join(f"{s_}:{v[3][0] * 100:+.1f}/{v[3][1] * 100:+.1f}" for s_, v in res.items() if v)
            print(f"  {tag} {rule:38s} {ex_s:22s} n={n:5d} · {mu * 100:+6.1f}% فوز {w * 100:3.0f}% · المطلقُ {ab[0] * 100:+6.1f}/{ab[1] * 100:+6.1f}"
                  f" (×1.15: {hi[5][0] * 100:+.1f}/{hi[5][1] * 100:+.1f}) · الجهة {skl}")
            if ok_abs:
                best.append((min(ab[0], ab[1], hi[5][0], hi[5][1]), rule, ex, ok_skill))
    # مقياسُ المنافس لكلّ قاعدة: نسبةُ ما لمس +40٪
    print("\n══ مقياسُ المنافس: كم لمس +40٪ قبل 15:45 (بلا وقف) مقابل ما يُحقَّق بخروجٍ ثابت")
    for rule in EVENTS:
        hits = []
        for x in days:
            dr, j = event(x, rule)
            if dr:
                t_ = touched(x, j, dr > 0, ivm_at(x["B"][j, 0] + 5), HS["حقيقيّ"])
                if t_ is not None:
                    hits.append(t_)
        print(f"  {rule:38s} لمس +40٪: {np.mean(hits) * 100:4.0f}٪ من {len(hits)}")
    best.sort(key=lambda b: -b[0])
    print("\n══ الأثرُ الماليّ لأفضل ما ثبت مطلقاً (صفقةٌ في اليوم بنسبةٍ من المحفظة، تراكمياً)")
    for worst, rule, ex, sk_ok in best[:3]:
        rows = sorted((r for r in run(days, rule, 600, tgt=ex[0], stp=ex[1], inval=ex[2], syms=("SPY",)) if r[2] is not None), key=lambda r: r[0])
        for f in (0.05, 0.10, 0.20):
            eq, peak, dd, curve = 1.0, 1.0, 0.0, []
            for r in rows:
                eq *= 1 + f * r[2]; peak = max(peak, eq); dd = min(dd, eq / peak - 1); curve.append((r[0], eq))
            mon: dict = {}
            for d_, e_ in curve:
                mon.setdefault(d_[:7], []).append(e_)
            mr = []
            prev = 1.0
            for k_ in sorted(mon):
                mr.append(mon[k_][-1] / prev - 1); prev = mon[k_][-1]
            mr = np.array(mr)
            print(f"  {rule} · {ex} · SPY · {f * 100:.0f}٪ للصفقة: ×{eq:.1f} في {len(rows)} صفقة · أعمقُ تراجع {dd * 100:.0f}٪"
                  f" · الشهرُ الوسيط {np.median(mr) * 100:+.1f}٪ · أفضلُه {mr.max() * 100:+.0f}٪ · أسوؤه {mr.min() * 100:+.0f}٪ · أشهرٌ خضراء {np.mean(mr > 0) * 100:.0f}٪ · مهارةُ الجهة {'ثابتة' if sk_ok else 'غيرُ ثابتة'}")


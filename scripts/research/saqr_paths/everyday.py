"""فرصةٌ جيدةٌ كلَّ يوم (المالك 2026-12-19: «إيجادُ فرصة تداولٍ جيدة كلَّ يوم مع مراعاة الجودة») — بحثٌ منهجيٌّ لا فكرةٌ واحدة.

ما كان يظلم القياسَ كلَّه (قِيس على الخادم 2026-12-21 بـspread_probe وiv_calib_probe):
  • الفارقُ: النماذجُ تحسب 3٪ لكلّ جهة. والحقيقة لعقد SPY عند السعر لأجل اليوم سنتٌ على دولار (≈0.5٪ لكلّ جهة) + عمولةٌ 0.65$ للعقد،
    ولعقدٍ بعيدٍ بـ0.12$ سنتٌ = 4.6٪ + عمولةٌ 5.4٪ — فكان القياسُ يُحابي العقودَ البعيدةَ الرخيصة ويظلم القريبة.
  • التقلّب: 1.45 × مؤشّر الخوف معايرةُ العقود البعيدة يومَ الانتهاء؛ وعند السعر ≈ 1.0 لأجل اليوم و≈ 0.9 لأجل الغد، بلا فرقٍ يُذكر بين الجهتين.
  • الخروج: ×4 أو الإغلاقُ وحدهما — ولم يُقس الهدفُ المتواضعُ والوقفُ وإبطالُ الفكرة (منهجيّةُ المالك D7M: دلتا 0.3–0.6،
    أجلٌ قصير، هدفٌ +20٪ فأكثر، خروجٌ بإبطال الفكرة أو بالزمن).

القياس: شموعُ الساعة سنتين (‏SPY · QQQ · IWM)، دخولٌ عند 10:30 بعقدٍ عند السعر لأجل اليوم أو الغد، بالجهة التي تقولها القاعدة،
والخروجُ بهدفٍ أو وقفٍ أو إبطالٍ (إغلاقُ ساعةٍ في الجهة الخطأ من المحور) وإلا 15:45 — وإن بلغ الشمعةَ الواحدةَ الوقفُ والهدفُ عُدّ الوقف.
الحكمُ على أسوأ الحالات: النصفان × ثلاث معايرات × كلفتان — ثمّ التفكيك (‏decompose): الفضلُ على العشوائيّ في كلّ الأيّام يخلط شيئين،
مهارةَ الجهة (القاعدة − متوسّط الجهتين في اليوم نفسِه) واختيارَ اليوم (متوسّطُ الجهتين في أيّام الإشارة − في كلّ الأيّام). والمعتمدُ ما ثبتت
مهارتُه في النصفين ولكلّ رمز — وقاعدةُ «المحور والساعة الأولى» بدت متقدّمةً في النصفين، وتفكيكُها نفاها (‏H049).

    python3 scripts/research/saqr_paths/everyday.py
"""
import datetime as dt
import itertools
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from load import bars, D        # noqa: E402
import paths2 as p2             # noqa: E402

N = lambda x: 0.5 * (1 + math.erf(x / math.sqrt(2)))      # noqa: E731
COMM = 0.0065                                             # 0.65$ للعقد
SPREADS = {"حقيقيّ": 0.01, "مضاعَف": 0.02}               # نصفُ الفارق بالدولار
IVMS = {0: (0.9, 1.0, 1.15), 1: (0.8, 0.9, 1.0)}         # لأجل اليوم · لأجل الغد (المعايرةُ ووسطُها في الوسط)


def bs(S, K, T, s, call):
    if T <= 1e-7:
        return max(0.0, (S - K) if call else (K - S))
    d1 = (math.log(S / K) + s * s / 2 * T) / (s * math.sqrt(T)); d2 = d1 - s * math.sqrt(T)
    return S * N(d1) - K * N(d2) if call else K * N(-d2) - S * N(-d1)


def hourly(sym):
    f = os.path.join(D, f"{sym}_60m.json")
    if not os.path.exists(f) or os.path.getmtime(f) < dt.datetime.now().timestamp() - 86400:
        import httpx
        r = httpx.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=730d&interval=60m", headers={"User-Agent": "Mozilla/5.0"}, timeout=40)
        open(f, "w").write(r.text)
    res = json.load(open(f))["chart"]["result"][0]
    q = res["indicators"]["quote"][0]
    tz = dt.timezone(dt.timedelta(seconds=res["meta"]["gmtoffset"]))
    out = {}
    for i, t in enumerate(res["timestamp"]):
        if q["close"][i] is None:
            continue
        ts = dt.datetime.fromtimestamp(t, dt.timezone.utc).astimezone(tz)
        out.setdefault(ts.date().isoformat(), []).append((ts.hour * 60 + ts.minute, q["open"][i], q["high"][i], q["low"][i], q["close"][i]))
    return {d: sorted(x for x in v if 570 <= x[0] < 960) for d, v in out.items()}


def ema(x, n):
    k, out, e = 2 / (n + 1), [], None
    for v in x:
        e = v if e is None else v * k + e * (1 - k)
        out.append(e)
    return out


def values(bd, S0, K, iv, call, extra_h):
    """قيمةُ العقد عند الدخول (10:30) ولكلّ شمعةٍ بعده: (المواتي، المعاكس، الإغلاق، إغلاقُ الأصل)."""
    T = lambda m: (max(960 - m, 0) / 60 + extra_h) / 8760          # noqa: E731
    p0 = bs(S0, K, T(630), iv, call)
    out = []
    for (m, o, h, l, c) in bd:
        if m < 630:
            continue
        fav, adv = (h, l) if call else (l, h)
        last = m + 60 >= 960
        tc = 945 if last else m + 60
        out.append((bs(fav, K, T(m + 30), iv, call), bs(adv, K, T(m + 30), iv, call), bs(c, K, T(tc), iv, call), c))
    return p0, out


def trade(p0, vals, hs, tgt, stp, inval, piv, call):
    """العائدُ بعد الفارق والعمولة: هدفٌ ‏tgt أو وقفٌ ‏stp (نسبتان أو ‏None) أو إبطالٌ بالمحور وإلا 15:45 — والوقفُ أوّلاً في الشمعة الواحدة."""
    buy = p0 + hs + COMM
    for i, (fav, adv, c, uc) in enumerate(vals):
        if stp is not None and adv - hs - COMM <= buy * (1 - stp):
            return -stp
        if tgt is not None and fav - hs - COMM >= buy * (1 + tgt):
            return tgt
        if inval and i < len(vals) - 1 and ((call and uc < piv) or (not call and uc > piv)):
            return max(c - hs - COMM, 0) / buy - 1
    return max(vals[-1][2] - hs - COMM, 0) / buy - 1


def build():
    """كلُّ يومٍ ورمز: المؤشّراتُ عند 10:30 ومسارا العقدين (شراءٌ وبيع) لكلّ أجلٍ ومعايرة."""
    vix, reg, _a, _v = p2.market()
    vx = {d: v / 100 for d, v in vix.items()}
    vxn = {b["date"]: b["close"] / 100 for b in bars("VXN")}
    days = []
    for sym in ("SPY", "QQQ", "IWM"):
        dB = bars(sym)
        dd = [b["date"] for b in dB]; ix = {d: i for i, d in enumerate(dd)}
        Hr = hourly(sym)
        seq = [(d, x[4]) for d in sorted(Hr) for x in Hr[d]]
        e200 = ema([x[1] for x in seq], 200)
        pos = {}
        k = 0
        for d in sorted(Hr):
            for x in Hr[d]:
                if x[0] == 570:
                    pos[d] = k
                k += 1
        for d, bd in sorted(Hr.items()):
            i = ix.get(d)
            if len(bd) < 6 or bd[0][0] != 570 or not i or i < 60 or d not in pos or pos[d] < 200:
                continue
            j = i - 1; dp = dd[j]; pb = dB[j]
            base = (vxn.get(dp) if sym == "QQQ" else None) or ((vx.get(dp) or 0) * (1.25 if sym == "IWM" else 1.0))
            if not base:
                continue
            S = bd[0][4]; K = round(S)
            piv = (pb["high"] + pb["low"] + pb["close"]) / 3
            wd = dt.date.fromisoformat(d).weekday()
            sig = {"piv": 1 if S > piv else -1,
                   "fh": 1 if bd[0][4] > bd[0][1] else -1,
                   "gap": 1 if bd[0][1] > pb["close"] else -1,
                   "vw": 1 if S > (bd[0][2] + bd[0][3] + bd[0][4]) / 3 else -1,
                   "e200": 1 if S > e200[pos[d]] else -1,
                   "reg": {"up": 1, "down": -1}.get(reg.get(dp, ""), 0)}
            paths = {}
            for dte in (0, 1):
                extra = 0 if dte == 0 else (72 if wd == 4 else 24)
                for ivm in IVMS[dte]:
                    for call in (True, False):
                        paths[(dte, ivm, call)] = values(bd, S, K, base * ivm, call, extra)
            days.append({"d": d, "sym": sym, "sig": sig, "piv": piv, "paths": paths})
    return days


RULES = {
    "المحور": lambda s: s["piv"],
    "الساعةُ الأولى": lambda s: s["fh"],
    "عكسُ الساعة الأولى": lambda s: -s["fh"],
    "الفجوة": lambda s: s["gap"],
    "متوسّطُ الساعة الأولى (‏VWAP)": lambda s: s["vw"],
    "البوصلة (‏EMA200 ساعة)": lambda s: s["e200"],
    "المحورُ والساعةُ الأولى معاً": lambda s: s["piv"] if s["piv"] == s["fh"] else 0,
    "المحورُ والبوصلة معاً": lambda s: s["piv"] if s["piv"] == s["e200"] else 0,
    "المحورُ والساعةُ والبوصلة": lambda s: s["piv"] if s["piv"] == s["fh"] == s["e200"] else 0,
    "المحورُ والاتّجاهُ البطيء لا يعاكسه": lambda s: s["piv"] if s["reg"] != -s["piv"] else 0,
}
EXITS = [(t, s, inv) for t in (0.2, 0.3, 0.5, 1.0, None) for s in (0.2, 0.3, 0.5, None) for inv in (False, True)]


def evaluate(days, rule, dte, ex, syms=("SPY", "QQQ", "IWM")):
    """لكلّ معايرةٍ وكلفة: (العدد، المتوسّط، الفوز، النصف الأوّل، الثاني)."""
    tgt, stp, inv = ex
    mid = sorted({x["d"] for x in days})[len({x["d"] for x in days}) // 2]
    out = {}
    for ivm in IVMS[dte]:
        for cl, hs in SPREADS.items():
            r1, r2 = [], []
            for x in days:
                if x["sym"] not in syms:
                    continue
                dr = RULES[rule](x["sig"])
                if not dr:
                    continue
                call = dr > 0
                p0, vals = x["paths"][(dte, ivm, call)]
                if p0 <= 0.05 or not vals:
                    continue
                r = trade(p0, vals, hs, tgt, stp, inv, x["piv"], call)
                (r1 if x["d"] < mid else r2).append(r)
            a = np.array(r1 + r2)
            out[(ivm, cl)] = (len(a), a.mean(), (a > 0).mean(), np.mean(r1), np.mean(r2))
    return out


def decompose(days, rule, dte=0, syms=("SPY", "QQQ", "IWM")):
    """لكلّ معايرة: (مهارةُ الجهة بالنصفين، اختيارُ اليوم بالنصفين، القاعدةُ مطلقاً بالنصفين) — بالخروج عند 15:45 وكلفةٍ حقيقيّة."""
    X = [x for x in days if x["sym"] in syms]
    ds = sorted({x["d"] for x in X}); mid = ds[len(ds) // 2]
    out = {}
    for ivm in IVMS[dte]:
        acc = {h: {"A": [], "B": [], "C": []} for h in (0, 1)}
        for x in X:
            res = {}
            for call in (True, False):
                p0, vals = x["paths"][(dte, ivm, call)]
                res[call] = trade(p0, vals, SPREADS["حقيقيّ"], None, None, False, x["piv"], call) if p0 > 0.05 and vals else None
            if None in res.values():
                continue
            h, both = (0 if x["d"] < mid else 1), (res[True] + res[False]) / 2
            acc[h]["C"].append(both)
            dr = RULES[rule](x["sig"])
            if dr:
                acc[h]["A"].append(res[dr > 0]); acc[h]["B"].append(both)
        f = lambda h, k: float(np.mean(acc[h][k]))                 # noqa: E731
        out[ivm] = ((f(0, "A") - f(0, "B"), f(1, "A") - f(1, "B")), (f(0, "B") - f(0, "C"), f(1, "B") - f(1, "C")), (f(0, "A"), f(1, "A")))
    return out


def fmt_ex(ex):
    t, s, inv = ex
    return f"هدف {'—' if t is None else f'+{t * 100:.0f}٪'} · وقف {'—' if s is None else f'−{s * 100:.0f}٪'}{' · إبطال' if inv else ''}"


if __name__ == "__main__":
    days = build()
    nd = len({x["d"] for x in days})
    print(f"أيّامٌ {nd} · {min(x['d'] for x in days)} ← {max(x['d'] for x in days)} · صفوفٌ {len(days)}")
    res = []
    for rule, dte, ex in itertools.product(RULES, (0, 1), EXITS):
        ev = evaluate(days, rule, dte, ex)
        worst = min(min(v[1], v[3], v[4]) for v in ev.values())
        c = ev[(IVMS[dte][1], "حقيقيّ")]
        res.append((worst, rule, dte, ex, c, ev))
    res.sort(key=lambda r: -r[0])
    print("\n══ أفضلُ ثلاثين تركيبةً بأسوأ حالاتها (النصفان × المعايرات × الكلفتان) — العمودُ الأوّلُ هو الأسوأ")
    for worst, rule, dte, ex, c, ev in res[:30]:
        n, m, w, h1, h2 = c
        print(f"  أسوأ {worst * 100:+6.1f}% · {rule:34s} · {'الغد' if dte else 'اليوم'} · {fmt_ex(ex):30s} · n={n:4d} · متوسّط {m * 100:+6.1f}% · فوز {w * 100:3.0f}% · النصفان {h1 * 100:+6.1f}% / {h2 * 100:+6.1f}%")
    print("\n══ لكلّ قاعدةٍ أفضلُ خروجٍ لها (بأسوأ الحالات)")
    seen = set()
    for worst, rule, dte, ex, c, ev in res:
        if (rule, dte) in seen:
            continue
        seen.add((rule, dte))
        n, m, w, h1, h2 = c
        print(f"  أسوأ {worst * 100:+6.1f}% · {rule:34s} · {'الغد' if dte else 'اليوم'} · {fmt_ex(ex):30s} · n={n:4d} · متوسّط {m * 100:+6.1f}% · فوز {w * 100:3.0f}%")
    json.dump([[w, r, d, list(e)] for w, r, d, e, _c, _ev in res[:60]], open(os.path.join(D, "everyday_top.json"), "w"))
    print("\n══ التفكيك لأفضل قاعدة (عقدُ اليوم إلى 15:45): مهارةُ الجهة · اختيارُ اليوم · المطلق — بالنصفين")
    for syms in (("SPY",), ("QQQ",), ("IWM",), ("SPY", "QQQ", "IWM")):
        for ivm, (sk, sel, ab) in decompose(days, "المحورُ والساعةُ الأولى معاً", 0, syms).items():
            print(f"  {'+'.join(syms):12s} ×{ivm:.2f}: الجهة {sk[0] * 100:+5.1f} / {sk[1] * 100:+5.1f} · اليوم {sel[0] * 100:+5.1f} / {sel[1] * 100:+5.1f}"
                  f" · المطلق {ab[0] * 100:+6.1f} / {ab[1] * 100:+6.1f}")

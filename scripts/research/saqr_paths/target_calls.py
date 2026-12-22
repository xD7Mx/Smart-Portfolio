"""‏H084 · كولٌ (أو بوت) بأجل شهرٍ أو شهرين يُباع بأمرٍ محدَّدٍ عند هدف ربحٍ صافٍ — كم ينجح وكم يربح، ومن أيّ رأس مال؟

المالك (2026-12-22): «البيانات موجودة والتاريخ موجود والعقود موجودة نستطيع الخروج بارقام نسبة نجاحها 90% واكثر» — ثمّ «لا تركّز على صندوقٍ وتنسى الشركات أو العكس».

القياس: الدخولُ بإغلاق اليوم عند سعر العرض، والهدفُ يُبلَغ يومَ يبلغ سعرُ الطلب ثمنَ الهدف عند أفضل سعرٍ في اليوم، وما لم يبلغه يُباع بإغلاق الجلسة الأخيرة.
  التقلّب: ‏IV30 اليوميُّ من IBKR (الأعلى من اليوم ووسيط خمسة أيّامٍ عند الشراء، والوسيطُ بعده)، وميلُه بحسب البُعد عن السعر (‏SKEW)، والفائدةُ في السعر.
  الكلفة: نصفُ الفارق بالدولار لكلّ جهة و1$ لكلّ أمر، على ثمن العقد بسعر السهم اليوم — فالعقدُ الرخيص تأكله الكلفة كما تأكله في الحقيقة.
  النجاح: ربحٌ صافٍ بعد الفارق والعمولتين. والمحفظةُ: عقدٌ أو أكثر بحدٍّ من القيمة، وصفقةٌ واحدةٌ في كلّ مرّة.

البيانات في مجلّدٍ واحد: ‏<SYM>.json (شموعٌ يوميّة) و‏iv30.csv.gz (‏scripts/ops/ibkr_iv.py).   python target_calls.py DATA table SPY XLF …   ·   python target_calls.py DATA fund 200 XLF XLU …
"""
import gzip
import math
import os
import sys

import numpy as np

import load
import rebound_daily as RD

SKEW, COM = .20, 1.0
HALF = {"SPY": .05, "QQQ": .06, "IWM": .04, "HYG": .03, "XLU": .03}   # نصفُ الفارق بالدولار للسهم الواحد؛ وغيرُها سنتان ما لم يُقَس حيّاً
SPLIT = 2016


def N(x):
    x = np.clip(x, -8, 8); t = 1 / (1 + .2316419 * np.abs(x)); d = .3989422804 * np.exp(-x * x / 2)
    p = d * t * (.319381530 + t * (-.356563782 + t * (1.781477937 + t * (-1.821255978 + t * 1.330274429))))
    return np.where(x >= 0, 1 - p, p)


def bs(f, k, s, call=True):
    s = np.maximum(s, 1e-6); a = np.log(f / k) / s + s / 2
    return f * N(a) - k * N(a - s) if call else k * N(s - a) - f * N(-a)


def roll(x, k, fn):
    out = np.full(len(x), np.nan)
    if len(x) >= k:
        out[k - 1:] = fn(np.lib.stride_tricks.sliding_window_view(x, k), axis=-1)
    return out


def rsi(c, p=2):
    d = np.diff(c, prepend=c[0]); u = w = 0.0; out = np.full(len(c), 50.0)
    for i in range(1, len(c)):
        u, w = (u * (p - 1) + max(d[i], 0)) / p, (w * (p - 1) + max(-d[i], 0)) / p
        out[i] = 100 - 100 / (1 + u / w) if w > 0 else 100.0
    return out


class Sym:
    def __init__(self, sym, iv):
        b = load.bars(sym); self.sym, self.d = sym, [x["date"] for x in b]
        self.o, self.h, self.l, self.c = (np.array([x[k] for x in b], float) for k in ("open", "high", "low", "close"))
        v = np.array([iv.get(x, np.nan) for x in self.d]); self.iv = v; m = roll(v, 5, np.nanmedian) if np.isfinite(v).any() else v
        self.buy, self.now = np.fmax(v, m), np.where(np.isfinite(m), m, v)
        self.y = np.array([int(x[:4]) for x in self.d]); self.rf = np.array([RD.RF.get(int(y), 1.0) for y in self.y]) / 100
        self.m20, self.m200, self.r2 = roll(self.c, 20, np.mean), roll(self.c, 200, np.mean), rsi(self.c)
        self.top20 = self.c >= roll(self.c, 20, np.max); self.low20 = self.c <= roll(self.c, 20, np.min); self.px = self.c[-1]
        self.dn3 = np.r_[[False] * 3, (self.c[3:] < self.c[2:-1]) & (self.c[2:-1] < self.c[1:-2]) & (self.c[1:-2] < self.c[:-3])]


def ivs(path):
    out = {}
    for l in gzip.open(path, "rt").read().split("\n")[1:]:
        if l:
            s, d, _, _, _, c = l.split(","); out.setdefault(s, {})[d] = float(c)
    return out


def play(U, sig, days=42, x=.8, tp=.10, hold=40, call=True, skew=SKEW, half=None):
    """لكلّ يومِ إشارة: (الموضع، صافي الربح ÷ الكلفة، عددُ الجلسات، كلفةُ العقد اليوم بالدولار)."""
    n, i = len(U.c), np.where(sig & np.isfinite(U.buy) & np.isfinite(U.m200))[0]; i = i[i + 1 < n]
    h = HALF.get(U.sym, .02) if half is None else half; sgn = 1 if call else -1
    f = np.exp(U.rf[i] * days / 252); w = U.buy[i] * math.sqrt(days / 252); K = f * np.exp(-sgn * x * w)
    p = bs(f, K, U.buy[i] * (1 + skew * sgn * x) * math.sqrt(days / 252), call) * U.px; cost = (p + h) * 100 + COM; need = ((1 + tp) * cost + COM) / 100
    out, age = np.full(len(i), np.nan), np.full(len(i), hold)

    def val(S, k, q):
        tm = days - q; g = np.exp(U.rf[i] * tm / 252); v = np.where(np.isfinite(U.now[k]), U.now[k], U.buy[i]); s = v * math.sqrt(max(tm, .5) / 252)
        return bs(S * g, K, v * (1 + skew * np.clip(np.log(S * g / K) / s, -1, 2)) * math.sqrt(max(tm, .5) / 252), call) * U.px - h
    for q in range(1, hold + 1):
        k = np.minimum(i + q, n - 1); live = np.isnan(out) & (i + q < n); hit = live & (val((U.h if call else U.l)[k] / U.c[i], k, q) >= need); out[hit], age[hit] = tp, q
        if q == hold:
            e = live & ~hit; r = np.maximum(val(U.c[k] / U.c[i], k, q) * 100 - COM, 0) / cost - 1; out[e] = r[e]
    g = np.isfinite(out); return i[g], out[g], age[g], cost[g]


RULES = {"كلَّ يوم": lambda U: np.ones(len(U.c), bool), "تحت متوسّط 20": lambda U: U.c < U.m20, "تحت 20 وفوق 200": lambda U: (U.c < U.m20) & (U.c > U.m200), "‏RSI2 دون 10": lambda U: U.r2 < 10, "‏RSI2 دون 10 وفوق 200": lambda U: (U.r2 < 10) & (U.c > U.m200),
         "هبط 3 أيّامٍ وفوق 200": lambda U: U.dn3 & (U.c > U.m200), "أدنى إغلاق 20": lambda U: U.low20, "أعلى إغلاق 20 وفوق 200": lambda U: U.top20 & (U.c > U.m200)}


def cell(U, r):
    i, a, q, _ = r; o = []
    for e in (U.y[i] < SPLIT, U.y[i] >= SPLIT):
        o.append(f"{np.mean(a[e] > 0) * 100:3.0f}% {a[e].mean() * 100:+5.1f}% ({e.sum():4d})" if e.sum() >= 20 else "    —     ")
    return " | ".join(o)


def table(syms, iv, call=True):
    for s in syms:
        U = Sym(s, iv.get(s, {}))
        if not np.isfinite(U.iv).any():
            print(s, "— لا تقلّبَ مرصوداً"); continue
        for days, x, hold in ((21, .35, 19), (42, .8, 40)):
            c = play(U, np.arange(len(U.c)) > len(U.c) - 30, days, x, .1, 5, call)[3]
            print(f"{s:5} سعرُه {U.px:7.2f} · تقلّبُه {np.nanmedian(U.iv[-20:]) * 100:4.1f}% · أجل {days} درجة {x}: العقدُ اليوم نحو {np.median(c):.0f}$")
            for nm, f in RULES.items():
                print(f"     {nm:24}", "  ·  ".join(f"+{int(t * 100)}%: {cell(U, play(U, f(U), days, x, t, hold, call))}" for t in (.10, .20)))


def fund(start, syms, iv, rule="تحت 20 وفوق 200", days=42, x=.8, tp=.10, hold=40, slots=3, stake=.97, year=252):
    """محفظةٌ من start دولار لسنة: عقدٌ واحدٌ من كلّ صندوق، وslots مراكز معاً، والعقدُ لا يتجاوز stake من القيمة. البدايةُ كلَّ شهرٍ في التاريخ كلّه."""
    by, dates = {}, set()
    for s in syms:
        U = Sym(s, iv.get(s, {})); i, r, q, c = play(U, RULES[rule](U), days, x, tp, hold)
        for k in range(len(i)):
            by.setdefault(U.d[i[k]], []).append((c[k], s, r[k], U.d[min(i[k] + q[k], len(U.d) - 1)]))
        dates |= set(U.d)
    D = sorted(dates); res = {0: [], 1: []}; wins = {0: [], 1: []}; cnt = {0: [], 1: []}
    for a in range(200, len(D) - year, 21):
        cash, held, w = float(start), {}, []
        for d in D[a:a + year]:
            for s in [s for s, v in held.items() if v[1] <= d]:
                cash += held.pop(s)[0]
            eq = cash + sum(v[2] for v in held.values())
            for c, s, r, out in sorted(by.get(d, [])):
                if s not in held and len(held) < slots and c <= cash and c <= stake * eq:
                    held[s] = (c * (1 + r), out, c); cash -= c; w.append(r)
        e = 0 if int(D[a][:4]) < SPLIT else 1; res[e].append(cash + sum(v[0] for v in held.values())); wins[e] += w; cnt[e].append(len(w))
    for e, nm in ((0, "قبل 2016"), (1, "منذ 2016")):
        if res[e]:
            v = np.array(res[e]) / start; print(f"   {nm}: ‏{start:.0f}$ ⇐ الوسيط ‏{np.median(v) * start:.0f}$ · العُشرُ الأدنى ‏{np.quantile(v, .1) * start:.0f}$ · الأعلى ‏{np.quantile(v, .9) * start:.0f}$ · سنواتٌ رابحة {np.mean(v > 1) * 100:.0f}% · النجاح {np.mean(np.array(wins[e]) > 0) * 100:.0f}% · {np.mean(cnt[e]):.0f} صفقةً في السنة")


if __name__ == "__main__":
    load.D = sys.argv[1]; RD.D = sys.argv[1]; IVS = ivs(os.path.join(sys.argv[1], "iv30.csv.gz"))
    if sys.argv[2] in ("table", "puts"):
        table(sys.argv[3:], IVS, sys.argv[2] == "table")
    elif sys.argv[2] == "fund":
        for rule_ in ("كلَّ يوم", "تحت 20 وفوق 200"):
            for tp_ in (.10, .20):
                print(f"{rule_} · هدف +{int(tp_ * 100)}%:"); fund(float(sys.argv[3]), sys.argv[4:], IVS, rule_, tp=tp_)

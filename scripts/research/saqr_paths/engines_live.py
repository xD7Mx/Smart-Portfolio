"""‏D1098 · محرّكٌ لكلّ حالٍ من أحوال السوق — كما سيعمل في صقر: QQQ للإشارة وTQQQ للتنفيذ، بأسهمٍ صحيحة وعمولة IBKR.

  QQQ فوق متوسّط 200 يوم ⇐ «مسارُ الارتداد» (‏TPS، ‏Connors & Alvarez، 2009): RSI(2) دون 25 يومين متتاليين ⇐ شراءُ TQQQ بعُشر الرصيد، ثمّ يُكمَل
     إلى 30٪ ثمّ 60٪ ثمّ كاملِه كلّما قُرئ QQQ عند 15:50 دون قراءة الشراء السابق. والخروجُ كلُّه عند RSI(2) فوق 70 والمركزُ رابحٌ بعد العمولة، أو ولو
     بخسارةٍ إن أغلق QQQ دون متوسّط 200 منذ الدخول. يُقرَّر بسعر 15:50 ويُنفَّذ 15:55.
  QQQ دون متوسّط 200 يوم ⇐ «مسارُ الزخم اليوميّ» (منطقةُ الضجيج، ‏Zarattini · Aziz · Barbon، 2024): أوّلُ كسرٍ صاعدٍ في علامات نصف الساعة من 10:00 إلى
     15:30 ⇐ TQQQ بما بقي من النقد، ويُباع 15:55؛ ووقفُ كارثةٍ −8٪ من سعر الشراء. والكسرُ الهابطُ أوّلاً ⇐ لا صفقةَ ذلك اليوم.
  وما قد تحتاجه دفعةُ الارتداد اليومَ لا يمسّه الزخم (الحسابُ النقديّ لا يشتري بثمنٍ لم يُسوَّ).

كيف اختيرت (2026-12-21): قِيست على QQQ 2016–2026 أربعةُ مخارج (المطبوعُ · عند هدفٍ · نصفٌ عند هدف · بلا وقفٍ حتى 15:55) وجهتان وثلاثةُ أحوال، فثبت الكسرُ
الصاعدُ المحمولُ إلى 15:55 والسعرُ دون متوسّط 200 في النصفين على QQQ وSPY، ولم يثبت الهابطُ ولا IWM. ولأنّ الحالَ اختيرت بعد النظر، كُتبت القاعدةُ هنا
وجُمّدت **قبل** قراءة العشر السابقة (2006–2016، ملفّا QQQ-old وSPY-old) — فهي امتحانُها على سوقٍ لم تُختَر عليه.
قبل 2016-12 لا أسعارَ محفوظةً لـTQQQ فيُبنى من حركة QQQ (ثلاثةُ أضعاف حركة اليوم من إغلاق الأمس). يُشغَّل على الخادم: ‏ibkr_measure engines_live.py
"""
import csv
import datetime as dt
import gzip
import os
from zoneinfo import ZoneInfo

import numpy as np

DIR, NY = os.environ.get("DATA", "/d"), ZoneInfo("America/New_York")
W, CUM, HALF, CAT, PX = (.1, .2, .3, .4), (.1, .3, .6, 1.0), 1e-4, .08, float(os.environ.get("PX", "54.19"))
PUB, NEW = "2024-05-10", "2016-12-28"


def load(sym):
    p, out = os.path.join(DIR, f"{sym}.csv.gz"), {}
    if not os.path.exists(p):
        return out
    with gzip.open(p, "rt") as f:
        for r in csv.DictReader(f):
            t = dt.datetime.fromtimestamp(int(r["t"]), dt.timezone.utc).astimezone(NY); m = t.hour * 60 + t.minute
            if 570 <= m < 960:
                out.setdefault(t.date().isoformat(), []).append((m, float(r["o"]), float(r["h"]), float(r["l"]), float(r["c"]), float(r["v"]), float(r["vwap"] or r["c"])))
    return {d: np.array(sorted(v)) for d, v in out.items() if len(v) >= 70}


def tstat(a):
    a = np.asarray(a, float); return a.mean() / (a.std(ddof=1) / np.sqrt(len(a))) if len(a) > 2 and a.std() > 0 else float("nan")


def fee(sh, v, mn=.35):
    """عمولةُ IBKR المتدرّجة: 0.0035$ للسهم، لا تقلّ عن الحدّ ولا تزيد على 1٪ من القيمة — ومعها رسومُ البورصة 0.0032$ للسهم."""
    return min(max(mn, .0035 * sh), .01 * v) + .0032 * sh if sh > 0 else 0.0


class Book:
    """شموعُ المؤشّر وصندوقِه الثلاثيّ (بأسعاره إن وُجدت وإلا من حركة المؤشّر) وما يُحسب منها قبل كلّ يوم."""

    def __init__(self, sym, fund=None):
        self.Q = {**load(sym + "-old"), **load(sym)}; self.F = load(fund) if fund else {}
        self.DS = sorted(self.Q); self.CL = np.array([self.Q[d][-1, 4] for d in self.DS]); n = len(self.DS)
        g, l = np.zeros(n), np.zeros(n)
        for i in range(1, n):
            ch = self.CL[i] - self.CL[i - 1]; g[i], l[i] = (g[i - 1] + max(ch, 0)) / 2, (l[i - 1] + max(-ch, 0)) / 2
        self.G, self.L = g, l; self.R2 = np.where(l > 0, 100 - 100 / (1 + g / np.where(l > 0, l, 1)), 100.0)
        self.H = [{int(m) + 5: abs(c / self.Q[d][0, 1] - 1) for m, c in zip(self.Q[d][:, 0], self.Q[d][:, 4])} for d in self.DS]
        self.below = [i >= 200 and self.CL[i - 1] < self.CL[i - 200:i].mean() for i in range(n)]
        self.REL = [None] + [self._rel(i) for i in range(1, n)]
        self.MT = {i: self.momentum(i) for i in range(15, n)}

    def _rel(self, i):
        """الصندوقُ في اليوم ‏i نسبةً إلى إغلاقه أمس: (الدقيقة، الافتتاح، الأدنى، الإغلاق)."""
        d, y = self.DS[i], self.DS[i - 1]
        if d in self.F and y in self.F:
            b, pc = self.F[d], self.F[y][-1, 4]; return np.column_stack([b[:, 0], b[:, 1] / pc, b[:, 3] / pc, b[:, 4] / pc])
        b, pc = self.Q[d], self.CL[i - 1]; f = lambda x: 1 + 3 * (x / pc - 1)          # noqa: E731
        return np.column_stack([b[:, 0], f(b[:, 1]), f(b[:, 3]), f(b[:, 4])])

    def at(self, i, m):
        b = self.REL[i]; k = np.where(b[:, 0] == m - 5)[0]; return float(b[k[0], 3]) if len(k) else None

    def momentum(self, i):
        """(عائدُ الصندوق بعد نصف الفارق، دقيقةُ القرار) لأوّل كسرٍ إن كان صاعداً — صفقةٌ واحدةٌ في اليوم."""
        B, E = self.Q[self.DS[i]], self.REL[i]; ko = {int(m) + 5: k for k, m in enumerate(B[:, 0])}; op, pc = B[0, 1], self.CL[i - 1]
        for m in range(600, 960, 30):
            k = ko.get(m); s = [self.H[x][m] for x in range(i - 14, i) if m in self.H[x]]
            if k is None or len(s) < 12:
                continue
            sg, p = float(np.mean(s)), B[k, 4]
            if p < min(op, pc) * (1 - sg):
                return None
            if p > max(op, pc) * (1 + sg):
                e = self.at(i, m + 5)
                if not e:
                    return None
                e *= 1 + HALF
                for b in E[E[:, 0] >= m + 5]:
                    if b[0] >= 955:
                        break
                    if b[2] <= e * (1 - CAT):
                        return min(e * (1 - CAT), b[1]) * (1 - 5 * HALF) / e - 1, m
                    if b[0] == 950:
                        return b[3] * (1 - HALF) / e - 1, m
                return E[-1, 3] * (1 - HALF) / e - 1, m
        return None

    def sim(self, b0, d0, d1="2099", mom="below", mn=.35):
        """حسابٌ واحدٌ بالمحرّكين: ‏mom = None · below · all — والأسهمُ صحيحةٌ بسعر اليوم ‏PX."""
        cash, v, n, last, cost, plan, broke, spent = float(b0), 0.0, 0, 0.0, 0.0, 0.0, False, 0.0; E, D, M, ds = [], [], [], []
        for i in range(205, len(self.DS)):
            if not d0 <= self.DS[i] < d1:
                continue
            pc = self.CL[i - 1]; q = self.Q[self.DS[i]]; k5 = np.where(q[:, 0] == 945)[0]; p50 = float(q[k5[0], 4]) if len(k5) else None; f55, fc = self.at(i, 955), float(self.REL[i][-1, 3])
            may = (n == 0 and not self.below[i] and self.R2[i - 1] < 25) or 0 < n < 4
            res = max(((cash + v) if n == 0 else plan) * W[n], PX * 1.02) if may else 0.0; t = self.MT.get(i)
            if mom and t and (mom == "all" or self.below[i]):
                k = int(max(0.0, cash - res) / (PX * 1.002))
                if k:
                    a = k * PX; pl = a * t[0] - fee(k, a, mn) - fee(k, a * (1 + t[0]), mn); cash += pl; M.append(pl)
            v55, vc = v * (f55 or fc), v * fc
            if p50 and f55:
                ch = p50 - pc; g, l = (self.G[i - 1] + max(ch, 0)) / 2, (self.L[i - 1] + max(-ch, 0)) / 2; r = 100.0 if l == 0 else 100 - 100 / (1 + g / l)
                up = p50 > (self.CL[i - 199:i].sum() + p50) / 200; broke = bool(n) and (broke or not up); x = v55 * (1 - HALF); net = x - fee(v55 / PX, x, mn) if n else 0.0
                if n and r > 70 and (broke or net > cost):
                    cash += net; D.append(net - cost); vc = 0.0; n, cost, spent, broke = 0, 0.0, 0.0, False
                elif (n == 0 and up and r < 25 and self.R2[i - 1] < 25) or (0 < n < 4 and p50 < last):
                    if n == 0:
                        plan, spent = cash + v55, 0.0
                    k = int((CUM[n] * plan - spent) / (PX * 1.002)); k = min(max(k, 1) if n == 0 else k, int((cash - .5) / (PX * 1.002)))
                    if k > 0:
                        a = k * PX * (1 + HALF); c = a + fee(k, a, mn); cash -= c; cost += c; spent += a; vc = (v55 + k * PX) * fc / f55
                    if n or k > 0:
                        n += 1; last = p50
            v = vc; E.append(cash + v); ds.append(self.DS[i])
        return np.array(E), D, M, ds


def say(name, b0, res):
    E, D, M, ds = res; r = np.diff(np.insert(E, 0, b0)) / np.insert(E, 0, b0)[:-1]; y = len(E) / 252; mo, yr = {}, {}
    for d, x in zip(ds, r):
        mo.setdefault(d[:7], []).append(x); yr.setdefault(d[:4], []).append(x)
    pr = lambda z: np.array([np.prod(1 + np.array(k)) - 1 for k in z.values()])          # noqa: E731
    m, a = pr(mo), pr(yr); w1, w2 = sum(p > 0 for p in D), sum(p > 0 for p in M); o1 = [E[min(i + 252, len(E) - 1)] / E[i] - 1 for i in range(0, len(E) - 252, 21)]
    print(f"  {name:26s} {b0:>6,.0f}$ → {E[-1]:>8,.0f}$ {(E[-1] / b0) ** (1 / y) * 100 - 100:+5.1f}% سنويّاً · أعمقُ هبوط {(E / np.maximum.accumulate(E) - 1).min() * 100:.0f}% · الارتداد {w1}/{len(D)} ({w1 / max(len(D), 1) * 100:.0f}%)"
          f" · الزخم {w2}/{len(M)} ({w2 / max(len(M), 1) * 100:.0f}%) · النجاحُ كلُّه {(w1 + w2) / max(len(D) + len(M), 1) * 100:.0f}% · أخضر: أشهر {np.mean(m > 0) * 100:.0f}% سنوات {np.sum(a > 0)}/{len(a)}"
          f" · بعد سنة: الوسيط {np.median(o1) * 100:+.0f}% والأسوأ {min(o1) * 100:+.0f}% · أسوأُ يوم {r.min() * 100:+.0f}% · آخرُ 12 شهراً {(np.prod(1 + r[-252:]) - 1) * 100:+.0f}%")
    return " ".join(f"{k}:{(np.prod(1 + np.array(v)) - 1) * 100:+.0f}%" for k, v in yr.items())


def f(a):
    a = np.asarray(a, float); return f"{len(a)} صفقة · نجاح {np.mean(a > 0) * 100:.1f}% · متوسّط {a.mean() * 100:+.3f}% · t {tstat(a):+.2f} · أسوأ {a.min() * 100:+.1f}%" if len(a) > 5 else f"{len(a)} صفقة"


if __name__ == "__main__":
    for sym, fund in (("QQQ", "TQQQ"), ("SPY", None)):
        b = Book(sym, fund); real = sum(1 for d in b.DS if d in b.F); print(f"══ {sym} · {len(b.DS)} يوماً من {b.DS[0]} إلى {b.DS[-1]} · أيّامٌ بأسعار الصندوق الحقيقيّة {real}")
        I = [i for i in b.MT if b.MT[i] and i >= 200]; S = lambda c: [b.MT[i][0] for i in I if c(i)]          # noqa: E731
        rng = np.random.default_rng(1)
        for era, c in (("العشرُ السابقة (لم تُختَر عليها)", lambda i: b.DS[i] < NEW), ("2016-12 إلى اليوم", lambda i: b.DS[i] >= NEW), ("بعد نشر القاعدة", lambda i: b.DS[i] >= PUB)):
            days = [i for i in range(200, len(b.DS)) if c(i) and b.below[i]]
            if not days:
                continue
            ms = [b.MT[i][1] for i in I if b.below[i]] or [600]; p = []
            for _ in range(3000):
                i, m = int(rng.choice(days)), int(rng.choice(ms)); x, z = b.at(i, m + 5), b.at(i, 955)
                if x and z:
                    p.append(z / x * (1 - 2 * HALF) - 1)
            print(f"  {era}: أيّامٌ دون المتوسّط {len(days)}\n     الكسرُ الصاعدُ دون متوسّط 200: {f(S(lambda i: c(i) and b.below[i]))}\n     الكسرُ الصاعدُ فوقه:          {f(S(lambda i: c(i) and not b.below[i]))}\n     نفسُ الساعات دونه بلا إشارة:  {f(p)}")
        if sym == "QQQ":
            for era, d0, d1 in (("العشرُ السابقة", "2000", NEW), ("2017-09 إلى اليوم", "2017-09-20", "2099")):
                if not any(d0 <= d < d1 for d in b.DS[205:]):
                    continue
                for b0 in (200, 866.7, 1000, 5000):
                    print(f"── {era} · {b0:,.0f}$"); say("الارتدادُ وحده", b0, b.sim(b0, d0, d1, None)); yr = say("محرّكٌ لكلّ حال", b0, b.sim(b0, d0, d1)); print("       سنةً بسنة:", yr); say("والزخمُ في كلّ حال", b0, b.sim(b0, d0, d1, "all"))
                say("محرّكٌ لكلّ حال · 1$ أدنى", 1000, b.sim(1000, d0, d1, mn=1.0)); say("محرّكٌ لكلّ حال · بلا عمولة", 200, b.sim(200, d0, d1, mn=0.0))

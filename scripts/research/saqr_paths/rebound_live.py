"""‏D1098 · «مسارُ الارتداد» بحاليه — كما يعمل في صقر: الإشارةُ من QQQ ثمّ SPY، والتنفيذُ أسهمٌ صحيحة من TQQQ أو UPRO، بعمولة IBKR، ومركزٌ واحدٌ في كلّ وقت.
يُقرَّر مرّةً في اليوم قبل الإغلاق بعشر دقائق ويُنفَّذ بعدها بخمس.

  هدوءٌ (سعرُ المؤشّر فوق متوسّط 200 يوم) — ‏TPS، ‏Connors & Alvarez، 2009: RSI(2) دون 25 يومين متتاليين ⇐ شراءٌ بعُشر النقد، ثمّ إلى 30٪ ثمّ 60٪ ثمّ كاملِه
     كلّما قُرئ المؤشّرُ دون قراءة الشراء السابق. والبيعُ كلُّه عند RSI(2) فوق 70 والمركزُ رابحٌ بعد العمولة — أو ولو بخسارةٍ إن نزل المؤشّرُ دون متوسّطه منذ الشراء.
  ذعرٌ (دون متوسّط 200 يوم): RSI(2) دون 10 ⇐ شراءٌ بنصف النقد مرّةً واحدة. والبيعُ في أوّل يومٍ يربح فيه المركزُ بعد العمولة، أو بعد عشر جلساتٍ بأيّ نتيجة.

كيف اختيرت (2026-12-21): كان المكانُ الثاني لـ«مسار الاختراق»، وجُمّد في ‏engines_live.py قبل قراءة 2006–2016 فسقط فيها (194 صفقة، −0.11٪ للصفقة، ‏t −0.4) فرُفض.
ثمّ قيس الارتدادُ بعد الهبوط الحادّ على الإغلاقات اليومية 2000–2026: موجبٌ في العصور الثلاثة على QQQ وSPY، وأقوى دون المتوسّط (سندُه المنشور: ‏Nagel 2012، عائدُ
الارتداد يكبر كلّما اشتدّ الضغط). وثُبّتت القاعدةُ ثمّ امتُحنت على عشرين مؤشّراً لم تُقَس عليها قطّ: 3,674 صفقةً دون المتوسّط، ‏+0.27٪ للصفقة، ‏t 3.9، موجبةٌ في كلّ
عصر. وهذا الملفُّ يعيد القياسَ بسعر القرار الحقيقيّ (15:50) من شموع IBKR. يُشغَّل على الخادم: ‏ibkr_measure rebound_live.py
قبل 2016-12 لا أسعارَ محفوظةً لـTQQQ، ولا لـUPRO في أيّ وقت — فتُبنى من حركة المؤشّر (ثلاثةُ أضعاف حركة اليوم ناقصاً 3٪ سنويّاً للتمويل والرسوم).
"""
import csv
import datetime as dt
import gzip
import os
from zoneinfo import ZoneInfo

import numpy as np

DIR, NY = os.environ.get("DATA", "/d"), ZoneInfo("America/New_York")
CUM, SIZE, LO, IN, OUT, MAX_AGE, N = (.1, .3, .6, 1.0), .5, 10, 25, 70, 10, 200
HALF, DRAG, SLACK = 1e-4, .03 / 252, 1.002
PRICE = {"QQQ": float(os.environ.get("PXQ", "54.19")), "SPY": float(os.environ.get("PXS", "123.10"))}


def load(sym):
    p, out = os.path.join(DIR, f"{sym}.csv.gz"), {}
    if not os.path.exists(p):
        return out
    with gzip.open(p, "rt") as f:
        for r in csv.DictReader(f):
            t = dt.datetime.fromtimestamp(int(r["t"]), dt.timezone.utc).astimezone(NY); m = t.hour * 60 + t.minute
            if 570 <= m < 960:
                out.setdefault(t.date().isoformat(), []).append((m, float(r["c"])))
    return {d: s for d, v in out.items() if (s := sorted(v))[-1][0] in (955, 775) and len(s) >= 35}      # الجلسةُ الكاملة أو المختصرة (13:00)


def marks(day):
    """(سعرُ القرار قبل الإغلاق بعشر، سعرُ التنفيذ قبله بخمس، الإغلاق)."""
    e, c = day[-1][0] + 5, dict(day); return c.get(e - 15), c.get(e - 10), day[-1][1]


def fee(sh, v, mn=.35):
    """عمولةُ IBKR المتدرّجة: 0.0035$ للسهم، لا تقلّ عن الحدّ ولا تزيد على 1٪ من القيمة — ومعها رسومُ البورصة 0.0032$ للسهم."""
    return min(max(mn, .0035 * sh), .01 * v) + .0032 * sh if sh > 0 else 0.0


class Index:
    """إغلاقاتُ المؤشّر وقراءةُ كلّ يومٍ عند القرار، وحركةُ صندوقه الثلاثيّ: من إغلاق أمس إلى التنفيذ، وإلى الإغلاق."""

    def __init__(self, sym, fund=None):
        q = {**load(sym + "-old"), **load(sym)}; F = load(fund) if fund else {}; self.sym, self.d = sym, sorted(q); self.real = 0
        self.c = np.array([q[x][-1][1] for x in self.d]); self.ix = {x: i for i, x in enumerate(self.d)}; n = len(self.d)
        g, l = np.zeros(n), np.zeros(n); self.r = np.full(n, np.nan); self.ry = np.full(n, np.nan); self.up = np.zeros(n, bool); self.p = np.zeros(n); self.f0 = np.ones(n); self.f1 = np.ones(n); self.f2 = np.ones(n)
        for i in range(1, n):
            ch = self.c[i] - self.c[i - 1]; g[i], l[i] = (g[i - 1] + max(ch, 0)) / 2, (l[i - 1] + max(-ch, 0)) / 2
            a, b, z = marks(q[self.d[i]]); a = a or z; b = b or z; y, d = self.d[i - 1], self.d[i]
            ch = a - self.c[i - 1]; gg, ll = (g[i - 1] + max(ch, 0)) / 2, (l[i - 1] + max(-ch, 0)) / 2
            self.p[i] = a; self.r[i] = 100.0 if ll == 0 else 100 - 100 / (1 + gg / ll); self.ry[i] = 100.0 if l[i - 1] == 0 else 100 - 100 / (1 + g[i - 1] / l[i - 1])
            if i >= N:
                self.up[i] = a > (self.c[i - N + 1:i].sum() + a) / N
            if d in F and y in F:
                fa, fb, fz = marks(F[d]); fy = F[y][-1][1]; self.f0[i], self.f1[i], self.f2[i] = (fa or fz) / fy, (fb or fz) / fy, fz / fy; self.real += 1
            else:
                h = lambda x: 1 + 3 * (x / self.c[i - 1] - 1) - DRAG                      # noqa: E731
                self.f0[i], self.f1[i], self.f2[i] = h(a), h(b), h(z)


def sim(b0, U, a, b, mn=.35, calm=True, panic=True):
    """حسابٌ واحدٌ بمركزٍ واحد. يعيد (القيمة، الصفقات، الأيّام)؛ والصفقةُ: (يومُ الشراء، يومُ البيع، المؤشّر، الحال، الربح، الكلفة، الجلسات، الدفعات)."""
    cash, pos, E, T, ds = float(b0), None, [], [], [x for x in U[0].d if a <= x < b]
    for x in ds:
        if pos:
            K, pr = U[pos["k"]], PRICE[U[pos["k"]].sym]; i = K.ix.get(x)
            if i is None:
                E.append(cash + pos["v"]); continue
            y = pos["v"]; v = y * K.f1[i]; pos["age"] += 1; sh = pos["sh"]; k = fee(sh, v, mn); net = v * (1 - HALF) - k; out = False
            if pos["mode"] == "calm":
                pos["broke"] |= not K.up[i]; out = K.r[i] > OUT and (pos["broke"] or net > pos["cost"])
            else:
                out = net > pos["cost"] or pos["age"] >= MAX_AGE
            if out:
                cash += net; T.append((pos["in"], x, K.sym, pos["mode"], net - pos["cost"], pos["cost"], pos["age"], pos["n"])); pos = None; E.append(cash); continue
            if pos["mode"] == "calm" and pos["n"] < 4 and K.p[i] < pos["last"]:
                px = v / sh; q = max(0, min(int((CUM[pos["n"]] * pos["plan"] - pos["spent"]) / (px * SLACK)), int((cash - .5) / (px * SLACK))))
                if q:
                    c = q * px * (1 + HALF); k = fee(q, c, mn); cash -= c + k; v += q * px; pos["sh"] += q; pos["cost"] += c + k; pos["spent"] += c
                pos["n"] += 1; pos["last"] = K.p[i]
            pos["v"] = v * K.f2[i] / K.f1[i]; E.append(cash + pos["v"]); continue
        for k, K in enumerate(U):
            i, pr = K.ix.get(x), PRICE[K.sym]
            if i is None or i < N + 5:
                continue
            if calm and K.up[i] and K.r[i] < IN and K.ry[i] < IN:
                md, q = "calm", max(1, int(CUM[0] * cash / (pr * SLACK)))
            elif panic and not K.up[i] and K.r[i] < LO:
                md, q = "panic", max(1, int(SIZE * cash / (pr * SLACK) + .5))
            else:
                continue
            q = min(q, int((cash - .5) / (pr * SLACK)))
            if q < 1:
                continue
            c = q * pr * (1 + HALF); z = fee(q, c, mn); pos = {"k": k, "mode": md, "sh": q, "v": q * pr * K.f2[i] / K.f1[i], "cost": c + z, "spent": c, "n": 1, "plan": cash, "last": K.p[i], "broke": False, "age": 0, "in": x}
            cash -= c + z; break
        E.append(cash + (pos["v"] if pos else 0))
    return np.array(E), T, ds


def tstat(a):
    a = np.asarray(a, float); return a.mean() / (a.std(ddof=1) / len(a) ** .5) if len(a) > 5 and a.std() > 0 else float("nan")


def say(nm, b0, res):
    E, T, ds = res; r = np.diff(np.insert(E, 0, b0)) / np.insert(E, 0, b0)[:-1]; y = len(E) / 252; mo, yr, by = {}, {}, {}
    for d, x in zip(ds, r):
        mo.setdefault(d[:7], []).append(x); yr.setdefault(d[:4], []).append(x)
    pr = lambda z: np.array([np.prod(1 + np.array(k)) - 1 for k in z.values()])          # noqa: E731
    M, Y = pr(mo), pr(yr); w = np.array([t[4] > 0 for t in T]); one = E[252:] / E[:-252] - 1 if len(E) > 260 else np.array([0.0])
    for t in T:
        by.setdefault(t[1][:4], []).append(t[4] > 0)
    s = lambda md: f"{sum(t[4] > 0 for t in T if t[3] == md)}/{sum(t[3] == md for t in T)}"          # noqa: E731
    print(f"  {nm:22s} {b0:>6,.0f}$ → {E[-1]:>8,.0f}$ {(E[-1] / b0) ** (1 / y) * 100 - 100:+5.1f}% سنويّاً · أعمقُ هبوط {(E / np.maximum.accumulate(E) - 1).min() * 100:.0f}% · نجاح {w.mean() * 100:.0f}% من {len(T)} (هدوء {s('calm')} · ذعر {s('panic')})"
          f" · أشهرٌ خضراء {np.mean(M > 0) * 100:.0f}% (من أشهر العمل {np.mean(M[abs(M) > 1e-9] > 0) * 100:.0f}%) · سنوات {sum(Y > 0)}/{len(Y)} أسوؤها {Y.min() * 100:+.0f}% · بعد سنة: الوسيط {np.median(one) * 100:+.0f}% والأسوأ {one.min() * 100:+.0f}% · أسوأُ يوم {r.min() * 100:+.0f}% · آخرُ 12 شهراً {(np.prod(1 + r[-252:]) - 1) * 100:+.0f}%")
    return " ".join(f"{k}:{v * 100:+.0f}%({sum(by.get(k, []))}/{len(by.get(k, []))})" for k, v in zip(yr, Y))


def edge(K, md, a, b):
    """الإشارةُ على المؤشّر نفسِه بلا رافعةٍ ولا عمولة: من سعر القرار إلى سعر القرار يومَ الخروج — ومعها حركةُ الأيّام نفسِها عدداً بلا إشارة."""
    R, H, i, n = [], [], N + 5, len(K.d)
    while i < n - 1:
        sig = (K.up[i] and K.r[i] < IN and K.ry[i] < IN) if md == "calm" else (not K.up[i] and K.r[i] < LO)
        if sig and a <= K.d[i] < b:
            j = i + 1
            while j < n - 1 and not (K.p[j] > K.p[i] or j - i >= MAX_AGE if md == "panic" else K.r[j] > OUT):
                j += 1
            R.append(K.p[j] / K.p[i] - 1); H.append(j - i); i = j
        i += 1
    if len(R) < 6:
        return f"{len(R)} صفقة"
    h = max(1, int(round(np.mean(H)))); S = [k for k in range(N + 5, n - h) if a <= K.d[k] < b and K.up[k] == (md == "calm")]; z = np.array([K.p[k + h] / K.p[k] - 1 for k in S])
    return f"{len(R)} صفقة · نجاح {np.mean(np.array(R) > 0) * 100:.0f}% · متوسّط {np.mean(R) * 100:+.2f}% · t {tstat(R):+.1f} · أسوأ {min(R) * 100:+.0f}% · {np.mean(H):.1f} جلسة · وبلا إشارة {z.mean() * 100:+.2f}%"


if __name__ == "__main__":
    U = [Index("QQQ", "TQQQ"), Index("SPY", "UPRO")]
    for K in U:
        print(f"══ {K.sym}: {len(K.d)} يوماً من {K.d[0]} إلى {K.d[-1]} · بأسعار الصندوق الحقيقيّة {K.real}")
        for nm, a, b in (("2006–2016", "2000", "2016-12-28"), ("2017–2026", "2016-12-28", "2099")):
            for md, mn in (("calm", "هدوء"), ("panic", "ذعر")):
                print(f"   {nm} · {mn}: {edge(K, md, a, b)}")
    for nm, a, b in (("العشرُ السابقة", "2000", "2016-12-28"), ("2017 إلى اليوم", "2017", "2099"), ("العشرون سنةً كلُّها", "2000", "2099")):
        if sum(a <= d < b for d in U[0].d[N + 5:]) < 60:
            continue                                                  # لا شموعَ لهذه السنوات في المجلّد
        print(f"── {nm}")
        for b0 in (200, 866.7, 1000, 5000):
            y = say("بالمؤشّرين", b0, sim(b0, U, a, b)); print("      سنةً بسنة (العائد والرابحةُ من الصفقات):", y)
        say("QQQ وحده", 866.7, sim(866.7, U[:1], a, b)); say("الهدوءُ وحده", 866.7, sim(866.7, U, a, b, panic=False)); say("الذعرُ وحده", 866.7, sim(866.7, U, a, b, calm=False)); say("1$ أدنى للعمولة", 866.7, sim(866.7, U, a, b, mn=1.0))

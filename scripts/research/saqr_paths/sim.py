"""محاكي الوسيط (المالك 2026-12-30: «لدي فكرة بانشاء محاكاة واقعية داخلية بحساب يحاكي الوسيط في المختبر يطبق الفكرة باختيار العقود وشراءها وبيعها
بطريقه تحاكي الواقع ولكن بزمن مختلف بحيث يبدأ من تاريخ الامس حتى الوقت الذي يحدده بزمن عكسي»).

- **السعر:** تداولُ العقد الفعليّ كلَّ دقيقتين (‏Yahoo Finance) — لا ثمنَ محسوب. وما لم يُتداول لا يُشترى ولا يُباع.
- **الزمن:** تمشي الجلساتُ من أمسِ إلى الوراء، وكلُّ جلسةٍ من افتتاحها إلى إغلاقها. والفكرةُ لا ترى إلا ما أُغلق من شموعٍ قبل لحظتها (‏Clock).
- **الحساب** (‏Desk): رصيدٌ نقديّ، وعمولةٌ على كلّ أمر، والشراءُ بالعرض والبيعُ بالطلب، والأمرُ محدَّدٌ يصل الشمعةَ التالية ويُلغى بعد خمس دقائق،
  ولا يُنفَّذ أكثرُ من عُشر ما تُداول في الشمعة، وثمنُ ما بِيع لا يُشترى به إلا في الجلسة التالية.
- **الخروج** بأوامرَ يعرفها الوسيط: هدفٌ محدَّد، ووقفٌ متحرّكٌ بدرجات، وبيعٌ عند الساعة.

الأسعارُ على قرص الخادم (‏TAPE، تجمعها كلَّ ليلةٍ scripts/ops/tape_get.py بشكلها) ولا تدخل المستودع، ولا يُكتب منها إلا النتائج.
"""
import datetime as dt
import gzip
import os
import re
from collections import defaultdict
from zoneinfo import ZoneInfo

import numpy as np

TAPE = os.environ.get("TAPE", "/tmp/tape")
NY = ZoneInfo("America/New_York")
FEE = 2.29                                                             # عمولةُ الأمر في الحساب الأساسيّ
WAIT, PART = 2, .10                                                    # شمعتان مهلةُ الأمر · ونصيبُنا من حجم الشمعة
FUNDS = ("SPY", "QQQ", "IWM")
NEAR, FAR = 9, 21                                                      # أبعدُ انتهاءٍ يُشترى للصندوقين وللشركات: الأرشيفُ يحوي درجاتِ ما قاربه السعرُ في هذه المدّة وحدَها،
#                                                                        وما قبلها لا يبقى منه إلا ما اقترب منه السعرُ لاحقاً — فيبدو رابحاً وهو اختيارٌ بما وقع بعده
NAME = re.compile(r"^([A-Z]+)(\d{6})([CP])(\d{8})$")


# نصفُ الفارق بين الطلب والعرض من ثمن العقد — وسيطُه في سجلّ الخادم داخل جلسة 2026-12-29 (‏sim_spread_probe)، لعقودٍ بـ0.30 إلى 2.60$ تُداول منها 500
HALF = {"SPY": .006, "QQQ": .007, "NVDA": .009, "IWM": .010, "AAPL": .011, "MSTR": .013, "INTC": .014, "TSLA": .015, "AVGO": .016, "META": .019, "AMZN": .023, "MU": .023,
        "NFLX": .024, "PLTR": .024, "HOOD": .029, "ORCL": .031, "GOOGL": .031, "SMCI": .041, "MSFT": .043, "AMD": .047, "COIN": .057, "TSM": .063}


def half(sym, px):
    return max(.005, HALF.get(sym, .04) * px)


class Book:
    """كلُّ الأسعار، مقسومةً على الجلسات: ‏[جلسة][شمعة] — والشمعةُ ‏k تُغلق عند ‏9:30 + 2(k+1) دقيقة."""

    def __init__(self, path=TAPE, only=None):
        """‏only: أسماءُ الأسهم المطلوبة وحدَها."""
        self.px, self.of = defaultdict(dict), defaultdict(list)
        for f in sorted(x for x in os.listdir(path) if x.endswith(".csv.gz")):
            end = None if f.startswith("stocks-") else dt.date.fromisoformat(f[:10])
            with gzip.open(os.path.join(path, f), "rt", encoding="utf-8") as h:
                for ln in h:
                    s, w, k, d, rest = ln.rstrip("\n").split(",", 4)
                    if only and s not in only:
                        continue
                    n = s if w == "S" else f"{s}{end:%y%m%d}{w}{round(float(k) * 1000):08d}"
                    if w != "S" and n not in self.px:
                        self.of[s].append((n, end, 1 if w == "C" else -1, float(k)))
                    self.px[n][dt.date.fromisoformat(d)] = self._grid(rest)
        self.days = sorted(self.px["SPY"])

    @staticmethod
    def _grid(rest):
        """سطرُ الأرشيف إلى شموع الجلسة ‏[195][الافتتاح، الأعلى، الأدنى، الإغلاق، الحجم]، وما لم يُتداول فارغ."""
        g = np.full((195, 5), np.nan)
        for x in rest.split():
            m, *p = x.split(":")
            g[(int(m) - 570) // 2] = [float(v) for v in p]
        return g

    def size(self, day):
        """شموعُ الجلسة: 195، أو 105 في اليوم القصير."""
        g = self.px["SPY"][day]
        return int(np.flatnonzero(~np.isnan(g[:, 3]))[-1]) + 1


class Clock:
    """ما يُرى الآن: ‏k شمعةً أُغلقت، ولا شيءَ بعدها."""

    def __init__(self, book, day):
        self.b, self.day, self.k, self.n = book, day, 0, book.size(day)
        i = book.days.index(day)
        self.was = book.days[i - 1] if i else None
        self.next = book.days[i + 1] if i + 1 < len(book.days) else None

    @property
    def hm(self):
        m = 570 + 2 * self.k
        return f"{m // 60:02d}:{m % 60:02d}"

    def bars(self, s, day=None):
        g = self.b.px.get(s, {}).get(day or self.day)
        return None if g is None else g if day and day < self.day else g[:self.k]

    def last(self, s, old=3):
        """آخرُ سعرٍ في آخر ‏old شموع — وإلا فلا سعر."""
        g = self.bars(s)
        if g is None:
            return None
        c = g[max(0, self.k - old):self.k, 3]
        c = c[~np.isnan(c)]
        return float(c[-1]) if len(c) else None

    def close(self, s):
        g = self.b.px.get(s, {}).get(self.was)
        if g is None:
            return None
        c = g[:, 3][~np.isnan(g[:, 3])]
        return float(c[-1]) if len(c) else None

    def volume(self, s):
        g = self.bars(s)
        return 0. if g is None else float(np.nansum(g[:, 4]))

    def alive(self, s, g, lo, hi):
        """عقودُ الرمز في الجهة، ينتهي بعد ‏lo إلى ‏hi يوماً: ‏(العقد، الانتهاء، الدرجة، سعرُه الآن، حجمُ يومه)."""
        hi = min(hi, NEAR if s in FUNDS else FAR)
        for n, e, w, k in self.b.of.get(s, ()):
            if w == g and lo <= (e - self.day).days <= hi and (p := self.last(n)):
                yield n, e, k, p, self.volume(n)


class Desk:
    """حسابُ الوسيط: نقدٌ وعقودٌ وأوامر."""

    def __init__(self, cash=250., fee=FEE):
        self.cash, self.due, self.fee = cash, [], fee
        self.busy, self.done, self.missed = None, [], 0                # ‏busy: جلسةُ بيع آخر صفقة
        self.start = cash

    def dawn(self, day=None):
        """افتتاحُ جلسة: ما بِيع قبلها صار نقداً يُشترى به."""
        self.cash += sum(x for d, x in self.due if not day or d < day)
        self.due = [(d, x) for d, x in self.due if day and d >= day]

    def play(self, c, name, lmt, qty, out, flip=None, days=0):
        """يُرسل الشراءُ عند ‏c.k، ثمّ يُدار الخروجُ إلى آخر الجلسة، أو إلى ‏days جلسةً بعدها. ‏out: ‏(steps, tgt, stop, at)."""
        sym = NAME.match(name)[1]
        g = c.b.px[name][c.day]
        got = None
        for k in range(c.k, min(c.k + WAIT, c.n)):                     # الشمعةُ التالية فما بعدها
            o, h, lo, cl, v = g[k]
            if np.isnan(cl) or v * PART < qty:
                continue
            ask = o + half(sym, o)                                     # أوّلُ تداولٍ بعد وصول الأمر، وفوقه نصفُ الفارق
            if ask > lmt + 1e-9:
                if lo + half(sym, lo) > lmt:
                    continue
                ask = lmt
            got = k, round(ask + .004, 2)
            break
        if not got or got[1] * 100 * qty + self.fee > self.cash + 1e-6:
            self.missed += 1
            return None
        k0, px = got
        self.cash -= px * 100 * qty + self.fee
        i, top = c.b.days.index(c.day), px
        run = [(d, c.b.px[name][d], c.b.size(d)) for d in c.b.days[i:i + 1 + days] if d in c.b.px[name]]
        d1, end, why = self._leave(run, len(run) <= days, sym, k0, px, out, flip)
        for j, (_, x, m) in enumerate(run):                            # أعلى ما بلغه في المدّة كلِّها، بِيع قبله أم بعده
            top = max(top, np.nanmax(x[k0 + 1 if j == 0 else 0:m, 1], initial=0.))
        back = end[1] * 100 * qty - (self.fee if end[1] > 0 else 0.)
        self.due.append((d1, back))
        self.busy = d1
        net = back - px * 100 * qty - self.fee
        t = {"day": c.day, "name": name, "in": hm(k0 + 1), "px": px, "left": d1, "out": hm(end[0] + 1), "sold": end[1], "why": why, "net": round(net, 2), "ret": net / (px * 100 * qty + self.fee),
             "peak": float(top) / px - 1, "qty": qty}
        self.done.append(t)
        return t

    @staticmethod
    def _leave(run, short, sym, k0, px, out, flip):
        """من الشمعة التالية للشراء إلى آخر المدّة — ‏(جلسةُ البيع، (شمعتُه، ثمنُه)، سببُه). ‏short: انتهت الأسعارُ قبل المدّة."""
        steps, tgt, stop, at = out
        lock, peak, seen = px * (1 - stop) if stop else None, px, px
        for q, (d, g, n) in enumerate(run):
            final = q == len(run) - 1
            last = min(int((int(at[:2]) * 60 + int(at[3:]) - 570) // 2), n - 3)
            for k in range(k0 + 1 if q == 0 else 0, n):
                o, h, lo, cl, v = g[k]
                if np.isnan(cl):
                    continue
                w = half(sym, cl)
                if lock is not None and lo - w <= lock:                # الوقف: أمرُ سوقٍ متى لُمس — بأوّل طلبٍ بعده، ودونه سنتٌ انزلاقاً
                    return d, (k, max(0., round(min(lock, o - w) - .01, 2))), "وقف" if lock < px else "حُفظ الربح"
                late = final and k >= last
                if late or (flip and q == 0 and flip(k)):              # يُقرَّر بما أُغلق قبل هذه الشمعة ويُباع بأوّل تداولٍ فيها
                    return d, (k, max(0., round(o - w - .004, 2))), ("نفدت الأسعار" if short else "الوقت") if late else "انقلب"
                if tgt and h - w >= px * (1 + tgt) and h > px * (1 + tgt):
                    return d, (k, round(px * (1 + tgt), 2)), "الهدف"
                seen, peak = cl, max(peak, cl - w)
                for up, keep, part in steps or ():
                    if peak >= px * (1 + up):
                        lock = max(lock or 0., px * (1 + max(keep, part * (peak / px - 1))))
        return run[-1][0], (run[-1][2] - 1, max(0., round(seen - half(sym, seen), 2))), "الإغلاق"


def hm(k):
    m = 570 + 2 * k
    return f"{m // 60:02d}:{m % 60:02d}"


# ══ جهةُ السوق — دوالُّ الخادم نفسُها على شموع يومها ══

def five(g, k):
    """شموعُ الخمس دقائق المكتملة من شموع الدقيقتين: كلُّ خمسٍ منها عشرُ دقائق، فتُجمع اثنتين ونصفاً على حدودها."""
    out = []
    for i in range(0, k * 2 // 5):
        a, b = i * 5 / 2, (i + 1) * 5 / 2
        x = g[int(a):int(np.ceil(b))]
        x = x[~np.isnan(x[:, 3])]
        if len(x):
            out.append(tuple(map(float, (x[0, 0], x[:, 1].max(), x[:, 2].min(), x[-1, 3], x[:, 4].sum()))))
    return out


def side_rows(book, day, MS):
    """قراءةُ الجهة كلَّ دقيقتين من 10:00 — ‏{k: (الجهة الثابتة، الميزان، الشركات فوق افتتاحها)}."""
    c, rows, out = Clock(book, day), [], {}
    names = [s for s in MS.firms() if s in book.px]
    prev = {s: c.close(s) for s in MS.FUNDS}
    for k in range(15, c.n):
        c.k = k
        S = []
        for s in MS.FUNDS:
            x = MS.signs(five(book.px[s][day], k), c.last(s), prev[s])
            S.append(sum(x.values()) if x else None)
        up = n = 0
        for s in names:
            g = book.px[s].get(day)
            p = c.last(s)
            if g is not None and p and not np.isnan(g[0, 0]):
                n, up = n + 1, up + (p > g[0, 0])
        if None in S:
            continue
        rows.append([c.hm, up, n, *S, MS.agreed(*S, up, n), 0])
        st = MS.steady(rows)
        out[k] = (st[0] if st else None, sum(S), up / max(n, 1))
    return out


# ══ المشي إلى الوراء ══

def walk(book, idea, until=None, cash=250., fresh=False):
    """من أمسِ إلى الوراء حتى ‏until: كلُّ جلسةٍ تُلعب من أوّلها إلى آخرها. ‏fresh: كلُّ جلسةٍ برصيدٍ جديد، وإلا فالرصيدُ يتبع زمنَه."""
    ds = [d for d in book.days[1:] if not until or d >= until]
    if fresh:
        T = []
        for d in reversed(ds):
            k = Desk(cash)
            idea(Clock(book, d), k)
            T += k.done
        return T
    k = Desk(cash)
    for d in ds:
        k.dawn(d)
        if not k.busy or k.busy < d:                                   # مركزٌ واحدٌ في المرّة
            idea(Clock(book, d), k)
    k.dawn()
    return k


def say(T, of=None):
    if not T:
        return "لا صفقات"
    r = np.array([t["ret"] for t in T])
    n = np.array([t["net"] for t in T])
    pk = np.array([t["peak"] for t in T])
    return f"{len(T)} صفقة" + (f" في {of} جلسة" if of else "") + f" · نجح {100 * (n > 0).mean():.0f}٪ · {n.mean():+.0f}$ للصفقة ({100 * r.mean():+.0f}٪) · المجموع {n.sum():+.0f}$ · بلغ ‎+30٪ منها {100 * (pk >= .3).mean():.0f}٪"

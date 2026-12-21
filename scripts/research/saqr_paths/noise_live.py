"""‏D1098 · زخمُ اليوم على QQQ كما يُتداول فعلاً: الإشارةُ من QQQ، والصعودُ بـTQQQ والهبوطُ بـSQQQ، بأسعارهما الحقيقيّة وعمولة IBKR لحسابٍ صغير.

القاعدةُ منشورةٌ ومجمَّدة (‏Zarattini · Aziz · Barbon، «Beat the Market»، مايو 2024) — لم يُضبط منها شيءٌ على بياناتنا:
  «منطقةُ الضجيج» عند كلّ نصف ساعة = متوسّطُ |السعر ÷ الافتتاح − 1| في الأيّام الأربعة عشر السابقة عند الساعة نفسِها؛
  الحدُّ الأعلى = الأكبرُ من (الافتتاح، إغلاق الأمس) × (1 + المنطقة)، والأدنى = الأصغرُ منهما × (1 − المنطقة)؛
  القرارُ كلَّ نصف ساعةٍ من 10:00 إلى 15:30: فوق الأعلى صعود، ودون الأدنى هبوط؛ والوقفُ للصعود الأكبرُ من (الحدّ الأعلى، VWAP) وللهبوط
  الأصغرُ من (الحدّ الأدنى، VWAP)؛ ولا مبيتَ — يُباع عند الإغلاق.
التنفيذُ متشائم: بسعر إغلاق شمعة الخمس دقائق التالية للقرار، ونصفُ الفارق جزءٌ من عشرة آلاف (سنتٌ على سعرٍ نحو 60–70$)، والعمولةُ 0.0035$ للسهم
بحدٍّ أدنى للأمر. والأسعارُ التاريخيّة معدَّلةٌ بالتجزئة (TQQQ بدولاراتٍ قليلةٍ في 2016 وSQQQ بآلافها) فالكلفةُ نسبةٌ من السعر لا سنتاتٌ منه، وعددُ
الأسهم للعمولة على سعرٍ اسميٍّ 65$.

يُشغَّل على الخادم حيث الشموع: ‏ibkr_measure noise_live.py (المجلّد ‎/d‎)، أو محلّيّاً بـDATA=مجلّد.
"""
import csv
import datetime as dt
import gzip
import os
from zoneinfo import ZoneInfo

import numpy as np

DIR = os.environ.get("DATA", "/d")
NY = ZoneInfo("America/New_York")
PUB = "2024-05-10"


def load(sym):
    out = {}
    with gzip.open(os.path.join(DIR, f"{sym}.csv.gz"), "rt") as f:
        for r in csv.DictReader(f):
            t = dt.datetime.fromtimestamp(int(r["t"]), dt.timezone.utc).astimezone(NY)
            m = t.hour * 60 + t.minute
            if 570 <= m < 960:
                out.setdefault(t.date().isoformat(), []).append((m, float(r["o"]), float(r["h"]), float(r["l"]), float(r["c"]), float(r["v"]), float(r["vwap"] or r["c"])))
    return {d: np.array(sorted(v)) for d, v in out.items() if len(v) >= 70}


def tstat(a):
    a = np.asarray(a, float)
    return a.mean() / (a.std(ddof=1) / np.sqrt(len(a))) if len(a) > 2 and a.std() > 0 else float("nan")


def decisions(Q, one=False):
    """لكلّ يوم: [(دقيقةُ الدخول، دقيقةُ الخروج، الجهة)] — القرارُ من QQQ وحده، بلا نظرٍ إلى ما بعده."""
    ds, hist, out = sorted(Q), {}, {}
    for i, d in enumerate(ds):
        B = Q[d]; k_of = {int(m) + 5: k for k, m in enumerate(B[:, 0])}; op = B[0, 1]
        cv, vv = np.cumsum(B[:, 6] * B[:, 5]), np.cumsum(B[:, 5]); vw = cv / np.maximum(vv, 1)
        if i > 14:
            pc = Q[ds[i - 1]][-1, 4]; pos, ent, tr = 0, 0, []
            for m in range(600, 960, 30):
                k = k_of.get(m)
                s = [hist[q][m] for q in ds[i - 14:i] if m in hist[q]]
                if k is None or len(s) < 12:
                    continue
                sg, p = float(np.mean(s)), B[k, 4]
                up, lo = max(op, pc) * (1 + sg), min(op, pc) * (1 - sg)
                if (pos > 0 and p < max(up, vw[k])) or (pos < 0 and p > min(lo, vw[k])):
                    tr.append((ent, m, pos)); pos = 0
                if pos == 0 and not (one and tr):
                    pos = 1 if p > up else -1 if p < lo else 0
                    ent = m
            if pos:
                tr.append((ent, 960, pos))
            out[d] = tr
        hist[d] = {m: abs(B[k, 4] / op - 1) for m, k in k_of.items()}
    return out


def legs(dec, L, S, late=1):
    """صفقاتُ كلّ يوم: [(عائدُ الصندوق المطلوب، عائدُ الصندوق المعاكس)] من سعر التنفيذ إلى سعر الخروج، قبل الكلفة."""
    out = {}
    for d in sorted(dec):
        if d not in L or d not in S:
            continue
        v = []
        for a, z, side in dec[d]:
            r = []
            for E in ((L[d], S[d]) if side > 0 else (S[d], L[d])):
                k = {int(m) + 5: i for i, m in enumerate(E[:, 0])}
                i, j = k.get(a), k.get(z)
                if i is None:
                    break
                i = min(i + late, len(E) - 1); j = len(E) - 1 if z == 960 or j is None else min(j + late, len(E) - 1)
                r.append(E[j, 4] / E[i, 4] - 1 if j > i else 0.0)
            if len(r) == 2:
                v.append(tuple(r))
        out[d] = v
    return out


def account(lg, bal0, minfee, half=1e-4, frac=1.0):
    """محفظةٌ تُعاد أرباحُها: كلُّ صفقةٍ بـ‏frac من الرصيد، ونصفُ الفارق ‏half عن كلّ جهة، والعمولةُ بحدّها الأدنى لكلّ أمر."""
    bal, D, R, n, fees = float(bal0), [], [], 0, 0.0
    for d in sorted(lg):
        b0 = bal
        for r, _ in lg[d]:
            x = bal * frac; f = 2 * max(minfee, 0.0035 * x / 65)
            bal += x * ((1 + r) * (1 - half) / (1 + half) - 1) - f; n += 1; fees += f
        D.append(d); R.append(bal / b0 - 1)
        if bal < bal0 * 0.1:
            break
    return np.array(D), np.array(R), bal, n, fees


def say(name, D, R, bal, n, fees, bal0):
    eq = np.cumprod(1 + R); dd = (eq / np.maximum.accumulate(eq) - 1).min(); y = len(R) / 252
    mo = {}
    for d, r in zip(D, R):
        mo[d[:7]] = mo.get(d[:7], 1.0) * (1 + r)
    m = np.array(list(mo.values())) - 1; q = [np.prod(1 + R[i:i + 63]) - 1 for i in range(0, len(R) - 63, 5)]
    a, b = R[D < PUB], R[D >= PUB]
    print(f"  {name:44s} {bal0:>6,.0f}$ → {bal:>9,.0f}$ · {(max(bal, 1) / bal0) ** (1 / y) * 100 - 100:+6.1f}% سنويّاً · t {tstat(R):+.2f} · قبل النشر t {tstat(a):+.2f} · بعده {b.mean() * 252 * 100:+.0f}% سنويّاً (t {tstat(b):+.2f})"
          f" · أعمقُ هبوط {dd * 100:.0f}% · أيّامٌ خضراء {np.mean(R[R != 0] > 0) * 100:.0f}% · أشهرٌ خضراء {np.mean(m > 0) * 100:.0f}% · أسوأُ شهر {m.min() * 100:+.0f}% وأفضلُه {m.max() * 100:+.0f}%"
          f" · ثلاثةُ أشهر: وسيط {np.median(q) * 100:+.0f}% أفضل {max(q) * 100:+.0f}% أسوأ {min(q) * 100:+.0f}% · صفقات {n} · عمولات {fees:,.0f}$")
    return D, R


if __name__ == "__main__":
    Q, L, S = load("QQQ"), load("TQQQ"), load("SQQQ")
    print(f"أيّام: QQQ {len(Q)} · TQQQ {len(L)} · SQQQ {len(S)} · {min(Q)} ← {max(Q)}")
    dec, one = decisions(Q), decisions(Q, one=True)
    act = [t for v in dec.values() for t in v]
    print(f"صفقاتٌ {len(act)} · صعودٌ {sum(t[2] > 0 for t in act)} وهبوطٌ {sum(t[2] < 0 for t in act)} · أيّامٌ فيها صفقة {np.mean([bool(v) for v in dec.values()]) * 100:.0f}% · وفي السنة الأخيرة {np.mean([bool(v) for d, v in dec.items() if d >= '2025-12-21']) * 100:.0f}%")
    lg, lg1 = legs(dec, L, S), legs(one, L, S)
    print("══ بأسعار TQQQ وSQQQ الحقيقيّة، المحفظةُ كلُّها في كلّ صفقة، والتنفيذُ متأخّرٌ خمسَ دقائق")
    for bal0 in (200, 500, 1000, 2000, 5000):
        for fee in (0.35, 1.0):
            say(f"كلُّ الإشارات · أدنى عمولة {fee:.2f}$", *account(lg, bal0, fee), bal0)
            say(f"صفقةٌ واحدةٌ في اليوم (حسابٌ نقديّ) · {fee:.2f}$", *account(lg1, bal0, fee), bal0)
    print("══ حساسيّة: 5,000$ وأدنى عمولة 0.35$")
    say("بلا تأخير", *account(legs(dec, L, S, 0), 5000, 0.35), 5000)
    say("متأخّرٌ عشرَ دقائق", *account(legs(dec, L, S, 2), 5000, 0.35), 5000)
    say("نصفُ الفارق ضعفان", *account(lg, 5000, 0.35, half=2e-4), 5000)
    say("نصفُ الفارق أربعةُ أضعاف", *account(lg, 5000, 0.35, half=4e-4), 5000)
    say("نصفُ المحفظة في الصفقة", *account(lg, 5000, 0.35, frac=0.5), 5000)
    say("الصعودُ وحده (TQQQ)", *account(legs({d: [t for t in v if t[2] > 0] for d, v in dec.items()}, L, S), 5000, 0.35), 5000)
    say("الهبوطُ وحده (SQQQ)", *account(legs({d: [t for t in v if t[2] < 0] for d, v in dec.items()}, L, S), 5000, 0.35), 5000)
    D, R, *_ = account(lg, 5000, 0.35)
    print("══ سنةً بسنة (5,000$ · 0.35$): " + " · ".join(f"{y} {(np.prod(1 + R[np.char.startswith(D.astype(str), y)]) - 1) * 100:+.0f}%" for y in sorted({d[:4] for d in D})))
    keys = [d for d in lg if lg[d]]; a = np.array([sum(r for r, _ in lg[d]) for d in keys]); b = np.array([sum(o for _, o in lg[d]) for d in keys])
    rng = np.random.default_rng(1); F = rng.random((5000, len(keys))) < 0.5; z = np.where(F, a, b).mean(1)
    print(f"══ وهمُ المصادفة: الأوقاتُ نفسُها بجهةٍ عشوائيّةٍ لكلّ يوم، 5,000 مرّة — القاعدة {a.mean() * 1e4:+.1f} جزءاً من عشرة آلاف في يوم الصفقة قبل الكلفة، والعشوائيُّ {z.mean() * 1e4:+.1f}"
          f" وأفضلُه {z.max() * 1e4:+.1f}؛ بلغت المصادفةُ القاعدةَ في {np.mean(z >= a.mean()) * 100:.2f}% من المرّات")
    say("الجهةُ المعاكسةُ دائماً", *account({d: [(o, r) for r, o in v] for d, v in lg.items()}, 5000, 0.35), 5000)

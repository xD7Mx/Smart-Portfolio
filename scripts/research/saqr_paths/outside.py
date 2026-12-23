"""فاحصُ طرق الوكلاء الخارجيّين — المالك 2026-12-23: «اعتمد هذه الطريقة… لنجعل الوكلاء الآخرين يساعدون بزوايا مختلفة… وأنت ترى النتيجة».

الوكيلُ يأخذ بياناتٍ تنتهي في 2025، ويعيد برنامجاً يطبع صفقاته. تُشغَّل على 2026 التي لم يرها، ثمّ تُعطى صفقاتُه لهذا الفاحص:
يقرأ لكلّ صفقةٍ سعرَ العرض يومَ الشراء وسعرَ الطلب يومَ البيع من أرشيف العقود الحقيقيّة، فلا يُؤخذ برقمٍ كتبه الوكيل.

    python outside.py judge FILE [رأسُ المال=200] [عمولةُ الأمر=2.29]
    python outside.py pack DIR [حتى=2025-12-31]         ملفّاتُ العقود الرخيصة لوكيلٍ جديد

سطرُ الصفقة: ‏date,sym,cp,exp,K,out — وout تاريخُ البيع أو عددُ الأيّام المسجَّلة، وفارغُه آخرُ يومٍ مسجَّلٍ قبل الانتهاء.
وما لم يُقرأ سعرُ خروجه يُعدّ وحدَه ولا يُحسب رابحاً ولا يُخفى.
"""
import csv
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import contracts as C  # noqa: E402

WEEK = 7


def trades(path):
    out = []
    for r in csv.reader(open(path, encoding="utf-8-sig")):
        r = [x.strip() for x in r]
        if len(r) < 5 or not r[0][:4].isdigit():
            continue
        out.append((C.num(r[0][:10]), r[1].upper(), r[2].upper()[:1] in "CK", C.num(r[3][:10]), round(float(r[4]), 2), r[5] if len(r) > 5 else ""))
    return out


def prices(T):
    """كلُّ ما سُجّل لعقود الصفقات: (الرمز، الجهة، الانتهاء، التنفيذ) ⇐ {اليوم: (طلب، عرض)}."""
    want = {(s, c, e, k) for _, s, c, e, k, _ in T}
    q = C.load(sorted({x[0] for x in want}), C.iso(min(t[0] for t in T)), C.iso(max(t[3] for t in T)))
    e_, k_ = np.array(sorted({x[2] for x in want})), np.array(sorted({x[3] for x in want}))
    z = np.isin(q["e"], e_) & np.isin(np.round(q["k"], 2), k_)
    book = {}
    for s, d, e, k, c, b, a in zip(*(q[x][z] for x in ("s", "d", "e", "k", "c", "b", "a"))):
        key = (q["syms"][s], bool(c), int(e), round(float(k), 2))
        if key in want:
            book.setdefault(key, {})[int(d)] = (float(b), float(a))
    return book, np.unique(q["d"])


def settle(T, fee):
    """لكلّ صفقةٍ حكمُها: (يومُ الشراء، يومُ البيع، ثمنُها بالدولار، ربحُها) — أو سببُ تعذّره."""
    book, days = prices(T)
    done, odd = [], {"لم يُسجَّل يومَ الشراء": 0, "لم يُقرأ خروجُه": 0}
    for d, s, c, e, k, out in T:
        h = book.get((s, c, e, k), {})
        if d not in h or h[d][1] <= 0:
            odd["لم يُسجَّل يومَ الشراء"] += 1
            continue
        if out.isdigit() and len(out) < 4:
            i = int(np.searchsorted(days, d)) + int(out)
            x = int(days[i]) if i < len(days) else None
        else:
            x = C.num(out[:10]) if out else max((y for y in h if d < y <= e), default=None)
        if x is None or x <= d or x not in h:
            odd["لم يُقرأ خروجُه"] += 1
            continue
        cost = 100 * h[d][1] + fee
        done.append((d, x, cost, 100 * h[x][0] - fee - cost))
    return sorted(done), odd


def grow(done, start):
    """من رأس المال بعقدٍ واحدٍ في كلّ مرّة، والمالُ يعود يومَ البيع: (النهاية، أدنى ما بلغته، ما دُخل، أسوأُ خسائرَ متتالية)."""
    cash, low, n, bad, run, open_ = start, start, 0, 0, 0, []
    for d, x, cost, pl in done:
        for y in [y for y in open_ if y[0] < d]:
            cash += y[1]
            open_.remove(y)
        if cash >= cost:
            cash -= cost
            open_.append((x, cost + pl))
            n += 1
            run = run + 1 if pl <= 0 else 0
            bad = max(bad, run)
        low = min(low, cash + sum(y[1] for y in open_))
    return cash + sum(y[1] for y in open_), low, n, bad


def judge(path, start=200.0, fee=2.29):
    T = trades(path)
    if not T:
        raise SystemExit("لا صفقةَ في الملفّ بالصيغة المطلوبة")
    done, odd = settle(T, fee)
    print(f"صفقات {len(T)} · حُكم على {len(done)} · " + " · ".join(f"{k} {v}" for k, v in odd.items()))
    if not done:
        return done, odd
    D = np.array(done, float)
    yr = np.array([C.iso(x)[:4] for x in D[:, 0]])
    for y in [*sorted(set(yr)), "الكلّ"]:
        z = D[yr == y] if y != "الكلّ" else D
        u, i = np.unique(z[:, 0], return_inverse=True)
        m = np.bincount(i, z[:, 3]) / np.bincount(i)
        t = m.mean() / m.std(ddof=1) * len(m) ** .5 if len(m) > 2 and m.std() > 0 else float("nan")
        w = max(1.0, (z[:, 1].max() - z[:, 0].min()) / WEEK)
        end, low, n, bad = grow([tuple(r) for r in z], start)
        rate = (end / start) ** (1 / w) - 1 if end > 0 else -1.0
        print(f"{y}: {len(z)} صفقة · نجاح {(z[:, 3] > 0).mean():.1%} · المتوسط {z[:, 3].mean():+.1f}$ (t {t:+.1f}) على {z[:, 2].mean():.0f}$ · من {start:.0f}$ إلى {end:,.0f}$ بـ{n} صفقة، "
              f"أي {rate:+.1%} في الأسبوع · أدنى {low:,.0f}$ · خسائر متتالية {bad}")
    return done, odd


def pack(to, until="2025-12-31", top=2.0, low=.2, wide=.15, ahead=10):
    """لكلّ رمزٍ ويومٍ وجهةٍ وأجلٍ (أسبوعان · شهر): أقربُ عقدٍ إلى السعر بدولارين فأقلّ، وما كان يُباع به في الأيّام المسجَّلة التالية."""
    os.makedirs(to, exist_ok=True)
    q = C.load(None, "2019-01-01", until)
    days, n = np.unique(q["d"]), 0
    with open(os.path.join(to, "contracts.txt"), "w", encoding="utf-8") as f:
        f.write("# المصدر: post-no-preference/options على DoltHub، برخصة CC BY-SA 4.0. ask ما تدفعه، وb1..b10 سعرُ بيع العقد نفسِه في الأيّام المسجَّلة التالية، والفارغ لم يُقرأ.\n")
        f.write("date,sym,S,cp,exp,K,bid,ask," + ",".join(f"b{i + 1}" for i in range(ahead)) + "\n")
        for si, s in enumerate(q["syms"]):
            z = q["s"] == si
            d, e, k, c, b, a = (q[x][z] for x in ("d", "e", "k", "c", "b", "a"))
            if not len(d):
                continue
            at = {(int(x), int(y), round(float(w), 2), bool(v)): (float(m), float(p)) for x, y, w, v, m, p in zip(d, e, k, c, b, a)}
            spot = {}
            for (x, y, w, v), (m, p) in at.items():                 # السعرُ من تعادل الكول والبوت عند أقرب تنفيذ
                o = at.get((x, y, w, not v))
                if v and o:
                    g = abs((m + p) / 2 - (o[0] + o[1]) / 2)
                    if g < spot.get((x, y), (9e9,))[0]:
                        spot[(x, y)] = (g, w + (m + p) / 2 - (o[0] + o[1]) / 2)
            best = {}
            for (x, y, w, v), (m, p) in at.items():
                t = y - x
                if not 5 <= t <= 35 or not low <= p <= top or m <= 0 or p - m > wide * (p + m) / 2 or (x, y) not in spot:
                    continue
                key, far = (x, v, t > 16), (w - spot[(x, y)][1]) * (1 if v else -1)
                if key not in best or far < best[key][0]:
                    best[key] = (far, y, w, m, p, spot[(x, y)][1])
            for (x, v, _), (_, y, w, m, p, S) in sorted(best.items()):
                i = int(np.searchsorted(days, x))
                r = [at.get((int(u), y, w, v)) if u <= y else None for u in days[i + 1:i + 1 + ahead]]
                f.write(f"{C.iso(x)},{s},{S:.2f},{'C' if v else 'P'},{C.iso(y)},{w:g},{m:g},{p:g}," + ",".join("" if u is None else f"{u[0]:g}" for u in r).rstrip(",") + "\n")
                n += 1
    print("سطور", n, "رموز", len(q["syms"]), "حتى", until)
    return n


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["judge"] and len(a) > 1:
        judge(a[1], *(float(x) for x in a[2:4]))
    elif a[:1] == ["pack"] and len(a) > 1:
        pack(a[1], *a[2:3])
    else:
        print(__doc__)

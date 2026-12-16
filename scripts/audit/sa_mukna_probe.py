#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها (المالك 2026-12-16 بفيديوهات المنافس الثلاثة — مؤشّرُ «الزخم» من مُكنى): طريقتُه على الأسهم السعودية كما شرحها —
اختراقُ خطّ الاتّجاه الهابط (حساسية 5) بإغلاق، والتفعيلُ باختراق قمّة شمعة الإشارة، والوقفُ آخرُ قاعٍ مؤكَّدٍ بإغلاقٍ دونه، والأهدافُ خطواتٌ
ثابتة يرفع كلٌّ منها الوقفَ إلى ما قبله — الشراءُ وحده (لا بيعَ على المكشوف) · 40 جلسةً أقصى · بعد الكلفة 0.255٪ لكلّ جهة.
«نجاحُه» عنده بلوغُ الهدف الأوّل — ونقيس معه العائدَ المحقَّق، ونقارن بدخولٍ عشوائيٍّ بالإدارة نفسِها في نصفي المدّة. لا يكتب شيئاً."""
import numpy as np



def pivots(h, l, N):
    n = len(h); ph = np.zeros(n, bool); pl = np.zeros(n, bool)
    for i in range(N, n - N):
        if h[i] == h[i - N:i + N + 1].max():
            ph[i] = True
        if l[i] == l[i - N:i + N + 1].min():
            pl[i] = True
    return ph, pl


def signals(o, h, l, c, N):
    """(بار الإشارة، الجهة +1/−1، الزناد، الوقف) — الخطُّ من آخر قمّتين (أو قاعين) مؤكَّدتين قبل الإشارة."""
    n = len(c); ph, pl = pivots(h, l, N)
    out = []
    hs, ls = [], []                                                   # القممُ والقيعانُ المؤكَّدة حتى الآن (البار، القيمة)
    for t in range(N + 1, n):
        k = t - N                                                     # يتأكّد المحورُ بعد N شمعة
        if ph[k]:
            hs.append(k)
        if pl[k]:
            ls.append(k)
        if len(hs) >= 2 and h[hs[-1]] < h[hs[-2]] and ls:
            p1, p2 = hs[-2], hs[-1]
            ln = lambda x: h[p1] + (h[p2] - h[p1]) * (x - p1) / (p2 - p1)
            if c[t] > ln(t) and c[t - 1] <= ln(t - 1):
                st = l[ls[-1]]
                if st < h[t]:
                    out.append((t, 1, h[t], st))
        if len(ls) >= 2 and l[ls[-1]] > l[ls[-2]] and hs:
            q1, q2 = ls[-2], ls[-1]
            ln2 = lambda x: l[q1] + (l[q2] - l[q1]) * (x - q1) / (q2 - q1)
            if c[t] < ln2(t) and c[t - 1] >= ln2(t - 1):
                st = h[hs[-1]]
                if st > l[t]:
                    out.append((t, -1, l[t], st))
    return out


def manage(o, h, l, c, j, side, entry, stop, step, last, opp=None, cost=0.0002):
    """من بار الدخول j حتى last: الأهدافُ خطواتٌ ثابتة، وكلُّ هدفٍ يرفع الوقف إلى ما قبله، والخروجُ بإغلاقٍ وراء الوقف أو بإشارةٍ معاكسة أو بالنهاية."""
    sa = step * entry; kmax = 0
    for t in range(j + 1, last + 1):
        fav = (h[t] - entry) if side > 0 else (entry - l[t])
        k = int(fav // sa) if fav > 0 else 0
        if k > kmax:
            kmax = k
            ts = entry + side * (kmax - 1) * sa
            stop = max(stop, ts) if side > 0 else min(stop, ts)
        if (side > 0 and c[t] < stop) or (side < 0 and c[t] > stop) or (opp is not None and opp(t)):
            return side * (c[t] - entry) / entry - 2 * cost, kmax, t
    return side * (c[last] - entry) / entry - 2 * cost, kmax, last


def run(o, h, l, c, N, step, K, horizon, keys=None, cost=0.0002, rnd=None):
    """الصفقاتُ بقواعد المنافس، ومعها دخولٌ عشوائيٌّ بالعدد نفسِه (والإدارةِ نفسِها: الوقفُ أدنى N شمعة قبل الدخول)."""
    sig = signals(o, h, l, c, N)
    opp_at = {}
    for t, s, _, _ in sig:
        opp_at.setdefault(t, set()).add(s)
    n = len(c); trades, busy = [], -1
    for t, side, trig, stop in sig:
        if t <= busy:
            continue
        j = None
        for u in range(t + 1, min(n, t + K + 1)):
            if (side > 0 and h[u] > trig) or (side < 0 and l[u] < trig):
                j = u; break
        if j is None:
            continue
        entry = max(o[j], trig) if side > 0 else min(o[j], trig)
        last = horizon(j)
        if last <= j:
            continue
        r, kmax, ex = manage(o, h, l, c, j, side, entry, stop, step, last, opp=lambda x, s=side: -s in opp_at.get(x, ()), cost=cost)
        trades.append((j, side, r, kmax)); busy = ex
    rand = []
    if rnd is not None and trades:
        for _ in range(len(trades) * 2):
            j = rnd.randrange(2 * N + 2, n - 2); side = rnd.choice((1, -1))
            last = horizon(j)
            if last <= j:
                continue
            entry = c[j]
            stop = l[j - 2 * N:j].min() if side > 0 else h[j - 2 * N:j].max()
            if (side > 0 and stop >= entry) or (side < 0 and stop <= entry):
                continue
            r, kmax, _ = manage(o, h, l, c, j, side, entry, stop, step, last, cost=cost)
            rand.append((j, side, r, kmax))
    return trades, rand

import asyncio
import math
import random
import sys

sys.path.insert(0, "/app")


COST = 0.00255
TOPN = 10


def sma(x, n):
    c = np.cumsum(np.insert(x, 0, 0.0)); out = np.full_like(x, np.nan)
    out[n - 1:] = (c[n:] - c[:-n]) / n
    return out


def rsi(c, n):
    d = np.diff(c, prepend=c[0]); up = np.where(d > 0, d, 0.0); dn = np.where(d < 0, -d, 0.0)
    au, ad = np.empty_like(c), np.empty_like(c); au[0], ad[0] = up[0], dn[0]
    for i in range(1, len(c)):
        au[i] = (au[i - 1] * (n - 1) + up[i]) / n; ad[i] = (ad[i - 1] * (n - 1) + dn[i]) / n
    return 100 - 100 / (1 + au / np.maximum(ad, 1e-12))


def stats(rets: list[float], per_year: int) -> tuple[float, float, float]:
    """(العائدُ السنويّ المركّب · أعمقُ تراجع · نسبةُ الفترات الرابحة)"""
    if not rets:
        return 0.0, 0.0, 0.0
    eq = np.cumprod([1 + r for r in rets]); peak = np.maximum.accumulate(eq)
    cagr = eq[-1] ** (per_year / len(rets)) - 1
    return float(cagr), float((1 - eq / peak).max()), float(np.mean([r > 0 for r in rets]))


async def main() -> None:
    from app.services import bars as B
    from app.services import tadawul_market as TM
    from app.services.market_data import market_service as M
    from app.services.usage_tracker import can_call, record
    rows, _, _ = TM.usable_rows()
    syms = sorted(rows or {})
    data = {}
    for s in syms:
        if not can_call("yahoo"):
            print("الحصّةُ نفدت — يتوقّف الجلب"); break
        record("yahoo")
        try:
            b = B.clean_daily(await asyncio.wait_for(M._yahoo()._fetch_chart_points(f"{s}.SR", "10y", "1d"), 30))
        except Exception:                                  # noqa: BLE001
            continue
        b = [x for x in b if x.get("close") and x.get("high") and x.get("low") and x.get("open")]
        if len(b) >= 300:
            data[s] = b
    days = sorted({x["date"][:10] for b in data.values() for x in b})
    D = {d: i for i, d in enumerate(days)}
    N, S = len(days), sorted(data)
    C = np.full((len(S), N), np.nan); V = np.full((len(S), N), np.nan); H = np.full((len(S), N), np.nan); L = np.full((len(S), N), np.nan)
    O = np.full((len(S), N), np.nan)
    for k, s in enumerate(S):
        for x in data[s]:
            j = D[x["date"][:10]]
            C[k, j], V[k, j], H[k, j], L[k, j], O[k, j] = x["close"], x.get("volume") or 0, x["high"], x["low"], x["open"]
    for k in range(len(S)):                                 # إغلاقٌ ناقصٌ ⇐ آخرُ إغلاق (السهمُ موقوفٌ ذلك اليوم)
        last = np.nan
        for j in range(N):
            if np.isnan(C[k, j]):
                C[k, j] = last
            else:
                last = C[k, j]
    mid = days[N // 2]
    print(f"الأسهم {len(S)} · المدّة {days[0]} ← {days[-1]} · النصفان عند {mid}")
    for step in (0.02, 0.03, 0.05):
        T, Z = [], []
        for k in range(len(S)):
            c = C[k]
            ok = ~np.isnan(c)
            if ok.sum() < 300:
                continue
            idx = np.flatnonzero(ok); i0 = idx[0]
            o_, h_, l_, c_ = (np.nan_to_num(a[k, i0:], nan=0.0) for a in (O, H, L, C))
            h_ = np.where(h_ > 0, h_, c_); l_ = np.where(l_ > 0, l_, c_); o_ = np.where(o_ > 0, o_, c_)
            tr, rd = run(o_, h_, l_, c_, 5, step, 5, lambda j, n=len(c_): min(n - 1, j + 40), cost=COST, rnd=random.Random(3))
            T += [(days[i0 + x[0]],) + x[1:] for x in tr if x[1] > 0]; Z += [(days[i0 + x[0]],) + x[1:] for x in rd if x[1] > 0]
        f = lambda xs, hh: [x[2] for x in xs if (x[0] < mid) == hh]
        m = lambda a: float(np.mean(a)) * 100 if a else 0.0
        a1, a2, z1, z2 = f(T, True), f(T, False), f(Z, True), f(Z, False)
        ok = a1 and a2 and m(a1) > 0 and m(a2) > 0 and m(a1) > m(z1) and m(a2) > m(z2)
        print(f"  الخطوة {step * 100:.0f}٪: n={len(T)} · بلغ الهدفَ الأوّل {100 * np.mean([x[3] >= 1 for x in T]) if T else 0:.0f}% (العشوائيّ {100 * np.mean([x[3] >= 1 for x in Z]) if Z else 0:.0f}%)"
              f" · متوسّط {m([x[2] for x in T]):+.2f}% · فوز {100 * np.mean([x[2] > 0 for x in T]) if T else 0:.0f}% · النصفان {m(a1):+.2f}% / {m(a2):+.2f}%"
              f" · العشوائيّ {m(z1):+.2f}% / {m(z2):+.2f}% · {'يجتاز' if ok else 'لا يجتاز'}")


asyncio.run(main())

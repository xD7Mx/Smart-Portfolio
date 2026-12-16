#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها (المالك 2026-12-16: «هل نستطيع تطبيقَ المسارات الثلاث لصقر السعوديّ بعد تجربتها عليه؟ — أقصد مساراتِ صقر الأمريكيّ»):
مساراتُ الأمريكيّ الثلاثة بنظيرها في الأسهم السعودية (لا عقودَ خياراتٍ للأسهم في «تداول»، ولا بيعَ على المكشوف للأفراد — فالشراءُ وحده):
١ التدفّقُ غيرُ الاعتياديّ ⇐ تداولٌ غيرُ اعتياديّ: حجمُ اليوم ≥ 3× متوسّط 20 جلسة بقيمةٍ ≥ 10 ملايين ريال والسهمُ صاعد، والسوقُ صاعد —
   جنيٌ +6٪ أو 5 جلسات (نظيرُ عقدٍ قصيرٍ بهدف)
٢ زخمُ الحجم: حجمٌ > 150٪ من متوسّط 20 في يومٍ صاعد والسوقُ صاعد — ‏+5٪/−5٪ أو 12 جلسة (نظيرُ ‏+50٪/−50٪ لعقدٍ 14 يوماً)
٣ قاعدةُ الاتّجاه: السوقُ صاعد (فوق متوسّطَي 20 و50) ⇐ سلّةُ السوق متساويةُ الأوزان 30 جلسة، ودخولٌ جديدٌ بعد 7 جلسات (نظيرُ صندوق المؤشّر 45 يوماً)
والمقارنة: دخولٌ عشوائيٌّ بالخروج نفسِه، في نصفي المدّة كلٌّ بذاته، بعد الكلفة 0.255٪ لكلّ جهة. لا يكتب شيئاً."""

import asyncio
import math
import random
import sys

sys.path.insert(0, "/app")
import numpy as np                                   # noqa: E402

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
    R1 = np.where(np.isnan(C[:, :-1]) | np.isnan(C[:, 1:]), 0.0, C[:, 1:] / np.where(C[:, :-1] > 0, C[:, :-1], np.nan) - 1)
    R1 = np.nan_to_num(np.clip(R1, -0.3, 0.3))
    ew = np.concatenate([[1.0], np.cumprod(1 + R1.mean(0))])
    e20, e50 = np.empty(N), np.empty(N)
    k20, k50 = 2 / 21, 2 / 51; e20[0] = e50[0] = ew[0]
    for i in range(1, N):
        e20[i] = e20[i - 1] + k20 * (ew[i] - e20[i - 1]); e50[i] = e50[i - 1] + k50 * (ew[i] - e50[i - 1])
    up = (ew > e20) & (e20 > e50)
    rnd = random.Random(11)

    def report(name, rr, zz):
        f = lambda xs, h: [r for d, r in xs if (d < mid) == h]
        a1, a2, z1, z2 = f(rr, True), f(rr, False), f(zz, True), f(zz, False)
        m = lambda xs: float(np.mean(xs)) * 100 if xs else 0.0
        ok = a1 and a2 and m(a1) > 0 and m(a2) > 0 and m(a1) > m(z1) and m(a2) > m(z2)
        print(f"  {name}: n={len(rr)} · متوسّط {m([r for _, r in rr]):+.2f}% · فوز {100 * np.mean([r > 0 for _, r in rr]) if rr else 0:.0f}%"
              f" · النصفان {m(a1):+.2f}% / {m(a2):+.2f}% · العشوائيّ {m(z1):+.2f}% / {m(z2):+.2f}% · {'يجتاز' if ok else 'لا يجتاز'}")

    def trade(k, i, tp, sl, hold):
        c = C[k]; e = c[i]
        for j in range(i + 1, min(N, i + hold + 1)):
            if np.isnan(c[j]):
                continue
            if sl is not None and L[k, j] <= e * (1 + sl):
                return min(O[k, j] if not np.isnan(O[k, j]) else e * (1 + sl), e * (1 + sl)) / e - 1 - 2 * COST
            if tp is not None and H[k, j] >= e * (1 + tp):
                return e * (1 + tp) / e - 1 - 2 * COST
            if j == i + hold:
                return c[j] / e - 1 - 2 * COST
        return None

    print("══ مساراتُ صقر الأمريكيّ على الأسهم السعودية (الشراءُ وحده · بعد الكلفة)")
    for name, sig, tp, sl, hold in (
        ("١ التداولُ غيرُ الاعتياديّ (نظيرُ التدفّق) · +6٪ أو 5 جلسات", "u3", 0.06, None, 5),
        ("   والسوقُ أيّاً كان", "u3any", 0.06, None, 5),
        ("٢ زخمُ الحجم · +5٪/−5٪ أو 12 جلسة", "v15", 0.05, -0.05, 12),
        ("   والسوقُ أيّاً كان", "v15any", 0.05, -0.05, 12)):
        rr, zz = [], []
        for k in range(len(S)):
            c, v = C[k], np.nan_to_num(V[k])
            if (~np.isnan(c)).sum() < 300:
                continue
            va = np.convolve(v, np.ones(20) / 20, "full")[:N]; va = np.concatenate([[np.nan], va[:-1]])   # متوسّطُ العشرين قبل اليوم
            busy, cnt = -1, 0
            for i in range(260, N - hold - 1):
                if i <= busy or np.isnan(c[i]) or np.isnan(c[i - 1]) or not va[i]:
                    continue
                upd = c[i] > c[i - 1]
                if sig.startswith("u3"):
                    s_ok = v[i] >= 3 * va[i] and c[i] * v[i] >= 1e7 and upd
                else:
                    s_ok = v[i] > 1.5 * va[i] and upd and c[i] * v[i] >= 3e6
                if not s_ok or (not sig.endswith("any") and not up[i]):
                    continue
                r = trade(k, i, tp, sl, hold)
                if r is not None:
                    rr.append((days[i], r)); busy = i + hold; cnt += 1
            pool = [i for i in range(260, N - hold - 1) if not np.isnan(c[i]) and (sig.endswith("any") or up[i])]
            for i in (rnd.sample(pool, min(len(pool), 2 * cnt)) if pool and cnt else []):
                r = trade(k, i, tp, sl, hold)
                if r is not None:
                    zz.append((days[i], r))
        report(name, rr, zz)
    # ٣ قاعدةُ الاتّجاه — سلّةُ السوق
    rr, zz, last = [], [], -10 ** 9
    for i in range(260, N - 31):
        if up[i] and i - last >= 7:
            rr.append((days[i], ew[i + 30] / ew[i] - 1 - 2 * COST)); last = i
    pool = list(range(260, N - 31))
    for i in rnd.sample(pool, min(len(pool), 2 * len(rr))):
        zz.append((days[i], ew[i + 30] / ew[i] - 1 - 2 * COST))
    report("٣ قاعدةُ الاتّجاه · سلّةُ السوق 30 جلسة والسوقُ صاعد", rr, zz)
    rr2 = []
    last = -10 ** 9
    for i in range(260, N - 31):
        if (ew[i] > np.mean(ew[i - 199:i + 1])) and i - last >= 7:
            rr2.append((days[i], ew[i + 30] / ew[i] - 1 - 2 * COST)); last = i
    report("   وفوق متوسّط 200 بدل 20 و50", rr2, zz)


asyncio.run(main())

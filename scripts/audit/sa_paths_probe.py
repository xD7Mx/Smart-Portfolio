#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها (المالك 2026-12-16: «طوّر صقرَ السعوديّ وأعطه المساراتِ الصحيحةَ الناجحة — السوقُ صعب، حتى الشركاتُ القويّة
لا تسلم من البيع، فيحتاج رصانةً في الترشيح»): مساراتٌ رصينةٌ على أسهم السوق الرئيسة (ياهو ‏.SR، عشرُ سنين، من حصّة اليوم).

أ) محافظُ شهرية (تُبنى أوّلَ كلِّ شهرٍ بإغلاق آخر يومٍ قبله، وتُمسك شهراً): أعلى عشرة أسهمٍ سائلةٍ بمعيار —
   الزخمُ 6 أشهر (بلا الأسبوع الأخير) · الزخمُ 12−1 · القربُ من قمّة السنة · أدنى تقلّب 60 يوماً · الاتّجاهُ الرصين (فوق متوسّطَي 50 و200
   ومرتّبٌ بالزخم) · الهادئُ الصاعد (أدنى تقلّبٍ ممّا فوق متوسّط 200) — بلا مرشّحٍ ومع «السوقُ فوق متوسّط 200» (وإلا نقد).
   المقارنة: المؤشّرُ متساوي الأوزان للأسهم السائلة نفسِها، ومحافظُ عشوائيةٌ من عشرة أسهم (200 سحبة) — الوسيطُ عتبةُ الحظّ.
ب) صفقاتٌ رصينة: تراجعٌ في اتّجاهٍ صاعد (فوق 200 · 50 فوق 200 · ‏RSI2 < 10) يُغلق فوق متوسّط 5 أو بعد 10 أيام ·
   اختراقُ قمّة 55 يوماً والسوقُ صاعد بوقفٍ متحرّكٍ 8٪ أو 40 يوماً — مقابل دخولٍ عشوائيٍّ في السهم نفسِه.
الكلفةُ 0.255٪ لكلّ جهة (العمولةُ وضريبتُها 0.155٪ وفارقٌ تقديريّ 0.10٪). والنصفان: قبل منتصف المدّة وبعده كلٌّ بذاته. لا يكتب شيئاً."""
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
    ew = np.concatenate([[1.0], np.cumprod(1 + R1.mean(0))])          # المؤشّرُ متساوي الأوزان
    ew200 = sma(ew, 200)
    # ── أ) المحافظُ الشهرية
    mstart = [j for j in range(260, N) if days[j][:7] != days[j - 1][:7]]
    rnd = random.Random(7)

    def pick(j: int, key: str) -> list[int]:
        """أعلى عشرةٍ بالمعيار عند إغلاق اليوم j−1 — من الأسهم السائلة (قيمةُ تداولٍ وسيطُها في 60 يوماً ≥ 5 ملايين ريال)."""
        i = j - 1
        liq = []
        for k in range(len(S)):
            c = C[k, max(0, i - 260):i + 1]
            if np.isnan(c).any() or len(c) < 255:
                continue
            tv = np.nanmedian((C[k, i - 59:i + 1] * V[k, i - 59:i + 1]))
            if not (tv >= 5e6):
                continue
            r = np.diff(np.log(c[-61:])); vol60 = float(np.std(r))
            m6 = c[-6] / c[-126] - 1; m12 = c[-21] / c[0] - 1; hi = c[-252:].max(); s50 = c[-50:].mean(); s200 = c[-200:].mean()
            liq.append((k, {"mom6": m6, "mom12_1": m12, "near_high": c[-1] / hi, "lowvol": -vol60,
                            "trend": m6 if (c[-1] > s50 > s200) else -9, "calm_up": -vol60 if c[-1] > s200 else -9}[key] if key != "rand" else 0.0))
        if key == "rand":
            return [k for k, _ in rnd.sample(liq, min(TOPN, len(liq)))]
        liq = [x for x in liq if x[1] > -9]
        liq.sort(key=lambda x: -x[1])
        return [k for k, _ in liq[:TOPN]]

    def month_ret(ks: list[int], j0: int, j1: int) -> float:
        if not ks:
            return 0.0
        r = [C[k, j1 - 1] / C[k, j0 - 1] - 1 for k in ks if C[k, j0 - 1] > 0 and not np.isnan(C[k, j1 - 1])]
        return float(np.mean(r)) - 2 * COST if r else 0.0

    print("══ أ) المحافظُ الشهرية (عشرةُ أسهم · شهرٌ إمساكاً · بعد الكلفة)")
    bench = [ew[mstart[t + 1]] / ew[mstart[t]] - 1 for t in range(len(mstart) - 1)]
    h = lambda xs: ([x for t, x in enumerate(xs) if days[mstart[t]] < mid], [x for t, x in enumerate(xs) if days[mstart[t]] >= mid])
    b1, b2 = h(bench)
    print(f"  المؤشّرُ متساوي الأوزان: سنويّ {stats(bench, 12)[0] * 100:+.1f}% · تراجع {stats(bench, 12)[1] * 100:.0f}% · النصفان {stats(b1, 12)[0] * 100:+.1f}% / {stats(b2, 12)[0] * 100:+.1f}%")
    rnd_runs = []
    for _ in range(60):
        rnd_runs.append([month_ret(pick(mstart[t], "rand"), mstart[t], mstart[t + 1]) for t in range(len(mstart) - 1)])
    rc = sorted(stats(r, 12)[0] for r in rnd_runs)
    print(f"  عشوائيٌّ (60 سحبة): وسيطُ السنويّ {rc[len(rc) // 2] * 100:+.1f}% · أعلى عُشر {rc[int(len(rc) * 0.9)] * 100:+.1f}%")
    for key in ("mom6", "mom12_1", "near_high", "lowvol", "trend", "calm_up"):
        for flt in ("any", "ew200"):
            xs = []
            for t in range(len(mstart) - 1):
                j0, j1 = mstart[t], mstart[t + 1]
                if flt == "ew200" and not (ew[j0 - 1] > ew200[j0 - 1]):
                    xs.append(0.0); continue
                xs.append(month_ret(pick(j0, key), j0, j1))
            a1, a2 = h(xs); s_, s1, s2 = stats(xs, 12), stats(a1, 12), stats(a2, 12)
            ex = [x - b for x, b in zip(xs, bench)]; e1, e2 = h(ex)
            t1 = np.mean(e1) / (np.std(e1, ddof=1) / math.sqrt(len(e1))) if len(e1) > 3 else 0
            t2 = np.mean(e2) / (np.std(e2, ddof=1) / math.sqrt(len(e2))) if len(e2) > 3 else 0
            print(f"  {key} · {flt}: سنويّ {s_[0] * 100:+.1f}% · تراجع {s_[1] * 100:.0f}% · أشهرٌ رابحة {s_[2] * 100:.0f}% · النصفان {s1[0] * 100:+.1f}% / {s2[0] * 100:+.1f}%"
                  f" · فوق المؤشّر شهرياً {np.mean(e1) * 100:+.2f}% (t={t1:.1f}) / {np.mean(e2) * 100:+.2f}% (t={t2:.1f})")
    # ── ب) الصفقاتُ الرصينة
    print("══ ب) الصفقات (بعد الكلفة · مقابل دخولٍ عشوائيٍّ في السهم نفسِه بضعف العدد)")
    out = {"rsi2_pullback": {"r": [], "z": []}, "breakout55_mkt": {"r": [], "z": []}}
    for k in range(len(S)):
        c, hh, ll, oo, vv = C[k], H[k], L[k], O[k], V[k]
        ok = ~np.isnan(c)
        if ok.sum() < 300:
            continue
        cc = np.where(ok, c, np.nan)
        s5, s50, s200 = sma(np.nan_to_num(cc), 5), sma(np.nan_to_num(cc), 50), sma(np.nan_to_num(cc), 200)
        r2 = rsi(np.nan_to_num(cc), 2)
        hi55 = np.array([np.nanmax(cc[max(0, i - 55):i]) if i > 55 else np.nan for i in range(N)])
        tv = np.nan_to_num(cc * vv)

        def exit_pull(i):
            for j in range(i + 1, min(N, i + 11)):
                if np.isnan(cc[j]):
                    continue
                if cc[j] > s5[j] or j == i + 10:
                    return cc[j] / cc[i] - 1 - 2 * COST, j
            return None, None

        def exit_trail(i):
            pk = cc[i]
            for j in range(i + 1, min(N, i + 41)):
                if np.isnan(cc[j]):
                    continue
                pk = max(pk, cc[j])
                if cc[j] <= pk * 0.92 or j == i + 40:
                    return cc[j] / cc[i] - 1 - 2 * COST, j
            return None, None
        for name, sig, fx in (("rsi2_pullback", lambda i: cc[i] > s200[i] and s50[i] > s200[i] and r2[i] < 10, exit_pull),
                              ("breakout55_mkt", lambda i: cc[i] >= hi55[i] and ew[i] > ew200[i], exit_trail)):
            busy = -1; idx = []
            for i in range(260, N - 41):
                if i <= busy or np.isnan(cc[i]) or tv[i] < 5e6:
                    continue
                if sig(i):
                    r, j = fx(i)
                    if r is not None:
                        out[name]["r"].append((days[i], r)); busy = j; idx.append(i)
            pool = [i for i in range(260, N - 41) if not np.isnan(cc[i]) and tv[i] >= 5e6]
            for i in (rnd.sample(pool, min(len(pool), 2 * len(idx))) if pool else []):
                r, _ = fx(i)
                if r is not None:
                    out[name]["z"].append((days[i], r))
    # ── ج) المتانة: شبكةُ الاختراق (20 · 55 · 120 · 250 يوماً) × الوقفُ المتحرّك (6 · 8 · 10 · 12٪) × أقصى الإمساك (20 · 40 · 60) × مرشّحُ السوق
    print("══ ج) متانةُ الاختراق — المتوسّطُ في النصفين مقابل العشوائيّ بالخروج نفسِه")
    grid = []
    from numpy.lib.stride_tricks import sliding_window_view as _sw
    HI = {}
    for nb in (20, 55, 120, 250):
        for k in range(len(S)):
            x = np.where(np.isnan(C[k]), -np.inf, C[k])
            h_ = np.full(N, np.inf)
            if N > nb:
                h_[nb:] = _sw(x, nb).max(axis=1)[:N - nb]
            HI[(nb, k)] = np.where(np.isfinite(h_), h_, np.inf)
    for nb in (20, 55, 120, 250):
        for tr in (0.06, 0.08, 0.10, 0.12):
            for mh in (20, 40, 60):
                for flt in ("mkt", "any"):
                    rr, zz = [], []
                    for k in range(len(S)):
                        cc = C[k]; tv = np.nan_to_num(cc * V[k])
                        if (~np.isnan(cc)).sum() < 300:
                            continue
                        hi = HI[(nb, k)]
                        def fx(i):
                            pk = cc[i]
                            for j in range(i + 1, min(N, i + mh + 1)):
                                if np.isnan(cc[j]):
                                    continue
                                pk = max(pk, cc[j])
                                if cc[j] <= pk * (1 - tr) or j == i + mh:
                                    return cc[j] / cc[i] - 1 - 2 * COST, j
                            return None, None
                        busy = -1; cnt = 0
                        for i in range(260, N - mh - 1):
                            if i <= busy or np.isnan(cc[i]) or tv[i] < 5e6 or not (cc[i] >= hi[i]) or (flt == "mkt" and not ew[i] > ew200[i]):
                                continue
                            r, j = fx(i)
                            if r is not None:
                                rr.append((days[i], r)); busy = j; cnt += 1
                        pool = [i for i in range(260, N - mh - 1) if not np.isnan(cc[i]) and tv[i] >= 5e6]
                        for i in (rnd.sample(pool, min(len(pool), 2 * cnt)) if pool and cnt else []):
                            r, _ = fx(i)
                            if r is not None:
                                zz.append((days[i], r))
                    f = lambda xs, h: [r for d, r in xs if (d < mid) == h]
                    a1, a2, z1, z2 = f(rr, True), f(rr, False), f(zz, True), f(zz, False)
                    if a1 and a2 and z1 and z2:
                        grid.append(((nb, tr, mh, flt), len(rr), np.mean(a1), np.mean(a2), np.mean(z1), np.mean(z2)))
    ok = [g for g in grid if g[2] > 0 and g[3] > 0 and g[2] > g[4] and g[3] > g[5]]
    print(f"  التركيبات {len(grid)} · رابحةٌ وفوق العشوائيّ في النصفين {len(ok)}")
    for g in sorted(grid, key=lambda g: -min(g[2] - g[4], g[3] - g[5]))[:16]:
        print(f"    {g[0]} · n={g[1]} · النصفان {g[2] * 100:+.2f}% / {g[3] * 100:+.2f}% · العشوائيّ {g[4] * 100:+.2f}% / {g[5] * 100:+.2f}%")
    for nb in (20, 55, 120, 250):
        sub = [g for g in grid if g[0][0] == nb]
        print(f"  اختراقُ {nb}: ناجحةٌ {sum(1 for g in sub if g in ok)} من {len(sub)}")
    for name, v in out.items():
        rr, zz = v["r"], v["z"]
        def m(xs, f):
            ys = [r for d, r in xs if f(d)]
            return (float(np.mean(ys)) if ys else 0.0, len(ys))
        a1, a2 = m(rr, lambda d: d < mid), m(rr, lambda d: d >= mid); z1, z2 = m(zz, lambda d: d < mid), m(zz, lambda d: d >= mid)
        print(f"  {name}: n={len(rr)} · متوسّط {np.mean([r for _, r in rr]) * 100 if rr else 0:+.2f}% · فوز {np.mean([r > 0 for _, r in rr]) * 100 if rr else 0:.0f}%"
              f" · النصفان {a1[0] * 100:+.2f}% ({a1[1]}) / {a2[0] * 100:+.2f}% ({a2[1]}) · العشوائيّ {z1[0] * 100:+.2f}% / {z2[0] * 100:+.2f}%")


asyncio.run(main())

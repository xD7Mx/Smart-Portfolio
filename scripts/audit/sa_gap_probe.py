#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها (المالك 2026-12-17: «أثناء العمل على صقر الأمريكيّ وتقويم المسارات وتطويرها لا تنسَ صقرَ السعوديّ إن كان هناك ما يناسبه»):
مسارُ الفجوة الأمريكيّ (‏D1077 · فجوةٌ هابطة ⇐ رهانٌ على الارتداد في اليوم نفسِه) على أسهم السوق الرئيسة السعوديّة — بالأسهم لا بالعقود:
الشراءُ عند الافتتاح والبيعُ عند الإغلاق (أو إغلاقِ اليوم التالي)، بكلفة 0.255٪ لكلّ جهة، للأسهم السائلة (وسيطُ قيمة التداول 60 يوماً ≥ 5 ملايين)،
مقابل الدخول نفسِه في كلّ الأيّام (العشوائيّ) — في النصفين؛ ومعه فجوةُ السوق كلِّه مقابل فجوة السهم وحده.
و(المالك 2026-12-17: «هل بالإمكان إيجادُ فرصٍ أسبوعيّةٍ أو أقلّ؟») صفقاتٌ تُمسك خمسَ جلساتٍ: قمّةُ السنة · قمّةُ 20 جلسة · الأسوأُ والأفضلُ أسبوعاً · نهايةُ الشهر. لا يكتب شيئاً."""
import asyncio
import sys

sys.path.insert(0, "/app")
import numpy as np                                   # noqa: E402

COST = 0.00255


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
    # ‏السيولة: وسيطُ قيمة التداول 60 يوماً قبل اليوم
    VAL = C * V
    from numpy.lib.stride_tricks import sliding_window_view as SW
    liq = np.zeros_like(C, dtype=bool)
    for k in range(len(S)):                                       # سهماً سهماً — نافذةٌ منزلقةٌ لا مصفوفةٌ ثلاثيّةٌ تملأ الذاكرة
        w = SW(VAL[k], 60)
        ok = (~np.isnan(w)).sum(axis=1) >= 40
        with np.errstate(all="ignore"):
            med = np.nanmedian(np.where(ok[:, None], w, np.nan), axis=1)
        liq[k, 60:] = (med[:-1] >= 5_000_000) & ok[:-1]
    gap = O[:, 1:] / C[:, :-1] - 1
    intra = C[:, 1:] / O[:, 1:] - 1 - 2 * COST
    nxt = np.full_like(intra, np.nan)
    nxt[:, :-1] = C[:, 2:] / O[:, 1:-1] - 1 - 2 * COST
    L1 = liq[:, 1:] & ~np.isnan(gap) & ~np.isnan(intra)
    mkt = np.nanmean(np.where(L1, gap, np.nan), axis=0)          # فجوةُ السوق: متوسّطُ فجوات الأسهم السائلة
    half = np.zeros_like(gap, dtype=bool); half[:, : (N - 1) // 2] = True
    print(f"أسهم {len(S)} · أيّام {N} · من {days[0]} إلى {days[-1]}")

    def show(name, sel, r):
        sel = sel & ~np.isnan(r)
        a, h1, h2 = r[sel], r[sel & half], r[sel & ~half]
        if a.size < 30:
            print(f"{name:44s} ن={a.size} — عيّنةٌ صغيرة"); return
        print(f"{name:44s} ن={a.size:6d} · {a.mean()*100:+6.2f}٪ ({h1.mean()*100:+5.2f}/{h2.mean()*100:+5.2f}) · رابحة {np.mean(a>0)*100:4.0f}٪")
    for lab, r in (("الافتتاح ⇐ الإغلاق", intra), ("الافتتاح ⇐ إغلاق الغد", nxt)):
        print(f"══ {lab}")
        show("كلُّ الأيّام (العشوائيّ)", L1, r)
        for g in (-0.01, -0.02, -0.03):
            show(f"فجوةُ السهم ≤ {g*100:.0f}٪", L1 & (gap <= g), r)
        M2 = np.broadcast_to(mkt, gap.shape)
        show("فجوةُ السهم ≤ −2٪ والسوقُ ≥ −0.5٪ (خاصّةٌ به)", L1 & (gap <= -0.02) & (M2 >= -0.005), r)
        show("فجوةُ السوق ≤ −1٪ (كلُّ السائلة)", L1 & (M2 <= -0.01), r)
        show("فجوةُ السهم ≥ +2٪ (المقابل)", L1 & (gap >= 0.02), r)

    # ══ ‏2026-12-17 (المالك: «السوقُ السعوديّ — هل بالإمكان إيجادُ فرصٍ أسبوعيّةٍ أو أقلّ؟»): صفقاتٌ تُمسك خمسَ جلساتٍ لا أكثر —
    # الإشارةُ بإغلاق اليوم، والدخولُ بافتتاح الغد، والخروجُ بإغلاق الجلسة الخامسة؛ مقابل الدخول نفسِه في كلّ الأيّام
    r5 = np.full_like(C, np.nan)
    r5[:, :-5] = C[:, 5:] / np.where(np.isnan(O[:, 1:-4]), np.nan, O[:, 1:-4]) - 1 - 2 * COST
    from numpy.lib.stride_tricks import sliding_window_view as SW2
    def prior_max(n):
        out = np.full_like(C, np.nan)
        for k in range(len(S)):
            w = SW2(C[k], n)
            with np.errstate(all="ignore"):
                m = np.nanmax(w, axis=1)
            out[k, n:] = m[:-1]
        return out
    H250, H20 = prior_max(250), prior_max(20)
    ret5 = np.full_like(C, np.nan); ret5[:, 5:] = C[:, 5:] / C[:, :-5] - 1
    with np.errstate(all="ignore"):
        lo10 = np.nanpercentile(np.where(liq, ret5, np.nan), 10, axis=0)
        hi90 = np.nanpercentile(np.where(liq, ret5, np.nan), 90, axis=0)
    halfN = np.zeros_like(C, dtype=bool); halfN[:, : N // 2] = True
    base = liq & ~np.isnan(r5)

    def show5(name, sel):
        sel = sel & base
        a, h1, h2 = r5[sel], r5[sel & halfN], r5[sel & ~halfN]
        if a.size < 30:
            print(f"{name:44s} ن={a.size} — عيّنةٌ صغيرة"); return
        print(f"{name:44s} ن={a.size:6d} · {a.mean()*100:+6.2f}٪ ({h1.mean()*100:+5.2f}/{h2.mean()*100:+5.2f}) · رابحة {np.mean(a>0)*100:4.0f}٪")
    print("══ خمسُ جلسات (أسبوع) — من افتتاح الغد إلى إغلاق الجلسة الخامسة")
    show5("كلُّ الأيّام (العشوائيّ)", np.ones_like(base))
    with np.errstate(invalid="ignore"):
        show5("قمّةُ السنة (إغلاقٌ ≥ أعلى 250 جلسة)", C >= H250)
        show5("قمّةُ 20 جلسة", C >= H20)
        show5("الأسوأُ أسبوعاً (العُشرُ الأدنى لعائد 5 جلسات)", ret5 <= lo10[None, :])
        show5("الأفضلُ أسبوعاً (العُشرُ الأعلى)", ret5 >= hi90[None, :])
    mon = np.array([d[:7] for d in days])
    last = np.zeros(N, dtype=bool); last[:-1] = mon[:-1] != mon[1:]
    show5("نهايةُ الشهر (آخرُ جلسةٍ فيه)", np.broadcast_to(last, C.shape))


asyncio.run(main())

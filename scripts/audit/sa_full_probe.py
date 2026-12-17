#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها (المالك 2026-12-17: «وسّع العشر سنوات… اعتمد فترةً للكاشف أكبر من عشر سنوات، مثلاً من بدايات السوق وحتى الآن —
نستطيع إيجادَ مساراتٍ قويّةٍ وناجحةٍ للسوق السعوديّ كما فعلنا للسوق الأمريكيّ»): أسهمُ السوق الرئيسة بكامل تاريخها المتاح (ياهو ‏.SR بمدى
‏max)، ونتائجُ الشركات المخزَّنة من «تداول» — بالأسهم، وبكلفة 0.255٪ لكلّ جهة، للسائلة (وسيطُ قيمة التداول 60 جلسة ≥ 5 ملايين):

  أ) الارتدادُ بعد فجوةٍ هابطة (‏−9.5٪ < الفجوة ≤ −2٪ · −3٪ · −4٪ · −5٪ — وما وراء ‏−9.5٪ إجراءٌ على الأسهم لا هبوط): الافتتاحُ ⇐ الإغلاق
     والافتتاحُ ⇐ إغلاقُ الغد، مقابل الدخول نفسِه في كلّ الأيّام — في النصفين وفي حقبتين (قبل 2017 وبعدها) وسنةً سنة، وللأعلى سيولةً (≥ 20 مليوناً)
  ب) مسارُ القمّة السنويّة المعتمد (‏H016) على التاريخ كلِّه: إغلاقٌ عند أعلى إغلاقٍ في 250 جلسة ⇐ الدخولُ بافتتاح الغد، ووقفٌ متحرّك 12٪ من أعلى
     إغلاق أو 40 جلسة — مقابل الدخول بالقاعدة نفسِها في أيّامٍ عشوائيّة
  ج) ما بعد إعلان النتائج: نموُّ صافي الربح عن الربع المماثل فوق 20٪ أو دون ‏−20٪ ⇐ من افتتاح الغد إلى إغلاق الجلسة 5 و10 و20 — مقابل العشوائيّ
لا يكتب شيئاً، ويحوّل بياناتِ كلّ سهمٍ إلى مصفوفاتٍ عند جلبها فلا تملأ الذاكرة.
"""
import asyncio
import bisect
import sys

sys.path.insert(0, "/app")
import numpy as np                                   # noqa: E402

COST = 0.00255


async def _daily(sym: str) -> list:
    """اليوميُّ بكامل التاريخ المتاح: ‏range=max يُرجع شموعاً أسبوعيّةً وشهريّةً لأكثر الأسهم (أوّلُ تشغيل: 59 سهماً و877 يوماً منذ 2017)،
    فيُطلب بفترةٍ صريحة ‏period1=0 · ‏period2=الآن بفاصلٍ يوميّ."""
    import time
    from datetime import datetime, timezone
    import httpx
    async with httpx.AsyncClient(timeout=30, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}) as c:
        for host in ("query1", "query2"):
            r = await c.get(f"https://{host}.finance.yahoo.com/v8/finance/chart/{sym}?period1=0&period2={int(time.time())}&interval=1d")
            res = (r.json().get("chart", {}).get("result") or [None])[0] if r.status_code == 200 else None
            if res:
                break
        else:
            return []
    if (res.get("meta") or {}).get("dataGranularity") != "1d":
        return []
    q = (res.get("indicators", {}).get("quote") or [{}])[0]
    out = []
    for i, t in enumerate(res.get("timestamp") or []):
        row = {k: (q.get(k) or [None] * (i + 1))[i] for k in ("open", "high", "low", "close", "volume")}
        if row["close"] is None:
            continue
        out.append({"date": datetime.fromtimestamp(t, tz=timezone.utc).date().isoformat(), **row})
    return out


async def main() -> None:
    from app.services import bars as B
    from app.services import tadawul_market as TM
    from app.services.market_data import market_service as M
    from app.services.usage_tracker import can_call, record
    rows, _, _ = TM.usable_rows()
    syms = sorted(rows or {})
    raw = {}
    for s in syms:
        if not can_call("yahoo"):
            print("الحصّةُ نفدت — يتوقّف الجلب"); break
        record("yahoo")
        try:
            b = B.clean_daily(await asyncio.wait_for(_daily(f"{s}.SR"), 40))
        except Exception:                                  # noqa: BLE001
            continue
        b = [x for x in b if x.get("close") and x.get("high") and x.get("low") and x.get("open")]
        if len(b) >= 300:
            raw[s] = ([x["date"][:10] for x in b], np.array([[x["open"], x["high"], x["low"], x["close"], x.get("volume") or 0] for x in b], dtype=np.float64))
    days = sorted({d for ds, _ in raw.values() for d in ds})
    Di = {d: i for i, d in enumerate(days)}
    N, S = len(days), sorted(raw)
    O, H, L, C, V = (np.full((len(S), N), np.nan, dtype=np.float32) for _ in range(5))
    for k, s in enumerate(S):
        ds, a = raw.pop(s)
        idx = np.array([Di[d] for d in ds])
        O[k, idx], H[k, idx], L[k, idx], C[k, idx], V[k, idx] = a[:, 0], a[:, 1], a[:, 2], a[:, 3], a[:, 4]
    first = {s: days[int(np.argmax(~np.isnan(C[k])))] for k, s in enumerate(S)}
    print(f"أسهم {len(S)} من {len(syms)} · أيّام {N} · من {days[0]} إلى {days[-1]} · أقدمُ عشرة: {sorted(first.values())[:10]}")
    print("   الأسهمُ بحسب سنة البداية: " + " · ".join(f"{y}:{n}" for y, n in sorted(__import__('collections').Counter(v[:4] for v in first.values()).items())))
    from numpy.lib.stride_tricks import sliding_window_view as SW
    VAL = (C.astype(np.float64) * V)
    med = np.full((len(S), N), np.nan)
    for k in range(len(S)):
        w = SW(VAL[k], 60)
        ok = (~np.isnan(w)).sum(axis=1) >= 40
        with np.errstate(all="ignore"):
            m = np.nanmedian(np.where(ok[:, None], w, np.nan), axis=1)
        med[k, 60:] = np.where(ok[:-1], m[:-1], np.nan)
    liq, liq20 = med >= 5e6, med >= 20e6
    era = np.array([d < "2017-01-01" for d in days])
    mid = N // 2

    def stat(r, sel, name):
        sel = sel & ~np.isnan(r)
        a = r[sel]
        if a.size < 30:
            print(f"   {name:46s} ن={a.size} — عيّنةٌ صغيرة"); return
        cols = np.where(sel)[1] if sel.ndim == 2 else np.where(sel)[0]
        h1, h2 = a[cols < mid], a[cols >= mid]
        e1, e2 = a[era[cols]], a[~era[cols]]
        f = lambda x: f"{x.mean()*100:+5.2f}" if x.size >= 20 else "  —  "
        print(f"   {name:46s} ن={a.size:6d} · {a.mean()*100:+6.2f}٪ · النصفان {f(h1)}/{f(h2)} · قبل 2017/بعدها {f(e1)}/{f(e2)} · رابحة {np.mean(a>0)*100:3.0f}٪")

    # أ) الفجوة
    gap = np.full_like(C, np.nan); gap[:, 1:] = O[:, 1:] / C[:, :-1] - 1
    intra = C / O - 1 - 2 * COST
    nxt = np.full_like(C, np.nan); nxt[:, :-1] = C[:, 1:] / O[:, :-1] - 1 - 2 * COST
    for lab, r in (("الافتتاح ⇐ الإغلاق", intra), ("الافتتاح ⇐ إغلاق الغد", nxt)):
        print(f"══ أ) الفجوة الهابطة · {lab}")
        stat(r, liq & ~np.isnan(gap), "كلُّ الأيّام (العشوائيّ)")
        for g in (-0.02, -0.03, -0.04, -0.05):
            stat(r, liq & (gap <= g) & (gap > -0.095), f"فجوةٌ ≤ {g*100:.0f}٪")
        stat(r, liq20 & (gap <= -0.03) & (gap > -0.095), "فجوةٌ ≤ −3٪ · الأعلى سيولةً (≥ 20 مليوناً)")
    print("   سنةً سنة (فجوةٌ ≤ −3٪ · إلى إغلاق الغد):")
    yrs = np.array([int(d[:4]) for d in days])
    sel = liq & (gap <= -0.03) & (gap > -0.095) & ~np.isnan(nxt)
    rr, cc = nxt[sel], np.where(sel)[1]
    line = []
    for y in sorted(set(yrs[cc])):
        a = rr[yrs[cc] == y]
        line.append(f"{y}:{a.mean()*100:+.1f}({a.size})")
    print("   " + " · ".join(line))

    # ب) القمّة السنويّة على التاريخ كلِّه
    def walk(k, j):
        """دخولٌ بافتتاح j+1، وقفٌ متحرّك 12٪ من أعلى إغلاق أو 40 جلسة — عائدُ الصفقة."""
        if j + 1 >= N or np.isnan(O[k, j + 1]):
            return np.nan
        e, pk = O[k, j + 1], O[k, j + 1]
        for t in range(j + 1, min(j + 41, N)):
            c = C[k, t]
            if np.isnan(c):
                continue
            pk = max(pk, c)
            if c <= pk * 0.88 or t == min(j + 40, N - 1):
                return c / e - 1 - 2 * COST
        return np.nan
    H250 = np.full_like(C, np.nan)
    for k in range(len(S)):
        w = SW(C[k], 250)
        with np.errstate(all="ignore"):
            m = np.nanmax(w, axis=1)
        H250[k, 250:] = m[:-1]
    with np.errstate(invalid="ignore"):
        sig = liq & (C >= H250)
    ks, js = np.where(sig)
    hr = np.array([walk(k, j) for k, j in zip(ks, js)])
    rng = np.random.default_rng(7)
    lk, lj = np.where(liq & ~np.isnan(C))
    pick = rng.choice(len(lk), size=min(20000, len(lk)), replace=False)
    rr_ = np.array([walk(lk[i], lj[i]) for i in pick])
    print("══ ب) مسارُ القمّة السنويّة (‏H016) على التاريخ كلِّه")
    for name, r, jj in (("القمّةُ السنويّة", hr, js), ("أيّامٌ عشوائيّة بالقاعدة نفسِها", rr_, lj[pick])):
        ok = ~np.isnan(r)
        a, c_ = r[ok], jj[ok]
        print(f"   {name:46s} ن={a.size:6d} · {a.mean()*100:+6.2f}٪ · النصفان {a[c_ < mid].mean()*100:+5.2f}/{a[c_ >= mid].mean()*100:+5.2f}"
              f" · قبل 2017/بعدها {a[era[c_]].mean()*100:+5.2f}/{a[~era[c_]].mean()*100:+5.2f} · رابحة {np.mean(a>0)*100:3.0f}٪")

    # ج) ما بعد النتائج
    from app.services import earnings_results as ER
    ev = []
    for k, s in enumerate(S):
        for x in ER.sa(s) or []:
            j = Di.get(x["d"])
            if j is None:                                         # إعلانٌ في عطلة ⇐ آخرُ جلسةٍ قبله
                i = bisect.bisect_right(days, x["d"])
                j = i - 1 if 0 < i < N else None
            if j is None or x.get("ch") is None:
                continue
            ev.append((k, j, float(x["ch"])))
    print(f"══ ج) ما بعد إعلان النتائج — أحداث {len(ev)}" + (f" · من {days[min(e[1] for e in ev)]} إلى {days[max(e[1] for e in ev)]}" if ev else ""))
    for h in (5, 10, 20):
        def ret(k, j):
            if j + 1 + h >= N or np.isnan(O[k, j + 1]) or np.isnan(C[k, j + h]):
                return np.nan
            return C[k, j + h] / O[k, j + 1] - 1 - 2 * COST
        up = np.array([ret(k, j) for k, j, ch in ev if ch > 20])
        dn = np.array([ret(k, j) for k, j, ch in ev if ch < -20])
        base = np.array([ret(lk[i], lj[i]) for i in pick[:5000]])
        f = lambda a: f"{np.nanmean(a)*100:+5.2f}٪ (ن={np.sum(~np.isnan(a))})"
        print(f"   {h:2d} جلسة: نموٌّ > 20٪ {f(up)} · هبوطٌ < −20٪ {f(dn)} · العشوائيّ {f(base)}")


asyncio.run(main())

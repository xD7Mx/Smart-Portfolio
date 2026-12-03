"""‏D902 — جدولان في التقرير اليوميّ لم يجدهما المالكُ عند المنافسين (بأمره 2026-12-03): «أفضلُ أسهم التوزيعات المنتظمة حتى تاريخ اليوم»
و«التملّكُ الأجنبيّ بالقيمة وبالنسبة حتى تاريخ إصدار التقرير» — من «تداول» الرسمية وحدها:

  · التوزيعات: جدولُ ‎`companyDividends`‎ في صفحة كلّ شركة (آخرُ خمسة توزيعاتٍ بالأحقّية والمبلغ — ‏tadawul_dividends · D444).
  · الملكيةُ الأجنبية: نداءُ ‎`foreginOwnerShip`‎ في صفحة الشركة نفسِها (الفعليةُ وحدُّها وتاريخُ تحديثها — ‏tadawul_ownership · D708)؛
    والقيمةُ = النسبةُ الفعلية × القيمةِ السوقية (الأسهمُ المصدرةُ اليوم من ملفّ الشركة في «تداول» — وإلّا المتحقَّقُ منها من الإفصاح —
    × إغلاقُ اليوم · ‏D904).
  يُقرآن معاً كلَّ يوم تداولٍ بعد الإغلاق وقبل كتابة التقرير (‏refresh_all · 15:14): صفحةٌ واحدةٌ لكلّ شركةٍ ونداءٌ صغيرٌ للملكية فوقها.
  ولا تُقرأ في مسحة التقييم: ملفُّها من المحرّكات المجمَّدة (‏D635)، والمسحةُ بعد ساعتين تجد التوزيعاتِ في مخزنها فلا تطلب الصفحةَ ثانية.

لا يُحسب ما لا مصدرَ له: شركةٌ بلا جدولٍ رسميٍّ أو بلا قراءةٍ حديثةٍ أو بلا قيمةٍ سوقيةٍ متحقَّقٍ منها تغيب من ترتيبها ولا تُقرَّب؛ والصناديقُ
(الريت والمؤشّرات) أوراقٌ لا أسهمُ شركات. والانتظامُ حكمٌ صارم: من انقطع أو خفّض توزيعَه أكثرَ من العُشر خرج من الجدول ولو علا عائدُه.
والعائدُ لا يُحسب على أساسين (‏D904): توزيعاتُ ما قبل المنحة أو التجزئة على سعر ما بعدها تضاعف العائدَ — فمن جرى على رأس ماله حدثٌ
نافذٌ منذ أوّل توزيعٍ محسوبٍ يغيب حتى تكتمل سنتُه بعده، ويُذكر سببُه في المخرَج.
"""
from __future__ import annotations

import asyncio
from collections import Counter
from datetime import date, timedelta

FUND_SECTORS = frozenset({"الصناديق العقارية المتداولة", "صناديق المؤشرات المتداولة"})
FREQ_AR = {4: "ربعي", 2: "نصفي", 1: "سنوي"}          # كلمةٌ واحدةٌ لا تنكسر في عمود الورقة
# الانتظامُ بالسنة لا بتساوي الفواصل (قِيس على الخادم 2026-12-03: بفواصلَ متساويةٍ للنصفيّ انتظم 14 من 216 — والمرحليُّ في أغسطس
# والنهائيُّ بعد الجمعية في أبريل يتباعدان 120 و245 يوماً وهما منتظمان):
#   (الدورية · عددُ الصفوف · مدى آخرها من أوّلها بالأيام · كلُّ فاصلٍ بين اثنين · أقصى ما يمضي على آخرها)
RULES = ((4, 4, (220, 330), (45, 135), 125),       # ربعيٌّ: أربعةٌ في نحو ثلاثة أرباع سنة
         (2, 3, (300, 430), (60, 300), 300),       # نصفيٌّ: ثلاثةٌ في نحو سنة — اثنان كلَّ سنة
         (1, 3, (660, 800), (300, 430), 430))      # سنويٌّ: ثلاثُ سنواتٍ متتالية
MAX_CUT = 0.10            # خفضٌ يزيد عن العُشر بين توزيعين متتاليين يُسقط الانتظام
MAX_YIELD = 20.0          # عائدٌ فوقه خطأُ وحدةٍ أو منحةٌ لم تُعدَّل — لا يُرتَّب
CAP_MARGIN = 7            # حدثُ رأس مالٍ قبل أوّل توزيعٍ محسوبٍ بأسبوعٍ قد يكون أساسَه (جمعيةٌ واحدةٌ تُقرّ التوزيعَ والمنحة) — يُحسب داخلها
CAP_KINDS = {"bonus": "منحةٌ أو تجزئة", "reduction": "تخفيضُ رأس مال", "paid": "زيادةُ رأس مالٍ بمقابل", "increase": "زيادةُ رأس مال"}
FO_MAX_AGE = 7            # قراءةُ ملكيةٍ أقدمُ من أسبوعٍ لا تُعرض «كما في اليوم»
FO_MIN_COVER = 0.8        # ولا جدولَ إن قُرئ أقلُّ من أربعة أخماس الشركات — الترتيبُ يكذب حين تغيب الكبار


def _d(s) -> date | None:
    try:
        return date.fromisoformat(str(s)[:10])
    except (TypeError, ValueError):
        return None


def _merged(rows: list[dict]) -> list[dict]:
    """صفوفُ الأحقّية الواحدة تُجمع (توزيعان بتاريخ أحقّيةٍ واحد توزيعٌ واحد)، مرتّبةً بالأحقّية."""
    by: dict[str, dict] = {}
    for r in rows or []:
        d, a = _d(r.get("eligibility")), r.get("amount")
        if d is None or isinstance(a, bool) or not isinstance(a, (int, float)) or a <= 0:
            continue
        k = d.isoformat()
        if k in by:
            by[k] = {**by[k], "amount": by[k]["amount"] + float(a)}
        else:
            by[k] = {**r, "eligibility": k, "amount": float(a)}
    return [by[k] for k in sorted(by)]


def regularity(rows: list[dict], today: date) -> dict | None:
    """توزيعاتُ شركةٍ الرسمية ← دوريتُها إن انتظمت ومجموعُ سنتها — أو None.
    ‏{freq · annual · last · eligibility · paid · upcoming · since (أحقّيةُ أوّلِ توزيعٍ في مجموع السنة)}"""
    rs = _merged(rows)
    for freq, need, (s_lo, s_hi), (g_lo, g_hi), stale in RULES:
        if len(rs) < need:
            continue
        ds = [_d(r["eligibility"]) for r in rs[-need:]]
        gaps = [(b - a).days for a, b in zip(ds, ds[1:])]
        if not (s_lo <= (ds[-1] - ds[0]).days <= s_hi and all(g_lo <= g <= g_hi for g in gaps)) or (today - ds[-1]).days > stale:
            continue
        amts = [r["amount"] for r in rs]
        # الربعيُّ والسنويُّ يُقارن كلٌّ بسابقه؛ والنصفيُّ مرحليٌّ ونهائيٌّ قد يختلفان فيُقارن كلٌّ بنظيره من العام السابق
        pairs = (list(zip(amts[-need:], amts[-need + 1:])) if freq != 2
                 else [(amts[i - 2], amts[i]) for i in (len(amts) - 1, len(amts) - 2) if i - 2 >= 0])
        if any(b < a * (1 - MAX_CUT) for a, b in pairs):
            return None                                  # منتظمُ الموعد لكنّه خفّض — ليس «منتظماً» في هذا الجدول
        last = rs[-1]
        return {"freq": freq, "annual": sum(r["amount"] for r in rs[-freq:]), "last": last["amount"],
                "eligibility": last["eligibility"], "paid": last.get("paid"), "upcoming": ds[-1] > today,
                "since": rs[-freq]["eligibility"]}
    return None


def regular_dividends(prices: dict, names: dict, sectors: dict, today: date, load_rows, limit: int = 10, capital=None) -> dict:
    """أفضلُ الأسهم المنتظمة توزيعاً بعائد سنتها على إغلاق اليوم. ‏load_rows(sym) ← صفوفُ «تداول» الرسمية؛ و‏capital(sym, منذ) ← وصفُ حدثِ
    رأس مالٍ نافذٍ منذ ذلك التاريخ أو None (‏capital_after) — فمن جرى عليه حدثٌ داخل سنته يغيب ويُذكر في ‏capital."""
    out, scanned, held = [], 0, []
    for sym, px in prices.items():
        if not px or px <= 0 or sectors.get(sym) in FUND_SECTORS:
            continue
        rows = load_rows(sym)
        if not rows:
            continue
        scanned += 1
        g = regularity(rows, today)
        if not g:
            continue
        if capital is not None:
            why = capital(sym, (date.fromisoformat(g["since"]) - timedelta(days=CAP_MARGIN)).isoformat())
            if why:
                held.append({"symbol": sym, "name": names.get(sym) or sym, "why": why, "since": g["since"]})
                continue
        y = g["annual"] / px * 100
        if not 0 < y <= MAX_YIELD:
            continue
        out.append({"symbol": sym, "name": names.get(sym) or sym, "price": px, "freq": g["freq"], "freq_ar": FREQ_AR[g["freq"]],
                    "last": round(g["last"], 4), "annual": round(g["annual"], 4), "eligibility": g["eligibility"],
                    "upcoming": g["upcoming"], "yield": round(y, 2)})
    out.sort(key=lambda x: (-x["yield"], x["symbol"]))
    return {"rows": out[:limit], "regular": len(out), "scanned": scanned, "as_of": today.isoformat(), "capital": held}


def capital_after(sym: str, since: str) -> str | None:
    """‏D904: حدثُ رأس مالٍ نافذٌ منذ ‎since (منحةٌ أو تجزئةٌ أو تخفيضٌ أو زيادة) ← وصفُه بتاريخه، أو None. مصدران رسميّان في التطبيق:
    سجلُّ التجزئة (‏split_watch · D622: الأسهمُ المصدرةُ في «تداول» ليلةً بليلة بنسبةٍ معروفة، وتجزئاتُ المالك المسجَّلة) — وإفصاحاتُ «تداول»
    المنفَّذة لا المعلَنة (‏capital_events · D674)."""
    from app.services import lastgood
    from app.services.capital_events import effective, events_of
    from app.services.split_watch import LEDGER
    s = str(sym).replace(".SR", "").strip()
    for r in (lastgood.load(LEDGER) or {}).get(s) or []:
        if str(r.get("d") or "") >= since:
            return f"تغيّرُ الأسهم المصدرة بمعامل {r.get('f')} في {r.get('d')}"
    for e in events_of(s):
        if str(e.get("d") or "") >= since and e.get("k") in CAP_KINDS and effective(e.get("t")):
            return f"{CAP_KINDS[e['k']]} في {e['d']}"
    return None


def official_rows(sym: str) -> list[dict]:
    """صفوفُ جدول التوزيعات الرسميّ كما حُفظت آخرَ قراءة (‏tadawul_dividends)."""
    from app.services import lastgood
    rec = lastgood.load(f"div:tadawul:{sym}")
    return (rec or {}).get("rows") or [] if isinstance(rec, dict) else []


async def refresh_dividends(syms: list[str], timeout: float = 90.0, conc: int = 3) -> int:
    """يعيد قراءةَ جداول المرشّحين من «تداول» قبل الكتابة — بمهلةٍ لا يتأخّر بعدها التقرير، ولا يُسقطه تعذّرٌ."""
    from app.services import tadawul_dividends as TD
    sem, ok = asyncio.Semaphore(conc), [0]

    async def one(s):
        async with sem:
            try:
                if await TD.read(s):
                    ok[0] += 1
            except Exception:                                     # noqa: BLE001
                pass
    try:
        await asyncio.wait_for(asyncio.gather(*(one(s) for s in syms)), timeout)
    except asyncio.TimeoutError:
        pass
    return ok[0]


async def refresh_all(conc: int = 3) -> dict:
    """جدولُ التوزيعات ثمّ الملكيةُ الأجنبية لكلّ شركةٍ غيرِ صندوقٍ في السوق الرئيسيّ — من صفحتها نفسِها (في الذاكرة ربعَ ساعة).
    لا يُسقطه تعذُّرُ شركة، ويقول كم قُرئ."""
    from app.data.market_universe import MARKET_UNIVERSE as U
    from app.data.universe import main_market
    from app.services import tadawul_dividends as TD
    from app.services import tadawul_ownership as TO
    syms = [s for s in sorted(main_market(U)) if (U.get(s) or {}).get("sector") not in FUND_SECTORS]
    sem, n = asyncio.Semaphore(conc), {"dividends": 0, "foreign": 0}

    async def one(s):
        async with sem:
            try:
                if await TD.read(s):
                    n["dividends"] += 1
            except Exception:                                     # noqa: BLE001
                pass
            try:
                if (await TO.refresh_foreign(s)).get("ok"):
                    n["foreign"] += 1
            except Exception:                                     # noqa: BLE001
                pass
    await asyncio.gather(*(one(s) for s in syms))
    return {"companies": len(syms), **n}


def foreign_readings(syms) -> dict[str, dict]:
    """قراءةُ الملكية الأجنبية لكلّ شركة: اليوميةُ (‏fo:) أوّلاً، ثمّ الشهريةُ الكاملة (‏tadawul_own:) — والعمرُ يُحكم في الترتيب."""
    from app.services import lastgood
    from app.services.tadawul_ownership import FO_KEY, STORE_KEY, foreign_summary
    out: dict[str, dict] = {}
    for s in syms:
        rec = lastgood.load(FO_KEY.format(sym=s))
        if not (isinstance(rec, dict) and rec.get("actual") is not None):
            old = lastgood.load(STORE_KEY.format(sym=s))
            fs = foreign_summary(old.get("foreign") or []) if isinstance(old, dict) else None
            rec = {**fs, "read": old.get("as_of")} if fs else None
        if rec:
            out[s] = rec
    return out


def foreign_ownership(caps: dict, names: dict, sectors: dict, readings: dict, today: date, universe: int, limit: int = 10) -> dict:
    """الأعلى بقيمة ملكية الأجانب وبنسبتها، وإجماليُّها — من قراءاتٍ لم يتجاوز عمرُها أسبوعاً. ‏universe: شركاتُ اليوم المسعَّرة (غيرُ الصناديق)."""
    rows = []
    for sym, rec in readings.items():
        if sectors.get(sym) in FUND_SECTORS:
            continue
        pct = rec.get("actual")
        at = _d(rec.get("at")) or _d(rec.get("read"))
        if isinstance(pct, bool) or not isinstance(pct, (int, float)) or not 0 <= pct <= 100 or at is None:
            continue
        if not 0 <= (today - at).days <= FO_MAX_AGE:
            continue
        cap = caps.get(sym)
        rows.append({"symbol": sym, "name": names.get(sym) or sym, "pct": round(float(pct), 2),
                     "value": cap * pct / 100 if cap else None, "at": at.isoformat()})
    valued = [r for r in rows if r["value"]]
    ats = Counter(r["at"] for r in rows)
    cover = len(rows) / universe if universe else 0.0
    ok = cover >= FO_MIN_COVER
    return {"by_value": sorted(valued, key=lambda r: -r["value"])[:limit] if ok else [],
            "by_pct": sorted(rows, key=lambda r: (-r["pct"], r["symbol"]))[:limit] if ok else [],
            "total": sum(r["value"] for r in valued) if ok else None, "with_value": len(valued), "count": len(rows),
            "universe": universe, "as_of": ats.most_common(1)[0][0] if ats else None}

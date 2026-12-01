"""نتيجةُ كلّ إعلان أرباح — لتلوين أيقونته كتريدنق فيو (‏D855 · المالك 2026-12-01): «الأيقوناتُ انعكاسٌ لحالة الخبر — أرباحٌ فاقت
أخضر، خاسرةٌ أحمر، تعادلٌ برتقاليّ — اجلب الفكرةَ كاملةً من تريدنق فيو».

مصدران مقيسان لكلٍّ منهما تاريخُ الإعلان نفسُه (لا نهايةُ الربع) — والأيقونةُ لا توضع على شمعةٍ مخمَّنة:
  ١ الأمريكيّ: جدولُ «مفاجأة الأرباح» في «ناسداك» — تاريخُ الإعلان وربحيةُ السهم الفعليةُ وتوقّعُ المحلّلين ونسبةُ المفاجأة.
     فاقت التوقّعَ ⇒ أخضر، دونه ⇒ أحمر، وفي حدود ±1٪ ⇒ برتقاليّ (‏in-line).
  ٢ السعوديّ: إعلانُ النتائج في «تداول» (المخزَّنُ أصلاً في ‏results_announcements) — صافي الربح للربع مقابل الربع المماثل من العام
     السابق: نموٌّ ⇒ أخضر، تراجعٌ أو خسارة ⇒ أحمر، وفي حدود ±2٪ ⇒ برتقاليّ. والتوقّعاتُ للسوق السعوديّ لا مصدرَ لها، فيُقال الأساسُ صراحةً.
وما لم يُقرأ لا يُلوَّن: يبقى رماديّاً «بلا نتيجةٍ مقروءة» — لا لونَ بلا رقم."""
from __future__ import annotations

import asyncio
import json
import re
from datetime import datetime

from loguru import logger

INLINE_US = 1.0          # ٪ — مفاجأةٌ أصغرُ من هذا «في حدود التوقّع»
INLINE_SA = 2.0          # ٪ — تغيّرٌ أصغرُ من هذا «مستقرّ»
TTL = 12 * 3600


def tone_us(sur: float | None) -> str | None:
    if sur is None:
        return None
    return "flat" if abs(sur) < INLINE_US else ("up" if sur > 0 else "down")


def tone_sa(ni: float | None, prev: float | None) -> tuple[str | None, float | None]:
    """(اللون، نسبةُ التغيّر) — الخسارةُ حمراءُ أيّاً كان سابقُها."""
    if ni is None:
        return None, None
    if ni < 0:
        return "down", (round((ni - prev) / abs(prev) * 100, 1) if prev else None)
    if not prev:
        return ("up" if ni > 0 else "flat"), None
    ch = (ni - prev) / abs(prev) * 100
    return ("flat" if abs(ch) < INLINE_SA else ("up" if ch > 0 else "down")), round(ch, 1)


def _iso(d: str | None) -> str | None:
    s = str(d or "").strip()
    for fmt in ("%m/%d/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(s, fmt).date().isoformat()
        except ValueError:
            continue
    return None


def _f(v) -> float | None:
    try:
        return float(str(v).replace("$", "").replace(",", "").strip())
    except (TypeError, ValueError):
        return None


def parse_nasdaq(body: str) -> list[dict]:
    """‏api.nasdaq.com/api/company/{sym}/earnings-surprise ← [{d, eps, est, sur, tone}]."""
    try:
        rows = ((((json.loads(body) or {}).get("data") or {}).get("earningsSurpriseTable") or {}).get("rows")) or []
    except Exception:                                              # noqa: BLE001
        return []
    out = []
    for r in rows:
        d = _iso(r.get("dateReported"))
        eps, est = _f(r.get("eps")), _f(r.get("consensusForecast"))
        sur = _f(r.get("percentageSurprise"))
        if sur is None and eps is not None and est:
            sur = round((eps - est) / abs(est) * 100, 2)
        if d:
            out.append({"d": d, "eps": eps, "est": est, "sur": sur, "tone": tone_us(sur)})
    return out


async def us(symbol: str) -> list[dict] | None:
    """مفاجآتُ الأرباح للسهم الأمريكيّ — أو None إن تعذّر المصدر (فيُقال «غير متوفّر»)."""
    from app.services import cache
    sym = re.sub(r"[^A-Z.\-]", "", str(symbol or "").upper())
    if not sym:
        return None
    ck = f"earnres:us:{sym}"
    hit = cache.get(ck)
    if hit is not None:
        return hit or None
    from app.services import tadawul_http as TH
    url = f"https://api.nasdaq.com/api/company/{sym}/earnings-surprise"
    page = f"https://www.nasdaq.com/market-activity/stocks/{sym.lower()}/earnings"
    try:
        if TH._have_curl():
            st, body = await asyncio.wait_for(asyncio.to_thread(
                TH._blocking_fetch, url, None, page, 15, page, "GET", None, {"Accept": "application/json, text/plain, */*"}), 25)
        else:
            st, body = 0, ""
    except Exception as e:                                         # noqa: BLE001
        logger.debug("مفاجآتُ الأرباح {}: {}", sym, type(e).__name__)
        st, body = 0, ""
    rows = parse_nasdaq(body) if st == 200 else []
    cache.set(ck, rows, TTL if rows else 1800)
    return rows or None


def sa(symbol: str) -> list[dict] | None:
    """نتائجُ «تداول» المخزَّنة: [{d (تاريخُ الإعلان), as_of, months, ni, prev, ch, tone}] — أو None إن لم يُقرأ شيء."""
    from app.services import lastgood
    from app.services.results_announcements import STORE
    code = re.sub(r"\D", "", str(symbol or ""))[:4]
    items = [x for x in ((lastgood.load(STORE.format(code)) or {}).get("items") or []) if x.get("as_of")]
    if not items:
        return None
    by = {(x["as_of"][:7], x.get("months")): x for x in items}
    out = []
    for x in items:
        ni = ((x.get("quarter") or {}).get("net_income"))
        if ni is None:
            ni = (x.get("ytd") or {}).get("net_income") if x.get("months") == 3 else None
        prev = (x.get("quarter") or {}).get("net_income_prev")
        if prev is None:                                           # الربعُ المماثلُ من سجلّه إن وُجد
            try:
                y, m = int(x["as_of"][:4]) - 1, x["as_of"][5:7]
                p = by.get((f"{y}-{m}", x.get("months")))
                prev = ((p or {}).get("quarter") or {}).get("net_income")
            except (ValueError, TypeError):
                prev = None
        tone, ch = tone_sa(ni, prev)
        d = _iso(x.get("announced")) or str(x.get("announced") or "")[:10] or None
        if d and tone:
            out.append({"d": d, "as_of": x["as_of"], "months": x.get("months"), "ni": ni, "prev": prev, "ch": ch, "tone": tone})
    return sorted(out, key=lambda r: r["d"]) or None


def label_us(r: dict) -> str:
    parts = []
    if r.get("eps") is not None:
        parts.append(f"ربحيةُ السهم {r['eps']:g}")
    if r.get("est") is not None:
        parts.append(f"التوقّع {r['est']:g}")
    if r.get("sur") is not None:
        parts.append(f"المفاجأة {r['sur']:+.1f}٪")
    return " · ".join(parts)


def label_sa(r: dict) -> str:
    ni = r.get("ni")
    if ni is None:
        return ""
    s = ("صافي خسارة " if ni < 0 else "صافي ربح ") + f"{abs(ni) / 1e6:,.1f} مليون"
    if r.get("ch") is not None:
        s += f" · {r['ch']:+.1f}٪ عن الربع المماثل"
    return s


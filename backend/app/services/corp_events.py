"""أحداثُ الشركة المؤثّرة في السهم (‏D848 — المالك 2026-11-30): «أيقونةٌ داخل الرسم… تقسيم، منحة، توزيع… أضغطها
ويطلع جميعُ ما يتعلّق بالشركة ممّا يؤثّر على نزول السهم أو طلوعه».

عرضٌ يقرأ ولا يكتب: يجمع ثلاثةَ مصادر موجودةٍ أصلاً في التطبيق ولا يخترع حدثاً:
  ١ أحداثُ رأس المال من إفصاحات «تداول» (`capital_events` — منحة · تجزئة · زيادةٌ بمقابل · تخفيض)
  ٢ التوزيعاتُ النقدية الفعلية بتاريخها ومبلغها (`market_service.get_dividends`)
  ٣ الأحداثُ الجوهرية من إفصاحات «تداول» (`events_view` — عقود · استحواذ · جهةٌ رقابية · قضاء…)
وما لم يأتِ من مصدره في وقته يُقال عنه «غير متوفّر» ولا يُملأ."""
from __future__ import annotations

import asyncio
import re

from loguru import logger

# الحرفُ الذي يُرسم على الشمعة — قصيرٌ يُقرأ في دائرةٍ صغيرة
LETTER = {"dividend": "ت", "bonus": "م", "split": "ق", "paid": "ز", "reduction": "خ", "increase": "ز"}
LABEL = {"dividend": "توزيعٌ نقديّ", "bonus": "منحةُ أسهم", "split": "تقسيمُ السهم", "paid": "زيادةُ رأس المال بمقابل",
         "reduction": "تخفيضُ رأس المال", "increase": "زيادةُ رأس المال"}
_SPLIT = re.compile(r"stock\s+split|share\s+split|تجزئة|تقسيم\s+(ال)?سهم", re.I)
TIMEOUT = 8.0
_AR = re.compile(r"[\u0600-\u06FF]")


def _digits(symbol: str) -> str:
    return re.sub(r"\D", "", str(symbol or ""))[:4]


def is_saudi(symbol: str) -> bool:
    s = str(symbol or "").upper()
    return s.endswith(".SR") or (s.isdigit() and len(s) == 4)


def capital(symbol: str) -> list[dict]:
    from app.services import capital_events as CE
    out = []
    for e in CE.events_of(symbol):
        k = e.get("k")
        if k == "bonus" and _SPLIT.search(str(e.get("t") or "")):
            k = "split"
        t = str(e.get("t") or "")
        # النصُّ عربيٌّ فصيح: عنوانُ الإفصاح الإنجليزيّ لا يُعرض — يكفي الوصفُ العربيّ وحالُ التنفيذ
        out.append({"d": e["d"], "k": k, "label": LABEL.get(k, k), "title": t if _AR.search(t) else "",
                    "done": CE.effective(e.get("t")), "letter": LETTER.get(k)})
    return out


def dividends(data: dict | None) -> list[dict]:
    out = []
    for h in (data or {}).get("history") or []:
        if h.get("date") and h.get("amount"):
            out.append({"d": h["date"], "k": "dividend", "label": LABEL["dividend"], "amount": h["amount"],
                        "title": f"توزيعٌ نقديّ {h['amount']:g} للسهم", "done": True, "letter": LETTER["dividend"]})
    nx = (data or {}).get("ex_date") or (data or {}).get("pay_date")
    if nx and not any(x["d"] == nx for x in out):
        out.append({"d": nx, "k": "dividend", "label": "أحقيّةُ توزيعٍ قادمة", "title": "أحقيّةُ توزيعٍ قادمة",
                    "done": False, "letter": LETTER["dividend"], "upcoming": True})
    return out


def material(view: dict | None) -> list[dict]:
    out = []
    for e in (view or {}).get("events") or []:
        if not e.get("date"):
            continue
        out.append({"d": str(e["date"])[:10], "k": "material", "label": e.get("kind_ar") or "حدثٌ جوهريّ",
                    "title": e.get("title") or "", "negative": bool(e.get("negative")), "url": e.get("url"),
                    "done": True, "letter": None})
    return out


async def _safe(coro, what: str):
    try:
        return await asyncio.wait_for(coro, TIMEOUT)
    except Exception as e:                                          # noqa: BLE001
        logger.debug("أحداثُ الشركة — {}: {}", what, e)
        return None


async def for_symbol(symbol: str) -> dict:
    """← {events:[{d,k,label,title,done,letter,amount?,negative?,url?}] الأحدثُ أوّلاً, missing:[ما لم يتوفّر]}"""
    from app.services import cache
    from app.services.market_data import market_service
    sym = str(symbol or "").strip().upper()
    ck = f"corpev:v1:{sym}"
    hit = cache.get(ck)
    if hit is not None:
        return hit
    sa = is_saudi(sym)
    missing: list[str] = []
    ev: list[dict] = []
    div = await _safe(market_service.get_dividends(sym), "التوزيعات")
    if div is None:
        missing.append("التوزيعات")
    ev += dividends(div)
    if sa:
        from app.services import capital_events as CE
        if CE.harvested(sym):
            ev += capital(sym)
        else:
            missing.append("أحداث رأس المال")
        from app.services.events_view import for_display
        mv = await _safe(for_display(_digits(sym)), "الأحداث الجوهرية")
        if mv is None:
            missing.append("الأحداث الجوهرية")
        ev += material(mv)
    else:
        missing.append("أحداث رأس المال")                         # مصدرُها إفصاحاتُ «تداول» وحدها
    ev.sort(key=lambda x: x["d"], reverse=True)
    out = {"symbol": sym, "events": ev[:80], "missing": missing}
    cache.set(ck, out, 3600 if not missing else 300)
    return out

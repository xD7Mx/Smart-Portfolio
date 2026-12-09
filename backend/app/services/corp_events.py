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
from datetime import date

from loguru import logger

# ‏D854 (المالك 2026-12-01): الحرفُ في دائرةٍ على الحافّة السفلى كتريدنق فيو — ‏D توزيع · ‏S تقسيمٌ أو منحةٌ أو تخفيض (تغيّرُ عدد الأسهم) ·
# ‏E أرباح. والزيادةُ بمقابل لا أيقونةَ لها على الرسم (في القائمة وحدها)
LETTER = {"dividend": "D", "bonus": "S", "split": "S", "reduction": "S", "earnings": "E"}
# ‏D983 (المالك 2026-12-08: «يجب أن يوضّح التجزئةَ باسم تجزئة وبجانبها معاملُها الرسميّ مثل تريدنق فيو»): المنحةُ والتجزئةُ كلتاهما «تجزئة»
# بمعاملها (كتريدنق فيو)، والطريقُ — منحةُ أسهمٍ أو تجزئةُ القيمة الاسمية — في سطرها
LABEL = {"dividend": "توزيعٌ نقديّ", "bonus": "تجزئة", "split": "تجزئة", "paid": "زيادةُ رأس المال بمقابل",
         "reduction": "تخفيضُ رأس المال", "increase": "زيادةُ رأس المال", "earnings": "إعلانُ النتائج"}
_SPLIT = re.compile(r"stock\s+split|share\s+split|تجزئة|تقسيم\s+(ال)?سهم", re.I)
TIMEOUT = 8.0
_AR = re.compile(r"[\u0600-\u06FF]")


def _digits(symbol: str) -> str:
    return re.sub(r"\D", "", str(symbol or ""))[:4]


def is_saudi(symbol: str) -> bool:
    s = str(symbol or "").upper()
    return s.endswith(".SR") or (s.isdigit() and len(s) == 4)


# ‏D983: إعلاناتُ العمليّة الواحدة مراحلُ لحدثٍ واحد — قِيس على الخادم: منحةُ التعاونية (‏8010) سبعةُ إفصاحاتٍ بين التوصية (2026-04-23) وإيداع
# مبالغ الكسور (2026-09-30)، فرسمت «S» مرّتين وعدّتها القائمةُ ثمانياً بلا نسبة. والمرحلةُ تُسمّى من عنوان إفصاحها
GROUP_DAYS = 200
# قِيس: «Extra Ordinary» كلمتين في عناوين العربيّ الوطنيّ 2024 — فنتائجُ جمعيّته كانت «إعلاناً» بلا مرحلة
# وقِيس بعد النشر: عنوانُه «Announces the Results of its ⏎ Extra Ordinary General Assembly Meeting…» — «its» لا «the» وسطرٌ جديدٌ في وسطه
_RESULTS = re.compile(r"results?\s+of\s+((the|its)\s+)?(extra\s*ordinary\s+|ordinary\s+)?general\s+(assembly|meeting)|"
                      r"announces?\s+the\s+results?\s+of\s+its\s*$|نتائج\s+(اجتماع\s+)?الجمعية", re.I)
_FRACTION = re.compile(r"fraction|كسور", re.I)   # إيداعُ مبالغ الكسور لا يكون إلا بعد التنفيذ — وعنوانُ العربيّ الوطنيّ لا يطابق نمطَ المحرّك
STEPS = [(re.compile(r"recommend|توصي", re.I), "توصيةُ مجلس الإدارة"),
         (re.compile(r"electronic\s+voting|التصويت", re.I), "التصويتُ الإلكترونيّ"),
         (_RESULTS, "إقرارُ الجمعية"),
         (re.compile(r"invit|call\w*\s+(for|to)|دعوة", re.I), "دعوةُ الجمعية"),
         (re.compile(r"capital\s+market\s+authority|\bcma\b|هيئة\s+السوق", re.I), "موافقةُ هيئة السوق"),
         (re.compile(r"fraction|كسور", re.I), "إيداعُ مبالغ الكسور"),
         (re.compile(r"listing\s+of\s+(the\s+)?new\s+shares|إدراج", re.I), "إدراجُ الأسهم الجديدة"),
         (re.compile(r"allo(cation|tment)|تخصيص", re.I), "التخصيص"),
         (re.compile(r"update|مستجد", re.I), "مستجدّات")]


def step_of(title: str | None) -> str:
    t = str(title or "")
    return next((name for rx, name in STEPS if rx.search(t)), "إعلان")


def _family(k: str | None) -> str:
    return "S" if k in ("bonus", "split", "increase") else str(k)


def _mil(n: int) -> str:
    # صيغةٌ واحدة — قِيس: «1025 مليون إلى 1,281,250,000» في سطرٍ واحد
    return (f"{n / 1e6:,.2f}".rstrip("0").rstrip(".") + " مليون") if n >= 1e6 else f"{n:,}"


def _done(x: dict) -> bool:
    """نافذٌ للعرض: ما يعدّه المحرّكُ نافذاً، ونتائجُ الجمعية بأيّ تهجئة (‏Extra Ordinary) — والمحرّكُ المجمَّد لا يُمسّ."""
    from app.services import capital_events as CE
    t = x.get("t")
    return CE.effective(t) or bool(_RESULTS.search(str(t or ""))) or bool(_FRACTION.search(str(t or "")))


def _joins(g: list[dict], e: dict, k: str) -> bool:
    """يلحق الإفصاحُ بعمليّةٍ قائمة إن كان من جنسها وقريباً من آخر إفصاحٍ فيها — والتوصيةُ بعد عمليّةٍ نافذةٍ عمليّةٌ جديدة.
    قِيس: الفرنسيّ 2024 — التوصية 05-30 ثمّ الإقرار 12-24 (‏208 أيّام من الأولى) فانقسمت عمليّتين حين كان المدى من أوّل إفصاح."""
    if _family(g[-1]["k"]) != _family(k) or (date.fromisoformat(e["d"]) - date.fromisoformat(g[-1]["d"])).days > GROUP_DAYS:
        return False
    return not (step_of(e.get("t")) == "توصيةُ مجلس الإدارة" and any(_done(x) for x in g))


def _shares_word(n: int) -> str:
    return "سهم" if n == 1 else "سهمين" if n == 2 else f"{n} أسهم" if n <= 10 else f"{n} سهماً"


def explain(k: str, r: dict | None) -> str:
    """سطرُ الحدث بالعربية: الطريقُ والنسبة وعددُ الأسهم — ممّا في الإفصاح وحده."""
    if not r:
        return ""
    parts = []
    if k in ("bonus", "split") and r.get("bonus"):
        a, b = r["bonus"]
        parts.append(f"بمنح {'سهمٍ مجانيٍّ' if a == 1 else f'{a} أسهمٍ مجانية'} لكلّ {_shares_word(b)}" + (" تقريباً" if r.get("approx") else ""))
    elif r.get("nominal"):
        old, new = r["nominal"]
        parts.append(f"بتجزئة القيمة الاسمية للسهم من {old:g} إلى {new:g} ريال")
    if r.get("before") and r.get("after"):
        parts.append(f"عددُ الأسهم من {_mil(r['before'])} إلى {_mil(r['after'])}")
    return " · ".join(parts)


def factor_text(r: dict) -> str:
    """المعاملُ كتريدنق فيو: «3:2» حين يكون كسراً صغيراً، وعشريّاً «2.074:1» حين لا يكون — قِيس: الفرنسيّ 2024 من 1,205.36 مليون سهم إلى
    2,500 مليون، وكسرُها الدقيق «56:27» لا يُقرأ."""
    a, b = int(r["to"]), int(r["from"])
    if max(a, b) <= 20:
        return f"{a}:{b}"
    return f"{a / b:.4g}:1" if a >= b else f"1:{b / a:.4g}"


def capital(symbol: str) -> list[dict]:
    from app.services import capital_events as CE
    from app.services import capital_ratio as CR   # ‏D983: وحدةُ العرض — لا ملفَّ المحرّك المجمَّد
    groups: list[list[dict]] = []
    for e in CE.events_of(symbol):
        k = e.get("k")
        if k == "bonus" and _SPLIT.search(str(e.get("t") or "")):
            k = "split"
        e = {**e, "k": k}
        g = next((g for g in reversed(groups) if _family(g[0]["k"]) == _family(k)), None)
        if g is None or not _joins(g, e, k):
            groups.append([e])
        else:
            g.append(e)
    out = []
    for g in groups:
        ks = {x["k"] for x in g}
        k = "split" if "split" in ks else "bonus" if "bonus" in ks else g[-1]["k"]
        eff = [x for x in g if _done(x)]
        r = next((rc for x in sorted(g, key=lambda x: not _done(x)) if (rc := CR.ratio_cached(symbol, x))), None)
        steps, seen = [], set()
        for x in g:                                               # المرحلةُ بأوّل تاريخها — التصحيحُ والإعلانُ التكميليّ لا يكرّرانها
            st = step_of(x.get("t"))
            if st not in seen:
                seen.add(st)
                steps.append({"d": x["d"], "s": st})
        ev = {"d": (eff[0] if eff else g[-1])["d"], "k": k, "label": LABEL.get(k, k), "title": explain(k, r),
              "done": bool(eff), "letter": LETTER.get(k), "steps": steps}
        if k in ("bonus", "split", "reduction"):
            ev["factor"] = factor_text(r) if r else None              # ‏«غير متوفّر» في الواجهة — لا معاملَ يُخمَّن
        out.append(ev)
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


def earnings(data: dict | None, today: str, results: list[dict] | None = None, sa: bool = False) -> list[dict]:
    """مواعيدُ إعلان النتائج: الماضي من سجلّ نتائجه بتاريخ إعلانه ولونِ نتيجته (‏D855 — فاقت/دون/في حدود)، والقادمُ من ياهو «قادم».
    وموعدٌ ماضٍ من ياهو بلا نتيجةٍ مقروءةٍ بجواره يبقى بلا لون — لا لونَ بلا رقم."""
    from app.services import earnings_results as ER
    out = []
    for r in results or []:
        lab = ER.label_sa(r) if sa else ER.label_us(r)
        out.append({"d": r["d"], "k": "earnings", "label": LABEL["earnings"], "title": lab, "done": True,
                    "letter": LETTER["earnings"], "tone": r.get("tone")})
    seen = [date.fromisoformat(r["d"]) for r in results or []]
    est = (data or {}).get("is_estimate")
    for d in (data or {}).get("dates") or []:
        up = d > today
        try:
            dd = date.fromisoformat(d)
        except ValueError:
            continue
        if any(abs((dd - x).days) <= 7 for x in seen):
            continue
        out.append({"d": d, "k": "earnings", "label": LABEL["earnings"] + (" (تقديريّ)" if up and est else ""),
                    "title": "" if up else "بلا نتيجةٍ مقروءة", "done": not up, "letter": LETTER["earnings"], "tone": None,
                    **({"upcoming": True} if up else {})})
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
    ck = f"corpev:v4:{sym}"                                         # ‏D983: الحدثُ بمراحله ومعامله
    hit = cache.get(ck)
    if hit is not None:
        return hit
    sa = is_saudi(sym)
    missing: list[str] = []
    ev: list[dict] = []
    from app.services import earnings_results as ER

    async def _none():
        return None
    # ‏D855: المصادرُ الثلاثة معاً لا تباعاً — اللوحةُ لا تنتظر أبطأها مرّاتٍ ثلاثاً
    div, ern, res_us = await asyncio.gather(_safe(market_service.get_dividends(sym), "التوزيعات"),
                                            _safe(market_service.get_earnings_dates(sym), "مواعيد النتائج"),
                                            _none() if sa else _safe(ER.us(sym), "نتائج الأرباح"))
    if div is None:
        missing.append("التوزيعات")
    ev += dividends(div)
    from datetime import date as _date
    if ern is None:
        missing.append("مواعيد النتائج")
    res = ER.sa(sym) if sa else res_us
    if not res:
        missing.append("نتائج الأرباح السابقة")
    ev += earnings(ern, _date.today().isoformat(), res, sa)
    if sa:
        from app.services import capital_events as CE
        if CE.harvested(sym):
            from app.services import capital_ratio as CR
            await _safe(CR.fill_ratios(sym), "معامل التجزئة")           # ‏D983: من نصّ الإفصاح إلى الكاش — مرّةً لكلّ حدث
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

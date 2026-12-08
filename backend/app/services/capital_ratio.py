"""‏D983: معاملُ التجزئة من نصّ الإفصاح — للعرض وحده (أحداثُ الشركة على الرسم وفي «الأحداث»).

وحدةٌ مستقلّةٌ عن `capital_events` عمداً: ذاك ملفٌّ من ملفّات المحرّكات المجمَّدة (‏D635/D674 — عددُ الأسهم يُحكم بحدث رأس المال)، وهذا لا
يدخل في أيّ رقمٍ يحكم به المحرّك؛ يقرأ أحداثَه ولا يغيّرها، ويحفظ ما يقرؤه في الكاش وحده."""
from __future__ import annotations

import re
from datetime import date, timedelta

from app.services.capital_events import events_of, effective


# ══ ‏D983: معاملُ التجزئة من نصّ الإفصاح ══ (المالك 2026-12-08: «يجب أن يوضّح التجزئةَ باسم تجزئة وبجانبها معاملُها الرسميّ مثل تريدنق فيو»)
# قِيس على الخادم (‏deliver_corp_events_probe): التعاونية (‏8010) — «منح سهمٍ واحدٍ لكلّ سهمين» و«عددُ الأسهم قبل الزيادة 150,000,000 · بعدها
# 225,000,000» في نصّ التوصية ونتائج الجمعية، والعنوانُ لا يحمل شيئاً منها. فالمعاملُ يُقرأ من المتن: عددُ الأسهم قبل وبعد أوّلاً (أدقّ)،
# ثمّ نسبةُ المنحة، ثمّ القيمةُ الاسمية — وما لا يُقرأ لا يُخمَّن («غير متوفّر»).
RATIO_TTL = 90 * 24 * 3600          # النسبةُ لا تتغيّر — تُحفظ ثلاثة أشهر في الكاش (وتُقرأ من جديد إن مُسح)
RATIO_YEARS = 3
_RICH = re.compile(r"recommend|results?\s+of\s+(the\s+)?(extra\s*ordinary\s+|ordinary\s+)?general\s+assembly|توصي|نتائج", re.I)
_DIAC = re.compile(r"[ً-ْـ]")
_WORDS = {"واحد": 1, "واحده": 1, "سهمين": 2, "سهمان": 2, "اثنين": 2, "ثلاثه": 3, "ثلاث": 3, "اربعه": 4, "اربع": 4, "خمسه": 5, "خمس": 5,
          "سته": 6, "ست": 6, "سبعه": 7, "سبع": 7, "ثمانيه": 8, "ثماني": 8, "تسعه": 9, "تسع": 9, "عشره": 10, "عشر": 10}
_EN = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}
_W = "|".join(sorted(_WORDS, key=len, reverse=True))
_QTY = rf"(?:سهمين|سهمان|سهم(?:ا)?\s+واحد(?:ا|ه)?|\d+\s*(?:سهم|اسهم)|(?:{_W})\s+(?:سهم|اسهم)|سهم)"
_BONUS_AR = re.compile(rf"(?<![؀-ۿ])({_QTY})\s+(?:مجاني\w*\s+)?(?:لكل|مقابل\s+كل|مقابل)\s+({_QTY})(?![؀-ۿ])")
_BONUS_EN = re.compile(r"\b(\d+|one|two|three|four|five|six|seven|eight|nine|ten)\s+(?:new\s+|bonus\s+|free\s+)?shares?\s+for\s+(?:every|each)\s+"
                       r"(\d+|one|two|three|four|five|six|seven|eight|nine|ten)\s+(?:existing\s+|held\s+|outstanding\s+)?shares?", re.I)
_SH_AR = re.compile(r"عدد\s+(?:ال)?اسهم\s+(قبل|بعد)[^\d\n|]{0,48}?\|?\s*([\d,]{4,})")
_SH_EN = re.compile(r"number\s+of\s+(?:the\s+)?shares\s+(before|after)[^\d\n|]{0,64}?\|?\s*([\d,]{4,})", re.I)
_NOM_AR = re.compile(r"القيمه\s+الاسميه\s+(?:لل?سهم\s+)?(?:الواحد\s+)?من\s+(\d+(?:\.\d+)?)\s*(?:ريال\w*|هلل\w*)?\s*(?:سعودي\w*)?\s*(?:لل?سهم\s*)?"
                     r"(?:الواحد\s*)?الي\s+(\d+(?:\.\d+)?)")                # «إلى» بعد التطبيع «الي»
_NOM_EN = re.compile(r"(?:par|nominal)\s+value[^.\n]{0,60}?from\s+(?:SAR\s*)?(\d+(?:\.\d+)?)\s*(?:SAR|riyals?)?\s+to\s+(?:SAR\s*)?(\d+(?:\.\d+)?)", re.I)


def _norm(text: str) -> str:
    t = str(text or "").translate(str.maketrans("٠١٢٣٤٥٦٧٨٩٬", "0123456789,"))
    t = _DIAC.sub("", t)
    return t.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ة", "ه").replace("ى", "ي")


def _qty(s: str) -> int | None:
    s = s.strip()
    if re.fullmatch(r"سهمين|سهمان", s):
        return 2
    m = re.match(r"(\d+)", s)
    if m:
        return int(m.group(1))
    w = s.split()[0]
    if w in _WORDS:
        return _WORDS[w]
    return 1 if s.startswith("سهم") else None


def parse_ratio(text: str | None) -> dict | None:
    """نصُّ الإفصاح ← {to, from, how, before?, after?, bonus?, nominal?} — المعاملُ «to:from» كتريدنق فيو (‏3:2 لسهمٍ لكلّ سهمين) — أو لا شيء."""
    from fractions import Fraction
    t = _norm(text)
    if not t:
        return None
    out: dict = {}
    sh = {}
    for rx in (_SH_AR, _SH_EN):
        for m in rx.finditer(t):
            side = "before" if m.group(1).lower() in ("قبل", "before") else "after"
            sh.setdefault(side, int(m.group(2).replace(",", "")))
    m = _BONUS_AR.search(t) or _BONUS_EN.search(t)
    if m:
        a, b = (_qty(m.group(1)) if not m.group(1).isascii() else int(m.group(1)) if m.group(1).isdigit() else _EN.get(m.group(1).lower()),
                _qty(m.group(2)) if not m.group(2).isascii() else int(m.group(2)) if m.group(2).isdigit() else _EN.get(m.group(2).lower()))
        if a and b:
            out["bonus"] = [a, b]
            if re.search(r"تقريب|approximately", t[m.end():m.end() + 30], re.I):   # قِيس: الفرنسيّ 2024 «1 سهم لكل 1 سهم مملوك تقريباً»
                out["approx"] = True
    m = _NOM_AR.search(t) or _NOM_EN.search(t)
    if m:
        old, new = float(m.group(1)), float(m.group(2))
        if old > 0 and new > 0 and old != new:
            out["nominal"] = [old, new]
    f = None
    if sh.get("before") and sh.get("after") and sh["before"] != sh["after"]:
        out["before"], out["after"], out["how"] = sh["before"], sh["after"], "shares"
        f = Fraction(sh["after"], sh["before"]).limit_denominator(1000)
    elif out.get("bonus"):
        a, b = out["bonus"]
        out["how"] = "bonus"
        f = Fraction(b + a, b)
    elif out.get("nominal"):
        old, new = out["nominal"]
        out["how"] = "nominal"
        f = Fraction(old / new).limit_denominator(1000)
    if not f or f == 1 or f.numerator > 1000 or f.denominator > 1000:
        return None
    out["to"], out["from"] = f.numerator, f.denominator
    return out


def ev_key(e: dict) -> str:
    return f"{e.get('d')}|{str(e.get('t') or '')[:80]}"


def ratio_cached(symbol: str, e: dict) -> dict | None:
    from app.services import cache
    s = re.sub(r"\D", "", str(symbol or ""))[:4]
    return cache.get(f"capev:ratio:{s}:{ev_key(e)}")


async def fill_ratios(symbol: str, limit: int = 3) -> int:
    """يقرأ معاملَ ما لم يُقرأ من منح وتخفيضات السنوات الثلاث الأخيرة من نصّ إفصاحه (الأحدثُ النافذُ أوّلاً، ‎limit في المرّة) — ويحفظه
    في الكاش وحده (‏RATIO_TTL)، فالعرضُ لا يكتب مخزناً. ما لا رابطَ له في القائمة الحالية يُترك، وما لا نسبةَ في متنه يُحفظ فارغاً فلا يُعاد."""
    from app.services import cache
    from app.services.tadawul_disclosure import list_for, detail
    s = re.sub(r"\D", "", str(symbol or ""))[:4]
    cut = (date.today() - timedelta(days=365 * RATIO_YEARS)).isoformat()
    todo = [e for e in events_of(s) if e["k"] in ("bonus", "reduction") and e["d"] >= cut and ratio_cached(s, e) is None]
    if not todo or cache.get(f"capev:ratio:try:{s}"):
        return 0
    cache.set(f"capev:ratio:try:{s}", True, 6 * 3600)              # محاولةٌ في كلّ ستّ ساعات على الأكثر للشركة
    # قِيس على الخادم (بنك الرياض 2026): النسبةُ في التوصية ونتائجِ الجمعية — والإيداعُ والتصويتُ والدعوةُ بلا نسبة، وكانت تُقرأ أوّلاً فتنفد
    # المحاولاتُ الثلاث قبل التوصية. فالغنيُّ أوّلاً (النتائجُ ثمّ التوصية)، وما جاور حدثاً قُرئت نسبتُه (‏240 يوماً) لا يُقرأ — عمليّتُه عُرفت
    have = [e["d"] for e in events_of(s) if ratio_cached(s, e)]
    near = lambda d: any(abs((date.fromisoformat(d) - date.fromisoformat(h)).days) <= 240 for h in have)
    todo = sorted((e for e in todo if not near(e["d"])), key=lambda e: (bool(_RICH.search(str(e.get("t") or ""))), effective(e.get("t")), e["d"]),
                  reverse=True)[:limit]
    rows = await list_for(s, 80)
    n = 0
    for e in todo:
        if near(e["d"]):
            continue
        t = str(e.get("t") or "")
        url = next((r.get("url") for r in rows if r.get("date") == e["d"] and str(r.get("title") or "").startswith(t[:150])), None)
        if not url:
            continue
        d = await detail(url)
        if not d:
            continue
        r = parse_ratio(d.get("text")) or {}
        cache.set(f"capev:ratio:{s}:{ev_key(e)}", r, RATIO_TTL)
        if r:
            have.append(e["d"])
        n += 1
    return n

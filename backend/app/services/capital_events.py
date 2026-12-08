"""‏D674: أحداثُ رأس المال من إفصاحات «تداول» — نوعُ الحدث وتاريخُه، لا نسبتُه.

عددُ الأسهم من القوائم (الربحُ ÷ ربحيةِ السهم) يتخلّف عن كلّ تغيّرٍ في رأس المال حتى تُنشر قوائمُ بعده، وحَكَمُ السوق (الأسهمُ المصدرة
اليوم) يعرف العددَ ولا يعرف سببه. والسببُ يقلب الحكم:
  · منحةٌ أو تجزئةٌ أو تخفيضٌ لإطفاء خسائر — أسهمٌ بلا نقد: عددُ السوق صوابٌ والقوائمُ صحيحةٌ كما هي.
  · زيادةٌ بمقابل (حقوقُ أولوية · طرحٌ خاصّ · استحواذٌ بأسهم) — أسهمٌ ومعها نقدٌ أو أصولٌ ليست في القوائم بعد: لا عددُ القوائم صوابٌ
    ولا عددُ السوق، فلا رقمَ حتى تُنشر قوائمُ تشملها.
قِيس (‏capital_events_door · run 38437807275): الإفصاحاتُ تحمل الحدثَ لـ11 من 15 شركةً يخالف عددُها السوق، بنوعه وتاريخه؛ وقاعدةُ
النسبة (منحةٌ معياريّة ±1٪) سقطت لأنّ المنحةَ القديمة (المتقدمة 2022 · الجزيرة تكافل 2023) سبقت القوائمَ بسنوات فليست سببَ الفرق.
فالمعيارُ: حدثٌ **بعد** آخر قوائم، ونوعُه.

الحصّادُ يقرأ قائمةَ الإفصاحات وحدَها (طلبٌ لكلّ شركة، بتمهّل)، والقائمةُ تُجدَّد أسبوعياً — لا نصَّ يُجلب ولا رقمَ يُختلق.
"""
from __future__ import annotations

import asyncio
import re
from datetime import date, timedelta

from loguru import logger

STORE = "capev:events"       # {sym: {"h": "YYYY-MM-DD", "ev": [{"k": kind, "d": "YYYY-MM-DD", "t": title}]}}
MAX_AGE_DAYS = 7
LINK_DAYS = 400              # إعلانُ «زيادة رأس المال» بلا نوعٍ يرث نوعَ أقرب توصيةٍ قبله في هذه المدّة
DEVIATION = 1.15             # فرقُ العدد الذي يستدعي السؤالَ عن الحدث

_REDUCTION = re.compile(r"capital\s+(decrease|reduction)|(reduc|decreas)\w*\s+(of\s+)?(its\s+|the\s+)?(company.s\s+)?(share\s+)?capital|"
                        r"تخفيض\s+رأس", re.I)
_PAID = re.compile(r"rights?\s+issues?|right\s+shares|new\s+shares\s+subscription|privately|private\s+placement|"
                   r"for\s+the\s+purpose\s+of\s+acquir|by\s+means\s+of\s+a\s+capital\s+increase|in\s+exchange\s+for|"
                   r"share\s+purchase\s+and\s+subscription|حقوق\s+(ال)?أولوية|طرح\s+خاص|مقابل\s+الاستحواذ", re.I)
_BONUS = re.compile(r"bonus|bouns|stock\s+split|share\s+split|منحة|تجزئة", re.I)
_INCREASE = re.compile(r"capital\s+increase|increas\w*\s+(of\s+)?(its\s+|the\s+)?(company.s\s+)?(share\s+)?capital|زيادة\s+رأس", re.I)
_FRACTION = re.compile(r"fraction|كسور", re.I)
# الحدثُ النافذ لا المعلَن: التوصيةُ وتقديمُ الطلب وتعيينُ المستشار ودعوةُ الجمعية لا تغيّر عدداً — قِيس في الحصاد الأوّل
# (run 38491266548): «ميثانول» و«البحر الأحمر» حُجبتا بطلب حقوق أولويةٍ لم يُنفَّذ. فالمعتبرُ ما يدلّ على التنفيذ:
# نتائجُ الجمعية أو الطرح، والتخصيص، وتعويضُ أصحاب الحقوق، وبدءُ تداول الحقوق، وإيداعُ الكسور، وإدراجُ الأسهم الجديدة.
_EFFECTIVE = re.compile(r"results?\s+of\s+(the\s+)?(extraordinary\s+|ordinary\s+)?general\s+assembly|"
                        r"results?\s+of\s+(the\s+)?(rump|remaining)\s+offering|allo(cation|tment)\s+of\s+(the\s+)?(right|new|shares)|"
                        r"distribution\s+of\s+compensation|start\s+of\s+(the\s+)?rights?\s+issues?\s+trading|"
                        r"deposit\s+of\s+(the\s+)?(amounts|proceeds|sums)|(sale|selling)\s+of\s+(the\s+)?(shares\s+)?fraction|"
                        r"listing\s+of\s+(the\s+)?new\s+shares|نتائج\s+(اجتماع\s+)?الجمعية|إيداع|تخصيص", re.I)


def classify(title: str | None) -> str | None:
    """نوعُ الحدث من عنوان الإفصاح: ‎reduction · paid · bonus · increase (بلا نوع) — أو لا شيء."""
    t = str(title or "")
    if _REDUCTION.search(t):
        return "reduction"
    if _PAID.search(t):
        return "paid"
    if _BONUS.search(t):
        return "bonus"
    if _INCREASE.search(t):
        # بيعُ كسور الأسهم لا يكون إلّا من منحة (حقوقُ الأولوية تُعوَّض بعنوانها) — فهو نوعٌ لا مجهول
        return "bonus" if _FRACTION.search(t) else "increase"
    return None


def effective(title: str | None) -> bool:
    """أيدلّ العنوانُ على حدثٍ نُفِّذ (لا توصيةٍ ولا طلبٍ ولا دعوة)؟"""
    return bool(_EFFECTIVE.search(str(title or "")))


def resolve(events: list[dict]) -> list[dict]:
    """«زيادةُ رأس المال» بلا نوع (نتائجُ الجمعية · المستجدّات) ترث نوعَ أقرب حدثٍ مسمّى قبلها — التوصيةُ تسبق الإقرار."""
    ev = sorted((dict(e) for e in events if e.get("d")), key=lambda e: e["d"])
    for j, e in enumerate(ev):
        if e["k"] != "increase":
            continue
        d0 = date.fromisoformat(e["d"])
        for p in reversed(ev[:j]):
            if p["k"] in ("paid", "bonus") and (d0 - date.fromisoformat(p["d"])).days <= LINK_DAYS:
                e["k"] = p["k"]
                break
    return ev


def _store() -> dict:
    from app.services import lastgood
    return dict(lastgood.load(STORE) or {})


def events_of(symbol: str) -> list[dict]:
    s = re.sub(r"\D", "", str(symbol or ""))[:4]
    return resolve(((_store().get(s) or {}).get("ev")) or [])


def kind_after(symbol: str, as_of: str | None) -> dict | None:
    """أثقلُ حدثٍ **نافذٍ** بعد تاريخ آخر قوائم ← {kind, date, title}: الزيادةُ بمقابل أوّلاً (فيها نقدٌ غائب)، ثمّ المنحةُ
    والتخفيض. والمعلَنُ الذي لم يُنفَّذ لا يغيّر عدداً فلا يُحكم به."""
    if not as_of:
        return None
    after = [e for e in events_of(symbol) if e["d"] > str(as_of)[:10] and effective(e.get("t"))]
    for k in ("paid", "bonus", "reduction"):
        hit = [e for e in after if e["k"] == k]
        if hit:
            last = hit[-1]
            return {"kind": k, "date": last["d"], "title": last.get("t")}
    return None


def harvested(symbol: str) -> bool:
    s = re.sub(r"\D", "", str(symbol or ""))[:4]
    return bool((_store().get(s) or {}).get("h"))


async def harvest(symbols: list[str] | None = None, max_age_days: int = MAX_AGE_DAYS, pause: float = 1.5,
                  limit: int | None = None) -> dict:
    """يقرأ قائمةَ إفصاحات كلّ شركةٍ لم تُقرأ منذ ‎max_age_days ويحفظ أحداثَ رأس مالها — الأقدمُ قراءةً أوّلاً."""
    from app.services import lastgood
    from app.services.tadawul_disclosure import list_for
    if symbols is None:
        from app.data.market_universe import MARKET_UNIVERSE
        from app.data.universe import main_market, is_nomu
        symbols = [s for s in main_market(MARKET_UNIVERSE) if not is_nomu(s)]
    store = _store()
    cut = (date.today() - timedelta(days=max_age_days)).isoformat()
    due = sorted((re.sub(r"\D", "", str(s))[:4] for s in symbols), key=lambda s: (store.get(s) or {}).get("h") or "")
    due = [s for s in due if len(s) == 4 and ((store.get(s) or {}).get("h") or "") <= cut]
    if limit:
        due = due[:limit]
    done, failed, with_ev = 0, 0, 0
    for s in due:
        try:
            rows = await list_for(s, 80)
        except Exception as e:                                     # noqa: BLE001
            logger.debug("أحداثُ رأس المال {}: {}", s, e)
            rows = []
        if not rows:
            failed += 1                                            # الفراغُ تعذّرٌ لا «لا أحداث» — يُعاد في الجولة التالية
            await asyncio.sleep(pause)
            continue
        ev = [{"k": k, "d": str(r.get("date"))[:10], "t": str(r.get("title") or "")[:200]}
              for r in rows if r.get("date") and (k := classify(r.get("title")))]
        store = _store()                                           # لا يُكتب فوق ما حفظته عمليّةٌ أخرى أثناء الجولة
        store[s] = {"h": date.today().isoformat(), "ev": ev}
        lastgood.save(STORE, store)
        done += 1
        with_ev += bool(ev)
        await asyncio.sleep(pause)
    return {"due": len(due), "read": done, "failed": failed, "with_events": with_ev}


# ══ ‏D983: معاملُ التجزئة من نصّ الإفصاح ══ (المالك 2026-12-08: «يجب أن يوضّح التجزئةَ باسم تجزئة وبجانبها معاملُها الرسميّ مثل تريدنق فيو»)
# قِيس على الخادم (‏deliver_corp_events_probe): التعاونية (‏8010) — «منح سهمٍ واحدٍ لكلّ سهمين» و«عددُ الأسهم قبل الزيادة 150,000,000 · بعدها
# 225,000,000» في نصّ التوصية ونتائج الجمعية، والعنوانُ لا يحمل شيئاً منها. فالمعاملُ يُقرأ من المتن: عددُ الأسهم قبل وبعد أوّلاً (أدقّ)،
# ثمّ نسبةُ المنحة، ثمّ القيمةُ الاسمية — وما لا يُقرأ لا يُخمَّن («غير متوفّر»).
RATIO_TTL = 90 * 24 * 3600          # النسبةُ لا تتغيّر — تُحفظ ثلاثة أشهر في الكاش (وتُقرأ من جديد إن مُسح)
RATIO_YEARS = 3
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
    todo = sorted(todo, key=lambda e: (effective(e.get("t")), e["d"]), reverse=True)[:limit]
    rows = await list_for(s, 80)
    n = 0
    for e in todo:
        t = str(e.get("t") or "")
        url = next((r.get("url") for r in rows if r.get("date") == e["d"] and str(r.get("title") or "").startswith(t[:150])), None)
        if not url:
            continue
        d = await detail(url)
        if not d:
            continue
        cache.set(f"capev:ratio:{s}:{ev_key(e)}", parse_ratio(d.get("text")) or {}, RATIO_TTL)
        n += 1
    return n

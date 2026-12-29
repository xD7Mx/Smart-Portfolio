"""
Market Data Integration Layer — Smart Portfolio
==================================================
Adapter pattern: isolates external providers from the rest of the system.
Provider can be swapped from Settings without touching any other code.

Supported providers:
- Yahoo Finance (primary)
- Sahmak (secondary / Saudi market)
"""

from typing import Optional, List
import re
import yfinance as yf
import httpx
from loguru import logger
from app.core.config import settings


# ‏D999: نسخُ الشموع الاحتياطيّة على القرص (‏services/stale_store) — كانت 554 نسخةً في الذاكرة (141 م.ب على القرص وأضعافُها
# أجساماً حيّة) لا تُقرأ إلّا حين يرفض المزوّد؛ والقراءةُ والكتابةُ في خيطٍ جانبيّ فلا تُحبس الحلقة
async def _stale_get(key: str, max_age: float | None = None):
    import asyncio
    from app.services import stale_store
    return await asyncio.to_thread(stale_store.get, key, max_age or stale_store.MAX_AGE)


async def _stale_put(key: str, value) -> None:
    import asyncio
    from app.services import stale_store
    await asyncio.to_thread(stale_store.put, key, value)


# ─── Unified Price Model ──────────────────────────────────────

class PriceData:
    def __init__(self, symbol: str, price: float, change: float, change_pct: float, volume: float = 0,
                 day_low: float | None = None, day_high: float | None = None,
                 prev_close: float | None = None):
        self.symbol = symbol
        self.price = price
        self.change = change
        self.change_pct = change_pct
        self.volume = volume
        self.day_low = day_low
        self.day_high = day_high
        # الإغلاق السابق: `None` تعني أن المزوّد لم يُرسله — لا أنه صفر.
        # وعليه يتوقّف معنى `change_pct`: بلا إغلاقٍ سابق لا تغيّرَ يُقاس.
        self.prev_close = prev_close

    def to_dict(self):
        return {
            "symbol": self.symbol,
            "price": self.price,
            "change": self.change,
            "change_pct": self.change_pct,
            "volume": self.volume,
            "day_low": self.day_low,
            "day_high": self.day_high,
            "prev_close": self.prev_close,
        }


# ══ أرباحُ اثني عشرَ شهراً — بجمعٍ **مُتحقَّقٍ منه لكلّ رمز** ══ (D414)
# المحرّكُ يقرأ ربحيةَ سنةٍ ماضيةٍ في مضاعف الربحية وعندنا أرباعٌ أحدث.
# وجمعُ الأرباع صحيحٌ **إن كانت منفصلة**؛ فإن كانت تراكميةً من أوّل
# السنة (‏3M · 6M · 9M · 12M) ضاعف الجمعُ الربحَ مرّتين ونصفاً وأنتج
# مضاعفاً كاذباً ثمّ سعراً عادلاً كاذباً **يبدو سليماً** — وذاك أسوأُ
# من الامتناع.
#
# وقِيس على الكون بشاهدَين: النسبةُ المباشرةُ (‏ربعُ الختام ÷ السنويّ)
# ردّت ‎0.25 و‎0.40 وصفرَ تراكمية، والشاهدُ الثاني (تصاعدُ الأرباع داخل
# السنة) ردّ ‎371 غيرَ متصاعدةٍ مقابل ‎110 — والتراكميةُ متصاعدةٌ حتماً.
# لكنّ الشاهدَ المباشرَ لم يبلغ إلا ثلاثةَ رموز، فلا يُعمَّم حكمٌ على
# ‎273 من ثلاثة.
#
# فالتحقّقُ **لكلّ رمزٍ على حدة**: تُجمع أرباعُ سنةٍ كاملةٍ مضت
# وتُقارَن بسنويّها المنشور. فإن تطابقا في حدود العُشر فجمعُ هذا الرمز
# صحيحٌ ويُستعمل؛ وإلا فلا مجموعَ له ويبقى على السنويّ — ويُعلَن
# السببُ لا يُسكَت عنه.


def _ttm_from(quarters: list[dict], annual: list[dict]) -> dict | None:
    """أرباحُ اثني عشرَ شهراً — بصيغةٍ تناسب نمطَ الإفصاح السعوديّ (‏D417).

    ══ الشرطُ الأوّلُ كان لا يتحقّق أصلاً ══
    اشترطتُ «سنةً كاملةً بأربعةِ أرباع» يُتحقَّق بها من أنّ الصفوفَ
    منفصلة. وقِيس أثرُه: **3 من 273** فقط. والسببُ أنّ المُصدِرَ السعوديَّ
    يُفصح **ثلاثةَ أرباعٍ ثمّ قائمةً سنوية** — لا ربعَ رابعاً مستقلّاً.
    فبنيتُ حارساً على نمطِ إفصاحٍ غيرِ نمطِ هذا السوق، فامتنع عن الجميع.

    ══ والصيغةُ التي تناسبه ══
        اثنا عشرَ شهراً = السنويُّ الأخير
                        − أرباعُ العام الماضي المقابلة
                        + أرباعُ العام الجاري
    أي: نطرح من السنة ما مضى من نظيره ونضيف ما تحقّق. وهي الصيغةُ
    المعتادةُ في التحليل حيث لا يُفصَح الربعُ الرابع.

    ══ والتحقّقُ يبقى صارماً ══
    الخطرُ الأصليُّ باقٍ: لو كانت الصفوفُ **تراكميةً** من أوّل السنة
    لضاعف الطرحُ والجمعُ الرقمَ. فيُقاس على سنةِ الأساس نفسِها: مجموعُ
    أرباعها يجب أن يكون **دون** سنويّها — فالثلاثةُ أرباعٍ أقلُّ من
    السنة. وإن تجاوزه فالصفوفُ تراكميةٌ ويُرفَض الحساب بسببٍ مكتوب.
    """
    FLOW = ("revenue", "net_income", "operating_cash_flow", "capex",
            "free_cash_flow", "pretax_income", "ebit")
    qs = [r for r in (quarters or []) if r.get("as_of")]
    if not qs:
        return None
    ann = {}
    for r in (annual or []):
        d = str(r.get("as_of") or "")[:10]
        if d:
            ann[d[:4]] = r
    if not ann:
        return {"unverified": True,
                "note": "لا قائمةَ سنويةً يُبنى عليها حسابُ اثني عشرَ شهراً"}

    by_year: dict[str, dict[str, dict]] = {}
    for r in qs:
        d = str(r["as_of"])[:10]
        by_year.setdefault(d[:4], {})[d[5:10]] = r

    base_yr = max(ann)                       # أحدثُ سنةٍ منشورة
    cur_yr = str(int(base_yr) + 1)
    base_q = by_year.get(base_yr) or {}
    cur_q = by_year.get(cur_yr) or {}

    # ── التحقّق: أرباعُ سنةِ الأساس دون سنويّها (منفصلةٌ لا تراكمية) ──
    _bn = ann[base_yr].get("net_income")
    _qn = [v.get("net_income") for v in base_q.values()]
    if not isinstance(_bn, (int, float)) or not _bn or not _qn \
            or not all(isinstance(v, (int, float)) for v in _qn):
        return {"unverified": True,
                "note": (f"لم يُتحقَّق من انفصال الأرباع: سنةُ {base_yr} "
                         f"بلا صافي ربحٍ مقارَنٍ في أرباعها")}
    if sum(_qn) > abs(_bn) * 1.05:
        return {"unverified": True,
                "note": (f"أرباعُ {base_yr} مجموعُها {sum(_qn):,.0f} يتجاوز "
                         f"سنويَّها {_bn:,.0f} — صفوفٌ تراكميةٌ لا تُجمَع")}

    # ── الأرباعُ المتقابلة: ما نُشر هذا العامَ وله نظيرٌ في سنة الأساس ──
    pairs = sorted(k for k in cur_q if k in base_q)
    if not pairs:
        return {"unverified": True,
                "note": (f"لا ربعَ من {cur_yr} له نظيرٌ في {base_yr} — "
                         f"فلا يُطرَح نظيرٌ ولا يُضاف")}

    out: dict = {"as_of": f"{cur_yr}-{max(pairs)}",
                 "basis": (f"سنويُّ {base_yr} − أرباعُ {base_yr} المقابلة "
                           f"+ أرباعُ {cur_yr}"),
                 "quarters": [f"{cur_yr}-{k}" for k in pairs],
                 "verified_on": base_yr}
    for k in FLOW:
        a = ann[base_yr].get(k)
        cur = [cur_q[q].get(k) for q in pairs]
        prev = [base_q[q].get(k) for q in pairs]
        if isinstance(a, (int, float)) \
                and all(isinstance(v, (int, float)) for v in cur + prev):
            out[k] = a - sum(prev) + sum(cur)

    last = cur_q[max(pairs)]
    for k in ("equity", "total_assets", "total_liabilities", "total_debt"):
        v = last.get(k)
        if isinstance(v, (int, float)):
            out[k] = v

    # ══ وعددُ الأسهم يُختار بتحقّقٍ لا يُؤخذ كما جاء ══ (D418)
    # قِيس بعد رفع التغطية إلى ‎71%: أرباحٌ صحيحةُ الحساب وربحيةُ سهمٍ
    # مستحيلة — ‎1030 بـ‎1,975.73 و‎1201 بـ‎−2,990.28 لأسهمٍ بعشرات
    # الريالات. والبسطُ سليمٌ والمقامُ معطوب: عددُ أسهمٍ بوحدةٍ مغلوطةٍ
    # في صفّ الربع (ألفاً بدل وحدة، أو حقلٌ لم يُفهَم).
    # فبوّابةُ السعر ترفض الناتجَ لاحقاً — لكنّها تُسقِط الرمزَ إلى
    # السنويّ **صامتاً**، والعلاجُ أن يُصحَّح المقامُ لا أن يُرمى الرقم.
    #
    # والقاعدة: عددُ الأسهم لا يتغيّر إلا بإجراءِ شركةٍ معلَن، فقفزةٌ
    # تتجاوز النصفَ بين الربع وسنةِ الأساس ليست نموّاً بل خطأُ وحدة.
    # فيُقدَّم صفٌّ **غيرُ موسومٍ بعيبٍ** ويطابق سنةَ الأساس، وإلا
    # فأسهمُ السنة نفسِها — ويُعلَن أيُّهما استُعمل.
    _base_sh = ann[base_yr].get("shares_outstanding")
    _cands = [("الربع", last), ("سنةُ الأساس", ann[base_yr])]
    for _name, _row in _cands:
        _sh = _row.get("shares_outstanding")
        if not isinstance(_sh, (int, float)) or _sh <= 0:
            continue
        if _row.get("shares_unit_gap") or _row.get("shares_mismatch"):
            continue
        if (_name == "الربع" and isinstance(_base_sh, (int, float))
                and _base_sh > 0 and abs(_sh - _base_sh) / _base_sh > 0.5):
            continue                      # قفزةٌ لا يفسّرها إجراءُ شركة
        out["shares_outstanding"] = _sh
        out["shares_from"] = _name
        break
    # ══ ولا تُحسب الربحيةُ هنا ══ (D418-ب)
    # حُسبت هنا أوّلاً بمقامٍ من صفّ الربع، فخرجت ‎34 من ‎195 بالمئات —
    # وعلاجُها بالسقوط إلى السنويّ **زادها** (‏1050: من ‎1.95 إلى
    # ‎2,210). فالمخزَنُ غيرُ موثوقٍ في هذا الحقل، والمحرّكُ يملك مقاماً
    # اجتاز شروطَ القوائم أصلاً — ذاك الذي بُنيت عليه الدفترية.
    # فيُسلَّم **صافي الربح** وحدَه، وتُحسب الربحيةُ هناك بمقامٍ واحدٍ
    # مُتحقَّقٍ منه. ورقمان لمعنًى واحدٍ يتناقضان حتماً.
    return out


# ══ قارئُ حقولِ ياهو واحدٌ للمسارَين ══ (D428)
# كان دالّةً محلّيةً في `get_financials` وحدَها، ويُناديها
# `_quarterly_from_summary` كذلك — فيرفع `NameError` كلّما وصلها التنفيذ،
# ويسقط الربعيُّ من ملخّص الاقتباس بلا خبر. فصار تعريفاً واحداً للمسارَين.
def _last_close(meta: dict, ts: list, closes: list, highs: list, lows: list) -> list:
    """‏D1126: ياهو يُفرغ إغلاقَ آخر جلسةٍ من شمعتها اليوميّة في ساعات الليل (قِيس 2026-12-23 على QQQ وSPY وTQQQ وUPRO: أعلاها وأدناها وحجمُها حاضرةٌ وإغلاقُها فارغ)،
    والإغلاقُ الرسميُّ في الردّ نفسِه (‏regularMarketPrice بوقته). فيُؤخذ منه متى كان ليومها وبين أدناها وأعلاها — وما سوى آخر شمعةٍ لا يُملأ."""
    from datetime import datetime, timezone
    px, at = meta.get("regularMarketPrice"), meta.get("regularMarketTime")
    if not closes or len(closes) != len(ts) or closes[-1] is not None or not isinstance(px, (int, float)) or not isinstance(at, (int, float)) or px <= 0:
        return closes
    day = lambda t: datetime.fromtimestamp(t, tz=timezone.utc).date()      # noqa: E731
    hi, lo = (x[-1] if len(x) == len(ts) else None for x in (highs, lows))
    if day(at) != day(ts[-1]) or hi is None or lo is None or not lo - .02 <= px <= hi + .02:
        return closes
    return [*closes[:-1], px]


def _raw(d, *path):
    cur = d
    for p in path:
        if not isinstance(cur, dict):
            return None
        cur = cur.get(p)
    if isinstance(cur, dict):
        cur = cur.get("raw")
    return cur if isinstance(cur, (int, float)) else None


def _set_book_value(p: dict) -> None:
    """القيمة الدفترية للسهم = حقوق الملكية ÷ عدد الأسهم.

    وهي **للسهم** لا للشركة عن قصد: حقوق الملكية معروضةٌ أصلاً في الجدول،
    فتكرارها باسمٍ آخر لا يضيف شيئاً. والقيمة الدفترية للسهم هي التي تُقارَن
    بالسعر مباشرةً — وهي المعنى المتداول للمصطلح في تداول.

    ولا تُحسب إلا من سطرين حقيقيين في القائمة نفسها. غياب أحدهما يترك الخانة
    فارغة تُقرأ «—»؛ ولا يُستعاض عنه بعدد الأسهم الحاليّ لأن ذلك يقيس سنةً
    قديمة بمقامٍ من اليوم فيُنتج رقماً لا يخصّ أيّ سنة.
    """
    if p.get("book_value") is not None:
        return  # سطرٌ مُبلَّغ من المصدر — لا يُداس باشتقاق
    eq, sh = p.get("equity"), p.get("shares_outstanding")

    # ══ عددُ الأسهم يُشتقّ من سنته لا من اليوم ══ (D177)
    # كان الصفُّ يبقى فارغاً في أكثر السنوات لأنّ ياهو لا يُبلّغ متوسّطَ
    # الأسهم لكلّ سنة. وعددُ أسهم السنة موجودٌ ضمنياً في قائمتها نفسِها:
    #     صافي الربح ÷ ربحية السهم = عددُ الأسهم
    # وكلا الطرفين من **السنة نفسِها**، فلا يقع الخطأ الذي حُذّر منه أعلاه
    # (قياسُ سنةٍ قديمة بمقامٍ من اليوم).
    # ويُشترط ربحٌ موجبٌ وربحيةٌ موجبة: القسمةُ عند الخسارة تُخرج عدداً
    # سالباً، والقسمةُ على ربحيةٍ قاربت الصفر تُضخّم العددَ بلا معنى.
    if not sh and eq is not None:
        ni, eps = p.get("net_income"), p.get("eps")
        if (isinstance(ni, (int, float)) and isinstance(eps, (int, float))
                and ni > 0 and eps > 0.01):
            sh = ni / eps
            p["shares_derived"] = True

    p["book_value"] = round(eq / sh, 2) if eq is not None and sh else None


def _needs_supplement(periods: list[dict]) -> bool:
    """Should we spend a scarce Sahmak call on this symbol? With the new
    Tadawul panel (Buffett quality / Lynch PEG / analyst consensus / ROE /
    payout) every input comes from Yahoo — so Yahoo is the primary source and
    Sahmak is a fallback ONLY for depth: fewer than 3 years (the CAGR / PEG /
    consistency frameworks need history). The old working-capital trigger is
    gone: Altman's Z-Score / liquidity ratios are no longer decision inputs,
    so a missing current-assets line no longer justifies burning quota. This
    sharply cuts Sahmak usage against the 100/day cap."""
    return not periods or len(periods) < 3


def _investing_rows(symbol: str) -> list[dict]:
    """صفوفُ الملفّ الذي صدّره المالكُ من حسابه — قراءةُ قرصٍ لا شبكة.

    وغيابُ الملفّ حالةٌ عادية: يُعاد فراغٌ ويعمل التطبيقُ كما كان.
    """
    try:
        from app.services import investing_store
        return investing_store.financial_periods(symbol)
    except Exception:                                             # noqa: BLE001
        return []


def _merge_supplement(target: list[dict], extra: list[dict]) -> None:
    """Field-level merge of a supplement source (Sahmak) into `target`
    (Yahoo) IN PLACE — Phase B. Two effects:
      1. a year the target lacks entirely is appended (as before), and
      2. a field the target has as None in a year the source DOES report is
         filled from the source — so a company Yahoo left with blank gross
         profit / operating income / working-capital lines still gets a full
         multi-year picture, and Altman / Piotroski-trend stop abstaining.
    Never overwrites a real Yahoo value; only fills genuine gaps. Fields
    filled from the supplement are tracked per period under `_supplemented`."""
    by_year = {p["year"]: p for p in target if p.get("year")}
    for e in extra or []:
        yr = e.get("year")
        if not yr:
            continue
        if yr not in by_year:
            e.setdefault("source", "sahmak")
            target.append(e)
            by_year[yr] = e
            continue
        row = by_year[yr]
        for k, v in e.items():
            if k in ("year", "source") or v is None:
                continue
            if row.get(k) is None:
                row[k] = v
                row.setdefault("_supplemented", []).append(k)


# ─── Yahoo Finance Adapter ────────────────────────────────────

def _persist_valuation(symbol: str, data: dict) -> None:
    """حفظ حقول التقييم في مخزن الأساسيات الدائم (`market:fundamentals`).

    الرمز يُخزَّن مجرّداً من اللاحقة (`2222` لا `2222.SR`) — بنفس مفتاح مخزن
    التوزيعات، وإلا ظهر للشركة الواحدة سجلّان لا يجد الفرز أحدهما."""
    from datetime import datetime, timezone
    # ══ عائدُ التوزيعات يُثبَّت كغيره ══ (D223)
    # كان خارج القائمة، فيعيش في الكاش ثلاثين يوماً ثمّ يزول. والفرزُ حينها
    # يسقط إلى حسابنا الخاصّ (توزيعُ ١٢ شهراً ÷ السعر) بينما صفحةُ السهم
    # تقرأ رقمَ المزوّد — فرقمان لمعنًى واحد في شاشتين، وهو خطٌّ أحمر.
    # ══ ما يُشتقّ من السعر يحتاج مقياسَه لا نتيجتَه ══ (D239)
    # المكرّرُ ومضاعفُ الدفترية **دالّتا سعر**: يتغيّران كلَّ يومٍ وإن لم
    # تتغيّر الشركة. فتخزينُ نتيجتِهما يعني أن الفرزَ يعرض مكرّرَ أمسِ
    # بسعر اليوم. فيُخزَّن معهما **مقياسا الشركة** — ربحيةُ السهم والقيمةُ
    # الدفترية — ليُعاد الحسابُ عند التقديم بالسعر الحاضر بلا نداء.
    # وحدّا العام يُخزَّنان لأنهما مصدرُ صفحة السهم نفسُه، فلا يُقاسان
    # مرّةً من تاريخٍ ومرّةً من المزوّد.
    keep = {k: data.get(k) for k in
            ("target_mean_price", "pe_ratio", "price_to_book", "roe",
             "book_value", "dividend_yield", "eps",
             "week52_high", "week52_low")
            if data.get(k) is not None}
    if not keep:
        return
    from app.services.content_engine import _fund_store_put
    keep["val_asof"] = datetime.now(timezone.utc).date().isoformat()
    _fund_store_put(symbol.split(".")[0], keep)


# ══ إطاراتُ الرسم (ملاحظةُ المالك 2026-10-09) ══ طولُ الشمعة لا طولُ المدّة — كتريدنق فيو
BAR_FRAMES = ("1h", "4h", "1d", "1wk", "1mo")
TASI_HOURS_RANGE = "2y"     # ‏D663: أطولُ مدًى قِيس لساعات ^TASI.SR في ياهو (d661_d662_door)


def four_hour(rows: list, saudi: bool = True) -> list:
    """شموعُ ساعة ← أربع ساعات. جلسةُ الرياض 10:00–15:00 فشمعتان كما في تريدنق فيو: 10:00 و14:00."""
    out: list = []
    for r in rows:
        day, hm = str(r["date"])[:10], str(r["date"])[11:16] or "00:00"
        h = int(hm[:2])
        start = (10 + 4 * ((h - 10) // 4)) if saudi and h >= 10 else 4 * (h // 4)
        key = f"{day} {start:02d}:00"
        if out and out[-1]["date"] == key:
            b = out[-1]
            b["high"], b["low"], b["close"] = max(b["high"], r["high"]), min(b["low"], r["low"]), r["close"]
            b["volume"] = (b.get("volume") or 0) + (r.get("volume") or 0)
        else:
            out.append({**r, "date": key})
    return out


def monthly(rows: list) -> list:
    """شموعٌ يومية أو أسبوعية ← شهرية (فتحُ أوّل شمعة · أعلى · أدنى · إغلاقُ آخر شمعة)."""
    out: list = []
    for r in rows:
        m = str(r["date"])[:7]
        if out and str(out[-1]["date"])[:7] == m:
            b = out[-1]
            b["high"], b["low"], b["close"] = max(b["high"], r["high"]), min(b["low"], r["low"]), r["close"]
            b["volume"] = (b.get("volume") or 0) + (r.get("volume") or 0)
            if r.get("basis"):
                b["basis"] = r["basis"]
        else:
            out.append({**r, "date": f"{m}-01"})
    return out


# ══ شموعٌ كتريدنق فيو ══ (D713 · بلاغُ المالك: «الشموعُ يومٌ وأسبوعٌ وشهر لكنّها ليست حقيقية مثل تريدنق فيو»)
# قِيس (‏bars_real_door · run 38595783271): اليوميُّ حقيقيٌّ ويطابق جلسةَ «تداول» الرسمية، لكنّ **الشهريّ** من ياهو كان يُؤرَّخ
# بتاريخ UTC لمنتصف ليل الرياض — فيقع الشهرُ في آخر يومٍ من الشهر الذي قبله، ويُلحق ياهو يومَ اليوم نقطةً مستقلّة فينقسم الشهرُ
# الجاري شمعتين (الراجحي: «2026-09-30» لأكتوبر حتى الأمس ثمّ «2026-10-14» يومُ اليوم وحده). والأسبوعيُّ مؤرَّخٌ بآخر أيّامه،
# وتريدنق فيو يؤرّخ الشمعةَ بأوّل أيّامها. والشمعةُ الجارية كانت تتجمّد بذاكرة يوم.
from datetime import timezone as _tz_, timedelta as _td_
_RIYADH_TZ = _tz_(_td_(hours=3))


def riyadh_months(points: list) -> list:
    """نقاطُ ياهو الشهرية ← شمعةٌ لكلّ شهرٍ بتقويم الرياض، مؤرَّخةٌ بأوّل يومه، والشهرُ الجاري واحدٌ لا اثنان."""
    from datetime import datetime
    dated = []
    for p in points or []:
        t = p.get("time")
        d = datetime.fromtimestamp(int(t), tz=_RIYADH_TZ).date().isoformat() if isinstance(t, (int, float)) and t else str(p.get("date"))[:10]
        dated.append({**p, "date": d})
    return monthly(sorted(dated, key=lambda r: r["date"]))


def week_start(rows: list) -> list:
    """الشمعةُ الأسبوعية مؤرَّخةٌ بأوّل أسبوع التداول (الأحد) كتريدنق فيو — لا بآخر يومٍ فيه."""
    import datetime as _dt
    out = []
    for r in rows or []:
        d = _dt.date.fromisoformat(str(r["date"])[:10])
        out.append({**r, "date": (d - _dt.timedelta(days=(d.weekday() + 1) % 7)).isoformat()})
    return out


def live_tail(rows: list, snap: dict | None, day: str | None, tf: str) -> list:
    """الشمعةُ الجارية من جلسة «تداول» الرسمية (افتتاحٌ · أعلى · أدنى · سعر) — تتحرّك مع التداول كتريدنق فيو.
    اليومُ يُكتب كما هو، والأسبوعُ والشهرُ يمتدّان بأعلاه وأدناه ويُغلقان بسعره؛ وفترةٌ جديدةٌ تُفتح شمعةً جديدة. لا يُمسّ ما قبلها."""
    import datetime as _dt
    if not rows or not snap or not day or tf not in ("1d", "1wk", "1mo"):
        return rows
    c, h, l = snap.get("price"), snap.get("day_high"), snap.get("day_low")
    if not (isinstance(c, (int, float)) and c > 0 and isinstance(h, (int, float)) and isinstance(l, (int, float)) and h >= l > 0):
        return rows
    o = snap.get("day_open") if isinstance(snap.get("day_open"), (int, float)) and snap.get("day_open") > 0 else c
    d = _dt.date.fromisoformat(day[:10])
    key = (d.isoformat() if tf == "1d" else
           (d - _dt.timedelta(days=(d.weekday() + 1) % 7)).isoformat() if tf == "1wk" else f"{day[:7]}-01")
    rows = [dict(r) for r in rows]
    last = rows[-1]
    lk = str(last["date"])[:10]
    if lk == key:
        if tf == "1d":
            last.update(open=o, high=h, low=l, close=c)
        else:
            last.update(high=max(last["high"], h), low=min(last["low"], l), close=c)
    elif key > lk:
        rows.append({"date": key, "open": o, "high": h, "low": l, "close": c, "volume": snap.get("volume") or 0})
    return rows


class YahooFinanceAdapter:
    """
    Wraps yfinance to provide a consistent interface.
    """
    name = "yahoo_finance"

    async def get_price(self, symbol: str) -> Optional[PriceData]:
        from app.services.usage_tracker import record, can_call
        from app.services import cache

        # Serve from cache if fetched within the last 15 min — no provider call at all.
        ck = f"price:yahoo:{symbol}"
        cached = cache.get(ck)
        if cached is not None:
            return cached

        if not can_call("yahoo"):
            logger.warning("Yahoo: daily quota reached — skipping call to stay within free tier.")
            return None
        try:
            record("yahoo")
            # Direct call to Yahoo's public chart API — far more reliable than the
            # yfinance library. Falls back to query2 when query1 rate-limits (429).
            result = None
            headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
            async with httpx.AsyncClient(timeout=10, headers=headers) as client:
                for host in ("query1", "query2"):
                    try:
                        r = await client.get(
                            f"https://{host}.finance.yahoo.com/v8/finance/chart/{symbol}?range=1d&interval=1d"
                        )
                        if r.status_code == 200:
                            result = r.json().get("chart", {}).get("result")
                            if result:
                                break
                    except Exception:
                        continue
            if not result:
                return None
            meta = result[0].get("meta", {})
            price = meta.get("regularMarketPrice")
            prev = meta.get("chartPreviousClose") or meta.get("previousClose")
            if price is None:
                return None
            price = float(price)
            # ══ صفرٌ مختلَق ══
            # كان الإغلاق السابق الغائب يُستبدل بالسعر نفسه، فيخرج التغيّر
            # صفراً — أي أن التطبيق **يؤكّد أن السهم لم يتحرّك** وهو لا يعلم.
            # والفرق ظاهرٌ للمالك: مؤشّرٌ صاعد يُعرض محايداً بلا سبب.
            # فيُحفظ الغياب كما هو (`prev_close = None`)، ويبقى `change_pct`
            # صفراً للتوافق مع ما يقرؤه بقيّة التطبيق حسابياً — ومن أراد
            # الصدق قرأ `prev_close` وعرف أن الصفر لا مرجع له.
            had_prev = prev is not None
            prev = float(prev) if prev else price
            change = price - prev
            change_pct = (change / prev * 100) if prev else 0
            day_low = meta.get("regularMarketDayLow")
            day_high = meta.get("regularMarketDayHigh")
            volume = meta.get("regularMarketVolume")
            data = PriceData(symbol, price, change, change_pct,
                              volume=float(volume) if volume is not None else 0,
                              day_low=float(day_low) if day_low is not None else None,
                              day_high=float(day_high) if day_high is not None else None,
                              prev_close=prev if had_prev else None)
            cache.set(ck, data, cache.PRICE_TTL)
            return data
        except Exception as e:
            logger.warning(f"YahooFinance: failed for {symbol}: {e}")
            return None

    async def get_prices(self, symbols: List[str]) -> dict:
        """Concurrent batch quotes (bounded) — sequential fetching of a whole-
        market list (≈400 symbols × ~0.5-1s each) took MINUTES, longer than
        the frontend's 30s request timeout, which is why the market scan
        could never complete inline. 15 at a time finishes the full Tadawul
        in ~15-25s while staying gentle on Yahoo."""
        import asyncio
        sem = asyncio.Semaphore(15)

        async def one(symbol: str):
            async with sem:
                data = await self.get_price(symbol)
                return symbol, (data.to_dict() if data else None)

        pairs = await asyncio.gather(*(one(s) for s in symbols))
        return {s: d for s, d in pairs if d}

    async def _fetch_chart_points(self, symbol: str, range_: str, interval: str) -> list:
        """One raw chart request → deduped, sorted OHLC points. Never raises —
        returns [] on any failure so the caller can try a coarser interval."""
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
        result = None
        try:
            async with httpx.AsyncClient(timeout=12, headers=headers) as client:
                for host in ("query1", "query2"):
                    try:
                        r = await client.get(
                            f"https://{host}.finance.yahoo.com/v8/finance/chart/{symbol}?range={range_}&interval={interval}"
                        )
                        if r.status_code == 200:
                            result = r.json().get("chart", {}).get("result")
                            if result:
                                break
                    except Exception:
                        continue
        except Exception:
            return []
        if not result:
            return []
        res = result[0]
        ts = res.get("timestamp") or []
        q = (res.get("indicators", {}).get("quote") or [{}])[0]
        closes = q.get("close") or []
        opens = q.get("open") or []
        highs = q.get("high") or []
        lows = q.get("low") or []
        vols = q.get("volume") or []
        from datetime import datetime, timezone
        def g(arr, i):
            v = arr[i] if i < len(arr) else None
            return round(float(v), 3) if v is not None else None
        by_date: dict = {}
        if ts and interval == "1d" and not symbol.upper().endswith(".SR"):   # ‏D1126
            closes = _last_close(res.get("meta") or {}, ts, closes, highs, lows)
        for i, t in enumerate(ts):
            c = g(closes, i)
            if c is None:
                continue
            date = datetime.fromtimestamp(t, tz=timezone.utc).date().isoformat()
            # Some symbols (notably indices) occasionally repeat a timestamp
            # for a given interval — keep only the first bar per date so the
            # chart library never sees duplicate/out-of-order times (which
            # collapses the whole series down to a single visible candle).
            if date in by_date:
                continue
            by_date[date] = {
                "date": date,
                "time": int(t),
                "open": g(opens, i) if g(opens, i) is not None else c,
                "high": g(highs, i) if g(highs, i) is not None else c,
                "low": g(lows, i) if g(lows, i) is not None else c,
                "close": c,
                "volume": int(vols[i]) if i < len(vols) and vols[i] is not None else 0,
            }
        return sorted(by_date.values(), key=lambda p: p["time"])

    async def get_history(self, symbol: str, range_: str = "3mo") -> Optional[list]:
        """Daily close history for charts — cached 24h (one provider call per
        symbol per day at most).

        ‏D1224 (المالك 2026-12-29: «نحاول قدر ما نقدر أن نخلي جيجا فاضية… ونستفيد من الستوريج»): كان التاريخُ نفسُه في الذاكرة مرّتين —
        يومُه (‏hist:yahoo) واحتياطُه (‏hist:stale)، ‏283 رمزاً و‎16‎ م.ب على القرص ونحوُ ‎64‎ أجساماً حيّة. فصار نسخةً واحدةً مضغوطةً على القرص:
        دون يومٍ تُعاد كما هي، وبعده يُطلب الجديد، ومتى تعذّر أُعيدت حتى أسبوعين."""
        from app.services.usage_tracker import record, can_call
        from app.services import cache
        ck = f"hist:yahoo:{symbol}:{range_}:v5"
        cached = await _stale_get(ck, cache.HISTORY_TTL)
        if cached is not None:
            return cached
        # ══ آخرُ تاريخٍ صالحٍ حين تنفد الحصّة ══ (D530)
        # نفدت حصّةُ ياهو اليومية بمسحات النشر فعاد التاريخُ None: الرسمُ بلا
        # حركة سعر والتحليلُ الفنيُّ «يتطلب تاريخاً». والتاريخُ اليوميُّ لا يفسد
        # في يوم — فتُحفَظ نسختُه أسبوعين وتُقدَّم متى تعذّر الجلب.
        if not can_call("yahoo"):
            return await _stale_get(ck)
        record("yahoo")
        # Daily bars can come back mostly null/duplicated for some tickers
        # (notably indices like ^TASI.SR) — same reason the real Yahoo
        # Finance UI itself switches to a coarser interval for long windows.
        # Try progressively coarser intervals until one actually yields a
        # usable number of real bars, instead of silently showing one
        # giant candle with an empty gap.
        default_interval = "1wk" if range_ in ("2y", "5y") else "1mo" if range_ in ("10y", "max") else "1d"
        candidates = {"1d": ["1d", "1wk", "1mo"], "1wk": ["1wk", "1mo"], "1mo": ["1mo"]}[default_interval]
        points: list = []
        # D465: أسبوعُ ياهو للسوق السعودي من الإثنين إلى الأحد بتوقيت الرياض،
        # فتقع جلسةُ الأحد في الأسبوع السابق، ويُكرَّر الأسبوعُ الجاري شمعةً
        # جزئيةً ثانية. فتُبنى الأسبوعيةُ من اليومية: الأحدُ إلى الخميس —
        # أسبوعُ تداول وتريدنق فيو نفسُه.
        if default_interval == "1wk" and symbol.upper().endswith(".SR"):
            from app.services.tasi_history import weekly as _weekly
            daily = await self._fetch_chart_points(symbol, range_, "1d")
            if len(daily) >= 20:
                points = _weekly(daily)
        if len(points) < 5:
            for interval in candidates:
                points = await self._fetch_chart_points(symbol, range_, interval)
                if len(points) >= 5:
                    break
        # Some symbols (confirmed live for ^TASI.SR) only ever have a single
        # day of history on Yahoo's free chart API across every range and
        # interval — a real data-availability limit, not something a coarser
        # interval can fix. One candle would be misleading, so treat it the
        # same as "no history" and let the UI say so honestly.
        if len(points) < 2:
            return await _stale_get(ck)
        await _stale_put(ck, points)
        return points

    async def daily_base(self, symbol: str, range_: str = "5y") -> list:
        """اليوميُّ النظيف — أساسُ اليوم والأسبوع وما يُجمَّع منهما (‏D735): بلا تكرارِ تاريخٍ ولا خاناتِ عطل."""
        from app.services.usage_tracker import record, can_call
        from app.services import cache, bars as B
        ck, stale_k = f"bars:yahoo:{symbol}:daily:{range_}:v3", f"bars:stale:{symbol}:daily:{range_}:v3"
        hit = cache.get(ck)
        if hit is not None:
            return hit
        if not can_call("yahoo"):
            return await _stale_get(stale_k) or []
        record("yahoo")
        pts = B.clean_daily(await self._fetch_chart_points(symbol, range_, "1d"))
        if len(pts) < 2:
            return await _stale_get(stale_k) or []
        cache.set(ck, pts, 5 * 60)
        await _stale_put(stale_k, pts)                          # ‏D999: على القرص لا في الذاكرة
        return pts

    async def get_bars(self, symbol: str, tf: str) -> list:
        """إطاراتُ الرسم كتريدنق فيو — أيُّ إطار (‏D735 · المالك: «خيارُ تخصيصٍ في الأطر، مثلاً 6 ساعات»): دقائقُ وساعاتٌ وأيامٌ
        وأسابيعُ وشهور. المختارُ طولُ الشمعة، والمدّةُ ما يكفيه؛ ويُجمَّع من أقرب أساسٍ حقيقيّ (‏services/bars).

        الأسبوعُ من اليوميّ بتقويم سوقه (الأحد–الخميس للسعوديّ)، والساعاتُ مثبَّتةٌ بأوّل شمعةٍ في يومها (الرياض 10:00 ⇒ أربعُ
        ساعات = 10:00 و14:00). والأوقاتُ بتوقيت الرياض «YYYY-MM-DD HH:MM» كما يقرؤها الرسم."""
        from app.services.usage_tracker import record, can_call
        from app.services import cache, bars as B
        spec = B.parse_tf(tf)
        if not spec:
            return []
        n, unit = spec
        ck, stale_k = f"bars:yahoo:{symbol}:{n}{unit}:v4", f"bars:stale:{symbol}:{n}{unit}:v4"
        hit = cache.get(ck)
        if hit is not None:
            return hit
        if unit in ("d", "wk"):
            daily = await self.daily_base(symbol, "10y")
            pts = B.bucket_n(daily, n) if unit == "d" else B.bucket_n(B.weeks(daily, symbol.upper().endswith(".SR")), n)
            ttl = 5 * 60
        else:
            if not can_call("yahoo"):
                return await _stale_get(stale_k) or []
            record("yahoo")
            # ‏D747: عقدُ الخيار عمرُه قصير — والمزوّدُ يرفض له المدى الطويل (قِيس: ‎5m/60d و‎60m/2y فارغان واليوميُّ حاضر)، فيُطلب بمدًى يناسبه
            opt = bool(re.match(r"^[A-Z]{1,6}\d{6}[CP]\d{8}$", symbol.upper()))
            if unit == "m":
                base = 30 if n % 30 == 0 else 15 if n % 15 == 0 else 5 if n % 5 == 0 else 1
                rng = ("5d" if base == 1 else "1mo") if opt else ("7d" if base == 1 else "60d")
                rows = await self._base_rows(symbol, base, rng, "1d" if base == 1 else "5d", opt)
                pts, ttl = (B.bucket_intraday(rows, n, B.session_mode(symbol), base) if n != base else rows), 60
            elif unit == "h":
                rows = await self._base_rows(symbol, 60, "3mo" if opt else "2y", "5d", opt)
                pts, ttl = (B.bucket_intraday(rows, n * 60, B.session_mode(symbol)) if n > 1 else rows), 2 * 60
            else:
                pts, ttl = B.bucket_n(riyadh_months(await self._fetch_chart_points(symbol, "max", "1mo")), n), 10 * 60
        pts = B.finalize(pts)
        if len(pts) < 2:
            return await _stale_get(stale_k) or []
        cache.set(ck, pts, ttl)
        await _stale_put(stale_k, pts)                          # ‏D999: على القرص لا في الذاكرة
        return pts

    async def _base_rows(self, symbol: str, base: int, rng: str, tail_rng: str, opt: bool = False) -> list:
        """أساسُ الإطارات دون اليوم (شموعُ {base} دقيقة) — ‏D821: قِيس على الخادم (‏perf_door_d814) أنّ «أربع ساعات» يستغرق 5 ثوانٍ
        كلّما انقضت دقيقتا مخبّئه: كلُّ إطارٍ يُنزّل تاريخَه كلَّه من جديد (سنتان من الساعات)، والساعةُ والأربعُ تنزّلانه مرّتين.
        فالأساسُ واحدٌ للإطارات كلّها مخبّأٌ ثلاثةَ أيام، ويُجدَّد بذيله وحده (آخرُ أيامٍ قليلة) يُلحَم به من أوّل شمعةٍ فيه — وإن لم
        يلتقِ الذيلُ بالأساس (فجوة) أو غاب الأساسُ نُزّل التاريخُ كلُّه كما كان."""
        from app.services import cache, bars as B
        nb, u = (1, "h") if base == 60 else (base, "m")
        bk = f"bars:base:{symbol}:{nb}{u}:{rng}:v1"
        old = None if opt else cache.get(bk)
        if old and cache.get(bk + ":fresh"):                      # جُدِّد للتوّ (إطارٌ آخرُ على الأساس نفسِه) — بلا نداء
            return old
        rows: list = []
        if old and len(old) >= 20:
            tail = B.clean_intraday(await self._fetch_intraday(symbol, tail_rng, f"{base}m"))
            if tail and str(tail[0]["date"]) <= str(old[-1]["date"]):
                cut = str(tail[0]["date"])
                rows = B.clean_intraday([r for r in old if str(r["date"]) < cut] + tail)
        if not rows:
            rows = B.clean_intraday(await self._fetch_intraday(symbol, rng, f"{base}m"))
        if rows and not opt:
            cache.set(bk, rows[-B.MAX_BARS:], 3 * 24 * 3600)            # ثلاثةُ أيام تعبر العطلة — والذاكرةُ ضيّقة (‏D724)
            cache.set(bk + ":fresh", True, 60 if u == "m" else 2 * 60)   # حداثتُه كحداثة إطاره
        return rows

    async def _fetch_hourly(self, symbol: str, range_: str) -> list:
        return await self._fetch_intraday(symbol, range_, "60m")

    async def _fetch_intraday(self, symbol: str, range_: str, interval: str = "60m") -> list:
        """شموعٌ دون اليوم (‏1m · 5m · 15m · 30m · 60m) بتوقيت الرياض — لا تُدمج في يومٍ واحد كما يفعل `_fetch_chart_points`."""
        from datetime import datetime, timezone, timedelta
        res = None
        try:
            async with httpx.AsyncClient(timeout=12, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}) as client:
                for host in ("query1", "query2"):
                    try:
                        r = await client.get(f"https://{host}.finance.yahoo.com/v8/finance/chart/{symbol}?range={range_}&interval={interval}")
                        if r.status_code == 200 and (r.json().get("chart", {}).get("result")):
                            res = r.json()["chart"]["result"][0]
                            break
                    except Exception:
                        continue
        except Exception:
            return []
        if not res:
            return []
        riyadh = timezone(timedelta(hours=3))
        q = (res.get("indicators", {}).get("quote") or [{}])[0]
        cols = {k: q.get(k) or [] for k in ("open", "high", "low", "close", "volume")}
        rows, seen = [], set()
        for i, t in enumerate(res.get("timestamp") or []):
            vals = [cols[k][i] if i < len(cols[k]) else None for k in ("open", "high", "low", "close", "volume")]
            if any(v is None for v in vals[:4]):
                continue
            d = datetime.fromtimestamp(t, tz=riyadh).strftime("%Y-%m-%d %H:%M")
            if d in seen:
                continue
            seen.add(d)
            rows.append({"date": d, "open": round(float(vals[0]), 3), "high": round(float(vals[1]), 3),
                         "low": round(float(vals[2]), 3), "close": round(float(vals[3]), 3), "volume": vals[4] or 0})
        return sorted(rows, key=lambda x: x["date"])

    async def get_intraday(self, symbol: str) -> list:
        """شموعُ 15 دقيقة لآخر جلسة (D465) — لصفوف لوحة D7M: 4س · 1س · 15د.

        سكربتُ المالك يقرأ هذه الإطاراتِ بـ`request.security`، والشموعُ
        اليوميةُ لا تُغني عنها. ياهو يسلّمها للأسهم السعودية وتاسي (15د لخمسة
        أيام). تُردّ جلسةُ آخر يومٍ بتوقيت الرياض وحدها، وتُخبَّأ خمسَ دقائق.
        """
        from app.services.usage_tracker import record, can_call
        from app.services import cache
        from datetime import datetime, timezone, timedelta
        ck = f"intraday:yahoo:{symbol}:15m:v1"
        hit = cache.get(ck)
        if hit is not None:
            return hit
        if not can_call("yahoo"):
            return []
        record("yahoo")
        res = None
        try:
            async with httpx.AsyncClient(timeout=12, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}) as client:
                for host in ("query1", "query2"):
                    try:
                        r = await client.get(f"https://{host}.finance.yahoo.com/v8/finance/chart/{symbol}?range=5d&interval=15m")
                        if r.status_code == 200 and (r.json().get("chart", {}).get("result")):
                            res = r.json()["chart"]["result"][0]
                            break
                    except Exception:
                        continue
        except Exception:
            return []
        if not res:
            return []
        ts = res.get("timestamp") or []
        q = (res.get("indicators", {}).get("quote") or [{}])[0]
        riyadh = timezone(timedelta(hours=3))
        rows = []
        cols = {k: q.get(k) or [] for k in ("open", "high", "low", "close", "volume")}
        for i, t in enumerate(ts):
            vals = [cols[k][i] if i < len(cols[k]) else None for k in ("open", "high", "low", "close", "volume")]
            if any(v is None for v in vals[:4]):
                continue
            rows.append({"time": int(t), "day": datetime.fromtimestamp(t, tz=riyadh).date().isoformat(),
                         "open": float(vals[0]), "high": float(vals[1]), "low": float(vals[2]),
                         "close": float(vals[3]), "volume": float(vals[4] or 0)})
        if not rows:
            return []
        last = rows[-1]["day"]
        out = [r for r in rows if r["day"] == last]
        cache.set(ck, out, 300)
        return out

    # Yahoo quoteSummary now needs a cookie + crumb pair; we fetch it once and
    # reuse it (cached ~1h). This unlocks the full fundamentals + statements.
    async def _crumb(self):
        from app.services import cache
        c = cache.get("yahoo:crumb")
        if c is not None:
            return c
        try:
            headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
            async with httpx.AsyncClient(timeout=10, headers=headers, follow_redirects=True) as client:
                await client.get("https://fc.yahoo.com")  # sets consent cookies
                r = await client.get("https://query2.finance.yahoo.com/v1/test/getcrumb")
                if r.status_code == 200 and r.text and "<" not in r.text:
                    pair = (r.text.strip(), dict(client.cookies))
                    cache.set("yahoo:crumb", pair, 60 * 60)
                    return pair
        except Exception as e:
            logger.debug(f"Yahoo crumb fetch failed: {e}")
        return None

    async def _quote_summary(self, symbol: str, modules: str):
        """Raw quoteSummary result dict for the given modules (query1→query2)."""
        crumb = await self._crumb()
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
        cookies = crumb[1] if crumb else {}
        params = f"modules={modules}&formatted=false"
        if crumb:
            params += f"&crumb={crumb[0]}"
        async with httpx.AsyncClient(timeout=14, headers=headers, cookies=cookies, follow_redirects=True) as client:
            for host in ("query1", "query2"):
                try:
                    r = await client.get(
                        f"https://{host}.finance.yahoo.com/v10/finance/quoteSummary/{symbol}?{params}"
                    )
                    if r.status_code == 200:
                        result = (r.json().get("quoteSummary", {}).get("result") or [None])[0]
                        if result:
                            return result
                except Exception:
                    continue
        return None

    async def get_asset_profile(self, symbol: str) -> Optional[dict]:
        """نبذة النشاط + الإدارة التنفيذية من وحدة assetProfile.

        تحذير توثيقي مهمّ: companyOfficers هي **الإدارة التنفيذية** (رئيس
        تنفيذي · مالي · تشغيل) وليست **مجلس الإدارة** — وهما جهتان مختلفتان
        نظاماً. Yahoo لا يُوفّر تشكيل المجالس، وتداول تنشره في الإفصاحات بلا
        واجهة برمجية. فأي عرضٍ لهؤلاء يجب أن يُسمّى «الإدارة التنفيذية» بصدق،
        وأعضاء المجلس مصدرهم إدخال المالك وحده.

        النبذة إنجليزية من هذا المصدر — تُترجَم في طبقةٍ أعلى وتُوسَم بذلك.
        الحقول مخزَّنة شهرياً: بيانات لا تتغيّر إلا نادراً."""
        from app.services import cache
        from app.services.usage_tracker import record, can_call
        # تطبيع الرمز هنا لا عند المُنادي: رموز تداول أرقامٌ مجرّدة (1120) وYahoo
        # يعرفها بلاحقة السوق (1120.SR). كان المُنادي يمرّر الرمز خاماً فيردّ
        # Yahoo لا شيء، فتظهر «نبذة عن الشركة» فارغةً أبداً لكل شركة سعودية —
        # ويُقرأ ذلك كأن Yahoo لا يوفّر البيانات، وهو يوفّرها.
        s = (symbol or "").strip().upper()
        if s.isdigit():
            s = f"{s}.SR"
        symbol = s
        ck = f"profile:yahoo:{symbol}"
        cached = cache.get(ck)
        if cached is not None:
            return cached
        if not can_call("yahoo"):
            return None
        record("yahoo")
        try:
            result = await self._quote_summary(symbol, "assetProfile")
            ap = (result or {}).get("assetProfile") or {}
            if not ap:
                return None
            officers = []
            for o in (ap.get("companyOfficers") or []):
                name = (o.get("name") or "").strip()
                if not name:
                    continue
                officers.append({"name": name, "title": (o.get("title") or "").strip()})
            out = {
                "summary_en": (ap.get("longBusinessSummary") or "").strip() or None,
                "website": (ap.get("website") or "").strip() or None,
                "industry": (ap.get("industry") or "").strip() or None,
                "employees": ap.get("fullTimeEmployees"),
                # الإدارة التنفيذية — لا مجلس الإدارة. الاسم صريح كي لا يُخلطا.
                "executives": officers,
            }
            if any(v for v in out.values()):
                cache.set(ck, out, 30 * 24 * 60 * 60)
                return out
        except Exception as e:
            logger.warning(f"assetProfile failed for {symbol}: {e}")
        return None

    async def get_dividends(self, symbol: str) -> Optional[dict]:
        """Dividend history (every distributed year — D541) + inferred frequency + next ex/pay date.
        Cached 24h."""
        from app.services import cache
        from app.services.usage_tracker import record, can_call
        ck = f"div:yahoo:{symbol}:all"          # D541: كلُّ السنوات — مفتاحٌ جديدٌ لا يرث العشرَ القديمة
        cached = cache.get(ck)
        if cached is not None:
            return cached
        if not can_call("yahoo"):
            return None
        from datetime import datetime, timezone
        history = []
        try:
            record("yahoo")
            headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
            async with httpx.AsyncClient(timeout=12, headers=headers, follow_redirects=True) as client:
                res = None
                for host in ("query1", "query2"):
                    try:
                        r = await client.get(f"https://{host}.finance.yahoo.com/v8/finance/chart/{symbol}?range=max&interval=1mo&events=div")
                        if r.status_code == 200:
                            res = (r.json().get("chart", {}).get("result") or [None])[0]
                            if res:
                                break
                    except Exception:
                        continue
            if res:
                divs = (res.get("events", {}) or {}).get("dividends", {}) or {}
                for _, d in divs.items():
                    ts = d.get("date"); amt = d.get("amount")
                    if ts and amt:
                        dt = datetime.fromtimestamp(ts, tz=timezone.utc)
                        history.append({"date": dt.date().isoformat(), "year": dt.year, "amount": round(float(amt), 4)})
                history.sort(key=lambda x: x["date"])
        except Exception as e:
            logger.warning(f"Yahoo dividends failed for {symbol}: {e}")

        # frequency + next dates from quoteSummary
        ex_date = pay_date = None
        try:
            sq = await self._quote_summary(symbol, "summaryDetail,calendarEvents")
            if sq:
                sd = sq.get("summaryDetail", {})
                ce = sq.get("calendarEvents", {})
                def dt(v):
                    if isinstance(v, dict):
                        v = v.get("raw")
                    if isinstance(v, (int, float)):
                        return datetime.fromtimestamp(v, tz=timezone.utc).date().isoformat()
                    return None
                ex_date = dt(sd.get("exDividendDate"))
                pay_date = dt(ce.get("dividendDate"))
        except Exception:
            pass

        # infer frequency from per-year counts over the last 5 years
        from collections import Counter
        recent_years = [h["year"] for h in history if h["year"] >= (datetime.now().year - 5)]
        per_year = Counter(recent_years)
        counts = sorted(per_year.values())
        freq = None
        if counts:
            med = counts[len(counts) // 2]
            freq = {4: "ربع سنوي", 2: "نصف سنوي", 1: "سنوي", 3: "ثلاث مرات سنوياً"}.get(med, "غير منتظم")

        out = {"symbol": symbol, "history": history[-40:], "frequency": freq,
               "ex_date": ex_date, "pay_date": pay_date}
        if history or ex_date:
            cache.set(ck, out, 24 * 60 * 60)
        return out

    async def get_earnings_dates(self, symbol: str) -> Optional[dict]:
        """التاريخ القادم لإعلان النتائج المالية (Yahoo calendarEvents.earnings)
        — تاريخ مُهيكل مسبق التحديد، وهو تصنيف أساسي في مفكرة أرقام المدفوعة.
        مجاني، مُخزَّن ٢٤ساعة، ومحكوم بحصّة ياهو (يُعيد None عند نفادها)."""
        from app.services import cache
        from app.services.usage_tracker import record, can_call
        from datetime import datetime, timezone
        ck = f"earn:yahoo:{symbol}"
        cached = cache.get(ck)
        if cached is not None:
            return cached
        if not can_call("yahoo"):
            return None
        record("yahoo")
        try:
            sq = await self._quote_summary(symbol, "calendarEvents")
        except Exception as e:
            logger.warning(f"Yahoo earnings failed for {symbol}: {e}")
            return None
        if not sq:
            return None
        ce = (sq.get("calendarEvents") or {}).get("earnings") or {}
        raw_dates = ce.get("earningsDate") or []
        def dt(v):
            if isinstance(v, dict):
                v = v.get("raw")
            if isinstance(v, (int, float)):
                return datetime.fromtimestamp(v, tz=timezone.utc).date().isoformat()
            return None
        dates = sorted({d for d in (dt(x) for x in raw_dates) if d})
        if not dates:
            return None
        today = datetime.now(timezone.utc).date().isoformat()
        next_date = next((d for d in dates if d >= today), dates[-1])
        # **مؤكَّدٌ أم متوقَّع؟** المصدر يقولها صراحةً في `isEarningsDateEstimate`،
        # وكنّا نقرأ التاريخ ونرمي وصفه — فتُعرض المواعيد كلّها في المفكرة
        # بوصف «المتوقّع» ولو كانت مُعلَنةً رسميّاً. وهذا ما شكا منه المالك:
        # مفكرةٌ تقول توقّعات وهو يريد إعلانات. الوصف يُحفظ الآن ويُعرض كما هو.
        est = ce.get("isEarningsDateEstimate")
        # وموعد مكالمة النتائج — إعلانٌ رسميّ آخر يستحقّ الظهور.
        call_raw = ce.get("earningsCallDate") or []
        call_dates = sorted({d for d in (dt(x) for x in call_raw) if d})
        next_call = next((d for d in call_dates if d >= today), None)
        out = {"symbol": symbol, "next_date": next_date, "dates": dates,
               "is_estimate": bool(est) if est is not None else None,
               "next_call": next_call}
        cache.set(ck, out, 24 * 60 * 60)
        return out

    async def get_company_info(self, symbol: str) -> Optional[dict]:
        from app.services import cache
        from app.services.usage_tracker import record, can_call
        # Fundamentals barely change — cached for 30 days, so this hits the provider
        # at most once a month per company (matches how often the data actually updates).
        ck = f"fund:yahoo:{symbol}"
        cached = cache.get(ck)
        if cached is not None:
            return cached
        if not can_call("yahoo"):
            return None

        def _num(d, *path):
            cur = d
            for p in path:
                if not isinstance(cur, dict):
                    return None
                cur = cur.get(p)
            if isinstance(cur, dict):
                cur = cur.get("raw")
            return cur if isinstance(cur, (int, float)) else None

        try:
            record("yahoo")
            modules = ("financialData,defaultKeyStatistics,summaryDetail,price,"
                       "assetProfile,earnings")
            res = await self._quote_summary(symbol, modules)
            data = None
            if res:
                fd = res.get("financialData", {})
                ks = res.get("defaultKeyStatistics", {})
                sd = res.get("summaryDetail", {})
                pr = res.get("price", {})
                ap = res.get("assetProfile", {})
                pct = lambda v: round(v * 100, 2) if isinstance(v, (int, float)) else None
                data = {
                    "symbol": symbol,
                    "name": pr.get("longName") or pr.get("shortName"),
                    "sector": ap.get("sector"),
                    "industry": ap.get("industry"),
                    "market_cap": _num(pr, "marketCap") or _num(sd, "marketCap"),
                    "revenue": _num(fd, "totalRevenue"),
                    "net_income": _num(ks, "netIncomeToCommon"),
                    "ebitda": _num(fd, "ebitda"),
                    "eps": _num(ks, "trailingEps"),
                    "forward_eps": _num(ks, "forwardEps"),
                    "book_value": _num(ks, "bookValue"),
                    "price_to_book": _num(ks, "priceToBook"),
                    "operating_cash_flow": _num(fd, "operatingCashflow"),
                    "free_cash_flow": _num(fd, "freeCashflow"),
                    "total_cash": _num(fd, "totalCash"),
                    "total_debt": _num(fd, "totalDebt"),
                    "debt_to_equity": _num(fd, "debtToEquity"),
                    "current_ratio": _num(fd, "currentRatio"),
                    "quick_ratio": _num(fd, "quickRatio"),
                    "gross_margin": pct(_num(fd, "grossMargins")),
                    "operating_margin": pct(_num(fd, "operatingMargins")),
                    "profit_margin": pct(_num(fd, "profitMargins")),
                    "roe": pct(_num(fd, "returnOnEquity")),
                    "roa": pct(_num(fd, "returnOnAssets")),
                    "revenue_growth": pct(_num(fd, "revenueGrowth")),
                    "earnings_growth": pct(_num(fd, "earningsGrowth")),
                    "pe_ratio": _num(sd, "trailingPE"),
                    "forward_pe": _num(sd, "forwardPE"),
                    "peg_ratio": _num(ks, "pegRatio"),
                    "ev_to_ebitda": _num(ks, "enterpriseToEbitda"),
                    "dividend_yield": pct(_num(sd, "dividendYield")),
                    "dividend_per_share": _num(sd, "dividendRate"),
                    "payout_ratio": pct(_num(sd, "payoutRatio")),
                    "beta": _num(sd, "beta"),
                    "week52_low": _num(sd, "fiftyTwoWeekLow"),
                    "week52_high": _num(sd, "fiftyTwoWeekHigh"),
                    "avg_volume": _num(sd, "averageVolume") or _num(sd, "averageDailyVolume3Month"),
                    "target_mean_price": _num(fd, "targetMeanPrice"),
                    "recommendation": fd.get("recommendationKey"),
                    "current_price": _num(fd, "currentPrice"),
                }

            # Fallback to yfinance if quoteSummary was blocked.
            if not data or not data.get("name"):
                def _fetch():
                    info = yf.Ticker(symbol).info
                    pctm = lambda k: round(info.get(k, 0) * 100, 2) if info.get(k) else None
                    return {
                        "symbol": symbol, "name": info.get("longName") or info.get("shortName"),
                        "sector": info.get("sector"), "industry": info.get("industry"),
                        "market_cap": info.get("marketCap"), "revenue": info.get("totalRevenue"),
                        "net_income": info.get("netIncomeToCommon"), "ebitda": info.get("ebitda"),
                        "eps": info.get("trailingEps"), "forward_eps": info.get("forwardEps"),
                        "book_value": info.get("bookValue"), "price_to_book": info.get("priceToBook"),
                        "operating_cash_flow": info.get("operatingCashflow"),
                        "free_cash_flow": info.get("freeCashflow"),
                        "total_cash": info.get("totalCash"), "total_debt": info.get("totalDebt"),
                        "debt_to_equity": info.get("debtToEquity"),
                        "current_ratio": info.get("currentRatio"), "quick_ratio": info.get("quickRatio"),
                        "gross_margin": pctm("grossMargins"), "operating_margin": pctm("operatingMargins"),
                        "profit_margin": pctm("profitMargins"), "roe": pctm("returnOnEquity"),
                        "roa": pctm("returnOnAssets"), "revenue_growth": pctm("revenueGrowth"),
                        "earnings_growth": pctm("earningsGrowth"), "pe_ratio": info.get("trailingPE"),
                        "forward_pe": info.get("forwardPE"),
                        "peg_ratio": info.get("pegRatio"), "ev_to_ebitda": info.get("enterpriseToEbitda"),
                        "dividend_yield": pctm("dividendYield"),
                        "dividend_per_share": info.get("dividendRate"), "payout_ratio": pctm("payoutRatio"),
                        "beta": info.get("beta"), "week52_low": info.get("fiftyTwoWeekLow"),
                        "week52_high": info.get("fiftyTwoWeekHigh"),
                        "avg_volume": info.get("averageVolume"),
                        "target_mean_price": info.get("targetMeanPrice"),
                        "recommendation": info.get("recommendationKey"),
                        "current_price": info.get("currentPrice"),
                    }
                import asyncio
                data = await asyncio.wait_for(asyncio.to_thread(_fetch), timeout=12)

            if data and data.get("name"):
                cache.set(ck, data, cache.FUNDAMENTALS_TTL)
                # تثبيت حقول التقييم في المخزن الدائم — بلا أي نداء إضافي:
                # هذه الجلبة وقعت لسببٍ آخر أصلاً (صفحة شركة، حوكمة، مسحة
                # ليلية)، ونحن نلتقط ثمرتها في الطريق. وبدون التثبيت تضيع بعد
                # ٣٠ يوماً فلا تكتمل تغطية «فرز الأسهم» أبداً — وهي العلّة
                # نفسها التي عولجت سابقاً في توزيعات السهم.
                try:
                    _persist_valuation(symbol, data)
                except Exception:
                    pass
                return data
        except Exception as e:
            logger.warning(f"YahooFinance company info failed for {symbol}: {e}")
        return None

    # Real endpoint (used internally by Yahoo's own site and by yfinance for
    # multi-year statements) that carries much deeper annual history than the
    # quoteSummary "incomeStatementHistory" module, which Yahoo has trimmed to
    # 1-2 periods for most Tadawul tickers. Each "type" comes back as its own
    # item in the result list; merged here by asOfDate (year).
    async def _fundamentals_timeseries(self, symbol: str, years: int = 4,
                                       freq: str = "annual") -> list:
        """قوائمُ مالية من مصدر ياهو الزمنيّ — سنويةً أو ربعية.

        ‏`freq`: «annual» أو «quarterly». والمصدر نفسه يقدّم الاثنين بأسماء
        حقولٍ تختلف في البادئة وحدها (‏annualTotalRevenue ↔
        quarterlyTotalRevenue)، فبُدِّلت البادئة ولم يُكتب مسارٌ ثانٍ —
        مساران لمصدرٍ واحد يفترقان يوماً ما.
        والفرق الجوهريّ في المفتاح: السنويّ يُفهرَس بالسنة، والربعيّ لا
        يصحّ فهرسته بها (أربعةُ صفوفٍ تدهس بعضها). فالمفتاح هو تاريخ
        القياس كاملاً، ويُسمّى الصفُّ باسمه الربعيّ (‏2026 ر٢).
        """
        import time
        quarterly = freq == "quarterly"
        pfx = "quarterly" if quarterly else "annual"
        types = [
            f"{pfx}TotalRevenue", f"{pfx}NetIncomeCommonStockholders", f"{pfx}NetIncome",
            f"{pfx}DilutedEPS", f"{pfx}BasicEPS",
            f"{pfx}StockholdersEquity", f"{pfx}TotalLiabilitiesNetMinorityInterest", f"{pfx}TotalAssets",
            f"{pfx}OperatingCashFlow", f"{pfx}CashAndCashEquivalents", f"{pfx}EndCashPosition",
            f"{pfx}CapitalExpenditure", f"{pfx}FreeCashFlow",
            f"{pfx}EBIT", f"{pfx}InterestExpense",
            # Added for the Financial Feature Engine (governance redesign) — margins,
            # liquidity ratios, dilution and dividend-growth all need these raw lines.
            f"{pfx}GrossProfit", f"{pfx}OperatingIncome", f"{pfx}CostOfRevenue",
            f"{pfx}CurrentAssets", f"{pfx}CurrentLiabilities", f"{pfx}Inventory",
            f"{pfx}TotalDebt", f"{pfx}CashDividendsPaid",
            f"{pfx}DilutedAverageShares", f"{pfx}BasicAverageShares",
            # ══ بنودُ الأطر القطاعية ══ (بأمر المالك: جودةٌ استثمارية)
            # ليست عامّةً كسابقتها، بل يطلبها إطارُ نشاطٍ بعينه:
            #   • البنوك (‏CAMELS): صافي دخل العمولات ومخصّص خسائر الائتمان
            #     — منهما هامشُ العمولة وتكلفةُ المخاطر.
            #   • الصناديق العقارية (‏NAREIT): الإهلاك والإطفاء ومكاسب بيع
            #     العقار — منها الأموالُ من العمليات (‏FFO).
            # وهي بنودٌ عاديّة في القوائم لا بنودٌ رقابية، فتصل من المصدر
            # نفسه بلا مصدرٍ جديد. وما لم يصل منها يبقى «خارج النطاق».
            f"{pfx}NetInterestIncome", f"{pfx}InterestIncome",
            f"{pfx}CreditLossesProvision",
            f"{pfx}DepreciationAndAmortization",
            f"{pfx}DepreciationAmortizationDepletion",
            f"{pfx}GainLossOnSaleOfPPE",
        ]
        crumb = await self._crumb()
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
        cookies = crumb[1] if crumb else {}
        period2 = int(time.time())
        period1 = period2 - years * 366 * 24 * 60 * 60
        params = {
            "symbol": symbol,
            "type": ",".join(types),
            "period1": period1,
            "period2": period2,
        }
        if crumb:
            params["crumb"] = crumb[0]
        by_year: dict[int, dict] = {}
        async with httpx.AsyncClient(timeout=14, headers=headers, cookies=cookies, follow_redirects=True) as client:
            for host in ("query2", "query1"):
                try:
                    r = await client.get(
                        f"https://{host}.finance.yahoo.com/ws/fundamentals-timeseries/v1/finance/timeseries/{symbol}",
                        params=params,
                    )
                    if r.status_code != 200:
                        continue
                    results = ((r.json().get("timeseries") or {}).get("result")) or []
                    if not results:
                        continue
                    for item in results:
                        for key, rows in item.items():
                            if key in ("meta",) or not isinstance(rows, list):
                                continue
                            for row in rows:
                                if not isinstance(row, dict):
                                    continue
                                date = row.get("asOfDate")
                                val = row.get("reportedValue")
                                val = val.get("raw") if isinstance(val, dict) else val
                                if not date or not isinstance(val, (int, float)):
                                    continue
                                # السنويّ يُفهرَس بالسنة، والربعيّ بتاريخ
                                # القياس كاملاً — وإلا دهست أرباعُ السنة
                                # الواحدة بعضها وبقي ربعٌ واحد منها.
                                bucket = str(date) if quarterly else int(str(date)[:4])
                                by_year.setdefault(bucket, {})[key] = val
                                # تاريخ الإقفال يُحفظ للسنويّ أيضاً: السنة
                                # المالية تُقفل في ديسمبر عند أكثر شركات
                                # تداول، ولا تُقفل كذلك عند كلّها. فيُقرأ
                                # الشهر من المصدر ولا يُفترض.
                                by_year[bucket]["_as_of"] = str(date)
                    if by_year:
                        break
                except Exception as e:
                    logger.debug(f"fundamentals-timeseries failed for {symbol} via {host}: {e}")
                    continue

        out = []
        for bucket, d in by_year.items():
            # اسمُ الفترة: السنة للسنويّ، و«2026 ر٢» للربعيّ — الربع يُشتقّ
            # من شهر تاريخ القياس لا يُفترض، فالسنة المالية قد لا تبدأ في
            # يناير وتُنسب الأرباع إلى شهورها الفعلية.
            if quarterly:
                y, mth = int(str(bucket)[:4]), int(str(bucket)[5:7])
                year = f"{y} ر{(mth - 1) // 3 + 1}"
            else:
                year = bucket
            revenue = d.get(f"{pfx}TotalRevenue")
            net_income = d.get(f"{pfx}NetIncomeCommonStockholders") or d.get(f"{pfx}NetIncome")
            equity = d.get(f"{pfx}StockholdersEquity")
            total_liab = d.get(f"{pfx}TotalLiabilitiesNetMinorityInterest")
            total_assets = d.get(f"{pfx}TotalAssets")
            op_cf = d.get(f"{pfx}OperatingCashFlow")
            capex = d.get(f"{pfx}CapitalExpenditure")
            # FCF: prefer Yahoo's own reported figure; else derive from cash
            # generated by operations minus what was reinvested in capex
            # (capex is reported as a negative outflow, hence the addition).
            fcf = d.get(f"{pfx}FreeCashFlow")
            if fcf is None and op_cf is not None and capex is not None:
                fcf = op_cf + capex
            ebit = d.get(f"{pfx}EBIT")
            interest_expense = d.get(f"{pfx}InterestExpense")
            out.append({
                "year": year,
                "as_of": str(bucket) if quarterly else d.get("_as_of"),
                "revenue": revenue,
                "net_income": net_income,
                "eps": d.get(f"{pfx}DilutedEPS") or d.get(f"{pfx}BasicEPS"),
                "equity": equity,
                "debt_ratio": round(total_liab / total_assets, 2) if total_liab and total_assets else None,
                "operating_cash_flow": op_cf,
                "ending_cash": d.get(f"{pfx}CashAndCashEquivalents") or d.get(f"{pfx}EndCashPosition"),
                "capex": capex,
                "free_cash_flow": fcf,
                "interest_coverage": round(ebit / interest_expense, 2) if ebit and interest_expense else None,
                # Raw lines for the Financial Feature Engine — kept alongside the
                # already-derived ratios above rather than replacing them.
                "total_assets": total_assets,
                "total_liabilities": total_liab,
                "gross_profit": d.get(f"{pfx}GrossProfit"),
                "operating_income": d.get(f"{pfx}OperatingIncome"),
                "cost_of_revenue": d.get(f"{pfx}CostOfRevenue"),
                "current_assets": d.get(f"{pfx}CurrentAssets"),
                "current_liabilities": d.get(f"{pfx}CurrentLiabilities"),
                "inventory": d.get(f"{pfx}Inventory"),
                "total_debt": d.get(f"{pfx}TotalDebt"),
                "dividends_paid": d.get(f"{pfx}CashDividendsPaid"),
                "shares_outstanding": d.get(f"{pfx}DilutedAverageShares") or d.get(f"{pfx}BasicAverageShares"),
                # بنودُ الأطر القطاعية — تبقى None لمن لا يُبلّغها، ويقرأها
                # `sector_metrics` فيمتنع عن الاشتقاق بدل أن يخمّنه.
                "net_interest_income": d.get(f"{pfx}NetInterestIncome"),
                "interest_income": d.get(f"{pfx}InterestIncome"),
                "credit_loss_provision": d.get(f"{pfx}CreditLossesProvision"),
                "depreciation": (d.get(f"{pfx}DepreciationAndAmortization")
                                 or d.get(f"{pfx}DepreciationAmortizationDepletion")),
                "gain_on_asset_sale": d.get(f"{pfx}GainLossOnSaleOfPPE"),
            })
        for p in out:
            _set_book_value(p)
        out.sort(key=lambda p: p["year"])
        return out

    async def _quarterly_from_summary(self, symbol: str) -> list[dict]:
        """الأرباعُ من ملخّص الاقتباس — الموضع الثاني الذي يحملها.

        الوحداتُ الربعية موجودةٌ في الملخّص نفسه الذي نقرأ منه السنويَّ
        احتياطاً، فلا مصدرَ جديد ولا نداءَ إضافيّ في مسارٍ آخر.
        """
        res = await self._quote_summary(
            symbol,
            "incomeStatementHistoryQuarterly,balanceSheetHistoryQuarterly,"
            "cashflowStatementHistoryQuarterly")
        if not res:
            return []
        inc = (res.get("incomeStatementHistoryQuarterly") or {}).get("incomeStatementHistory") or []
        bal = (res.get("balanceSheetHistoryQuarterly") or {}).get("balanceSheetStatements") or []
        cf = (res.get("cashflowStatementHistoryQuarterly") or {}).get("cashflowStatements") or []
        if not (inc or bal or cf):
            return []

        def _asof(stmt) -> str | None:
            d = stmt.get("endDate", {})
            raw = d.get("raw") if isinstance(d, dict) else None
            if not raw:
                return None
            from datetime import datetime, timezone
            return datetime.fromtimestamp(raw, tz=timezone.utc).strftime("%Y-%m-%d")

        out: list[dict] = []
        for i in range(min(8, max(len(inc), len(bal), len(cf)))):
            inc_i = inc[i] if i < len(inc) else {}
            bal_i = bal[i] if i < len(bal) else {}
            cf_i = cf[i] if i < len(cf) else {}
            asof = _asof(inc_i) or _asof(bal_i) or _asof(cf_i)
            if not asof:
                continue
            y, mth = int(asof[:4]), int(asof[5:7])
            op_cf = _raw(cf_i, "totalCashFromOperatingActivities")
            capex = _raw(cf_i, "capitalExpenditures")
            total_liab = _raw(bal_i, "totalLiab")
            total_assets = _raw(bal_i, "totalAssets")
            out.append({
                "year": f"{y} ر{(mth - 1) // 3 + 1}",
                "as_of": asof,
                "revenue": _raw(inc_i, "totalRevenue"),
                "net_income": _raw(inc_i, "netIncome"),
                "equity": _raw(bal_i, "totalStockholderEquity"),
                "debt_ratio": (round(total_liab / total_assets, 2)
                               if total_liab and total_assets else None),
                "operating_cash_flow": op_cf,
                "capex": capex,
                "free_cash_flow": (op_cf + capex) if (op_cf is not None and capex is not None) else None,
                "total_assets": total_assets,
                "total_liabilities": total_liab,
                "gross_profit": _raw(inc_i, "grossProfit"),
                "operating_income": _raw(inc_i, "operatingIncome"),
                "cost_of_revenue": _raw(inc_i, "costOfRevenue"),
                "source": "yahoo-summary",
            })
        for p in out:
            _set_book_value(p)
        return out

    async def get_quarterly_financials(self, symbol: str) -> Optional[dict]:
        """القوائم الربعية — مسارٌ مستقلّ عن السنويّ عمداً.

        السنويُّ يُغذّي محرّك الحوكمة والدرجات، وله مسارُ تكميلٍ ومخزنٌ
        وحصصُ نداءات مضبوطة. فإقحامُ الربعيّ فيه كان سيُعرّض ما تُبنى عليه
        الأحكام لتغييرٍ لا يخصّه. والربعيّ هنا للعرض وحده: يُقرأ من المصدر
        الزمنيّ نفسه، ويُخزَّن أسبوعاً — أقصرَ من السنويّ لأن الربع يتبدّل
        أربع مرّاتٍ في السنة لا مرّة.
        """
        from app.services import cache, lastgood
        ck = f"stmtq:{symbol}"
        cached = cache.get(ck)
        if cached is not None:
            return cached
        disk = lastgood.load(ck, max_age_seconds=7 * 24 * 60 * 60)
        if disk is not None:
            cache.set(ck, disk, 7 * 24 * 60 * 60)
            return disk
        try:
            periods = await self._fundamentals_timeseries(symbol, years=3,
                                                          freq="quarterly")
        except Exception as e:                                    # noqa: BLE001
            logger.warning(f"Quarterly financials failed for {symbol}: {e}")
            return None
        if not periods:
            # ══ مسارُ احتياطٍ للربعيّ ══ (بأمر المالك)
            # وجد المالك شركاتٍ لها قوائمُ سنوية ولا ربعية. والسنويُّ له
            # مساران عند المصدر: السلسلةُ الزمنية، ثم ملخّصُ الاقتباس عند
            # فشلها. أمّا الربعيُّ فكان على مسارٍ واحد — فإن لم يُبلّغه
            # المصدرُ في السلسلة سقط كلُّه، لا لأنه غير موجود بل لأننا لم
            # نسأل عنه في الموضع الثاني.
            # والوحدات هنا هي الوحدات الربعية من الملخّص نفسه
            # (‏incomeStatementHistoryQuarterly وأخواتها)، لا مصدرٌ جديد.
            periods = await self._quarterly_from_summary(symbol)
        if not periods:
            return None
        periods = sorted(periods, key=lambda p: p.get("as_of") or "")[-8:]
        out = {"periods": periods, "years": [p["year"] for p in periods],
               "frequency": "quarterly"}
        cache.set(ck, out, 7 * 24 * 60 * 60)
        lastgood.save(ck, out)
        return out

    async def get_financials(self, symbol: str, allow_supplement: bool = True) -> Optional[dict]:
        """Multi-year income/balance/cashflow rows for the governance report —
        this IS the basis the AI score is derived from, so real multi-year
        depth matters here, not just the latest snapshot.

        Tries the deeper fundamentals-timeseries endpoint first (the same one
        Yahoo's own site and yfinance use for 3+ years of history); falls
        back to the shallower quoteSummary statement modules only if that
        returns nothing.

        Sahmak (the scarce 100/day source) is spent SURGICALLY: only when
        `allow_supplement` is True (never during the ~395-company market-wide
        scan) AND Yahoo actually left a gap the experts need (working-capital
        lines, or fewer than 3 years) — see _needs_supplement. Result is
        cached 30 days in memory AND persisted to disk (lastgood), so a
        restart reuses it instead of re-burning Yahoo/Sahmak quota."""
        from app.services import cache, lastgood
        from app.services.usage_tracker import record, can_call
        ck = f"stmt:{symbol}"
        cached = cache.get(ck)
        if cached is not None:
            return cached
        # Disk cache (survives restarts) — statements change only quarterly,
        # so a 30-day-old persisted copy is authoritative and costs no calls.
        disk = lastgood.load(ck, max_age_seconds=cache.FUNDAMENTALS_TTL)
        if disk is not None:
            cache.set(ck, disk, cache.FUNDAMENTALS_TTL)
            return disk
        if not can_call("yahoo"):
            return None

        try:
            record("yahoo")
            deep_periods = await self._fundamentals_timeseries(symbol)
            if len(deep_periods) >= 2:
                for p in deep_periods:
                    p.setdefault("source", "yahoo")
                # ══ المستورَدُ أوّلاً: مجّانيٌّ ومحلّيٌّ ولا يمسّ حصّة ══
                # ويُعاد تقديرُ الحاجة بعده، فلا يُنفَق نداءُ «سهمك» على
                # فجوةٍ سدّها ملفُّ المالك. وياهو يبقى المزوّد: الدمجُ
                # يملأ الفراغَ ولا يستبدل رقماً (‏_merge_supplement).
                _merge_supplement(deep_periods, _investing_rows(symbol))
                if allow_supplement and _needs_supplement(deep_periods):
                    try:
                        from app.services import sahmak_library
                        extra = await sahmak_library.financial_periods(symbol)
                        _merge_supplement(deep_periods, extra)
                    except Exception as e:
                        logger.debug(f"Sahmak financials supplement skipped for {symbol}: {e}")
                deep_periods.sort(key=lambda p: p["year"])
                for p in deep_periods:
                    _set_book_value(p)   # يشمل ما جاء من المُكمِّل
                out = {"symbol": symbol, "periods": deep_periods}
                cache.set(ck, out, cache.FUNDAMENTALS_TTL)
                lastgood.save(ck, out)
                return out

            res = await self._quote_summary(
                symbol,
                "incomeStatementHistory,balanceSheetHistory,cashflowStatementHistory,defaultKeyStatistics",
            )
            if not res:
                return None
            inc = res.get("incomeStatementHistory", {}).get("incomeStatementHistory", []) or []
            bal = res.get("balanceSheetHistory", {}).get("balanceSheetStatements", []) or []
            cf = res.get("cashflowStatementHistory", {}).get("cashflowStatements", []) or []

            def year(stmt):
                d = stmt.get("endDate", {})
                raw = d.get("raw") if isinstance(d, dict) else None
                if raw:
                    from datetime import datetime, timezone
                    return datetime.fromtimestamp(raw, tz=timezone.utc).year
                return None

            periods = []
            n = min(3, max(len(inc), len(bal), len(cf)))
            for i in range(n):
                inc_i = inc[i] if i < len(inc) else {}
                bal_i = bal[i] if i < len(bal) else {}
                cf_i = cf[i] if i < len(cf) else {}
                revenue = _raw(inc_i, "totalRevenue")
                net_income = _raw(inc_i, "netIncome")
                equity = _raw(bal_i, "totalStockholderEquity")
                total_liab = _raw(bal_i, "totalLiab")
                total_assets = _raw(bal_i, "totalAssets")
                op_cf = _raw(cf_i, "totalCashFromOperatingActivities")
                # EPS per statement period — present on some Tadawul symbols'
                # incomeStatementHistory, absent on others; left honestly None
                # rather than approximated from current shares outstanding.
                eps = _raw(inc_i, "dilutedEPS") or _raw(inc_i, "basicEPS")
                # Cash & equivalents at period end — a real balance-sheet line
                # (not derived), confirmed present as "cash" on Yahoo's
                # balanceSheetHistory statements.
                ending_cash = _raw(bal_i, "cash")
                capex = _raw(cf_i, "capitalExpenditures")
                fcf = (op_cf + capex) if (op_cf is not None and capex is not None) else None
                ebit = _raw(inc_i, "ebit")
                interest_expense = _raw(inc_i, "interestExpense")
                periods.append({
                    "year": year(inc_i) or year(bal_i) or year(cf_i),
                    "revenue": revenue,
                    "net_income": net_income,
                    "eps": eps,
                    "equity": equity,
                    "debt_ratio": round(total_liab / total_assets, 2) if total_liab and total_assets else None,
                    "operating_cash_flow": op_cf,
                    "ending_cash": ending_cash,
                    "capex": capex,
                    "free_cash_flow": fcf,
                    "interest_coverage": round(ebit / interest_expense, 2) if ebit and interest_expense else None,
                    # لا عدد أسهمٍ في هذا المسار، فتبقى فارغةً حتى تُملأ من
                    # defaultKeyStatistics أدناه للسنة الأخيرة وحدها.
                    "book_value": None,
                })
            periods = [p for p in periods if p["year"]]
            periods.sort(key=lambda p: p["year"])

            # Supplement the latest period when balance/cashflow modules were
            # empty (common for Tadawul symbols): derive from financialData +
            # defaultKeyStatistics so cells aren't blank.
            if periods and any(periods[-1].get(k) is None for k in ("equity", "debt_ratio", "operating_cash_flow", "eps", "ending_cash")):
                try:
                    sup = await self._quote_summary(symbol, "financialData,defaultKeyStatistics,price")
                    if sup:
                        fd = sup.get("financialData", {})
                        ks = sup.get("defaultKeyStatistics", {})
                        pr = sup.get("price", {})
                        last = periods[-1]
                        book = _raw(ks, "bookValue")
                        shares = _raw(ks, "sharesOutstanding") or _raw(pr, "sharesOutstanding")
                        total_debt = _raw(fd, "totalDebt")
                        if last.get("equity") is None and book and shares:
                            last["equity"] = round(book * shares)
                        if last.get("operating_cash_flow") is None:
                            last["operating_cash_flow"] = _raw(fd, "operatingCashflow")
                        if last.get("debt_ratio") is None and total_debt and last.get("equity"):
                            eq = last["equity"]
                            last["debt_ratio"] = round(total_debt / (total_debt + eq), 2) if (total_debt + eq) else None
                        if last.get("eps") is None:
                            last["eps"] = _raw(ks, "trailingEps")
                        if last.get("ending_cash") is None:
                            last["ending_cash"] = _raw(fd, "totalCash")
                        # هذا المسار الأضعف لا يحمل عدد أسهمٍ لكل سنة، فلا
                        # تُحسب القيمة الدفترية إلا للسنة الأخيرة — وهي هنا
                        # سطرٌ **مُبلَّغ** من Yahoo (bookValue) لا مُشتقّ.
                        if last.get("book_value") is None and book:
                            last["book_value"] = round(book, 2)
                except Exception:
                    pass

            for p in periods:
                p.setdefault("source", "yahoo")

            # Supplement from Sahmak (Phase B) — only when allowed and Yahoo
            # left a gap worth a scarce call (see _needs_supplement).
            _merge_supplement(periods, _investing_rows(symbol))
            if allow_supplement and _needs_supplement(periods):
                try:
                    from app.services import sahmak_library
                    extra = await sahmak_library.financial_periods(symbol)
                    _merge_supplement(periods, extra)
                except Exception as e:
                    logger.debug(f"Sahmak financials supplement skipped for {symbol}: {e}")

            periods.sort(key=lambda p: p["year"])
            for p in periods:
                _set_book_value(p)

            if periods:
                out = {"symbol": symbol, "periods": periods}
                cache.set(ck, out, cache.FUNDAMENTALS_TTL)
                lastgood.save(ck, out)
                return out
        except Exception as e:
            logger.warning(f"YahooFinance financials failed for {symbol}: {e}")
        return None

    async def get_ownership(self, symbol: str) -> Optional[dict]:
        """Major-holders breakdown (insiders / institutions / public float)."""
        from app.services import cache
        from app.services.usage_tracker import record, can_call
        # ══ الغيابُ يُخزَّن كما يُخزَّن الحضور ══ (D229)
        # كانت الدالّةُ تعود `None` بلا تخزينٍ حين لا تنشر ياهو هيكلةَ ملكية —
        # وهو حالُ أكثر شركات السوق الصغيرة. فيُعاد النداءُ في كلّ تحليل،
        # أبداً. قِيس على خادم المالك: ‎599 نداءً في يومٍ واحد لبيانٍ يتغيّر
        # ربعياً — أي أنّ الحصّةَ تُنفَق على سؤالٍ جوابُه معروفٌ سلفاً.
        # فيُخزَّن الغيابُ بعلامةٍ صريحة: «سُئل ولم يوجد» ليست «لم يُسأل».
        ck = f"own:yahoo:{symbol}"
        cached = cache.get(ck)
        if cached is not None:
            return None if isinstance(cached, dict) and cached.get("_absent") else cached
        if not can_call("yahoo"):
            return None
        try:
            record("yahoo")
            res = await self._quote_summary(symbol, "majorHoldersBreakdown")
            mh = (res or {}).get("majorHoldersBreakdown", {})
            def pct(k):
                v = mh.get(k)
                if isinstance(v, dict):
                    v = v.get("raw")
                return round(v * 100, 1) if isinstance(v, (int, float)) else None
            insiders = pct("insidersPercentHeld")
            institutions = pct("institutionsPercentHeld")
            if insiders is None and institutions is None:
                # مدّةٌ أقصر من النجاح: الغيابُ قد يكون نقصاً مؤقّتاً عند
                # المزوّد، فلا يُؤبَّد سبعةَ وعشرين يوماً كالحضور.
                cache.set(ck, {"_absent": True}, cache.COMPANY_INFO_TTL)
                return None
            public = None
            if insiders is not None and institutions is not None:
                public = round(max(0.0, 100 - insiders - institutions), 1)
            out = {"insiders": insiders, "institutions": institutions, "public": public}
            cache.set(ck, out, cache.FUNDAMENTALS_TTL)
            return out
        except Exception as e:
            logger.warning(f"YahooFinance ownership failed for {symbol}: {e}")
        return None


# ─── Sahmak Adapter ───────────────────────────────────────────

class SahmakAdapter:
    """
    Adapter for the Sahmak Saudi market data provider.
    """
    name = "sahmak"

    def __init__(self):
        self.api_key = settings.SAHMAK_API_KEY if settings.SAHMAK_ENABLED else None   # D510
        self.BASE_URL = getattr(settings, "SAHMAK_BASE_URL", "https://sahmk.sa").rstrip("/")

    async def get_price(self, symbol: str) -> Optional[PriceData]:
        if not self.api_key:
            logger.warning("Sahmak: No API key configured.")
            return None
        from app.services.usage_tracker import record, can_call
        if not can_call("sahmak"):
            logger.warning("Sahmak: daily quota reached — skipping call to stay within free tier.")
            return None
        try:
            record("sahmak")
            base = symbol.replace(".SR", "")
            # Official Sahmk API: GET /quote/{symbol}/ (Free plan), X-API-Key auth.
            async with httpx.AsyncClient(timeout=10, follow_redirects=True) as client:
                resp = await client.get(
                    f"{self.BASE_URL}/quote/{base}/",
                    headers={"X-API-Key": self.api_key, "Accept": "application/json"},
                )
                if resp.status_code == 200 and "json" in resp.headers.get("content-type", ""):
                    d = resp.json()
                    d = d.get("data", d)
                    price = d.get("price") or d.get("close") or d.get("last")
                    if price:
                        return PriceData(
                            symbol=symbol,
                            price=float(price),
                            change=float(d.get("change", 0) or 0),
                            change_pct=float(d.get("change_percent", d.get("change_pct", 0)) or 0),
                        )
        except Exception as e:
            logger.warning(f"Sahmak: failed for {symbol}: {e}")
        return None

    async def get_prices(self, symbols: List[str]) -> dict:
        results = {}
        for symbol in symbols:
            data = await self.get_price(symbol)
            if data:
                results[symbol] = data.to_dict()
        return results

    async def get_sharia_status(self, symbol: str) -> Optional[str]:
        """Best-effort Sharia lookup via GET /company/{symbol}/. Sahmk's public
        docs don't list a sharia field, so this reads it only if present in the
        (plan-dependent) company payload; otherwise returns None. The AI lookup
        is the primary source — this is a fallback only."""
        if not self.api_key:
            return None
        from app.services.usage_tracker import record, can_call
        if not can_call("sahmak"):
            logger.warning("Sahmak: daily quota reached — skipping Sharia lookup.")
            return None
        try:
            record("sahmak")
            base = symbol.replace(".SR", "")
            async with httpx.AsyncClient(timeout=10, follow_redirects=True) as client:
                resp = await client.get(
                    f"{self.BASE_URL}/company/{base}/",
                    headers={"X-API-Key": self.api_key, "Accept": "application/json"},
                )
                if resp.status_code == 200 and "json" in resp.headers.get("content-type", ""):
                    d = resp.json()
                    d = d.get("data", d) if isinstance(d, dict) else d
                    for key in ("sharia_compliant", "is_sharia_compliant", "shariah_compliant", "compliance_status", "sharia_status"):
                        if isinstance(d, dict) and key in d:
                            val = d[key]
                            if isinstance(val, bool):
                                return "COMPLIANT" if val else "NON_COMPLIANT"
                            if isinstance(val, str):
                                v = val.strip().lower()
                                if v in ("compliant", "yes", "true", "متوافق", "متوافقة"):
                                    return "COMPLIANT"
                                if v in ("non_compliant", "no", "false", "غير متوافق", "غير متوافقة"):
                                    return "NON_COMPLIANT"
        except Exception as e:
            logger.warning(f"Sahmak: sharia lookup failed for {symbol}: {e}")
        return None


# ─── Market Data Service (Router) ────────────────────────────

_index_task = None


def _kick_index() -> None:
    """‏D859: جلبُ «تاسي» من خدمة المؤشّر في الخلفية — نداءٌ واحدٌ في الطريق، ويحفظ آخرَ رقمٍ ساعةً لمن لا ينتظر."""
    global _index_task
    import asyncio
    if _index_task is not None and not _index_task.done():
        return

    async def run():
        from app.services import cache as _c, tadawul_market as TM
        try:
            q = await TM.index_quote()
            if q and q.get("price"):
                _c.set(TM.INDEX_KEY + ":last", q, 3600)
        except Exception as e:                                     # noqa: BLE001
            logger.debug("تاسي في الخلفية: {}", type(e).__name__)
    try:
        _index_task = asyncio.get_running_loop().create_task(run())
    except RuntimeError:
        pass


class MarketDataService:
    """
    Central market data service.
    Routes requests to the configured primary provider
    and falls back to secondary if needed.
    """

    def __init__(self):
        self.primary = self._create_adapter(settings.PRIMARY_MARKET_PROVIDER)
        self.secondary = self._create_adapter(settings.SECONDARY_MARKET_PROVIDER)

    def _create_adapter(self, name: str):
        if name == "yahoo_finance":
            return YahooFinanceAdapter()
        elif name == "sahmak":
            return SahmakAdapter()
        return YahooFinanceAdapter()

    @staticmethod
    def _tadawul_price(base: str) -> Optional[dict]:
        """سعرُ الشركة من لقطة «تداول» — أو None (D330).

        ══ الرسميُّ أوّلاً، والمزوّدُ احتياطاً ══
        قال المالك: «يكون تداول مصدراً أوّلَ وياهو احتياطياً». والقياسُ
        يسنده لا رأيي: في سجلّ خادمه عشراتُ الأسطر `Yahoo: daily quota
        reached` و`Sahmak: daily quota reached` في إقلاعٍ واحد — حصّةٌ
        يوميةٌ تنفد فتبقى أسعارٌ بلا سعر، **ولقطةُ «تداول» حاضرةٌ بـ٢٧٢
        رمزاً بلا حصّةٍ ولا مفتاح**، وهي مصدرُ السوق نفسِه لا وسيطٌ عنه.
        وتحمل ما يحمله المزوّد: السعرَ والإغلاقَ السابقَ وحدَّي اليوم
        والكمّية.

        ولا تُستعمل إلا لرمزٍ سعوديٍّ رباعيّ: المؤشّراتُ العالميةُ والنفطُ
        وغيرُ السعودية ليست فيها، فتبقى لياهو. وما غاب عن اللقطة (رمزٌ
        جديدٌ أو معلَّق) يسقط إلى المزوّد ولا يُقال عنه «غير متوفّر».
        """
        if not base.isdigit():
            return None
        from app.services.tadawul_market import row_for
        row = row_for(base)
        px = row.get("price")
        if px is None:
            return None
        prev = row.get("prev_close")
        # التغيّرُ يُحتسَب من الإغلاق السابق إن نشره المصدرُ، ونسبتُه
        # تُؤخَذ كما نشرها لا محسوبةً — ومصدرٌ واحدٌ للمعنى الواحد.
        return {
            "symbol": f"{base}.SR",
            "price": px,
            "change": (round(px - prev, 2) if prev else 0.0),
            "change_pct": row.get("change_pct") if row.get("change_pct") is not None else 0.0,
            "volume": row.get("volume") or 0,
            "day_low": row.get("day_low"),
            "day_high": row.get("day_high"),
            "prev_close": prev,
            "source": "تداول",
        }

    async def get_price(self, symbol: str) -> Optional[dict]:
        from app.services.usage_tracker import remaining_fraction
        base = symbol.replace(".SR", "")
        saudi = base.isdigit()

        # الطبقةُ الأولى: «تداول» الرسميّة (D330) — بلا حصّةٍ ولا مفتاح.
        first = self._tadawul_price(base)
        if first:
            return first

        # Quota synergy: for Saudi tickers both providers can answer, so route
        # to whichever has more of its daily budget left. A provider under a
        # 15% reserve is only used when the other is fully spent — no single
        # key ever dies while the others sit idle.
        providers = [self.primary, self.secondary]
        if saudi:
            def budget(p):
                frac = remaining_fraction("sahmak" if isinstance(p, SahmakAdapter) else "yahoo")
                return (frac >= 0.15, frac)  # reserve floor first, then remaining share
            providers = sorted(providers, key=budget, reverse=True)
        else:
            # Sahmak only knows Saudi tickers; never burn its quota on
            # commodities/indices (BZ=F, GC=F, ^TASI...) it can't answer.
            providers = [p for p in providers if not isinstance(p, SahmakAdapter)]

        for p in providers:
            arg = base if (saudi and isinstance(p, SahmakAdapter)) else symbol
            data = await p.get_price(arg)
            if data:
                return data.to_dict()
        return None

    async def get_prices(self, symbols: List[str], budget: float = 6.0) -> dict:  # noqa: C901
        """أسعارُ مجموعةٍ — «تداول» لما تحمله، والمزوّدُ لما بقي (D330).

        وهذا مسارُ المحفظة والفرز: كان يُنادي ياهو لكلّ رمزٍ على حِدة،
        فينفد النصابُ اليوميُّ ويبقى نصفُ الشاشة بلا سعر. واللقطةُ نداءٌ
        **واحدٌ** لكلّ السوق، فالباقي وحدَه يُسأل عنه.
        """
        out: dict = {}
        rest: List[str] = []
        # ‏D852 (المالك 2026-12-01: «الرقمُ على الرسم لا يطابق القائمةَ الجانبية — وتاسي كذلك»): كان «^TASI.SR» في القائمة من ياهو (متأخّر)
        # والرسمُ يقرؤه من خدمة المؤشّر في «تداول» — رقمان لمعنًى واحد. فتاسي هنا من المصدر نفسِه، واللقطةُ توقَظ كما يوقظها الرسم
        from app.services import tadawul_market as TM
        TM.ensure_fresh()
        for s in symbols or []:
            if "TASI" in str(s).upper():
                from app.services import cache as _c
                iq = _c.get(TM.INDEX_KEY)
                if iq is None:
                    # ‏D859: لا تنتظر القائمةُ خدمةَ المؤشّر — قِيس أوّلُ نداءٍ باردٍ للقائمة 19.5 ثانية لأنه كان ينتظرها هنا. فيُوقَظ جلبُها في الخلفية
                    # (نداءٌ واحدٌ في الطريق) ويُقرأ آخرُ رقمٍ محفوظ، وإلّا فالمزوّدُ لهذه المرّة وحدها
                    _kick_index()
                    iq = _c.get(TM.INDEX_KEY + ":last")
                if iq and iq.get("price"):
                    out[s] = {"symbol": s, "price": iq["price"], "change": iq.get("change"), "change_pct": iq.get("change_pct"),
                              "prev_close": iq.get("prev_close"), "source": "تداول"}
                    continue
            got = self._tadawul_price(str(s).replace(".SR", ""))
            if got:
                out[s] = got
            else:
                rest.append(s)
        if rest:
            out.update(await self._batch_quotes(rest))
            left = [s for s in rest if s not in out]
            if left:
                out.update(await self._each_within(left, budget))
        return out

    async def _batch_quotes(self, symbols: List[str]) -> dict:
        """‏D814 (المالك 2026-11-24: «التطبيقُ يأخذ وقتاً — خلِّه سريعاً»): قِيس على الخادم (‏perf_door_d814.py) أنّ قائمةَ المراقبة الباردة
        تأخذ 13–14 ثانية: كلُّ رمزٍ خارجَ «تداول» يُسأل عنه ياهو وحده (‏/v8/chart) فيأخذ 5–9 ثوانٍ (بتكوين 9.4 · برنت 9.3 · الذهب 9.1 · نيو 8.5)
        والقائمةُ تنتظر أبطأها. فالمخبّأُ أوّلاً، ثمّ نداءٌ **واحدٌ** للباقي كلِّه (‏/v7/quote — يقبل العقودَ والسلعَ والعملاتِ المشفّرة)،
        ويُخبّأ كلُّ سعرٍ بمفتاح نداء الرمز الواحد نفسِه فيقرؤه بعدُ كلُّ من يسأل عنه."""
        import asyncio
        from app.services import cache
        # ‏D1197: الصفُّ المشتركُ مع الرسم أوّلاً (ثانيتان) لا مخبّأُ ربع الساعة — وذاك سترةٌ لما لم يُجب عنه المصدرُ وحده
        out = {}
        try:
            from app.services.live_quote import shared_rows
            qs = await asyncio.wait_for(shared_rows(symbols, watch=True), 8)
        except Exception as e:                                    # noqa: BLE001
            logger.debug(f"أسعارُ المجموعة دفعةً: {type(e).__name__}")
            qs = {}
        num = lambda v: float(v) if isinstance(v, (int, float)) else None   # noqa: E731
        from app.services.live_quote import prev_close
        for s in symbols:
            q = qs.get(str(s).upper()) or {}
            px = num(q.get("regularMarketPrice"))
            if px is None:
                hit = cache.get(f"price:yahoo:{s}")
                if hit is not None:
                    out[s] = hit.to_dict() if hasattr(hit, "to_dict") else hit
                continue
            prev = prev_close(q)
            chg = num(q.get("regularMarketChange"))
            pd = PriceData(s, px, chg if chg is not None else (px - prev if prev else 0.0), num(q.get("regularMarketChangePercent")) or 0.0,
                           volume=num(q.get("regularMarketVolume")) or 0, day_low=num(q.get("regularMarketDayLow")),
                           day_high=num(q.get("regularMarketDayHigh")), prev_close=prev)
            cache.set(f"price:yahoo:{s}", pd, cache.PRICE_TTL)
            out[s] = pd.to_dict()
        return out

    _bg: set = set()

    async def _each_within(self, symbols: List[str], budget: float) -> dict:
        """ما لم يُجب عنه النداءُ الواحد: كلُّ رمزٍ وحده بمهلةٍ كلّية — ما وصل قبلها يُعرض، والباقي يكمل في الخلفية فيُخبّأ للنداء التالي
        (لا تنتظر القائمةُ كلُّها رمزاً واحداً بطيئاً)."""
        import asyncio
        sem = asyncio.Semaphore(15)

        async def one(s):
            async with sem:
                d = await self.primary.get_price(s)
                return s, (d.to_dict() if hasattr(d, "to_dict") else d)
        tasks = [asyncio.ensure_future(one(s)) for s in symbols]
        done, pending = await asyncio.wait(tasks, timeout=budget)
        for t in pending:                                         # تكمل وحدها وتُخبّئ ما تجلب
            self._bg.add(t)
            t.add_done_callback(self._bg.discard)
        out = {}
        for t in done:
            try:
                s, d = t.result()
            except Exception:                                     # noqa: BLE001
                continue
            if d:
                out[s] = d
        return out

    def _yahoo(self):
        return self.primary if isinstance(self.primary, YahooFinanceAdapter) else YahooFinanceAdapter()

    async def get_company_info(self, symbol: str) -> Optional[dict]:
        if hasattr(self.primary, "get_company_info"):
            return await self.primary.get_company_info(symbol)
        return None

    async def get_intraday(self, symbol: str) -> list:
        return await self._yahoo().get_intraday(symbol)

    async def get_bars(self, symbol: str, tf: str) -> list:
        """إطاراتُ الرسم — أيُّ إطار (‏D735). «تاسي» من مولّد «تداول» (D438): ياهو لا يملك له تاريخاً.
        والسهمُ السعوديّ: شمعتُه الجاريةُ من جلسة «تداول» الرسمية على اليوميّ، ومنه يُجمَّع الأسبوعُ وما فوقه — فلا شمعةَ في عطلة."""
        from app.services import bars as B
        from app.services import tasi_history as _th
        spec = B.parse_tf(tf)
        if not spec:
            return []
        n, unit = spec
        if symbol.upper() in _th.SYMBOLS:
            return B.finalize(await self._tasi_bars(n, unit))
        y = self._yahoo()
        if not (symbol.upper().endswith(".SR") and unit in ("d", "wk", "mo")):
            return B.finalize(await y.get_bars(symbol, tf))
        snap, at, live = None, None, False
        try:
            from app.services import tadawul_market as _tm
            from datetime import datetime as _dtm
            _rows, live, _at = _tm.usable_rows()
            snap = _rows.get(symbol.upper().replace(".SR", "")) if _rows else None
            at = _dtm.fromisoformat(str(_at).replace("Z", "+00:00")).astimezone(_RIYADH_TZ) if _at else None
        except Exception:                                         # noqa: BLE001
            snap = at = None
        if unit == "mo":
            rows = await y.get_bars(symbol, "1mo")
            if rows and snap and at:
                rows = live_tail(rows, snap, B.session_day(at, bool(live)).isoformat(), "1mo")
            return B.finalize(B.bucket_n(rows, n))
        daily = B.live_daily(await y.daily_base(symbol, "10y"), snap, at, bool(live))
        rows = B.bucket_n(daily, n) if unit == "d" else B.bucket_n(B.weeks(daily, True), n)
        return B.finalize(rows)

    async def _tasi_bars(self, n: int, unit: str) -> list:
        """تاسي بأيّ إطار (‏D735): الدقائقُ من ياهو، والساعاتُ من ساعاته الحقيقية (D661)، واليومُ والأسبوعُ والشهرُ من سلسلته (D663)."""
        from app.services import bars as B
        if unit == "m":
            return await self._yahoo().get_bars("^TASI.SR", f"{n}m")
        if unit == "h":
            rows = B.clean_intraday(await self._tasi_intraday("1h"))
            return (B.bucket_intraday(rows, n * 60) if n > 1 else rows)
        if unit == "wk":
            return B.bucket_n(B.clean_daily(week_start(await self._tasi_daily("1wk"))), n)
        return B.bucket_n(B.clean_daily(await self._tasi_daily("1mo" if unit == "mo" else "1d")), n)

    async def _tasi_daily(self, tf: str) -> list:
        """يومُ تاسي وأسبوعُه وشهرُه بشموعٍ حقيقية (D663).

        المالك: «الساعةُ **والبقيّة** ليست حقيقية». وقِيس (`d661_d662_door.py`): يوميُّ «تداول» إغلاقٌ وحدَه، فكانت شمعتُه
        من إغلاق الأمس إلى إغلاق اليوم بلا ذيل — أعلاها وأدناها طرفاها لا أعلى اليوم وأدناه. وياهو يسلّم ساعاتِ `^TASI.SR`
        حقيقيةً لمدًى أطول من اليوميّ؛ فكلُّ يومٍ له ساعاتٌ تُبنى شمعتُه منها وإغلاقُه الرسميُّ يحكم، وما قبل ذلك
        سلسلةُ الإغلاق الرسمية كما هي. والأسبوعُ (الأحد–الخميس) والشهرُ منها."""
        from app.services import cache
        from app.services import tasi_history as _th
        ck = f"bars:tasi:{tf}:v4"   # ‏D756: اليوميُّ يحمل كمّيته من ساعاته
        hit = cache.get(ck)
        if hit is not None:
            return hit
        hk = "bars:tasi:hours-long:v1"
        hours = cache.get(hk)
        if hours is None:
            hours = _th.overlay(await self._yahoo()._fetch_hourly("^TASI.SR", TASI_HOURS_RANGE), await _th.capture())
            if hours:
                cache.set(hk, hours, 30 * 60)
        # ‏D739 (المالك: «تريدنق فيو… لا ثغرات»): التاريخُ كلُّه منذ 2007 في كلّ إطار — كان اليوميُّ سنتين والأسبوعيُّ خمساً فينتهي الرسمُ
        # حين يُسحب إلى الماضي. وما قبل مدى الساعات شموعٌ من الإغلاقات الرسمية وحدها (لا يُنشر لها أعلى وأدنى) موسومةٌ «basis»
        # فيقولها الرسم — وقِيس (‏tasi_ohlc_door): لا نوعَ رسمٍ في «تداول» يسلّم أعلى وأدنى قبل ذلك.
        closes = await _th.history("dall") or []
        days = _th.real_daily(closes, hours or [])
        rows = days if tf == "1d" else _th.weekly(days) if tf == "1wk" else monthly(days)
        if len(rows) >= 2:
            cache.set(ck, rows, 5 * 60)
        return rows

    async def _tasi_intraday(self, tf: str) -> list:
        """ساعةُ تاسي وأربعُ ساعاته شموعاً حقيقيةً دون اليوم (D661).

        قال المالك: «الساعةُ والبقيّة ليست حقيقية — فقط غيّرتَ الأسماء». وصدق: كانت يومياتٍ تحت اسم الساعة. وقِيس
        (`tasi_intraday_door.py`): مولّدُ «تداول» جلسةٌ واحدةٌ دقيقةً دقيقة، وياهو يسلّم `^TASI.SR` بفاصل ساعةٍ حقيقيّ
        (‏326 شمعةً في 65 يوماً · 10:00–15:00). فالأيامُ التي حُفظت جلساتُها من «تداول» تُؤخذ منها، وما قبلها من ياهو."""
        from app.services import cache
        from app.services import tasi_history as _th
        ck = f"bars:tasi:{tf}:v2"
        hit = cache.get(ck)
        if hit is not None:
            return hit
        official = await _th.capture()
        if tf == "4h":
            official = {d: four_hour(v) for d, v in official.items()}
        rows = _th.overlay(await self._yahoo().get_bars("^TASI.SR", tf) or [], official)
        if len(rows) >= 2:
            cache.set(ck, rows, 5 * 60)
        return rows

    async def get_history(self, symbol: str, range_: str = "3mo") -> Optional[list]:
        # «تاسي»: ياهو لا يملك له إلا يوماً — فالمصدرُ مولّدُ رسم «تداول» (D438).
        from app.services import tasi_history as _th
        if symbol.upper() in _th.SYMBOLS:
            pts = await _th.history(range_)
            if pts:
                return pts
        return await self._yahoo().get_history(symbol, range_)

    async def get_financials(self, symbol: str, allow_supplement: bool = True) -> Optional[dict]:
        """القوائمُ بترتيب الطبقات: تداول (‏XBRL) ← ياهو (D263).

        هذا هو البابُ الواحد الذي تمرّ منه كلُّ شاشةٍ ومحرّك — فترتيبُ
        المصادر يُكتب فيه مرّةً لا في كلّ مسارٍ بيده. والرسميُّ المدقَّق
        يتقدّم المزوّدَ: بندٌ واحدٌ مقروءٌ من إفصاحٍ موقَّعٍ خيرٌ من عشرةٍ
        مشتقّةٍ من طرفٍ ثالث.

        ولا يُخلط مصدران في فترةٍ واحدة: إمّا فتراتُ XBRL كما هي، أو
        فتراتُ ياهو كما هي — والمصدرُ يُعلَن مع الصفوف (‏`source`).
        """
        try:
            from app.services.tadawul_xbrl import for_symbol as _xbrl
            rows = _xbrl(symbol, "annual")
        except Exception:                                         # noqa: BLE001
            rows = []
        if rows:
            # ══ والنقصُ يُكمَّل لا يُعلَن ══ (بأمر المالك · D336)
            # «النقصُ ليس اعتذاراً يُعلَن وإنما اكتشافُ البديل المكمِّل
            # لندمجَه مع المصدر الأساسيّ». فبندٌ غائبٌ عن الملفّ الرسميّ
            # يُشتقّ بهويّةٍ محاسبيةٍ من منشورٍ في الفترة نفسِها، أو
            # يُكمَل من ياهو بمطابقة السنة، أو من لقطة السوق — وكلُّ حقلٍ
            # يحمل مصدرَه. ولا يُستبدَل منشورٌ أبداً.
            merged = await self._complete(symbol, rows, allow_supplement)
            # ══ وأحدثُ ربعٍ يُسلَّم معها ولا يُدمَج فيها ══ (D412)
            # قِيس على الخادم: **25 من 30** ورقةً تملك ربعيّاً أحدثَ ممّا
            # تُقيَّم به — وسيطُ المستعمَل ‎266 يوماً ووسيطُ المتاح ‎85.
            # فكنّا نقيّم بأرقامٍ عمرُها ثلاثةُ أضعافِ ما نملك، ونَصِمُها
            # بالشيخوخة بحقٍّ، والعلّةُ عندنا لا عند المصدر.
            # ولا يُدمَج الربعيُّ في السلسلة السنوية: مستهلكوها يقيسون
            # النموَّ المركّبَ على عددها ويقرؤون `periods[-1]` سنةً كاملة
            # — فإقحامُ ربعٍ يخلط أساسَين ويكسر كلَّ نموٍّ محسوب. فيُسلَّم
            # **حقلاً مستقلّاً** يقرؤه من يعنيه: عمرُ الأرقام، والميزانيةُ
            # (حقوقٌ · أصول)، وأرباحُ اثني عشرَ شهراً.
            _lq, _ttm = None, None
            try:
                _q = await self.get_quarterly_financials(symbol)
                _qr = [r for r in ((_q or {}).get("periods") or [])
                       if r.get("as_of")]
                if _qr:
                    _lq = max(_qr, key=lambda r: str(r.get("as_of")))
                    _ttm = _ttm_from(_qr, merged)
            except Exception:                                     # noqa: BLE001
                _lq = _ttm = None
            return {"symbol": symbol, "periods": merged,
                    "latest_quarter": _lq, "ttm": _ttm,
                    "source": "تداول — XBRL", "completed": True}
        # ══ وكلُّ طبقةٍ تَسِمُ مخرَجَها ══ (D334)
        # قِيس على خادم المالك: شركةٌ قوائمُها **أربعُ فترات** ومصدرُها
        # يُطبع «لا شيء» — لأن طبقةَ ياهو لا تضع `source` أصلاً. فرقمٌ
        # بلا نسبةٍ إلى مصدره لا يُبنى عليه قرارٌ ولا يُقاس عمرُه، وهو
        # نقضُ بند «مصدرٌ يُعلَن مع الصفوف» المكتوب في هذه الدالّة نفسِها.
        out = await self._yahoo().get_financials(
            symbol, allow_supplement=allow_supplement)
        if isinstance(out, dict) and out.get("periods"):
            if not out.get("source"):
                out["source"] = "ياهو"
            out["periods"] = await self._complete(
                symbol, out["periods"], allow_supplement,
                base_source="ياهو", with_yahoo=False)
            out["completed"] = True
        return out

    async def _complete(self, symbol: str, rows: list, allow_supplement: bool,
                        *, base_source: str | None = None,
                        with_yahoo: bool = True) -> list:
        """يجمع طبقاتِ الإكمال ويُسلّمها لـ`statement_merge` (D336)."""
        from app.services import statement_merge as SM
        y_rows = None
        if with_yahoo:
            # ياهو لا يُنادى إلا إن بقي بندٌ مطلوبٌ غائباً في كلّ الفترات —
            # فلا تُحرَق حصّةٌ لبندٍ موجودٍ في الرسميّ (بأمر المالك: خفّف
            # الضغطَ على مصدرٍ واحد).
            # ومسطرةُ الصنف تُقرأ هنا كذلك: بندٌ لا معنى له في نموذج
            # الورقة ليس نقصاً يُطلَب من مزوّد (‏D349) — فلا حصّةَ تُحرَق
            # لتكلفةِ تمويلِ بنكٍ لا ينشرها، ولا لقوائمِ صندوقٍ مؤشِّر.
            if SM.missing(rows, symbol):
                try:
                    y = await self._yahoo().get_financials(
                        symbol, allow_supplement=allow_supplement)
                    y_rows = (y or {}).get("periods")
                except Exception as e:                            # noqa: BLE001
                    logger.debug("إكمالٌ من ياهو تعذّر {}: {}", symbol,
                                 type(e).__name__)
        snap = None
        px = None
        try:
            from app.services.tadawul_market import row_for
            snap = row_for(symbol) or None
            px = (snap or {}).get("price")
        except Exception:                                         # noqa: BLE001
            snap = None
        arg = None
        try:
            from app.services.argaam_results import for_symbol as _arg
            arg = _arg(symbol) or None
        except Exception:                                         # noqa: BLE001
            arg = None
        return SM.complete(symbol, rows, yahoo_periods=y_rows,
                           snapshot_row=snap, price=px, argaam=arg,
                           base_source=base_source)

    async def get_quarterly_financials(self, symbol: str):
        """الربعيُّ بالترتيب نفسِه — والرسميُّ أوّلاً (D263).

        وياهو لا يدعم الربعيَّ لأكثر رموز السوق (قِيس، وقاله المالك)، فهو
        آخرُ الطبقات لا أوّلَها.
        """
        try:
            from app.services.tadawul_xbrl import for_symbol as _xbrl
            rows = _xbrl(symbol, "quarterly")
        except Exception:                                         # noqa: BLE001
            rows = []
        if rows:
            return {"symbol": symbol, "periods": rows, "source": "تداول — XBRL"}
        y = self._yahoo()
        fn = getattr(y, "get_quarterly_financials", None)
        out = await fn(symbol) if fn else None
        if isinstance(out, dict) and out.get("periods") and not out.get("source"):
            out["source"] = "ياهو"
        return out

    async def get_ownership(self, symbol: str) -> Optional[dict]:
        return await self._yahoo().get_ownership(symbol)

    async def get_dividends(self, symbol: str) -> Optional[dict]:
        # الرسميُّ أوّلاً: جدولُ توزيعات الشركة في «تداول»، وياهو يُكمل الأقدم (D444).
        from app.services import tadawul_dividends as _td
        off = None
        try:
            off = await _td.read(symbol)
        except Exception:                                         # noqa: BLE001
            off = None
        y = None
        try:
            y = await self._yahoo().get_dividends(symbol)
        except Exception:                                         # noqa: BLE001
            y = None
        return _td.merge(off, y)

    async def get_earnings_dates(self, symbol: str) -> Optional[dict]:
        return await self._yahoo().get_earnings_dates(symbol)

    async def get_asset_profile(self, symbol: str) -> Optional[dict]:
        """نبذة النشاط (إنجليزية) والإدارة التنفيذية — لا مجلس الإدارة."""
        return await self._yahoo().get_asset_profile(symbol)


market_service = MarketDataService()

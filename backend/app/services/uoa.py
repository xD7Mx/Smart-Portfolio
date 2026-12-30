"""‏D1014 · ‏D1016 — الصفقاتُ غيرُ الاعتيادية في الخيارات الأمريكية: رصدُها ومتابعتُها حتى الانتهاء بمقياسين صادقين، ومن الماضي أيضاً.

المالك 2026-12-11 (بلوحة منافسٍ «الصفقاتُ غيرُ الاعتيادية»): «وجدتُها بسيطةً جدّاً ونحن لدينا كلُّ القوّة». لوحتُه تعدّ «وصلت 40٪ فأكثر» نجاحاً
(نسبةُ النجاح 64٪ = سطرُ «وصلت 40٪» نفسُه) — وهي **الذروةُ** التي لمسها العقدُ في لحظةٍ ما لا ربحٌ محقَّق.
ثمّ (‏D1016): «استفد من الماضي لتثبيت الحجّة والثقة — اجعل العملَ جاهزاً من وقت بدئه».

لكلّ تنبيهٍ **مسارُه اليوميّ** بعد الدخول ‎[التاريخ، الأعلى، الأدنى، الإغلاق]‎، ومنه:
  · **الذروة** (كلوحته): أعلى ما بلغه العقدُ مقابل سعر الدخول.
  · **المحقَّقُ بقاعدةٍ معلنة** (‏sim): جنيٌ بأمرٍ محدَّدٍ عند الهدف، ووقفٌ عند حدّه، وإلا البيعُ يومَ الانتهاء — وإن بلغ اليومُ الحدّين معاً
    حُسب الوقفُ أوّلاً (لا يُعرف ترتيبُهما من شمعةٍ يومية؛ فالأسوأ). وفارقُ التنفيذ ‎3٪‎ دخولاً و‎3٪‎ خروجاً مخصومٌ تقديراً معلناً.
  · **محاكاةُ الأهداف**: ‎+30 · +40 · +50 · +100٪‎ بلا وقفٍ ومع وقف ‎−35 · −50٪‎ — فيُعرف أيُّ هدفٍ يربح لا بالتخمين.

مصدران:
  · **حيّ** (‏run): كلَّ نصف ساعةٍ في الجلسة على أربعين رمزاً — أجلٌ ≤ ‎14‎ يوماً، حجمٌ ≥ ‎500‎ فوق ضعفَي الاهتمام المفتوح، ومالٌ ≥ ‎50‎ ألفاً.
    والعيّناتُ تبني شمعةَ اليوم؛ وليلاً (‏settle) تُستبدل بشموع المصدر اليومية فتُلتقط قفزةٌ وقعت بين عيّنتين.
  · **من الماضي** (‏backfill): المصدرُ يحفظ الشموعَ اليومية للعقود القائمة وحدها (المنتهيةُ تُمحى، وداخلُ اليوم لليوم الجاري فقط —
    قِيس على الخادم: ‏uoa_hist_probe). فلكلّ رمزٍ آجالُه حتى ‎60‎ يوماً وأعلى عقودها اهتماماً، ويُرصد اليومُ الذي فاق حجمُه ضعفَي **كلِّ ما
    تداول قبله** — والاهتمامُ المفتوحُ لا يزيد على مجموع ما تداول قبله، فهذا شرطٌ أشدّ من الحيّ لا أرخى؛ والدخولُ إغلاقُ ذلك اليوم.
    عيّنةٌ من الماضي القريب بالعقود التي لم تنتهِ بعد — معلنةٌ بمصدرها في اللوحة.

والمجالُ (‏D1017): أربعون رمزاً كلَّ نصف ساعة، ومسحٌ واسعٌ لأنشط ‎400‎ رمزٍ له خيارات مرّتين في الجلسة بطلبٍ واحدٍ لكلّ رمز، والماضي لهما
ليلاً — وكلُّه لا يتجاوز ‎75٪‎ من حصّة اليوم (قِيس: ‏quota_probe — الحدُّ ‎10,000‎ والمستهلكُ ‎~2,700‎ حتى التاسعة مساءً).

والطلباتُ من حصّة المصدر اليومية بحساب (‏D1016 — كانت دورةُ ربع الساعة تستهلك ‎~3100‎ من ‎5000‎): السلسلةُ الأقربُ من الطلب الأوّل نفسِه،
والثاني للأجل التالي، كلَّ نصف ساعة (‎~1000‎ يوميّاً)؛ والماضي ‎1500‎ طلبٍ في الليلة (السوقُ مغلقٌ والحيُّ ساكن) حتى يكتمل — نحو ليلةٍ واحدة.
"""
from __future__ import annotations

import asyncio
import json
import os
from datetime import date, datetime, timezone

from loguru import logger

CORE = ["SPY", "QQQ", "IWM", "AAPL", "NVDA", "TSLA", "AMD", "META", "MSFT", "AMZN", "GOOGL", "NFLX", "ORCL", "AVGO", "PLTR", "COIN",
        "MSTR", "SMCI", "MU", "INTC", "BABA", "NIO", "SOFI", "UBER", "SHOP", "CRM", "ADBE", "DIS", "BA", "JPM", "XOM", "SNOW", "ARM",
        "HOOD", "RIVN", "LULU", "COST", "WMT", "PYPL", "TSM",
        "^SPX"]                                 # ‏D1051 (المالك 2026-12-16: «لا مشكلة بالإضافة»): مؤشّرُ S&P 500 نفسُه — يُرصد ويُقاس ولا يشتريه مسارُ التدفّق
ETFS = {"SPY", "QQQ", "IWM", "DIA", "XLF", "XLE", "XLK", "SMH", "GLD", "SLV", "TLT", "ARKK", "SOXL", "TQQQ", "SQQQ", "UVXY"}
MAX_DTE, MIN_VOL, VOL_OI, MIN_PREM, MIN_ASK = 14, 500, 2.0, 50_000.0, 0.05
HIST_DTE, HIST_EXP, HIST_PER, HIST_MIN_OI, HIST_SKIP = 60, 5, 6, 500, 3
TP, SL = 0.50, -0.35                        # القاعدةُ المعلنة في اللوحة: جنيٌ ‎+50٪‎ · وقفٌ ‎−35٪‎ · وإلا البيعُ يومَ الانتهاء
COST = 0.03                                 # فارقُ التنفيذ التقديريّ لكلّ جهة — معلَن
GRID_TP, GRID_SL = (30, 40, 50, 100), (None, -35, -50)
LEVELS = (40, 100, 200, 500, 1000)
KEEP, NIGHT_BUDGET = 3000, 2000
# ‏D1222 (المالك 2026-12-29: «أن يكون هو وعاءً يحتضن التنبيهات… لا يمنع من دخول الصفقة فقط السعر… ونضع وقفاً متحرّكاً… ويعطيني توقيت آخر تحديث»):
# جهةُ اليوم من اتفاق الشركات (‏H295): متى كانت ‏AGREE من شركات القائمة على جهةٍ واحدةٍ من سعر افتتاحها بين ‏AGREE_AT أكمل السوقُ يومَه فيها أكثرَ ممّا يعكس
AGREE, AGREE_AT, AGREE_MIN = 0.85, ("10:25", "13:35"), 30
ODDS = (57, 635)                                # ‏D1230: كم أصابت الجهةُ عند ‏AGREE بقيّةَ يومها من مئة، وفي كم يوماً (2016–2026، ‏H295) — تُعرض معها
LEAN = 0.60                                     # ‏D1228: نصيبٌ يُقال عنده إلى أين يميل السوق — والتأكّدُ عند ‏AGREE
# والوقفُ المتحرّكُ لا يبدأ قبل ربح ‏START (القريبُ يُخرج قبل الحركة)، ثمّ يحفظ ‏FLOOR على الأقلّ ويتبع أعلى سعرٍ بفارق ‏GIVE — على طلب السوق لا آخر صفقة
START, FLOOR, GIVE = 0.50, 0.20, 0.40
WIDE_N, ROOM, ROOM_LIVE = 400, 0.75, 0.60   # ‏D1017: أنشطُ ‎400‎ رمزٍ له خيارات — ولا يتجاوز المسحُ ‎75٪‎ من حصّة اليوم (يبقى للتطبيق نصيبُه)
HIST_EXP_W, HIST_PER_W = 3, 4               # والماضي للمجال الواسع أخفُّ لكلّ رمز (‎~15‎ طلباً) فيتّسع لأكثره في الليلة
_JOB = {"on": False, "at": None, "msg": "", "calls": 0}
_BF = {"on": False}
_WIDE: dict = {"syms": [], "at": None}
_REG: dict = {"map": {}, "at": None}


def ema(xs: list[float], n: int) -> list[float]:
    k, out = 2 / (n + 1), []
    for x in xs:
        out.append(x if not out else out[-1] + k * (x - out[-1]))
    return out


def regime_series(bars: list[dict]) -> dict[str, str]:
    """‏D1024 اتّجاهُ السوق لكلّ يوم من ‏SPY: صاعدٌ إن كان الإغلاقُ فوق متوسّط 20 وهو فوق متوسّط 50، وهابطٌ بالعكس، وإلا متذبذب."""
    rows = sorted((_bdate(b), b.get("close")) for b in bars or [] if _bdate(b) and isinstance(b.get("close"), (int, float)))
    cl = [c for _, c in rows]
    e20, e50 = ema(cl, 20), ema(cl, 50)
    out = {}
    for i, (d, c) in enumerate(rows):
        if i < 50:
            continue
        out[d] = "up" if c > e20[i] > e50[i] else "down" if c < e20[i] < e50[i] else "mixed"
    return out


async def regime_map() -> dict[str, str]:
    """خريطةُ اتّجاه السوق بالأيام (مخبّأةٌ نصفَ ساعة) — ويُقرأ يومُ اليوم من آخر شمعة."""
    if _REG["map"] and _REG["at"] and (_now() - _REG["at"]).total_seconds() < 1800:
        return _REG["map"]
    from app.services.market_data import market_service as M
    try:
        m = regime_series(await asyncio.wait_for(M.get_bars("SPY", "1d"), 40) or [])
    except Exception:                                             # noqa: BLE001
        m = {}
    if m:
        _REG.update(map=m, at=_now())
    return m or _REG["map"]


async def regime_now() -> str:
    m = await regime_map()
    return m[max(m)] if m else "mixed"


def with_regime(a: dict, reg: dict) -> str | None:
    """التنبيهُ مع اتّجاه السوق يومَه (شراءٌ في صاعد · بيعٌ في هابط) أو عكسَه — أو لا حكم (متذبذب/مجهول)."""
    r = (reg or {}).get(a.get("date"))
    if r not in ("up", "down"):
        return None
    return "with" if (a.get("type") == "call") == (r == "up") else "against"


def room(n: int, who: str = "yahoo", share: float = ROOM) -> int:
    """كم طلباً يتّسع له المسحُ من حصّة اليوم دون تجاوز ‏share منها."""
    from app.services import usage_tracker as UT
    lim = UT.limit_for(who) or 10_000
    return max(0, min(n, int(lim * share) - UT.used(who)))


async def wide_list(n: int = WIDE_N) -> list[str]:
    """‏D1017 (المالك: «المنافسُ وصل ‎1800+‎… كلّما زاد نطاقُ المسح صارت الفرصُ متوفّرةً بكثرة»): أنشطُ ‏n رمزٍ له عقودُ خيارات — دليلُ سيبوي
    (من له خيارات) × قيمةُ التداول اليوميّ من ماسح تريدنق فيو، وكلاهما مصدرٌ قائمٌ في التطبيق. بلا شرط أساسٍ (الصفقةُ غيرُ الاعتيادية
    حدثٌ في العقد لا حكمٌ على الشركة)، وسعرٌ ≥ ‎2$‎. ويُحفظ ستّ ساعات."""
    from app.services import saqr_universe as SU
    if _WIDE["syms"] and _WIDE["at"] and (_now() - _WIDE["at"]).total_seconds() < 6 * 3600:
        return _WIDE["syms"][:n]
    cboe, rows = await asyncio.gather(SU.cboe_symbols(), SU.tv_market())
    out = []
    for r in rows or []:                                          # مرتّبةٌ بقيمة التداول تنازلياً
        s = SU.canon(r.get("name"))
        if s and (cboe is None or s in cboe) and (SU._n(r.get("close")) or 0) >= 2 and s not in out:
            out.append(s)
        if len(out) >= max(n, WIDE_N):
            break
    if out:
        _WIDE.update(syms=out, at=_now())
    return out[:n]


def _path() -> str:
    d = os.path.join(os.environ.get("SP_STATE_DIR", "/app/storage"), "saqr")
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, "uoa.json")


def load() -> dict:
    try:
        with open(_path(), encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {"alerts": []}
    except Exception:                                             # noqa: BLE001
        return {"alerts": []}


def _archive_path() -> str:
    return os.path.join(os.path.dirname(_path()), "uoa_archive.jsonl")


def _trim(alerts: list[dict]) -> tuple[list[dict], list[dict]]:
    """‏D1050: ما يبقى في المخزن (‏KEEP) وما يُنقل إلى الأرشيف — المحسومُ الأقدمُ أوّلاً ثمّ الأقدمُ من القائم، بترتيبه."""
    over = len(alerts) - KEEP
    if over <= 0:
        return alerts, []
    done = [i for i, a in enumerate(alerts) if a.get("status") == "منتهية"]
    drop = set(done[:over])
    if len(drop) < over:
        drop |= set([i for i in range(len(alerts)) if i not in drop][: over - len(drop)])
    return [a for i, a in enumerate(alerts) if i not in drop], [a for i, a in enumerate(alerts) if i in drop]


def save(d: dict) -> None:
    """‏D1050 (المالك 2026-12-16: «نتائجُ الماضي واختباراتُه إثباتُنا للمستقبل»): المخزنُ يبقى بحجمه (‏KEEP) لسرعة الدورة، وما يخرج منه
    يُلحق بالأرشيف لا يُمحى — كان ‏[-KEEP:] يمحو الأقدمَ، والمسحُ الواسعُ (‏D1017) يرصد نحو ألف تنبيهٍ يومياً، فلم يبقَ من الحيّ إلا يومان."""
    keep, gone = _trim(d.get("alerts") or [])
    if gone:
        with open(_archive_path(), "a", encoding="utf-8") as f:
            for a in gone:
                f.write(json.dumps(a, ensure_ascii=False) + "\n")
    d["alerts"] = keep
    tmp = _path() + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False)
    os.replace(tmp, _path())


def history() -> list[dict]:
    """كلُّ التنبيهات للقياس: الأرشيفُ ثمّ المخزن — والأحدثُ من التنبيه الواحد (العقدُ ويومُه ومصدرُه) يغلب."""
    seen: dict[tuple, dict] = {}
    try:
        with open(_archive_path(), encoding="utf-8") as f:
            for ln in f:
                try:
                    a = json.loads(ln)
                    seen[(a.get("contract"), a.get("date"), a.get("src", "live"))] = a
                except Exception:                                 # noqa: BLE001
                    continue
    except FileNotFoundError:
        pass
    for a in load().get("alerts") or []:
        seen[(a.get("contract"), a.get("date"), a.get("src", "live"))] = a
    return list(seen.values())


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _today() -> str:
    return _now().date().isoformat()


def _bdate(b: dict) -> str | None:
    t = b.get("time") if b.get("time") is not None else b.get("date")
    if isinstance(t, (int, float)):
        return datetime.fromtimestamp(t if t < 1e12 else t / 1000, tz=timezone.utc).date().isoformat()
    return str(t)[:10] if t else None


def unusual(rows: list[dict], side: str) -> list[dict]:
    """ما يستوفي شرطَ التنبيه الحيّ من صفوف سلسلةٍ واحدة."""
    out = []
    for o in rows or []:
        v, oi, last, ask = o.get("volume") or 0, o.get("oi") or 0, o.get("last") or 0, o.get("ask") or 0
        prem = v * last * 100
        if v >= MIN_VOL and v > VOL_OI * max(oi, 1) and prem >= MIN_PREM and ask >= MIN_ASK and o.get("contract"):
            out.append({"contract": o["contract"], "type": "call" if side == "C" else "put", "strike": o.get("strike"), "vol": int(v), "oi": int(oi),
                        "prem": round(prem), "entry": float(ask), "last": float(last or ask)})
    return out


# ── المسارُ والمحاكاة ────────────────────────────────────────────────────────────────────────────────────────────────────
def sim(entry: float, path: list, tp: float | None, sl: float | None, expired: bool, cost: float = COST) -> tuple[float | None, str, bool]:
    """نتيجةُ قاعدةٍ على مسارٍ يوميّ: (النسبة بعد الفارق، السبب، محسومة؟). الوقفُ قبل الجني إن بلغهما يومٌ واحد (الأسوأ)."""
    if not entry or entry <= 0:
        return None, "", False
    buy = entry * (1 + cost)
    stop = entry * (1 + sl) if sl is not None else None
    take = entry * (1 + tp) if tp is not None else None
    last = None
    for p in path or []:
        h, lo, c = p[1], p[2], p[3]
        if stop is not None and lo is not None and lo <= stop:
            px = stop if (h is None or h >= stop) else (h + lo) / 2          # فجوةٌ دون الوقف: منتصفُ اليوم لا الوقفُ نفسُه
            return round((px * (1 - cost) / buy - 1) * 100, 1), "وقف", True
        if take is not None and h is not None and h >= take:
            return round((take * (1 - cost) / buy - 1) * 100, 1), "جني", True
        if c is not None:
            last = c
    if last is None:
        return None, "", False
    pct = round((last * (1 - cost) / buy - 1) * 100, 1)
    return pct, ("الانتهاء" if expired else "قائمة"), bool(expired)


def refresh(a: dict) -> dict:
    """يُعاد حسابُ الذروة والآن والقاعدة المعلنة من المسار."""
    e, path = a.get("entry") or 0, a.get("path") or []
    hs = [p[1] for p in path if p[1] is not None]
    a["peak"] = max([e] + hs) if e else 0
    a["peak_pct"] = round((a["peak"] / e - 1) * 100, 1) if e else 0.0
    cs = [p[3] for p in path if p[3] is not None]
    a["cur"] = cs[-1] if cs else e
    expired = (a.get("expiry") or "9999") < _today()
    pct, why, final = sim(e, path, TP, SL, expired)
    if final:
        a["rule_pct"], a["rule_why"] = pct, {"جني": "جنيٌ ‎+50٪‎", "وقف": "وقفٌ ‎−35٪‎", "الانتهاء": "البيعُ يومَ الانتهاء"}.get(why, why)
    else:
        a["rule_pct"], a["rule_why"] = None, ""
    if expired:
        a["status"] = "منتهية"
    return a


TICKS_MAX = 160                                                   # ‏D1041 · ‏D1222: يومُ التنبيه بعيّنةٍ كلَّ عشر دقائق، وتسعُ جلساتٍ بعده بعيّنةٍ كلَّ نصف ساعة


def _sample(a: dict, px: float, day: str, tick: bool = True) -> None:
    """عيّنةٌ حيّة تبني شمعةَ يومها في المسار — وتُحفظ بوقتها (‏D1041: المالك 2026-12-15 «المحرّكُ قبل أن يعكس السوقُ تكون لديه قراءةٌ ويخرج
    بشكلٍ متدرّج»: الشمعةُ اليومية لا تُري ترتيبَ القمّة والقاع داخل اليوم، فتُحفظ العيّناتُ لتُقاس قراءةُ الانعكاس عليها لاحقاً)."""
    if tick:
        ticks = a.setdefault("ticks", [])
        ticks.append([_now().strftime("%Y-%m-%dT%H:%M"), round(px, 4)])
        if len(ticks) > TICKS_MAX:
            del ticks[: len(ticks) - TICKS_MAX]
    path = a.setdefault("path", [])
    if path and path[-1][0] == day:
        b = path[-1]
        b[1], b[2], b[3] = max(b[1], px), min(b[2], px), px
    else:
        path.append([day, px, px, px])


def trail(a: dict, bid: float | None) -> None:
    """‏D1222: الخروجُ بالوقف المتحرّك كما يقع: يُباع بطلب السوق أوّلَ قراءةٍ ينزل فيها إلى الحدّ. ولا يُحسب إلا لتنبيهٍ تُوبع من أوّله (‏tr)."""
    x, e = a.get("tr"), a.get("entry") or 0
    if x is None or "out" in x or not e or not isinstance(bid, (int, float)):
        return
    x["hi"], x["now"] = max(x.get("hi") or 0.0, bid), bid
    if x["hi"] >= e * (1 + START) and bid <= max(e * (1 + FLOOR), x["hi"] * (1 - GIVE)):
        x.update(out=bid, at=_now().strftime("%Y-%m-%dT%H:%M"))


def trailed(a: dict) -> dict | None:
    """أين بلغ الخروجُ بالوقف المتحرّك: ‏out بِيع بنسبته · ‏on وقفُه الآن يحفظ هذه النسبة · وإلا لا شيءَ بعد. والمنتهي بلا بيعٍ نتيجتُه آخرُ طلبٍ قُرئ."""
    x, e = a.get("tr"), a.get("entry") or 0
    if not x or not e:
        return None
    if "out" not in x and a.get("status") == "منتهية" and "now" in x:
        return {"state": "out", "pct": round((x["now"] / e - 1) * 100, 1)}
    if "out" in x:
        return {"state": "out", "pct": round((x["out"] / e - 1) * 100, 1)}
    hi = x.get("hi") or 0
    return {"state": "on", "pct": round((max(e * (1 + FLOOR), hi * (1 - GIVE)) / e - 1) * 100, 1)} if hi >= e * (1 + START) else None


def result(a: dict) -> float | None:
    """‏D1246: نتيجةُ التنبيه ٪ — بيعُه بالوقف المتحرّك إن بِيع، وإلا فطلبُ السوق الآن. فالعدُّ على التنبيهات كلِّها: المحسومُ وحدَه رابحٌ أكثرُه بتعريفه، والخاسرُ لا يُحسم حتى ينتهي."""
    t, x, e = trailed(a), a.get("tr") or {}, a.get("entry") or 0
    return t["pct"] if t and t["state"] == "out" else round((x["now"] / e - 1) * 100, 1) if e and x.get("now") is not None else None


def _width(ch: dict, S) -> float | None:
    """ثمنُ عقدَي السعر معاً نسبةً إليه — الحركةُ المتوقَّعة حتى الانتهاء (‏0.8 منها انحرافٌ معياريّ)."""
    c, p = ({r["strike"]: r for r in ch.get(k) or [] if r.get("strike") and r.get("bid") and r.get("ask")} for k in ("calls", "puts"))
    both = [k for k in c if k in p]
    if not both or not S:
        return None
    k = min(both, key=lambda x: abs(x - S))
    return (c[k]["bid"] + c[k]["ask"] + p[k]["bid"] + p[k]["ask"]) / 2 / S / .7979 if abs(k / S - 1) < .01 else None


def agree(d: dict, px: dict[str, tuple], width: dict[str, dict] | None = None) -> tuple[int, int] | None:
    """‏D1222 · ‏H295: كم شركةً من الأساسيّة فوق سعر افتتاحها في هذه القراءة — وأوّلُ اتفاقٍ في نافذته جهةُ اليوم حتى إغلاقه.
    ومعه ميلُ العقود القائمة (‏lean) مرّةً في اليوم متى حُفظت لقطتُها."""
    from app.services import oi_snapshot as SN
    from app.services.market_session import NY
    v = [p > o for s, (p, o) in px.items() if s in CORE and s not in ETFS and not s.startswith("^") and p and o]
    if len(v) < AGREE_MIN:
        return None
    now = _now().astimezone(NY)
    day, hm, up, n = now.date().isoformat(), now.strftime("%H:%M"), sum(v), len(v)
    if (d.get("side") or {}).get("date") != day:
        d["side"] = {"date": day, "rows": [], "hit": None}
    x = d["side"]
    x["rows"].append([hm, up, n])
    if not x["hit"] and AGREE_AT[0] <= hm <= AGREE_AT[1] and max(up, n - up) >= AGREE * n:
        x["hit"] = [hm, "call" if up > n - up else "put", round(100 * max(up, n - up) / n)]
    if x.get("lean") is None and (z := [v for s, w in (width or {}).items() if (v := SN.lean(s, day, w)) is not None]):
        x["lean"] = round(sum(z) / len(z), 2)
    return up, n


def own(d: dict, px: dict[str, tuple], alerts: list[dict]) -> None:
    """‏D1228 (المالك 2026-12-29: «كيو وسباي كلاهما بيع بنفس الاتجاه ولكن أحدهم خسر»): حركةُ كلّ رمزٍ عن افتتاحه في آخر قراءة — كان QQQ فوق افتتاحه 0.17٪
    وSPY تحته، فخسر بيعُ الأوّل وربح بيعُ الثاني. وتُختم على التنبيه حركةُ رمزه ساعةَ رصده (‏mv) — ليُقاس عليها."""
    from app.services.market_session import NY
    v = {s: round(100 * (p / o - 1), 2) for s, (p, o) in px.items() if p and o}
    if not v:
        return
    day = _now().astimezone(NY).date().isoformat()
    x = d.get("own") or {}
    d["own"] = {"date": day, "v": {**(x["v"] if x.get("date") == day else {}), **v}}
    for a in alerts:
        if a.get("tr") == {} and "mv" not in a and a["symbol"] in v:
            a["mv"] = v[a["symbol"]]


def suits(a: dict, mv: dict[str, float]) -> bool:
    """أرمزُ العقد نفسُه في اتجاه عقده الآن؟ الشراءُ فوق افتتاحه والبيعُ تحته — وما لم تُقرأ حركتُه لا يُحكم عليه."""
    m = mv.get(a.get("symbol"))
    return m is None or (m > 0 if a.get("type") == "call" else m < 0)


def lean(up: int, n: int) -> str | None:
    """الجهةُ التي تميل إليها الشركاتُ قبل أن تتأكّد — ولا جهةَ وهي متقاربة."""
    return ("call" if up > n - up else "put") if max(up, n - up) >= LEAN * n else None


def hist_alerts(sym: str, contract: str, kind: str, strike, expiry: str, bars: list) -> list[dict]:
    """تنبيهٌ من الماضي من شموع عقدٍ يومية: أوّلُ يومٍ فاق حجمُه ضعفَي كلِّ ما تداول قبله (والاهتمامُ لا يزيد عليه)، بمالٍ وأجلٍ في الشرط.
    والدخولُ إغلاقُه، والمسارُ ما بعده. وأوّلُ ثلاث شموعٍ تمهيدٌ لا يُنبَّه فيه (قد يبدأ تاريخُ المصدر بعد إدراج العقد)."""
    rows = []
    for b in bars or []:
        d = _bdate(b)
        if d:
            rows.append((d, b.get("high"), b.get("low"), b.get("close"), b.get("volume") or 0))
    rows.sort()
    cum, out = 0, []
    try:
        ex = date.fromisoformat(expiry)
    except Exception:                                             # noqa: BLE001
        return []
    for i, (d, h, lo, c, v) in enumerate(rows):
        dte = (ex - date.fromisoformat(d)).days
        if (i >= HIST_SKIP and c and c >= MIN_ASK and v >= MIN_VOL and v > VOL_OI * max(cum, 1) and v * c * 100 >= MIN_PREM and 0 <= dte <= HIST_DTE):
            path = [[r[0], r[1], r[2], r[3]] for r in rows[i + 1:]]
            out.append(refresh({"contract": contract, "symbol": sym, "type": kind, "strike": strike, "expiry": expiry, "dte": dte, "date": d,
                                "at": f"{d}T21:00:00+00:00", "vol": int(v), "oi": int(cum), "prem": round(v * c * 100), "entry": float(c),
                                "src": "hist", "status": "مستمرة", "path": path}))
            break
        cum += v
    return out


# ── لوحةُ النتائج ───────────────────────────────────────────────────────────────────────────────────────────────────────
def _bucket(a: dict) -> str:
    d = a.get("dte")
    return "dte1" if d is not None and d <= 1 else "dte14" if d is not None and d <= 14 else "dte60"


def stats(alerts: list[dict], reg: dict | None = None) -> dict:
    """الذروةُ بمستوياتها (كلوحة المنافس)، والمحقَّقُ بالقاعدة المعلنة، ومحاكاةُ الأهداف — لكلّ قسم."""
    def one(xs: list[dict]) -> dict:
        n = len(xs)
        done = [x for x in xs if x.get("rule_pct") is not None]
        wins = [x for x in done if x["rule_pct"] > 0]
        grid = []
        for tp in GRID_TP:
            for sl in GRID_SL:
                res = [sim(x.get("entry") or 0, x.get("path") or [], tp / 100, (sl / 100 if sl is not None else None),
                           (x.get("expiry") or "9999") < _today()) for x in xs]
                fin = [r[0] for r in res if r[2] and r[0] is not None]
                # ‏D1022 (قِيس على الخادم: «بلا وقف» أعطى فوزاً 100٪ — لأنّ المحسومَ فيه هو ما بلغ الهدفَ وحده والباقي مفتوحٌ لم يُحسب):
                # المتوسّطُ على الكلّ — المحسومُ بنتيجته والقائمُ بسعره الآن — فلا يُختار قانونٌ لأنّ خاسريه لم يُغلقوا بعد
                allp = [r[0] for r in res if r[0] is not None]
                grid.append({"tp": tp, "sl": sl, "n": len(fin), "win": round(100 * sum(1 for p in fin if p > 0) / len(fin), 1) if fin else None,
                             "avg": round(sum(fin) / len(fin), 1) if fin else None,
                             "n_all": len(allp), "win_all": round(100 * sum(1 for p in allp if p > 0) / len(allp), 1) if allp else None,
                             "avg_all": round(sum(allp) / len(allp), 1) if allp else None})
        return {"n": n, "open": sum(1 for x in xs if x.get("status") != "منتهية"),
                "peak": {str(L): sum(1 for x in xs if (x.get("peak_pct") or 0) >= L) for L in LEVELS},
                "max_peak": max([x.get("peak_pct") or 0 for x in xs] or [0]),
                "rule_n": len(done), "rule_win": round(100 * len(wins) / len(done), 1) if done else None,
                "rule_avg": round(sum(x["rule_pct"] for x in done) / len(done), 1) if done else None, "grid": grid}
    P = {"all": lambda a: True, "call": lambda a: a["type"] == "call", "put": lambda a: a["type"] == "put",
         "company": lambda a: a["symbol"] not in ETFS, "etf": lambda a: a["symbol"] in ETFS,
         "dte1": lambda a: _bucket(a) == "dte1", "dte14": lambda a: _bucket(a) == "dte14", "dte60": lambda a: _bucket(a) == "dte60",
         "live": lambda a: a.get("src", "live") == "live", "hist": lambda a: a.get("src") == "hist",
         "with": lambda a: with_regime(a, reg) == "with", "against": lambda a: with_regime(a, reg) == "against"}   # ‏D1024
    return {k: one([a for a in alerts if f(a)]) for k, f in P.items()}


# ── الحيّ ──────────────────────────────────────────────────────────────────────────────────────────────────────────────
async def run(symbols: list[str] | None = None, wide: bool = False, light: bool = False) -> dict:
    """دورةٌ حيّة: السلسلةُ الأقربُ من الطلب الأوّل نفسِه والأجلُ التالي بطلبٍ ثانٍ — ترصد الجديدَ وتبني شمعةَ اليوم للقائم.
    ‏wide (‏D1017): المجالُ الواسعُ بطلبٍ واحدٍ لكلّ رمز (الأجلُ الأقرب — وفيه أكثرُ النشاط القصير)، محجَّماً بما بقي من الحصّة.
    ‏light (‏D1222): ما بين الدورتين كلَّ عشر دقائق — الأساسيّةُ وحدها بأقرب أجلين، ولا يُتابَع فيها من القائم إلا ما قُرئ أجلُه، وبما يتّسع من الحصّة."""
    from app.services.options_chain import COUNTER
    if _JOB["on"]:
        return {"busy": True}
    # ‏D1222 (قيس على الخادم 2026-12-29: 6,879 طلباً من 10,000 عند 12:33 نيويورك): حصّةُ اليوم تضيق ظهراً فتتوقّف القراءةُ القصيرة ثلاثَ ساعات —
    # فتُحسب حينئذٍ على حصّة السعر الحيّ (1,290 من 15,000 ذلك اليوم)، ولا تجاوز ‏ROOM_LIVE منها فيبقى للشاشات نصيبُها
    need = 2 * len(CORE)
    who = "yahoo" if wide else next((w for w, s in (("yahoo", ROOM if light else 1.0), ("yahoo_live", ROOM_LIVE)) if room(need, w, s) >= need), None)
    if who is None:
        return {"full": True}
    token = COUNTER.set(who)
    _JOB.update(on=True, at=_now().isoformat(), msg="", calls=0)
    try:
        return await _cycle(symbols, wide, light)
    finally:                                                      # وخطأٌ في أيّ موضعٍ لا يترك الراصدَ «يعمل» فلا يبدأ بعده مسح
        COUNTER.reset(token)
        _JOB["on"] = False


async def _cycle(symbols: list[str] | None, wide: bool, light: bool) -> dict:
    from app.services import opt_tape as OT
    from app.services.options_chain import chain
    d = load()
    alerts = d.get("alerts") or []
    today = _today()
    seen = {(a["contract"], a["date"]) for a in alerts}
    open_by_sym: dict[str, list[dict]] = {}
    for a in alerts:
        if a.get("status") != "منتهية" and a.get("src", "live") == "live":
            open_by_sym.setdefault(a["symbol"], []).append(a)
    if wide:
        wl = [s for s in (symbols or await wide_list()) if s not in CORE]
        wl = wl[:room(len(wl))]
        watch, syms = set(wl), wl
        d["wide_n"] = len(wl)
    else:
        watch = set(symbols or CORE)                              # يُرصد الجديدُ من هذه وحدها، ويُتابَع القائمُ أينما كان
        syms = list(dict.fromkeys(list(watch) + ([] if light else list(open_by_sym))))
    sem = asyncio.Semaphore(4)
    new, px, width = 0, {}, {}
    tape: list[str] = []

    async def get(sym, t=None):
        _JOB["calls"] += 1
        return await chain(sym, t)

    async def one(sym: str) -> None:
        nonlocal new
        async with sem:
            try:
                base = await get(sym)
                if not base:
                    return
                S = base.get("price")
                px[sym] = S, base.get("open")
                exps = [e for e in base.get("expirations") or [] if 0 <= (e.get("dte") if e.get("dte") is not None else 99) <= MAX_DTE][:1 if wide else 2]
                chs = {}
                if base.get("expiry"):
                    chs[base["expiry"]] = base                    # الطلبُ الأوّلُ يحمل الأجلَ الأقربَ نفسَه — لا يُطلب ثانيةً
                want = [e["t"] for e in exps] + ([] if wide or light else [a["t"] for a in open_by_sym.get(sym, []) if a.get("t")])
                for t in dict.fromkeys(want):
                    if t not in chs:
                        ch = await get(sym, t)
                        if ch:
                            chs[t] = ch
                for e in exps:
                    ch = chs.get(e["t"])
                    if not ch or sym not in watch:
                        continue
                    if sym in ("SPY", "QQQ") and (w := _width(ch, S)):
                        width.setdefault(sym, {})[e["date"]] = w
                    OT.add(tape, sym, S, e["date"], ch, wide=wide)    # ‏D1217: ما قُرئ من عروضٍ قرب السعر يُحفظ — بلا طلبٍ زائد
                    for side, rows in (("C", ch.get("calls")), ("P", ch.get("puts"))):
                        for u in unusual([r for r in rows or [] if (r.get("last_trade") or today)[:10] >= today], side):      # ‏D1222: حجمُ عقدٍ لم يُتداول اليوم حجمُ أمسه
                            if (u["contract"], today) in seen:
                                continue
                            seen.add((u["contract"], today))
                            alerts.append(refresh({**u, "symbol": sym, "date": today, "at": _now().isoformat(), "expiry": e["date"], "t": e["t"],
                                                   "dte": e.get("dte"), "S": S, "src": "live", "scope": "wide" if wide else "core", "status": "مستمرة", "path": [], "tr": {}}))
                            new += 1
                for a in ([] if wide else open_by_sym.get(sym, [])):
                    ch = chs.get(a.get("t"))
                    if not ch:
                        continue
                    row = next((r for r in (ch.get("calls") if a["type"] == "call" else ch.get("puts")) or [] if r.get("contract") == a["contract"]), None)
                    if row:
                        p = max([x for x in (row.get("bid"), row.get("last")) if isinstance(x, (int, float))] or [0.0])
                        if p > 0:
                            _sample(a, float(p), today, tick=not light or a["date"] == today)
                        trail(a, row.get("bid"))
                    refresh(a)
            except Exception as e:                                # noqa: BLE001
                logger.info("الصفقاتُ غيرُ الاعتيادية: {} تعذّر ({})", sym, type(e).__name__)

    await asyncio.gather(*(one(s) for s in syms))
    if not wide and (g := agree(d, px, width)):
        OT.side(tape, *g)                                     # ‏D1226: وتُحفظ مع أسعار العقود في القراءة نفسِها
        for a in alerts:                                      # ونصيبُ الشركات فوق افتتاحها يُختم على ما رُصد في القراءة نفسِها — ليُقاس عليه
            if a.get("tr") == {} and "up" not in a:
                a["up"] = round(100 * g[0] / g[1])
    own(d, px, alerts)
    OT.write(tape)
    for a in alerts:
        if a.get("status") != "منتهية":
            refresh(a)
    d["alerts"] = alerts
    if px:                                                    # «آخر تحديث» وقتُ آخر قراءةٍ وصلت — ومسحٌ لم يردّ فيه المصدرُ لا يجدّده
        d["at"] = _now().isoformat()
    try:
        d["regime"] = await regime_map()                      # ‏D1024: لتقسيم النتائج مع السوق وعكسه
    except Exception:                                         # noqa: BLE001
        pass
    save(d)
    _JOB["msg"] = f"تنبيهاتٌ جديدة {new} · طلبات {_JOB['calls']}"
    return {"new": new, "total": len(alerts), "calls": _JOB["calls"]}


async def _bars(contract: str) -> list:
    from app.services.market_data import market_service as M
    try:
        return await asyncio.wait_for(M.get_bars(contract, "1d"), 40) or []
    except Exception:                                             # noqa: BLE001
        return []


async def settle(cap: int = 300) -> dict:
    """ليلاً (للحيّ ولما جاء من الماضي ولم يُحسم): المسارُ الحيُّ (عيّناتُ نصف الساعة) يُستبدل بشموع المصدر اليومية بعد يوم التنبيه — فقفزةٌ بين عيّنتين تُحسب. يومُ التنبيه
    نفسُه يبقى من العيّنات (ما قبل التنبيه ليس للمتابع)."""
    d = load()
    n = 0
    for a in d.get("alerts") or []:
        if n >= cap or a.get("settled"):
            continue
        n += 1
        bars = await _bars(a["contract"])
        days = sorted({(_bdate(b), b.get("high"), b.get("low"), b.get("close")) for b in bars if _bdate(b) and _bdate(b) > a["date"]})
        if days:
            first = [p for p in (a.get("path") or []) if p[0] == a["date"]] if a.get("src", "live") == "live" else []
            a["path"] = first + [list(x) for x in days]
        refresh(a)
        if a.get("status") == "منتهية":
            a["settled"] = True
    try:
        d["regime"] = await regime_map()
    except Exception:                                             # noqa: BLE001
        pass
    save(d)
    return {"settled": n}


async def backfill(budget: int = NIGHT_BUDGET, symbols: list[str] | None = None) -> dict:
    """من الماضي: لكلّ رمزٍ آجالُه حتى ‎60‎ يوماً وأعلى عقود كلّ أجلٍ اهتماماً، وشموعُها اليومية ⇒ ‏hist_alerts. يُكمل من حيث وقف (‏bf.done)."""
    from app.services.options_chain import chain
    from app.services.usage_tracker import can_call
    if _BF["on"]:
        return {"busy": True}
    _BF["on"] = True
    try:
        d = load()
        bf = d.setdefault("bf", {"done": [], "found": 0, "calls": 0})
        alerts = d.setdefault("alerts", [])
        seen = {(a["contract"], a["date"]) for a in alerts}
        calls = 0
        order = symbols or (CORE + [s for s in await wide_list() if s not in CORE])
        bf["total"] = len(order)
        for sym in order:
            if sym in bf["done"]:
                continue
            if calls >= budget or not can_call("yahoo") or room(1) < 1:
                break
            light = symbols is None and sym not in CORE
            n_exp, n_per = (HIST_EXP_W, HIST_PER_W) if light else (HIST_EXP, HIST_PER)
            base = await chain(sym)
            calls += 1
            if not base:
                bf["done"].append(sym)
                continue
            exps = [e for e in base.get("expirations") or [] if 0 <= (e.get("dte") or 0) <= HIST_DTE][:n_exp]
            for e in exps:
                ch = base if base.get("expiry") == e["t"] else await chain(sym, e["t"])
                calls += 0 if ch is base else 1
                if not ch:
                    continue
                cand = [(r, "call") for r in ch.get("calls") or []] + [(r, "put") for r in ch.get("puts") or []]
                cand = sorted([x for x in cand if (x[0].get("oi") or 0) >= HIST_MIN_OI and x[0].get("contract")], key=lambda x: -(x[0].get("oi") or 0))[:n_per]
                for r, kind in cand:
                    calls += 1
                    for al in hist_alerts(sym, r["contract"], kind, r.get("strike"), e["date"], await _bars(r["contract"])):
                        if (al["contract"], al["date"]) not in seen:
                            seen.add((al["contract"], al["date"]))
                            alerts.append(al)
                            bf["found"] += 1
                    await asyncio.sleep(0.25)
            bf["done"].append(sym)
        bf["calls"] = bf.get("calls", 0) + calls
        bf["at"] = _now().isoformat()
        save(d)
        return {"calls": calls, "done": len(bf["done"]), "found": bf["found"]}
    finally:
        _BF["on"] = False


def today(n: int | None = 10, cap: float | None = None) -> dict:
    """‏D1114 (المالك 2026-12-22: «وين التنبيهات وين الراصد»): تنبيهاتُ آخر يومٍ رصده الراصدُ حيّاً — عددُها بجهتيها وكم بلغ الضعفَ منها،
    وأعلاها قيمةً في كلّ جهةٍ بسعر تنبيهه وسعره الآن وأعلى ما بلغه. قراءةٌ خفيفةٌ للوحة «الصفقات».
    ‏D1222: ومعها جهةُ السوق (‏side) ووقتُ آخر قراءة، وما يتّسع له الرصيد (‏fit: ثمنُ العقد لا يجاوز ‏cap)، وكم تنبيهاً رابحٌ من كلّ تنبيهات الجهة (‏won).
    ‏D1228: والأعلى (‏best) ما اتّسع له الرصيدُ ورمزُه نفسُه في اتجاه عقده الآن (‏go).
    ‏D1232 (المالك 2026-12-30): والجهةُ (‏side) من قارئ جهة السوق كلَّ دقيقة (‏market_side) — وقراءةُ الشركات وحدها (‏agree) تبقى في الدفتر للقياس."""
    from app.services import market_side as MS
    from app.services.market_session import NY
    # ‏D1250 (المالك 2026-12-30: «تظهر فقط أول كم تنبيه وليس الكل»): وبلا ‏n فكلُّها، وما يناسب منها بعلامته (‏go) — تُطلب متى فُتحت القائمة
    d = load()
    al = [a for a in d.get("alerts") or [] if a.get("src", "live") == "live" and a.get("entry") and a.get("date")]
    day = max((a["date"] for a in al), default=None)
    out = {"date": day, "at": d.get("at"), "cap": cap, "side": MS.view(_now())}
    mv = (d.get("own") or {}).get("v") or {} if day and (d.get("own") or {}).get("date") == day else {}

    def lite(a: dict) -> dict:
        return {**{k: a.get(k) for k in ("contract", "symbol", "type", "strike", "expiry", "prem", "entry", "cur", "peak_pct", "at")},
                "now_pct": round((a["cur"] / a["entry"] - 1) * 100, 1) if a.get("cur") is not None else None, "tr": trailed(a), "mv": mv.get(a["symbol"])}
    for side in ("put", "call"):
        v = sorted((a for a in al if a["date"] == day and a.get("type") == side), key=lambda a: -(a.get("prem") or 0))
        fit = [a for a in v if cap is None or a["entry"] <= cap]
        go = [a for a in fit if suits(a, mv)]
        fine = {id(a) for a in go}
        ends = [p for a in v if (p := result(a)) is not None]
        out[side] = {"n": len(v), "prem": sum(a.get("prem") or 0 for a in v), "x2": sum(1 for a in v if (a.get("peak_pct") or 0) >= 100), "fit": len(fit), "go": len(go), "won": [sum(p > 0 for p in ends), len(ends)],
                     "rows": [lite(a) | {"go": id(a) in fine} for a in v[:n]], "best": [lite(a) for a in go[:n or 10]]}
    return out


def view(limit: int = 200) -> dict:
    d = load()
    al = d.get("alerts") or []
    rg = d.get("regime") or {}
    lite = [{**{k: v for k, v in a.items() if k != "path"}, "etf": a["symbol"] in ETFS, "src": a.get("src", "live"), "bucket": _bucket(a), "reg": with_regime(a, rg)}
            for a in sorted(al, key=lambda a: a.get("at") or "", reverse=True)[:limit]]
    bf = d.get("bf") or {}
    return {"at": d.get("at"), "rule": {"tp": TP * 100, "sl": SL * 100, "cost": COST * 100},
            "criteria": {"max_dte": MAX_DTE, "min_vol": MIN_VOL, "vol_oi": VOL_OI, "min_prem": MIN_PREM, "hist_dte": HIST_DTE},
            "stats": stats(al, d.get("regime") or {}), "alerts": lite, "regime": (d.get("regime") or {}).get(max(d.get("regime") or {"": ""})), "job": dict(_JOB), "scope": {"core": len(CORE), "wide": d.get("wide_n") or 0},
            "bf": {"done": len(bf.get("done") or []), "total": bf.get("total") or len(CORE), "found": bf.get("found", 0), "at": bf.get("at")}}

"""سجلُّ أسعار العقود القصيرة داخل الجلسة (‏D1217 · H281).

المالك 2026-12-29: «وانتبه للنقطة أن تجعل الاختبار واقعي وحقيقي ومنطقي». والماسحُ يقرأ عروضَ العقود كلَّ نصف ساعةٍ ولا يحفظ إلا التنبيهات،
فكانت أنماطُ اليوم الواحد تُختبر بثمنٍ محسوب. فيُحفظ هنا ما قرب من السعر كما قُرئ: عرضُه وطلبُه وحجمُه، بلا طلبٍ زائدٍ في دورات المسح — وقراءتان
خفيفتان أوّلَ الجلسة وعند إغلاقها. سجلٌّ يُختبر عليه، لا قرارَ شراءٍ يُبنى فيه. والعروضُ عند المزوّد متأخّرةٌ ربعَ ساعة: يُحسب ذلك عند القراءة.

سطرٌ لكلّ (رمزٍ وانتهاءٍ وقراءة): ‏t وقتُ القراءة (عالميّ) · s الرمز · S سعرُه · e الانتهاء · k درجاتٌ: [الدرجة، طلبُ الكول، عرضُه، حجمُه، طلبُ البوت، عرضُه، حجمُه]،
ويُزاد عليها في أوّل قراءةٍ من اليوم العقودُ القائمةُ للكول والبوت. ومع كلّ قراءةٍ سطرُ جهةِ السوق: كم شركةً فوق افتتاحها (‏D1226)."""
from __future__ import annotations

import asyncio
import gzip
import json
import os
import time
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from loguru import logger

NY = ZoneInfo("America/New_York")
BAND = {"SPY": 0.025, "QQQ": 0.03, "IWM": 0.03, "^SPX": 0.015}      # المدى حول السعر: ضيّقٌ للمؤشّر وواسعٌ للشركة
CORE_BAND = WIDE_BAND = 0.10
MOST, MOST_WIDE = 40, 6                                              # أكثرُ الدرجات في السطر: للأساسيّ وللواسع
DEEP = {"SPY", "QQQ", "IWM"}                                         # لها انتهاءٌ كلَّ يوم، فتُقرأ أربعةُ انتهاءاتٍ أوّلَ الجلسة وآخرَها
KEEP_DAYS = 400
FRESH = 3600                                                         # قراءةُ الإغلاق تلزمها قراءةٌ في الساعة الأخيرة (تمنع العطلَ ونصفَ اليوم)
SIDE = "#side"                                                       # سطرُ جهة السوق في القراءة نفسها (‏D1226)
_SEEN: set[tuple[str, str, str]] = set()


def _now() -> datetime:
    return datetime.now(timezone.utc)


def folder() -> str:
    d = os.path.join(os.environ.get("SP_STATE_DIR", "/app/storage"), "optape")
    os.makedirs(d, exist_ok=True)
    return d


def path(day: str) -> str:
    return os.path.join(folder(), f"{day}.jsonl.gz")


def today(now: datetime | None = None) -> str:
    return (now or _now()).astimezone(NY).date().isoformat()


def _side(rows: list[dict] | None) -> dict[float, dict]:
    return {float(r["strike"]): r for r in rows or [] if isinstance(r.get("strike"), (int, float))}


def line(sym: str, S, expiry: str, ch: dict, wide: bool = False, now: datetime | None = None) -> str | None:
    """سطرُ القراءة: أقربُ الدرجات إلى السعر ممّا له عرضُ بيع. وما لا سعرَ له أو لا عرضَ فيه لا يُسجَّل — لا اختلاق."""
    if not isinstance(S, (int, float)) or S <= 0:
        return None
    now = now or _now()
    c, p = _side(ch.get("calls")), _side(ch.get("puts"))
    band = WIDE_BAND if wide else BAND.get(sym, CORE_BAND)
    ks = sorted((k for k in set(c) | set(p) if abs(k / S - 1) <= band and ((c.get(k, {}).get("ask") or 0) > 0 or (p.get(k, {}).get("ask") or 0) > 0)),
                key=lambda k: abs(k - S))[:MOST_WIDE if wide else MOST]
    if not ks:
        return None
    first = (today(now), sym, expiry)
    oi = first not in _SEEN
    if oi:
        if len(_SEEN) > 5000:
            _SEEN.clear()
        _SEEN.add(first)
    g = lambda r, f: (r or {}).get(f)                                # noqa: E731
    out = []
    for k in sorted(ks):
        a, b = c.get(k), p.get(k)
        row = [k, g(a, "bid"), g(a, "ask"), g(a, "volume"), g(b, "bid"), g(b, "ask"), g(b, "volume")]
        out.append(row + [g(a, "oi"), g(b, "oi")] if oi else row)
    return json.dumps({"t": now.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M"), "s": sym, "S": round(float(S), 4), "e": expiry, "k": out},
                      separators=(",", ":"))


def add(buf: list[str], sym: str, S, expiry: str, ch: dict | None, wide: bool = False, now: datetime | None = None) -> None:
    """يضيف سطرَ القراءة إلى ما سيُكتب — ولا يُسقط المسحَ خطأٌ فيه."""
    try:
        x = line(sym, S, expiry, ch or {}, wide, now)
        if x:
            buf.append(x)
    except Exception as e:                                           # noqa: BLE001
        logger.info("سجلُّ العقود: {} تعذّر ({})", sym, type(e).__name__)


def write(buf: list[str], now: datetime | None = None) -> int:
    """يُلحق ما قُرئ بملفّ يومه (بتاريخ نيويورك)، ويُحذف ما جاوز ‏KEEP_DAYS عند بدء ملفٍّ جديد."""
    if not buf:
        return 0
    try:
        f = path(today(now))
        new = not os.path.exists(f)
        with gzip.open(f, "at", encoding="utf-8", compresslevel=6) as h:
            h.write("\n".join(buf) + "\n")
        if new:
            for x in days()[:-KEEP_DAYS]:
                os.remove(path(x))
        return len(buf)
    except Exception as e:                                           # noqa: BLE001
        logger.warning("سجلُّ العقود: لم يُكتب ({})", type(e).__name__)
        return 0


def days() -> list[str]:
    return sorted(x[:10] for x in os.listdir(folder()) if x.endswith(".jsonl.gz"))


def side(buf: list[str], up: int, n: int, now: datetime | None = None) -> None:
    """‏D1226 · ‏H295: كم شركةً فوق افتتاحها في هذه القراءة — بجوار أسعار عقودها، فيُحكم على «جهة اليوم» بسعرٍ مقروءٍ لا محسوب."""
    buf.append(json.dumps({"t": (now or _now()).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M"), "s": SIDE, "up": up, "n": n}, separators=(",", ":")))


def _lines(day: str):
    with gzip.open(path(day), "rt", encoding="utf-8") as h:
        for x in h:
            if x.strip():
                yield json.loads(x)


def read(day: str):
    """سطورُ عقود اليوم واحداً واحداً — لا يُحمَّل الملفُّ كلُّه في الذاكرة."""
    return (x for x in _lines(day) if x["s"] != SIDE)


def sides(day: str) -> list[tuple[str, int, int]]:
    """قراءاتُ جهة اليوم: الوقتُ والشركاتُ فوق افتتاحها وعددُها."""
    return [(x["t"], x["up"], x["n"]) for x in _lines(day) if x["s"] == SIDE]


async def sweep(closing: bool = False) -> dict:
    """قراءةٌ خفيفةٌ للأساسيّة خارج دورات المسح: أوّلَ الجلسة (أسعارُ 9:37)، وبُعيد الإغلاق (أسعارُ 15:53) — بحصّةِ المصدر نفسِها."""
    from app.services import uoa
    from app.services.options_chain import chain
    if closing:
        f = path(today())
        if not os.path.exists(f) or time.time() - os.path.getmtime(f) > FRESH:
            return {"skip": "لا قراءةَ في آخر ساعةٍ من جلسة اليوم"}
    if uoa.room(len(uoa.CORE) * 3) < len(uoa.CORE) * 3:
        return {"skip": "حصّةُ المصدر"}
    buf: list[str] = []
    sem = asyncio.Semaphore(3)

    async def one(sym: str) -> None:
        async with sem:
            try:
                base = await chain(sym)
                if not base:
                    return
                exps = [e for e in base.get("expirations") or [] if 0 <= (e.get("dte") if e.get("dte") is not None else 99) <= uoa.MAX_DTE][:4 if sym in DEEP else 2]
                for e in exps:
                    ch = base if e["t"] == base.get("expiry") else await chain(sym, e["t"])
                    add(buf, sym, base.get("price"), e["date"], ch)
            except Exception as e:                                   # noqa: BLE001
                logger.info("سجلُّ العقود: {} تعذّر ({})", sym, type(e).__name__)

    await asyncio.gather(*(one(s) for s in uoa.CORE))
    return {"lines": write(buf)}

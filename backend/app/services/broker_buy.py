"""‏D1205 — خطّةُ عقد الغد: ليلةَ الإشارة يُشترى عقدٌ يوميٌّ واحدُ النوع على S&P 500 بلا بيع عقد — بدفترها على الحساب التجريبيّ وفي محفظة صقر.

الحسابُ الأساسيُّ رفض عقدَي ليلة الإشارة في أمرٍ واحدٍ وفي أمرين («No short sell»، 2026-12-28)، والمالكُ: «بامكانك عمل أمرين بدل أمرٍ واحدٍ مركّب لحلّ
المشكلة». والبيعُ هو المرفوضُ لا تركيبُ الأمر، فهذه الخطّةُ لا بيعَ فيها:

- العقدُ ‏XSPBW: يدفع 100$ إن أغلق المؤشّرُ غداً عند حدّه فأعلى، ولا شيءَ دونه. وخسارتُه ثمنُه.
- حكمت ‏H121 بأنّ لا بائعَ لعقد الغد في جلسة اليوم، فنُقضت: نُفّذ أمرُه على التجريبيّ 2026-12-28 بـ0.88 في ثوانٍ، وعرضُه وطلبُه بسنتين (‏H253).
- حدُّه على حركةٍ كاملةٍ متوقَّعةٍ تحت السعر، و85٪ من الرصيد تقلّ بنموّه كالمعتمدة (‏broker_big.share)، وحدُّ الأمر ‏ROOM فوق السعر المحسوب.
- قيس بحجم هذا الملفّ وحدّ أمره في ‏scripts/research/saqr_paths/binary_night.py على عروض SPY المسجَّلة: نجح 93–95٪ من أوامره، والأسبوعُ بالوسيط
  ‎+1.7٪ في 2016–2022 و‎+3.1٪ منذ نوفمبر 2022 — دون عقدَي المعتمدة (‎+2.2 و‎+3.8٪)، ونزل الرصيدُ دون نصفه في نحو ربع البدايات.
- ‏D1209 (المالك 2026-12-28: «لا مانع، الفكرة جميلة وممتازة»): ليلةٌ صعد مؤشّرُ الخوف ‏VIX في يومها أضعفُ في كلّ عهد، فتُشترى بنصف المبلغ — وما لم
  يُقرأ فيها ‏VIX كذلك. النموُّ يكاد لا يتغيّر (‎+1.6 و‎+3.0٪ في الأسبوع) والنزولُ دون نصف الرصيد 21 و14٪ من البدايات بدل 25 و22٪ (‏H257)
- ‏D1214 (المالك 2026-12-29: «نحاول أن يكون كل يوم أو على الأقل نصف الأسبوع»): وليلةٌ تراجع فيها السوقُ الصاعد تُشترى كذلك — بعقدٍ واحدٍ لا غير،
  وسجلُّها في البوّابة وحدَها (‏buy3) فتُوقف وحدَها. كانت ليلةَ ثالثِ إغلاقٍ هابط (‏H269)، فصارت بمقياس خطّة عقد الشركات نفسِه (‏D1219 · ‏H288):
  «قوّةُ السوق» دون 30 والصندوقان فوق متوسّط 200 يوم، وحدُّها حدُّ ليلة الإشارة. نجح 95 ثمّ 90 ثمّ 96٪ من أوامرها بدل 92 و85 و91، على 132 ليلةً
  بدل 90، وربحُ العقد ‎+5.7 ثمّ ‎+1.3 ثمّ ‎+5.7$
- عمولتُه في الدفتر عمولةُ الحساب الأساسيّ لكلّ عقد (‏2.29$) لا عمولةُ التجريبيّ (نحو 0.2$): فهي لذاك الحساب، والرصيدُ رصيدُه.
- خطواتُ الأمر من إرسالٍ وتنفيذٍ وحسمٍ خطواتُ الخطّة السريعة نفسُها (‏broker_fast)، و‏w = 0 في السطر تعني عقداً واحداً لا عقدين (‏saqr_spread).
"""
from __future__ import annotations

import math
import os
import sys
from datetime import date, datetime

from app.services import broker_big as BG
from app.services import broker_fast as FA
from app.services import broker_ibkr as BK
from app.services import plan_gate as PG
from app.services import saqr_range as RG
from app.services import saqr_spread as SS

KEY = "buy"
START = 250.0
DOWN = 1.0                                      # بُعدُ الحدّ تحت السعر بالحركة المتوقَّعة
ROOM, TOP = 0.04, 0.96                          # حدُّ الأمر فوق المحسوب — نفّذ 81–90٪ من لياليه المقيسة — وأعلى ثمنٍ يبقى معه ربح
FEE = RG.MAIN_FEE
RATE = 1.4, 3.9                                 # وسيطُ نموّ الأسبوع ٪ في 2016–2022 ومنذ نوفمبر 2022، بليلتَيها ونصف المبلغ (‏H288)
HALF = 0.5                                      # نصيبُ ليلةٍ صعد فيها ‏VIX من مبلغها (‏H257)
total = BG.total


def _path() -> str:
    return os.path.join(os.path.dirname(FA._path()), "broker_buy.json")


def load(path: str | None = None) -> dict:
    from app.core.state_file import load_json
    return {"n": 1, "from": None, "cash": START, "rows": [], "past": [], "day": None, "why": None, "week": None, "base": START, "weeks": [], **load_json(path or _path())}


def save(d: dict, path: str | None = None) -> None:
    FA.save(d, path or _path())


def size(fear: float | None) -> float:
    """نصيبُ الليلة من مبلغها: كاملٌ متى لم يصعد مؤشّرُ الخوف عن إغلاق أمس، ونصفٌ متى صعد أو تعذّرت قراءتُه."""
    return 1.0 if fear is not None and fear <= 0 else HALF


def weak(px: float, avg: float) -> float | None:
    """ما تُشترى الليلةُ دونه من «قوّة السوق» — ولا شيءَ والمؤشّرُ دون متوسّط 200 يومٍ أو نوعُها موقوف."""
    from app.services.broker_firm import BUY
    return BUY if PG.allowed("buy3") and px > avg else None


def kind(closes: list[float], px: float, st: float | None = None) -> str | None:
    """نوعُ الليلة: إشارةُ القوّة، أو تراجعُ السوق الصاعد (قوّتُه دون 30)، أو لا شيء."""
    if RG.strong(closes, px):
        return "strong"
    return "dip" if st is not None and st < (weak(px, RG.watch(closes)["avg"]) or 0) else None


async def mood(closes: list[float], px: float, now: datetime) -> tuple[bool, float | None]:
    """(أحُسم أمرُ القراءة؟، قوّةُ السوق والصندوقان فوق متوسّط 200 يوم) — ولا تُقرأ ليلةَ الإشارة ولا والنوعُ موقوف."""
    from app.services import broker_firm as FM
    if RG.strong(closes, px) or not PG.allowed("buy3"):
        return True, None
    try:
        st, over = await FM.mood(now)
    except Exception:                                              # noqa: BLE001 — تُعاد في الدقيقة التالية
        st, over = None, False
    return st is not None, st if over else None


def strike(px: float, vol: float) -> int:
    """حدُّ عقد الليلة: على ‏DOWN من حركة الغد المتوقَّعة تحت السعر."""
    return math.floor(px / 10 * math.exp(-DOWN * RG.VOL_K * vol / 100 / math.sqrt(252)) + 1e-9)


def price(px: float, vol: float, k: float) -> tuple[float, float]:
    """(ثمنُ العقد المحسوب، حدُّ أمره) — واحدٌ للخطّة ولامتحان تنفيذها (‏D1227)."""
    from app.services.saqr_replay import ask
    est = ask(px / 10, k, vol, "C")
    return est, min(TOP, round(est + ROOM, 2))


def pick(worth: float, cash: float, px: float, vol: float, part: float = 1.0) -> dict | None:
    """عقدُ الغد وعددُه: ما تتّسع له الحصّةُ بنصيب الليلة (وصفرٌ: عقدٌ واحد)، وواحدٌ متى كفاه النقدُ ولم تتّسع له."""
    if not 4 < vol < 100 or px <= 0:
        return None
    k = strike(px, vol)
    est, cap = price(px, vol, k)
    if cap < est:
        return None
    one = 100 * cap + FEE
    q = min(int(part * BG.share(worth) * worth / (100 * est + FEE) + 1e-9), int(cash / one + 1e-9), int(SS.MAX_COST / (100 * cap)), RG.MAX_SETS)
    if q < 1 and cash >= one:
        q = 1
    return {"k": k, "w": 0, "qty": q, "est": est, "cap": cap} if q > 0 else None


async def decide(d: dict, now: datetime, clock: tuple[datetime, datetime]) -> tuple[str | None, bool, dict | None]:
    """(سببُ الامتناع، أهو قرارُ الليلة كلِّها، أمرُ الليلة) — لحساب الوسيط ولمحفظة صقر."""
    from app.services.saqr_rebound import _next_day
    if not PG.allowed(KEY):
        return PG.WHY, True, None
    today = RG._today(now)
    x, err = await RG.read(now, clock[1])
    if x is None or x["px"] is None or x["vol"] is None:
        return err or ("لم يصل سعر S&P 500 الآن." if x["px"] is None else "لم تصل قراءة VIX1D بعد."), False, None
    nxt, worth = _next_day(date.fromisoformat(today), 1), FA.worth_of(d, x["px"])
    if RG.far(today, nxt.isoformat()):
        return "لا شراء الليلة: عطلة طويلة قبل الجلسة القادمة.", True, None
    seen, st = await mood(x["closes"], x["px"], now)
    if not seen:
        return "لم تصل قراءة قوة السوق بعد.", False, None
    if (how := kind(x["closes"], x["px"], st)) is None:
        return "لا إشارة شراء الليلة.", True, None
    dip = how == "dip"
    part = 0.0 if dip else size(x.get("fear"))
    g = pick(worth, d["cash"], x["px"], x["vol"], part)
    if g is None:
        return "لا شراء الليلة: الرصيد في صفقة تُحسم بعد الإغلاق." if FA._of(d, "held") else "لا شراء الليلة: لا عقد يناسب رصيد الخطة.", True, None
    return None, True, FA.row(d, g, x, now, nxt, clock, right="C", strong=not dip, kind=how, worth=round(worth, 2), one_fee=FEE, part=part, **({"st": round(st, 1)} if dip else {}))


_close = BG._close


async def _settle(d: dict, now: datetime, save=save) -> None:
    await BG._settle(d, now, save)


async def tick(now: datetime | None = None) -> None:
    await FA.tick(now, sys.modules[__name__])


def halted() -> list[str]:
    return FA.halted(sys.modules[__name__])


def view() -> dict | None:
    return board(load()) if BK.configured() and not BK.live() else None


def board(d: dict) -> dict:
    from app.services import saqr_trader as T
    v, w = total(d), BG._monday(RG._today(T._now()))
    return {"n": d["n"], "value": v, "start": START, "goal": FA.plan()["goal"], "share": BG.share(v), "rate": list(RATE), "on": bool(d["from"]), "why": d["why"],
            "week": BG._grown(d, v) if d["week"] == w else 0.0, "pct": round(100 * (v / START - 1), 2), "weeks": [x for x in d["weeks"] if x["w"] != w][-6:][::-1],
            "past": [{k: x[k] for k in ("n", "end", "value", "how")} for x in d["past"][-4:]][::-1], "rows": FA.told(d["rows"])}

"""‏D1174 · ‏D1176 — القاعدةُ الأكبر، وهي الخطّةُ المعتمدة: ليلةَ الإشارة عقدا S&P 500 بـ85٪ من الرصيد، بدفترها على الحساب التجريبيّ وفي محفظة صقر.

المالك 2026-12-25: «شغّل القاعدة الأكبر على الحساب التجريبي»، ثمّ «طبّق الخطة التي وصلت إليها أعلى نسبة أبحاث نمو أسبوعي».

- الحدُّ على ثلاثة أرباع الحركة المتوقَّعة تحت السعر، وأعرضُ عقدين تتّسع لهما 85٪ من الرصيد، وإلا فأصغرُ أمرٍ ما كفاه النقد. والحصّةُ من الرصيد كما هو الليلةَ، فبعد خسارةٍ يصغر الأمرُ ولا يكبر.
- مالُ الليلة لا يعود إلا بعد إغلاق الغد، فإن تتابعت ليلتا إشارةٍ اشترت الثانيةُ بما بقي — كما قيس.
- قيس في ‏scripts/research/saqr_paths/big_rule.py (‏H199) بعرض SPY وطلبه الحقيقيّين وبحجم هذا الملفّ وحدّ أمره: ثمّ على آلاف الترتيبات لليالي (‏big_boot.py): من 250$ وسيطُ الأسبوع ‎+3.7٪ منذ نوفمبر 2022
  و‎+2.1٪ في 2016–2022، ونزل الرصيدُ دون نصفه في نحو 20٪ من البدايات. وتاريخٌ واحدٌ متّصلٌ كان يقول ‎+4.8٪ لأنّ ما فاته من الليالي المتتابعة صادف أنّه خسر (‏D1177). وبثلاثة أرباعه ‎+3.3 و‎+2.0٪. وكان القياسُ الأوّل قد اختار ‎−1 لأنّه أعاد مالَ الليلة قبل موعده؛ وبعد تصحيحه صار ‎−1 دون ‎−0.75 في العهدين.
- الدفترُ وحدَه من 250$ (‏broker_big.json)، وخطواتُ الأمر من إرسالٍ وتنفيذٍ وحسمٍ خطواتُ الخطّة السريعة نفسُها (‏broker_fast). ولمحفظة صقر دفترُها (‏saqr_plans)، ولا يُمسّ نقدُها ولا الحسابُ الأساسيّ.
"""
from __future__ import annotations

import math
import os
import sys
from datetime import date, datetime, timedelta

from app.services import broker_fast as FA
from app.services import broker_ibkr as BK
from app.services import saqr_range as RG
from app.services import saqr_spread as SS

KEY = "big"
START = 250.0
SHARE = 0.85
RATE = 2.1, 3.7                                 # وسيطُ نموّ الأسبوع ٪ كما قيس في 2016–2022 ومنذ نوفمبر 2022 على ترتيبات الليالي كلِّها (‏D1177)
DOWN = 0.75                                     # بُعدُ الحدّ تحت السعر بالحركة المتوقَّعة
OVER = 0.02                                     # ما يزيده السوقُ على السعر المحسوب لكلّ نقطةٍ في الوسط (‏D1172) — للحجم، والحدُّ حدُّ ‏SS.market
LOW = 90.0                                      # دون هذا قد لا يُشترى أصغرُ أمر — فتبدأ دورةٌ جديدة


def _path() -> str:
    return os.path.join(os.path.dirname(FA._path()), "broker_big.json")


def load(path: str | None = None) -> dict:
    from app.core.state_file import load_json
    return {"n": 1, "from": None, "cash": START, "rows": [], "past": [], "day": None, "why": None, "week": None, "base": START, "weeks": [], **load_json(path or _path())}


def save(d: dict, path: str | None = None) -> None:
    FA.save(d, path or _path())


def total(d: dict) -> float:
    """الرصيدُ والمفتوحُ بكلفته."""
    return round(d["cash"] + sum(FA._cost(r) for r in FA._of(d, "held")), 2)


def _monday(day: str) -> str:
    x = date.fromisoformat(day[:10])
    return (x - timedelta(days=x.weekday())).isoformat()


def _grown(d: dict, v: float) -> float:
    """نموُّ الأسبوع الذي في الدفتر ٪ — ومعه ما خسرته دورةٌ انتهت فيه، فلا تُخفيه الدورةُ الجديدة."""
    x = v / d["base"] * (1 + d["weeks"][-1]["pct"] / 100 if d["weeks"] and d["weeks"][-1]["w"] == d["week"] else 1)
    return round(100 * (x - 1), 2)


def aim(d: dict, v: float, w: str) -> dict:
    """‏D1179: هدفُ الأسبوع بالدولار من رصيد أوّله (أو من بداية دورةٍ بدأت فيه)، وما بقي حتى يُبلغ — مقياسٌ يُعرض، لا يُكبِّر صفقةً ولا يفتحها."""
    from app.services import saqr_trader as T
    base = d["base"] if d["week"] == w and d["base"] else v
    was, up = T.week_goal(100 * (v / base - 1) if base else 0)
    at = lambda p: round(base * (1 + p / 100), 2)                 # noqa: E731
    return {"value": at(up), "left": round(at(up) - v, 2), "was": at(was) if was else None}


def _note(d: dict, v: float) -> None:
    d["weeks"] = [*(x for x in d["weeks"] if x["w"] != d["week"]), {"w": d["week"], "pct": _grown(d, v)}][-52:]


def _roll(d: dict, today: str) -> bool:
    """أسبوعٌ جديد: يُسجَّل ما قبله بنموّه، وما بعده من رصيد أوّله."""
    if d["week"] == (w := _monday(today)):
        return False
    v = total(d)
    if d["week"] and d["from"]:
        _note(d, v)
    d.update(week=w, base=v)
    return True


def pick(worth: float, cash: float, px: float, vol: float) -> dict | None:
    """أعرضُ عقدين تتّسع لهما الحصّةُ ويكفي حدَّهما النقد، وأصغرُ أمرٍ متى كفاه النقدُ ولم تتّسع له الحصّة."""
    from app.services.saqr_replay import ask
    if not 4 < vol < 100 or px <= 0:
        return None
    x = px / 10
    k = math.floor(x * math.exp(-DOWN * RG.VOL_K * vol / 100 / math.sqrt(252)) + 1e-9)
    for w in SS.WIDTHS:
        est, cap = ask(x, k, vol, "C", w), SS.market(px, vol, k, w)
        if 100 * (w - est) <= SS.FEE:
            continue
        q = min(int(SHARE * worth / (100 * (est + OVER * w) + SS.FEE) + 1e-9), int(cash / (100 * cap + SS.FEE) + 1e-9), int(SS.MAX_COST / (100 * cap)), RG.MAX_SETS)
        if q < 1 and w == SS.WIDE and cash >= 100 * cap + SS.FEE:
            q = 1
        if q > 0:
            return {"k": k, "w": w, "qty": q, "est": est, "cap": cap}
    return None


def climbs(_r: dict) -> bool:
    """‏D1178: آخرُ ما يُرسل في الليلة على الحساب التجريبيّ — فسعرُه المتدرّج لا يوقف أحداً."""
    return True


async def decide(d: dict, now: datetime, clock: tuple[datetime, datetime]) -> tuple[str | None, bool, dict | None]:
    """(سببُ الامتناع، أهو قرارُ الليلة كلِّها، أمرُ الليلة)."""
    from app.services.saqr_rebound import _next_day
    today = RG._today(now)
    x, err = await RG.read(now, clock[1])
    if x is None or x["px"] is None or x["vol"] is None:
        return err or ("لم يصل سعر S&P 500 الآن." if x["px"] is None else "لم تصل قراءة VIX1D بعد."), False, None
    nxt, worth = _next_day(date.fromisoformat(today), 1), FA.worth_of(d, x["px"])
    if RG.far(today, nxt.isoformat()):
        return "لا شراء الليلة: عطلة طويلة قبل الجلسة القادمة.", True, None
    if not RG.strong(x["closes"], x["px"]):
        return "لا إشارة شراء الليلة.", True, None
    g = pick(worth, d["cash"], x["px"], x["vol"])
    if g is None:
        return "لا شراء الليلة: الرصيد في صفقة تُحسم بعد الإغلاق." if FA._of(d, "held") else "لا شراء الليلة: لا عقد يناسب رصيد الخطة.", True, None
    return None, True, FA.row(d, g, x, now, nxt, clock, strong=True, worth=round(worth, 2))


def _close(d: dict, day: str, how: str) -> None:
    if how != "lost":                                             # وما لا يُعرف ما نُفّذ منه لا يُختلق له نموّ
        _note(d, d["cash"])
    d["past"].append({"n": d["n"], "from": d["from"], "end": day, "value": None if how == "lost" else round(d["cash"], 2), "how": how})
    d.update({"n": d["n"] + 1, "from": None, "cash": START, "base": START, "why": None})


async def _settle(d: dict, now: datetime, save=save) -> None:
    if _roll(d, RG._today(now)):
        save(d)
    await FA._mature(d, now, save)
    if d["from"] and d["cash"] < LOW and not FA._of(d, "held", "retry", "sent"):
        _close(d, RG._today(now), "out")
        save(d)


async def tick(now: datetime | None = None) -> None:
    await FA.tick(now, sys.modules[__name__])


def halted() -> list[str]:
    return FA.halted(sys.modules[__name__])


def view() -> dict | None:
    return board(load()) if BK.configured() and not BK.live() else None


def board(d: dict) -> dict:
    from app.services import saqr_trader as T
    v, w = total(d), _monday(RG._today(T._now()))
    return {"n": d["n"], "value": v, "start": START, "goal": FA.plan()["goal"], "share": SHARE, "rate": list(RATE), "on": bool(d["from"]), "why": d["why"], "week": _grown(d, v) if d["week"] == w else 0.0, "aim": aim(d, v, w), "pct": round(100 * (v / START - 1), 2),
            "weeks": [x for x in d["weeks"] if x["w"] != w][-6:][::-1], "past": [{k: x[k] for k in ("n", "end", "value", "how")} for x in d["past"][-4:]][::-1], "rows": FA.told(d["rows"])}

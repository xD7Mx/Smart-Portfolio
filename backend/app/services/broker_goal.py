"""‏D1171 — خطّةُ الأهداف: هدفُ الشهر في التطبيق هو الذي يقود الشراء، لا مقياساً يُعرض وحده.

المالك 2026-12-25: «أبغى أربح حسب بنك أهداف التطبيق سواء للصفقة أو اليومي أو الأسبوعي أو الشهري».

- الهدفُ أوّلُ درجةٍ في هدف الشهر (‏saqr_trader.MONTH_FIRST): ‎+8٪ من رصيد أوّل الشهر. وكلَّ ليلة إشارةٍ يُشترى من عقدَي S&P 500 أبعدُهما حدّاً ممّا يكفي ربحُه لِما بقي من الهدف،
  بنصف الرصيد على الأكثر. وما لم يكفِ شيءٌ منها فأكبرُها ربحاً. ومتى بُلغ الهدفُ وقف الشراءُ حتى الشهر القادم.
- وبعد خسارةٍ لا يُكبَّر الأمرُ ليعوّضها: يُطلب من الليلة ‎+8٪ ممّا بقي لا ما نقص (قرارُ المالك 2026-12-24).
- قيس في ‏scripts/research/saqr_paths/goal_plan.py (‏H200) على سبعة عهودٍ منذ 1990، واثنان منها بأسعارٍ حقيقيّة: بلغ الهدفَ في 79٪ من الأشهر ذات الصفقة، والقاعدةُ المعتادة في 50٪.
- الدفترُ وحدَه من 250$ (‏broker_goal.json)، وخطواتُ الأمر من إرسالٍ وتنفيذٍ وحسمٍ خطواتُ الخطّة السريعة نفسُها (‏broker_fast). للحساب التجريبيّ ومحفظة صقر، ولا يمسّ الحسابَ الأساسيّ.
"""
from __future__ import annotations

import math
import os
import sys
from datetime import datetime

from app.services import broker_fast as FA
from app.services import broker_ibkr as BK
from app.services import saqr_range as RG
from app.services import saqr_spread as SS

KEY = "goal"
START = 250.0
GOAL = 0.08
SHARE = 0.5                                     # أكثرُ ما يدخل الليلةَ من الرصيد
DOWN = 1.25, 1.0, 0.75, 0.5                     # أبعادُ الحدّ عن السعر بالحركة المتوقَّعة — الأبعدُ أوّلاً
LOW = 90.0                                      # دون هذا قد لا يُشترى أصغرُ أمر (80 إلى 88$) — فتبدأ دورةٌ جديدة


def _path() -> str:
    return os.path.join(os.path.dirname(FA._path()), "broker_goal.json")


def load(path: str | None = None) -> dict:
    from app.core.state_file import load_json
    return {"n": 1, "from": None, "cash": START, "rows": [], "past": [], "day": None, "why": None, "month": None, "base": START, "months": [], **load_json(path or _path())}


def save(d: dict, path: str | None = None) -> None:
    FA.save(d, path or _path())


def total(d: dict) -> float:
    """الرصيدُ والمفتوحُ بكلفته."""
    return round(d["cash"] + sum(FA._cost(r) for r in FA._of(d, "held")), 2)


def _roll(d: dict, today: str) -> None:
    """شهرٌ جديد: يُسجَّل ما قبله بنتيجته، والهدفُ من رصيد أوّله."""
    if d["month"] == today[:7]:
        return
    v = total(d)
    if d["month"]:
        d["months"] = [*d["months"], {"m": d["month"], "pct": round(100 * (v / d["base"] - 1), 2), "hit": v >= d["base"] * (1 + GOAL) - .01}][-24:]
    d.update(month=today[:7], base=v)


def need(worth: float, base: float) -> float:
    """كم يُطلب من الليلة: ما بقي من هدف الشهر — وتحت رصيد أوّله ‎+8٪ ممّا بقي، فلا تكبيرَ لتعويض خسارة."""
    return base * (1 + GOAL) - worth if worth >= base else GOAL * worth


def pick(gap: float, worth: float, cash: float, px: float, vol: float) -> dict | None:
    """أبعدُ حدٍّ يكفي ربحُه بنصف الرصيد، وإلا فأكبرُ ربحٍ يتّسع له. وأصغرُ أمرٍ مسموحٌ به متى كفاه النقدُ ولم يتّسع له النصف."""
    from app.services.saqr_replay import ask
    if not 4 < vol < 100 or px <= 0 or gap <= 0:
        return None
    s, x, got, small = RG.VOL_K * vol / 100 / math.sqrt(252), px / 10, [], None
    for z in DOWN:
        k = math.floor(x * math.exp(-z * s) + 1e-9)
        for w in SS.WIDTHS:
            est, cap = ask(x, k, vol, "C", w), SS.market(px, vol, k, w)
            win, one = 100 * (w - est) - SS.FEE, 100 * est + SS.FEE
            if win <= 0:
                continue
            most = min(int(SHARE * worth / one + 1e-9), int(cash / (100 * cap + SS.FEE) + 1e-9), int(SS.MAX_COST / (100 * cap)), RG.MAX_SETS)
            if z == DOWN[-1] and w == SS.WIDE and cash >= 100 * cap + SS.FEE:
                small = {"k": k, "w": w, "qty": 1, "est": est, "cap": cap}
            if most < 1:
                continue
            q = min(most, math.ceil(gap / win - 1e-9))
            enough = q * win >= gap - 1e-9
            got.append(((enough, z if enough else q * win, -q * one), {"k": k, "w": w, "qty": q, "est": est, "cap": cap}))
    return max(got, key=lambda a: a[0])[1] if got else small


async def decide(d: dict, now: datetime, clock: tuple[datetime, datetime]) -> tuple[str | None, bool, dict | None]:
    """(سببُ الامتناع، أهو قرارُ الليلة كلِّها، أمرُ الليلة) — لحساب الوسيط ولمحفظة صقر."""
    from app.services.saqr_rebound import _next_day
    today = RG._today(now)
    x, err = await RG.read(now, clock[1])
    if x is None or x["px"] is None or x["vol"] is None:
        return err or ("لم يصل سعر S&P 500 الآن." if x["px"] is None else "لم تصل قراءة VIX1D بعد."), False, None
    _roll(d, today)
    nxt, worth = _next_day(datetime.fromisoformat(today).date(), 1), FA.worth_of(d, x["px"])
    if (gap := need(worth, d["base"])) <= .01:
        return "تحقق هدف الشهر، ويعود الشراء مع بداية الشهر القادم.", True, None
    if RG.far(today, nxt.isoformat()):
        return "لا شراء الليلة: عطلة طويلة قبل الجلسة القادمة.", True, None
    if not RG.strong(x["closes"], x["px"]):
        return "لا إشارة شراء الليلة.", True, None
    g = pick(gap, worth, d["cash"], x["px"], x["vol"])
    if g is None:
        return "لا شراء الليلة: لا عقد يناسب رصيد الخطة.", True, None
    return None, True, FA.row(d, g, x, now, nxt, clock, strong=True, worth=round(worth, 2))


def _close(d: dict, day: str, how: str) -> None:
    d["past"].append({"n": d["n"], "from": d["from"], "end": day, "value": None if how == "lost" else round(d["cash"], 2), "how": how})
    d.update({"n": d["n"] + 1, "from": None, "cash": START, "base": START, "why": None})


async def _settle(d: dict, now: datetime, save=save) -> None:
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
    v, now = total(d), RG._today(T._now())[:7]
    base = d["base"] if d["month"] in (None, now) else v           # شهرٌ بدأ ولم يُقرَّر فيه بعد
    aim = round(base * (1 + GOAL), 2)
    return {"n": d["n"], "value": v, "start": START, "goal": FA.plan()["goal"], "on": bool(d["from"]), "why": d["why"],
            "month": {"base": round(base, 2), "aim": aim, "pct": round(100 * (v / base - 1), 2), "left": round(max(0.0, aim - v), 2), "hit": v >= aim - .01},
            "months": d["months"][-6:][::-1], "past": [{k: x[k] for k in ("n", "end", "value", "how")} for x in d["past"][-4:]][::-1], "rows": FA.told(d["rows"])}

"""‏D1171 · ‏D1180 — خطّةُ الأهداف: هدفُ الأسبوع في التطبيق هو الذي يقود الشراء، لا مقياساً يُعرض وحده.

المالك 2026-12-25: «أبغى أربح حسب بنك أهداف التطبيق»، ثمّ «أريد أفكاراً أكثر جرأةً ومخاطرة لكن بنسبة نجاحٍ عالية، ولنجعل النموّ الأسبوعيّ 10٪».

- الهدفُ ‎+10٪ من رصيد أوّل الأسبوع (‏250 ⇐ 275$). وكلَّ ليلة إشارةٍ يُشترى من عقدَي S&P 500 أبعدُهما حدّاً — وهو الأنجح — ممّا يكفي ربحُه لِما بقي من الهدف،
  بـ85٪ من الرصيد على الأكثر. وما لم يكفِ شيءٌ منها فأكبرُها ربحاً. ومتى بُلغ الهدفُ وقف الشراءُ حتى الأسبوع القادم.
- وبعد خسارةٍ لا يُكبَّر الأمرُ ليعوّضها: يُطلب من الليلة ‎+10٪ ممّا بقي لا ما نقص (قرارُ المالك 2026-12-24).
- قيس في ‏scripts/research/saqr_paths/aim10.py (‏H221) على خمسة عهودٍ منذ 1990، واثنان منها بأسعار SPY الحقيقيّة: بلغ الهدفَ في 70 و84٪ من أسابيع الشراء (والمعتمدةُ في 57 و62٪)، ونموُّه نحو ضعف ما كان
  بهدف الشهر ‎+8٪ وبنصف الرصيد (‏H200). ومخاطرتُه أعلى: نزل الرصيدُ دون نصفه في نحو ربع البدايات بعد أن كان في 4٪. والمعتمدةُ (‏broker_big) أعلى منه نموّاً، فبقيت معتمدة.
- الدفترُ وحدَه من 250$ (‏broker_goal.json)، وخطواتُ الأمر من إرسالٍ وتنفيذٍ وحسمٍ خطواتُ الخطّة السريعة نفسُها (‏broker_fast)، وعدُّ الأسابيع عدُّ المعتمدة. للحساب التجريبيّ ومحفظة صقر، ولا يمسّ الحسابَ الأساسيّ.
"""
from __future__ import annotations

import math
import os
import sys
from datetime import datetime

from app.services import broker_big as BG
from app.services import broker_fast as FA
from app.services import broker_ibkr as BK
from app.services import plan_gate as PG
from app.services import saqr_range as RG
from app.services import saqr_spread as SS

KEY = "goal"
START = 250.0
GOAL = 0.10                                     # من رصيد أوّل الأسبوع — درجةُ هدف الأسبوع على الشاشة (‏saqr_trader.WEEK_STEP)
SHARE = BG.SHARE                                # أكثرُ ما يدخل الليلةَ من الرصيد — وتقلّ بنموّه كالمعتمدة (‏BG.share · ‏D1186)
DOWN = 1.25, 1.0, 0.75, 0.5                     # أبعادُ الحدّ عن السعر بالحركة المتوقَّعة — الأبعدُ أوّلاً
HIT = 70, 84                                    # كم أسبوعَ شراءٍ من مئةٍ بلغ الهدف: 2016–2022 ومنذ نوفمبر 2022
total = BG.total


def _path() -> str:
    return os.path.join(os.path.dirname(FA._path()), "broker_goal.json")


def load(path: str | None = None) -> dict:
    from app.core.state_file import load_json
    return {"n": 1, "from": None, "cash": START, "rows": [], "past": [], "day": None, "why": None, "week": None, "base": START, "weeks": [], **load_json(path or _path())}


def save(d: dict, path: str | None = None) -> None:
    FA.save(d, path or _path())


def need(worth: float, base: float) -> float:
    """كم يُطلب من الليلة: ما بقي من هدف الأسبوع — وتحت رصيد أوّله ‎+10٪ ممّا بقي، فلا تكبيرَ لتعويض خسارة."""
    return base * (1 + GOAL) - worth if worth >= base else GOAL * worth


def pick(gap: float, worth: float, cash: float, px: float, vol: float) -> dict | None:
    """أبعدُ حدٍّ يكفي ربحُه بالحصّة، وإلا فأكبرُ ربحٍ تتّسع له. وأصغرُ أمرٍ مسموحٌ به متى كفاه النقدُ ولم تتّسع له الحصّة."""
    from app.services.saqr_replay import ask
    if not 4 < vol < 100 or px <= 0 or gap <= 0:
        return None
    s, x, got, small = RG.VOL_K * vol / 100 / math.sqrt(252), px / 10, [], None
    for z in DOWN:
        k = math.floor(x * math.exp(-z * s) + 1e-9)
        for w in SS.WIDTHS:
            est, cap = ask(x, k, vol, "C", w), SS.market(px, vol, k, w)
            one = 100 * (est + BG.OVER * w) + SS.FEE
            if (win := 100 * w - one) <= 0:
                continue
            most = min(int(BG.share(worth) * worth / one + 1e-9), int(cash / (100 * cap + SS.FEE) + 1e-9), int(SS.MAX_COST / (100 * cap)), RG.MAX_SETS)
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
    if not PG.allowed(KEY):
        return PG.WHY, True, None
    today = RG._today(now)
    x, err = await RG.read(now, clock[1])
    if x is None or x["px"] is None or x["vol"] is None:
        return err or ("لم يصل سعر S&P 500 الآن." if x["px"] is None else "لم تصل قراءة VIX1D بعد."), False, None
    BG._roll(d, today)
    nxt, worth = _next_day(datetime.fromisoformat(today).date(), 1), FA.worth_of(d, x["px"])
    if (gap := need(worth, d["base"])) <= .01:
        return "تحقق هدف الأسبوع، ويعود الشراء مع الأسبوع القادم.", True, None
    if RG.far(today, nxt.isoformat()):
        return "لا شراء الليلة: عطلة طويلة قبل الجلسة القادمة.", True, None
    if not RG.strong(x["closes"], x["px"]):
        return "لا إشارة شراء الليلة.", True, None
    g = pick(gap, worth, d["cash"], x["px"], x["vol"])
    if g is None:
        return "لا شراء الليلة: الرصيد في صفقة تُحسم بعد الإغلاق." if FA._of(d, "held") else "لا شراء الليلة: لا عقد يناسب رصيد الخطة.", True, None
    return None, True, FA.row(d, g, x, now, nxt, clock, strong=True, worth=round(worth, 2))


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
    base = d["base"] if d["week"] in (None, w) else v              # أسبوعٌ بدأ ولم يُقرَّر فيه بعد
    aim, bought = round(base * (1 + GOAL), 2), {BG._monday(r["date"]) for r in d["rows"] if r["state"] in ("done", "held")}
    return {"n": d["n"], "value": v, "start": START, "goal": FA.plan()["goal"], "share": BG.share(v), "odds": list(HIT), "on": bool(d["from"]), "why": d["why"],
            "week": {"base": round(base, 2), "aim": aim, "pct": BG._grown(d, v) if d["week"] == w else 0.0, "left": round(max(0.0, aim - v), 2), "hit": v >= aim - .01},
            "weeks": [{**x, "hit": x["pct"] >= 100 * GOAL - .01, "bought": x["w"] in bought} for x in d["weeks"] if x["w"] != w][-6:][::-1],
            "past": [{k: x[k] for k in ("n", "end", "value", "how")} for x in d["past"][-4:]][::-1], "rows": FA.told(d["rows"])}

"""‏D1169 — الخططُ جنباً إلى جنب: كلٌّ من 250$ نحو 1,000$. و‏D1170: لحساب الوسيط ولمحفظة صقر (‏saqr_plans) بالحساب نفسِه من دفتر كلٍّ منهما.

المالك 2026-12-24: «احببت فكرة الحساب التجريبي وهو فاتح اكثر من خطة لرفع 250 الى 1000 ليرى ماهو مناسب له»، ثمّ «أضف لوحة المقارنة».

قراءةٌ فقط من دفاتر الخطط — لا تكتب فيها ولا تغيّر ما تشتريه:
- الخطّةُ السريعة وخطّةُ الأهداف والقاعدةُ الأكبر وأخضرُ ‏CVD لها رصيدٌ في دفاترها: يُؤخذ كما هو، ومعه ما ربحته أو خسرته دوراتُه السابقة، فلا تُخفي دورةٌ جديدةٌ خسارةَ التي قبلها.
- وبوتُ التدفق وصيدُ الرادار وأحمرُ ‏CVD يشترون عقداً واحداً بلا رصيدٍ يحدّهم، ومجموعُ أرباحهم ليس ما يصنعه 250$: ثلاثةُ عقودٍ في اليوم قد تفوقه. فيُعاد
  دفترُهم بأوقاته وأسعاره المنفَّذة من 250$، وما لا يكفيه الرصيدُ ساعتَها لا يدخل ويُعدّ (‏short).
- ومتى نفد رصيدُه بدأ دورةً جديدةً من 250$ كغيره (‏D1170)، وخسارةُ ما قبلها باقيةٌ في ربحه.
- المفتوحُ بكلفته لا بربحٍ لم يتحقّق، وما لم تصل نتيجتُه يُعدّ وحدَه (‏unknown) ولا يُقدَّر.
- الأربحُ أوّلاً، ثمّ ما لم تُحسم له صفقةٌ وأوّلُه المعتمدة، وما أُوقف شراؤه آخراً (‏D1175).
"""
from __future__ import annotations

from app.services import broker_big as BG
from app.services import broker_buy as BU
from app.services import broker_cvd as CV
from app.services import broker_fast as FA
from app.services import broker_firm as FM
from app.services import broker_firm50 as F5
from app.services import broker_flow as FL
from app.services import broker_goal as GO
from app.services import broker_hunt as HU
from app.services import broker_ibkr as BK
from app.services import plan_gate as PG


def purse(rows: list[dict], start: float) -> dict:
    """دفترُ عقودٍ مفردةٍ لو كان مالُه 250$: بترتيب ما نُفّذ، والبيعُ قبل الشراء إن اتّفقا وقتاً."""
    ev, lost = [], 0
    for i, r in enumerate(rows):
        b = r["bk"]
        if not b.get("fill_px"):
            continue
        if b["state"] == "error":
            lost += 1
            continue
        ev.append((b.get("filled") or r.get("opened") or r["date"], 1, i))
        if b["state"] == "closed":
            ev.append((b["closed"], 0, i))
    cash, held, done, short, n = start, {}, [], 0, 1
    for _, buy, i in sorted(ev):
        b = rows[i]["bk"]
        if not buy:
            if i in held:
                cash += held.pop(i) + b["pl"]
                done.append(b["pl"])
                if not held and cash < FA.LOW:                    # نفد — فدورةٌ جديدة
                    cash, n = start, n + 1
            continue
        cost = 100 * float(b["fill_px"]) * int(b.get("fill_qty") or 1) + float(b.get("fee_in") or 0)
        if cost > cash:
            short += 1
        else:
            cash, held[i] = cash - cost, cost
    value = round(cash + sum(held.values()), 2)
    return {"value": value, "pl": round(sum(done), 2), "n": len(done), "wins": sum(x > 0 for x in done), "open": len(held), "cycle": n, "hit": 0, "short": short, "unknown": lost}


def _cycles(v: dict, d: dict, rows: list[dict], start: float) -> dict:
    """دفترٌ له رصيدٌ ودورات: رصيدُ دورته الآن، وربحُه منذ أوّل دورة."""
    done, past = [r["pl"] for r in rows if r["state"] == "done"], [p["value"] for p in d["past"]]
    return {"value": v["value"], "pl": round(v["value"] - start + sum(x - start for x in past if x is not None), 2), "n": len(done), "wins": sum(x > 0 for x in done),
            "open": sum(r["state"] == "held" for r in rows), "cycle": d["n"], "hit": sum(p["how"] == "goal" for p in d["past"]), "short": 0, "unknown": sum(x is None for x in past)}


def view() -> dict | None:
    if not BK.configured() or BK.live():
        return None
    return board(FA.load(), CV.load(), FL.load(), HU.load(), goal(GO.load()), big(BG.load()), buy(BU.load()), firm(FM.load()), firm(F5.load(), F5.KEY))


def goal(d: dict) -> dict:
    """‏D1171: خطّةُ الأهداف — رصيدٌ ودوراتٌ كالخطّة السريعة."""
    return {"key": GO.KEY, **_cycles(GO.board(d), d, d["rows"], GO.START)}


def big(d: dict) -> dict:
    """‏D1174: القاعدةُ الأكبر — وهي الخطّةُ المعتمدةُ في الموضعين (‏D1176)."""
    return {"key": BG.KEY, **_cycles(BG.board(d), d, BG.log(d), BG.START)}


def buy(d: dict) -> dict:
    """‏D1205: خطّةُ عقد الغد — شراءٌ بلا بيع عقد."""
    return {"key": BU.KEY, **_cycles(BU.board(d), d, d["rows"], BU.START)}


def firm(d: dict, key: str = FM.KEY) -> dict:
    """‏D1218: عقدُ الشركات — صفقةٌ واحدةٌ في كلّ وقتٍ من رصيد دفترها. و‏D1220: وخطّتُه الثانيةُ بهدف ‎+50٪، لحساب الوسيط وحدَه."""
    return {"key": key, **purse(d["rows"], FM.START)}


def board(fd: dict, cd: dict, fl: dict, hu: dict, *more: dict) -> dict:
    p = FA.plan()
    rows = [*more, {"key": "fast", **_cycles(FA.board(fd), fd, fd["rows"], p["start"])}, {"key": "green", **_cycles(CV.board(cd), cd, cd["pairs"], CV.START)},
            *({"key": k, **purse(d["rows"], p["start"]), "off": k == "hunt" and bool(HU.OFF)} for k, d in (("red", cd), ("flow", fl), ("hunt", hu)))]
    here = lambda r: r["key"] == "own" or bool(r["open"]) or PG.allowed(r["key"])      # noqa: E731 — ‏D1185: ما أُوقف لا يُعرض إلا ومركزُه مفتوح
    order = lambda r: (bool(r.get("off")), not r["n"], -r["pl"], r["key"] != BG.KEY)   # noqa: E731
    return {"start": p["start"], "goal": p["goal"], "rows": sorted(filter(here, rows), key=order),
            "past": sorted((r for r in rows if not here(r) and r["n"]), key=lambda r: -r["pl"])}      # ‏D1232 (المالك: «تقدمنا السابق يكون بالأرشيف للاستفادة منه»)

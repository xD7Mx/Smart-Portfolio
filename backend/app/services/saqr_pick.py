"""‏D1215 — العقدُ المرشّح: عقدٌ واحدٌ لكلّ جلسةٍ يُكتب قبلها ويُحكم عليه بإغلاقها.

المالك 2026-12-29: «كل ما لدينا بيانات سابقة لنتائج تحققت وانتهت للاختبار فقط»، ثمّ «بالمختصر نمط يتكون من ١ اختيار العقد ٢ الدخول ٣ الخروج».

- كلَّ جلسةٍ في دقائق القرار نفسِها يُكتب سطرُ الجلسة القادمة: عقدُ الغد على ‏S&P 500 كما تختاره خطّتُه (‏broker_buy) — حدُّه، وسعرُ المؤشّر ساعتَها، ووقتُ الكتابة. ثمّ لا يُعدَّل.
- يُكتب كلَّ ليلةٍ أفيها إشارةُ شراءٍ أم لا. فالشراءُ قرارُ الخطّة وحدَها، والترشيحُ يُقاس في الحالين: هكذا يُعرف نجاحُه على الأيّام القادمة لا الماضية.
- وبعد إغلاق جلسته يُكتب إغلاقُها الرسميُّ وأصاب أم لا. وما فات وقتُه لا يُكتب بعده: لا ترشيحَ بأثرٍ رجعيّ. وليلةُ العطلة الطويلة بلا ترشيحٍ كما هي بلا شراء.
- لا يشتري ولا يمسّ دفتراً: يقرأ من دفتر الخطّة في محفظة صقر ما اشترته فيُعرض معه الدخولُ والخروج.
"""
from __future__ import annotations

import os
from datetime import date, datetime, timedelta

from app.services import broker_buy as BU
from app.services import broker_fast as FA
from app.services import plan_gate as PG
from app.services import saqr_range as RG

NEED, KEEP = 10, 250                            # كم ترشيحاً محسوماً يكفي للجاهزية، وكم سطراً يبقى
LAST_M = 2                                      # خطّةٌ لم تقرّر بعد يُنتظر قرارُها حتى يبقى على الإغلاق هذا


def _path() -> str:
    d = os.path.join(os.environ.get("SP_STATE_DIR", "/app/storage"), "saqr")
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, "picks.json")


def load() -> dict:
    from app.core.state_file import load_json
    return {"rows": [], **load_json(_path())}


def save(d: dict) -> None:
    from app.core.state_file import save_json
    save_json(_path(), {**d, "rows": d["rows"][-KEEP:]})


def choose(closes: list[float], px: float, vol: float, st: float | None) -> dict | None:
    """عقدُ الليلة كما تختاره الخطّة، ونوعُ ليلته (ولا نوعَ لما لا يُشترى)."""
    g = BU.pick(BU.START, BU.START, px, vol, 0.0)
    return {"k": g["k"], "est": g["est"], "kind": BU.kind(closes, px, st)} if g else None


def _next(today: str) -> date | None:
    """الجلسةُ القادمة — ولا شيءَ متى كانت بعد عطلةٍ طويلة."""
    from app.services.saqr_rebound import _next_day
    nxt = _next_day(date.fromisoformat(today), 1)
    return None if RG.far(today, nxt.isoformat()) else nxt


def soon(x: dict, now: datetime, st: float | None) -> dict | None:
    """والسوقُ مفتوح: العقدُ الذي كان ليُرشَّح لو كان القرارُ الآن — للعرض وحده، يتبع السعرَ حتى وقته."""
    if x["vol"] is None or not isinstance(x["seen"], (int, float)) or _next(RG._today(now)) is None:
        return None
    return choose(x["closes"], float(x["seen"]), x["vol"], st)


def _bought(day: str) -> dict | None:
    from app.services import saqr_plans as SP
    return next((r for r in SP.load("buy")["rows"][::-1] if r["date"] == day), None)


async def _write(d: dict, now: datetime, clock: tuple[datetime, datetime]) -> None:
    from app.services import saqr_plans as SP
    today = RG._today(now)
    if any(r["date"] == today for r in d["rows"]) or not (nxt := _next(today)):
        return
    if r := _bought(today):                                     # اشترته الخطّة: فالترشيحُ عقدُها نفسُه
        g = {"k": r["k"], "est": r["est"], "kind": r.get("kind") or "strong"}
        px = r["spx"]
    else:
        if SP.load("buy")["day"] != today and now < clock[1] - timedelta(minutes=LAST_M):
            return
        x, _ = await RG.read(now, clock[1])
        if x is None or x["px"] is None or x["vol"] is None:
            return                                                # تُعاد في الدقيقة التالية، وما فات وقتُه لا يُكتب
        seen, st = await BU.mood(x["closes"], x["px"], now)
        if not (seen or now >= clock[1] - timedelta(minutes=LAST_M)) or not (g := choose(x["closes"], x["px"], x["vol"], st)):
            return
        px = round(x["px"], 2)
    d["rows"].append({"date": today, "exp": nxt.isoformat(), **g, "px": px, "at": now.isoformat(), "end": FA.ends(nxt), "close": None, "ok": None})
    save(d)


async def _judge(d: dict, now: datetime) -> None:
    """يُحكم على ما انتهت جلستُه بإغلاقها الرسميّ — وما قارب حدَّه يُنتظر رقمُه النهائيّ."""
    for r in [r for r in d["rows"] if r["ok"] is None]:
        end = datetime.fromisoformat(r["end"])
        if now < end + timedelta(minutes=RG.SETTLE_M):
            continue
        x = await RG.close_of(r["exp"], end, now)
        if x is None or (RG._today(now) == r["exp"] and now < end + timedelta(minutes=RG.NEAR_M) and abs(x - r["k"] * 10) < 1):
            continue
        r.update(close=round(x, 2), ok=bool(RG.paid([{"right": "C", "k": r["k"]}], x)))
        save(d)


async def tick(now: datetime | None = None) -> None:
    from app.services import saqr_trader as T
    now = now or T._now()
    clock, d = T.us_clock(now), load()
    await _judge(d, now)
    if clock and RG._time(now, clock) and PG.allowed("buy"):       # ‏D1232: «بطاقة الترشيح تكون للصفقات وليس للخطط»
        await _write(d, now, clock)


def told(r: dict, buy: dict | None) -> dict:
    return {**{k: r[k] for k in ("date", "exp", "px", "at", "kind", "close", "ok")}, "k": r["k"] * 10, "buy": FA.told([buy])[0] if buy else None}


def view() -> dict:
    """للشاشة: كم حُسم من الترشيحات وكم أصاب، وآخرُها ومعه ما اشترته الخطّةُ به، ونجاحُ كلّ نوعٍ في اختباره."""
    from app.services import saqr_plans as SP
    rows, buys = load()["rows"], {r["date"]: r for r in SP.load("buy")["rows"]}
    done = [r for r in rows if r["ok"] is not None]
    return {"n": len(done), "ok": sum(r["ok"] for r in done), "need": NEED, "test": {"strong": list(PG.RECORD["buy"][:2]), "dip": list(PG.RECORD["buy3"][:2])},
            "rows": [told(r, buys.get(r["date"])) for r in rows[:-13:-1]]}

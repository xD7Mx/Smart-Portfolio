"""‏D1154 — الخطّةُ السريعة على الحساب التجريبيّ: من 250$ إلى 1,000$ في 21 جلسة، بدفترها وحدها.

المالك 2026-12-24: «شغّل الخطة السريعة على الحساب التجريبي» — ومحفظةُ صقر تبقى على وضعها الهادئ، والحسابُ الأساسيُّ لا يُمسّ.

- كلَّ ليلةٍ في دقائق شراء صقر نفسِها يُقرأ من جدولٍ (‏data/fast_plan.json) ما يُشترى: الجلساتُ الباقية × قوّةُ الليلة × مالُ الخطّة ⇐ كم يضاعف العقدان، وعرضُهما، وعددُهما.
  تعلّمه ‏scripts/research/saqr_paths/fast_plan.py من 1990–2012 وامتُحن على 2013–2026 (‏H159): بلغ الهدفَ في 17–29٪ من البدايات، وضاع معظمُ المبلغ في نحو 70٪. والسعرُ محسوبٌ
  لا منفَّذ — ولأجل ذلك تُجرَّب هنا: أيُنفَّذ بما حُسب له.
- الأمرُ عقدا XSP معاً (‏saqr_spread) وبحسمهما الرسميّ. وما يدخل الليلةَ يعود بعد إغلاق الغد، فلا يُشترى به في دقائق الغد — كما قيس.
- الدورةُ تبدأ بأوّل شراء، وتنتهي ببلوغ الهدف، أو بانتهاء جلساتها، أو بنفاد مالها؛ فتُسجَّل نتيجتُها وتبدأ التاليةُ من 250$ في الجلسة القادمة: دورةٌ واحدةٌ لا تقول شيئاً عن نسبةٍ كهذه.
- ينتظر قرارَ صقر ثمّ الامتحان، ويقف بإيقاف المالك الأوامرَ أو فكّه الربط. وعقودُ الدفاتر في الحساب نفسِه تتقاصّ عند IBKR — فيُنقص كلُّ دفترٍ ما لغيره قبل أن يقرأ مراكزَه (‏SS.without).
"""
from __future__ import annotations

import json
import math
import os
import sys
from datetime import datetime, timedelta
from functools import lru_cache

from app.services import broker_ibkr as BK
from app.services import broker_mirror as BM
from app.services import plan_gate as PG
from app.services import saqr_range as RG
from app.services import saqr_spread as SS

NEAR = 0.06                                     # أبعدُ ما بين كلفة العقدين من الدولار ومقلوب المضاعفة المطلوبة
REACH = 704 / 733, 740 / 733                    # الحدودُ التي قيست، من سعر المؤشّر
OVER = 0.02                                     # فوق السعر المحسوب لكلّ نقطة — والتنفيذُ بسعر السوق فأدنى
LOW = 30.0                                      # دون هذا لا شراءَ في الجدول كلِّه
DONE = 0.985                                    # كما في القياس: ما بلغ هذا من الهدف فقد بلغه
FEE_S = 180                                     # أقصى انتظارٍ لخبر العمولة بعد الإغلاق
KEY = "fast"                                    # علامتُه في الأوامر — ‏D1171: ودفترُ الأهداف يمشي بهذه الخطوات نفسِها بدفتره وقراره (‏me)
_ME = sys.modules[__name__]
WAIT_M = 2                                      # وينتظر الامتحانَ حتى يبقى على الإغلاق هذا


@lru_cache(maxsize=1)
def plan() -> dict:
    with open(os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "fast_plan.json"), encoding="utf-8") as fh:
        return json.load(fh)


def _path() -> str:
    d = os.path.join(os.environ.get("SP_STATE_DIR", "/app/storage"), "saqr")
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, "broker_fast.json")


def load(path: str | None = None) -> dict:
    from app.core.state_file import load_json
    return {"n": 1, "from": None, "cash": plan()["start"], "rows": [], "past": [], "day": None, "why": None, **load_json(path or _path())}


def save(d: dict, path: str | None = None) -> None:
    from app.core.state_file import save_json
    d["rows"] = d["rows"][-120:]
    save_json(path or _path(), d)


def _of(d: dict, *states: str) -> list[dict]:
    return [r for r in d["rows"] if r["n"] == d["n"] and r["state"] in states]


def _cost(r: dict) -> float:
    return 100 * r["px"] * r["qty"] + r["fee"]


def left(d: dict, today: str) -> int:
    """الجلساتُ الباقيةُ من الدورة ومعها جلسةُ اليوم — من التقويم لا من عدّادٍ، فجلسةٌ فاتت تُحسب."""
    from app.services.saqr_rebound import _next_day
    n, day, end = plan()["days"], datetime.fromisoformat(d["from"] or today).date(), datetime.fromisoformat(today).date()
    while day < end and n > 0:
        day, n = _next_day(day, 1), n - 1
    return n


def view() -> dict | None:
    """لشاشة الوسيط: مالُ الدورة وأين هي من هدفها وجلساتها، وآخرُ عقودها، ونتائجُ ما قبلها."""
    return board(load()) if BK.configured() and not BK.live() else None


def board(d: dict) -> dict:
    from app.services import saqr_trader as T
    p = plan()
    return {"n": d["n"], "value": round(d["cash"] + sum(_cost(r) for r in _of(d, "held")), 2), "start": p["start"], "goal": p["goal"], "days": p["days"], "left": left(d, RG._today(T._now())), "on": bool(d["from"]),
            "why": d["why"], "past": [{k: x[k] for k in ("n", "end", "value", "how")} for x in d["past"][-4:]][::-1], "won": sum(x["how"] == "goal" for x in d["past"]), "done": len(d["past"]),
            "rows": told(d["rows"])}


def told(rows: list[dict]) -> list[dict]:
    """آخرُ خمسة أوامرَ كما تعرضها الشاشة."""
    return [{"date": r["date"], "exp": r["exp"], "k": r["k"] * 10, "w": r["w"], "qty": r["qty"], "state": r["state"], "px": r.get("px"), "paid": r.get("paid"), "pl": r.get("pl"), **{k: r[k] for k in ("by", "kind") if r.get(k)}} for r in rows[:-6:-1]]


def halted(me=_ME) -> list[str]:
    """أوقف المالكُ الأوامر أو فكّ الربط ⇐ علاماتُ ما لم يُنفَّذ لتُلغى معه."""
    d = me.load()
    if rows := _of(d, "retry", "sent"):
        for r in rows:
            r["halted"] = True
        me.save(d)
    return [r["ref"] for r in rows]


def strike(px: float, vol: float, times: float, w: int) -> tuple[int, float] | None:
    """(الحدُّ، الكلفةُ المحسوبة) لعقدين يضاعفان ثمنَهما هذا القدر إن أُغلق المؤشّرُ عنده — من الحدود المقيسة وحدها."""
    from app.services.saqr_replay import ask
    x = px / 10
    got = [(abs(c / w - 1 / times), k, c) for k in range(math.ceil(x * REACH[0]), math.floor(x * REACH[1]) + 1) for c in [ask(x, k, vol, "C", w)]]
    far, k, c = min(got, default=(9.0, 0, 0.0))
    return (k, c) if far < NEAR else None


def pick(h: int, strong: bool, worth: float, cash: float, px: float, vol: float) -> dict | None:
    """أوّلُ ما في الجدول يكفيه النقد: ‏worth مالُ الخطّة بما سيُدفع الليلة، و‏cash ما في اليد الآن."""
    p = plan()
    for a in p["strong" if strong else "plain"][h - 1][max(0, min(int(worth / p["step"]), int(p["goal"] / p["step"])))]:
        m, w, q = p["acts"][a]
        if (s := strike(px, vol, p["times"][m], w)) is None or q * (100 * s[1] + SS.FEE) > cash:
            continue
        room = math.floor((cash / q - SS.FEE) + 1e-9) / 100
        return {"k": s[0], "w": w, "qty": q, "est": s[1], "cap": round(min(s[1] + OVER * w, room, w - .01), 2)}
    return None


async def tick(now: datetime | None = None, me=_ME) -> None:
    """في دقائق الإغلاق وما بعدها: يُتابَع أمرُ الليلة، ثمّ يُحسم ما انتهت جلستُه، ثمّ يُشترى للجلسة القادمة."""
    from app.services import saqr_trader as T
    if not BK.configured() or BK.live():                          # للتجريبيّ وحده
        return
    now = now or T._now()
    d, clock = me.load(), T.us_clock(now)
    for r in _of(d, "retry", "sent"):
        await _night(d, r, now, me)
    await me._settle(d, now)
    if clock and d["day"] != RG._today(now) and RG._time(now, clock):
        await _buy(d, now, clock, me)


def climbs(r: dict) -> bool:
    """‏D1178: في الليالي العاديّة هذه الخطّةُ وحدها تشتري فسعرُها متدرّج — وليلةَ الإشارة الدورُ للخطّة المعتمدة (‏broker_big) فلا يقف أمرٌ في طريق آخر."""
    return not r.get("strong")


async def _send(d: dict, r: dict, me=_ME) -> None:
    ok = await SS.clear(r["exp"], r["k"], r["w"], r["ref"])        # ‏D1166: أمرُ امتحانٍ مجاورٌ ما زال في السوق — فيُعاد في الدقيقة التالية ولا يُرفض
    if any(x["ref"] == r["ref"] and x.get("halted") for x in me.load()["rows"]):      # أوقفه المالكُ وهو ينتظر
        r["halted"] = True
    if not ok or r.get("halted"):
        r.update(state="retry", err=None if ok else SS.BUSY)
        me.save(d)
        return
    from app.services import saqr_trader as T
    r["climb"] = SS.climb(r, (datetime.fromisoformat(r["close"]) - T._now()).total_seconds()) if r.get("close") and getattr(me, "climbs", lambda _: False)(r) else None
    res, err = await BK.place(SS.order(r, r))                     # بعلامته نفسِها في كلّ إعادة — فلا أمرَ ثانياً إن وصل الأوّلُ وضاع ردُّه
    r.update({"state": "sent", "err": None} if res is not None else {"state": "retry", "err": err or "بلا سبب"})
    me.save(d)


async def _night(d: dict, r: dict, now: datetime, me=_ME) -> None:
    """أمرُ الليلة حتى يُنفَّذ أو يُغلق السوق — ثمّ يُلغى ما بقي منه ويُسجَّل ما نُفّذ وحده."""
    late, today = (now - datetime.fromisoformat(r["close"])).total_seconds(), RG._today(now) == r["date"]
    if r["state"] == "retry" and late < RG.TO_M * 60 and not r.get("halted"):
        await _send(d, r, me)
    over = now >= datetime.fromisoformat(r["end"])                # انتهى العقدان والبوّابةُ منقطعة — فلا مركزَ يدلّ على ما نُفّذ
    snap, _ = await BK.snapshot()
    if not today and BK.partial(snap):                            # ‏D1181: تُنتظر القائمةُ حتى تكتمل
        snap = None
    if snap is None and not over:
        return
    if today and snap is not None:
        got = SS.filled(snap, r["ref"], r["k"], r["w"])
        whole = got is not None and got[0] >= r["qty"]
        if late < RG.CUT_S and not r.get("halted") and not (whole and got[2]):
            if r["state"] == "sent" and r["w"] and not whole and (late >= -SS.FULL_S or not r.get("climb")):
                await _chase(d, r, now, me)
            return
        if not whole and not r.get("cut"):
            r["cut"] = True
            me.save(d)
            await BK.cancel(r["ref"])                             # ويُقرأ ما نُفّذ قبل الإلغاء في الدقيقة التالية
            return
        if got and not got[2] and late < FEE_S:                   # العمولةُ تصل بعد التنفيذ بلحظات
            return
    else:                                                         # انقطعت البوّابةُ ليلتَها فلا تنفيذاتِ تُقرأ — والعقدان في الحساب بكلفتهما
        got = None if over else SS.owned(SS.without(snap, r["exp"], SS.others(me.KEY, r["exp"])), r["exp"], r)
    if got:
        from app.services.broker_drill_idx import _when
        r.update(state="held", qty=got[0], px=got[1], fee=round(r["one_fee"] * got[0], 2) if r.get("one_fee") else got[2] or (round(SS.FEE * got[0], 2) if today else 0.0), filled_at=_when(snap, r["ref"]) if today else None, **({"paper_fee": got[2]} if r.get("one_fee") and got[2] else {}))
        d["cash"] = round(d["cash"] - _cost(r), 2)
        d["why"] = None
    elif over and r["state"] == "sent":                           # لا يُعرف ما نُفّذ — فلا تُختلق له نتيجة، وتُطوى الدورةُ بلا رقم
        r["state"] = "lost"
        me._close(d, r["exp"], "lost")
    else:
        d["why"] = ("أُوقفت الأوامر قبل التنفيذ." if r.get("halted") else f"لم يصل الأمر إلى الوسيط ({r.get('err')})." if r["state"] == "retry" else "لم يُنفَّذ آخر أمر بالسعر المحدد.")
        r["state"] = "missed"
    me.save(d)


async def _chase(d: dict, r: dict, now: datetime, me=_ME) -> None:
    """‏D1213: أمرُ العقدين القائمُ يُرفع حدُّه مع المؤشّر كلَّ دقيقة — وقف أمرُ خطّةٍ دون السوق فمنع أمرَ المعتمدة على العقد نفسِه حتى الإغلاق. والمتدرّجُ في دقيقته
    الأخيرة وحدها، ومعها ‏D1178: انقطعت البوّابةُ فوقف سعرُه في الطريق فيُرفع إلى حدّه."""
    cap = SS.chase(r, (await RG.read(now, datetime.fromisoformat(r["close"])))[0], d["cash"])
    if cap > r["cap"]:
        r["cap"] = cap
        me.save(d)
    elif not r.get("climb"):
        return
    await BK.place(SS.order(r, {**r, "climb": None}))


def _close(d: dict, day: str, how: str) -> None:
    """تُطوى الدورةُ بنتيجتها وتبدأ التاليةُ من أوّلها في الجلسة القادمة."""
    d["past"].append({"n": d["n"], "from": d["from"], "end": day, "value": None if how == "lost" else round(d["cash"], 2), "how": how})
    d.update({"n": d["n"] + 1, "from": None, "cash": plan()["start"], "why": None})


async def _mature(d: dict, now: datetime, save) -> None:
    """يُحسم العقدان بإغلاق جلستهما الرسميّ — وبين الحدّين أو قربَهما يُنتظر الرقمُ النهائيّ."""
    for r in _of(d, "held"):
        end = datetime.fromisoformat(r["end"])
        if now < end + timedelta(minutes=RG.SETTLE_M):
            continue
        x = await RG.close_of(r["exp"], end, now)
        if x is None or (RG._today(now) == r["exp"] and now < end + timedelta(minutes=RG.NEAR_M) and (r["k"] - r["w"]) * 10 - 1 < x < r["k"] * 10 + 1):
            continue
        paid = round(100 * SS.paid(r["k"], x, r["w"]) * r["qty"], 2)
        r.update(state="done", official=round(x, 2), paid=paid, pl=round(paid - _cost(r), 2))
        d["cash"] = round(d["cash"] + paid, 2)
        save(d)


async def _settle(d: dict, now: datetime, save=save) -> None:
    """ما انتهت جلستُه يُحسم، ثمّ يُنظر: أانتهت الدورة؟"""
    await _mature(d, now, save)
    if d["from"] and not _of(d, "held", "retry", "sent"):
        p, today = plan(), RG._today(now)
        how = "goal" if d["cash"] >= DONE * p["goal"] else "out" if d["cash"] < LOW else "time" if left(d, today) <= (1 if d["day"] == today else 0) else None
        if how:
            _close(d, today, how)
            save(d)


async def _buy(d: dict, now: datetime, clock: tuple[datetime, datetime], me=_ME) -> None:
    from app.services import broker_drill_idx as BX
    from app.services import saqr_trader as T
    today, st = RG._today(now), T.load()
    if BM.channel(st, "SELL", {"bk": True}) != "broker":          # أوقف المالكُ الأوامر أو فكّ الربط، أو المربوطُ ليس حسابَ هذا الدفتر
        return
    m, bx = st.get("rng_meta") or {}, BX.load()
    if RG.on(st) and not (m.get("date") == today and m.get("done")):   # قرارُ صقر أوّلاً
        return
    if not bx["done"] and bx["day"] != today and now < clock[1] - timedelta(minutes=WAIT_M):   # ثمّ الامتحان
        return

    def wait(text: str, done: bool = False) -> None:
        d["why"] = text
        if done:
            d["day"] = today
        me.save(d)
    if _of(d, "retry", "sent") or any(r["exp"] < today for r in _of(d, "held")):
        return wait("ينتظر حسم آخر أمر.")
    snap, err = await BK.snapshot()
    if snap is None:
        return wait(f"ينتظر الاتصال بالوسيط ({err}).")
    if snap.get("paper") is not True or not str(snap.get("account") or "").startswith("DU"):
        return
    why, done, r = await me.decide(d, now, clock)
    if r is None:
        return wait(why, done)
    r.update(state="retry", ref=BM.ref(me.KEY, today, "in"))
    d["rows"].append(r)
    d.update({"day": today, "from": d["from"] or today, "why": None})
    me.save(d)                                                       # في الدفتر أوّلاً ثمّ إلى الوسيط
    await _send(d, r, me)


def ends(day) -> str:
    """إغلاقُ تلك الجلسة من تقويمها."""
    from app.services import saqr_trader as T
    from app.services.market_session import NY
    return T.us_clock(datetime.combine(day, datetime.min.time(), NY) + timedelta(hours=12))[1].isoformat()


def row(d: dict, g: dict, x: dict, now: datetime, nxt, clock: tuple[datetime, datetime], **more) -> dict:
    """سطرُ أمر الليلة في الدفتر: عقداه وجلستُهما وما قُرئ ساعةَ القرار."""
    return {**g, "n": d["n"], "date": RG._today(now), "close": clock[1].isoformat(), "exp": nxt.isoformat(), "right": "P", **more,
            "end": ends(nxt), "spx": round(x["px"], 2), "vol": round(x["vol"], 2)}


def worth_of(d: dict, px: float) -> float:
    """مالُ الدفتر بما سيُدفع الليلة لو أُغلق المؤشّرُ عند سعره الآن."""
    return d["cash"] + sum(100 * SS.paid(r["k"], px, r["w"]) * r["qty"] for r in _of(d, "held"))


async def decide(d: dict, now: datetime, clock: tuple[datetime, datetime]) -> tuple[str | None, bool, dict | None]:
    """(سببُ الامتناع، أهو قرارُ الليلة كلِّها، أمرُ الليلة) بمال هذا الدفتر. ‏D1170: لحساب الوسيط ولمحفظة صقر — القرارُ واحدٌ ولكلٍّ دفترُه."""
    from app.services.saqr_rebound import _next_day
    if not PG.allowed(KEY):
        return PG.WHY, True, None
    today = RG._today(now)
    x, err = await RG.read(now, clock[1])
    if x is None or x["px"] is None or x["vol"] is None:
        return err or ("لم يصل سعر S&P 500 الآن." if x["px"] is None else "لم تصل قراءة VIX1D بعد."), False, None
    nxt, h = _next_day(datetime.fromisoformat(today).date(), 1), left(d, today)
    worth = worth_of(d, x["px"])
    if h < 1 or worth >= DONE * plan()["goal"]:
        return "اكتملت الدورة، وتُحسم بإغلاق الليلة.", True, None
    if RG.far(today, nxt.isoformat()):
        return "لا شراء الليلة: عطلة طويلة قبل الجلسة القادمة.", True, None
    strong = RG.strong(x["closes"], x["px"])
    g = pick(h, strong, worth, d["cash"], x["px"], x["vol"])
    if g is None:
        return "لا شراء الليلة: لا عقد يناسب رصيد الخطة.", True, None
    return None, True, row(d, g, x, now, nxt, clock, strong=strong, h=h, worth=round(worth, 2))

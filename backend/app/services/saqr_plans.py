"""‏D1170 — خططُ محفظة صقر: الخططُ التي على الحساب التجريبيّ نفسُها، وكلٌّ من 250$ في دفترٍ وحدَه.

المالك 2026-12-24: «اعط محفظة صقر نفس الحركة لوحة مقارنة وخطط متعددة لنحاكي الحساب التجريبي الفرق فقط ان الوسيط يوفر لنا بيانات حقيقية قبل
التحويل للاساسي وتصبح محفظة صقر مثل الحساب التجريبي للوسيط يجب ان لا نتشتت».

- القرارُ واحد: ‏decide في كلّ خطّة، يقرؤه حسابُ الوسيط فيرسله أمراً، وتقرؤه محفظةُ صقر فتسجّله بسعر السوق. فلا قاعدةَ هنا تُكتب مرّتين ولا خطّةَ جديدة.
- والفرقُ في السعر وحدَه: عقدا المؤشّر بكلفتهما المحسوبة ويُحسمان بالإغلاق الرسميّ. والعقدُ المفردُ يُشترى بعرض السوق المقروء ما لم يزد على حدّ أمر الوسيط،
  ويُباع بطلبه المقروء. وما لم يُقرأ سعرُه لا يُشترى به ولا يُباع، ومتى انتهى أجلُه حُسب بإغلاق أصله الرسميّ.
- لا تحتاج وسيطاً: تعمل وأوامرُه موقوفةٌ أو البوّابةُ منقطعة، وتبقى متى انتقل الربطُ إلى الحساب الأساسيّ (وخططُ الوسيط للتجريبيّ وحدَه).
- دفاترُها وحدَها: لا تمسّ نقدَ محفظة صقر ولا صفقاتِها ولا نتائجَها ولا الحسابَ الأساسيّ، ولا إشعاراتِ لها. وتقف بإيقاف المالك صقراً.
"""
from __future__ import annotations

import asyncio
import os
from datetime import datetime, timedelta

from app.services import broker_big as BG
from app.services import broker_buy as BU
from app.services import broker_cvd as CV
from app.services import broker_day as DY
from app.services import broker_fast as FA
from app.services import broker_firm as FM
from app.services import broker_flow as FL
from app.services import broker_goal as GO
from app.services import broker_hunt as HU
from app.services import broker_ibkr as BK
from app.services import broker_mirror as BM
from app.services import broker_plans as PL
from app.services import plan_gate as PG
from app.services import saqr_range as RG
from app.services import saqr_spread as SS

OWNER = {"fast": FA, "cvd": CV, "flow": FL, "hunt": HU, "goal": GO, "big": BG, "buy": BU, "firm": FM, "day": DY}
LEAD = 5                                                               # بيعُ 15:55 لعقد الصندوق — كما يُودَع عند الوسيط
_BUSY = asyncio.Lock()


def _path(k: str) -> str:
    d = os.path.join(os.environ.get("SP_STATE_DIR", "/app/storage"), "saqr")
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, f"plan_{k}.json")


def load(k: str) -> dict:
    return OWNER[k].load(_path(k))


def save(k: str, d: dict) -> None:
    OWNER[k].save(d, _path(k))


def _own() -> dict:
    """دفترُ محفظة صقر — وهو غيرُ دفتر الحساب المربوط متى رُبط الأساسيّ (‏D1133)."""
    from app.services import saqr_trader as T
    return T.load("own" if T.has_own() else "us")


def view(st: dict) -> dict | None:
    if st.get("market", "us") != "us" or BM.acct_of(st) != "paper":
        return None
    from app.services import saqr_trader as T
    f, c, fl, h, g, b, u, m, y = (load(k) for k in OWNER)
    eq, done = T.equity(st), st["closed"]
    own = {"key": "own", "value": eq, "pl": round(eq - st["capital"], 2), "n": len(done), "wins": sum(x["pl"] > 0 for x in done), "open": len(st["positions"]), "cycle": 1, "hit": 0, "short": 0, "unknown": 0}
    return {"plans": PL.board(f, c, fl, h, own, PL.goal(g), PL.big(b), PL.buy(u), PL.firm(m), PL.firm(y, DY.KEY)), "weekly": GO.board(g), "big": BG.board(b), "buy": BU.board(u), "firm": PG.seen(FM.board(m), "firm"), "day": PG.seen(DY.board(y), "day"),
            "fast": PG.seen(FA.board(f), "fast"), "cvd": PG.seen(CV.board(c), "green", "red"), "flow_put": PG.seen(HU.board(fl), "flow"), "hunt": PG.seen(HU.told(HU.board(h)), "hunt")}      # ‏D1185


# ══ العقدُ المفرد ══

async def quote(r: dict) -> tuple[float | None, float | None]:
    """(الطلب، العرض) الآن من سلسلة السوق — وما لم يصل None. ولا يُؤخذ سعرُ جلسةٍ مضت."""
    from app.services.options_chain import chain
    try:
        if not r.get("t"):
            base = await asyncio.wait_for(chain(r["symbol"]), 20)
            r["t"] = next((e["t"] for e in (base or {}).get("expirations") or [] if e["date"] == r["expiry"]), None)
        ch = await asyncio.wait_for(chain(r["symbol"], r["t"]), 20) if r["t"] else None
    except Exception:                                             # noqa: BLE001 — الدورةُ التالية
        return None, None
    x = next((x for x in (ch or {}).get("puts" if r["type"] == "put" else "calls") or [] if x.get("contract") == r["contract"]), {})
    return x.get("bid") or None, x.get("ask") or None


async def _final(sym: str, day: str, now: datetime, clock: tuple | None) -> float | None:
    """إغلاقُ الأصل الرسميّ يوم انتهاء العقد: من السعر الحيّ بعد الإغلاق، ومن التاريخ اليوميّ في يومٍ لاحق."""
    from app.services.live_quote import must_quotes
    from app.services.market_data import market_service as M
    try:
        if day == RG._today(now):
            q = (await asyncio.wait_for(must_quotes([sym]), 15) or {}).get(sym) or {}
            px, at = q.get("regularMarketPrice"), q.get("regularMarketTime")
            return float(px) if clock and isinstance(px, (int, float)) and isinstance(at, (int, float)) and at >= clock[1].timestamp() - 1 else None
        bars = await asyncio.wait_for(M.get_bars(sym, "1d"), 40)
        return next((float(b["close"]) for b in bars or [] if str(b.get("date"))[:10] == day and isinstance(b.get("close"), (int, float))), None)
    except Exception:                                             # noqa: BLE001 — تُعاد
        return None


def _out(b: dict, px: float, fee: float, now: datetime, **more) -> None:
    pl = round((px - b["fill_px"]) * 100 * b["fill_qty"] - b["fee_in"] - fee, 2)
    b.update(state="closed", exit_px=round(px, 4), fee_out=fee, pl=pl, closed=now.isoformat(), **more)


async def _one(r: dict, now: datetime, clock: tuple | None) -> None:
    """خطوةُ عقدٍ واحد: شراءٌ بعرض السوق ⇐ بيعٌ بطلبه في وقت خطّته ⇐ أو حسمٌ بإغلاق أصله إن انتهى أجلُه."""
    from app.services.saqr_trader import FEE
    b, today = r["bk"], RG._today(now)
    live = bool(clock and clock[0] <= now < clock[1])
    if r.get("steps") and not (r["expiry"] < today or (r["expiry"] == today and clock and now >= clock[1])):
        return await _steps(r, now, clock, live)
    if b["state"] == "new":
        late = (now - datetime.fromisoformat(r["opened"])).total_seconds() >= BM.UNFILLED_MIN * 60
        ask = (await quote(r))[1] if live and not late else None
        if ask and ask <= r["ask"] + 1e-9:
            b.update(state="open", fill_px=ask, fill_qty=int(r["qty"]), fee_in=round(FEE * r["qty"], 2), filled=now.isoformat())
        elif late or not live:
            b.update(state="unfilled", why="عرض السوق فوق حد السعر." if b.get("seen") else "لم يصل سعر العقد.")
        elif ask:
            b["seen"] = ask
        return
    if r["expiry"] < today or (r["expiry"] == today and clock and now >= clock[1]):
        if (x := await _final(r["symbol"], r["expiry"], now, clock)) is not None:
            _out(b, max((x - r["strike"]) * (1 if r["type"] == "call" else -1), 0.0), 0.0, now, ended=True)
        return
    last = live and HU.due(r, now, clock, LEAD if r.get("gat") else HU.LAST_MIN)
    aim = BM.tick(b["fill_px"] * r["take_x"]) if r.get("take_x") else None                     # ‏D1218: أمرُ جني الربح المودَع عند الوسيط
    if not live or not (last or aim or r.get("run_x")) or (bid := (await quote(r))[0]) is None:
        return
    if r.get("run_x") and not b.get("ran") and bid >= b["fill_px"] * r["run_x"]:
        b["ran"] = now.isoformat()
    if aim and bid >= aim:
        return _out(b, aim, round(FEE * b["fill_qty"], 2), now)
    if last or (b.get("ran") and await HU._turned(r, now)):
        _out(b, bid, round(FEE * b["fill_qty"], 2), now)


async def _steps(r: dict, now: datetime, clock: tuple | None, live: bool) -> None:
    """‏D1230: عقدُ الراصد — يُشترى متى نزل عرضُه إلى حدّ أمره في ساعتيه، ثمّ يُباع بقاعدة حساب الوسيط نفسِها (‏broker_day.leave)."""
    from app.services.saqr_trader import FEE
    b = r["bk"]
    late = b["state"] == "new" and (now - datetime.fromisoformat(r["opened"])).total_seconds() >= r["wait_min"] * 60
    q = await DY.price(r) if live and not late else None
    if b["state"] == "new":
        if q and q[1] <= r["ask"] + 1e-9:
            b.update(state="open", fill_px=r["ask"], fill_qty=int(r["qty"]), fee_in=round(FEE * r["qty"], 2), filled=now.isoformat())
        elif late or not live:
            b.update(state="unfilled", why="لم ينزل السعر إلى حد الأمر.")
    elif q and DY.leave(r, q[0], now, HU.due(r, now, clock, LEAD)):
        _out(b, q[0], round(FEE * b["fill_qty"], 2), now)


async def _follow(k: str, now: datetime, clock: tuple | None) -> None:
    d = load(k)
    for r in [r for r in d["rows"] if r["bk"]["state"] in ("new", "open")]:
        await _one(r, now, clock)
        save(k, d)


# ══ الخطوات ══

def _now_clock(now: datetime | None) -> tuple[datetime, tuple | None]:
    from app.services import saqr_trader as T
    now = now or T._now()
    return now, T.us_clock(now)


def _on() -> bool:
    return bool(_own().get("on"))


async def tick(now: datetime | None = None) -> None:
    """ما اشتُري بعقدٍ مفردٍ يُتابَع حتى يخرج — وما اشتُري لا يُترك ولو أُوقف صقر."""
    now, clock = _now_clock(now)
    async with _BUSY:
        for k in ("flow", "cvd", "hunt", "firm"):
            await _follow(k, now, clock)


async def seek(now: datetime | None = None) -> None:
    """بعد كلّ مسحٍ للرادار: تنبيهاتُ الصيد نفسُها."""
    now, clock = _now_clock(now)
    if HU.OFF or not clock or not clock[0] <= now < clock[1] or not _on():
        return
    async with _BUSY:
        d, day = load("hunt"), RG._today(now)
        if ok := await HU.wanted(d, day):
            HU.enter(d, ok, day, now)
            save("hunt", d)
        await _follow("hunt", now, clock)


def _same(sym: str, day: str, k: float) -> float:
    """الدرجةُ كما في القاعدة: ليس هنا حسابٌ يمنع عقدين متطابقين (‏D1167 للوسيط وحدَه)."""
    return k


async def flow(now: datetime | None = None) -> None:
    """بعد إغلاق كلّ شمعة: بوتُ التدفق المؤكَّد."""
    now, clock = _now_clock(now)
    async with _BUSY:
        if _on() and (row := await FL.decide(load("flow"), now, clock, _same)):
            d = load("flow")
            d["rows"].append(row)
            save("flow", d)
        await _follow("flow", now, clock)


async def firm(now: datetime | None = None) -> None:
    """‏D1218: عقدُ الشركات — قرارُ آخر الجلسة نفسُه بدفتر محفظة صقر."""
    now, clock = _now_clock(now)
    got = await FM.decide(load("firm"), now, clock) if _on() else None       # خارجَ القفل: قراءةُ الشركات تأخذ دقيقة، وقراراتُ الإغلاق لا تنتظرها
    async with _BUSY:
        if got is not None and (d := load("firm"))["day"] != RG._today(now):
            FM.note(d, got, RG._today(now))
            save("firm", d)
        await _follow("firm", now, clock)


async def day(now: datetime | None = None) -> None:
    """‏D1230: عقدُ الراصد — القرارُ نفسُه بدفتر محفظة صقر."""
    now, clock = _now_clock(now)
    got = await DY.decide(load("day"), now, clock) if _on() else None
    async with _BUSY:
        if got is not None and (d := load("day"))["day"] != RG._today(now):
            DY.note(d, got, now)
            save("day", d)
        await _follow("day", now, clock)


async def cvd(now: datetime | None = None) -> None:
    """بعد إغلاق كلّ شمعة: لونُ اليوم — والأخضرُ يُسجَّل بكلفته المحسوبة."""
    now, clock = _now_clock(now)
    async with _BUSY:
        d = load("cvd")
        if _on() and (got := await CV.decide(d, now, clock, _same)) is not None:
            if CV.note(d, *got) and (r := got[2].get("pairs")):
                _buy(d, r, CV._cost)
            save("cvd", d)
        await _follow("cvd", now, clock)
        d = load("big")                                           # ‏D1183: وأمرُ النهار في الخطّة المعتمدة
        if _on() and (r := await BG.lead(d, now, clock)):
            BG.enter(d, r)
            _buy(d, r, CV._cost)
            save("big", d)


def _buy(d: dict, r: dict, cost) -> None:
    r.update(state="held", px=r["est"], fee=round((r.get("one_fee") or SS.FEE) * r["qty"], 2))
    d["cash"] = round(d["cash"] - cost(r), 2)


async def night(now: datetime | None = None) -> None:
    """دقائقُ الإغلاق وما بعدها: يُباع ما يُباع ويُحسم ما انتهى، ثمّ قرارُ الخطّة السريعة وخطّة الأهداف والقاعدة الأكبر لجلسة الغد."""
    now, clock = _now_clock(now)
    async with _BUSY:
        for k in ("flow", "cvd", "firm", *(("hunt",) if clock and now >= clock[1] else ())):   # والصيدُ في دورته كلَّ خمس دقائق، وبعد الإغلاق لحسم ما انتهى
            await _follow(k, now, clock)
        for k in ("cvd", "fast", "goal", "big", "buy"):
            await OWNER[k]._settle(load(k), now, lambda d, k=k: save(k, d))
        if not clock or not RG._time(now, clock) or not _on():
            return
        today = RG._today(now)
        for k in ("fast", "goal", "big", "buy"):
            d, me = load(k), OWNER[k]
            if d["day"] == today:
                continue
            if BK.configured() and not BK.live() and me.load()["day"] != today and now < clock[1] - timedelta(minutes=FA.WAIT_M):
                continue                                          # مع أمر الوسيط في دقيقته، فالسعرُ المحسوبُ واحد — وإن تأخّر فقبل الإغلاق بدقيقتين
            if any(r["exp"] < today for r in FA._of(d, "held")):
                d["why"] = "ينتظر حسم آخر أمر."
            else:
                why, done, r = await me.decide(d, now, clock)
                d["why"] = why
                if done:
                    d["day"] = today
                if r:
                    d["rows"].append(r)
                    d["from"] = d["from"] or today
                    _buy(d, r, FA._cost)
            save(k, d)

"""‏D1230 — عقدُ اليوم من الراصد على الحساب التجريبيّ: عقدٌ واحدٌ على QQQ في الجهة التي اتّفقت عليها الشركات، يُشترى بعد تراجع سعره ويُحمى ربحُه بدرجات.

المالك 2026-12-29: «الوعاء هذا يختار منه ما يتوافق مع رأس المال… والفكرة هي في الخروج بذكاء»، ثمّ «جعلت صقر عقيما لا ينجب عقود عوض هذا الخلل الذي صنعته».

كما قيس (‏H299 — ‏scripts/research/saqr_paths/side_day.py)، بلا رقمٍ زائد:
- متى: أوّلُ قراءةٍ للراصد يتّفق فيها 85٪ من الشركات على جهةٍ واحدةٍ من افتتاحها، بين 10:25 و13:35 (‏uoa.agree). وإلا فلا عقدَ في يومه.
- العقد: كولٌ أو بوتٌ في تلك الجهة ينتهي الجلسةَ القادمة، أقربُ درجةٍ إلى السعر يتّسع لثمنها ما تسمح به القاعدةُ من الرصيد (‏broker_big.share).
- الشراء: أمرٌ محدَّدٌ دون ثمنه بـ20٪ خلال ساعتين؛ فإن لم ينزل إليه السعرُ لم يُشترَ. والعروضُ متأخّرةٌ ربعَ ساعة، فيُعاد تسعيرُ العقد على سعر الصندوق الآن.
- والخاسرُ يُباع متى نزل اتّفاقُ الشركات دون 70٪: زال سببُ الشراء (وبه قلّت الخسارةُ في الاختبار ولم ينقص الربح).
- الخروج: عند ربح 30٪ يُحفظ 10٪، وعند 50٪ يُحفظ 25٪، وعند 100٪ يُحفظ 60٪ من أعلى ما بلغ. وما بقي يُباع 15:55 من يومه، فلا يبيت ولا يبلغ انتهاءَه.
- الطريقُ طريقُ الصيد (‏broker_hunt.follow) وبدفترٍ وحدَه من 250$. وللتجريبيّ وحدَه، ويقف بإيقاف المالك الأوامرَ أو فكّه الربط، وبوّابتُه ‏plan_gate.
"""
from __future__ import annotations

import asyncio
import math
import os
from contextlib import contextmanager
from datetime import date, datetime, timedelta

from app.services import broker_hunt as HU
from app.services import broker_mirror as BM
from app.services import plan_gate as PG

KEY, START, SYM = "day", 250.0, "QQQ"
SIDES = ("call", "put")                                                # الجهاتُ التي تُشترى
PULL, WAIT = .20, 120                                                  # دون الثمن بكم · ومهلةُ الأمر بالدقائق
STEPS = (.30, .10, 0.0), (.50, .25, 0.0), (1.0, .50, .60)              # (عند ربح، يُحفظ ربح، أو نصيبٌ من أعلى ربح)
GONE = .70                                                             # ويُباع الخاسرُ متى نزل اتّفاقُ الشركات دون هذا
FAR, LATE = .013, timedelta(minutes=12)                                # أبعدُ درجةٍ عن السعر · وجهةٌ أقدمُ من هذا فات سعرُها
AT, LAST = "15:55", 4
UNREAD = "لم تصل أسعار العقود."
_BUSY = asyncio.Lock()


def _path() -> str:
    d = os.path.join(os.environ.get("SP_STATE_DIR", "/app/storage"), "saqr")
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, "broker_day.json")


def load(path: str | None = None) -> dict:
    from app.core.state_file import load_json
    return {"rows": [], "day": "", "why": None, "side": None, **load_json(path or _path())}


def save(d: dict, path: str | None = None) -> None:
    from app.core.state_file import save_json
    d["rows"] = d["rows"][-250:]
    save_json(path or _path(), d)


def halted() -> list[str]:
    return HU.halted(load)


def board(d: dict) -> dict:
    from app.services.broker_plans import purse
    return {**HU.board(d), "value": purse(d["rows"], START)["value"], "start": START, "why": d["why"], "side": d["side"]}


def view() -> dict | None:
    from app.services import broker_ibkr as BK
    return board(load()) if BK.configured() and not BK.live() else None


# ══ ثمنُ العقد الآن ══

def worth(S: float, K: float, s: float, g: int) -> float:
    """ثمنُ العقد بتقلّبٍ كلّيٍّ ‏s حتى انتهائه."""
    if s <= 1e-6:
        return max(0.0, g * (S - K))
    N = lambda x: .5 * (1 + math.erf(x / math.sqrt(2)))                # noqa: E731
    q = math.log(S / K) / s + s / 2
    c = S * N(q) - K * N(q - s)
    return c if g > 0 else c - S + K


def at_spot(ch: dict, r: dict, g: int) -> tuple[float, float] | None:
    """(الطلب، العرض) للعقد ‏r على سعر الصندوق الآن: عروضُ السلسلة متأخّرة، فيُقرأ سعرُ ساعتها من تساوي الكول والبوت ثمّ يُحرَّك العقدُ إلى السعر الحيّ."""
    from app.services.broker_firm import implied
    b, a, S = r.get("bid") or 0, r.get("ask") or 0, ch.get("price")
    got = implied(ch, 1)
    if not 0 < b < a or not S or not got:
        return None
    was, mid, K = got[0], (a + b) / 2, r["strike"]
    lo, hi = 1e-6, .5
    if worth(was, K, lo, g) >= mid:                                    # دون قيمته الذاتيّة: لا تقلّبَ يُقرأ منه، فيتحرّك مع السعر كاملاً
        now = max(.01, mid + g * (S - was))
    else:
        for _ in range(40):
            m = (lo + hi) / 2
            lo, hi = (m, hi) if worth(was, K, m, g) < mid else (lo, m)
        now = worth(S, K, hi, g)
    return max(.01, now - (a - b) / 2), now + (a - b) / 2


def choose(ch: dict, g: int, cash: float) -> dict | None:
    """أقربُ درجةٍ إلى السعر خارجَه أو عليه يكفي ‏cash أمرَها — أمرُها دون عرضها الآن بـ‏PULL."""
    S = ch.get("price")
    if not S:
        return None
    rows = sorted((r for r in ch.get("calls" if g > 0 else "puts") or [] if -.0015 <= g * (r["strike"] / S - 1) <= FAR), key=lambda r: abs(r["strike"] - S))
    for r in rows:
        q = at_spot(ch, r, g)
        lmt = q and round(q[1] * (1 - PULL), 2)
        if lmt and lmt >= .05 and 100 * lmt <= cash:
            return {"contract": r["contract"], "strike": float(r["strike"]), "px": round(q[1], 2), "lmt": lmt, "wide": round((q[1] - q[0]) / q[1], 4)}
    return None


# ══ القرار ══

def floor(fp: float, hi: float) -> float | None:
    """الحدُّ الذي يُباع عنده بعد أعلى طلبٍ بلغه — أو ‏None ما لم يبلغ أوّلَ درجة."""
    up = hi / fp - 1
    got = [fp * (1 + max(keep, part * up)) for at, keep, part in STEPS if up >= at - 1e-9]
    return max(got) if got else None


_SIDE: tuple = (None, {})                                              # (وقتُ آخر كتابةٍ لدفتر الراصد، جهتُه) — فلا يُقرأ كلُّه كلَّ دقيقة


def side(now: datetime) -> dict:
    """ما كتبه الراصدُ عن جهة اليوم."""
    global _SIDE
    from app.services import uoa as U
    from app.services.saqr_range import _today
    p = U._path()
    at = (p, os.path.getmtime(p)) if os.path.exists(p) else None
    if at != _SIDE[0]:
        _SIDE = at, U.load().get("side") or {}
    return _SIDE[1] if _SIDE[1].get("date") == _today(now) else {}


def hit(now: datetime) -> list | None:
    """جهةُ اليوم: ‏[الساعة، الجهة، النسبة]."""
    return side(now).get("hit")


def gone(r: dict, bid: float | None, now: datetime) -> bool:
    """أزال سببُ الشراء والعقدُ خاسر؟ تُسأل أوّلُ قراءةٍ في كلّ نصف ساعةٍ بعد الشراء مرّةً واحدة، كما قيس."""
    from app.services.market_session import NY
    b = r["bk"]
    at = datetime.fromisoformat(b["filled"]).astimezone(NY).strftime("%H:%M")
    first = {(x[0][:2], x[0][3:] >= "30"): x for x in reversed(side(now).get("rows") or [])}
    x = max((x for x in first.values() if x[0] > at), default=None, key=lambda x: x[0])
    if not x or not bid or b.get("read") == x[0]:
        return False
    b["read"] = x[0]
    up = x[1] / x[2]
    return bid < b["fill_px"] and (up if r["type"] == "call" else 1 - up) < GONE


@contextmanager
def _live():
    """قراءاتُه تُحسب على حصّة السعر الحيّ: حصّةُ اليوم تضيق ظهراً بالراصد (‏D1222)."""
    from app.services.options_chain import COUNTER
    token = COUNTER.set("yahoo_live")
    try:
        yield
    finally:
        COUNTER.reset(token)


async def decide(d: dict, now: datetime, clock: tuple | None) -> tuple[str | None, dict | None, list] | None:
    """(سببُ الامتناع، الصفُّ، الجهة) — أو ‏None: لا جهةَ بعدُ أو قُرِّر لليوم."""
    from app.services import broker_big as BG
    from app.services.broker_plans import purse
    from app.services.market_session import NY
    from app.services.options_chain import chain
    from app.services.saqr_range import _today
    from app.services.saqr_rebound import _next_day
    from app.services.saqr_trader import FEE
    day = _today(now)
    if not PG.allowed(KEY) or d["day"] == day or not clock or not clock[0] <= now < clock[1] or clock[1] - clock[0] < timedelta(hours=6) or not (h := hit(now)):
        return None
    n = now.astimezone(NY)
    if n - n.replace(hour=int(h[0][:2]), minute=int(h[0][3:]), second=0, microsecond=0) > LATE:
        return "فات وقت الشراء.", None, h
    if h[1] not in SIDES:
        return "الاتفاق صاعد، والخطة تشتري البيع وحده.", None, h
    if HU._live_rows(d):
        return "صفقة مفتوحة.", None, h
    g, end = (1 if h[1] == "call" else -1), _next_day(date.fromisoformat(day), 1).isoformat()
    with _live():
        base = await asyncio.wait_for(chain(SYM), 20) or {}
        e = next((x for x in base.get("expirations") or [] if x["date"] == end), None)
        ch = (base if base.get("expiry") == e["t"] else await asyncio.wait_for(chain(SYM, e["t"]), 20)) if e else None
    if not ch:
        return UNREAD, None, h
    have = purse(d["rows"], START)["value"]
    c = choose({**ch, "price": base.get("price") or ch.get("price")}, g, BG.share(have) * have - FEE)
    if not c:
        return "لا عقد يناسب الرصيد.", None, h
    return None, {"id": f"{day}-{SYM}", "date": day, "at": now.isoformat(), "contract": c["contract"], "symbol": SYM, "type": h[1], "strike": c["strike"], "expiry": end, "t": e["t"], "S": base.get("price"), "up": h[2],
                  "est": c["px"], "wide": c["wide"], "qty": 1, "ask": c["lmt"], "take_x": 0, "stop_x": 0.0, "steps": True, "leave": day, "gat": AT, "last_min": LAST, "wait_min": WAIT, "opened": now.isoformat(),
                  "bk": {"sleeve": KEY, "state": "new"}}, h


def note(d: dict, got: tuple, now: datetime) -> dict | None:
    """يُكتب قرارُ اليوم في دفتره ويعود صفُّه إن اشترى."""
    from app.services.saqr_range import _today
    why, row, hit_ = got
    if why != UNREAD:                                                  # وهذه تُسأل ثانيةً في الدقيقة التالية حتى يفوت الوقت
        d["day"] = _today(now)
    d.update(why=why, side=hit_)
    if row:
        d["rows"].append(row)
    return row


def leave(r: dict, bid: float | None, now: datetime, last: bool) -> bool:
    """أيُباع الآن؟ آخرُ وقته، أو نزل إلى ما حُفظ من ربحه، أو خسر وزال اتّفاقُ الشركات."""
    b = r["bk"]
    b["hi"] = max(b.get("hi") or 0.0, bid or 0.0)
    b["lock"] = floor(float(b["fill_px"]), b["hi"])
    return bool(last or (bid and b["lock"] and bid <= b["lock"]) or gone(r, bid, now))


async def price(r: dict) -> tuple[float, float] | None:
    """(الطلب، العرض) للعقد على سعر الصندوق الآن."""
    from app.services.options_chain import chain
    try:
        with _live():
            ch = await asyncio.wait_for(chain(r["symbol"], r["t"]), 20) or {}
        row = next((x for x in ch.get("calls" if r["type"] == "call" else "puts") or [] if x["contract"] == r["contract"]), None)
        return at_spot(ch, row, 1 if r["type"] == "call" else -1) if row else None
    except Exception:                                                  # noqa: BLE001 — قراءةٌ لم تصل: تُسأل الدقيقةَ التالية، والبيعُ المودَع باقٍ
        return None


async def step(now: datetime | None = None) -> None:
    """كلَّ دقيقةٍ والسوقُ مفتوح: يُتابَع ما اشتُري، ويُسأل الراصدُ عن جهة اليوم — فإن ظهرت قُرِّر لها مرّة."""
    from app.services import saqr_trader as T
    from app.services.saqr_range import _today
    now = now or T._now()
    await HU.follow(load, save, _BUSY, now, timedelta(minutes=5))
    if not BM.enabled(HU._own()) or (got := await decide(load(), now, T.us_clock(now))) is None:
        return
    async with _BUSY:
        d = load()
        if d["day"] == _today(now):
            return
        if row := note(d, got, now):
            row["opened"] = T._now().isoformat()
        save(d)
    if row:
        await HU.follow(load, save, _BUSY)

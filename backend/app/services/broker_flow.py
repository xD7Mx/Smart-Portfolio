"""‏D1156 — بوتُ التدفّق المؤكَّد على الحساب التجريبيّ: عقدٌ واحدٌ على SPY ليومه، متى اتّفق المحورُ والأطرُ السبعةُ كلُّها على الهبوط.

المالك 2026-12-24: «الخطأ كان في الاختيار في الاتجاه الصاعد بدون الاعتماد على تأكيد كمحور أو أطر زمنية» ثمّ «أكمل بناء الخطة السريعة وبوت التدفق المؤكد قبل الاثنين».

القاعدةُ مجمَّدةٌ كما قيست على عشر سنوات (‏H130 · ‏H160 — ‏scripts/research/saqr_paths/flow_agree.py): 445 يوماً، نجح 36٪، ومتوسّطُ الصفقة ‎+27٪ من ثمنها، ورابحةٌ في 9 سنواتٍ من 10.
وثمنُ العقد فيها محسوبٌ لا منفَّذ — ومتى زاد 19٪ ذهب الربح. فهذا يشتريه حقّاً ويُسجّل بجانب ثمنه ما حُسب له (‏est).

- الأسئلةُ السبعة عند إغلاق كلّ شمعة خمس دقائق من 10:00 إلى 14:00: محورُ اليوم · متوسّطُ اليوم بالحجم · الافتتاح · متوسّطا 200 و240 شمعة · إغلاقُ أمس من متوسّط عشرين يوماً · السعرُ قبل نصف ساعة.
- أوّلُ اتّفاقٍ في اليوم وحدَه: بوتٌ دون السعر بـ0.3٪. بلا هدفٍ ولا وقف، وبيعُه 15:55 مودَعٌ عند IBKR (‏D1163: كان يُباع عند أربعة أمثال ثمنه أو 15:45، وتركُه أربح في العهدين — ‏H175). والكولُ لا يُشترى: خسر في كلّ السنوات.
- الطريقُ طريقُ الصيد نفسُه (‏broker_hunt.follow) وبدفترٍ وحدَه: لا يدخل محفظةَ صقر ولا الخطّةَ السريعة. وللتجريبيّ وحدَه، ويقف بإيقاف المالك الأوامرَ أو فكّه الربط.
"""
from __future__ import annotations

import asyncio
import math
import os
from datetime import datetime, timedelta
from functools import lru_cache

from app.services import broker_hunt as HU
from app.services import broker_ibkr as BK
from app.services import broker_mirror as BM
from app.services import plan_gate as PG

SYM, FAR, VOL = "SPY", 0.003, "^VIX1D"
SELL_AT, LAST = "15:55", 4                                             # عقدُ الصندوق يُسلَّم أسهماً فلا يبقى إلى الإغلاق · والدقائقُ الأخيرةُ التي يُعاد فيها إن لم يُبَع
FROM, TO = 600, 840                                                    # أوّلُ إغلاق شمعةٍ يُسأل عنده وآخرُه، بدقائق اليوم في نيويورك
SLOW, HOURS, DAYS, BACK = 200, 240, 20, 6
LATE_S = 11 * 60                                                       # اتّفاقٌ أقدمُ من هذا فات سعرُه — كانت الخدمةُ متوقّفة
OVER = 0.25                                                            # الحدُّ فوق المحسوب: المقصودُ أن يُنفَّذ فيُعرف ثمنُه، والتنفيذُ بسعر السوق فأدنى
CURVE = (.25, .5, 1, 1.5, 2, 3, 4, 5), (.87, .83, .745, .655, .58, .46, .34, .25)   # نصيبُ ما بقي من اليوم من ‏VIX1D بعد كلّ ساعة — عويِر بعقود 21 و22 ديسمبر
_BUSY = asyncio.Lock()


def _path() -> str:
    d = os.path.join(os.environ.get("SP_STATE_DIR", "/app/storage"), "saqr")
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, "broker_flow.json")


def load(path: str | None = None) -> dict:
    from app.core.state_file import load_json
    return {"rows": [], **load_json(path or _path())}


def save(d: dict, path: str | None = None) -> None:
    from app.core.state_file import save_json
    d["rows"] = d["rows"][-250:]
    save_json(path or _path(), d)


def view() -> dict | None:
    return HU.view(load)


def halted() -> list[str]:
    return HU.halted(load)


def _ema(x: list[float], n: int) -> list[float]:
    a, y = 2 / (n + 1), [x[0]]
    for v in x[1:]:
        y.append(y[-1] + a * (v - y[-1]))
    return y


@lru_cache(maxsize=12000)                                              # ‏D1182: ستّون جلسةً لصندوقين تُقرأ كلَّ خمس دقائق، والوقتُ نصٌّ واحدٌ يتكرّر
def _ny(s: str) -> datetime | None:
    """إغلاقُ الشمعة بتوقيت نيويورك من وقتها كما يكتبه المزوّدُ بتوقيت الرياض — وNone خارجَ الجلسة الرسميّة."""
    from zoneinfo import ZoneInfo

    from app.services.market_session import NY
    t = datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=ZoneInfo("Asia/Riyadh")).astimezone(NY)
    return t + timedelta(minutes=5) if 570 <= t.hour * 60 + t.minute < 960 else None


def days(bars: list[dict], now: datetime) -> dict:
    """شموعُ الجلسة الرسميّة المكتملةُ وحدها: {اليوم: {إغلاقُ الشمعة: (الافتتاح، الأعلى، الأدنى، الإغلاق، الحجم)}} — والوقتُ من المزوّد بتوقيت الرياض."""
    from app.services.market_session import NY
    D, now = {}, now.astimezone(NY)
    for b in bars:
        t = _ny(str(b["date"])[:16])
        v = [b.get(k) for k in ("open", "high", "low", "close")]
        if t and t <= now and all(isinstance(x, (int, float)) and x > 0 for x in v):
            D.setdefault(t.date(), {})[t] = (*map(float, v), float(b.get("volume") or 0))
    return D


def short(D: dict, now: datetime) -> str | None:
    """سببُ الامتناع: تاريخٌ ناقصٌ أو شموعُ اليوم متأخّرة — أو None."""
    from app.services.market_session import NY
    ds, today = sorted(D), now.astimezone(NY).date()
    if len(ds) <= DAYS or ds[-1] != today or min(map(len, (D[d] for d in ds[-DAYS - 1:-1]))) < 36:   # نصفُ الجلسة 42 شمعة
        return "شموع SPY ناقصة"
    a, z = min(D[today]), max(D[today])
    return "شموع اليوم متأخرة" if a.hour * 60 + a.minute != 575 or now - z > timedelta(minutes=10) else None


def reads(D: dict):
    """لكلّ شمعةٍ من اليوم: (إغلاقُها، سعرُها، إشاراتُ القراءات السبع: 1 فوق و‎−1 تحت) — المحورُ والأطر كما في ‏flow_agree.agree."""
    ds, sign = sorted(D), lambda x: (x > 0) - (x < 0)                 # noqa: E731
    today = ds[-1]
    seq = [(t, *D[d][t]) for d in ds for t in sorted(D[d])]
    e1, e2, i0 = _ema([x[4] for x in seq], SLOW), _ema([x[4] for x in seq], HOURS), len(seq) - len(D[today])
    y, cl = [D[ds[-2]][t] for t in sorted(D[ds[-2]])], [D[d][max(D[d])][3] for d in ds[-DAYS - 1:-1]]
    piv, side = (max(x[1] for x in y) + min(x[2] for x in y) + y[-1][3]) / 3, sign(cl[-1] - sum(cl) / DAYS)
    bars_, pv, vv = seq[i0:], 0.0, 0.0
    for k, (t, o, h, lo, c, v) in enumerate(bars_):
        pv, vv = pv + (h + lo + c) / 3 * v, vv + v
        yield t, c, [sign(c - x) for x in (piv, bars_[0][1], e1[i0 + k], e2[i0 + k], bars_[k - BACK][4] if k >= BACK else bars_[0][1])] + [side, sign(c - pv / vv) if vv > 0 else 0]


def first(bars: list[dict], now: datetime) -> tuple[datetime | None, float | None, str | None]:
    """(إغلاقُ أوّل شمعةٍ اتّفقت فيها السبعةُ على الهبوط اليوم، سعرُها، سببُ التعذّر)."""
    D = days(bars, now)
    if err := short(D, now):
        return None, None, err
    for t, c, s in reads(D):
        m = t.hour * 60 + t.minute
        if m > TO:
            break
        if m >= FROM and sum(s) == -7:
            return t, c, None
    return None, None, None


def span(vol: float, hours: float) -> float:
    """ما بقي من حركة اليوم بمؤشّر الخوف ليومٍ واحد، بعد هذه الساعات من الافتتاح."""
    x, y = CURVE
    j = next((i for i in range(1, len(x)) if hours <= x[i]), len(x) - 1)
    return vol / 100 / math.sqrt(252) * (y[j - 1] + (y[j] - y[j - 1]) * (min(max(hours, x[0]), x[-1]) - x[j - 1]) / (x[j] - x[j - 1]))


def price(S: float, K: float, vol: float, hours: float) -> float:
    """ثمنُ البوت ليومه كما في القياس: ما بقي من حركة اليوم، وفوقه سنتٌ ونصف."""
    s, n = span(vol, hours), lambda z: .5 * (1 + math.erf(z / math.sqrt(2)))
    d = math.log(S / K) / s + s / 2
    return K * n(s - d) - S * n(-d) + .015


async def tick(now: datetime | None = None) -> None:
    """دقائقُ الإغلاق: بيعٌ أُسقط يُعاد كلَّ دقيقةٍ قبله — فلا يُسلَّم العقدُ أسهماً."""
    from app.services import saqr_trader as T
    await HU.follow(load, save, _BUSY, now or T._now())


async def decide(d: dict, now: datetime, clock: tuple | None, free=HU.free) -> dict | None:
    """صفُّ اليوم متى اتّفقت القراءاتُ السبع — أو None: لم يحن وقتُه، أو كُتب في هذا الدفتر، أو لم يصل السعرُ بعد. ‏D1170: لحساب الوسيط ولمحفظة صقر."""
    from app.services.live_quote import must_quotes
    from app.services.market_data import market_service as M
    from app.services.saqr_range import _today
    day = _today(now)
    if not PG.allowed("flow") or not clock or not clock[0] + timedelta(minutes=30) <= now < clock[0] + timedelta(minutes=TO - 570 + 15) or any(r["date"] == day for r in d["rows"]):
        return None
    if clock[1] - clock[0] < timedelta(hours=6):                  # نصفُ الجلسة لم يُقس
        return None
    at, c, err = first(await asyncio.wait_for(M.get_bars(SYM, "5m"), 40) or [], now)
    if at is None:
        return None
    q = await asyncio.wait_for(must_quotes([SYM, VOL]), 15) or {}
    S, vol = ((q.get(s) or {}).get("regularMarketPrice") for s in (SYM, VOL))
    late = (now - at).total_seconds() > LATE_S
    if not late and not (isinstance(S, (int, float)) and isinstance(vol, (int, float)) and S > 0 and vol > 0):
        return None                                               # السعرُ لم يصل — فالدقائقُ الخمسُ التالية، حتى يفوت
    K = free(SYM, day, float(round((S if not late else c) * (1 - FAR))))
    est = None if late else round(price(S, K, vol, (now - clock[0]).total_seconds() / 3600), 2)
    return {"id": f"{day}-{SYM}", "date": day, "at": at.isoformat(), "contract": f"{SYM}{day[2:].replace('-', '')}P{int(K * 1000):08d}", "symbol": SYM, "type": "put", "strike": K, "expiry": day, "t": None,
            "S": c if late else S, "vol": vol, "est": est, "qty": 1, "ask": None if late else round(est * (1 + OVER) + .02, 2), "take_x": 0, "stop_x": 0.0, "gat": SELL_AT, "last_min": LAST, "opened": now.isoformat(),
            "bk": {"sleeve": "flow", "state": "skipped", "why": "فات وقته"} if late else {"sleeve": "flow", "state": "new"}}


async def step(now: datetime | None = None) -> None:
    """بعد إغلاق كلّ شمعة: يُتابَع ما اشتُري، ثمّ يُسأل عن اليوم مرّةً حتى يتّفق."""
    from app.services import saqr_trader as T
    now = now or T._now()
    await HU.follow(load, save, _BUSY, now)
    if not BM.enabled(HU._own()) or (row := await decide(load(), now, T.us_clock(now))) is None:
        return
    async with _BUSY:
        d = load()
        if any(r["date"] == row["date"] for r in d["rows"]):
            return
        d["rows"].append(row)
        save(d)
    if row["bk"]["state"] == "new":
        await HU.follow(load, save, _BUSY, now)

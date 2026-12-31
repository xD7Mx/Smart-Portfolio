"""‏D1232 — المضاربةُ اليومية: صفقةٌ واحدةٌ في اليوم في جهة السوق، يُنفَّذ في الحساب التجريبيّ ويُسجَّل في محفظة صقر بتنفيذه نفسِه.

المالك 2026-12-30: «دعنا نطبق المضاربة اليومي بدون اختبار ولكن الأهم أن تكون اختيارات الراصد في الاتجاه الصحيح ولنرى ما سيحدث»،
و«خلي التدفق يعرف وجهة السوق من خلالها حتى لا يختار اتجاهاً خاطئاً»، و«أريد تطابقاً بين محفظة صقر والحساب التجريبي حتى يكون العمل موحداً».

- متى: جهةُ السوق (‏market_side) ثابتةٌ عشرَ دقائق بين 10:30 و14:30. وإلا فلا عقدَ في يومه.
- العقد (‏D1243 — المالك: «لماذا تم اختيار هذا العقد دون غيره فقد ربح سباي نسبة ضخمة»): الجهةُ تُقرأ من SPY وQQQ فالعقدُ عليهما أوّلاً: تنبيهُ الراصد على أحدهما إن وُجد ما يناسب،
  وإلا فعقدُ الجلسة القادمة عند سعر SPY ثمّ QQQ. والشركةُ من تنبيهات الراصد متى لم يتّسع الرصيدُ لهما أو لعددهما. وينتهي الجلسةَ القادمة فأبعد، فلا يبلغ انتهاءَه.
- عددُ العقود (‏D1233 — المالك: «ضع خياراً لعدد العقود أستطيع التحكم به وصقر يتحكم به»): تلقائيٌّ ما لم يحدّده المالك — ما يسعه نصيبُ الصفقة من الرصيد؛
  وما حدّده يُختار له عقدٌ يسع الرصيدُ عددَه، وإلا فأقربُ عددٍ إليه. والنصيبُ واحدٌ في الحالين، فلا يزيد العددُ ما يُخاطَر به.
- إدارةُ المخاطر (‏D1236 — المالك وكشفُه «حساب حجم الصفقة»: «حاسبة لحجم الصفقة وهي فن إدارة المخاطر»، و«بإمكانك تغيير الأرقام لأنها متغيرة بحسب رأس المال وهدف المضارب»):
  نصيبُ الصفقة من الرصيد، ووقفُ الخسارة، والوقفُ المتحرّك، والهدف — «اجعلها تلقائية وبنفس الوقت الوقف المتحرك من ضمنها وبنفس الوقت قابلة للتعديل». والتلقائيُّ (‏AUTO، وقياسُه ‏H307):
  نصيبُ القاعدة الذي يصغر كلّما كبر الرصيد (‏broker_big.share)، ووقفٌ عند نصف الثمن، ومتحرّكٌ دون أعلى ثمنٍ بـ15٪ متى غطّى الشراءَ وعمولتَه، ولا سقفَ للربح.
  ‏D1242 (المالك: «لم يخرج بالرغم أنه وصل لأعلى من 20% ثم نزل»): ومتى بلغ الربحُ خُمسَ الثمن حُفظ نصفُ أعلاه على الأقلّ — فلا يعود ربحٌ كبيرٌ إلى قرب الصفر.
- ‏D1261 (المالك 2026-12-31: «اجعل لها زر تفعيل، عندما تكون مفعلة فهي تعمل بشكل عام لحماية رأس المال للمحفظة بغض النظر عن المسار نفسه»): وهي للمحفظة كلِّها بمفتاحٍ
  واحد (‏saqr_risk)؛ وإن أُوقفت فهنا التلقائيُّ وحدَه.
- هدفُ كلّ عقد (‏D1240 — المالك: «لو دخلنا بأكثر من عقد وقررت خروج اثنين بنسبة كذا وبقاء الثالث أو نسبة أرفعها لكل عقد»): ما بلغ هدفَه يُباع وحدَه، والباقي يبقى بوقفيه وهدفِه.
- الثمن: العروضُ متأخّرةٌ ربعَ ساعة، فيُعاد تسعيرُ العقد على سعر أصله الآن، والأمرُ محدَّدٌ فوقه بـ3٪ ويُلغى بعد خمس دقائق — ويُعاد ما بقيت الجهة، ثلاثاً على الأكثر.
  ‏D1253: ومتى فُعّل اشتراكُ الأسعار المباشرة لدى الوسيط عرفه صقر قبل الشراء من كلّ يوم، فاشترى وتابع بسعر العقد المباشر — وما لم يصل فبالمحسوب.
- الخروج في يومه: عند الوقف، أو المتحرّك، أو الهدف إن حُدّد، ومتى انقلب السوقُ على العقد يُباع، وما بقي يُباع 15:50.
- ‏D1267 (المالك 2026-12-31: «أوامر الخروج التلقائية غير فعالة ولا تتحدث مع حركة السعر»، و«الأوامر في إدارة المركز متعطلة»): ما يُعرض من وقفٍ وهدفٍ سعرُ الأمر القائم لدى الوسيط
  نفسِه، ووقفُه يُرفع مع المتحرّك كلَّ دقيقة؛ وأوامرُ المالك على الصفقة المفتوحة تحلّ محلَّ الإعدادات لها وحدَها، وتصل الوسيطَ من ساعتها، ومثلُها الإغلاق.
- الطريقُ طريقُ الصيد (‏broker_hunt.follow) بدفتر أوامره، ومحفظةُ صقر تكتب ما نُفّذ بسعره وعمولته ووقته: صفقةٌ واحدةٌ في الموضعين.
- للتجريبيّ وحدَه وبإذن المالك باسمها (‏plan_gate.OWNER_RUN)، وتقف بإيقافه صقراً أو المسارَ أو الأوامرَ أو فكّه الربط.
"""
from __future__ import annotations

import asyncio
import math
import os
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone

from loguru import logger

from app.services import broker_hunt as HU
from app.services import broker_ibkr as BK
from app.services import broker_mirror as BM
from app.services import market_side as MS
from app.services import plan_gate as PG

KEY = "day"
FROM, TO = "10:30", "14:30"
OVER, WAIT, TRIES = .03, 5, 3                                          # الحدُّ فوق الثمن الآن · ومهلةُ الأمر بالدقائق · وأوامرُ اليوم على الأكثر
AT, LAST = "15:50", 9                                                  # البيعُ المودَع عند IBKR · وما لم يُنفَّذ منه يُعاد من 15:51
LOW, DELTA, WIDE, CHASE = .30, (.30, .70), .10, 1.25                   # أدنى ثمنٍ · وميلُ العقد · وأقصى فارقٍ · وكم صعد بعد تنبيهه
LIQ = 500                                                              # عقودٌ تُداولت منه في يومه على الأقلّ — وبدونها لا يُشترى
LATE = 4                                                               # ‏D1255: ساعاتٌ بعد الإغلاق يُسأل فيها الوسيطُ عن صفقةٍ لم تُعرف نتيجتُها (باعها والخادمُ منقطع) — وتنفيذاتُ اليوم لا تعود غداً
LATES, SEEN = 25, 8                                                    # ‏D1249: ما يُحتمل من ردّ الوسيط سعرَ الشراء في اليوم · ومتى يُسأل عن أمرٍ ليس عنده بالثواني
MOST, CAP = 6, 1500.0                                                  # حدّا البوّابة للأمر الواحد (‏bridge): عقودُه، وثمنُها بالدولار
SPAN = {"size": (5, 100), "cut": (10, 90), "trail": (5, 50), "aim": (10, 500)}      # ‏D1236 · ‏D1241: نصيبُ الصفقة من الرصيد · ووقفُها من ثمن العقد · والمتحرّكُ دون أعلاه · وهدفُها — ٪، أيُّ رقمٍ بين الحدّين (و0 بلاه، إلا الحجم)
AUTO, COVER = {"cut": 50, "trail": 15, "aim": 0}, .03                   # ما يختاره صقر · وما يغطّي عمولةَ الشراء والبيع من ثمن العقد
HALF = .20, .50                                                        # ‏D1242: من أيّ ربحٍ يُحفظ · ونصيبُ ما يُحفظ من أعلاه — للتلقائيّ (قياسُه ‏H307)
FAR, DAYS, TRY = .013, 8, 8                                            # أبعدُ درجةٍ عن السعر · وآخرُ انتهاءٍ بالأيّام · وكم عقداً يُسأل عن ثمنه
UNREAD = "لم تصل أسعار العقود."
LATER = "أسعار الحساب التجريبي متأخرة ربع ساعة، ويشتري صقر بها."
ASK_FROM = 20                                                          # ‏D1253: بعد كم دقيقةٍ من الافتتاح يُسأل الوسيطُ أمباشرةٌ أسعارُه
_BUSY = asyncio.Lock()


def _path() -> str:
    d = os.path.join(os.environ.get("SP_STATE_DIR", "/app/storage"), "saqr")
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, "broker_day.json")


def load(path: str | None = None) -> dict:
    from app.core.state_file import load_json
    return {"rows": [], "why": None, **load_json(path or _path())}


def save(d: dict, path: str | None = None) -> None:
    from app.core.state_file import save_json
    d["rows"] = d["rows"][-250:]
    save_json(path or _path(), d)


def halted() -> list[str]:
    return HU.halted(load)


# ══ ثمنُ العقد الآن ══

_N = lambda x: .5 * (1 + math.erf(x / math.sqrt(2)))                   # noqa: E731


def worth(S: float, K: float, s: float, g: int) -> float:
    """ثمنُ العقد بتقلّبٍ كلّيٍّ ‏s حتى انتهائه."""
    if s <= 1e-6:
        return max(0.0, g * (S - K))
    q = math.log(S / K) / s + s / 2
    c = S * _N(q) - K * _N(q - s)
    return c if g > 0 else c - S + K


# ‏D1257 (اختبارُ الأوامر 2026-12-30: عرضُ الكول المحسوبُ 1.95 وتداولُه 2.11، والبوت 1.99 وتداولُه 1.86): فائدةُ السنة المسعَّرةُ في العقود
RATE = .045


def carry(ch: dict) -> float:
    """كلفةُ التمويل في سعر العقد حتى تسوية انتهائه: من تسوية اليوم (الجلسة التالية) إلى تسوية يوم الانتهاء — فالخميسُ إلى الجمعة ثلاثةُ أيّامٍ لا يوم.
    قِيست من صفقات SPY الدقيقة (الكول − البوت + الدرجة − السهم): يومٌ 0.10 (والمحسوب 0.09)، وأربعةٌ 0.39 (0.36)، وخمسةٌ 0.45 (0.46)."""
    from app.services.market_session import NY
    from app.services.saqr_rebound import _next_day
    from app.services.saqr_trader import _now
    day, exp = _now().astimezone(NY).date(), datetime.fromtimestamp(ch.get("expiry") or 0, timezone.utc).date()
    return float(ch.get("price") or 0) * RATE * (_next_day(exp, 1) - _next_day(day, 1)).days / 360 if day < exp <= day + timedelta(days=40) else 0.0


def at_spot(ch: dict, r: dict, g: int, still: bool = False) -> tuple[float, float, float] | None:
    """(الطلب، العرض، ميلُه) للعقد ‏r على سعر أصله الآن: عروضُ السلسلة متأخّرة، فيُقرأ سعرُ ساعتها من تساوي الكول والبوت ثمّ يُحرَّك العقدُ إلى السعر الحيّ."""
    from app.services.broker_firm import implied
    b, a, S = r.get("bid") or 0, r.get("ask") or 0, ch.get("price")
    got = implied(ch, 1)
    if not 0 < b < a or not S or not got:
        return None
    was, mid, K = got[0], (a + b) / 2, r["strike"]                      # التساوي يعطي السعرَ ومعه كلفةُ التمويل —
    S = was if still else S + carry(ch)                                 # ‏D1257: فتُضاف إلى سعر الآن أيضاً، وإلا عُدّت هبوطاً في السهم. ‏D1258: وما يُنفَّذ بالسعر المتأخّر يُقرأ به كما هو
    lo, hi = 1e-6, .5
    if worth(was, K, lo, g) >= mid:                                    # دون قيمته الذاتيّة: لا تقلّبَ يُقرأ منه، فيتحرّك مع السعر كاملاً
        now, d = max(.01, mid + g * (S - was)), 1.0
    else:
        for _ in range(40):
            m = (lo + hi) / 2
            lo, hi = (m, hi) if worth(was, K, m, g) < mid else (lo, m)
        now, d = worth(S, K, hi, g), _N(g * (math.log(S / K) / hi + hi / 2))
    return max(.01, now - (a - b) / 2), now + (a - b) / 2, d


def most(lmt: float, cash: float) -> int:
    """كم عقداً يسعه المبلغُ — وقد خُصمت منه عمولةُ أوّلها — دون حدَّي البوّابة."""
    from app.services.saqr_trader import FEE
    return max(0, min(MOST, int((cash + FEE + 1e-6) // (100 * lmt + FEE)), int((CAP + 1e-6) // (100 * lmt))))


def count(n: int) -> str:
    return {1: "عقد واحد", 2: "عقدان"}.get(n, f"{n} عقود")


def fits(ch: dict, r: dict, g: int, cash: float, still: bool = False) -> dict | None:
    """العقدُ بثمنه الآن وأمرِه إن استوفى: سيولةٌ في العقد نفسِه (المالك 2026-12-30: «طالما تحقق أن الاتجاه صحيح والعقد مناسب والسيولة موجودة للعقد نفسه»)،
    وثمنٌ لا يقلّ عن ‏LOW ويكفيه الرصيد، وميلٌ بين الحدّين، وفارقٌ لا يتجاوز عُشرَه."""
    q = at_spot(ch, r, g, still)
    if not q or (r.get("volume") or 0) < LIQ or q[1] < LOW or not DELTA[0] <= q[2] <= DELTA[1] or (q[1] - q[0]) / q[1] > WIDE:
        return None
    lmt = BM.tick(q[1] * (1 + OVER))
    return {"contract": r["contract"], "strike": float(r["strike"]), "px": round(q[1], 2), "raw": round((r["bid"] + r["ask"]) / 2, 3), "lmt": lmt, "wide": round((q[1] - q[0]) / q[1], 4), "delta": round(q[2], 2), "n": n} if (n := most(lmt, cash)) else None


def near(ch: dict, g: int, cash: float, n: int = 1, still: bool = False) -> dict | None:
    """أقربُ درجةٍ إلى السعر تستوفي ويسع المبلغُ ‏n منها — وإلا فما يسع أكثرَها."""
    from app.services.broker_firm import implied
    S = (implied(ch, 1) or (None,))[0] if still else ch.get("price")
    rows = sorted((r for r in ch.get("calls" if g > 0 else "puts") or [] if S and abs(r["strike"] / S - 1) <= FAR), key=lambda r: abs(r["strike"] - S))
    return max((c for r in rows if (c := fits(ch, r, g, cash, still))), key=lambda c: min(c["n"], n), default=None)


@contextmanager
def _live():
    """قراءاتُه تُحسب على حصّة السعر الحيّ: حصّةُ اليوم تضيق ظهراً بالراصد (‏D1222)."""
    from app.services.options_chain import COUNTER
    token = COUNTER.set("yahoo_live")
    try:
        yield
    finally:
        COUNTER.reset(token)


async def _chain(sym: str, t=None) -> dict:
    from app.services.options_chain import chain
    try:
        with _live():
            return await asyncio.wait_for(chain(sym, t), 20) or {}
    except Exception:                                                  # noqa: BLE001 — قراءةٌ لم تصل: تُسأل الدقيقةَ التالية
        return {}


# ══ الاختيار ══

def listed(side: str, day: str, next_: str, at: datetime | None = None) -> list[dict]:
    """تنبيهاتُ اليوم في الجهة ورمزُها نفسُه فيها: SPY وQQQ أوّلاً ثمّ غيرُهما، والأعلى قيمةً قبل غيره. و‏at (‏D1258): ما ظهر منها حتى تلك اللحظة."""
    from app.services import uoa as U
    seen = lambda a: not at or not a.get("at") or (t if (t := datetime.fromisoformat(str(a["at"]).replace("Z", "+00:00"))).tzinfo else t.replace(tzinfo=timezone.utc)) <= at      # noqa: E731
    d = U.load()
    o = d.get("own") or {}
    mv = o.get("v") or {} if o.get("date") == day else {}
    end = (date.fromisoformat(day) + timedelta(days=DAYS)).isoformat()
    al = [a for a in d.get("alerts") or [] if a.get("src", "live") == "live" and a.get("date") == day and a.get("type") == side and a.get("t") and a.get("entry")
          and not a["symbol"].startswith("^") and next_ <= str(a.get("expiry") or "") <= end and a.get("status") != "منتهية" and U.suits(a, mv) and seen(a)]
    return sorted(al, key=lambda a: (a["symbol"] not in MS.FUNDS, -(a.get("prem") or 0)))


async def pick(side: str, day: str, next_: str, cash: float, n: int = 1, at: datetime | None = None) -> tuple[dict | None, bool]:
    """(العقدُ المختار، أوصل سعرٌ): أوّلُ ما يسع المبلغُ ‏n منه، وإلا فما يسع أكثرَه — تنبيهُ الصندوقين، ثمّ عقدُهما عند السعر، ثمّ الشركات."""
    g, seen, best = (1 if side == "call" else -1), False, None
    al, still = listed(side, day, next_, at), at is not None
    for get in (_radar(al, True, g, cash, n, still), _funds(next_, g, cash, n, still), _radar(al, False, g, cash, n, still)):
        async for c, got in get:
            seen |= got
            if c and c["n"] >= n:
                return c, True
            best = c if c and (not best or c["n"] > best["n"]) else best
    return best, seen


async def _radar(al: list[dict], funds: bool, g: int, cash: float, n: int, still: bool = False):
    """تنبيهاتُ الصندوقين أو الشركات بأثمانها الآن."""
    room = lambda a: min(n, int(cash * CHASE // (100 * (a.get("cur") or a["entry"]))))       # noqa: E731
    for a in [a for a in sorted((a for a in al if (a["symbol"] in MS.FUNDS) == funds), key=lambda a: -room(a)) if room(a)][:TRY]:
        ch = await _chain(a["symbol"], a["t"])
        r = next((x for x in ch.get("calls" if g > 0 else "puts") or [] if x.get("contract") == a["contract"]), None)
        c = fits(ch, r, g, cash, still) if r else None
        ok = c and c["px"] <= a["entry"] * CHASE
        yield ok and c | {"symbol": a["symbol"], "expiry": a["expiry"], "t": a["t"], "S": ch.get("price"), "from": "radar", "prem": a.get("prem"), "seen": a.get("at")} or None, bool(r)


async def _funds(next_: str, g: int, cash: float, n: int, still: bool = False):
    """عقدُ الجلسة القادمة عند السعر: SPY ثمّ QQQ."""
    for sym in MS.FUNDS:
        base = await _chain(sym)
        e = next((x for x in base.get("expirations") or [] if x["date"] == next_), None)
        ch = (base if base.get("expiry") == e["t"] else await _chain(sym, e["t"])) if e else {}
        c = near({**ch, "price": base.get("price") or ch.get("price")}, g, cash, n, still) if ch else None
        yield c and c | {"symbol": sym, "expiry": next_, "t": e["t"], "S": base.get("price"), "from": "fund"}, bool(ch.get("calls"))


def why_not(d: dict, st: dict, now: datetime, clock: tuple | None) -> str | None:
    """ما يمنع شراءَ اليوم — أو ‏None."""
    from app.services import saqr_trader as T
    from app.services.saqr_range import _today
    if not PG.allowed(KEY) or not T.cfg(st).get("fwd") or T.main_book(st):
        return "المضاربة اليومية موقوفة."
    if not st.get("on"):
        return "صقر موقوف: لا صفقات جديدة."
    if not BM.enabled(st):
        return "الأوامر إلى الحساب التجريبي موقوفة."
    if not clock or not clock[0] <= now < clock[1] or clock[1] - clock[0] < timedelta(hours=6):
        return "خارج وقت المضاربة."
    if HU._live_rows(d) or any(p.get("day") for p in st["positions"]):
        return "صفقة مفتوحة."
    mine = [r["bk"] for r in d["rows"] if r["date"] == _today(now)]        # صفقةٌ واحدةٌ في اليوم، وما لم يُنفَّذ أمرُه يُعاد — وما ردّ الوسيطُ سعرَه لا يُعدّ منها (‏D1249)
    return "انتهت صفقة اليوم." if sum(not b.get("late") for b in mine) >= TRIES or len(mine) >= TRIES + LATES or any(b["state"] != "unfilled" for b in mine) else None


# ‏D1258 (قِيس على الوسيط 2026-12-30): الحسابُ التجريبيُّ بلا اشتراكٍ يعرض ويُنفِّذ بسعر السوق قبل ربع ساعة. فإن قرّر صقر بسعر الآن اشترى بما مضى وباع بما
# مضى وهو يعلم ما بعده: ‏SPY بوت 725 اشتُري بـ‏1.74 والسوقُ 1.55، وMSTR بـ‏1.74 والسوقُ 1.85. فيقرأ كلَّ شيءٍ بتأخّر الوسيط نفسِه — الجهةَ والتنبيهَ والسعر — فتصير النتيجةُ
# ما كان سيقع في السوق، بفارقٍ ثابتٍ في الساعة. ومتى صارت أسعارُه مباشرةً زال الفارقُ وحدَه.
LAG = timedelta(minutes=15)


def lag(d: dict, day: str) -> timedelta:
    """كم يتأخّر الوسيطُ عن السوق اليوم."""
    return timedelta(0) if (d.get("feed") or {}) == {"day": day, "live": True} else LAG


def ripe(m: dict, now: datetime, late: timedelta) -> datetime | None:
    """‏D1258: أوّلُ دقيقةٍ ثبتت فيها جهةٌ ولم يبلغها سعرُ الوسيط بعد — ويُشترى حين يبلغها."""
    mins = (now - late + timedelta(minutes=k) for k in range(1, int(late.total_seconds() // 60) + 1))
    return next((t for t in mins if MS.ready(MS.past(m, t), t, FROM, TO)), None)


async def quote(c: dict, live: bool = True) -> tuple[float, float] | None:
    """‏D1253: (الطلب، العرض) للعقد من الوسيط: المباشرُ (‏live)، أو المتأخّرُ الذي يُنفِّذ به التجريبيّ (‏D1258) — أو ‏None: لم يصل."""
    got, _ = await BK.quotes([BM.contract_of(c)])
    q = got[0] if got else {}
    return (float(q["bid"]), float(q["ask"])) if (q.get("type") == 1) == live and 0 < (q.get("bid") or 0) <= (q.get("ask") or 0) else None


async def feed(now: datetime, clock: tuple) -> None:
    """‏D1253 (المالك 2026-12-30: «لو اشتركت بالأسعار المباشرة هل سيتعرف عليها صقر ويستفيد منها»): يُسأل الوسيطُ مرّةً كلَّ يومٍ قبل وقت الشراء
    عن عقد SPY عند سعره: أمباشرٌ سعرُه؟ وما لم يُجب يُعاد سؤالُه في الدقيقة التالية حتى وقت الشراء."""
    from app.services.saqr_range import _today
    d, day = load(), _today(now)
    if (d.get("feed") or {}).get("day") == day or not clock[0] + timedelta(minutes=ASK_FROM) <= now < datetime.fromisoformat(MS.moment(day, FROM)):
        return
    ch = await _chain("SPY")
    rows, S = ch.get("calls") or [], ch.get("price")
    e = next((x for x in ch.get("expirations") or [] if x["t"] == ch.get("expiry")), None)
    if not rows or not S or not e:
        return
    got, _ = await BK.quotes([BM.contract_of({"symbol": "SPY", "expiry": e["date"], "strike": min((r["strike"] for r in rows), key=lambda k: abs(k - S)), "type": "call"})])
    if got:
        async with _BUSY:
            save(load() | {"feed": {"day": day, "live": got[0].get("type") == 1 and bool(got[0].get("ask"))}})


async def fresh(d: dict, c: dict, side: str, day: str, cash: float) -> str | None:
    """‏D1253 · ‏D1258: ثمنُ العقد المختار من الوسيط الذي يُنفِّذه، والأمرُ بحدّه — أو سببُ ألّا يُشترى الآن."""
    live = not lag(d, day)
    if not (q := await quote({**c, "type": side}, live)):
        return None                                                    # وما لم يصل فالمحسوبُ على سعر أصله، أو المتأخّرُ من السلسلة
    lmt = BM.tick(q[1] * (1 + OVER))
    if (wide := (q[1] - q[0]) / q[1]) > WIDE:
        return "الفارق بين الطلب والعرض واسع."
    if not (n := most(lmt, cash)):
        return "لا عقد يناسب الرصيد في جهة السوق."
    c.update(px=round(q[1], 2), raw=round(sum(q) / 2, 3), lmt=lmt, wide=round(wide, 4), n=n, live=live)
    return None


def high(d: dict, c: dict, now: datetime) -> bool:
    """‏D1249: أيردّ الوسيطُ حدَّ السعر لو أُرسل الآن؟ يقيسه على سعرٍ متأخّرٍ ربعَ ساعة ويقبل فوقه مقداراً عُرف من ردّه السابق — وسعرُ السلسلة متأخّرٌ مثلَه.
    فيُنتظر حتى يلحق، ويُجرَّب كلَّ خمس دقائق على الأكثر لئلّا يُنتظر ظنٌّ."""
    from app.services.saqr_range import _today
    late = [r for r in d["rows"] if r["date"] == _today(now) and r["bk"].get("late") and r["bk"].get("mkt")]
    if not late or BM._age(late[-1]["opened"], now) >= 300:
        return False
    b = late[-1]["bk"]
    return c["raw"] + (b["cap"] - b["mkt"]) <= c["px"]


def under(cap: float) -> float:
    """أعلى حدٍّ دون ما ردّه الوسيط، على درجة العقد."""
    t = .05 if cap > 3 else .01
    return round((math.ceil(cap / t - 1e-6) - 1) * t, 2)


async def enter(own: dict, r: dict, F: dict, there: dict, now: datetime) -> None:
    """‏D1249 (اختبارُ الأوامر 2026-12-30: ردّ الوسيطُ أمرَ الشراء «حدُّ السعر فوق 1.81 وسعرُ السوق 1.56» وسعرُ العقد وقتَها 1.94، فانتظر صقر مهلتَه كلَّها ولم يعلم):
    الردُّ يُقرأ ساعةَ يقع — فيُعاد الأمرُ بأعلى ما يقبله ما دام يبلغ ثمنَ العقد الآن، وإلا انتهى من فوره وأُعيد الاختيارُ في الدقيقة التالية. وما لم يُعرف وصولُه
    يُعدّ مرسَلاً ويُسأل عنه بعلامته، فلا يبقى شراءٌ لا يتابعه أحد. وما أُلغي في تطبيق الوسيط لا يُعاد شراؤه."""
    b = r["bk"]
    if b["state"] == "new" and BM.enabled(own) and BM._age(r["opened"], now) <= WAIT * 60:
        return await _send(own, r, now, BM.tick(float(r["ask"])))
    if b["state"] == "sent" and b["ref"] not in there and b["ref"] not in F and SEEN <= BM._age(b["sent"], now) < r["wait_min"] * 60:
        res, err = await BK.place(_want(r, b["lmt"], b["ref"]))    # العلامةُ نفسُها: يعود بحال الأمر عنده، ولا يُنشئ ثانياً
        if res is None:
            return None if str(err).startswith((BK.AWAY, BK.OFF)) else BM._err(own, r, f"تعذّر إرسالُ الشراء ({err})", now)
        if res.get("dropped"):
            if res.get("cap"):
                return await _again(own, r, now, res)
            b.update(state="skipped", why="أُلغي أمر الشراء لدى الوسيط.")
        return None
    await BM._step(own, r, F, now, None)


def _want(r: dict, lmt: float, ref: str) -> dict:
    kids = [_exit(r, x["ref"], "STP" if why == "stop" else "MKT", int(r["qty"]), x["px"], x["at"][0]) for why, x in (r["bk"].get("rest") or {}).items()]
    return {**BM.contract_of(r), "ref": ref, "side": "BUY", "qty": int(r["qty"]), "kind": "LMT", "lmt": lmt, "ttl": (int(r["wait_min"]) + 1) * 60, **({"with": kids} if kids else {})}


def _proof() -> str:
    return os.path.join(os.path.dirname(_path()), "broker_orders.json")


def joined() -> bool:
    """‏D1254: أأثبت الاختبارُ الحقيقيُّ (‏ibkr_day_test) أنّ الوسيطَ يقبل أوامرَ الخروج مع الشراء نفسِه وتعمل عنده؟ وما لم يُثبَت فكما كان: تُودَع بعد تنفيذه."""
    from app.core.state_file import load_json
    return bool((load_json(_proof()) or {}).get("with"))


def prove(on: bool, now: datetime) -> None:
    """يكتبه الاختبارُ وحدَه بنتيجته."""
    from app.core.state_file import save_json
    save_json(_proof(), {"with": on, "at": now.isoformat()})


def _join(r: dict, now: datetime) -> None:
    """‏D1254: وقفُ الخسارة والبيعُ قبل الإغلاق يُرسَلان مع الشراء ويقومان عند IBKR ساعةَ تنفيذه — فلا عقدَ بلا وقفٍ ولو انقطع الخادمُ بعد الإرسال. والوقفُ دون
    موضعه قليلاً حتى يُعرف ثمنُ التنفيذ فيُرفع إليه في أمره نفسِه."""
    b, q, cut = r["bk"], int(r["qty"]), r.get("cut") or 0
    refs = b.setdefault("refs", [])
    b["rest"], b["shut"] = {}, True
    for why, n in (("stop", cut), ("eod", True)):
        if n:
            px = r["est"] * (1 - OVER) * (1 - cut) if why == "stop" else None
            t = .05 if px and px >= 3 else .01
            refs.append([BM.ref(b["sleeve"], f"{r['id']}-s{len(refs) + 1}", "out"), why])
            b["rest"][why] = {"ref": refs[-1][0], "at": [n, q], "n": 1, "up": False, "px": px and max(t, round(math.floor(px / t + 1e-6) * t, 2)), "ok": True, "err": None, "t": now.isoformat()}


def _end(own: dict, r: dict, why: str | None, **more) -> None:
    from app.services.saqr_trader import log
    r["bk"].update(state="unfilled", why=why, **more)
    log(own, "info", f"لم يُقبل شراء {r['symbol']} {r['strike']:g}: {why}", r["symbol"])


async def _send(own: dict, r: dict, now: datetime, lmt: float) -> None:
    from app.services.saqr_trader import log
    b = r["bk"]
    b["sends"] = (b.get("sends") or 0) + 1
    ref = BM.ref(b["sleeve"], r["id"] + (f"-b{b['sends']}" if b["sends"] > 1 else ""), "in")
    b["ref"] = ref
    if joined():
        _join(r, now)
    res, err = await BK.place(_want(r, lmt, ref))
    if res is None and str(err).startswith(BK.OFF):
        return _end(own, r, "الوسيط غير متصل.")
    if res is None and not str(err).startswith(BK.AWAY):
        return BM._err(own, r, f"تعذّر إرسالُ الشراء ({err})", now)
    if res and res.get("dropped"):
        return await _again(own, r, now, res)
    b.update(state="sent", sent=now.isoformat(), lmt=lmt, err=err)
    log(own, "info", f"أُرسل شراء {r['qty']} × {r['symbol']} {r['strike']:g} بسعر محدد {lmt:.2f}.", r["symbol"])


async def _again(own: dict, r: dict, now: datetime, res: dict) -> None:
    b, cap = r["bk"], res.get("cap")
    if cap and (b.get("sends") or 0) < 2 and (px := under(cap)) >= r["est"]:
        return await _send(own, r, now, px)
    _end(own, r, "لم يقبل الوسيط سعر الشراء بعد.", late=True, cap=cap, mkt=res.get("mkt"))


def part(st: dict) -> float:
    """نصيبُ الصفقة من الرصيد: ما حدّده المالك (‏D1236)، أو حصّةُ القاعدة."""
    from app.services import broker_big as BG
    from app.services import saqr_risk as RK
    from app.services import saqr_trader as T
    n = RK.own(st)["size"]
    return n / 100 if n else BG.share(T.equity(st))


def money(st: dict, now: datetime) -> float:
    """ما يدخل الصفقةَ من رصيد محفظة صقر: نصيبُها منه، ولا يجاوز نقدَها المسوّى مع العمولة."""
    from app.services import saqr_trader as T
    from app.services.saqr_range import _today, unsettled
    return min(part(st) * T.equity(st), st["cash"] - unsettled(st, _today(now))) - T.FEE


def rule(st: dict) -> dict:
    """وقفُ الصفقة ومتحرّكُها وهدفُها ٪: ما حدّده المالك، وما لم يحدّده فالتلقائيّ."""
    from app.services import saqr_risk as RK
    c = RK.own(st)
    return {k: v if c[k] is None else c[k] for k, v in AUTO.items()}


def setup(st: dict) -> dict:
    """إعداداتُ الخروج كسوراً — ومعها هدفُ كلّ عقدٍ إن حُدّد (‏D1240)."""
    from app.services import saqr_risk as RK
    c = RK.own(st)
    own = c["legs"]
    return {**{k: v / 100 for k, v in rule(st).items()}, "half": c["trail"] is None, "legs": own and [v / 100 for v in own]}


def mine(r: dict) -> dict | None:
    """‏D1267 (المالك 2026-12-31: «والأوامر في إدارة المركز متعطلة»): أوامرُه على هذه الصفقة وحدَها بصيغة الإعدادات — وما لم يضعها فـ‏None، وتتبع الإعدادات."""
    o, fp = r.get("own"), float((r.get("bk") or {}).get("fill_px") or 0)
    if not o or not fp:
        return None
    return {"cut": (1 - o["stop"] / fp or 1e-9) if o.get("stop") else 0, "trail": o.get("trail") or 0, "aim": o["take"] / fp - 1 if o.get("take") else 0, "half": False, "legs": None}


def aims(c: dict, n: int) -> list:
    """هدفُ كلّ عقدٍ من ‏n: ما حُدّد له وحدَه، وإلا فهدفُ الصفقة — والعقدُ الواحدُ بهدفها."""
    own = (c.get("legs") or []) if n > 1 else []
    return [own[i] if i < len(own) else c.get("aim") or 0 for i in range(n)]


def risk(st: dict) -> dict:
    """‏D1236: حاسبةُ الصفقة كما في كشف المالك — مبلغُها، وما يُخسر عند الوقف، وما يُربح عند الهدف، ونصيبُ كلٍّ من الرصيد، والربحُ الذي يبدأ عنده حفظُه، وما اختاره التلقائيّ."""
    from app.services import broker_big as BG
    from app.services import saqr_risk as RK
    from app.services import saqr_trader as T
    eq, c, own = T.equity(st), rule(st), RK.own(st)
    x = min(part(st) * eq, CAP)
    p = next((p for p in st["positions"] if p.get("day")), {})
    n = p.get("n") or own["lots"] or 1                       # عقودُ المفتوح، أو ما حدّده المالك للقادم
    px = round(x / 100 / n, 2)                                         # ثمنُ العقد الذي يسعه المبلغ
    each = aims({**c, "legs": own["legs"]}, n)
    lose, win = x * (c["cut"] or 100) / 100, x * sum(each) / n / 100 or None
    pct = lambda v: round(100 * v / eq, 1) if eq > 0 else None         # noqa: E731
    return {"amount": round(x, 2), "size": pct(x), "loss": round(lose, 2), "loss_pct": pct(lose), "gain": win and round(win, 2), "gain_pct": win and pct(win),
            "keep": math.ceil(100 * arm(px, c["trail"] / 100) / px - 100) if c["trail"] and px else None,
            "legs": [[i, each[i - 1]] for i in ([i for i, _ in p["legs"]] if p.get("legs") else range(1, n + 1))] if n > 1 else None, "auto": {"size": round(100 * BG.share(eq)), "cut": AUTO["cut"], "trail": AUTO["trail"]}}


async def decide(d: dict, st: dict, m: dict, now: datetime, clock: tuple | None) -> tuple[str | None, dict | None] | None:
    """(سببُ الامتناع، الصفّ) — أو ‏None: لا جهةَ بعدُ أو لا شراءَ أصلاً."""
    from app.services import saqr_risk as RK
    from app.services import saqr_trader as T
    from app.services.econ_calendar import raw_week, shape
    from app.services.saqr_range import _today
    from app.services.saqr_rebound import _next_day
    if why_not(d, st, now, clock):
        return None
    late = lag(d, _today(now))
    at, all_ = now - late, m
    if late:
        m = MS.past(m, at)
    if not (side := MS.ready(m, at, FROM, TO)):
        return (LATER, None) if ripe(all_, now, late) else None
    try:
        ev = T.event_block(shape(await raw_week(), impacts=("High",)), at)
    except Exception:                                                  # noqa: BLE001 — التقويمُ لم يصل: لا يمنع
        ev = None
    if ev:
        return f"خبر اقتصادي مؤثر قريب: {ev.get('title')}. ينتظر صقر مروره.", None
    day = _today(now)
    want = RK.own(st)["lots"]                                        # ‏D1233: عددُ المالك، أو ‏None فيحدّده صقر
    c, seen = await pick(side, day, _next_day(date.fromisoformat(day), 1).isoformat(), money(st, now), want or 1, at if late else None)
    if not c:
        return ("لا عقد يناسب الرصيد في جهة السوق." if seen else UNREAD), None
    if no := await fresh(d, c, side, day, money(st, now)):
        return no, None
    if high(d, c, now):
        return "لم يقبل الوسيط سعر الشراء بعد.", None
    r = m["rows"][-1]
    n = 1 + sum(x["date"] == day for x in d["rows"])
    return None, {"id": f"{day}-{c['symbol']}" + (f"-{n}" if n > 1 else ""), "date": day, "at": now.isoformat(), "contract": c["contract"], "symbol": c["symbol"], "type": side, "strike": c["strike"], "expiry": c["expiry"], "t": c["t"], "S": c["S"],
                  "from": c["from"], "prem": c.get("prem"), "seen": c.get("seen"), "since": m["since"], "side": [r[1], r[2], r[3], r[4]], "est": c["px"], "wide": c["wide"], "delta": c["delta"], "qty": min(c["n"], want or MOST), "want": want, "ask": c["lmt"],
                  "take_x": 0, "stop_x": 0.0, **setup(st), "steps": True, "live": bool(c.get("live")), "late": bool(late), "leave": day, "gat": AT, "last_min": LAST, "wait_min": WAIT, "opened": now.isoformat(), "bk": {"sleeve": KEY, "state": "new"}}


# ══ الخروج ══

def floor(fp: float, hi: float, trail: float, half: bool = False) -> float | None:
    """الوقفُ المتحرّك: دون أعلى طلبٍ بلغه بـ‏trail — أو ‏None ما لم يغطِّ ثمنَ الشراء وعمولتَه. و‏half: لا يقلّ عن نصف الربح متى بلغ خُمسَ الثمن."""
    x = max(hi * (1 - trail), step_up(fp, hi) if half else 0)
    return x if trail and x >= fp + COVER - 1e-9 else None


def step_up(fp: float, hi: float) -> float:
    return fp + HALF[1] * (hi - fp) if hi >= fp * (1 + HALF[0]) - 1e-9 else 0.0


def arm(fp: float, trail: float) -> float | None:
    """السعرُ الذي يبدأ عنده الوقفُ المتحرّك."""
    return math.ceil(100 * (fp + COVER) / (1 - trail) - 1e-6) / 100 if trail else None


def top(r: dict) -> float:
    """أعلى سعرٍ يُقاس منه المتحرّك: منذ الشراء، ولمتحرّك المالك منذ وضعه (‏D1267) — كما يفعل الوسيط، فلا يبيع من قمّةٍ مضت."""
    b = r["bk"]
    return b.get("own_hi" if r.get("own") else "hi") or 0


def line(r: dict) -> float | None:
    """الوقفُ المتحرّكُ لهذه الصفقة الآن — وما وضعه المالكُ بنفسه (‏D1267) يعمل من ساعته ولو لم يغطِّ الثمن."""
    t = r.get("trail") or 0
    return top(r) * (1 - t) or None if r.get("own") and t else floor(float(r["bk"]["fill_px"]), r["bk"].get("hi") or 0, t, r.get("half"))


def left(r: dict) -> list[int]:
    """عقودُ الصفقة التي لم تُبع بهدفها — بأرقامها من صفر."""
    b = r["bk"]
    gone = {i for x in b.get("parts") or [] for i in x["who"]}
    return [i for i in range(int(b.get("fill_qty") or r.get("qty") or 1)) if i not in gone]


def reach(r: dict, bid: float) -> list[int]:
    """وما بلغ هدفَه منها."""
    g = aims(r, int(r["bk"].get("fill_qty") or r.get("qty") or 1))
    return [i for i in left(r) if g[i] and bid >= float(r["bk"]["fill_px"]) * (1 + g[i]) - 1e-9]


async def price(r: dict) -> tuple[float, float, float] | None:
    """(الطلب، العرض، الميل) للعقد: من الوسيط الذي يُنفِّذه — مباشراً (‏D1253) أو متأخّراً (‏D1258) — وإلا أو إن لم يصل فعلى سعر أصله، أو المتأخّرُ من السلسلة."""
    if (r.get("live") or r.get("late")) and (q := await quote(r, not r.get("late"))):
        return *q, r.get("delta") or 0.0
    ch = await _chain(r["symbol"], r["t"])
    row = next((x for x in ch.get("calls" if r["type"] == "call" else "puts") or [] if x["contract"] == r["contract"]), None)
    return at_spot(ch, row, 1 if r["type"] == "call" else -1, bool(r.get("late"))) if row else None


def leave(r: dict, bid: float | None, now: datetime, last: bool, held: tuple = ()) -> str | None:
    """سببُ البيع الآن — أو ‏None: أمرُ المالك، ثمّ آخرُ وقته، ثمّ الهدفُ والوقفُ كما في الإعدادات الآن (‏D1236 · ‏D1239)، ثمّ الربحُ المحفوظ، ثمّ انقلابُ الجهة."""
    b = r["bk"]
    if bid:
        b.update(bid=round(bid, 4), marked=now.isoformat(), hi=max(b.get("hi") or 0.0, bid))
        if r.get("own"):
            b["own_hi"] = max(b.get("own_hi") or 0.0, bid)
        b["lock"] = line(r)
    if b.get("ask"):
        return b["ask"]
    if last:
        return "eod"
    why = "lmt" if bid and b.get("ask_px") and bid >= b["ask_px"] else "take" if bid and (due := reach(r, bid)) and due == left(r) else None      # وما بلغه بعضُها يُباع وحدَه (‏part)
    why = why or ("stop" if bid and r.get("cut") and bid <= float(b["fill_px"]) * (1 - r["cut"]) + 1e-9 else "lock" if bid and b.get("lock") and bid <= b["lock"] else None)
    if not why:
        b.update(under=0, under_t=None)
    elif not b.get("under_t") or BM._age(b["under_t"], now) >= 40:     # دقيقةً دقيقة: وأمرُ المالك يُراجعها بينها (‏hurry) فلا تُعدّ مرّتين
        b.update(under=(b.get("under") or 0) + 1, under_t=now.isoformat())
    if why and (why not in held or b["under"] >= GRACE):               # ‏D1238: ما حُفظ أمرُه لدى IBKR تبيعه هي بالسعر الحيّ، فإن لم تفعل في ثلاث دقائق باعه صقر
        return why
    at = now - (LAG if r.get("late") else timedelta(0))
    return "flip" if MS.against(MS.past(MS.load(), at) if r.get("late") else MS.load(), r["type"], at) else None


async def mind(r: dict, now: datetime, last: bool, there: dict) -> None:
    """من ‏broker_hunt كلَّ دقيقةٍ وهو مفتوح: يُقرأ ثمنُه الآن ويُباع إن وجب، وإلا حُفظ وقفاه لدى IBKR."""
    q, b = await price(r), r["bk"]
    if why := leave(r, q and q[0], now, last, _held(r, there)):
        b.update(out=why, kept=None)
        return await HU._sell(r, b.get("bid"), now)
    if b["state"] == "exits":                                          # وما لم يُودَع بيعُه المؤجَّل فعلى مراقبة صقر
        if q and (due := reach(r, q[0])) and due != left(r):
            await part_out(r, due, now)
        if await rest(r, there, now) and (snap := (await BK.snapshot())[0]):      # تغيّر شيءٌ لدى IBKR: يُقرأ ما عندها الآن، لا ما كان قبل الدقيقة
            there = {o.get("ref"): o for o in snap.get("orders") or []}
        b["held"] = held(r, there)
        b["kept"] = kept(r, there)


async def part_out(r: dict, who: list[int], now: datetime) -> None:
    """‏D1240: تُباع العقودُ التي بلغت هدفَها، ويُعاد إيداعُ وقفَي الباقي وبيعِه المؤجَّل بعدده (‏rest)."""
    b = r["bk"]
    if (b.get("miss") or 0) >= SENDS:
        return
    await HU.clear(r)
    b.update(rest={}, shut=True)
    ref, res, err = await HU._out(r, len(who), now)
    if res is None:
        b.update(miss=(b.get("miss") or 0) + 1, err=err)
        return
    b.setdefault("parts", []).append({"ref": ref, "who": who, "at": now.isoformat()})


def parts(r: dict, F: dict, there: dict, now: datetime) -> None:
    """ما نُفّذ من بيع بعضها بسعره وعمولته — وما سقط أمرُه قبل تنفيذه يعود عقدُه إلى الصفقة."""
    b = r["bk"]
    for x in [x for x in b.get("parts") or [] if not x.get("px")]:
        f = F.get(x["ref"])
        got = int(f["qty"]) if f else 0
        if got < len(x["who"]):
            if x["ref"] in there or BM._age(x["at"], now) < BM.AGAIN_S:
                continue
            x["who"] = x["who"][:got]
        if got:
            x.update(px=f["px"], fee=round(f["fee"], 2), done=now.isoformat())
        else:
            b["parts"].remove(x)


# ‏D1238 (المالك 2026-12-30: «هل الوسيط جاهز لتنفيذ الوقف المتحرك كما نريده نحن؟»): الوقفُ أمرٌ محفوظٌ لدى IBKR يعمل ولو توقّف الخادم — وقفُ الخسارة من لحظة الشراء، والمتحرّكُ متى غطّى الربحُ ثمنَ الشراء وعمولتَه
GRACE, SENDS, RAISE, DROP, NOES = 3, 3, 1.01, 45, 2                                       # ويُرفع الوقفُ متى علا 1٪


def _held(r: dict, there: dict) -> tuple:
    """أيُّ السببين محفوظٌ أمرُه لدى IBKR: وقفُ الخسارة، والربحُ متى كان الوقفُ المرفوعُ أو المتحرّكُ عند سعره."""
    b = r["bk"]
    x = {k: v for k, v in (b.get("rest") or {}).items() if v["ref"] in there}
    at = max(x["stop"].get("px") or 0 if "stop" in x else 0, top(r) * (1 - (r.get("trail") or 0)) if "lock" in x else 0)
    return *(("stop",) if "stop" in x else ()), *(("lock",) if at and at * RAISE + .05 >= (b.get("lock") or 0) else ()), *(("take", "lmt") if "take" in x else ())


LIVE = ("PreSubmitted", "Submitted")


def held(r: dict, live: dict) -> dict:
    """‏D1267 (المالك: «أوامر الخروج… لا تتحدث مع حركة السعر»): ما يقوم لدى IBKR الآن لعقودها كلِّها كما هو عندها: أعلى وقفٍ، وسعرُ البيع المحدَّد، والبيعُ قبل الإغلاق."""
    b, n = r["bk"], len(left(r))
    on = [o for ref in HU.exits(r) if (o := live.get(ref)) and o.get("status") in LIVE and int(o.get("qty") or 0) >= n]
    of = lambda *k: [o for o in on if o.get("type") in k]             # noqa: E731
    return {"stop": max((o.get("stop") or 0 for o in of("STP", "TRAIL")), default=0) or None, "take": max((o.get("lmt") or 0 for o in of("LMT")), default=0) or None, "eod": bool(of("MKT"))}


def kept(r: dict, live: dict) -> float | None:
    """‏D1244 (المالك 2026-12-30: «أريده عندما تظهر كلمة محفوظ أن يكون صادقاً»): سعرُ البيع القائم لدى IBKR الآن فوق كلفة الصفقة ولعقودها كلِّها — من أمرها
    عندها بحاله وسعره، لا ممّا أُرسل ولا ممّا يتابعه صقر. وإلا ‏None."""
    top = held(r, live)["stop"] or 0
    return top if top >= float(r["bk"]["fill_px"]) + COVER - 1e-9 else None


def way(b: dict, F: dict) -> str:
    """سببُ خروجها: ما قرّره صقر، أو الوقفُ الذي نفّذته IBKR."""
    return b.get("out") or next((why for ref, why in b.get("refs") or [] if F.get(ref)), "eod")


async def rest(r: dict, there: dict | None = None, now: datetime | None = None) -> bool:
    """يُودَع وقفا الصفقة لدى IBKR كما إعدادُهما وعددُ عقودها الآن، ومعهما بيعُ آخر اليوم. وما رفضته البوّابةُ يُعاد ثلاثاً، ثمّ يتولّاه صقر كلَّ دقيقة.
    ‏D1252 (اختبارُ الأوامر 2026-12-30): إلغاءُ أمرٍ من مجموعةٍ يُلغي عند IBKR كلَّ ما فيها — رُفع الوقفُ فسقط البيعُ قبل الإغلاق، وتغيّر الإعدادُ فسقط الوقفُ الجديد. فالوقفُ يُرفع
    في أمره نفسِه بلا إلغاء، وما تغيّر سواه تُلغى له المجموعةُ كلُّها وتُودَع من جديدٍ بعلاماتٍ جديدة: الوقفان ثمّ بيعُ آخر اليوم."""
    b, q, at = r["bk"], len(left(r)), now or datetime.now().astimezone()
    live, refs, tx = b.setdefault("rest", {}), b.setdefault("refs", []), BM.ref(b["sleeve"], r["id"], "tx")
    for why, x in [] if there is None else live.items():               # ‏D1245: قبله الوسيطُ ثمّ لم يعد عنده (أسقطه، أو أُلغي في تطبيقه) — يُودَع من جديد، ثلاثاً على الأكثر، ثمّ يتولّاه صقر
        if o := there.get(x["ref"]):
            x["px"] = o.get("stop") or x["px"] if why == "stop" else x["px"]
        elif x["ok"] and BM._age(x["t"], at) >= DROP:
            b["drops"] = (b.get("drops") or 0) + 1
            x.update(ok=False, n=SENDS if b["drops"] > SENDS else 0, ref=None)
    if there is not None and not b.get("shut") and tx not in there and b.get("filled") and BM._age(b["filled"], at) >= DROP:
        b["shut"] = True                                                # وكذلك البيعُ المودَعُ ساعةَ الشراء
    fp, sent = float(b["fill_px"]), False
    trail = line({**r, "half": False})
    up = max(step_up(fp, b.get("hi") or 0) if r.get("half") else 0, trail or 0)      # ‏D1242: ونصفُ الربح يحفظه وقفٌ يُرفع كلّما ارتفع. ‏D1267: ويُرفع مع المتحرّك أيضاً — فما يُعرض سعرُ أمرٍ قائمٍ يتبع السعر، لا سعرُ ساعةِ إيداعه
    way_ = (1 if r.get("half") else 2) + (r.get("trail") or 0)              # قاعدةُ المرفوع: يُبدَّل متى تغيّرت نسبةُ المتحرّك أو أُلغي حفظُ النصف
    g = aims(r, int(b.get("fill_qty") or r.get("qty") or 1))
    goal = {g[i] for i in left(r)}                                        # ‏D1267: والهدفُ الواحدُ أو سعرُ المالك بيعٌ محدَّدٌ لدى IBKR ينفَّذ ساعةَ بلوغه
    take = b.get("ask_px") or (fp * (1 + min(goal)) if len(goal) == 1 and min(goal) else None)
    plan = []
    for why, kind, n, px in (("stop", "STP", way_ if up else r.get("cut"), up or fp * (1 - (r.get("cut") or 0))), ("lock", "TRAIL", r.get("trail"), trail), ("take", "LMT", take and round(take, 4), take), ("eod", "MKT", b.get("shut"), None)):
        x = live.get(why)
        if x and x.get("up") and x["at"] == [way_, q]:                    # المرفوعُ لا يُخفض، ولا يُبدَّل بأقلَّ من ‏RAISE
            n, px = way_, px if px > x["px"] * RAISE else x["px"]
        if px:
            px = step_of(px, kind == "LMT")
        plan.append((why, kind, n, px))
    _, _, n, px = plan[0]
    x = live.get("stop")
    lift = bool(x and x["ok"] and n and x["at"][1] == q and px > x["px"])
    if any((y := live.get(why)) and y["at"] != [m, q] and not (why == "stop" and lift) for why, _, m, _ in plan):      # تغيّر سواه: تُبدَّل المجموعةُ كلُّها — ولا يُرفع قبلها أمرٌ سيُلغى
        await HU.clear(r)
        live.clear()
        b["shut"] = True
        plan = [(why, kind, True if why == "eod" else n, px) for why, kind, n, px in plan]
    elif lift:
        sent = True
        res, err = await BK.place(_exit(r, x["ref"], "STP", q, px, n))
        if res is None or res.get("dropped"):
            x["err"] = err                                              # بقي على سعره قبله — ويُعاد في الدقيقة التالية
            x["no"] = (x.get("no") or 0) + (not str(err).startswith((BK.AWAY, BK.OFF)))
            x["at"] = [n, q] if x["no"] < NOES else [None, 0]               # ‏D1266: وما ردّه الوسيطُ مرّتين تُودَع مجموعتُه من جديدٍ بسعرها الآن
        else:
            x.update(px=px, at=[n, q], up=bool(up), err=None, no=0, t=at.isoformat())
            refs[next(i for i, v in enumerate(refs) if v[0] == x["ref"])][1] = "lock" if up else "stop"
    for why, kind, n, px in plan:
        x = live.get(why)
        if not n or not q or (kind != "MKT" and not px) or (x and (x["ok"] or x["n"] >= SENDS)):
            continue
        if not x:
            x = live[why] = {"ref": None, "at": [n, q], "n": 0, "up": why == "stop" and bool(up)}
        if not x["ref"]:
            x["ref"] = BM.ref(b["sleeve"], f"{r['id']}-s{len(refs) + 1}", "out")
            refs.append([x["ref"], "lock" if x["up"] else "lmt" if why == "take" and b.get("ask_px") else why])
        res, err = await BK.place(_exit(r, x["ref"], kind, q, px, n))
        shut = bool(res and res.get("dropped"))                         # ‏D1256: ردّه الوسيطُ — فلا يُقال «محفوظ»، ويُعاد بعلامةٍ جديدة
        x.update(n=x["n"] + 1, px=px, ok=res is not None and not shut, err=err, t=at.isoformat(), **({"ref": None} if shut else {}))
        sent = True
    return sent


def step_of(px: float, up: bool = False) -> float:
    """السعرُ على درجة العقد: الوقفُ دونه، والبيعُ المحدَّدُ فوقه."""
    t = .05 if px >= 3 else .01
    return round((math.ceil(px / t - 1e-6) if up else math.floor(px / t + 1e-6)) * t, 2)


def _exit(r: dict, ref: str, kind: str, q: int, px: float | None, n: float) -> dict:
    how = {"gat": BM.gat_of(r["leave"], r["gat"]), "tif": "GTC"} if kind == "MKT" else {"lmt": px} if kind == "LMT" else {"stop": px} | ({"pct": round(100 * n, 2)} if kind == "TRAIL" else {})
    return {**BM.contract_of(r), "ref": ref, "side": "SELL", "qty": q, "kind": kind, "oca": BM.ref(r["bk"]["sleeve"], r["id"], "x"), **how}


def tune(d: dict, st: dict) -> bool:
    """‏D1239 (المالك 2026-12-30: «ماذا لو أردت التعديل على الخروج والإعدادات هل تتزامن»): الصفقةُ المفتوحة تتبع إعداداتِ الخروج الآن — ويعود بـTrue إن تغيّر شيء."""
    want, hit = setup(st), False
    for r in d["rows"][-3:]:
        to = mine(r) or want
        if r.get("steps") and r["bk"]["state"] in ("new", "sent", "open", "exits", "open-noexit") and any(r.get(k) != v for k, v in to.items()):
            r.update(to)
            hit = True
    return hit


def shown(st: dict) -> None:
    """وبطاقتُها كذلك ساعةَ يُحفظ الإعداد."""
    c = setup(st)
    for p in st["positions"]:
        if p.get("day") and not p.get("own"):
            fp = float(p["entry_px"])
            p.update(kept=None, cut=c["cut"], arm=arm(fp, c["trail"]), lock=floor(fp, p.get("peak") or 0, c["trail"], c["half"]), **face(c, p.get("n") or p["qty"], [i - 1 for i, _ in p["legs"]] if p.get("legs") else None))


def face(c: dict, n: int, who: list[int] | None = None) -> dict:
    """هدفُ ما بقي من العقود على بطاقتها: واحداً متى اتّفقت، وإلا فلكلّ عقدٍ برقمه."""
    g = aims(c, n)
    own = [[i + 1, g[i]] for i in (range(n) if who is None else who)]
    return {"n": n, "aim": own[0][1] if len({a for _, a in own}) == 1 else None, "legs": own if n > 1 else None}


def _face(r: dict) -> dict:
    return face(r, int(r["bk"].get("fill_qty") or r["qty"]), left(r)) | {"arm": arm(float(r["bk"]["fill_px"]), r.get("trail") or 0)}


def carve(st: dict, p: dict, k: int) -> dict:
    """‏D1240: ما بِيع وحدَه من عقود الصفقة — مركزٌ بنصيبه من كلفتها وعمولتها، والباقي في مركزه."""
    n = p["qty"]
    q = {**p, "id": f"{p['id']}-{n}", "qty": k, "cost": round(p["cost"] * k / n, 2), "fee_in": round(p["fee_in"] * k / n, 2)}
    p.update(qty=n - k, cost=round(p["cost"] - q["cost"], 2), fee_in=round(p["fee_in"] - q["fee_in"], 2))
    for x in (q, p):
        x["bk"] = {**x["bk"], "fill_qty": x["qty"], "fee_in": x["fee_in"]}
    st["positions"].append(q)
    return q


def _wrote(st: dict, id_: str) -> bool:
    """أكُتب إغلاقُ الصفقة كلِّها؟"""
    return any(c.get("day") == id_ and not c.get("leg") for c in st["closed"][:60])


# ══ محفظةُ صقر تكتب ما نُفّذ ══

FILLED = {"open", "exits", "open-noexit", "closing", "closed"}


def _since(st: dict, d: dict) -> list[dict]:
    """صفقاتُ هذه المحفظة: ما قبل بدايتها لمحفظةٍ سبقتها."""
    t = datetime.fromisoformat(st["started"])
    return [r for r in d["rows"][-5:] if datetime.fromisoformat(r["opened"]) >= t]


def post(st: dict, d: dict) -> list[str]:
    """ما نُفّذ عند IBKR يُكتب في محفظة صقر بسعره وعمولته ووقته — مرّةً واحدة، والمفتوحُ بثمنه الآن."""
    from app.services import saqr_trader as T
    said = []
    for r in _since(st, d):
        b = r["bk"]
        p = next((p for p in st["positions"] if p.get("day") == r["id"]), None)
        done = _wrote(st, r["id"])
        if not p and not done and b["state"] in FILLED and b.get("fill_px"):
            p = T.buy(st, {k: r.get(k) for k in ("contract", "symbol", "type", "strike", "expiry", "t", "delta")} | {"stop": 0.0, "take_x": None, "bid": b.get("bid") or b["fill_px"], "ask": r["est"], "price": r["S"]},
                      int(b["fill_qty"]), reason(r), src="fwd", px=float(b["fill_px"]), fee=float(b.get("fee_in") or 0), at=b.get("filled"))
            p.update(auto=True, fwd=True, managed=True, day=r["id"], cut=r.get("cut"), **face(r, int(b["fill_qty"])), bk={"sleeve": "main", "state": "held", "fill_px": b["fill_px"], "fill_qty": b["fill_qty"], "fee_in": b.get("fee_in")})
            T._roll_day(st, T._now())
            st["day"]["new"] = (st["day"].get("new") or 0) + 1
            said.append(f"المضاربة اليومية: شراء {T._title(p)} بسعر {p['entry_px']:.2f} بتنفيذ الحساب التجريبي. العدد: {count(p['qty'])}.")
            T.log(st, "buy", said[-1], p["symbol"])
        if not p:
            continue
        px, h = b.get("kept"), b.get("held") or {}
        p["kept"] = px and {"px": px, "pl": round(100 * px * p["qty"] - T.FEE * p["qty"] - p["cost"], 2)}
        p.update(own=r.get("own"), held=h or None, stop=h.get("stop") or 0.0, tp_px=h.get("take"), selling=b["state"] == "closing" or bool(b.get("ask")))      # ‏D1267: ما يقوم لدى IBKR الآن — على البطاقة وفي الرسم
        if b.get("bid"):
            p.update(bid=b["bid"], marked=b.get("marked"), peak=max(p.get("peak") or 0, b.get("hi") or 0), lock=b.get("lock"))
        if r.get("steps") and b["state"] != "closed":
            p.update(cut=r.get("cut"), **_face(r), why=reason(r))
        for x in b.get("parts") or []:
            if x.get("px") and not any(c.get("leg") == x["ref"] for c in st["closed"][:60]):
                q = carve(st, p, len(x["who"]))
                q.update(leg=x["ref"])
                c = T.sell(st, q["id"], float(x["px"]), x.get("why") or "take", fee=float(x["fee"]), at=x["done"])
                c["bk"].update(state="closed", exit_px=c["exit_px"], fee_out=x["fee"], pl=c["pl"], closed=c["closed"])
                said.append(f"المضاربة اليومية: بيع {T._title(c)} بسعر {c['exit_px']:.2f}. العدد: {count(c['qty'])}. {T.REASON_AR[x.get('why') or 'take']}. النتيجة {c['pl']:+,.2f} دولار ({c['pl_pct']:+.1f}%).")
                T.log(st, "sell", said[-1], c["symbol"])
        lost = b["state"] == "error"                                   # خرج ولم يصل خبرُ سعره: يُغلق بآخر طلبٍ مقروء ويُقال ذلك
        if b["state"] != "closed" and not lost:
            continue
        why = b.get("out") or "eod"
        note = "لم يصل خبر تنفيذ البيع، والسعر آخر طلب مقروء." if lost else ""
        px, fee = b.get("tail") or (b.get("exit_px"), b.get("fee_out"))        # سعرُ ما بقي منها بعد ما بِيع بهدفه
        c = T.sell(st, p["id"], float(px if not lost else p.get("bid") or 0), why, note, fee=float(fee or 0), at=b.get("closed"))
        c["bk"].update(state="error" if lost else "closed", exit_px=c["exit_px"], fee_out=fee, pl=c["pl"], closed=c["closed"])
        said.append(f"المضاربة اليومية: بيع {T._title(c)} بسعر {c['exit_px']:.2f}. {note or T.REASON_AR[why] + '.'} النتيجة {c['pl']:+,.2f} دولار ({c['pl_pct']:+.1f}%).")
        T.log(st, "sell", said[-1], c["symbol"])
    return said


def reason(r: dict) -> list[str]:
    up, n, spy, qqq = r["side"]
    k = up if r["type"] == "call" else n - up
    out = [f"جهة السوق {'شراء' if r['type'] == 'call' else 'بيع'} منذ {r['since']} بتوقيت نيويورك: قراءات SPY وQQQ العشر متفقة، ومعها {k} من {n} شركة."]
    if r["from"] == "radar":
        out.append(f"من تنبيهات الراصد بقيمة {(r.get('prem') or 0) / 1e6:.1f} مليون دولار.")
    if r.get("want") and int(r["bk"].get("fill_qty") or r["qty"]) < r["want"]:
        out.append(f"العدد المحدد في الإعدادات: {count(r['want'])}. والمشترى: {count(int(r['bk'].get('fill_qty') or r['qty']))}، بما اتسع له الرصيد ونُفّذ.")
    if r.get("own"):
        return [*out, f"أوامرك: {told(r['own'])}.", "وتُباع متى انقلبت الجهة، وإلا قبل الإغلاق بعشر دقائق."]
    g = aims(r, int(r["bk"].get("fill_qty") or r["qty"]))
    got = [f"{name} {r[k]:.0%}{of}" for k, name, of in (("cut", "وقف الخسارة", " من سعر الشراء"), ("trail", "الوقف المتحرك", " دون أعلى سعر")) if r.get(k)]
    if r.get("half") and r.get("trail"):
        got.append(f"رفع الوقف إلى نصف الربح متى بلغ {HALF[0]:.0%}")
    if any(g):
        got.append(f"الهدف {g[0]:.0%}" if len(set(g)) == 1 else "هدف كل عقد " + " ثم ".join(f"{a:.0%}" if a else "مفتوح" for a in g))
    if got:
        out.append("، و".join(got) + ".")
    return [*out, "الخروج في يومه: عند أحدها، أو متى انقلبت الجهة، وإلا قبل الإغلاق بعشر دقائق." if got else "الخروج في يومه: متى انقلبت الجهة، وإلا قبل الإغلاق بعشر دقائق."]


def _open(d: dict, p: dict) -> dict | None:
    return next((r for r in d["rows"] if r["id"] == p.get("day") and r["bk"]["state"] in ("open", "exits", "open-noexit")), None)


async def ask_out(p: dict, why: str | None, px: float | None = None) -> bool:
    """أمرُ المالك بإغلاق صفقة اليوم — الآن (‏why) أو متى بلغ العقدُ ‏px، وبلاهما يُلغى سعرُه: يُرسَل إلى IBKR من فوره (‏hurry) ثمّ يُكتب بسعره."""
    async with _BUSY:
        d = load()
        r = _open(d, p)
        if not r:
            return False
        r["bk"].update({"ask": why} if why else {"ask_px": px})
        save(d)
        return True


async def ask_orders(p: dict, take: float | None, stop: float | None, trail: float | None) -> str:
    """‏D1267: أوامرُ المالك على الصفقة المفتوحة — هدفٌ بسعره، ووقفٌ بسعره أو متحرّكٌ بنسبته — تحلّ محلَّ إعدادات الخروج لها وحدَها، وبلا أمرٍ تعود إليها. ويعود بوصفها."""
    from app.services import saqr_trader as T
    bid = p.get("bid") or p["entry_px"]
    take, stop = take and step_of(take, True), stop and step_of(stop)
    if take and take <= bid:
        raise ValueError(f"سعر الهدف {take:.2f} دون السعر الآن {bid:.2f}. وللبيع الآن: «إغلاق».")
    if stop and stop >= bid:
        raise ValueError(f"سعر الوقف {stop:.2f} فوق السعر الآن {bid:.2f}. وللبيع الآن: «إغلاق».")
    if trail and not SPAN["trail"][0] <= trail <= SPAN["trail"][1]:
        raise ValueError(f"نسبة الوقف المتحرك بين {SPAN['trail'][0]}% و{SPAN['trail'][1]}%.")
    async with _BUSY:
        d = load()
        r = _open(d, p)
        if not r:
            raise ValueError("بيع هذه الصفقة قيد التنفيذ.")
        r["own"] = {"take": take, "stop": stop, "trail": trail and trail / 100} if take or stop or trail else None
        r.update(mine(r) or setup(T.load("us")))
        b = r["bk"]
        b["own_hi"] = bid if r["own"] else None
        b["lock"] = line(r) if b.get("hi") else None
        if take:
            b["ask_px"] = p["close_px"] = None
        save(d)
        p.update(own=r["own"], cut=r["cut"], lock=b["lock"], kept=None, held=None, stop=0.0, tp_px=None, why=reason(r), **_face(r))
    return told(r["own"]) or "تعود إلى إعدادات الخروج"


def told(o: dict | None) -> str:
    return "، ".join(x for x in (o.get("take") and f"الهدف {o['take']:.2f}", o.get("stop") and f"الوقف {o['stop']:.2f}", o.get("trail") and f"الوقف المتحرك {o['trail']:.0%} دون أعلى سعر") if x) if o else ""


_soon: set = set()


def soon() -> None:
    """بعد أمرِ المالك: لا يُنتظر أوّلُ الدقيقة."""
    t = asyncio.create_task(hurry())
    _soon.add(t)
    t.add_done_callback(_soon.discard)


async def hurry(waits: tuple = (0, 3, 6, 12)) -> None:
    """‏D1267 (قِيس 2026-12-31: ضغط المالكُ «إغلاق» والعقدُ 2.85 فانتظر دورةَ الدقيقة وبِيع بـ‏2.77): يُرسَل أمرُه إلى IBKR ويُسأل عنه حتى يُنفَّذ أو تقوم أوامرُه، ثمّ يُكتب."""
    for w in waits:
        await asyncio.sleep(w)
        try:
            await HU.follow(load, save, _BUSY)
            await write()
        except Exception as e:                                         # noqa: BLE001 — والدقيقةُ التاليةُ تُكمله
            logger.warning("المضاربة اليومية: {}", type(e).__name__)
        if not HU._live_rows(load()):
            return


async def write() -> None:
    """ما نُفّذ عند IBKR يُكتب في محفظة صقر."""
    from app.services import saqr_trader as T
    d, st = load(), T.load("us")
    if d["rows"] and pending(st, d):
        async with T._LOCK:
            st = T.load("us")
            if post(st, load()):
                T._point(st)
            T.save(st)


# ══ الدقيقة ══

async def step(now: datetime | None = None) -> None:
    """كلَّ دقيقةٍ والسوقُ مفتوح: تُقرأ جهةُ السوق، ويُتابَع عقدُ اليوم، ويُشترى إن ظهرت جهتُه، ثمّ يُكتب في محفظة صقر ما نُفّذ."""
    from app.services import saqr_trader as T
    from app.services.saqr_range import _today
    now = now or T._now()
    clock = T.us_clock(now)
    after = timedelta(hours=LATE) if HU._live_rows(load()) else timedelta(minutes=5)
    if not clock or not clock[0] <= now < clock[1] + after:
        return
    m = await MS.tick(now, clock)
    await feed(now, clock)
    async with _BUSY:
        if HU._live_rows(d := load()) and tune(d, T.load("us")):
            save(d)
    await HU.follow(load, save, _BUSY, now, after)
    st = T.load("us")
    if (got := await decide(load(), st, m, now, clock)) is not None:
        async with _BUSY:
            d = load()
            row = got[1]
            d.update(why=got[0], at=_today(now))
            if row:
                row["opened"] = T._now().isoformat()
                d["rows"].append(row)
            save(d)
        if got[1]:
            await HU.follow(load, save, _BUSY)
    await write()


def pending(st: dict, d: dict) -> bool:
    """ألِمحفظة صقر ما تكتبه؟ عقدٌ مفتوحٌ فيها، أو تنفيذٌ لم يُكتب."""
    return any(p.get("day") for p in st["positions"]) or any(r["bk"]["state"] in FILLED and r["bk"].get("fill_px") and not _wrote(st, r["id"]) for r in _since(st, d))


def view(now: datetime) -> dict:
    """للوحة صقر: حالُ يومه — ما يمنع شراءَه، أو أمرُه القائم."""
    from app.services.saqr_range import _today
    d, day = load(), _today(now)
    r = d["rows"][-1] if d["rows"] and d["rows"][-1]["date"] == day else None
    hour = lambda hm: (datetime.fromisoformat(MS.moment(day, hm)) + lag(d, day)).isoformat()      # noqa: E731
    why = d["why"] if d.get("at") == day and not r else None
    t = ripe(MS.load(), now, lag(d, day)) if why == LATER else None
    return {"why": why, "from": hour(FROM), "to": hour(TO), "buy": (t + lag(d, day)).isoformat() if t else None,
            "row": r and {**{k: r[k] for k in ("contract", "symbol", "type", "strike", "expiry", "ask", "qty")}, "state": r["bk"]["state"], "err": r["bk"].get("err")}}

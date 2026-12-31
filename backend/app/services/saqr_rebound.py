"""‏D1098 — «مسارُ الارتداد» لصقر الأمريكيّ: يشتري الهبوطَ الحادّ ويبيع عند ارتداده — بأسهمٍ صحيحة وأوامرَ في مزاد الإغلاق، ويعمل من 200$.

المالك 2026-12-21: «بصراحة أنا رجلٌ عمليّ، أريد أن أرى المحفظةَ خضراء… بلا فلسفة» ثمّ «والأهمّ أن تنجح برأس مالٍ ابتدائيٍّ 200 دولار».

الإشارةُ من QQQ ثمّ SPY، والشراءُ من صندوقيهما الثلاثيّين TQQQ وUPRO. مركزٌ واحدٌ في كلّ وقت، والقرارُ مرّةً في اليوم قبل الإغلاق بعشر دقائق:

  سوقٌ صاعد (المؤشّر فوق متوسّط 200 يوم): RSI(2) دون 25 يومين متتاليين ⇐ شراءٌ بعُشر النقد، ثمّ يُكمَل إلى 30٪ ثمّ 60٪ ثمّ كاملِه كلّما قُرئ المؤشّرُ دون قراءة
     الشراء السابق. والبيعُ كلُّه عند RSI(2) فوق 70 والمركزُ رابحٌ بعد العمولة — أو ولو بخسارةٍ إن نزل المؤشّرُ دون متوسّطه منذ الشراء.
  سوقٌ هابط (دونه): RSI(2) دون 10 ⇐ شراءٌ بنصف النقد مرّةً واحدة. والبيعُ في أوّل يومٍ يربح فيه المركزُ بعد العمولة، أو بعد عشر جلساتٍ بأيّ نتيجة.

والأمرُ محدَّدٌ في مزاد الإغلاق (‏LOC): في أيّام الشراء يواصل المؤشّرُ هبوطَه من 15:50 إلى الإغلاق (عشرون سنة، |t| بين 2.4 و3.8 في الخلايا الأربع)، فالشراءُ
بسعر الإغلاق أرخص، وبلا فارقٍ بين العرض والطلب. يُرسَل بين 15:50 و15:54 ويُسجَّل بعد الإغلاق بدقيقةٍ بما نفّذته IBKR: العددُ والسعرُ والعمولة — فالمحفظةُ هي الحساب.

القاعدةُ مقيسةٌ في ‏scripts/research/saqr_paths/rebound_close.py (وأصلُها المجمَّد ‏rebound_live.py)، والحارسُ ‏scripts/audit/rebound_d1098.py يطابق بينهما يوماً بيوم.
الدوالُّ الأولى صافيةٌ (بلا شبكةٍ ولا دفتر)، وبعدها خطوةُ الدورة (‏step) وتسجيلُ المزاد (‏settle) اللتان يناديهما ‏saqr_trader.
"""
from __future__ import annotations

import asyncio
import math
from datetime import date, datetime, timedelta

PAIRS = (("QQQ", "TQQQ"), ("SPY", "UPRO"))      # المؤشّرُ وصندوقُه الثلاثيّ — بترتيب التفضيل
CUM = (0.10, 0.30, 0.60, 1.00)                  # السوقُ الصاعد: ما يبلغه المركزُ من الخطّة بعد كلّ دفعة
HALF_IN = 0.50                                  # السوقُ الهابط: نصيبُ الشراء من النقد
RSI_IN, RSI_OUT, RSI_LOW, SMA_N, MAX_AGE = 25.0, 70.0, 10.0, 200, 10
DIP_FROM, DIP_TO = 10, 5                        # القرارُ بين عشر دقائق وخمسٍ قبل الإغلاق — ناسداك تُغلق بابَ أوامر المزاد قبله بخمس
CAP, FLOOR = 1.05, 0.95                         # حدُّ أمر المزاد من سعر القرار: سقفُ الشراء، وأرضيّةُ البيع بأيّ نتيجة
SLACK = 1.002                                   # هامشُ السعر عند حساب عدد الأسهم
AFTER_S = 45                                    # ثواني ما بعد الإغلاق قبل تسجيل المزاد
LEVELS_S = 180                                  # ‏D1104: وقبل حساب مستويات الجلسة القادمة — ليستقرّ سعرُ الإغلاق الرسميّ
NAME = "مسارُ الارتداد"
MODES = {"calm": "سوقٌ صاعد", "panic": "سوقٌ هابط"}
HARD_GATES = ("صقرٌ موقوف", "خارج الجلسة")      # ما يمنع الشراءَ هنا — وأيّامُ الأحداث وآخرُ الجلسة وأيّامُ الخسارة داخلةٌ في القاعدة المقيسة


# ══ دوالُّ صافية ══

def _wilder(closes: list[float]) -> tuple[float, float]:
    g = l_ = 0.0
    for a, b in zip(closes, closes[1:]):
        ch = b - a
        g, l_ = (g + max(ch, 0.0)) / 2, (l_ + max(-ch, 0.0)) / 2
    return g, l_


def rsi2(closes: list[float]) -> float | None:
    """RSI بطول يومين بتنعيم وايلدر: متوسّطا الصعود والهبوط نصفُ ما قبلهما ونصفُ حركة اليوم."""
    if len(closes) < 30:
        return None
    g, l_ = _wilder(closes)
    return 100.0 if l_ == 0 else 100 - 100 / (1 + g / l_)


def read_at(closes: list[float], px: float) -> dict:
    """قراءةُ المؤشّر بسعره الآن مكانَ إغلاق اليوم: RSI اليوم وأمس، والمتوسّط، وهل هو فوقه."""
    avg = (sum(closes[-(SMA_N - 1):]) + px) / SMA_N
    return {"rsi": rsi2(closes + [px]), "rsi_y": rsi2(closes), "avg": avg, "up": px > avg}


def open_mode(v: dict) -> str | None:
    """هل يُفتح مركزٌ اليوم، وبأيّ حال."""
    if v["up"]:
        return "calm" if v["rsi"] < RSI_IN and v["rsi_y"] < RSI_IN else None
    return "panic" if v["rsi"] < RSI_LOW else None


def buy_line(closes: list[float]) -> float:
    """أعلى سعرٍ للمؤشّر عند القرار يُشترى عنده اليوم — ما ينتظره المسار، يُعرض للمالك رقماً."""
    g, l_ = _wilder(closes)

    def at(low: float) -> float:                                  # السعرُ الذي يبلغ عنده RSI(2) الحدَّ ‏low
        x = g * (100 / low - 1) - l_
        return closes[-1] - x if x >= 0 else closes[-1] + low * l_ / (100 - low) - g
    mid = sum(closes[-(SMA_N - 1):]) / (SMA_N - 1)               # ما فوقه سوقٌ صاعد وما دونه هابط
    calm = at(RSI_IN)
    return calm if rsi2(closes) < RSI_IN and calm > mid else min(at(RSI_LOW), mid)


def manage(pos: dict, v: dict, px: float, age: int) -> str:
    """قرارُ المركز القائم قبل الإغلاق: ‏sell (بأيّ نتيجة) · gain (إن أُغلق رابحاً) · add · hold. و‏age جلساتُه بعد يوم الشراء."""
    if pos["mode"] == "panic":
        return "sell" if age >= MAX_AGE else "gain"
    if v["rsi"] > RSI_OUT:
        return "sell" if pos.get("broke") or not v["up"] else "gain"
    return "add" if pos["n"] < len(CUM) and px < pos["last"] else "hold"


def shares(cash: float, px: float) -> int:
    """أكبرُ عددِ أسهمٍ صحيحٍ يتّسع له النقدُ لو أُغلق الصندوقُ عند حدّ الأمر."""
    return max(0, int((cash - 0.5) / (px * CAP))) if px > 0 else 0


def leg_qty(n: int, plan: float, spent: float, cash: float, px: float) -> int:
    """أسهمُ الدفعة ‏n+1 في السوق الصاعد: ما يبلّغ المركزَ نسبتَه من الخطّة — والأولى سهمٌ على الأقلّ، ولا يتجاوز النقد."""
    k = int((CUM[n] * plan - spent) / (px * SLACK))
    return max(0, min(max(k, 1) if n == 0 else k, shares(cash, px)))


def half_qty(cash: float, px: float) -> int:
    """أسهمُ شراء السوق الهابط: نصفُ النقد مقرَّباً إلى أقرب سهم — سهمٌ على الأقلّ، ولا يتجاوز النقد."""
    return max(0, min(max(1, int(HALF_IN * cash / (px * SLACK) + 0.5)), shares(cash, px)))


def even(qty: float, cost: float, fee) -> float:
    """أدنى سعرٍ (بالسنت) يبقى من بيع الأسهم عنده أكثرُ من كلفتها بعد العمولة — و‏fee دالّةُ عمولة البيع من سعره."""
    c = math.floor(cost / qty * 100) / 100
    while round(qty * c - fee(c), 2) <= round(cost, 2):
        c = round(c + 0.01, 2)
    return c


def count(n: float, acc: bool = False) -> str:
    """العددُ مع معدوده: سهمٌ واحد · سهمين · 3 أسهم · 16 سهماً."""
    n = int(round(n))
    if n == 1:
        return "سهماً واحداً" if acc else "سهم واحد"
    return "سهمين" if n == 2 else f"{n} أسهم" if 3 <= n % 100 <= 10 else f"{n} سهماً"


def clean_quote(row: dict) -> tuple[float | None, float | None, float | None]:
    """(الطلب، العرض، آخرُ سعر) للصندوق: طلبٌ أو عرضٌ يبتعد عن آخر سعرٍ أكثرَ من 0.3٪ قراءةٌ فاسدةٌ لصندوقٍ فارقُه سنتٌ أو سنتان — فيُؤخذ السعرُ بسنتٍ لكلّ جهة."""
    last = row.get("regularMarketPrice")
    if not isinstance(last, (int, float)) or last <= 0:
        return None, None, None
    b, a = row.get("bid"), row.get("ask")
    ok = all(isinstance(x, (int, float)) and x > 0 and abs(x / last - 1) <= 0.003 for x in (b, a)) and b <= a
    return (float(b), float(a), float(last)) if ok else (round(last - 0.01, 2), round(last + 0.01, 2), float(last))


def split_of(was: float | None, prev: float | None) -> float | None:
    """تقسيمُ أسهم الصندوق: إغلاقُ أمس كما يُقال اليومَ نصفُ ما رأيناه أمس قبل الإغلاق أو ثلثُه أو ربعُه… — وما سوى النسب الصحيحة ليس تقسيماً."""
    if not was or not prev:
        return None
    return next((float(k) for k in (2, 3, 4, 5, 10) if abs(was / prev / k - 1) < 0.08), None)


def apply_split(p: dict, f: float) -> None:
    """المركزُ بعد التقسيم: أسهمُه تتضاعف وأسعارُه تُقسم — وكلفتُه وخطّتُه كما هي."""
    for x in [p, *p["legs"]]:
        x["qty"] = round(x["qty"] * f, 4)
    for x in p["legs"]:
        x["px"] = round(x["px"] / f, 4)
    p["entry_px"] = round(p["entry_px"] / f, 4)
    if p.get("peak"):                                             # ‏D1261: وأعلى سعرٍ يُحفظ منه الربح
        p["peak"] = round(p["peak"] / f, 4)
    if p.get("bk"):
        p["bk"].update(fill_qty=int(p["qty"]), fill_px=p["entry_px"])


# ══ خطوةُ الدورة ══

def pos_of(st: dict) -> dict | None:
    return next((p for p in st["positions"] if p.get("dip")), None)


def in_auction(st: dict, now: datetime, pid: str | None = None) -> bool:
    """للمركز (أو للمحفظة) أمرٌ في المزاد لم يُسجَّل بعد — فلا يُغلق المركزُ ولا تُعاد المحفظةُ حتى يُعرف ما نُفّذ. ولا يحبس أمرٌ عالقٌ المالكَ أكثرَ من يوم."""
    q = st.get("dip_q")
    return bool(q) and (pid is None or q.get("pid") == pid) and now < datetime.fromisoformat(q["close"]) + timedelta(days=1)


def _minutes(now: datetime, clock: tuple[datetime, datetime]) -> tuple[int, int, str]:
    from app.services.market_session import NY
    ny, end = now.astimezone(NY), clock[1].astimezone(NY)
    return ny.hour * 60 + ny.minute, end.hour * 60 + end.minute, ny.date().isoformat()


def due(st: dict, now: datetime, clock: tuple[datetime, datetime] | None) -> bool:
    """هل لدقيقة المزاد عملٌ الآن: أمرٌ ينتظر التسجيل بعد الإغلاق، أو قرارُ اليوم في وقته."""
    q = st.get("dip_q")
    return bool(q) and now >= datetime.fromisoformat(q["close"]) + timedelta(seconds=AFTER_S) or waits(st, now, clock)


def waits(st: dict, now: datetime, clock: tuple[datetime, datetime] | None) -> bool:
    """قرارُ اليوم في دقائقه ولم يُتَّخذ بعد، أو أمرٌ لم يؤكَّد وصولُه — ولأجلهما تنتظر محفظةُ التجارب دقيقتَها (‏D1107)."""
    q = st.get("dip_q")
    if not clock:
        return False
    m, close_m, today = _minutes(now, clock)
    if not close_m - DIP_FROM <= m < close_m - DIP_TO:
        return False
    from app.services.saqr_trader import cfg
    done = (st.get("dip_meta") or {}).get("date") == today and (st.get("dip_meta") or {}).get("done")
    return (q.get("bk") or {}).get("state") == "retry" if q else not done and bool(cfg(st).get("dip") or pos_of(st))


async def read(now: datetime) -> tuple[dict | None, str]:
    """لكلّ مؤشّرٍ إغلاقاتُه المكتملة وسعرُه الآن وسعرُ صندوقه — أو سببُ التعذّر. ولا قرارَ على تاريخٍ ينقصه يومٌ من آخر خمس جلسات، أو يخالف فيه
    إغلاقُ أمس ما يقوله السعرُ الحيُّ عنه بأكثرَ من 1٪."""
    from app.services.live_quote import close_before, prev_close
    from app.services.live_quote import must_quotes as yahoo_quotes
    from app.services.market_data import market_service as M
    from app.services.market_session import NY, _us_day
    today = now.astimezone(NY).date()
    try:
        *daily, q = await asyncio.gather(*(asyncio.wait_for(M.get_bars(i, "1d"), 40) for i, _ in PAIRS),
                                         asyncio.wait_for(yahoo_quotes([x for p in PAIRS for x in p]), 15))
    except Exception as e:                                        # noqa: BLE001
        return None, f"تعذّرت قراءةُ الأسعار ({type(e).__name__})"
    need, d = [], today
    while len(need) < 5:
        d -= timedelta(days=1)
        if _us_day(d):
            need.append(d.isoformat())
    out = {}
    for (idx, fund), bars in zip(PAIRS, daily):
        hist = {str(b["date"])[:10]: float(b["close"]) for b in bars or [] if str(b.get("date"))[:10] < today.isoformat() and isinstance(b.get("close"), (int, float))}
        row, frow = (q or {}).get(idx) or {}, (q or {}).get(fund) or {}
        prev = close_before(row, today, date.fromisoformat(need[0]))
        if need[0] not in hist and isinstance(prev, (int, float)):
            hist[need[0]] = float(prev)                           # لم يصل إغلاقُ أمس في التاريخ بعد — فمن السعر الحيّ
        dates = sorted(hist)
        if len(dates) < SMA_N + 50 or any(x not in hist for x in need):
            return None, f"تاريخُ {idx} اليوميّ ناقص"
        if isinstance(prev, (int, float)) and abs(hist[need[0]] / prev - 1) > 0.01:
            return None, f"إغلاقُ أمس لـ{idx} يختلف بين مصدرين"
        px, at = row.get("regularMarketPrice"), row.get("regularMarketTime")
        live = isinstance(px, (int, float)) and isinstance(at, (int, float)) and now.timestamp() - at <= 150
        live = live and abs(px / hist[need[0]] - 1) <= 0.2        # ‏D1112: السوقُ نفسُه يقف عند ‎−20٪‎ — فما وراءه رقمٌ فاسدٌ لا هبوط، ولا يُشترى به ولا يُباع
        bid, ask, last = clean_quote(frow)
        fat = frow.get("regularMarketTime")
        if not isinstance(fat, (int, float)) or now.timestamp() - fat > 150:
            bid = ask = None                                      # سعرُ الصندوق قديم — لا شراءَ ولا بيعَ به
        out[idx] = {"dates": dates, "closes": [hist[x] for x in dates], "px": float(px) if live else None, "seen": px, "fund": fund, "bid": bid, "ask": ask, "last": last,
                    "fund_prev": prev_close(frow)}
    return out, ""


def _hm(m: int) -> str:
    """دقيقةُ نيويورك بتوقيت الرياض — «23:50»."""
    from app.services.market_session import NY, RY
    return datetime.now(NY).replace(hour=m // 60, minute=m % 60, second=0, microsecond=0).astimezone(RY).strftime("%H:%M")


async def step(st: dict, now: datetime, clock: tuple[datetime, datetime] | None, gates: list[str]) -> None:
    """في كلّ دورةٍ والسوقُ مفتوح: يقرأ المؤشّرين ويكتب ما ينتظره، ومرّةً قبل الإغلاق يرسل أمرَه إلى المزاد. والبيعُ لا تمنعه بوّابة."""
    from app.services import saqr_trader as T
    on, pos, q = bool(T.cfg(st).get("dip")), pos_of(st), st.get("dip_q")
    if not clock or not (on or pos or q):
        return
    m, close_m, today = _minutes(now, clock)
    window = close_m - DIP_FROM <= m < close_m - DIP_TO
    meta = st.get("dip_meta") or {}
    if meta.get("date") != today:
        meta = {"date": today}
    st["dip_meta"] = meta
    if q:                                                         # أمرُه في المزاد — ولا قرارَ ثانٍ حتى يُسجَّل؛ وما لم يؤكَّد وصولُه يُعاد بعلامته نفسِها
        if window and (q.get("bk") or {}).get("state") == "retry" and not q.get("halted"):
            await _send(st, meta, q)
        return
    d, err = await read(now)
    meta.update(at=T._iso(), next_at=_hm(close_m - DIP_FROM), err=err or None)
    if d is None:
        return
    meta["idx"] = {i: _show(x) for i, x in d.items()}
    if pos:
        _splits(st, T, pos, d[pos["idx"]], today)
    if not window or meta.get("done"):
        if not meta.get("done"):
            meta["why"] = _waits(d, pos)
        return
    if pos and pos.get("owner"):                                  # أوامرُ المالك على المركز تتقدّم — فلا يبيعه المسارُ ولا يزيده
        meta.update(done=True, do="owner", why=_waits(d, pos))
        return
    base = {"date": today, "close": clock[1].isoformat(), "at": T._iso()}
    if pos:
        await _manage(st, T, meta, d, pos, on, gates, base)
    else:
        await _open(st, T, meta, d, gates, base, last_try=m >= close_m - DIP_TO - 1)


def _splits(st: dict, T, pos: dict, x: dict, today: str) -> None:
    """آخرُ سعرٍ للصندوق في كلّ يوم — وأوّلَ اليوم التالي يُقارَن بإغلاق أمس كما يُقال الآن، فيُعرف التقسيم."""
    was = pos.get("eod") or {}
    if was.get("date") == x["dates"][-1] and was["date"] < today and (f := split_of(was.get("px"), x["fund_prev"])):
        apply_split(pos, f)
        T.log(st, "info", f"{NAME}: قُسمت أسهمُ {pos['symbol']} إلى {f:g} — صار المركزُ {count(pos['qty'], True)} بمتوسّط {pos['entry_px']:.2f}، وكلفتُه كما هي.", pos["symbol"])
    if x["last"]:
        pos["eod"] = {"date": today, "px": x["last"]}


def _show(x: dict) -> dict:
    px = x["px"] or x["seen"]
    if not isinstance(px, (int, float)):
        return {"px": None}
    v = read_at(x["closes"], px)
    return {"px": round(px, 2), "avg": round(v["avg"], 2), "gap": round((px / v["avg"] - 1) * 100, 1), "up": v["up"], "rsi": round(v["rsi"], 1), "rsi_y": round(v["rsi_y"], 1),
            "prev": round(x["closes"][-1], 2), "buy_at": round(buy_line(x["closes"]), 2), "fund": x["fund"], "fund_px": x["last"]}


# ══ ‏D1104: مستوياتُ الجلسة القادمة — للعرض وحده (المالك 2026-12-22: «أريد الفونيكسَ أن يكون قلبَ صقر الأمريكيّ الحقيقيَّ النابض») ══
# كانت لوحةُ صقر بين الإغلاق والافتتاح تعرض نقطةَ شراء الجلسة التي انتهت. والقرارُ لا يقرأ من هنا شيئاً: يُقرأ السوقُ من جديدٍ في وقته

def _next_day(d: date, by: int) -> date:
    from app.services.market_session import _us_day
    d += timedelta(days=by)
    while not _us_day(d):
        d += timedelta(days=by)
    return d


def around(now: datetime) -> tuple[date, datetime, date, datetime] | None:
    """(آخرُ جلسةٍ اكتملت، إغلاقُها، الجلسةُ القادمة، إغلاقُها) — أو ‏None من الافتتاح حتى يستقرّ سعرُ الإغلاق: فالقراءةُ الحيّةُ أصدق."""
    from app.services.market_session import NY, _us_day
    d = now.astimezone(NY).date()
    at = lambda x, k: datetime.combine(x, _us_day(x)[k], NY)      # noqa: E731
    if _us_day(d) and at(d, 2) <= now < at(d, 3) + timedelta(seconds=LEVELS_S):
        return None
    last = d if _us_day(d) and now >= at(d, 3) else _next_day(d, -1)
    nxt = _next_day(last, 1)
    return last, at(last, 3), nxt, at(nxt, 3)


def levels_due(st: dict, now: datetime) -> bool:
    """هل تنقص مستوياتُ الجلسة القادمة: مرّةً بعد كلّ إغلاق — والمسارُ مفعَّلٌ أو له مركز."""
    from app.services.saqr_trader import cfg
    if not (cfg(st).get("dip") or pos_of(st)):
        return False
    a = around(now)
    return bool(a) and ((st.get("dip_meta") or {}).get("next") or {}).get("from") != a[0].isoformat()


async def levels(now: datetime) -> dict | None:
    """نقطةُ شراء كلّ مؤشّرٍ في الجلسة القادمة من إغلاقاته كلِّها حتى آخر جلسة — ولا شيءَ على تاريخٍ ينقصه يومٌ من آخر خمس، أو إغلاقٍ لم يصل بعد."""
    from app.services.live_quote import must_quotes as yahoo_quotes
    from app.services.market_data import market_service as M
    from app.services.market_session import NY, RY
    if not (a := around(now)):
        return None
    last, end, nxt, nxt_end = a
    try:
        *daily, q = await asyncio.gather(*(asyncio.wait_for(M.get_bars(i, "1d"), 40) for i, _ in PAIRS),
                                         asyncio.wait_for(yahoo_quotes([x for p in PAIRS for x in p]), 15))
    except Exception:                                             # noqa: BLE001 — تُعاد في الدقيقة التالية
        return None
    need = [last]
    while len(need) < 5:
        need.append(_next_day(need[-1], -1))
    out = {}
    for (idx, fund), bars in zip(PAIRS, daily):
        hist = {str(b["date"])[:10]: float(b["close"]) for b in bars or [] if str(b.get("date"))[:10] <= last.isoformat() and isinstance(b.get("close"), (int, float))}
        row, frow = (q or {}).get(idx) or {}, (q or {}).get(fund) or {}
        px, t = row.get("regularMarketPrice"), row.get("regularMarketTime")
        if isinstance(px, (int, float)) and isinstance(t, (int, float)) and t >= end.timestamp() - 1 and datetime.fromtimestamp(t, NY).date() == last:
            hist[last.isoformat()] = float(px)                    # إغلاقُ الجلسة من السعر الحيّ — أدقُّ من شمعة يومٍ قد تكون كُتبت قبل أن يكتمل
        elif now.astimezone(NY).date() == last:
            hist.pop(last.isoformat(), None)                      # شمعةُ اليوم وحدَها لا يُعرف أاكتملت
        dates = sorted(hist)
        if len(dates) < SMA_N + 50 or any(x.isoformat() not in hist for x in need):
            return None
        closes, f = [hist[x] for x in dates], frow.get("regularMarketPrice")
        out[idx] = {**_show({"closes": closes[:-1], "px": closes[-1], "seen": None, "fund": fund, "last": f if isinstance(f, (int, float)) else None}),
                    "buy_at": round(buy_line(closes), 2)}
    return {"from": last.isoformat(), "date": nxt.isoformat(), "at": (nxt_end - timedelta(minutes=DIP_FROM)).astimezone(RY).strftime("%H:%M"), "idx": out}


def _waits(d: dict, pos: dict | None) -> str:
    if not pos:
        return "ينتظر هبوطاً: " + " أو ".join(f"{i} عند {buy_line(x['closes']):,.2f} فأدنى" for i, x in d.items()) + "."
    head = f"يحتفظ بـ{count(pos['qty'])} من {pos['symbol']}"
    if pos.get("owner"):
        return f"{head} بأوامرك: لا يبيعها المسار ولا يزيدها."
    return f"{head}: يبيع في أول يومٍ يُغلق فيه المركز رابحاً." if pos["mode"] == "panic" else f"{head} (الدفعة {pos['n']} من {len(CUM)}): يبيع عند الارتداد والمركز رابح."


def age_of(opened: str, dates: list[str], today: str) -> int:
    """جلساتُ المركز بعد يوم شرائه، واليومُ منها — وصفرٌ في يوم الشراء نفسِه."""
    from app.services.market_session import NY
    t0 = datetime.fromisoformat(opened).astimezone(NY).date().isoformat()
    return 0 if t0 >= today else sum(1 for x in dates if x > t0) + 1


def _exit_fee(T, pos: dict, px: float) -> float:
    """عمولةُ البيع المتوقَّعة: كما تُحسب، ولا تقلّ عمّا خصمته IBKR فعلاً من أيّ دفعة (خطّةُ العمولة تختلف من حسابٍ إلى حساب)."""
    return max([T.fee_of("us", "stock", pos["qty"], px), *(g.get("fee") or 0.0 for g in pos["legs"])])


NO_CASH = "لم يصل النقد المسوّى بالدولار من IBKR بعد."


async def _free(st: dict) -> float | None:
    """ما يُشترى به الآن — وفي الحساب الأساسيّ بعد عمولة أمره (‏D1133)."""
    from app.services import broker_mirror as BM
    from app.services import saqr_range as RG
    cash = await BM.spendable(st)
    return cash if cash is None or not RG.real(st) else max(0.0, cash - RG.MAIN_FEE)


async def _manage(st: dict, T, meta: dict, d: dict, pos: dict, on: bool, gates: list[str], base: dict) -> None:
    x = d[pos["idx"]]
    px, bid, ask = x["px"], x["bid"], x["ask"]
    if not px or not bid or not ask:
        meta["why"] = "لم يصل سعرٌ حيٌّ قبل الإغلاق بعد."
        return                                                    # يُعاد في الدقيقة التالية
    v, age = read_at(x["closes"], px), age_of(pos["opened"], x["dates"], meta["date"])
    act = manage(pos, v, px, age)
    pos["broke"] = bool(pos.get("broke")) or not v["up"]
    rsi = f"RSI(2) لـ{pos['idx']} {v['rsi']:.0f}"
    if act in ("sell", "gain"):
        lmt = round(bid * FLOOR, 2) if act == "sell" else even(pos["qty"], pos["cost"], lambda c: _exit_fee(T, pos, c))
        if act == "gain" and lmt > bid * CAP:                     # الربحُ أبعدُ من أن يبلغه المزاد — فلا أمرَ اليوم
            meta.update(done=True, do="hold", why=_waits(d, pos))
            return
        await _queue(st, T, meta, {**base, "side": "SELL", "kind": act, "pid": pos["id"], "idx": pos["idx"], "fund": pos["symbol"], "mode": pos["mode"], "qty": int(pos["qty"]),
                                   "lmt": lmt, "px": bid, "sig": round(px, 4), "say": rsi, "age": age, "had": int(pos["qty"])}, pos)
        return
    if act == "hold" or gates or not on:
        meta.update(done=True, do=act, why=(gates[0] if gates else "المسار موقوف: لا دفعات جديدة.") if act == "add" else _waits(d, pos))
        return
    free = await _free(st)
    if free is None:
        meta["why"] = NO_CASH
        return
    from app.services import saqr_risk as RK
    top = RK.room(st) - pos["spent"]                              # ‏D1261
    if top < ask * CAP + 0.5:
        meta.update(done=True, do="hold", why="بلغ المركز مبلغ الصفقة في إدارة المخاطر: لا دفعات جديدة.")
        return
    n = min(leg_qty(pos["n"], pos["plan"], pos["spent"], st["cash"], ask), shares(min(free, top), ask))
    if not n:                                                     # نصيبُها دون سهمٍ واحد — تُعدّ وتُضمّ إلى التالية
        pos["n"] += 1
        pos["last"] = px
        meta.update(done=True, do="add", why=f"الدفعة {pos['n']} من {len(CUM)} دون سهمٍ واحد، فتُضمّ إلى التالية.")
        return
    await _queue(st, T, meta, {**base, "side": "BUY", "kind": "add", "pid": pos["id"], "idx": pos["idx"], "fund": pos["symbol"], "mode": pos["mode"], "qty": n, "lmt": round(ask * CAP, 2),
                               "px": ask, "sig": px, "say": f"{pos['idx']} {px:,.2f} دون قراءة الشراء السابق {pos['last']:,.2f}", "had": int(pos["qty"])}, pos)


async def _open(st: dict, T, meta: dict, d: dict, gates: list[str], base: dict, last_try: bool) -> None:
    """المؤشّران بترتيبهما: أوّلُ إشارةٍ يتّسع لها النقد. وسعرٌ لم يصل يُنتظر إلى الدقيقة التالية، ثمّ يُقرَّر بما وصل."""
    seen = {i: x for i, x in d.items() if x["px"]}
    if not seen or (len(seen) < len(d) and not last_try):
        meta["why"] = "لم يصل سعرٌ حيٌّ قبل الإغلاق بعد."
        return
    from app.services import saqr_risk as RK
    if any(c.get("dip") and c.get("reason") in RK.CODES and str(c.get("closed"))[:10] == meta["date"] for c in st["closed"][:20]):
        meta.update(done=True, do="none", why="بيع المركز اليوم بإدارة المخاطر: لا شراء قبل الجلسة القادمة.")
        return
    small, room = None, RK.room(st)                               # ‏D1261
    cash = min(st["cash"], room)
    for i, x in seen.items():
        v = read_at(x["closes"], x["px"])
        md = open_mode(v)
        if not md:
            continue
        if gates:
            meta.update(done=True, do="blocked", why=gates[0])
            return
        if not x["ask"] or not x["bid"]:
            meta["why"] = f"هبوطٌ على {i} ولم يصل سعرُ {x['fund']} بعد."
            return
        free = await _free(st)
        if free is None:
            meta["why"] = NO_CASH
            return
        n = min(leg_qty(0, cash, 0.0, cash, x["ask"]) if md == "calm" else half_qty(st["cash"], x["ask"]), shares(min(free, room), x["ask"]))
        if n:
            say = f"RSI(2) لـ{i} {v['rsi']:.0f}" + (f" وأمس {v['rsi_y']:.0f}" if md == "calm" else "")
            why = ([f"{MODES[md]}: {i} فوق متوسّط 200 يوم ({v['avg']:,.2f})، و{say} — دون {RSI_IN:.0f} يومين.",
                    f"أربعُ دفعاتٍ حتى كامل {cash:,.0f}$ كلّما هبط، والبيعُ كلُّه عند RSI(2) فوق {RSI_OUT:.0f} والمركزُ رابح."] if md == "calm" else
                   [f"{MODES[md]}: {i} دون متوسّط 200 يوم ({v['avg']:,.2f})، و{say} — هبوطٌ حادٌّ دون {RSI_LOW:.0f}.",
                    f"شراءٌ واحدٌ {'بنصف النقد' if room >= HALF_IN * st['cash'] else 'بمبلغ الصفقة في إدارة المخاطر'}، والبيعُ في أوّل يومٍ يُغلق فيه المركزُ رابحاً، أو بعد {MAX_AGE} جلسات."])
            await _queue(st, T, meta, {**base, "side": "BUY", "kind": "open", "pid": None, "idx": i, "fund": x["fund"], "mode": md, "qty": n, "lmt": round(x["ask"] * CAP, 2), "px": x["ask"],
                                       "sig": x["px"], "say": say, "why": why, "plan": round(cash, 2), "had": 0}, None)
            return
        small = f"هبوطٌ على {i} و{f'مبلغ الصفقة في إدارة المخاطر ({room:,.0f}$) ' if room < free else 'النقدُ المسوّى ' if free < st['cash'] else 'النقدُ '}لا يكفي سهماً واحداً من {x['fund']} ({x['ask']:,.2f}$)."
    meta.update(done=True, do="small" if small else "none",
                why=small or "لم تتحقق إشارة الشراء: " + " · ".join(f"RSI(2) لـ{i} {read_at(x['closes'], x['px'])['rsi']:.0f}" for i, x in seen.items()) + ".")


# ══ مزادُ الإغلاق: الأمرُ ثمّ تسجيلُه ══

async def _queue(st: dict, T, meta: dict, q: dict, pos: dict | None) -> None:
    """أمرُ المزاد: يُحفظ في الدفتر أوّلاً ثمّ يُرسَل إلى IBKR — فلا أمرَ عندها لا يعرفه صقر. وبلا وسيطٍ يحكمه سعرُ الإغلاق الرسميّ وحده."""
    from app.services import broker_mirror as BM
    way = BM.channel(st, q["side"], pos)
    if way in ("off", "paused", "readonly", "other", "held"):
        meta.update(done=True, do="blocked", why=BM.mismatch(st) if way == "other" else BM.FREED if way == "held" else "حساب IBKR الأساسي مربوط للقراءة: لا أوامر حتى تفتحها." if way == "readonly"
                    else "أوامر صقر إلى IBKR موقوفة: لا يُباع المركز حتى تُفعَّل من الإعدادات." if way == "off" and q["side"] == "SELL"
                    else "أوامر صقر إلى IBKR موقوفة: لا مشتريات حتى تُفعَّل من الإعدادات.")
        T.log(st, "alert", f"{NAME}: {meta['why']}", q["fund"])
        return
    st["dip_q"] = q
    meta.update(done=True, do=q["kind"])
    if way == "ledger":
        _tell(st, T, meta, q)
        return
    q.update(acct=BM.acct_of(st), ref=BM.ref("main", f"dip-{q['date']}-{q['fund']}", "in" if q["side"] == "BUY" else "out"), bk={"state": "retry"})
    T.save(st)
    await _send(st, meta, q)


async def _send(st: dict, meta: dict, q: dict) -> None:
    from app.services import broker_mirror as BM
    from app.services import saqr_trader as T
    err = await BM.auction(q)
    if err:                                                       # يُعاد في الدقيقة التالية بالعلامة نفسِها — فلا أمرَ ثانياً إن كان الأوّلُ قد وصل
        q["bk"]["err"] = err
        meta["why"] = f"لم يؤكَّد وصولُ الأمر إلى IBKR ({err})، ويُعاد خلال دقيقة."
        return
    BM.sent(st, T._now())
    q["bk"] = {"state": "sent"}
    _tell(st, T, meta, q)


def _tell(st: dict, T, meta: dict, q: dict) -> None:
    buy = q["side"] == "BUY"
    meta["why"] = f"أمرُ {'شراء' if buy else 'بيع'} {count(q['qty'])} من {q['fund']} في مزاد الإغلاق بحدٍّ {'أعلى' if buy else 'أدنى'} {q['lmt']:.2f}$."
    T.log(st, "info", f"{NAME} ({MODES[q['mode']]}): {meta['why'][:-1]} — {q['say']}.", q["fund"])


async def close_px(q: dict, now: datetime) -> float | None:
    """سعرُ إغلاق الصندوق يومَ الأمر: من السعر الحيّ بعد الإغلاق، ومن التاريخ اليوميّ في يومٍ لاحق."""
    from app.services.live_quote import must_quotes as yahoo_quotes
    from app.services.market_data import market_service as M
    from app.services.market_session import NY
    end = datetime.fromisoformat(q["close"])
    try:
        if now.astimezone(NY).date().isoformat() == q["date"]:
            row = (await asyncio.wait_for(yahoo_quotes([q["fund"]]), 15)).get(q["fund"]) or {}
            px, at = row.get("regularMarketPrice"), row.get("regularMarketTime")
            ok = isinstance(px, (int, float)) and isinstance(at, (int, float)) and (at >= end.timestamp() - 1 or now >= end + timedelta(minutes=5))
            return float(px) if ok else None
        bars = await asyncio.wait_for(M.get_bars(q["fund"], "1d"), 40)
        return next((float(b["close"]) for b in bars or [] if str(b.get("date"))[:10] == q["date"] and isinstance(b.get("close"), (int, float))), None)
    except Exception:                                             # noqa: BLE001 — يُعاد في الدقيقة التالية
        return None


async def settle(st: dict, now: datetime) -> dict | None:
    """بعد الإغلاق بدقيقة: يُسجَّل أمرُ المزاد بما نفّذته IBKR — أو بسعر الإغلاق الرسميّ متى كانت المحفظةُ بلا وسيط. وما لم يُحسم يُعاد في الدقيقة التالية."""
    q = st.get("dip_q")
    if not q or now < datetime.fromisoformat(q["close"]) + timedelta(seconds=AFTER_S):
        return None
    from app.services import broker_mirror as BM
    from app.services import saqr_trader as T
    px = await close_px(q, now)
    inside = px is not None and (px <= q["lmt"] if q["side"] == "BUY" else px >= q["lmt"])
    if q.get("bk"):
        got = await BM.auction_fill(q, now, px)
    else:
        got = None if px is None else (q["qty"] if inside else 0, px, None)
    if got is None:
        return None
    st.pop("dip_q")
    if not got[0]:
        _missed(st, T, q, px, inside)
        return None
    return _book(st, T, q, *got)


def _missed(st: dict, T, q: dict, px: float | None, inside: bool) -> None:
    from app.services import broker_mirror as BM
    buy = q["side"] == "BUY"
    head = f"لم يُنفَّذ أمرُ {'الشراء' if buy else 'البيع'} في المزاد: "
    if px is not None and not inside:
        why = head + f"أُغلق {q['fund']} عند {px:.2f}$ {'فوق' if buy else 'دون'} الحدّ {q['lmt']:.2f}$."
        T.log(st, "info", f"{NAME}: {why}", q["fund"])
    elif q.get("halted"):                                         # ‏D1102: أوقف المالكُ الأوامرَ وهو معلَّق — لا عطل
        why = head + "أُلغي بإيقاف أوامر صقر إلى IBKR."
        T.log(st, "info", f"{NAME}: {why}", q["fund"])
    else:                                                         # الإغلاقُ ضمن الحدّ ولا تنفيذ: عطلٌ لا سعر
        why = head + (f"لم يصل إلى IBKR ({q['bk'].get('err')})." if q["bk"]["state"] == "retry" else "لم تنفّذه IBKR.")
        BM.fault(st, q["fund"], f"{NAME}: {why}", T._now())
    st.setdefault("dip_meta", {}).update(why=why, do="missed")


def _book(st: dict, T, q: dict, n: int, px: float, fee: float | None) -> dict:
    meta, fund = st.setdefault("dip_meta", {}), q["fund"]
    if q["side"] == "SELL":
        p = part_of(st, next(x for x in st["positions"] if x["id"] == q["pid"]), n)
        f = fee if fee is not None else T.fee_of("us", "stock", n, px)
        won = round(px * n - f, 2) > p["cost"]
        tail = "والمركزُ رابحٌ بعد العمولة" if won else f"مضت {MAX_AGE} جلساتٍ على الشراء" if q["mode"] == "panic" else "ونزل المؤشّرُ دون متوسّط 200 يوم منذ الشراء"
        c = T.sell(st, p["id"], px, "rebound" if won else "hold" if q["mode"] == "panic" else "broken", f"{q['say']}، {tail}.", fee=f, at=q["close"])
        if c.get("bk"):
            c["bk"] = {**c["bk"], "state": "closed", "exit_px": px, "exit_ref": "out", "fee_out": f, "pl": c["pl"], "closed": q["close"]}
        meta["why"] = f"باع {count(n, True)} من {fund} بسعر الإغلاق {px:.2f}$، والنتيجة {c['pl']:+,.2f}$."
        T.log(st, "sell", f"{NAME}: بيع {count(n)} من {fund} بسعر الإغلاق {px:.2f} — {c['reason_ar']}: {c['note']} النتيجة {c['pl']:+,.2f} دولار ({c['pl_pct']:+.1f}٪).", fund)
        return c
    f = fee if fee is not None else T.fee_of("us", "stock", n, px)
    if q["kind"] == "add":
        p = next(x for x in st["positions"] if x["id"] == q["pid"])
        cost = round(n * px + f, 2)
        st["cash"] = round(st["cash"] - cost, 2)
        p["entry_px"] = round((p["entry_px"] * p["qty"] + px * n) / (p["qty"] + n), 4)
        p.update(qty=round(p["qty"] + n, 4), cost=round(p["cost"] + cost, 2), fee_in=round(p["fee_in"] + f, 2), spent=round(p["spent"] + n * px, 4), n=p["n"] + 1, last=q["sig"])
    else:
        p = T.buy(st, {"contract": fund, "symbol": fund, "name": f"ثلاثةُ أضعاف {q['idx']}", "type": "stock", "ask": px, "bid": px, "price": px, "stop": 0.0},
                  n, q["why"], src="dip", px=px, kind="stock", fee=f, at=q["close"])
        p.update(auto=True, managed=True, dip=True, mode=q["mode"], idx=q["idx"], n=1, plan=q["plan"], spent=round(n * px, 4), last=q["sig"], broke=False, legs=[])
        if q.get("bk"):
            p["bk"] = {"sleeve": "main", "state": "held"}
    p.update(bid=px, ask=px, S=px, peak=px, marked=q["close"], eod={"date": q["date"], "px": px})   # ‏D1261: أعلى سعرٍ منذ آخر دفعة — فما سبقها ليس ربحاً لمتوسّطٍ نزل
    p["legs"].append({"n": p["n"], "at": q["close"], "qty": n, "px": round(px, 4), "sig": round(q["sig"], 2), "fee": f})
    _bk(p)
    leg = f" (الدفعة {p['n']} من {len(CUM)})" if p["mode"] == "calm" else ""
    meta["why"] = f"اشترى {count(n, True)} من {fund} بسعر الإغلاق {px:.2f}${leg}."
    T.log(st, "buy", f"{NAME} ({MODES[p['mode']]}): شراء {count(n)} من {fund} بسعر الإغلاق {px:.2f}{leg} — {q['say']}. كلفةُ المركز {p['cost']:,.2f}$.", fund)
    return p


def part_of(st: dict, p: dict, n: int) -> dict:
    """ما يُغلق من المركز: كلُّه — أو ‏n من أسهمه مركزاً بنصيبه من الكلفة، والباقي قائمٌ بما بقي منها."""
    if n >= p["qty"]:
        return p
    k = n / p["qty"]
    part = {**p, "id": f"{p['id']}-{p.get('parts', 0) + 1}", "qty": n, "cost": round(p["cost"] * k, 2), "fee_in": round(p["fee_in"] * k, 2), **({"bk": dict(p["bk"])} if p.get("bk") else {})}
    p.update(qty=round(p["qty"] - n, 4), cost=round(p["cost"] - part["cost"], 2), fee_in=round(p["fee_in"] - part["fee_in"], 2), parts=p.get("parts", 0) + 1)
    _bk(p)
    _bk(part)
    st["positions"].append(part)
    return part


def _bk(p: dict) -> None:
    """ما للمركز في حساب IBKR — هو المركزُ نفسُه: عددُه وسعرُه وعمولتُه من التنفيذ."""
    if p.get("bk"):
        p["bk"].update(fill_qty=int(p["qty"]), fill_px=p["entry_px"], fee_in=p["fee_in"])

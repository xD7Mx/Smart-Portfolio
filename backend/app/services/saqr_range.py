"""‏D1105 — «النطاقُ اليوميّ» لصقر الأمريكيّ: في يوم القوّة يشتري بعد الإغلاق نطاقاً يُحسم عند إغلاق الجلسة القادمة.

المالك 2026-12-22: «صقر سيدخل 14 صفقة بالسنة وأنا لا أريد ذلك، أريد نتائجَ يوميةً وأسبوعيةً على الأقلّ» ثمّ «أريد سرعةً عاليةً في النموّ ولو أمكن من أوّل أسبوع».

الأداةُ عقدان من ‏XSPBW (عقدُ Cboe الثنائيّ على XSP، ‏S&P 500 ÷ 10): الأوّلُ يدفع 100$ إن أُغلق المؤشّرُ عند حدّه الأدنى فأعلى، والثاني 100$ إن أُغلق دون حدّه الأعلى.
فأحدُهما يدفع دائماً، والاثنان معاً إن أُغلق المؤشّرُ داخل النطاق. والخسارةُ معروفةٌ يومَ الشراء ولا تزيد.

  الإشارةُ عند الإغلاق الرسميّ: ‏S&P 500 فوق متوسّط 200 يوم، وعند أعلى إغلاقٍ في عشرين جلسة (نحو 44 يوماً في السنة).
  النطاقُ للجلسة القادمة: من −0.64 إلى +0.47 من حركتها المتوقَّعة (‏0.9 × VIX1D ÷ √252)، بدرجاتٍ صحيحة تُقرَّب إلى الخارج.
  السعرُ: حدٌّ أعلى لكلّ عقدٍ هو أدنى نسبةِ تحقّقٍ قيست لبُعده في العهدين (1990–2012 · 2013–2026) ناقص سنتين — وما طلب السوقُ أكثرَ منه لا يُشترى.
  الحجمُ: أكبرُ خسارةٍ للصفقة عُشرُ المحفظة، أو نطاقٌ واحدٌ ما دامت خسارتُه دون 15٪ منها. ولا يُفتح ومسارُ الارتداد في مركز.
  الانطلاق (‏D1115 · ‏H079): دون 400$ نطاقٌ واحدٌ ما كفى النقد، وإلا فعقدٌ واحدٌ عند −1 فأعلى (نحو 88$) — فلا تقف محفظةٌ صغيرةٌ بعد خسارتين.

ويُشترى بين 16:02 و16:14 بتوقيت نيويورك (العقدُ يُتداول حتى 16:15)، ويُحسم بإغلاق المؤشّر الرسميّ في الجلسة القادمة بلا أمرِ بيعٍ ولا عمولة.
القياسُ في ‏scripts/research/saqr_paths/range_daily.py (‏H070 · ‏H071)، والحارسُ ‏scripts/audit/range_d1105.py. ولا يعمل على الحساب الأساسيّ.

‏D1107: وفي محفظة التجارب محاكاةٌ بلا أمر: القاعدةُ والحدّان والحجمُ كما هي، والسعرُ عرضُ IBKR الحقيقيُّ للعقدين (متأخّرٌ ربعَ ساعة) كما كان في دقائق الشراء —
متى كان عند الحدّ فأدنى سُجّلت به، وإلا قيل لماذا لم تُسجَّل. ولا سعرَ سواه.
"""
from __future__ import annotations

import asyncio
import math
from datetime import datetime, timedelta

IDX, VOL, SYM = "^GSPC", "^VIX1D", "XSPBW"
SMA_N, HIGH_N = 200, 20
VOL_K, DOWN, UP = 0.9, 0.64, 0.47               # حركةُ الجلسة المتوقَّعة من VIX1D، وحدّا النطاق بوحدتها
EDGE = 0.02                                     # هامشُنا في السعر دون نسبة التحقّق المقيسة
# نسبُ التحقّق المقيسة (الأدنى من العهدين) كلَّ 0.05 من الحركة المتوقَّعة: الإغلاقُ عند الحدّ الأدنى فأعلى من −1.40 إلى −0.60، ودون الحدّ الأعلى من +0.45 إلى +1.30
LOW = (-1.40, (.952, .947, .942, .935, .927, .920, .918, .916, .910, .901, .888, .882, .873, .857, .840, .828, .814))
HIGH = (0.45, (.714, .740, .755, .777, .792, .804, .820, .828, .842, .854, .865, .880, .896, .903, .916, .921, .929, .937))
RISK, RISK_ONE, SPEND, MAX_SETS = 0.10, 0.15, 0.98, 6
FROM_M, TO_M = 2, 13                            # دقائقُ القرار والإرسال بعد الإغلاق
CUT_S, SETTLE_M, NEAR_M = 14 * 60 + 30, 20, 50  # إلغاءُ ما لم يُنفَّذ، ووقتُ الحسم — ومتى قارب الإغلاقُ حدّاً انتُظر رقمُه النهائيّ
FEE = 0.18                                      # عمولةُ العقد كما قالتها IBKR — لِما تأخّر خبرُ عمولته، ولمحفظة التجارب
QUOTE_M = 17, 29                                # ‏D1107: دقائقُ قراءة العرض المتأخّر ربعَ ساعة — يقول ما كان بين 16:02 و16:14
FULL = 400.0                                    # أصغرُ محفظةٍ يتّسع حدُّ خسارتها لنطاقٍ واحد
ONE_DOWN = 1.0                                  # ‏D1115: العقدُ الوحيدُ في الانطلاق — يُغلق المؤشّرُ عند −1 من حركته المتوقَّعة فأعلى (92٪ من 1,601 يوم)
ONE_MIN = 0.6                                   # وعرضُه دون هذا ليس سوقاً: أدنى ما قيس من نسبة تحقّقه 81٪
START = 95.0                                    # أصغرُ ما يشتري هذا العقدَ وعمولتَه
NAME = "النطاق اليومي"


# ══ دوالُّ صافية ══

def watch(closes: list[float]) -> dict:
    """مستوى الشراء من إغلاقات ما قبل اليوم: أعلى إغلاقٍ في تسع عشرة جلسة، ومتوسّطُ ما يجعل اليومَ فوق متوسّط 200 يوم."""
    avg, top = sum(closes[-(SMA_N - 1):]) / (SMA_N - 1), max(closes[-(HIGH_N - 1):])
    return {"avg": avg, "top": top, "line": max(avg, top)}


def strong(closes: list[float], px: float) -> bool:
    w = watch(closes)
    return px > w["avg"] and px >= w["top"]


def cap(table: tuple, x: float) -> float | None:
    """أعلى سعرٍ يُدفع لعقدٍ بُعدُه ‏x من الحركة المتوقَّعة — وNone خارج ما قيس."""
    x0, p = table
    i = (x - x0) / 0.05
    if not 0 <= i <= len(p) - 1:
        return None
    a = min(int(i), len(p) - 2)
    return math.floor((p[a] + (p[a + 1] - p[a]) * (i - a) - EDGE) * 100 + 1e-9) / 100


def plan(px: float, vol: float) -> dict | None:
    """نطاقُ الجلسة القادمة من إغلاق المؤشّر وVIX1D: حدّاه بدرجات XSP الصحيحة، وأعلى ما يُدفع لكلٍّ منهما."""
    if not 4 < vol < 100 or px <= 0:
        return None
    s, x = VOL_K * vol / 100 / math.sqrt(252), px / 10
    lo, hi = math.floor(x * math.exp(-DOWN * s) + 1e-9), math.ceil(x * math.exp(UP * s) - 1e-9)
    cl, ch = cap(LOW, math.log(lo / x) / s), cap(HIGH, math.log(hi / x) / s)
    return None if cl is None or ch is None else {"lo": lo, "hi": hi, "cl": cl, "ch": ch}


def sets(eq: float, cash: float, cl: float, ch: float) -> int:
    """كم نطاقاً: أكبرُ خسارةٍ (الكلفةُ عند الحدّين ناقص ما يدفعه أحدُهما دائماً) عُشرُ المحفظة — أو واحدٌ ما دامت دون 15٪ منها."""
    worst = 100 * (cl + ch - 1)
    k = int(RISK * eq / worst)
    if k < 1 and worst <= RISK_ONE * eq:
        k = 1
    return max(0, min(k, int(SPEND * cash / (100 * (cl + ch))), MAX_SETS))


def one(px: float, vol: float) -> dict | None:
    """‏D1115: العقدُ الوحيدُ حين لا يكفي النقدُ لنطاق — حدُّه الأدنى وحده، أبعدَ قليلاً، وبحدّ سعرٍ من الجدول نفسِه."""
    if not 4 < vol < 100 or px <= 0:
        return None
    s, x = VOL_K * vol / 100 / math.sqrt(252), px / 10
    lo = math.floor(x * math.exp(-ONE_DOWN * s) + 1e-9)
    c = cap(LOW, math.log(lo / x) / s)
    return None if c is None else {"k": lo, "cap": c}


def choose(eq: float, cash: float, k: dict, px: float, vol: float) -> tuple[int, list[tuple]]:
    """كم ومن أيّ عقد: النطاقُ بحجمه — وما دام حدُّ الخسارة لا يتّسع لنطاق (‏D1115، نحو 400$ فأدنى) فنطاقٌ واحدٌ ما كفى النقد، وإلا فالعقدُ الوحيد، وإلا فلا شيء."""
    both = [("C", k["lo"], k["cl"]), ("P", k["hi"], k["ch"])]
    n = sets(eq, cash, k["cl"], k["ch"])
    if n or (eq >= FULL and 100 * (k["cl"] + k["ch"] - 1) <= RISK_ONE * eq):
        return n, both
    if 100 * (k["cl"] + k["ch"]) <= SPEND * cash:
        return 1, both
    o = one(px, vol)
    return (1, [("C", o["k"], o["cap"])]) if o and 100 * o["cap"] <= SPEND * cash else (0, both)


def paid(sides: list[dict], px: float) -> int:
    """كم عقداً دفع: ‏XSP عُشرُ المؤشّر بخانتين، والأوّلُ يدفع عند حدّه فأعلى والثاني دونه."""
    x = round(px / 10, 2)
    return sum(1 for s in sides if (x >= s["k"] if s["right"] == "C" else x < s["k"]))


def say(sides: list[dict]) -> str:
    """النطاقُ بنقاط S&P 500: «بين 7,310 و7,380» · «عند 7,310 فأعلى» · «دون 7,380»."""
    k = {s["right"]: f"{s['k'] * 10:,.0f}" for s in sides}
    return f"بين {k['C']} و{k['P']}" if len(k) == 2 else f"عند {k['C']} فأعلى" if "C" in k else f"دون {k['P']}"


def dm(day: str) -> str:
    return f"{int(day[8:10])}/{int(day[5:7])}"


def sized(n: int, legs: int = 2) -> str:
    if legs == 1:
        return "عقد واحد" if n == 1 else "عقدين" if n == 2 else f"{n} عقود"
    return "نطاق واحد" if n == 1 else "نطاقين" if n == 2 else f"{n} نطاقات"


# ══ الدفتر ══

def mine(st: dict) -> list[dict]:
    return [p for p in st["positions"] if p.get("rng")]


def on(st: dict) -> bool:
    from app.services.saqr_trader import cfg, is_us
    return is_us(st) and bool(cfg(st).get("rng"))


def ripe(p: dict, now: datetime) -> bool:
    return now >= datetime.fromisoformat(p["close"]) + timedelta(minutes=SETTLE_M)


def _today(now: datetime) -> str:
    from app.services.market_session import NY
    return now.astimezone(NY).date().isoformat()


def _after(now: datetime, clock: tuple[datetime, datetime]) -> bool:
    return clock[1] + timedelta(minutes=FROM_M) <= now < clock[1] + timedelta(minutes=TO_M)


def due(st: dict, now: datetime, clock: tuple[datetime, datetime] | None) -> bool:
    """هل للدقيقة عملٌ هنا: أمرٌ ينتظر تنفيذَه، أو صفقةٌ حان حسمُها، أو قرارُ اليوم في وقته."""
    if st.get("rng_q") or any(ripe(p, now) for p in mine(st)):
        return True
    m = st.get("rng_meta") or {}
    return bool(clock) and _after(now, clock) and on(st) and not (m.get("date") == _today(now) and m.get("done"))


def in_order(st: dict, now: datetime) -> bool:
    """أمرُ شراءٍ لم يُعرف ما نُفّذ منه — فلا تبدأ محفظةٌ جديدةٌ قبله. ولا يحبس أمرٌ عالقٌ المالكَ أكثرَ من يوم."""
    q = st.get("rng_q")
    return bool(q) and now < datetime.fromisoformat(q["close"]) + timedelta(days=1)


# ══ القراءة ══

async def read(now: datetime, end: datetime | None = None) -> tuple[dict | None, str]:
    """إغلاقاتُ S&P 500 قبل اليوم وسعرُه الآن وVIX1D — أو سببُ التعذّر. ومتى مُرّر وقتُ الإغلاق (‏end) فالسعرُ سعرُ إغلاق اليوم لا قبله."""
    from app.services.live_quote import must_quotes as yahoo_quotes
    from app.services.market_data import market_service as M
    from app.services.market_session import NY
    from app.services.saqr_rebound import _next_day
    try:
        bars, q = await asyncio.gather(asyncio.wait_for(M.get_bars(IDX, "1d"), 40), asyncio.wait_for(yahoo_quotes([IDX, VOL]), 15))
    except Exception as e:                                        # noqa: BLE001
        return None, f"تعذّرت قراءة S&P 500 ({type(e).__name__})."
    today = now.astimezone(NY).date()
    hist = {str(b["date"])[:10]: float(b["close"]) for b in bars or [] if str(b.get("date"))[:10] < today.isoformat() and isinstance(b.get("close"), (int, float))}
    row, vrow = (q or {}).get(IDX) or {}, (q or {}).get(VOL) or {}
    need = [_next_day(today, -1)]
    while len(need) < 5:
        need.append(_next_day(need[-1], -1))
    prev, px, at = row.get("regularMarketPreviousClose"), row.get("regularMarketPrice"), row.get("regularMarketTime")
    if need[0].isoformat() not in hist and isinstance(prev, (int, float)):
        hist[need[0].isoformat()] = float(prev)
    if len(hist) < SMA_N + 50 or any(x.isoformat() not in hist for x in need):
        return None, "تاريخ S&P 500 اليومي ناقص."
    if isinstance(prev, (int, float)) and abs(hist[need[0].isoformat()] / prev - 1) > 0.002:
        return None, "إغلاق أمس لمؤشر S&P 500 يختلف بين مصدرين."
    fresh = isinstance(px, (int, float)) and isinstance(at, (int, float)) and datetime.fromtimestamp(at, NY).date() == today
    if end is not None and fresh:
        fresh = at >= end.timestamp() - 1 or now >= end + timedelta(minutes=5)
    v, vat = vrow.get("regularMarketPrice"), vrow.get("regularMarketTime")
    # ‏VIX1D يصل متأخّراً ربعَ ساعة — وانحرافُه 10–20٪ لا يغيّر النتيجةَ المقيسة، فيُقبل ما قيل في آخر أربعين دقيقةً من الجلسة
    vok = isinstance(v, (int, float)) and isinstance(vat, (int, float)) and (end is None or vat >= end.timestamp() - 40 * 60)
    return {"closes": [hist[x] for x in sorted(hist)], "px": float(px) if fresh else None, "seen": px, "vol": float(v) if vok else None}, ""


async def close_of(day: str, end: datetime, now: datetime) -> float | None:
    """إغلاقُ المؤشّر الرسميّ في يومه: من السعر الحيّ بعد الإغلاق، ومن التاريخ اليوميّ في يومٍ لاحق."""
    from app.services.live_quote import must_quotes as yahoo_quotes
    from app.services.market_data import market_service as M
    try:
        if _today(now) == day:
            r = (await asyncio.wait_for(yahoo_quotes([IDX]), 15)).get(IDX) or {}
            px, at = r.get("regularMarketPrice"), r.get("regularMarketTime")
            return float(px) if isinstance(px, (int, float)) and isinstance(at, (int, float)) and at >= end.timestamp() - 1 else None
        bars = await asyncio.wait_for(M.get_bars(IDX, "1d"), 40)
        return next((float(b["close"]) for b in bars or [] if str(b.get("date"))[:10] == day and isinstance(b.get("close"), (int, float))), None)
    except Exception:                                             # noqa: BLE001 — تُعاد في الدقيقة التالية
        return None


# ══ الدقيقةُ بعد الإغلاق ══

async def step(st: dict, now: datetime, clock: tuple[datetime, datetime] | None) -> None:
    """تُحسم صفقةُ الجلسة، ثمّ يُقرأ ما نُفّذ من أمر الليلة، ثمّ يُقرَّر نطاقُ الغد مرّةً واحدة."""
    await settle(st, now)
    if st.get("rng_q"):
        await (asked if st["rng_q"].get("sim") else follow)(st, now)
    elif clock and _after(now, clock) and on(st):
        await decide(st, now, clock)


def _meta(st: dict, now: datetime) -> dict:
    m, today = st.get("rng_meta") or {}, _today(now)
    st["rng_meta"] = m if m.get("date") == today else {"date": today, **({"next": m["next"]} if m.get("next") else {})}
    return st["rng_meta"]


async def decide(st: dict, now: datetime, clock: tuple[datetime, datetime]) -> None:
    from app.services import broker_ibkr as BK
    from app.services import broker_mirror as BM
    from app.services import saqr_rebound as RB
    from app.services import saqr_trader as T
    meta = _meta(st, now)
    if meta.get("done"):
        return
    if not st.get("on"):
        meta.update(done=True, do="blocked", why="صقر موقوف: لا صفقات جديدة.")
        return
    if st.get("dip_q"):                                           # مزادُ الإغلاق لم يُسجَّل بعد — ومنه يُعرف النقدُ والمركز
        meta["why"] = "ينتظر تسجيل مزاد الإغلاق."
        return
    if RB.pos_of(st) or any(c.get("dip") and _today(datetime.fromisoformat(c["closed"])) == meta["date"] for c in (st.get("closed") or [])[:5]):
        meta.update(done=True, do="busy", why="مال المحفظة في مركز الارتداد: لا نطاق للغد.")
        return
    d, err = await read(now, clock[1])
    meta.update(at=T._iso(), err=err or None)
    last = now >= clock[1] + timedelta(minutes=TO_M - 1)
    if d is None or d["px"] is None or d["vol"] is None:
        meta["why"] = err or ("لم يصل إغلاق S&P 500 بعد." if d["px"] is None else "لم تصل قراءة VIX1D بعد.")
        if last:
            meta.update(done=True, do="failed")
            T.log(st, "error", f"{NAME}: لا قرار الليلة — {meta['why']}")
        return
    px, w = d["px"], watch(d["closes"])
    meta.update(px=round(px, 2), line=round(w["line"], 2), avg=round(w["avg"], 2), top=round(w["top"], 2), vol=round(d["vol"], 2))
    if not strong(d["closes"], px):
        meta.update(done=True, do="none", why=f"أُغلق S&P 500 عند {px:,.2f} دون {w['line']:,.2f}: لا نطاق للغد.")
        return
    k = plan(px, d["vol"])
    if not k:
        meta.update(done=True, do="none", why=f"قراءة VIX1D ({d['vol']:.2f}) خارج المدى المقيس: لا نطاق للغد.")
        return
    n, pick = choose(T.equity(st), st["cash"], k, px, d["vol"])
    if not n:
        meta.update(done=True, do="small", why=f"النقد {st['cash']:,.2f}$ لا يكفي {'نطاقاً واحداً' if T.equity(st) >= FULL else 'عقداً واحداً'}: لا صفقة.")
        return
    way, sim = BM.channel(st, "BUY"), BM.acct_of(st) == "sim" and BK.configured()
    if way != "broker" and not sim:
        meta.update(done=True, do="blocked", why=BM.mismatch(st) or {"ledger": "أسعار النطاق من IBKR وحده، والحساب غير مربوط.", "readonly": "حساب IBKR الأساسي مربوط للقراءة: لا أوامر حتى تفتحها."}
                    .get(way, "أوامر صقر إلى IBKR موقوفة: لا مشتريات حتى تُفعَّل من الإعدادات."))
        T.log(st, "alert", f"{NAME}: {meta['why']}")
        return
    nxt = RB._next_day(datetime.fromisoformat(meta["date"]).date(), 1)
    legs = [{"right": r, "k": x, "cap": c, **({} if sim else {"ref": BM.ref("main", f"rg-{meta['date']}-{r}", "in")})} for r, x, c in pick]
    st["rng_q"] = q = {"date": meta["date"], "close": clock[1].isoformat(), "exp": nxt.isoformat(), "end": T.us_clock(datetime.combine(nxt, datetime.min.time(), clock[1].tzinfo) + timedelta(hours=12))[1].isoformat(),
                       "px": round(px, 2), "vol": round(d["vol"], 2), "line": round(w["line"], 2), "qty": n, "legs": legs, **({"sim": True} if sim else {"acct": BM.acct_of(st), "bk": {"state": "retry"}})}
    meta.update(done=True, do="order")
    if sim:
        meta["why"] = f"محاكاة {sized(n, len(legs))}: S&P 500 {say(legs)} لجلسة {dm(q['exp'])}، وتُسجَّل بأسعار IBKR متى وصلت، وهي متأخرة ربع ساعة."
        T.log(st, "info", f"{NAME}: {meta['why']}")
        return
    T.save(st)                                                    # الأمرُ في الدفتر قبل أن يخرج — فلا أمرَ عند IBKR لا يعرفه صقر
    await _send(st, meta, q)


async def _send(st: dict, meta: dict, q: dict) -> None:
    from app.services import broker_ibkr as BK
    from app.services import saqr_trader as T
    for g in q["legs"]:                                           # بعلامته نفسِها في كلّ إعادة — فلا أمرَ ثانياً إن وصل الأوّلُ وضاع ردُّه
        if not g.get("sent"):
            res, err = await BK.place({"sec": "BIN", "acct": q.get("acct") or "paper", "sym": SYM, "expiry": q["exp"].replace("-", ""), "strike": float(g["k"]), "right": g["right"], "ref": g["ref"], "side": "BUY", "qty": q["qty"],
                                       "kind": "LMT", "lmt": g["cap"]})
            g.update({"sent": T._iso(), "err": None} if res is not None else {"err": err or "بلا سبب"})
    left = [g for g in q["legs"] if not g.get("sent")]
    head = f"أمر شراء {sized(q['qty'], len(q['legs']))}: S&P 500 {say(q['legs'])} لجلسة {dm(q['exp'])}"
    if left:
        meta["why"] = f"{head}، ولم يؤكَّد وصول {'عقده' if len(q['legs']) == 1 else 'أحد عقديه' if len(left) == 1 else 'عقديه'} إلى IBKR ({left[0]['err']})، ويُعاد خلال دقيقة."
        return
    q["bk"] = {"state": "sent"}
    meta["why"] = f"{head} بكلفة لا تتجاوز {100 * q['qty'] * sum(g['cap'] for g in q['legs']):,.0f}$."
    T.log(st, "info", f"{NAME}: {meta['why'][:-1]} — أُغلق المؤشّر عند {q['px']:,.2f}، أعلى إغلاق في {HIGH_N} جلسة وفوق متوسط 200 يوم.")


def _have(snap: dict, exp: str, g: dict) -> dict | None:
    e = exp.replace("-", "")
    return next((x for x in snap.get("positions") or [] if x.get("sym") == SYM and x.get("right") == g["right"] and str(x.get("expiry"))[:8] == e and abs(float(x.get("strike") or 0) - g["k"]) < 1e-6), None)


def filled(snap: dict, q: dict, today: bool) -> dict:
    """ما نُفّذ من كلّ عقد: (العدد، السعر، العمولة) — من تنفيذات اليوم، وفي يومٍ لاحقٍ ممّا يملكه الحسابُ وكلفتِه (وعمولتُه فيها)."""
    from app.services import broker_mirror as BM
    out, F = {}, BM._fills(snap)
    for g in q["legs"]:
        f = F.get(g["ref"])
        if f and f["qty"]:
            out[g["right"]] = (int(round(f["qty"])), f["px"], round(f["fee"], 2))
        elif not today and (x := _have(snap, q["exp"], g)) and x.get("avg"):
            out[g["right"]] = (min(int(x["qty"]), q["qty"]), round(float(x["avg"]) / 100, 4), 0.0)
    return out


async def follow(st: dict, now: datetime) -> None:
    """أمرُ الليلة حتى يكتمل أو تُغلق جلسةُ ما بعد الإغلاق — ثمّ يُلغى الباقي ويُسجَّل ما نُفّذ وحده."""
    from app.services import broker_ibkr as BK
    from app.services import broker_mirror as BM
    from app.services import saqr_trader as T
    if BM.mismatch(st) or (st["rng_q"].get("acct") or "paper") != BK.mode():   # ‏D1107: لا يُقرأ تنفيذُه ولا يُلغى في حسابٍ ليس حسابَه
        return
    q, meta = st["rng_q"], _meta(st, now)
    end = datetime.fromisoformat(q["close"])
    late, today = (now - end).total_seconds(), _today(now) == q["date"]
    if q["bk"]["state"] == "retry" and late < TO_M * 60 and not q.get("halted"):
        await _send(st, meta, q)
    gone = now >= datetime.fromisoformat(q["end"])                # انتهى العقدُ والبوّابةُ منقطعة — فلا مركزَ يدلّ على ما نُفّذ
    snap, _ = await BK.snapshot()
    if snap is None and not gone:
        return
    got = {} if snap is None else filled(snap, q, today)
    full = all(got.get(g["right"], (0,))[0] >= q["qty"] for g in q["legs"])
    if late < CUT_S and not q.get("halted") and (not full or not all(x[2] for x in got.values())):
        return                                                    # ينتظر التنفيذ — ثمّ العمولةَ، وتصل بعده بلحظات
    if not full and today and not q.get("cut"):
        q["cut"] = True
        await BK.cancel(q["legs"][0]["ref"].rsplit("-", 1)[0])    # يُقرأ ما نُفّذ قبل الإلغاء في الدقيقة التالية
        return
    st.pop("rng_q")
    bad = None if q.get("halted") else next((g["err"] for g in q["legs"] if g.get("err") and not g.get("sent")), None)
    if got:
        _book(st, T, meta, q, got, today)
        if bad:
            BM.fault(st, SYM, f"{NAME}: لم يصل أحد العقدين إلى IBKR ({bad})، فبقي الآخر وحده.", now)
        return
    lost = gone and not today
    meta.update(do="missed", why="لم يُشترَ النطاق: " + ("أُوقفت أوامر صقر إلى IBKR." if q.get("halted") else f"لم يصل الأمر إلى IBKR ({bad})." if bad
                else "طلب السوق سعراً فوق الحدّ." if today else "انقطعت البوابة حتى انتهى العقد، ولا يُعرف ما نُفّذ منه." if lost else "لا تنفيذ في الحساب."))
    if bad or lost:
        BM.fault(st, SYM, f"{NAME}: {meta['why']}", now)
    else:
        T.log(st, "info", f"{NAME}: {meta['why']}")


def pair(px) -> str:
    return " و".join(f"{x:.2f}$" for x in px)


def ask_of(x: dict) -> float | None:
    """عرضُ العقد إن كان عرضاً: بيانٌ متأخّر (3 · 4) — فالحيُّ في هذه الدقائق ليس من وقت الشراء — وبين الصفر والدولار الذي يدفعه، ولا عددَ صفرٌ معه."""
    a, n = x.get("ask"), x.get("ask_size")
    return float(a) if x.get("type") in (3, 4) and isinstance(a, (int, float)) and 0 < a <= 1 and n != 0 else None


async def asked(st: dict, now: datetime) -> None:
    """‏D1107: محفظةُ التجارب بلا وسيط — يُقرأ عرضُ العقدين من IBKR كلَّ دقيقةٍ في وقته، وكلُّ عقدٍ يُسجَّل بأوّل عرضٍ عند حدّه فأدنى وبما عُرض من عدد. وما لم يبلغ حدَّه لا يُسجَّل."""
    from app.services import broker_ibkr as BK
    from app.services import saqr_trader as T
    q, meta = st["rng_q"], _meta(st, now)
    late, open_ = (now - datetime.fromisoformat(q["close"])).total_seconds() / 60, _today(now) == q["date"]
    open_ = open_ and late < QUOTE_M[1]
    if open_ and late < QUOTE_M[0]:
        return
    if open_:
        rows, err = await BK.quotes([{"sym": SYM, "expiry": q["exp"].replace("-", ""), "strike": float(g["k"]), "right": g["right"]} for g in q["legs"]])
        asks = [ask_of(x) for x in rows or []]
        if rows is None:
            q["err"] = err
        elif all(asks) and sum(asks) < (1 if len(asks) == 2 else ONE_MIN):   # أحدُ العقدين يدفع دولاراً دائماً — فعرضان مجموعُهما دونه ليسا سوقاً
            q["err"] = "قراءة غير متسقة"
        else:
            for g, x, a in zip(q["legs"], rows, asks):
                g["seen"] = a or g.get("seen")
                if a and a <= g["cap"] + 1e-9 and not g.get("px"):
                    g.update(px=a, n=min(q["qty"], int(x.get("ask_size") or q["qty"])), at=T._iso())
        if not all(g.get("px") for g in q["legs"]):
            return
    st.pop("rng_q")
    got = {g["right"]: (g["n"], g["px"], round(FEE * g["n"], 2)) for g in q["legs"] if g.get("px")}
    if got:
        _book(st, T, meta, q, got, True)
        return
    seen, both = [g.get("seen") for g in q["legs"]], len(q["legs"]) == 2
    what = "العقدين" if both else "العقد"
    meta.update(do="missed", why="لم تُسجَّل صفقة النطاق: " + (f"طلب السوق {pair(seen)} {'للعقدين' if both else 'للعقد'} فوق الحدّ {pair(g['cap'] for g in q['legs'])}." if all(seen)
                else f"لم تصل أسعار {what} من IBKR ({q['err']})." if q.get("err") else f"لم تصل أسعار {what} من IBKR في وقتها."))
    T.log(st, "info", f"{NAME}: {meta['why']}")


def _book(st: dict, T, meta: dict, q: dict, got: dict, today: bool) -> None:
    """ما نُفّذ مركزاً في الدفتر: النطاقُ بعقديه، وما زاد في أحدهما مركزٌ بعقده وحده. وعمولةٌ لم يصل خبرُها تُسجَّل كما قالتها IBKR للعقد."""
    leg = {g["right"]: g for g in q["legs"]}
    both = min((got.get(r, (0,))[0] for r in leg), default=0)
    rows = [(both, tuple(leg))] if both else []
    rows += [(x[0] - both, (r,)) for r, x in got.items() if x[0] > both]
    out = []
    for n, rs in rows:
        sides = [{"right": r, "k": leg[r]["k"], "px": round(got[r][1], 4)} for r in rs]
        fee = round(sum(n * (got[r][2] / got[r][0] if got[r][2] else FEE if today else 0.0) for r in rs), 2)
        px = round(sum(s["px"] for s in sides), 4)
        p = T.buy(st, {"contract": f"{SYM} {q['exp']} " + " ".join(f"{s['k']:g}{s['right']}" for s in sides), "symbol": "S&P 500", "name": say(sides), "type": "range", "expiry": q["exp"], "ask": px, "bid": px,
                       "price": q["px"], "stop": 0.0},
                  n, [f"أُغلق S&P 500 عند {q['px']:,.2f}: أعلى إغلاق في {HIGH_N} جلسة وفوق متوسط 200 يوم.",
                      f"يربح إن أُغلق {say(sides)} في جلسة {dm(q['exp'])}، ويُحسم وحده بإغلاقها الرسمي.",
                      *([f"محاكاة بسعر عرض IBKR: {pair(s['px'] for s in sides)}."] if q.get("sim") else [])],
                  src="rng", px=px, kind="option", fee=fee, at=T._iso())
        p.update(auto=True, managed=True, rng=True, sides=sides, close=q["end"], v1d=q["vol"], win=round(100 * n * len(sides) - p["cost"], 2), loss=round(100 * n * (len(sides) - 1) - p["cost"], 2),
                 **({} if q.get("sim") else {"bk": {"sleeve": "main", "state": "held", "fill_qty": n, "fill_px": px, "fee_in": fee}}))
        out.append(p)
        T.log(st, "buy", f"{NAME}: شراء {sized(n, len(sides))} على S&P 500 {say(sides)} لجلسة {dm(q['exp'])} بكلفة {p['cost']:,.2f}$ — الربح {p['win']:+,.2f}$ أو الخسارة {p['loss']:+,.2f}$.")
    p = out[0]
    meta.update(do="open", why=f"اشترى {sized(int(p['qty']), len(p['sides']))}: S&P 500 {p['name']} لجلسة {dm(q['exp'])} بكلفة {p['cost']:,.2f}$.")
    day = st.setdefault("day", {})
    day["new"] = int(day.get("new") or 0) + 1


def mark(p: dict, snap: dict, at: str) -> None:
    """قيمةُ النطاق الآن كما تسعّره IBKR — وقراءةٌ ناقصةٌ أو مستحيلة (أحدُ عقديه يدفع دائماً) لا تُؤخذ، فيبقى آخرُ سعرٍ معروف."""
    px = [(_have(snap, p["expiry"], s) or {}).get("px") for s in p["sides"]]
    if any(not isinstance(x, (int, float)) or not 0 < x <= 1 for x in px):
        return
    v = round(sum(px), 4)
    if len(px) == 1 or v >= 0.9:
        p.update(bid=v, marked=at)


async def settle(st: dict, now: datetime) -> list[dict]:
    """يُحسم النطاقُ بإغلاق جلسته الرسميّ: عقدٌ يدفع 100$ أو الاثنان — بلا أمرٍ ولا عمولة."""
    from app.services import saqr_trader as T
    done = []
    for p in [x for x in mine(st) if ripe(x, now)]:
        end = datetime.fromisoformat(p["close"])
        px = await close_of(p["expiry"], end, now)
        if px is None or (_today(now) == p["expiry"] and now < end + timedelta(minutes=NEAR_M) and min(abs(px - s["k"] * 10) for s in p["sides"]) < 1):
            continue
        n = paid(p["sides"], px)
        inside = n == len(p["sides"])
        c = T.sell(st, p["id"], float(n), "settled", f"أُغلق S&P 500 عند {px:,.2f} {'داخل النطاق' if inside else 'خارج النطاق'}.", fee=0.0, at=p["close"])
        c.update(S=round(px, 2))
        if c.get("bk"):
            c["bk"] = {**c["bk"], "state": "closed", "exit_px": float(n), "exit_ref": "settle", "fee_out": 0.0, "pl": c["pl"], "closed": p["close"]}
        _meta(st, now)["last"] = {"date": p["expiry"], "px": round(px, 2), "in": inside, "pl": c["pl"], "name": p["name"]}
        T.log(st, "sell", f"{NAME}: أُغلق S&P 500 عند {px:,.2f} {'داخل النطاق' if inside else 'خارج النطاق'} ({p['name']}) — النتيجة {c['pl']:+,.2f}$ ({c['pl_pct']:+.1f}٪).")
        done.append(c)
    return done


# ══ ما يُعرض ══

async def look(st: dict, now: datetime) -> None:
    """في كلّ دورةٍ والسوقُ مفتوح: أين المؤشّرُ من مستوى الشراء — للعرض وحده، والقرارُ يقرأ من جديدٍ بعد الإغلاق."""
    from app.services import saqr_trader as T
    if not (on(st) or mine(st)):
        return
    meta = _meta(st, now)
    d, err = await read(now)
    meta.update(at=T._iso(), err=err or None)
    if d and isinstance(d["seen"], (int, float)):
        w = watch(d["closes"])
        meta.update(px=round(float(d["seen"]), 2), line=round(w["line"], 2), avg=round(w["avg"], 2), top=round(w["top"], 2))


def levels_due(st: dict, now: datetime) -> bool:
    from app.services.saqr_rebound import around
    a = around(now)
    return bool(a) and on(st) and now >= a[1] + timedelta(minutes=SETTLE_M) and ((st.get("rng_meta") or {}).get("next") or {}).get("from") != a[0].isoformat()


async def levels(now: datetime) -> dict | None:
    """مستوى شراء الجلسة القادمة من إغلاقات المؤشّر حتى آخر جلسة — ولا شيءَ على تاريخٍ ناقصٍ أو إغلاقٍ لم يصل."""
    from app.services.market_data import market_service as M
    from app.services.market_session import RY
    from app.services.saqr_rebound import _next_day, around
    if not (a := around(now)):
        return None
    last, end, nxt, nxt_end = a
    px = await close_of(last.isoformat(), end, now)
    try:
        bars = await asyncio.wait_for(M.get_bars(IDX, "1d"), 40)
    except Exception:                                             # noqa: BLE001 — تُعاد في الدقيقة التالية
        return None
    hist = {str(b["date"])[:10]: float(b["close"]) for b in bars or [] if str(b.get("date"))[:10] < last.isoformat() and isinstance(b.get("close"), (int, float))}
    need = [_next_day(last, -1)]
    while len(need) < 4:
        need.append(_next_day(need[-1], -1))
    if px is None or len(hist) < SMA_N + 50 or any(x.isoformat() not in hist for x in need):
        return None
    w = watch([hist[x] for x in sorted(hist)] + [px])
    return {"from": last.isoformat(), "date": nxt.isoformat(), "at": (nxt_end + timedelta(minutes=FROM_M)).astimezone(RY).strftime("%H:%M"), "px": round(px, 2),
            "line": round(w["line"], 2), "avg": round(w["avg"], 2), "top": round(w["top"], 2)}


def view(st: dict) -> dict | None:
    """حالُ النطاق كما تقرؤه اللوحة — ومعه أمرُه المعلَّق إن وُجد."""
    m, q = st.get("rng_meta"), st.get("rng_q")
    if not q:
        return m
    return {**(m or {}), "order": {"qty": q["qty"], "name": say(q["legs"]), "exp": q["exp"], "cost": round(100 * q["qty"] * sum(g["cap"] for g in q["legs"]), 2)}}

"""‏D1160 — مسارُ CVD D7M على الحساب التجريبيّ: لونُ مؤشّر المالك يختار الجهة، ولكلّ لونٍ عقدُه، ودفترٌ وحدَه من 250$.

المالك 2026-12-24: «لو كان اخضر يقدم الكول على البوت او العكس… والهدف هو تغليب الايام الرابحة على الخاسرة»، ثمّ «ابنِ مسار CVD D7M».

القاعدةُ مجمَّدةٌ كما قيست (‏H178 — ‏scripts/research/saqr_paths/cvd_pair.py): أوّلُ شمعةٍ بين 10:10 و12:00 يجتمع فيها لونُ CVD على 30 دقيقة بهايكن آشي، ودلتا اليوم في جهته وقوّتُها مثلُ
ونصفُ وسيطها في الوقت نفسِه من آخر أربعين يوماً، وخمسٌ على الأقلّ من القراءات السبع (المحور والأطر). وأوّلُ لونٍ في اليوم وحدَه.
- أخضر ⇐ عقدا XSP معاً لليوم نفسِه، تحت السعر بنصف ما بقي من حركة اليوم، إلى الإغلاق الرسميّ بلا أمر بيع: يربح ما لم يهبط المؤشّرُ دون الحدّ. عرضُه نقطتان ما كفى الرصيد، ثمّ نقطة.
- أحمر ⇐ بوتٌ واحدٌ على SPY ليومه دون السعر 0.25٪، بلا هدفٍ ولا وقف، ويُباع قبل الإغلاق بخمس دقائق (وعقدُ الصندوق يُسلَّم أسهماً، فلا يبقى إلى الانتهاء).
- والأحمرُ لا يُشترى إلا وأسبوعُ المؤشّر هابطٌ بهايكن آشي حتى إغلاق أمس (‏D1161 — شرطُ المالك «الاطار الاسبوعي… وتحته نستهدف البوت»، ‏H183): في الأسبوع الصاعد خسر البوتُ في أربعٍ من خمس عيّنات، ومتوسّطُه ‏−10٪.
- ومن الأخضر أيضاً الدايفرجنسُ الخفيُّ مع الترند (‏D1162 — المالك «ادخل مؤشر rsi المدمج مع الترند… والدايفرجنس» ثمّ «أي شي يفيد وينجح اضفه بشكل مباشر»، ‏H185): قاعان صاعدان في السعر وRSI عند
  الثاني أدنى، والسعرُ فوق متوسّط 200 شمعة على 5 دقائق، والأسبوعُ صاعد، حتى 13:55. وأوّلُ أخضرَ من الإشارتين يشتري العقدين نفسَهما، وأحمرُ الأسبوع الصاعد لا يمنعه.
- ورصيدُ الـ250$ للأخضر، ونتيجةُ الأحمر تُعدّ وحدَها: ثمنُ البوت من مال الأخضر استنزف 250$ في ستٍّ من كلّ عشر بداياتٍ بدل اثنتين ونصف. ومتى نفد الرصيدُ سُجّلت الدورةُ وبدأت التالية من 250$.
- هامشُ الأخضر ضيّق، وثمنُه في القياس محسوب: فما زاد فوقه على ربحه المقيس في السنوات التي لم تُرَ (‏OVER) لا يُدفع، ويُسجَّل المحسوبُ بجانب المنفَّذ.
- للتجريبيّ وحدَه، ويقف بإيقاف المالك الأوامرَ أو فكّه الربط. وعقداه لليوم نفسِه قد يقاصّان عقودَ الامتحان المنتهيةَ اليوم — فيُنقصهما كلُّ دفترٍ قبل أن يقرأ مراكزَه (‏SS.others).
"""
from __future__ import annotations

import asyncio
import math
import os
from datetime import datetime, timedelta
from statistics import median

from app.services import broker_flow as FL
from app.services import broker_hunt as HU
from app.services import broker_ibkr as BK
from app.services import broker_mirror as BM
from app.services import saqr_range as RG
from app.services import saqr_spread as SS

FROM, TO = 610, 720                                                    # أوّلُ إغلاق شمعةٍ يُسأل عنده وآخرُه، بدقائق اليوم في نيويورك
NEED, TIMES = 5, 1.5                                                   # صافي القراءات السبع · قوّةُ الدلتا من وسيطها
BACK, LEAST, FULL = 40, 20, 77                                         # أيّامُ الوسيط (ومزوّدُ الشموع يعطي ستّين)، وأقلُّ ما يكفي منها، وشموعُ اليوم الكامل
START, WIDTHS, FAR, OVER = 250.0, (2, 1), .5, .025                     # بدايةُ الرصيد · عرضُ العقدين · بُعدُ الحدّ بما بقي من حركة اليوم · الزيادةُ على المحسوب لكلّ نقطة
LOW = 90.0                                                             # دون هذا لا يكفي لأصغر أمر
RED, SELL_AT, LAST = .0025, "15:55", 4                                 # البوت: بُعدُه، ووقتُ بيعه، والدقائقُ الأخيرةُ التي يُعاد فيها إن لم يُبَع
DIV_TO, RSI, TREND, LEFT, RIGHT, GAP = 835, 14, 200, 3, 2, (5, 40)     # الدايفرجنس: آخرُ إغلاقٍ له · RSI والمتوسّط · القاعُ أدنى من ثلاثٍ قبله واثنتين بعده · ما بين القاعين
WEEKS = 8                                                              # أقلُّ ما يُقرأ به لونُ الأسبوع، وعنده يذوب أثرُ أوّل شمعة
LATE_S, SEND_S, FEE_S = 11 * 60, 5 * 60, 180                           # إشارةٌ فات سعرُها · أمرٌ لم يصل · أقصى انتظارٍ لخبر العمولة
_BUSY = asyncio.Lock()


def _path() -> str:
    d = os.path.join(os.environ.get("SP_STATE_DIR", "/app/storage"), "saqr")
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, "broker_cvd.json")


def load(path: str | None = None) -> dict:
    """‏pairs أوامرُ الأخضر · ‏rows بوتاتُ الأحمر بصيغة الصيد · ‏days ما قاله المؤشّرُ كلَّ يوم."""
    from app.core.state_file import load_json
    return {"n": 1, "cash": START, "pairs": [], "rows": [], "days": [], "past": [], "why": None, **load_json(path or _path())}


def save(d: dict, path: str | None = None) -> None:
    from app.core.state_file import save_json
    for k in ("pairs", "rows", "days"):
        d[k] = d[k][-300:]
    save_json(path or _path(), d)


def _of(d: dict, *states: str) -> list[dict]:
    return [r for r in d["pairs"] if r["state"] in states]


def _cost(r: dict) -> float:
    return 100 * r["px"] * r["qty"] + r["fee"]


def view() -> dict | None:
    """لشاشة الوسيط: رصيدُ الأخضر ودورتُه وما ربح، ونتيجةُ الأحمر وحدَها، وآخرُ الأيّام بلونها."""
    return board(load()) if BK.configured() and not BK.live() else None


def board(d: dict) -> dict:
    red, done = HU.board(d), _of(d, "done")
    rows = [{"date": r["date"], "side": "green", "by": r.get("by"), "k": r["k"] * 10, "state": r["state"], "px": r.get("px"), "qty": r["qty"], "paid": r.get("paid"), "pl": r.get("pl")} for r in d["pairs"][-6:]]
    rows += [{"date": r["date"], "side": "red", "k": r["strike"], "state": r["state"], "px": r["px"], "qty": 1, "paid": None if r["out"] is None else round(100 * r["out"], 2), "pl": r["pl"]} for r in red["rows"]]
    return {"n": d["n"], "start": START, "value": round(d["cash"] + sum(_cost(r) for r in _of(d, "held")), 2), "green": {"n": len(done), "wins": sum(r["pl"] > 0 for r in done), "pl": round(sum(r["pl"] for r in done), 2)},
            "red": {k: red[k] for k in ("n", "wins", "pl")}, "why": d["why"], "past": d["past"][-4:][::-1], "rows": sorted(rows, key=lambda r: r["date"], reverse=True)[:6]}


def halted() -> list[str]:
    """أوقف المالكُ الأوامر أو فكّ الربط ⇐ علاماتُ ما لم يُنفَّذ من اللونين لتُلغى معه."""
    d = load()
    if rows := _of(d, "retry", "sent"):
        for r in rows:
            r["halted"] = True
        save(d)
    return [*(r["ref"] for r in rows), *HU.halted(load)]


# ══ الإشارة ══

def delta(o: float, h: float, lo: float, c: float, v: float) -> float:
    """دلتا الشمعة بنصّ مؤشّر المالك (‏frontend/src/lib/indicators.ts ‏cvdD7M): من فتائلها وجسمها."""
    wicks, body = (h - max(o, c)) + (min(o, c) - lo), abs(c - o)
    r = (.5 * (wicks + 2 * body) / (wicks + body) if wicks + body > 0 else 0) or .5
    return v * r if c >= o else -v * r


def _force(day: dict, upto: int) -> list[float | None]:
    """لكلّ شمعةٍ من اليوم: دلتاه المتراكمةُ من الافتتاح على حجمه المتراكم."""
    out, a, v = [None] * upto, 0.0, 0.0
    by = {(t.hour * 60 + t.minute - 575) // 5: x for t, x in day.items()}
    for k in range(upto):
        if k in by:
            a, v = a + delta(*by[k]), v + by[k][4]
        out[k] = a / max(v, 1.0)
    return out


def _colors(D: dict) -> list[tuple]:
    """لونُ CVD على 30 دقيقة بهايكن آشي عند إغلاق كلّ شمعةٍ منها: (الوقت، 1 أخضر و‎−1 أحمر)."""
    G: dict = {}
    for d in sorted(D):
        for t in sorted(D[d]):
            o, h, lo, c, v = D[d][t]
            m = (t.hour * 60 + t.minute - 575) // 30
            end = t.replace(hour=0, minute=0) + timedelta(minutes=600 + 30 * m)
            g = G.get(end)
            G[end] = (o, h, lo, c, v) if g is None else (g[0], max(g[1], h), min(g[2], lo), c, g[4] + v)
    out, cum, op, hc = [], 0.0, None, 0.0
    for end in sorted(G):
        was, cum = cum, cum + delta(*G[end])
        op, hc = (was if op is None else (op + hc) / 2), (was + cum) / 2
        out.append((end, (hc > op) - (hc < op)))
    return out


def week(bars: list[dict], now: datetime) -> int:
    """لونُ هايكن آشي لشمعة الأسبوع كما تُرى في الشارت عند إغلاق أمس: 1 صاعد و‎−1 هابط، و0 لا يُعرف."""
    from app.services.market_session import NY
    D, today, W = FL.days(bars, now), now.astimezone(NY).date(), {}
    for d in sorted(D):
        if d < today and len(D[d]) >= FULL:
            x = [D[d][t] for t in sorted(D[d])]
            o, h, lo, c = x[0][0], max(b[1] for b in x), min(b[2] for b in x), x[-1][3]
            g = W.get(k := (d.toordinal() - 1) // 7)
            W[k] = (o, h, lo, c) if g is None else (g[0], max(g[1], h), min(g[2], lo), c)
    if len(W) < WEEKS:
        return 0
    g, *rest = (W[k] for k in sorted(W))
    ho, hc = (g[0] + g[3]) / 2, sum(g) / 4
    for g in rest:
        ho, hc = (ho + hc) / 2, sum(g) / 4
    return (hc > ho) - (hc < ho)


def look(bars: list[dict], now: datetime) -> tuple[datetime | None, int, float | None, str | None]:
    """(إغلاقُ أوّل شمعةٍ اكتمل فيها لونُ اليوم، 1 أخضر و‎−1 أحمر، سعرُ SPY عندها، سببُ التعذّر)."""
    D = FL.days(bars, now)
    if err := FL.short(D, now):
        return None, 0, None, err
    ds, n = sorted(D), (TO - 570) // 5
    past = [_force(D[d], n) for d in ds[:-1] if len(D[d]) >= FULL][-BACK:]
    if len(past) < LEAST:
        return None, 0, None, "شموع SPY ناقصة"
    mine, col = _force(D[ds[-1]], n), _colors(D)
    for t, c, s in FL.reads(D):
        m = t.hour * 60 + t.minute
        if m > TO:
            break
        if m < FROM:
            continue
        k, side = (m - 575) // 5, next(x for end, x in reversed(col) if end <= t)
        z = mine[k]
        if side and z * side > 0 and side * sum(s) >= NEED and abs(z) >= TIMES * median(abs(p[k]) for p in past):
            return t, side, c, None
    return None, 0, None, None


def hidden(bars: list[dict], now: datetime) -> list[tuple]:
    """شموعُ اليوم التي اكتمل عندها دايفرجنسٌ خفيٌّ صاعدٌ مع الترند: (إغلاقُها، سعرُ SPY) — كما في القياس (‏rsi_trend.read)."""
    from app.services.market_session import NY
    D, today = FL.days(bars, now), now.astimezone(NY).date()
    seq = [(t, *D[d][t]) for d in sorted(D) if d == today or len(D[d]) >= FULL for t in sorted(D[d])]
    lo, c, n = [x[3] for x in seq], [x[4] for x in seq], len(seq)
    if n <= TREND:
        return []
    ema, rsi, up, dn = c[0], [50.0] * n, 0.0, 0.0
    trend = [False] * n
    for i in range(1, n):
        ema += 2 / (TREND + 1) * (c[i] - ema)
        trend[i], g = c[i] > ema, c[i] - c[i - 1]
        a = 1 / min(i, RSI)                                           # متوسّطٌ بسيطٌ لأوّل أربع عشرة، ثمّ وايلدر
        up, dn = up + a * (max(g, 0) - up), dn + a * (max(-g, 0) - dn)
        if i >= RSI:
            rsi[i] = 100 - 100 / (1 + up / dn) if dn > 0 else 100.0
    P = [i for i in range(LEFT, n - RIGHT) if lo[i] <= min(lo[i - LEFT:i]) and lo[i] < min(lo[i + 1:i + RIGHT + 1])]
    hit = [b + RIGHT for a, b in zip(P, P[1:]) if GAP[0] <= b - a <= GAP[1] and lo[b] > lo[a] and rsi[b] < rsi[a] and trend[b + RIGHT]]
    return [(seq[i][0], c[i]) for i in hit if seq[i][0].date() == today]


def first(bars: list[dict], now: datetime) -> tuple[datetime | None, int, float | None, str, int, str | None]:
    """إشارةُ اليوم: (وقتُها، الجهة، سعرُ SPY، ‏cvd أو ‏div، لونُ الأسبوع، سببُ التعذّر) — وبلا وقتٍ تبقى الجهةُ لونَ اليوم الذي لم يُشترَ."""
    at, side, c, err = look(bars, now)
    w = 0 if err else week(bars, now)
    if err or (side < 0 and w < 0):
        return at, side, c, "cvd", w, err
    got = [(at, c, "cvd")] if side > 0 else []
    if w > 0:
        got += [(t, x, "div") for t, x in hidden(bars, now) if FROM <= t.hour * 60 + t.minute <= DIV_TO]
    if not got:
        return None, side, None, "", w, None
    t, x, by = min(got, key=lambda g: g[0])                           # واللونُ أوّلاً متى اجتمعا
    return t, 1, x, by, w, None


# ══ الثمن ══

def _opt(S: float, K: float, w: float, call: bool) -> float:
    """ثمنُ العقد بما بقي من حركة اليوم، وميلُ التقلّب كما في القياس."""
    w = w * (1 - .08 * min(max(math.log(K / S) / w, -2.5), 2.5))
    n, d = (lambda z: .5 * (1 + math.erf(z / math.sqrt(2)))), math.log(S / K) / w + w / 2
    v = S * n(d) - K * n(d - w)
    return max(v if call else v - S + K, 0.0)


def pair(x: float, k: int, w: float, wide: int) -> float:
    """كلفةُ العقدين المحسوبةُ للسهم الواحد، ومعها سنتان للتنفيذ."""
    return _opt(x, k - wide, w, True) - _opt(x, k, w, True) + .02


def choose(px: float, vol: float, hours: float, cash: float) -> dict | None:
    """الحدُّ والعرضُ والثمنُ لأمر الأخضر — أعرضُ ما يكفيه الرصيد."""
    x, w = px / 10, FL.span(vol, hours)
    k = round(x * math.exp(-FAR * w))
    for wide in WIDTHS:
        est = pair(x, k, w, wide)
        cap = min(math.floor((est + OVER * wide) * 100 + 1e-9) / 100, wide - .01)
        if 100 * cap + SS.FEE <= cash:
            return {"k": k, "w": wide, "qty": 1, "est": round(est, 2), "cap": round(cap, 2)}
    return None


# ══ الأوامر ══

async def _send(d: dict, r: dict) -> None:
    res, err = await BK.place(SS.order(r, r))                     # بعلامته نفسِها في كلّ إعادة — فلا أمرَ ثانياً إن وصل الأوّلُ وضاع ردُّه
    r.update({"state": "sent", "err": None} if res is not None else {"state": "retry", "err": err or "بلا سبب"})
    save(d)


async def _pair(d: dict, r: dict, now: datetime) -> bool:
    """أمرُ الأخضر حتى يُنفَّذ أو يفوت سعرُه — ويعود بـTrue ما بقي ما يُنظر إليه بعد لحظات."""
    age = (now - datetime.fromisoformat(r["opened"])).total_seconds()
    if RG._today(now) != r["date"]:                               # انقطعت البوّابةُ يومَه حتى انتهى — فلا يُعرف ما نُفّذ، ولا تُختلق له نتيجة
        if r["state"] == "sent":
            r["state"] = "lost"
            _close(d, r["date"], "lost")
        else:
            r["state"] = "missed"
        save(d)
        return False
    if r["state"] == "retry":
        if not r.get("halted") and age <= SEND_S:
            await _send(d, r)
            return True
        r["state"], d["why"] = "missed", "أُوقفت الأوامر قبل التنفيذ." if r.get("halted") else f"لم يصل الأمر إلى الوسيط ({r.get('err')})."
        save(d)
        return False
    snap, _ = await BK.snapshot()
    if snap is None:
        return False
    if got := SS.filled(snap, r["ref"], r["k"], r["w"]):
        if not got[2] and age < FEE_S:                            # العمولةُ تصل بعد التنفيذ بلحظات
            return True
        r.update(state="held", px=got[1], fee=got[2] or SS.FEE, fee_est=not got[2])
        d["cash"], d["why"] = round(d["cash"] - _cost(r), 2), None
        save(d)
        return False
    if not r.get("halted") and age < BM.UNFILLED_MIN * 60:
        return True
    if not r.get("cut"):
        r["cut"] = True
        save(d)
        await BK.cancel(r["ref"])                                 # ويُقرأ ما نُفّذ قبل الإلغاء في الدورة التالية
        return False
    r["state"], d["why"] = "missed", "أُوقفت الأوامر قبل التنفيذ." if r.get("halted") else "لم يُنفَّذ أمر اليوم: طلب السوق فوق حد السعر."
    save(d)
    return False


def _close(d: dict, day: str, how: str) -> None:
    """تُطوى الدورةُ بنتيجتها وتبدأ التاليةُ من أوّلها."""
    d["past"].append({"n": d["n"], "end": day, "value": None if how == "lost" else round(d["cash"], 2), "how": how})
    d.update({"n": d["n"] + 1, "cash": START, "why": None})


async def _settle(d: dict, now: datetime, save=save) -> None:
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
        if d["cash"] < LOW:
            _close(d, r["exp"], "out")
        save(d)


async def tick(now: datetime | None = None) -> None:
    """ما اشتُري يُتابَع حتى نتيجته: الأخضرُ بحسمه الرسميّ، والأحمرُ بطريق الصيد (‏broker_hunt.follow)."""
    from app.services import saqr_trader as T
    if not BK.configured() or BK.live():                          # للتجريبيّ وحده
        return
    now = now or T._now()
    async with _BUSY:
        d = load()
        for i in range(3):
            again = [await _pair(d, r, now) for r in _of(d, "retry", "sent")]
            if not any(again):
                break
            if i < 2:
                await asyncio.sleep(BM.LOOK_S)
        await _settle(d, now)
    await HU.follow(load, save, _BUSY, now)


async def step(now: datetime | None = None) -> None:
    """بعد إغلاق كلّ شمعة: يُتابَع ما اشتُري، ثمّ يُسأل عن لون اليوم حتى يكتمل أو ينقضي وقتُه."""
    from app.services import saqr_trader as T
    now = now or T._now()
    await tick(now)
    if not BM.enabled(HU._own()) or (got := await decide(load(), now, T.us_clock(now))) is None:
        return
    async with _BUSY:
        d = load()
        new = note(d, *got)
        save(d)                                                   # في الدفتر أوّلاً ثمّ إلى الوسيط
    if new:
        await tick(now)


def note(d: dict, why: str | None, day: dict | None, new: dict) -> bool:
    """يُكتب ما قيل عن اليوم وصفُّه إن اشتُري — ويعود بـTrue إن كُتب صفّ."""
    if day and any(y["date"] == day["date"] for y in d["days"]):
        return False
    d["why"] = why
    if day:
        d["days"].append({**day, "why": why})
    for k, r in new.items():
        d[k].append(r)
    return bool(new)


async def decide(d: dict, now: datetime, clock: tuple | None, free=HU.free) -> tuple | None:
    """(ما يُقال، قرارُ اليوم إن انتهى، {pairs أو rows: صفُّه}) بمال هذا الدفتر — وNone: لا جديد. ‏D1170: لحساب الوسيط ولمحفظة صقر."""
    from app.services.live_quote import must_quotes
    from app.services.market_data import market_service as M
    from app.services.market_session import NY
    day = RG._today(now)
    if not clock or clock[1] - clock[0] < timedelta(hours=6):     # نصفُ الجلسة لم يُقس
        return None
    if not clock[0] + timedelta(minutes=FROM - 570) <= now < clock[0] + timedelta(minutes=DIV_TO - 570 + 15) or any(x["date"] == day for x in d["days"]):
        return None
    bars = await asyncio.wait_for(M.get_bars(FL.SYM, "5m"), 40) or []
    at, side, c, by, wk, err = first(bars, now)
    over = now >= clock[0] + timedelta(minutes=(DIV_TO if wk > 0 or err else TO) - 570 + 6)   # الدايفرجنسُ لا يُنتظر إلا في أسبوعٍ صاعد
    x = {"date": day, "side": side, "at": at.isoformat() if at else None, "c": c, "by": by}
    if at is None:
        none = "شموع SPY ناقصة." if not wk else "اللون أحمر والأسبوع صاعد، فلا شراء." if side < 0 else "لم تكتمل إشارة اليوم، فلا شراء."
        return (f"{err}." if err else none, x if over else None, {}) if err or over else None
    if (now - at).total_seconds() > LATE_S:                       # كانت الخدمةُ متوقّفة
        return "فات سعر إشارة اليوم، فلا شراء.", x, {}
    q, today = await asyncio.wait_for(must_quotes([FL.SYM, RG.IDX, RG.VOL]), 15) or {}, now.astimezone(NY).date()

    def seen(s: str, age: float) -> float | None:
        r = q.get(s) or {}
        p, t = r.get("regularMarketPrice"), r.get("regularMarketTime")
        return float(p) if isinstance(p, (int, float)) and p > 0 and isinstance(t, (int, float)) and now.timestamp() - t <= age and datetime.fromtimestamp(t, NY).date() == today else None
    vol, S, px = seen(RG.VOL, 40 * 60), seen(FL.SYM, RG.FRESH_S), seen(RG.IDX, RG.FRESH_S)
    if vol is None or (px if side > 0 else S) is None:
        return "لم يصل سعر السوق بعد.", None, {}                 # فالدقائقُ الخمسُ التالية، حتى يفوت
    hours = (now - clock[0]).total_seconds() / 3600
    base = {"date": day, "at": at.isoformat(), "opened": now.isoformat(), "vol": round(vol, 2)}
    if side > 0:
        if (g := choose(px, vol, hours, d["cash"])) is None:
            return "لا يكفي الرصيد لأمر اليوم.", x, {}
        return None, x, {"pairs": {**base, **g, "by": by, "n": d["n"], "id": f"{day}-g", "exp": day, "end": clock[1].isoformat(), "right": "P", "spx": round(px, 2), "state": "retry", "ref": BM.ref("cvd", f"{day}-g", "in")}}
    K = free(FL.SYM, day, float(round(S * (1 - RED))))
    est = round(_opt(S, K, FL.span(vol, hours), False) * 1.01 + .005, 2)
    return None, x, {"rows": {**base, "id": f"{day}-r", "contract": f"{FL.SYM}{day[2:].replace('-', '')}P{int(K * 1000):08d}", "symbol": FL.SYM, "type": "put", "strike": K, "expiry": day, "t": None, "S": S, "est": est, "qty": 1,
                               "ask": round(est * (1 + FL.OVER) + .02, 2), "take_x": 0, "stop_x": 0.0, "gat": SELL_AT, "last_min": LAST, "bk": {"sleeve": "cvd", "state": "new"}}}

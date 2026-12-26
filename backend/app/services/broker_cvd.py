"""‏D1160 — مسارُ CVD D7M على الحساب التجريبيّ: لونُ مؤشّر المالك يختار الجهة، ولكلّ لونٍ عقدُه، ودفترٌ وحدَه من 250$.

المالك 2026-12-24: «لو كان اخضر يقدم الكول على البوت او العكس… والهدف هو تغليب الايام الرابحة على الخاسرة»، ثمّ «ابنِ مسار CVD D7M».

- أخضر ⇐ نمطُ الاختراق على شارت نصف الساعة ومعه لونُ CVD (‏D1182 — المالك 2026-12-26: «نحن نكتشف نمط وبامكاننا تقويته بانفسنا سواء سعره او وقته او بيعه»، ‏H229 —
  ‏scripts/research/saqr_paths/rival_day.py): على SPY أو QQQ بهايكن آشي يقطع متوسّطُ شمعتين متوسّطَ 42 صعوداً، ثمّ يتجاوز السعرُ قمّةَ شمعة القطع قبل كسر قاعها، ولونُ CVD على
  30 دقيقة أخضر، بين 10:05 و12:00. وأوّلُ الصندوقين يشتري عقدَي XSP معاً لليوم نفسِه، حدُّهما عند السعر الحالي، إلى الإغلاق الرسميّ بلا أمر بيع. عرضُه نقطتان ما كفى الرصيد، ثمّ نقطة.
- وكان الأخضرُ قبله لونَ اليوم أو الدايفرجنسَ الخفيّ بحدٍّ أبعد (‏D1160 · ‏D1162): ربح بالثمن المحسوب، وخسر بالثمن الذي يطلبه السوقُ فعلاً في الفترات الأربع كلِّها (2007–2026) — فتوقّف.
- أحمر ⇐ أوّلُ شمعةٍ بين 10:10 و12:00 يجتمع فيها لونُ CVD على 30 دقيقة بهايكن آشي، ودلتا اليوم في جهته وقوّتُها مثلُ ونصفُ وسيطها في الوقت نفسِه من آخر أربعين يوماً، وخمسٌ على
  الأقلّ من القراءات السبع (‏H178 — ‏cvd_pair.py): بوتٌ واحدٌ على SPY ليومه دون السعر 0.25٪، بلا هدفٍ ولا وقف، ويُباع قبل الإغلاق بخمس دقائق (وعقدُ الصندوق يُسلَّم أسهماً، فلا يبقى).
- والأحمرُ لا يُشترى إلا وأسبوعُ المؤشّر هابطٌ بهايكن آشي حتى إغلاق أمس (‏D1161 — شرطُ المالك «الاطار الاسبوعي… وتحته نستهدف البوت»، ‏H183). وأوّلُ الإشارتين في اليوم وحدَها.
- ورصيدُ الـ250$ للأخضر، ونتيجةُ الأحمر تُعدّ وحدَها: ثمنُ البوت من مال الأخضر استنزف 250$ في ستٍّ من كلّ عشر بداياتٍ بدل اثنتين ونصف. ومتى نفد الرصيدُ سُجّلت الدورةُ وبدأت التالية من 250$.
- وثمنُه المحسوبُ يُسجَّل بجانب المنفَّذ، ولا يُدفع فوقه أكثرُ من خمسة دولاراتٍ لكلّ نقطةٍ من العرض (‏OVER): عندها يبقى الربحُ المقيسُ موجباً في الفترات الأربع.
- للتجريبيّ وحدَه، ويقف بإيقاف المالك الأوامرَ أو فكّه الربط. وعقداه لليوم نفسِه قد يقاصّان عقودَ الامتحان المنتهيةَ اليوم — فيُنقصهما كلُّ دفترٍ قبل أن يقرأ مراكزَه (‏SS.others).
"""
from __future__ import annotations

import asyncio
import math
import os
import sys
from bisect import bisect_right
from datetime import datetime, timedelta
from statistics import median

from app.services import broker_flow as FL
from app.services import broker_hunt as HU
from app.services import broker_ibkr as BK
from app.services import broker_mirror as BM
from app.services import plan_gate as PG
from app.services import saqr_range as RG
from app.services import saqr_spread as SS

FROM, TO = 610, 720                                                    # أوّلُ إغلاق شمعةٍ يُسأل عنده وآخرُه، بدقائق اليوم في نيويورك
NEED, TIMES = 5, 1.5                                                   # صافي القراءات السبع · قوّةُ الدلتا من وسيطها
BACK, LEAST, FULL = 40, 20, 77                                         # أيّامُ الوسيط (ومزوّدُ الشموع يعطي ستّين)، وأقلُّ ما يكفي منها، وشموعُ اليوم الكامل
START, WIDTHS, OVER = 250.0, (2, 1), .05                               # بدايةُ الرصيد · عرضُ العقدين · أقصى الزيادة على المحسوب لكلّ نقطة
LOW = 90.0                                                             # دون هذا لا يكفي لأصغر أمر
RED, SELL_AT, LAST = .0025, "15:55", 4                                 # البوت: بُعدُه، ووقتُ بيعه، والدقائقُ الأخيرةُ التي يُعاد فيها إن لم يُبَع
NQ = "QQQ"
AT, FAST, SLOW, TILL = 605, 2, 42, 120                                 # النمط: أوّلُ إغلاقٍ يُقبل (وآخرُه ‏TO) · المتوسّطان بشموع نصف الساعة · أقصى انتظار التجاوز بشموع الخمس
STEP = {FL.SYM: .00214, NQ: .0025}                                     # حدُّ الإلغاء دون قاع شمعة القطع
WEEKS = 8                                                              # أقلُّ ما يُقرأ به لونُ الأسبوع، وعنده يذوب أثرُ أوّل شمعة
LATE_S, SEND_S, FEE_S = 11 * 60, 5 * 60, 180                           # إشارةٌ فات سعرُها · أمرٌ لم يصل · أقصى انتظارٍ لخبر العمولة
_BUSY = asyncio.Lock()
_ME = sys.modules[__name__]                                            # ‏D1183: وأمرُ النمط في الخطّة المعتمدة يمشي بهذه الخطوات نفسِها بدفترها (‏me)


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
    return [r for r in d.get("pairs") or [] if r["state"] in states]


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


def _days(bars: list[dict] | dict, now: datetime) -> dict:
    return bars if isinstance(bars, dict) else FL.days(bars, now)     # وما قُرئ مرّةً لا يُعاد


def _half(D: dict) -> dict:
    """شموعُ نصف الساعة متّصلةً عبر الأيّام: {وقتُ إغلاقها: (الافتتاح، الأعلى، الأدنى، الإغلاق، الحجم)}."""
    G: dict = {}
    for d in sorted(D):
        for t in sorted(D[d]):
            o, h, lo, c, v = D[d][t]
            m = (t.hour * 60 + t.minute - 575) // 30
            end = t.replace(hour=0, minute=0) + timedelta(minutes=600 + 30 * m)
            g = G.get(end)
            G[end] = (o, h, lo, c, v) if g is None else (g[0], max(g[1], h), min(g[2], lo), c, g[4] + v)
    return G


def _colors(D: dict) -> list[tuple]:
    """لونُ CVD على 30 دقيقة بهايكن آشي عند إغلاق كلّ شمعةٍ منها: (الوقت، 1 أخضر و‎−1 أحمر)."""
    G, out, cum, op, hc = _half(D), [], 0.0, None, 0.0
    for end in sorted(G):
        was, cum = cum, cum + delta(*G[end])
        op, hc = (was if op is None else (op + hc) / 2), (was + cum) / 2
        out.append((end, (hc > op) - (hc < op)))
    return out


def week(bars: list[dict], now: datetime) -> int:
    """لونُ هايكن آشي لشمعة الأسبوع كما تُرى في الشارت عند إغلاق أمس: 1 صاعد و‎−1 هابط، و0 لا يُعرف."""
    from app.services.market_session import NY
    D, today, W = _days(bars, now), now.astimezone(NY).date(), {}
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
    D = _days(bars, now)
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


def wave(bars: list[dict], now: datetime, sym: str) -> list[tuple]:
    """شموعُ الخمس دقائق التي اكتمل عندها النمطُ اليومَ ولونُ CVD أخضر: (إغلاقُها، سعرُ الصندوق) — كما في القياس (‏rival_day.alerts)."""
    from app.services.market_session import NY
    today = now.astimezone(NY).date()
    D = {d: x for d, x in _days(bars, now).items() if d == today or len(x) >= FULL}
    seq = [(t, *D[d][t]) for d in sorted(D) for t in sorted(D[d])]
    G = _half(D)
    ends = [e for e in sorted(G) if e <= seq[-1][0]] if seq else []   # المكتملةُ وحدَها
    if len(ends) <= SLOW:
        return []
    col, fo, hc, e1, e2, was, out = _colors(D), 0.0, 0.0, 0.0, 0.0, True, []
    at = [x[0] for x in seq]
    for i, end in enumerate(ends):
        o, h, lo, c, _ = G[end]
        fo, hc = ((o + c) / 2 if i == 0 else (fo + hc) / 2), (o + h + lo + c) / 4
        top, low = max(h, fo, hc), min(lo, fo, hc)
        mid = (fo + top + low + hc) / 4
        e1, e2 = (mid, mid) if i == 0 else (e1 + 2 / (FAST + 1) * (mid - e1), e2 + 2 / (SLOW + 1) * (mid - e2))
        up, was = e1 > e2 and not was and i >= SLOW, e1 > e2
        if not up:
            continue
        j = bisect_right(at, end)
        for t, _, hi, dn, x, _ in seq[j:j + TILL]:
            if dn <= low * (1 - STEP[sym]):
                break
            if hi > top:
                if t.date() == today and next(s for e, s in reversed(col) if e <= t) > 0:
                    out.append((t, x))
                break
    return sorted(out)


def first(bars: list[dict], now: datetime, nq: list[dict] | None = None) -> tuple[datetime | None, int, float | None, str, int, str | None]:
    """إشارةُ اليوم: (وقتُها، الجهة، سعرُ صندوقها، ‏SPY أو QQQ للأخضر و‏cvd للأحمر، لونُ الأسبوع، سببُ التعذّر) — وبلا وقتٍ تبقى الجهةُ لونَ اليوم الذي لم يُشترَ."""
    D, N = _days(bars, now), _days(nq or [], now)
    at, side, c, err = look(D, now)
    if err:
        return None, 0, None, "", 0, err
    w, got = week(D, now), []
    for sym, b in ((FL.SYM, D), (NQ, N)):
        got += [(t, 1, x, sym) for t, x in wave(b, now, sym) if AT <= t.hour * 60 + t.minute <= TO][:1]
    if side < 0 and w < 0:
        got.append((at, -1, c, "cvd"))
    if got:
        t, s, x, by = min(got, key=lambda g: g[0])
        return t, s, x, by, w, None
    return None, side, None, "", w, FL.short(N, now) and "شموع QQQ ناقصة"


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


def choose(px: float, vol: float, hours: float, cash: float, widths: tuple = WIDTHS) -> dict | None:
    """الحدُّ والعرضُ والثمنُ لأمر الأخضر: الحدُّ أقربُ درجةٍ إلى السعر الحالي، والعرضُ أكبرُ ما يكفيه الرصيد."""
    x, w = px / 10, FL.span(vol, hours)
    k = round(x)
    for wide in widths:
        est = pair(x, k, w, wide)
        cap = min(math.floor((est + OVER * wide) * 100 + 1e-9) / 100, wide - .01)
        if 100 * cap + SS.FEE <= cash:
            return {"k": k, "w": wide, "qty": 1, "est": round(est, 2), "cap": round(cap, 2)}
    return None


# ══ الأوامر ══

async def _send(d: dict, r: dict, me=_ME) -> None:
    if not await SS.clear(r["exp"], r["k"], r["w"], r["ref"]):    # ‏D1166: ولا أمران يتقاطعان في السوق معاً
        r["err"] = SS.BUSY
        return me.save(d)
    res, err = await BK.place(SS.order(r, r))                     # بعلامته نفسِها في كلّ إعادة — فلا أمرَ ثانياً إن وصل الأوّلُ وضاع ردُّه
    r.update({"state": "sent", "err": None} if res is not None else {"state": "retry", "err": err or "بلا سبب"})
    me.save(d)


async def _pair(d: dict, r: dict, now: datetime, me=_ME) -> bool:
    """أمرُ الأخضر حتى يُنفَّذ أو يفوت سعرُه — ويعود بـTrue ما بقي ما يُنظر إليه بعد لحظات."""
    age = (now - datetime.fromisoformat(r["opened"])).total_seconds()
    if RG._today(now) != r["date"]:                               # انقطعت البوّابةُ يومَه حتى انتهى — فلا يُعرف ما نُفّذ، ولا تُختلق له نتيجة
        if r["state"] == "sent":
            r["state"] = "lost"
            me._close(d, r["date"], "lost")
        else:
            r["state"] = "missed"
        me.save(d)
        return False
    if r["state"] == "retry":
        if not r.get("halted") and age <= SEND_S:
            await _send(d, r, me)
            return True
        r["state"], d["why"] = "missed", "أُوقفت الأوامر قبل التنفيذ." if r.get("halted") else f"لم يصل الأمر إلى الوسيط ({r.get('err')})."
        me.save(d)
        return False
    snap, _ = await BK.snapshot()
    if snap is None:
        return False
    if (got := SS.filled(snap, r["ref"], r["k"], r["w"])) and (got[0] >= r["qty"] or r.get("cut")):      # وما نُفّذ بعضُه يُنتظر باقيه، ثمّ يُلغى ويُسجَّل ما نُفّذ وحدَه
        if not got[2] and age < FEE_S:                            # العمولةُ تصل بعد التنفيذ بلحظات
            return True
        r.update(state="held", qty=int(got[0]), px=got[1], fee=got[2] or round(SS.FEE * got[0], 2), fee_est=not got[2])
        d["cash"], d["why"] = round(d["cash"] - _cost(r), 2), None
        me.save(d)
        return False
    if not r.get("halted") and age < BM.UNFILLED_MIN * 60:
        return True
    if not r.get("cut"):
        r["cut"] = True
        me.save(d)
        await BK.cancel(r["ref"])                                 # ويُقرأ ما نُفّذ قبل الإلغاء في الدورة التالية
        return False
    r["state"], d["why"] = "missed", "أُوقفت الأوامر قبل التنفيذ." if r.get("halted") else "لم يُنفَّذ أمر اليوم: طلب السوق فوق حد السعر."
    me.save(d)
    return False


def _close(d: dict, day: str, how: str) -> None:
    """تُطوى الدورةُ بنتيجتها وتبدأ التاليةُ من أوّلها."""
    d["past"].append({"n": d["n"], "end": day, "value": None if how == "lost" else round(d["cash"], 2), "how": how})
    d.update({"n": d["n"] + 1, "cash": START, "why": None})


async def mature(d: dict, now: datetime, save) -> str | None:
    """يُحسم العقدان بإغلاق جلستهما الرسميّ — وبين الحدّين أو قربَهما يُنتظر الرقمُ النهائيّ. ويعود بآخر جلسةٍ حُسمت."""
    day = None
    for r in _of(d, "held"):
        end = datetime.fromisoformat(r["end"])
        if now < end + timedelta(minutes=RG.SETTLE_M):
            continue
        x = await RG.close_of(r["exp"], end, now)
        if x is None or (RG._today(now) == r["exp"] and now < end + timedelta(minutes=RG.NEAR_M) and (r["k"] - r["w"]) * 10 - 1 < x < r["k"] * 10 + 1):
            continue
        paid = round(100 * SS.paid(r["k"], x, r["w"]) * r["qty"], 2)
        r.update(state="done", official=round(x, 2), paid=paid, pl=round(paid - _cost(r), 2))
        d["cash"], day = round(d["cash"] + paid, 2), r["exp"]
        save(d)
    return day


async def _settle(d: dict, now: datetime, save=save) -> None:
    if (day := await mature(d, now, save)) and d["cash"] < LOW:
        _close(d, day, "out")
        save(d)


async def chase(d: dict, now: datetime, me=_ME) -> None:
    """أمرُ العقدين الذي في السوق يُنظر إليه ثلاثاً حتى يُنفَّذ أو يفوت."""
    for i in range(3):
        again = [await _pair(d, r, now, me) for r in _of(d, "retry", "sent")]
        if not any(again):
            break
        if i < 2:
            await asyncio.sleep(BM.LOOK_S)


async def tick(now: datetime | None = None) -> None:
    """ما اشتُري يُتابَع حتى نتيجته: الأخضرُ بحسمه الرسميّ، والأحمرُ بطريق الصيد (‏broker_hunt.follow)."""
    from app.services import saqr_trader as T
    if not BK.configured() or BK.live():                          # للتجريبيّ وحده
        return
    now = now or T._now()
    async with _BUSY:
        d = load()
        await chase(d, now)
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


def hour(now: datetime, clock: tuple | None) -> bool:
    """أفي وقت النمط نحن؟ من أوّل إغلاقٍ يُقبل إلى ما بعد آخره بربع ساعة — ونصفُ الجلسة لم يُقس."""
    return bool(clock) and clock[1] - clock[0] >= timedelta(hours=6) and clock[0] + timedelta(minutes=AT - 570) <= now < clock[0] + timedelta(minutes=TO - 570 + 15)


async def prices(now: datetime) -> tuple[float | None, float | None, float | None]:
    """(مؤشّرُ الخوف ليومٍ واحد، سعرُ SPY، سعرُ المؤشّر) الآن — وما قدُم أو لم يصل None."""
    from app.services.live_quote import must_quotes
    from app.services.market_session import NY
    q, today = await asyncio.wait_for(must_quotes([FL.SYM, RG.IDX, RG.VOL]), 15) or {}, now.astimezone(NY).date()

    def seen(s: str, age: float) -> float | None:
        r = q.get(s) or {}
        p, t = r.get("regularMarketPrice"), r.get("regularMarketTime")
        return float(p) if isinstance(p, (int, float)) and p > 0 and isinstance(t, (int, float)) and now.timestamp() - t <= age and datetime.fromtimestamp(t, NY).date() == today else None
    return seen(RG.VOL, 40 * 60), seen(FL.SYM, RG.FRESH_S), seen(RG.IDX, RG.FRESH_S)


async def decide(d: dict, now: datetime, clock: tuple | None, free=HU.free) -> tuple | None:
    """(ما يُقال، قرارُ اليوم إن انتهى، {pairs أو rows: صفُّه}) بمال هذا الدفتر — وNone: لا جديد. ‏D1170: لحساب الوسيط ولمحفظة صقر."""
    from app.services.market_data import market_service as M
    day = RG._today(now)
    if not (PG.allowed("green") or PG.allowed("red")) or not hour(now, clock) or any(x["date"] == day for x in d["days"]):
        return None
    bars, nq = await asyncio.wait_for(asyncio.gather(M.get_bars(FL.SYM, "5m"), M.get_bars(NQ, "5m"), return_exceptions=True), 40)
    at, side, c, by, wk, err = first(bars if isinstance(bars, list) else [], now, nq if isinstance(nq, list) else [])
    over = now >= clock[0] + timedelta(minutes=TO - 570 + 6)
    x = {"date": day, "side": side, "at": at.isoformat() if at else None, "c": c, "by": by}
    if at is None:
        none = "شموع SPY ناقصة." if not wk else "اللون أحمر والأسبوع صاعد، فلا شراء." if side < 0 else "لم تكتمل إشارة اليوم، فلا شراء."
        return (f"{err}." if err else none, x if over else None, {}) if err or over else None
    if not PG.allowed("green" if side > 0 else "red"):            # ‏D1185
        return PG.WHY, x, {}
    if (now - at).total_seconds() > LATE_S:                       # كانت الخدمةُ متوقّفة
        return "فات سعر إشارة اليوم، فلا شراء.", x, {}
    vol, S, px = await prices(now)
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

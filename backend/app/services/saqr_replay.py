"""‏D1120 (المالك 2026-12-23: «اجعل محفظة التجارب تبدأ الصفقات من الآن خارج وقت السوق اعتماداً على تاريخ الماضي بدلاً من الانتظار») — محفظةُ التجارب على تاريخ السوق.

تمشي المحفظةُ من يوم بدايتها جلسةً جلسةً حتى آخر إغلاق، بقواعد صقر المثبَّتة نفسِها (دوالُّ ‏saqr_range وsaqr_rebound) لا بنسخةٍ منها: كلُّ قرارٍ لا يرى إلا ما كان معروفاً
في يومه، ومالُ عقدٍ حُسم لا يُشترى به إلا في الجلسة التالية، والعمولةُ على كلّ أمر.

‏D1125 (المالك 2026-12-23: «محفظة التجارب تكون تاريخ ماضي… من أمس إلى بداية السوق، ومحفظة صقر العكس تبدأ من يومها وتستمر»): وتبقى على الماضي وحده — كلُّ جلسةٍ تُضاف إليها
بعد انقضائها بنصف ساعةٍ بإغلاقاتها الرسميّة، بالقواعد نفسِها، ولا تمسّها دورةُ الجلسة ولا مزادُها. وما سُجّل فيها لا يُعاد حسابُه. والمباشرُ كلُّه لمحفظة صقر.

والأسعار: S&P 500 وQQQ وSPY وTQQQ وUPRO ومؤشّرا الخوف بإغلاقاتها الرسميّة. وثمنُ العقد وحده محسوبٌ — لا تاريخَ أسعارٍ له — من VIX1D في يومه بالمنحنى الذي عويِر على عروض IBKR
(تسعةُ أعشار VIX1D وميلٌ ‎−0.10)، وفوقه نصفُ الفارق، ويُقرَّب إلى السنت الأعلى. فكلُّ صفقةٍ منها موسومةٌ ‏(replay) وتقول ذلك في الواجهة، ولا تُنسب إلى IBKR.
"""
from __future__ import annotations

import asyncio
import math
from datetime import date, datetime, time, timedelta

from app.services import saqr_range as RG
from app.services import saqr_rebound as RB
from app.services import saqr_spread as SS

IDX, FUNDS = RG.IDX, [x for p in RB.PAIRS for x in p]
SYMS = [IDX, RG.VOL, RG.FEAR, *FUNDS]
CURVE, SLOPE, HALF = 0.90, -0.10, 0.01              # نسبةُ التقلّب إلى VIX1D وميلُه، ونصفُ الفارق لكلّ دولار
LAST = 60                                           # ‏D1147: كم أمراً أخيراً يُحكم بها على ليلة القوّة — ومن 45 إلى 80 النتيجةُ نفسُها
BACK_D = 800                                        # أبعدُ بدايةٍ تُقبل، بالأيّام
AFTER = timedelta(minutes=30)                       # ‏D1125: ما بعد الإغلاق حتى تثبت الإغلاقاتُ الرسميّة


def _odds(px: float, k: float, vol: float, right: str) -> float:
    """وسطُ عقدٍ يدفع دولاراً غداً: من ميل سعر الخيار حول درجته."""
    n = lambda x: .5 * (1 + math.erf(x / math.sqrt(2)))           # noqa: E731
    s0, call = CURVE * vol / 100 / math.sqrt(252), right == "P"

    def opt(z: float) -> float:
        s = s0 * max(1 + SLOPE * max(-2.5, min(2.5, math.log(z / px) / s0)), .3)
        d = math.log(px / z) / s + s / 2
        return px * n(d) - z * n(d - s) if call else z * n(s - d) - px * n(-d)
    v = (opt(k + .05) - opt(k - .05)) / .1
    return 1 + v if right == "P" else 1 - v


def ask(px: float, k: float, vol: float, right: str, w: int = 0) -> float:
    """ثمنُ الشراء بالسنت الأعلى: لعقدٍ يدفع دولاراً، أو لعقدَي XSP معاً (‏D1139 · ‏w نقاطُ عرضهما) — وهما متوسّطُه بين حدّيهما مضروباً في عرضهما."""
    if not w:
        return min(.99, math.ceil((_odds(px, k, vol, right) + HALF) * 100 - 1e-6) / 100)
    z = [_odds(px, k - (i + .5) / 4, vol, right) for i in range(4 * w)]
    return min(w - .01, math.ceil((w * sum(z) / len(z) + HALF) * 100 - 1e-6) / 100)


async def load(start: str, now: datetime) -> dict:
    """إغلاقاتُ كلّ رمزٍ حتى آخر جلسةٍ أُغلقت — أو خطأٌ يقول ما نقص، فلا تُبدأ محفظةٌ على تاريخٍ ناقص."""
    from app.services.market_data import market_service as M
    a = RB.around(now)
    if not a:
        raise ValueError("لم تُعرف آخر جلسة: أعد المحاولة بعد قليل.")
    last = a[0].isoformat()
    try:
        date.fromisoformat(start)
    except ValueError:
        raise ValueError("تاريخ البداية غير صالح.") from None
    if not (a[0] - timedelta(days=BACK_D)).isoformat() <= start <= last:
        raise ValueError(f"تاريخ البداية خارج المدى: من {(a[0] - timedelta(days=BACK_D)).isoformat()} إلى {last}.")
    got = await asyncio.gather(*(asyncio.wait_for(M.get_bars(s, "1d"), 60) for s in SYMS), return_exceptions=True)
    data = {s: {} if isinstance(b, BaseException) else {str(x["date"])[:10]: float(x["close"]) for x in b or [] if isinstance(x.get("close"), (int, float)) and str(x["date"])[:10] <= last}
            for s, b in zip(SYMS, got)}
    days = sorted(data[IDX])
    if last not in data[IDX] or sum(1 for d in days if d < start) < RG.SMA_N + 50:
        raise ValueError("تاريخ S&P 500 ناقص: لم تبدأ المحفظة.")
    for s in SYMS:
        miss = [d for d in days if d >= start and d not in data[s]]
        if len(miss) > (3 if s == RG.VOL else 0) or s in ("QQQ", "SPY") and sum(1 for d in data[s] if d < start) < RB.SMA_N + 50:
            raise ValueError(f"تاريخ {s.lstrip('^')} ناقص: لم تبدأ المحفظة.")
    return data


def lately(data: dict, day: str, n: int = 0) -> dict:
    """‏D1147 · ‏H142: مجموعُ ربح آخر ستّين أمراً لليلة القوّة حُسمت قبل ‏day — بقاعدة صقر نفسِها وثمنها المحسوب وعمولتها، عرضَ نقطةٍ وعقداً واحداً.

    في 2003–2007 خسر الأمرُ وسطاً، ونزلت 61٪ من المحافظ البادئة بـ250$ دون 95$. وبهذا الحدّ لم ينزل منها شيء، وبقي ما بعد 2013 كما هو."""
    n, days = n or LAST, sorted(x for x in data[IDX] if x < day)
    px, out = [data[IDX][x] for x in days], []
    for i in range(len(days) - 2, RG.SMA_N - 1, -1):              # نتيجتُه في الجلسة التالية، وهي قبل ‏day
        vol, a, b = data[RG.VOL].get(days[i]), data[RG.FEAR].get(days[i]), data[RG.FEAR].get(days[i - 1])
        if vol is None or RG.far(days[i], days[i + 1]) or not RG.strong(px[i - RG.SMA_N:i], px[i]):
            continue
        o = RG.one(px[i], vol, down=SS.HOT_DOWN if a and b and RG.hot(a / b - 1) else SS.DOWN)
        if o:
            out.append(100 * (max(0.0, min(1.0, px[i + 1] / 10 - o["k"] + 1)) - ask(px[i] / 10, o["k"], vol, "C", 1)) - SS.FEE)
        if len(out) == n:
            break
    return {"n": len(out), "sum": round(sum(out), 2), "won": sum(x > 0 for x in out), "to": day}


def tired(run: dict | None) -> bool:
    """أخسرت آخرُ ستّين أمراً؟ وما دونها عدداً لا يُحكم به."""
    return bool(run) and run["n"] >= LAST and run["sum"] <= 0


async def past(now: datetime) -> dict | None:
    """‏D1147: نتيجةُ آخر ستّين أمراً قبل اليوم من التاريخ اليوميّ — وNone ما تعذّر أحدُ المؤشّرات الثلاثة."""
    from app.services.market_data import market_service as M
    got = await asyncio.gather(*(asyncio.wait_for(M.get_bars(s, "1d"), 40) for s in (IDX, RG.VOL, RG.FEAR)), return_exceptions=True)
    data = {s: {} if isinstance(b, BaseException) else {str(x["date"])[:10]: float(x["close"]) for x in b or [] if isinstance(x.get("close"), (int, float))}
            for s, b in zip((IDX, RG.VOL, RG.FEAR), got)}
    run = lately(data, RG._today(now)) if all(data.values()) else None
    return run if run and run["n"] >= LAST else None


def _clock(d: date) -> datetime:
    from app.services import saqr_trader as T
    from app.services.market_session import NY
    noon = datetime.combine(d, time(12), NY)
    c = T.us_clock(noon)
    return c[1] if c else noon.replace(hour=16)


def _dip(st: dict, T, data: dict, day: str, end: datetime) -> bool:
    """مسارُ الارتداد في مزاد إغلاق اليوم — ويقول أاشترى فيه، فمالُ الليلة مرصودٌ له (‏D1149)."""
    pos, hist = RB.pos_of(st), {i: [data[i][x] for x in sorted(data[i]) if x < day] for i, _ in RB.PAIRS}
    base = {"date": day, "close": end.isoformat()}
    if pos:
        px, fund = data[pos["idx"]][day], data[pos["symbol"]][day]
        v, age = RB.read_at(hist[pos["idx"]], px), sum(1 for x in data[IDX] if pos["opened"][:10] < x <= day)
        act = RB.manage(pos, v, px, age)
        pos["broke"] = bool(pos.get("broke")) or not v["up"]
        pos.update(bid=fund, ask=fund, S=fund, marked=end.isoformat())
        q = {**base, "pid": pos["id"], "idx": pos["idx"], "fund": pos["symbol"], "mode": pos["mode"], "sig": round(px, 4), "say": f"RSI(2) لـ{pos['idx']} {v['rsi']:.0f}"}
        if act == "sell" or act == "gain" and fund >= RB.even(pos["qty"], pos["cost"], lambda c: RB._exit_fee(T, pos, c)):
            RB._book(st, T, {**q, "side": "SELL", "kind": act}, int(pos["qty"]), fund, None)
        elif act == "add":
            n = RB.leg_qty(pos["n"], pos["plan"], pos["spent"], st["cash"], fund)
            if n:
                RB._book(st, T, {**q, "side": "BUY", "kind": "add"}, n, fund, None)
                return True
            pos.update(n=pos["n"] + 1, last=px)
        return False
    for i, f in RB.PAIRS:
        v = RB.read_at(hist[i], data[i][day])
        md, fund = RB.open_mode(v), data[f][day]
        n = 0 if not md else RB.leg_qty(0, st["cash"], 0.0, st["cash"], fund) if md == "calm" else RB.half_qty(st["cash"], fund)
        if n:
            say = f"RSI(2) لـ{i} {v['rsi']:.0f}"
            RB._book(st, T, {**base, "side": "BUY", "kind": "open", "pid": None, "idx": i, "fund": f, "mode": md, "sig": data[i][day], "say": say, "plan": round(st["cash"], 2),
                             "why": [f"{RB.MODES[md]}: {say}، والمؤشر {'فوق' if v['up'] else 'دون'} متوسط 200 يوم.", "على تاريخ السوق: سعر الصندوق إغلاقه الرسمي في يومه."]}, n, fund, None)
            return True
    return False


def _calls(st: dict, T, data: dict, day: str, nxt: str, end: datetime) -> None:
    """قرارُ عقد الغد قبل إغلاق اليوم — بسعر المؤشّر عند إغلاقه وخوفِ يومه."""
    closes, px, vol = [data[IDX][x] for x in sorted(data[IDX]) if x < day], data[IDX][day], data[RG.VOL].get(day)
    if vol is None or not RG.strong(closes, px) or not (k := RG.plan(px, vol)) or RG.PAIR and (RG.far(day, nxt) or tired(lately(data, day))):
        return
    was = [x for x in sorted(data[RG.FEAR]) if x < day][-1]
    best = RG.hot(data[RG.FEAR][day] / data[RG.FEAR][was] - 1)
    cash = st["cash"] - RG.unsettled(st, day)
    pick = SS.choose(T.equity(st), cash, px, vol, best) if RG.PAIR else RG.choose(T.equity(st), cash, k, px, vol, best, RG.solo(st))
    legs = [{**g, "ask": ask(px / 10, g["k"], vol, g["right"], g.get("w") or 0)} for g in pick]
    got = {g["id"]: (g["qty"], g["ask"], (SS.FEE if g.get("w") else RG.FEE) * g["qty"]) for g in legs if g["ask"] <= g["cap"]}
    if got:
        w = RG.watch(closes)
        RG._book(st, T, RG._meta(st, end), {"date": day, "exp": nxt, "end": _clock(date.fromisoformat(nxt)).isoformat(), "px": round(px, 2), "vol": round(vol, 2), "line": round(w["line"], 2),
                                            "legs": legs, "sim": True, "replay": True, "at": end.isoformat()}, got, True)


def _settle(st: dict, T, data: dict, day: str, end: datetime) -> None:
    for p in [x for x in RG.mine(st) if x["expiry"] == day]:
        px, n = data[IDX][day], RG.paid(p["sides"], data[IDX][day])
        c = T.sell(st, p["id"], float(n), "settled", f"أُغلق S&P 500 عند {px:,.2f}.", fee=0.0, at=p["close"])
        c.update(S=round(px, 2))
        T.log(st, "sell", f"{RG.NAME}: أُغلق S&P 500 عند {px:,.2f} ({p['name']}) — النتيجة {c['pl']:+,.2f}$ ({c['pl_pct']:+.1f}٪).")


def walk(st: dict, data: dict, start: str) -> dict:
    """المحفظةُ من يوم ‏start حتى آخر جلسة: قراراتُ كلّ يومٍ بترتيبها الحيّ — الارتدادُ ثمّ العقدُ ثمّ حسمُ عقد أمس — وقيمتُها عند كلّ إغلاق."""
    run = [d for d in sorted(data[IDX]) if d >= start]
    st.update(started=_clock(date.fromisoformat(run[0])).replace(hour=9, minute=30).isoformat(), equity=[], log=[])
    st["equity"].append([st["started"], st["cash"]])
    return _days(st, data, run, run[0])


async def due(st: dict, now: datetime) -> dict | None:
    """‏D1125: تاريخُ ما انقضى من جلساتٍ ولم يُضف بعد — أو ‏None. وناقصُ الإغلاق أو الخوف يُنتظر ولا يُتجاوز يومُه."""
    r, a = st.get("replay"), RB.around(now)
    if not r or not a or a[0].isoformat() <= r["to"] or now < a[1] + AFTER:
        return None
    data = await load((date.fromisoformat(r["to"]) + timedelta(days=1)).isoformat(), now)
    if a[0].isoformat() not in data[RG.VOL]:
        raise ValueError("مؤشر الخوف ليوم الجلسة لم يصل بعد.")
    return data


def add(st: dict, data: dict) -> list[str]:
    """‏D1125: تُضاف الجلساتُ المنقضيةُ بعد آخر يومٍ في المحفظة — وما قبله كما سُجّل."""
    run = [d for d in sorted(data[IDX]) if d > st["replay"]["to"]]
    if run:
        _days(st, data, run, st["replay"]["from"])
    return run


def _days(st: dict, data: dict, run: list[str], first: str) -> dict:
    from app.services import saqr_trader as T
    for i, day in enumerate(run):
        end, had = _clock(date.fromisoformat(day)), {id(x) for x in st["log"]}
        nxt = run[i + 1] if i + 1 < len(run) else RB._next_day(date.fromisoformat(day), 1).isoformat()
        for p in RG.mine(st):                                     # عقدُ أمس يُحسم الليلة: قيمتُه في اليد وثمنُه لا يُشترى به اليوم
            p["bid"] = float(RG.paid(p["sides"], data[IDX][day]))
        if not _dip(st, T, data, day, end):
            _calls(st, T, data, day, nxt, end)
        _settle(st, T, data, day, end)
        for p in st["positions"]:
            p.setdefault("replay", True)
        for x in st["log"]:
            if id(x) not in had:
                x["at"] = end.isoformat()
        st["equity"].append([end.isoformat(), T.equity(st)])
    for p in st["closed"]:
        p["replay"] = True
    st["replay"] = {"from": first, "to": run[-1], "n": len(st["closed"]) + len(st["positions"])}
    st["day"] = {"date": run[-1], "start_eq": st["equity"][-2][1], "new": 0}
    return st

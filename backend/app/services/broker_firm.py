"""‏D1218 — عقدُ الشركات على الحساب التجريبيّ: كولُ شركةٍ واحدةٍ بعد تراجعٍ في سوقٍ صاعد، يُباع بأمر جني ربحٍ عند ‎+10٪.

المالك 2026-12-29: «انفيديا توجد لها عقود، و تسلا، ميتا، مايكروسوفت، كلها توجد لها عقود وتناسب رأس مال المحفظة… فكرة المرونة والذكاء الحقيقي بأنه
يختار العقد الصحيح والمدة الصحيحة» و«فتحديد الاطار يجب ان يتناسب مع الخطة لزمن العقد نفسه» و«فيلزم الخروج قبل انتهاء تاريخ العقد».

القاعدةُ كما قيست منذ 2007 (‏H281 — ‏scripts/research/saqr_paths/company_flow/pullback_company.py)، بلا رقمٍ زائد:
- متى: آخرَ الجلسة، وقوّةُ السوق — متوسّطُ RSI (‏2 و5 و14) على شموع 65 و130 و195 دقيقة لـSPY وQQQ — دون 30، وكلاهما فوق متوسّط 200 يوم. نحو 14 صفقةً في السنة.
- الشركة: من أكبر أربعين تداولاً بالدولار، أعلاها مجموعاً في ثلاث: أقوى صعودٍ في ستّة أشهر، وأرخصُ عقدٍ نسبةً إلى حركة سهمه، وأعلى ارتباطٍ بـQQQ. ولا نتائجَ أعمالٍ
  في عمر العقد — وما لا يُعرف موعدُ نتائجه لا يُشترى.
- العقد: أوّلُ جمعةٍ بعد يومين فأكثر، ودرجتُه دون السعر بحركة يوم، بما يكفيه الرصيدُ ولا يزيد على 245$. وفارقُ عرضه وطلبه 3٪ فأقلّ: قِيست بأوسعَ من ذلك فنزل نجاحُها عن 85٪.
- الخروج: أمرُ ‎+10٪ مودَعٌ عند IBKR، ومعه بيعٌ قبل إغلاق الجلسة الثالثة بخمس دقائق — أو آخرِ جلسةٍ في عمره إن قصُر — فلا يبلغ عقدٌ انتهاءَه.
- الطريقُ طريقُ الصيد (‏broker_hunt.follow) وبدفترٍ وحدَه من 250$: صفقةٌ واحدةٌ مفتوحةٌ في كلّ وقت. وللتجريبيّ وحدَه، ويقف بإيقاف المالك الأوامرَ أو فكّ الربط.
- و‏D1220: القراءةُ والقرارُ هنا لخطّته الثانية أيضاً (‏broker_firm50): الليلةُ نفسُها والشركاتُ نفسُها، وشكلُ العقد وحدَه يختلف (‏Shape).
"""
from __future__ import annotations

import asyncio
import math
import os
from datetime import date, datetime, timedelta, timezone
from typing import NamedTuple

from app.services import broker_flow as FL
from app.services import broker_hunt as HU
from app.services import broker_mirror as BM
from app.services import plan_gate as PG

KEY, START = "firm", 250.0
PAIR = ("SPY", "QQQ")
FRAMES, SPANS = (13, 26, 39), (2, 5, 14)                               # شموعُ 65 و130 و195 دقيقة بعدد شموع الخمس، ومُدَدُ RSI
BUY, NEAR = 30.0, 40.0                                                 # الشراءُ دون هذا · والشركاتُ تُقرأ قبل القرار متى اقترب منه
TOP, POOL = 40, 70                                                     # أكبرُ أربعين بمتوسّط ستّين يوماً، من أوسعَ منها بمتوسّط عشرة
CAP, WIDE, OVER = 245.0, .03, .03                                      # أقصى ثمنٍ للعقد · أوسعُ فارق · وحدُّ الأمر فوق العرض
HOLD, LAST, WAIT = 3, 4, 1.5                                           # ‏WAIT: ما لم يُنفَّذ يُلغى في الدورة التالية، فلا يُنفَّذ بعد آخر قراءة
FULL, FRESH = 35, timedelta(minutes=11)                                # أقلُّ جلساتٍ كاملةٍ يُقرأ بها RSI، وأقدمُ شمعةٍ يُقرَّر عليها
EARLY, AT, SHUT = timedelta(minutes=40), timedelta(minutes=11), timedelta(minutes=2)       # قراءةُ الشركات · القرار · وما بعده لا شراء
AFTER = timedelta(minutes=5)
_BUSY = asyncio.Lock()


class Shape(NamedTuple):
    """شكلُ العقد في خطّته: كم حركةَ يومٍ درجتُه دون السعر، وعند أيّ مضاعفٍ من ثمنه يُباع."""
    key: str
    deep: float
    take: float


MAIN = Shape(KEY, 1.0, 1.10)


def _path() -> str:
    d = os.path.join(os.environ.get("SP_STATE_DIR", "/app/storage"), "saqr")
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, "broker_firm.json")


def load(path: str | None = None) -> dict:
    from app.core.state_file import load_json
    return {"rows": [], "day": "", "why": None, "st": None, **load_json(path or _path())}


def save(d: dict, path: str | None = None) -> None:
    from app.core.state_file import save_json
    d["rows"] = d["rows"][-250:]
    save_json(path or _path(), d)


def halted() -> list[str]:
    return HU.halted(load)


def board(d: dict) -> dict:
    from app.services.broker_plans import purse
    p = purse(d["rows"], START)
    return {**HU.board(d), "value": p["value"], "start": START, "st": d["st"], "buy": BUY, "why": d["why"]}


def view() -> dict | None:
    from app.services import broker_ibkr as BK
    return board(load()) if BK.configured() and not BK.live() else None


# ══ متى ══

def _closes(D: dict) -> list[float]:
    """إغلاقاتُ شموع اليوم الخمس بترتيبها من 9:35 — والفارغةُ بما قبلها."""
    k = {(t.hour * 60 + t.minute - 575) // 5: v[3] for t, v in D.items()}
    out: list[float] = []
    for i in range(max(k) + 1):
        out.append(k.get(i, out[-1] if out else k[min(k)]))
    return out


def strength(bars: list[dict], now: datetime) -> tuple[float | None, float | None]:
    """(متوسّطُ RSI التسعة، السعرُ الآن): الأيّامُ السابقةُ بشموعها الكاملة، واليومُ بما اكتمل منها وشمعتِه الجارية — كما في ‏frames_call.strength."""
    from app.services.market_session import NY
    D = FL.days(bars, now)
    ds, n = sorted(D), now.astimezone(NY)
    if not ds or ds[-1] != n.date() or n - max(D[ds[-1]]) > FRESH or min(D[ds[-1]]).minute != 35:
        return None, None
    past = [c for d in ds[:-1] if len(D[d]) >= 70 and len(c := _closes(D[d])) == 78 and min(D[d]).minute == 35]
    today = _closes(D[ds[-1]])
    if len(past) < FULL:
        return None, None
    tot = 0.0
    for size in FRAMES:
        x = [c for day in past for c in day[size - 1::size]] + [today[i] for i in range(size - 1, len(today) - 1, size)] + [today[-1]]
        for p in SPANS:
            up = dn = 0.0
            for a, b in zip(x, x[1:]):
                up, dn = up + (max(b - a, 0) - up) / p, dn + (max(a - b, 0) - dn) / p
            tot += 100 - 100 / (1 + up / max(dn, 1e-12))
    return tot / 9, today[-1]


async def mood(now: datetime) -> tuple[float | None, bool]:
    """(قوّةُ السوق، أكلا الصندوقين فوق متوسّط 200 يوم؟) — أو ‏None متى لم تصل شموعُه."""
    from app.services.market_data import market_service as M
    from app.services.saqr_range import _today
    got = await asyncio.wait_for(asyncio.gather(*(M.get_bars(s, tf) for s in PAIR for tf in ("5m", "1d"))), 60)
    tot, over = 0.0, True
    for i in range(0, len(got), 2):
        st, px = strength(got[i] or [], now)
        old = [float(b["close"]) for b in got[i + 1] or [] if str(b["date"])[:10] < _today(now) and b.get("close")][-199:]
        if st is None or len(old) < 199:
            return None, False
        tot, over = tot + st / len(PAIR), over and px > (sum(old) + px) / 200
    return tot, over


# ══ أيُّ شركة ══

def traits(rows: list[dict], ref: dict[str, float], day: str, px: float | None) -> tuple | None:
    """(صعودُ ستّة أشهر، حركةُ يومٍ بعشرين، الارتباطُ بـQQQ في ستّين، متوسّطُ التداول بالدولار) بسعر اليوم — أو ‏None لما لا يكفي تاريخُه."""
    x = {str(b["date"])[:10]: (float(b["close"]), float(b.get("volume") or 0)) for b in rows if b.get("close")}
    if px:
        x[day] = (float(px), x.get(day, (0, 0))[1])
    ds = [d for d in sorted(x) if d <= day][-127:]
    if len(ds) < 127 or ds[-1] != day or any(d not in ref for d in ds[-61:]):
        return None
    c = [x[d][0] for d in ds]
    r = [math.log(b / a) for a, b in zip(c[-61:], c[-60:])]
    q = [math.log(ref[b] / ref[a]) for a, b in zip(ds[-61:], ds[-60:])]
    m = lambda v: sum(v) / len(v)                                      # noqa: E731
    sd = lambda v: math.sqrt(sum((i - m(v)) ** 2 for i in v) / (len(v) - 1))              # noqa: E731
    if not sd(r[-20:]) or not sd(q):
        return None
    corr = sum((a - m(r)) * (b - m(q)) for a, b in zip(r, q)) / 59 / sd(r) / sd(q)
    return math.log(c[-6] / c[0]), sd(r[-20:]), corr, m([x[d][0] * x[d][1] for d in ds[-61:-1]])


async def field(now: datetime) -> list[dict]:
    """أكبرُ أربعين شركةً تداولاً وصفاتُها — من مُصفّي السوق وشموعه اليوميّة، وكلاهما مصدرٌ قائمٌ في التطبيق."""
    from app.services import saqr_universe as SU
    from app.services.market_data import market_service as M
    from app.services.saqr_range import _today
    day, Y = _today(now), M._yahoo()
    rows = [r for r in await SU.tv_market() if r.get("type") == "stock" and r.get("is_primary") is not False and SU._n(r.get("close")) and SU._n(r.get("average_volume_10d_calc"))]
    rows = sorted(rows, key=lambda r: -r["close"] * r["average_volume_10d_calc"])[:POOL]
    ref = {str(b["date"])[:10]: float(b["close"]) for b in await Y.daily_base(PAIR[1], "1y") or [] if b.get("close")}
    out, sem = [], asyncio.Semaphore(4)

    async def one(r: dict) -> None:
        async with sem:
            try:
                s = SU.canon(r["name"])
                t = traits(await asyncio.wait_for(Y.daily_base(s, "1y"), 25) or [], ref, day, SU._n(r["close"])) if s else None
                e = SU._n(r.get("earnings_release_next_date"))
                if t:
                    out.append({"s": s, "m6": t[0], "sd": t[1], "corr": t[2], "dv": t[3], "e": datetime.fromtimestamp(e, tz=timezone.utc).date().isoformat() if e else None})
            except Exception:                                     # noqa: BLE001 — شركةٌ لا تصل لا توقف البقيّة
                return
    await asyncio.gather(*(one(r) for r in rows))
    return sorted(out, key=lambda x: -x["dv"])[:TOP]


# ══ أيُّ عقد ══

def friday(exps: list[dict], day: str, wait: int) -> dict | None:
    """أوّلُ جمعةٍ بعد ‏wait يوماً فأكثر — والخميسُ قبلها متى كانت عطلة."""
    from app.services.market_session import _us_day
    for e in sorted(exps, key=lambda e: e["date"]):
        d = date.fromisoformat(e["date"])
        if (d - date.fromisoformat(day)).days >= wait and (d.weekday() == 4 or (d.weekday() == 3 and not _us_day(d + timedelta(days=1)))):
            return e
    return None


def sessions(day: str, end: str) -> list[str]:
    """جلساتُ السوق بعد ‏day حتى ‏end."""
    from app.services.saqr_rebound import _next_day
    out, d = [], _next_day(date.fromisoformat(day), 1)
    while d.isoformat() <= end:
        out.append(d.isoformat())
        d = _next_day(d, 1)
    return out


def implied(ch: dict, n: int) -> tuple[float, float] | None:
    """(سعرُ السهم ساعةَ العروض، حركةُ يومٍ مسعَّرةٌ في العقد) من الدرجة التي يتساوى عندها الكولُ والبوت."""
    mid = lambda r: (r["bid"] + r["ask"]) / 2 if (r.get("bid") or 0) > 0 and r["bid"] < (r.get("ask") or 0) < r["bid"] * 1.6 else None      # noqa: E731
    P = {r["strike"]: m for r in ch.get("puts") or [] if (m := mid(r))}
    x = min(((abs(m - P[r["strike"]]), r["strike"], m, P[r["strike"]]) for r in ch.get("calls") or [] if r["strike"] in P and (m := mid(r))), default=None)
    if not x or n < 1 or x[0] / (S := x[1] + x[2] - x[3]) >= .03:
        return None
    return S, (x[2] + x[3]) / S / .7979 / math.sqrt(n)


def contract(ch: dict, S: float, iv: float, n: int, deep: float = MAIN.deep, busy: set | tuple = ()) -> dict | None:
    """الدرجةُ الأقربُ إلى ما دون السعر بـ‏deep من حركة اليوم — وليس عليها أمرٌ للخطّة الأخرى (‏busy) — وثمنُها الآن: عرضُها المقروءُ (متأخّرٌ ربعَ ساعة)
    محسوباً عليه ما تحرّكه السهمُ بعده."""
    got = implied(ch, n)
    rows = [r for r in ch.get("calls") or [] if abs((S - r["strike"]) / (S * iv) - deep) <= .5 and r["contract"] not in busy]
    if not got or not rows:
        return None
    r = min(rows, key=lambda r: abs(r["strike"] - S * (1 - deep * iv)))
    b, a = r.get("bid") or 0, r.get("ask") or 0
    if not 0 < b < a or (a - b) / a > WIDE + 1e-9:
        return None
    s = got[1] * math.sqrt(n)
    est = a + .5 * (1 + math.erf((math.log(S / r["strike"]) / s + s / 2) / math.sqrt(2))) * (S - got[0])
    return {"contract": r["contract"], "strike": r["strike"], "est": round(est, 2), "wide": round((a - b) / a, 4)} if est > S - r["strike"] else None


def ranked(rows: list[dict]) -> list[dict]:
    """الثلاثُ مجتمعة: لكلّ صفةٍ ترتيبُها بين ما يكفيه الرصيد، والأقلُّ مجموعاً أوّلاً."""
    tot = [sum((o[k] * w > r[k] * w) * 2 + (o[k] == r[k]) for k, w in (("m6", 1), ("cheap", -1), ("corr", 1)) for o in rows) for r in rows]
    return [r for _, _, r in sorted(((t, r["s"], r) for t, r in zip(tot, rows)), key=lambda x: x[:2])]


def around(ch: dict, S: float, iv: float) -> dict:
    """من السلسلة ما حول السعر وحدَه: يكفي شكلَي العقد، ولا يبقى في الذاكرة سواه."""
    return {k: [{x: r.get(x) for x in ("contract", "strike", "bid", "ask")} for r in ch.get(k) or [] if abs(r["strike"] / S - 1) <= 3 * iv] for k in ("calls", "puts")}


def shaped(got: list[dict], deep: float = MAIN.deep, busy: set | tuple = ()) -> list[dict]:
    """لكلّ شركةٍ عقدُها بشكل الخطّة — وما لا عقدَ له يخرج."""
    return [{**r, **c} for r in got if (c := contract(r["ch"], r["S"], r["iv"], r["n"], deep, busy))]


async def offers(rows: list[dict], day: str) -> list[dict]:
    """لكلّ شركةٍ سلسلةُ عقدها: أجلُه من أوّل جمعةٍ بعد يومين، ورخصُه من أوّل جمعةٍ بعد خمسة كما قيس. قراءةٌ واحدةٌ للخطّتين."""
    from app.services.options_chain import chain
    out, sem = [], asyncio.Semaphore(4)

    async def one(r: dict) -> None:
        async with sem:
            try:
                base = await asyncio.wait_for(chain(r["s"]), 20) or {}
                S, exps = base.get("price"), base.get("expirations") or []
                e, f = friday(exps, day, 2), friday(exps, day, 5)
                if not S or not e or not f or not r["e"] or day <= r["e"] <= (date.fromisoformat(e["date"]) + timedelta(days=2)).isoformat():
                    return
                C = {base.get("expiry"): base}
                for t in dict.fromkeys((e["t"], f["t"])):
                    if t not in C:
                        C[t] = await asyncio.wait_for(chain(r["s"], t), 20) or {}
                n = len(sessions(day, e["date"]))
                iv = implied(C[f["t"]], len(sessions(day, f["date"])))
                if iv:
                    out.append({**r, "S": float(S), "iv": iv[1], "cheap": iv[1] / r["sd"], "expiry": e["date"], "t": e["t"], "n": n, "ch": around(C[e["t"]], float(S), iv[1])})
            except Exception:                                     # noqa: BLE001 — شركةٌ لا تصل سلسلتُها لا توقف البقيّة
                return
    await asyncio.gather(*(one(r) for r in rows))
    return out


# ══ القرار ══

_SEEN: dict = {}                                                       # الشركاتُ وعقودُها ليلتَها: دفتران وقراءةٌ واحدة


async def _once(k: str, day: str, make, ok_for: float = 86400.0):
    from app.services.saqr_trader import _now
    at, was, v = _SEEN.get(k, (None, "", None))
    if was != day or not v or (_now() - at).total_seconds() > ok_for:
        v = await make()
        _SEEN[k] = (_now(), day, v)
    return v


async def decide(d: dict, now: datetime, clock: tuple | None, kind: Shape = MAIN, busy: set | tuple = ()) -> tuple[str | None, bool, dict | None, float | None] | None:
    """(سببُ عدم الشراء، أهو قرارُ اليوم؟، الصفُّ، قوّةُ السوق) — أو ‏None: لم يحن وقتُه أو قُرِّر. لحساب الوسيط ولمحفظة صقر."""
    from app.services.broker_plans import purse
    from app.services.market_session import NY, _us_day
    from app.services.saqr_range import _today
    from app.services.saqr_trader import FEE
    day = _today(now)
    if not PG.allowed(kind.key) or not clock or d["day"] == day or not clock[1] - EARLY <= now < clock[1] - SHUT:
        return None
    if clock[1] - clock[0] < timedelta(hours=6):                  # نصفُ الجلسة لم يُقس
        return "لا شراء في نصف جلسة.", True, None, None
    st, over = await mood(now)
    if st is None:
        return ("لم تصل شموع السوق.", False, None, None) if now >= clock[1] - AT else None
    if now < clock[1] - AT:
        if over and st < NEAR:
            await _once("firms", day, lambda: field(now))
        return None
    if not over:
        return "السوق دون متوسط 200 يوم.", True, None, st
    if st >= BUY:
        return None, True, None, st
    if HU._live_rows(d):
        return "صفقة مفتوحة.", True, None, st
    rows = await _once("firms", day, lambda: field(now))
    got = await _once("offers", day, lambda: offers(rows, day), 180.0)
    cash = min(CAP, purse(d["rows"], START)["value"] - FEE)
    mine = shaped(got, kind.deep, busy)
    fit = ranked([r for r in mine if r["est"] * 100 <= cash])
    if not fit:
        return ("لا عقد يناسب الرصيد." if mine else "لم تصل أسعار العقود."), False, None, st
    r = fit[0]
    leave = sessions(day, r["expiry"])[:HOLD][-1]
    out = (datetime.combine(date.fromisoformat(leave), _us_day(date.fromisoformat(leave))[3], NY) - timedelta(minutes=5)).strftime("%H:%M")
    return None, True, {"id": f"{day}-{r['s']}", "date": day, "at": now.isoformat(), "contract": r["contract"], "symbol": r["s"], "type": "call", "strike": r["strike"], "expiry": r["expiry"], "t": r["t"],
                        "S": r["S"], "vol": round(r["iv"], 5), "st": round(st, 1), "est": r["est"], "wide": r["wide"], "qty": 1, "ask": min(round(r["est"] * (1 + OVER), 2), math.floor(cash) / 100),
                        "take_x": kind.take, "stop_x": 0.0, "leave": leave, "gat": out, "last_min": LAST, "wait_min": WAIT, "opened": now.isoformat(), "bk": {"sleeve": kind.key, "state": "new"}}, st


def note(d: dict, got: tuple, day: str) -> dict | None:
    """يُكتب القرارُ في دفتره — والصفُّ يعود ليُشترى."""
    why, done, row, st = got
    d.update(why=why, st=st if st is None else round(st, 1), day=day if done else d["day"])
    if row:
        d["rows"].append(row)
    return row


def held() -> set[str]:
    """العقودُ التي لهذه الخطّة عليها أمرٌ قائم — فلا تشتريها الأخرى: ترفض IBKR أمرين على جهتي عقدٍ واحد (الرمز 201)."""
    return {r["contract"] for r in HU._live_rows(load())}


async def step(now: datetime | None = None) -> None:
    from app.services import broker_firm50 as F5
    await turn(MAIN, load, save, _BUSY, F5.held, now)


async def turn(kind: Shape, load, save, busy: asyncio.Lock, other, now: datetime | None = None) -> None:
    """كلَّ خمس دقائق: يُتابَع ما اشتُري، وآخرَ الجلسة يُقرَّر لها مرّة. و‏other عقودُ الخطّة الأخرى القائمة."""
    from app.services import saqr_trader as T
    from app.services.saqr_range import _today
    now = now or T._now()
    await HU.follow(load, save, busy, now, AFTER)
    if not BM.enabled(HU._own()) or (got := await decide(load(), now, T.us_clock(now), kind, other())) is None:
        return
    async with busy:
        d = load()
        if d["day"] == _today(now):
            return
        row = note(d, got, _today(now))
        if row:
            row["opened"] = T._now().isoformat()                  # قراءةُ السوق تأخذ دقيقة — فالمهلةُ من وقت القرار
        save(d)
    if row:
        await HU.follow(load, save, busy)

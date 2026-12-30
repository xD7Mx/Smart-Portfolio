"""‏D1232 — جهةُ السوق الآن: شراءٌ أو بيعٌ، تُقرأ كلَّ دقيقةٍ من عدّة أدواتٍ معاً، ومنها وحدها يُختار عقدُ المضاربة اليومية.

المالك 2026-12-30: «الأهمّ أن تكون اختيارات الراصد في الاتجاه الصحيح»، و«استخدم أدوات متطورة لاكتشاف جهة السوق بشكل محدث»،
و«خلي التدفق يعرف وجهة السوق من خلالها حتى لا يختار اتجاهاً خاطئاً»، و«عند عدم الاتفاق يذكر محايد أو أيام العرضية أو الركود».

كما قيست (‏H305 — ‏scripts/research/saqr_paths/side_tools.py · 2,508 جلسات من 2016-11 إلى 2026-12):
- لكلٍّ من SPY وQQQ خمسُ قراءات: فوق افتتاحه · فوق إغلاق أمس · فوق متوسّط سعر اليوم بالحجم (VWAP) · خارج نطاق أوّل نصف ساعة · وصافي السيولة (CVD).
- والشركاتُ الكبرى: كم منها فوق سعر افتتاحها (‏uoa.CORE بلا الصناديق).
- الجهةُ متى اتّفقت القراءاتُ العشرُ ومعها 60٪ من الشركات، وبقيت كذلك عشرَ دقائق: أكمل السوقُ إليها في 57٪ من 1,297 يوماً (2022–2026: ‏61٪)،
  والشركاتُ وحدَها 53٪. وتظهر في نحو ثلاثة أيّامٍ من كلّ خمسة.
- وتبقى ما دام ميزانُ القراءات العشر في صالحها، ثمّ «محايد»: والأدواتُ غيرُ متّفقة، أو «عرضي»: والصندوقان داخل نطاق أوّل نصف ساعة، أو «ركود»:
  والمدى دون 70٪ والحجمُ دون 90٪ من المعتاد لساعته (باقي الحركة بعدها 70٪ من المعتاد).
"""
from __future__ import annotations

import asyncio
import os
from datetime import datetime, timedelta

FUNDS = ("SPY", "QQQ")
FIRMS_AT, FEW = 0.60, 30                                               # نصيبُ الشركات المتّفقة · وأقلُّ ما يُحكم به منها
STEADY = 10                                                            # دقائقُ ثباتها قبل أن تُقال
OUT = -3                                                               # وانقلبت على عقدٍ مفتوحٍ متى بلغ ميزانُ القراءات هذا ضدَّه
OPEN = 6                                                               # شموعُ أوّل نصف ساعة
STILL = (0.70, 0.90)                                                   # الركود: المدى والحجمُ من معتاد ساعتهما
GAP, OLD = 3, 300                                                      # دقائقُ انقطاعٍ يبدأ بعدها عدُّ الثبات من جديد · وعمرُ سعرٍ لا يُحكم به (بالثواني)
_BARS: dict[str, dict] = {}                                            # شموعُ اليوم في الذاكرة — تُجدَّد متى أُغلقت شمعة
_LOCK = asyncio.Lock()


def _path() -> str:
    d = os.path.join(os.environ.get("SP_STATE_DIR", "/app/storage"), "saqr")
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, "market_side.json")


def load() -> dict:
    from app.core.state_file import load_json
    return {"date": "", "at": None, "rows": [], "side": None, "since": None, "usual": None, **load_json(_path())}


def _ny(now: datetime) -> datetime:
    from app.services.market_session import NY
    return now.astimezone(NY)


def firms() -> list[str]:
    from app.services import uoa as U
    return [s for s in U.CORE if s not in U.ETFS and not s.startswith("^")]


# ══ القراءات — دوالُّ صافية ══

_sign = lambda x: (x > 0) - (x < 0)                                    # noqa: E731


def signs(bars: list[tuple], px: float, prev: float | None) -> dict | None:
    """قراءاتُ صندوقٍ من شموع يومه المكتملة ‏(الافتتاح، الأعلى، الأدنى، الإغلاق، الحجم) وسعره الآن — ولا قراءةَ قبل أوّل نصف ساعة."""
    if len(bars) < OPEN or not px or not prev:
        return None
    vol = sum(b[4] for b in bars)
    if vol <= 0:
        return None
    vwap = sum((b[1] + b[2] + b[3]) / 3 * b[4] for b in bars) / vol
    top, low = max(b[1] for b in bars[:OPEN]), min(b[2] for b in bars[:OPEN])
    cvd = sum((2 * b[3] - b[1] - b[2]) / (b[1] - b[2]) * b[4] for b in bars if b[1] > b[2])
    return {"open": _sign(px - bars[0][0]), "prev": _sign(px - prev), "vwap": _sign(px - vwap), "range": 1 if px > top else -1 if px < low else 0, "cvd": _sign(cvd)}


def agreed(spy: int, qqq: int, up: int, n: int) -> str | None:
    """الجهةُ في هذه القراءة وحدَها: الصندوقان كاملان ومعهما نصيبُ الشركات."""
    if n < FEW or abs(spy + qqq) != 10:
        return None
    w = "call" if spy > 0 else "put"
    return w if (up if w == "call" else n - up) >= FIRMS_AT * n - 1e-9 else None


def _m(hm: str) -> int:
    return int(hm[:2]) * 60 + int(hm[3:])


def steady(rows: list[list]) -> tuple[str, str] | None:
    """(الجهة، منذ متى) إن اتّفقت آخرُ القراءات على جهةٍ واحدةٍ بلا انقطاعٍ ‏STEADY دقائق — وإلا ‏None."""
    if not rows or not rows[-1][5]:
        return None
    w, first, last = rows[-1][5], rows[-1][0], rows[-1][0]
    for r in reversed(rows[:-1]):
        if r[5] != w or _m(first) - _m(r[0]) > GAP:
            break
        first = r[0]
    return (w, first) if _m(last) - _m(first) >= STEADY else None


def hold(d: dict) -> None:
    """الجهةُ المعلنة: تُقال متى ثبتت، وتبقى ما دام ميزانُ القراءات العشر في صالحها."""
    r = d["rows"][-1]
    if got := steady(d["rows"]):
        if got[0] != d["side"]:
            d.update(side=got[0], since=got[1])
    elif d["side"] and (r[3] + r[4]) * (1 if d["side"] == "call" else -1) <= 0:
        d.update(side=None, since=None)


def still(day: list[tuple], usual: dict | None) -> bool:
    """أركودٌ؟ المدى والحجمُ حتى الآن دون معتاد ساعتهما في عشرين جلسة."""
    k = len(day) - 1
    if not usual or k < OPEN - 1 or k >= len(usual["r"]):
        return False
    r, v = (max(b[1] for b in day) - min(b[2] for b in day)) / day[0][0], sum(b[4] for b in day)
    return r < STILL[0] * usual["r"][k] and v < STILL[1] * usual["v"][k]


def usual(D: dict, today) -> dict | None:
    """معتادُ المدى والحجم حتى كلّ شمعةٍ من شموع اليوم — وسيطُ عشرين جلسةٍ كاملةٍ قبله."""
    ds = [d for d in sorted(D) if d < today and len(D[d]) >= 76][-20:]
    if len(ds) < 10:
        return None
    R, V = [], []
    for d in ds:
        b = [D[d][t] for t in sorted(D[d])]
        hi = lo = None
        v, rs, vs = 0.0, [], []
        for x in b[:78]:
            hi, lo, v = max(hi or x[1], x[1]), min(lo or x[2], x[2]), v + x[4]
            rs.append((hi - lo) / b[0][0])
            vs.append(v)
        R.append(rs)
        V.append(vs)
    mid = lambda xs: sorted(xs)[len(xs) // 2]                          # noqa: E731
    n = min(map(len, R))
    return {"r": [round(mid([x[i] for x in R]), 6) for i in range(n)], "v": [round(mid([x[i] for x in V])) for i in range(n)]}


# ══ الجلب ══

async def _day(sym: str, now: datetime) -> list[tuple]:
    """شموعُ الخمس دقائق المكتملةُ من جلسة اليوم — ويُطلب المصدرُ متى أُغلقت شمعةٌ ولم تصل بعد."""
    from app.services.broker_flow import days
    from app.services.market_data import market_service as M
    from app.services.usage_tracker import can_call, record
    n = _ny(now)
    due = n.replace(minute=n.minute - n.minute % 5, second=0, microsecond=0)
    had = _BARS.get(sym) or {}
    if had.get("date") == n.date() and had["to"] >= due:
        return had["bars"]
    if can_call("yahoo_live"):
        record("yahoo_live")
        D = days(await asyncio.wait_for(M.primary._fetch_intraday(sym, "1d", "5m"), 20) or [], now).get(n.date()) or {}
        if D and (min(D).hour, min(D).minute) == (9, 35):
            _BARS[sym] = had = {"date": n.date(), "to": max(D), "bars": [D[t] for t in sorted(D)]}
    return had["bars"] if had.get("date") == n.date() and due - had["to"] <= timedelta(minutes=5) else []


async def read(now: datetime) -> tuple[list, list] | None:
    """(صفُّ القراءة، شموعُ SPY) — أو ‏None ما لم يصل كلُّ ما تحتاجه."""
    from app.services.live_quote import _num, prev_close, yahoo_quotes
    n = _ny(now)
    names = firms()
    q, *B = await asyncio.gather(asyncio.wait_for(yahoo_quotes([*names, *FUNDS]), 15), *(_day(s, now) for s in FUNDS))
    fresh = lambda s: (x := q.get(s)) and now.timestamp() - (_num(x.get("regularMarketTime")) or 0) <= OLD      # noqa: E731
    v = [q[s]["regularMarketPrice"] > q[s]["regularMarketOpen"] for s in names if fresh(s) and _num(q[s].get("regularMarketPrice")) and _num(q[s].get("regularMarketOpen"))]
    S = [signs(b, _num(q[s].get("regularMarketPrice")), prev_close(q[s])) if fresh(s) else None for s, b in zip(FUNDS, B)]
    if len(v) < FEW or not all(S):
        return None
    up, tot = sum(v), [sum(x.values()) for x in S]
    return [n.strftime("%H:%M"), up, len(v), *tot, agreed(*tot, up, len(v)), int(not any(x["range"] for x in S))], B[0]


async def _norm(now: datetime) -> dict | None:
    from app.services.broker_flow import days
    from app.services.market_data import market_service as M
    try:
        return usual(days(await asyncio.wait_for(M.get_bars("SPY", "5m"), 25) or [], now), _ny(now).date())
    except Exception:                                                  # noqa: BLE001 — بلا معتادٍ لا يُقال «ركود»
        return None


async def tick(now: datetime, clock: tuple[datetime, datetime] | None) -> dict:
    """قراءةُ الدقيقة: تُضاف إلى يومها وتُحكم بها الجهة. وما لم يصل لا يُكتب، فتبقى آخرُ قراءةٍ بوقتها."""
    from app.core.state_file import save_json
    async with _LOCK:
        d, day = load(), _ny(now).date().isoformat()
        if not clock or not clock[0] + timedelta(minutes=30) <= now < clock[1] or (d["date"] == day and d["rows"] and d["rows"][-1][0] == _ny(now).strftime("%H:%M")):
            return d
        got = await read(now)
        if d["date"] != day:
            if not got:
                return d
            d = {"date": day, "at": None, "rows": [], "side": None, "since": None, "usual": await _norm(now)}
        if got:
            row, bars = got
            d["rows"].append([*row, int(still(bars, d.get("usual")))])
            d["at"] = now.isoformat()
            hold(d)
            save_json(_path(), d)
        return d


# ══ ما يُسأل عنه ══

def fresh(d: dict, now: datetime) -> bool:
    return bool(d.get("at")) and d["date"] == _ny(now).date().isoformat() and now - datetime.fromisoformat(d["at"]) <= timedelta(minutes=GAP)


def ready(d: dict, now: datetime, frm: str, to: str) -> str | None:
    """الجهةُ التي يُشترى فيها الآن: ثابتةٌ في هذه الدقيقة نفسِها، وعشرُ دقائقها كلُّها بعد ‏frm، ولا تُقال بعد ‏to."""
    if not fresh(d, now) or d["rows"][-1][0] > to:
        return None
    got = steady([r for r in d["rows"] if r[0] >= frm])
    return got[0] if got else None


def past(d: dict, at: datetime) -> dict:
    """القراءاتُ كما كانت في تلك اللحظة (‏D1258)."""
    hm = _ny(at).strftime("%H:%M")
    rows = [r for r in d["rows"] if r[0] <= hm] if d.get("date") == _ny(at).date().isoformat() else []
    got = steady(rows)
    return {**d, "rows": rows, "at": moment(d["date"], rows[-1][0]) if rows else None, "since": got[1] if got else d.get("since")}


def against(d: dict, side: str, now: datetime) -> bool:
    """أانقلب السوقُ على عقدٍ في هذه الجهة؟"""
    return fresh(d, now) and (d["rows"][-1][3] + d["rows"][-1][4]) * (1 if side == "call" else -1) <= OUT


def word(d: dict) -> str:
    """‏call · ‏put · ‏flat ركود · ‏range عرضي · ‏mixed محايد."""
    r = d["rows"][-1]
    return d["side"] or ("flat" if r[7] else "range" if r[6] else "mixed")


def moment(day: str, hm: str) -> str:
    """ساعةُ نيويورك في يومها — لحظةٌ تُعرض بتوقيت الرياض."""
    from app.services.market_session import NY
    return datetime.fromisoformat(f"{day}T{hm}").replace(tzinfo=NY).isoformat()


def view(now: datetime) -> dict | None:
    """للّوحة: الكلمةُ والأدواتُ الثلاث ووقتُ آخر قراءة — وقبل أوّل قراءةٍ في يومه لا جهة."""
    d = load()
    if not d["rows"]:
        return None
    r, today = d["rows"][-1], d["date"] == _ny(now).date().isoformat()
    return {"at": d["at"], "today": today, "word": word(d), "since": d["since"] and moment(d["date"], d["since"]), "up": r[1], "n": r[2], "spy": r[3], "qqq": r[4]}

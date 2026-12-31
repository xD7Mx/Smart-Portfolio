"""السعرُ الحيُّ للرسم وحالةُ السوق (‏D761 · بأمر المالك 2026-11-17).

قال المالك: «في تبويب السوق الأمريكي داخل الرسم البياني اجعله مباشراً — بحدود المسموح، ولو متأخّراً مثل تريدينق فيو — أريد الأرقام
تتحرّك، أريد حيوية… ولازم أعرف إذا السوق مفتوح، مغلق، عطلة».

قِيس على الخادم (‏scripts/audit/live_sources_door.py · 2026-11-17 والسوقُ مفتوح):
  · ياهو ‏`/v7/finance/quote`: ‏NVDA ‏154.47 وزمنُه هو لحظةُ الطلب (‏Nasdaq Real Time Price) و‏`marketState` ‏REGULAR — **مباشر**،
    ويقبل رموزَ العقود (‏OCC) أيضاً. لكنّه محكومٌ بحصّة، فله عدّادٌ مستقلٌّ (‏`yahoo_live`) لا يستنزف حصّةَ التقييم.
  · مسحُ TradingView ‏`america`: ‏NVDA ‏154.45 · ‏`update_mode = delayed_streaming_900` (**مؤجّلٌ ربعَ ساعة**) · ‏`current_session`
    ‏market · وما قبل الافتتاح وبعده — في 0.03 ثانية وبلا حصّة. فهو الاحتياطُ، ويُوسَم «مؤجّل 15 دقيقة» ولا يُعرض كأنّه مباشر.
  · ‏`ksa`: ‏`current_session = out_of_session` بعد إغلاق «تداول» — يكشف العطلةَ التي لا يعرفها الجدول.
ويُخبَّأ الردُّ أربعَ ثوانٍ لكلّ رمز: كلُّ من يشاهد الرمزَ نفسَه يقرأ النداءَ نفسَه.

‏D782 (المالك 2026-11-21): «أبغى السعرَ يتحرّك، أبغى السعرَ تفاعلياً مباشراً — خاصّةً في السوق الأمريكي». فالسهمُ الأمريكيُّ والجلسةُ
الرسميةُ مفتوحة يُخبَّأ ثانيتين لا أربعاً (والواجهةُ تسأل كلَّ ثانيتين) — ما دام في حصّة ‏`yahoo_live` أكثرُ من ثلثها؛ فإن نقصت عاد
أربعاً فلا تنفد الحصّةُ فيسقط السعرُ إلى المصدر المؤجّل. والشاشاتُ المتعدّدةُ للرمز الواحد تقرأ النداءَ نفسَه.
"""
from __future__ import annotations

import asyncio
import json
import time
from contextvars import ContextVar
from datetime import datetime, timezone

from loguru import logger

from app.services.market_session import TV_STATE, YH_STATE, is_saudi, session_for

TTL = 4
TTL_FAST = 2          # ‏D782: السهمُ الأمريكيُّ في جلسته الرسمية
TV_EXCH = ("NASDAQ", "NYSE", "AMEX", "CBOE", "NYSE ARCA")
TV_COLS = ["close", "change", "change_abs", "volume", "open", "high", "low", "update_mode", "current_session",
           "premarket_close", "premarket_change", "postmarket_close", "postmarket_change", "description"]


def _num(v):
    return float(v) if isinstance(v, (int, float)) else None


def prev_close(q: dict) -> float | None:
    """‏D1157: إغلاقُ ما قبل السعر — السعرُ ناقصُ تغيّره. فحقلُ «الإغلاق السابق» في ياهو تأخّر جلسةً لمؤشّر S&P 500 وVIX1D (قيس على الخادم
    2026-12-24: السعر 7,378.44 وتغيّرُه ‎+60.37، والحقلُ 7,349.16 إغلاقُ ما قبله بيومين)، والتغيّرُ صحيحٌ في الرموز التسعة المقيسة كلِّها."""
    px, ch, f = (_num(q.get(k)) for k in ("regularMarketPrice", "regularMarketChange", "regularMarketPreviousClose"))
    if px is None or ch is None or px - ch <= 0:
        return f
    return f if f and abs((px - ch) / f - 1) < 1e-4 else round(px - ch, 4)


def close_before(q: dict, today, last) -> float | None:
    """إغلاقُ آخر جلسةٍ قبل اليوم (‏last) كما يقوله السعرُ الحيّ: قبل الافتتاح هو السعرُ نفسُه، وبعده إغلاقُ ما قبله — وسعرٌ أقدمُ منهما لا يقول شيئاً."""
    from app.services.market_session import NY
    at = _num(q.get("regularMarketTime"))
    d = datetime.fromtimestamp(at, NY).date() if at else today
    return prev_close(q) if d >= today else _num(q.get("regularMarketPrice")) if d == last else None


# ‏D1110: قلبُ صقر يقرأ ثلاثةَ رموزٍ كلَّ ثانيتين — وقيس بالشيفرة نفسِها: شاشةٌ واحدةٌ من الافتتاح تستنفد حصّةَ اليوم (15,000) عند 21:50،
# فلا يصل سعرٌ إلى قرار 23:50. فنداءٌ واحدٌ يخدم الثلاثة، ولا يمنع عدّادُ الشاشات قرارَ صقر ولا تسجيلَه (عشراتُ النداءات في اليوم)
HEART, _HEART_LOCK = ("QQQ", "SPY", "^GSPC"), asyncio.Lock()
_MUST: ContextVar[bool] = ContextVar("sp_live_must", default=False)


async def must_quotes(symbols: list[str]) -> dict:
    """أسعارُ قرارٍ أو تسجيلٍ في محفظة صقر — تُقرأ ولو استنفدت الشاشاتُ حصّةَ اليوم."""
    tok = _MUST.set(True)
    try:
        return await yahoo_quotes(symbols)
    finally:
        _MUST.reset(tok)


# ══ ‏D1197 (المالك 2026-12-27: «أسعارُ القائمة الجانبية متأخّرةٌ عن الشارت… ليست مباشرةً موحّدةً في التطبيق — السعوديُّ والأمريكيُّ والعقود») ══
# كانت القائمةُ تقرأ السهمَ الأمريكيَّ والعقدَ من مخبّأ ربع ساعة (‏price:yahoo) والرسمُ يقرؤه كلَّ ثانيتين. فصار لكلّ رمزٍ صفٌّ واحدٌ
# يقرؤه الاثنان، ومن حدّثه حدّث معه — في النداء نفسِه — كلَّ ما تعرضه القوائمُ الآن: رقمٌ واحدٌ وبلا زيادةٍ في نداءات المصدر
_ROWS: dict[str, tuple[float, dict]] = {}
_WATCH: dict[str, float] = {}
WATCH_SECONDS, WATCH_MAX = 20, 80
_ROWS_LOCK = asyncio.Lock()


def _keep(rows: dict) -> None:
    now = time.monotonic()
    for s, q in (rows or {}).items():
        if _num((q or {}).get("regularMarketPrice")) is not None:
            _ROWS[s] = (now, q)
    if len(_ROWS) > 1200:                                         # عقودٌ انقضت ورموزٌ لم يعد يسأل عنها أحد
        for s in sorted(_ROWS, key=lambda k: _ROWS[k][0])[:400]:
            _ROWS.pop(s, None)


async def shared_rows(symbols, max_age: float | None = None, watch: bool = False) -> dict:
    """{رمز: صفُّ ياهو} من الصفّ المشترك: ما عمرُه ضمن ‏`max_age` يُقرأ منه، والباقي بنداءٍ واحد."""
    syms = list(dict.fromkeys(str(s or "").upper().strip() for s in symbols if s))
    age = max_age if max_age is not None else shared_ttl()
    now = time.monotonic()
    if watch:
        _WATCH.update({s: now for s in syms})

    def stale(s, limit):
        r = _ROWS.get(s)
        return r is None or time.monotonic() - r[0] > limit
    if any(stale(s, age) for s in syms):
        async with _ROWS_LOCK:                                    # من سأل معه ينتظر نداءَه ثمّ يقرأ ما جاء به
            need = [s for s in syms if stale(s, age)]
            if need:
                for s in [s for s, t in _WATCH.items() if now - t > WATCH_SECONDS]:
                    _WATCH.pop(s, None)
                ride = [s for s in _WATCH if s not in need and stale(s, 1)]
                _keep(await yahoo_quotes((need + ride)[:max(WATCH_MAX, len(need))]))
    top = max(age, 60)                                            # المصدرُ لم يُجب: آخرُ رقمٍ ما دام دون الدقيقة، ثمّ الغياب
    return {s: _ROWS[s][1] for s in syms if not stale(s, top)}


def shared_ttl() -> float:
    """عمرُ الصفّ المقبول: ثانيتان إلّا قليلاً، ويتّسع متى قاربت حصّةُ اليوم النفاد."""
    from app.services.usage_tracker import remaining_fraction
    left = remaining_fraction("yahoo_live")
    return 1.5 if left > 1 / 3 else 4 if left > 0.1 else 20


async def _row(sym: str) -> dict | None:
    """صفُّ ياهو لرمزٍ أمريكيّ — ورموزُ قلب صقر الثلاثةُ من نداءٍ واحدٍ لمن سأل عنها معاً."""
    from app.services import cache
    if sym not in HEART:
        return (await shared_rows([sym])).get(sym)
    async with _HEART_LOCK:
        rows = cache.get("live:heart")
        if rows is None and (rows := await yahoo_quotes(list(HEART))):
            cache.set("live:heart", rows, 1)
            _keep(rows)
    return rows.get(sym)


async def yahoo_quotes(symbols: list[str]) -> dict:
    """{رمز: صفُّ ياهو} من ‏`/v7/finance/quote` — بعدّاد ‏`yahoo_live` المستقلّ؛ و{} عند التعذّر أو نفاد الحصّة."""
    import httpx
    from app.services.market_data import market_service as M
    from app.services.usage_tracker import can_call, record
    if not symbols or not (_MUST.get() or can_call("yahoo_live")):
        return {}
    record("yahoo_live")
    try:
        crumb = await M.primary._crumb()
    except Exception:                                             # noqa: BLE001
        crumb = None
    p = {"symbols": ",".join(symbols)}
    if crumb:
        p["crumb"] = crumb[0]
    H = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    try:
        async with httpx.AsyncClient(timeout=6, headers=H, cookies=(crumb[1] if crumb else {}), follow_redirects=True) as c:
            for host in ("query1", "query2"):
                r = await c.get(f"https://{host}.finance.yahoo.com/v7/finance/quote", params=p)
                if r.status_code == 200:
                    rows = ((r.json().get("quoteResponse") or {}).get("result")) or []
                    return {str(q.get("symbol") or "").upper(): q for q in rows}
    except Exception as e:                                        # noqa: BLE001
        logger.debug("السعرُ الحيّ/ياهو: {}", type(e).__name__)
    return {}


def _tv_blocking(market: str, tickers: list[str], cols: list[str]) -> dict:
    from curl_cffi import requests as cr
    body = {"symbols": {"tickers": tickers, "query": {"types": []}}, "columns": cols}
    with cr.Session(impersonate="chrome") as s:
        r = s.post(f"https://scanner.tradingview.com/{market}/scan", data=json.dumps(body), timeout=8,
                   headers={"Content-Type": "application/json", "Origin": "https://www.tradingview.com", "Referer": "https://www.tradingview.com/"})
    if r.status_code != 200:
        return {}
    return {row.get("s"): dict(zip(cols, row.get("d") or [])) for row in (json.loads(r.text or "{}").get("data") or [])}


async def tv_scan(market: str, tickers: list[str], cols: list[str] = TV_COLS) -> dict:
    try:
        return await asyncio.to_thread(_tv_blocking, market, tickers, cols)
    except Exception as e:                                        # noqa: BLE001
        logger.debug("السعرُ الحيّ/TradingView: {}", type(e).__name__)
        return {}


def from_yahoo(q: dict) -> dict:
    st = YH_STATE.get(str(q.get("marketState") or ""))
    ext = None
    if st == "pre" and _num(q.get("preMarketPrice")):
        ext = {"kind": "pre", "price": _num(q.get("preMarketPrice")), "change": _num(q.get("preMarketChange")), "change_pct": _num(q.get("preMarketChangePercent"))}
    elif st in ("post", "closed") and _num(q.get("postMarketPrice")):
        ext = {"kind": "post", "price": _num(q.get("postMarketPrice")), "change": _num(q.get("postMarketChange")), "change_pct": _num(q.get("postMarketChangePercent"))}
    t = q.get("regularMarketTime")
    return {"price": _num(q.get("regularMarketPrice")), "change": _num(q.get("regularMarketChange")), "change_pct": _num(q.get("regularMarketChangePercent")),
            "prev_close": prev_close(q), "open": _num(q.get("regularMarketOpen")), "high": _num(q.get("regularMarketDayHigh")),
            "low": _num(q.get("regularMarketDayLow")), "volume": _num(q.get("regularMarketVolume")),
            "time": datetime.fromtimestamp(t, tz=timezone.utc).isoformat(timespec="seconds") if isinstance(t, (int, float)) else None,
            "ext": ext, "name": q.get("shortName") or q.get("longName"), "currency": q.get("currency"),
            "earnings": datetime.fromtimestamp(q["earningsTimestamp"], tz=timezone.utc).isoformat(timespec="seconds")
            if isinstance(q.get("earningsTimestamp"), (int, float)) else None,
            "delayed": 0, "source": "ياهو", "_state": st}


def from_tv(row: dict) -> dict:
    st = TV_STATE.get(str(row.get("current_session") or ""))
    ext = None
    if st == "pre" and _num(row.get("premarket_close")):
        ext = {"kind": "pre", "price": _num(row.get("premarket_close")), "change": None, "change_pct": _num(row.get("premarket_change"))}
    elif st in ("post", "closed") and _num(row.get("postmarket_close")):
        ext = {"kind": "post", "price": _num(row.get("postmarket_close")), "change": None, "change_pct": _num(row.get("postmarket_change"))}
    mode = str(row.get("update_mode") or "")
    delayed = int(mode.rsplit("_", 1)[-1]) // 60 if mode.startswith("delayed") and mode.rsplit("_", 1)[-1].isdigit() else 0
    price, chg = _num(row.get("close")), _num(row.get("change_abs"))
    return {"price": price, "change": chg, "change_pct": _num(row.get("change")), "prev_close": (price - chg) if price is not None and chg is not None else None,
            "open": _num(row.get("open")), "high": _num(row.get("high")), "low": _num(row.get("low")), "volume": _num(row.get("volume")),
            "time": None, "ext": ext, "name": row.get("description"), "currency": None, "earnings": None,
            "delayed": delayed, "source": "TradingView", "_state": st}


async def live(symbol: str) -> dict | None:
    """السعرُ الحيُّ وحالةُ السوق لرمزٍ واحد — مخبّأٌ أربعَ ثوانٍ."""
    from app.services import cache
    sym = str(symbol or "").upper().strip()
    if not sym or len(sym) > 24:
        return None
    ck = f"live:{sym}"
    hit = cache.get(ck)
    if hit is not None:
        return hit
    out = None
    if is_saudi(sym):
        code = sym.replace(".SR", "").replace("^", "")
        rows = await tv_scan("ksa", [f"TADAWUL:{'TASI' if 'TASI' in code else code}"], ["close", "change", "update_mode", "current_session"])
        row = next(iter(rows.values()), None)
        st = TV_STATE.get(str((row or {}).get("current_session") or ""))
        out = {"symbol": sym, "price": None, "session": session_for(sym, st, "TradingView" if st else ""), "tape": st, "source": None}
        # ‏D844 (المالك 2026-11-30: «السعرُ في الرسم لا يتحدّث كما في القائمة — لازم تطابقٌ بين الشريط والمحفظة والرسم، بأسعار تداول»):
        # كان السعرُ الحيُّ للسهم السعوديّ فارغاً (الحالةُ وحدها) فلا تتحرّك شمعةُ الرسم، والقائمةُ واللسانُ والمحفظةُ من «تداول».
        # فالسعرُ هنا من المصدر نفسِه: لقطةُ «تداول» للشركة، وخدمةُ المؤشّر لتاسي — رقمٌ واحدٌ في كلّ شاشة
        # ‏D852 (المالك 2026-12-01: «الرسمُ والقائمةُ لا يجلبان أحدثَ سعرٍ من الموقع»): قِيس عمرُ اللقطة في الجلسة 48ث — كانت تُجدَّد بالجدول
        # (دقيقة) لأنّ هذا النداءَ وحده لم يوقظ «الطزاجةَ عند الطلب» (‏D289) التي يوقظها الفرزُ والسوق. فالرسمُ المفتوحُ يوقظها (≤5ث، نداءٌ واحد)
        try:
            from app.services import tadawul_market as TM
            if "TASI" in code:
                q = cache.get(TM.INDEX_KEY) or await TM.index_quote()
            else:
                TM.ensure_fresh()
                from app.services.market_data import MarketDataService
                q = MarketDataService._tadawul_price(code)
        except Exception:                                         # noqa: BLE001
            q = None
        if q and q.get("price"):
            out.update(price=q["price"], change=q.get("change"), change_pct=q.get("change_pct"), prev_close=q.get("prev_close"),
                       source="تداول", time=datetime.now(timezone.utc).isoformat(timespec="seconds"))
    else:
        q = await _row(sym)
        data = from_yahoo(q) if q and _num(q.get("regularMarketPrice")) else None
        if data is None and not sym.startswith("^") and not any(ch.isdigit() for ch in sym):
            rows = await tv_scan("america", [f"{x}:{sym.replace('-', '.')}" for x in TV_EXCH])
            row = max(rows.values(), key=lambda r: r.get("volume") or 0, default=None)
            data = from_tv(row) if row and _num(row.get("close")) else None
        st = (data or {}).pop("_state", None)
        out = {"symbol": sym, **(data or {"price": None}), "session": session_for(sym, st, (data or {}).get("source") or ""), "tape": st}
    out["at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    cache.set(ck, out, ttl_for(sym, (out.get("session") or {}).get("state"), out.get("source")))
    return out


async def board(symbols: list[str]) -> dict:
    """‏D1197: أسعارُ كلّ ما تعرضه الشاشةُ من غير السعوديّ في نداءٍ واحد: {الرمز: [السعر، النسبة]} وحالةُ السوق الأمريكيّ."""
    from app.services.market_session import us_session
    rows = await shared_rows(symbols[:WATCH_MAX], watch=True)
    return {"q": {s: [_num(q.get("regularMarketPrice")), _num(q.get("regularMarketChangePercent"))] for s, q in rows.items()},
            "us": us_session().get("state")}


def ttl_for(sym: str, state: str | None, source: str | None) -> int:
    """مدّةُ الخبء: ثانيتان للسهم الأمريكيّ المباشر (ياهو) في الجلسة الرسمية ما دام في الحصّة أكثرُ من ثلثها — وإلّا أربع (‏D782)."""
    from app.services.usage_tracker import remaining_fraction
    if state == "open" and source == "ياهو" and not is_saudi(sym) and remaining_fraction("yahoo_live") > 1 / 3:
        return TTL_FAST
    return TTL


async def sessions() -> dict:
    """حالةُ السوقين معاً لقوائم المراقبة (‏D762): الأمريكيُّ والسعوديّ — الجدولُ ويُقدَّم عليه ‏`current_session` من TradingView
    (‏SPY · تاسي) — مخبّأةٌ ثلاثين ثانية: نداءٌ واحدٌ للقائمة كلِّها لا نداءٌ لكلّ سطر.
    ‏D1265: وهذه حالُ **الأسعار** (متأخّرةٌ ربعَ ساعةٍ كتأخّرها) يبني عليها صقرٌ قرارَه؛ وما يُعرض للعين من ‏clock."""
    from app.services import cache
    hit = cache.get("live:sessions")
    if hit is not None:
        return hit
    us_row, sa_row = await asyncio.gather(tv_scan("america", ["AMEX:SPY"], ["close", "current_session"]),
                                          tv_scan("ksa", ["TADAWUL:TASI"], ["close", "current_session"]))
    st = lambda rows: TV_STATE.get(str((next(iter(rows.values()), None) or {}).get("current_session") or ""))   # noqa: E731
    out = {"us": session_for("SPY", st(us_row), "TradingView" if st(us_row) else "", tape=True),
           "sa": session_for("2222.SR", st(sa_row), "TradingView" if st(sa_row) else "", tape=True)}
    cache.set("live:sessions", out, 30)
    return out


async def clock() -> dict:
    """‏D1265: حالُ السوقين للشاشة على الساعة — «مفتوح» منذ الجرس لا بعد ربع ساعة، ومعها الجرسُ القادم."""
    got = await sessions()
    raw = lambda k: (got.get(k) or {}).get("state") if (got.get(k) or {}).get("source") == "TradingView" else None   # noqa: E731
    dead = lambda k: "closed" if raw(k) == "holiday" else raw(k)                                                      # noqa: E731
    return {"us": session_for("SPY", dead("us"), "TradingView"), "sa": session_for("2222.SR", dead("sa"), "TradingView")}

"""‏D1014 — الصفقاتُ غيرُ الاعتيادية في الخيارات الأمريكية: رصدُها ومتابعتُها حتى الانتهاء بمقياسين صادقين.

المالك 2026-12-11 (بلوحة منافسٍ «الصفقاتُ غيرُ الاعتيادية — تقرير 40 يوماً»): «جمعتُ هذه المعلومات من المنافس ووجدتُها بسيطةً جدّاً، ونحن لدينا
كلُّ القوّة». لوحتُه تعدّ «وصلت 40٪ فأكثر · 100٪ فأكثر · أعلى ربح 6,844٪» — وهي **الذروةُ** التي لمسها العقدُ في لحظةٍ ما لا ربحٌ محقَّق
(عقدُ ORCL ‎102C‎ يُحسب عندها «وصل 100٪» وقد أغلق يومَه بخسارة 76٪ وانتهى بأربعة سنتات — قِيس على الخادم).

فهنا لكلّ تنبيهٍ المقياسان معاً:
  · **الذروة** (كلوحته): أعلى سعرٍ رُصد بعد التنبيه مقابل سعر الدخول (العرضُ ساعتَها).
  · **المحقَّقُ بقاعدةٍ معلنة**: جنيٌ عند ‎+50٪‎ (أمرٌ محدَّد)، أو وقفٌ عند ‎−35٪‎ يُنفَّذ بسعر العيّنة التي رصدته (قد يكون دونه)، أو البيعُ
    بالطلب يومَ الانتهاء — أيُّها أسبق.
والعيّناتُ كلَّ ربع ساعةٍ في الجلسة (لا كلَّ صفقة) — فالذروةُ هنا أدنى من ذروة المنافس المرصودة لحظياً، وهذا معلَنٌ في اللوحة.

التنبيه: عقدٌ أجلُه ≤ ‎14‎ يوماً، حجمُه اليوم ‎≥ 500‎ وفوق ضعفَي اهتمامه المفتوح، ومالُه (الحجم × آخر سعر × 100) ‎≥ 50‎ ألف دولار، وعرضُه ≥ 5 سنتات.
"""
from __future__ import annotations

import asyncio
import json
import os
from datetime import datetime, timezone

from loguru import logger

CORE = ["SPY", "QQQ", "IWM", "AAPL", "NVDA", "TSLA", "AMD", "META", "MSFT", "AMZN", "GOOGL", "NFLX", "ORCL", "AVGO", "PLTR", "COIN",
        "MSTR", "SMCI", "MU", "INTC", "BABA", "NIO", "SOFI", "UBER", "SHOP", "CRM", "ADBE", "DIS", "BA", "JPM", "XOM", "SNOW", "ARM",
        "HOOD", "RIVN", "LULU", "COST", "WMT", "PYPL", "TSM"]
ETFS = {"SPY", "QQQ", "IWM", "DIA", "XLF", "XLE", "XLK", "SMH", "GLD", "SLV", "TLT", "ARKK", "SOXL", "TQQQ", "SQQQ", "UVXY"}
MAX_DTE, MIN_VOL, VOL_OI, MIN_PREM, MIN_ASK = 14, 500, 2.0, 50_000.0, 0.05
TP, SL = 0.50, -0.35                        # القاعدةُ المعلنة: جنيٌ ‎+50٪‎ · وقفٌ ‎−35٪‎ · وإلا البيعُ بالطلب يومَ الانتهاء
LEVELS = (40, 100, 200, 500, 1000)
KEEP = 3000
_JOB = {"on": False, "at": None, "msg": ""}


def _path() -> str:
    d = os.path.join(os.environ.get("SP_STATE_DIR", "/app/storage"), "saqr")
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, "uoa.json")


def load() -> dict:
    try:
        with open(_path(), encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {"alerts": []}
    except Exception:                                             # noqa: BLE001
        return {"alerts": []}


def save(d: dict) -> None:
    d["alerts"] = (d.get("alerts") or [])[-KEEP:]
    tmp = _path() + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False)
    os.replace(tmp, _path())


def _now() -> datetime:
    return datetime.now(timezone.utc)


def unusual(rows: list[dict], side: str) -> list[dict]:
    """ما يستوفي شرطَ التنبيه من صفوف سلسلةٍ واحدة."""
    out = []
    for o in rows or []:
        v, oi, last, ask = o.get("volume") or 0, o.get("oi") or 0, o.get("last") or 0, o.get("ask") or 0
        prem = v * last * 100
        if v >= MIN_VOL and v > VOL_OI * max(oi, 1) and prem >= MIN_PREM and ask >= MIN_ASK and o.get("contract"):
            out.append({"contract": o["contract"], "type": "call" if side == "C" else "put", "strike": o.get("strike"), "vol": int(v), "oi": int(oi),
                        "prem": round(prem), "entry": float(ask), "last": float(last or ask)})
    return out


def step(a: dict, bid: float | None, last: float | None, expired: bool) -> dict:
    """تحديثُ تنبيهٍ بعيّنةٍ جديدة: الذروةُ أعلى العيّنات، والقاعدةُ المعلنةُ تُحسم مرّةً أوّلَ ما يُبلغ حدُّها أو يحلّ الانتهاء."""
    px = max([x for x in (bid, last) if isinstance(x, (int, float))] or [0.0])
    e = a["entry"]
    if px > (a.get("peak") or 0):
        a["peak"], a["peak_at"] = px, _now().isoformat()
    a["peak_pct"] = round((a["peak"] / e - 1) * 100, 1) if e else 0.0
    a["cur"] = px
    if a.get("rule_pct") is None:
        b = bid if isinstance(bid, (int, float)) else last
        if isinstance(b, (int, float)) and b >= e * (1 + TP):
            a["rule_pct"], a["rule_why"] = TP * 100, "جنيٌ ‎+50٪‎"
        elif isinstance(b, (int, float)) and b <= e * (1 + SL):
            # الجنيُ أمرٌ محدَّدٌ يُنفَّذ بحدّه أو أفضل؛ والوقفُ يُنفَّذ بالسعر الذي رُصد عنده — لا يُحسب ‎−35٪‎ وقد رُصد السعرُ دونه
            a["rule_pct"], a["rule_why"] = round((b / e - 1) * 100, 1), "وقفٌ (‎−35٪‎ أو دونه بسعر العيّنة)"
        elif expired:
            a["rule_pct"], a["rule_why"] = round(((b or 0) / e - 1) * 100, 1) if e else -100.0, "البيعُ يومَ الانتهاء"
    if expired:
        a["status"] = "منتهية"
    return a


def stats(alerts: list[dict]) -> dict:
    """لوحةُ النتائج: الذروةُ بمستوياتها (كلوحة المنافس) والمحقَّقُ بالقاعدة — للكلّ وللشراء والبيع وللشركات والصناديق."""
    def one(xs: list[dict]) -> dict:
        n = len(xs)
        done = [x for x in xs if x.get("rule_pct") is not None]
        wins = [x for x in done if x["rule_pct"] > 0]
        r = {"n": n, "open": sum(1 for x in xs if x.get("status") != "منتهية"),
             "peak": {str(L): sum(1 for x in xs if (x.get("peak_pct") or 0) >= L) for L in LEVELS},
             "max_peak": max([x.get("peak_pct") or 0 for x in xs] or [0]),
             "rule_n": len(done), "rule_win": round(100 * len(wins) / len(done), 1) if done else None,
             "rule_avg": round(sum(x["rule_pct"] for x in done) / len(done), 1) if done else None}
        return r
    return {"all": one(alerts), "call": one([a for a in alerts if a["type"] == "call"]), "put": one([a for a in alerts if a["type"] == "put"]),
            "company": one([a for a in alerts if a["symbol"] not in ETFS]), "etf": one([a for a in alerts if a["symbol"] in ETFS])}


async def run(symbols: list[str] | None = None) -> dict:
    """دورةٌ واحدة: يرصد الجديدَ من سلاسل الآجال القريبة، ويحدّث القائمَ بعيّنته — والسلسلةُ نفسُها تخدم الاثنين (‏chain مخبوءةٌ عشرين ثانية)."""
    from app.services.options_chain import chain
    if _JOB["on"]:
        return {"busy": True}
    _JOB.update(on=True, at=_now().isoformat(), msg="")
    d = load()
    alerts = d.get("alerts") or []
    today = _now().date().isoformat()
    seen = {(a["contract"], a["date"]) for a in alerts}
    open_by_sym: dict[str, list[dict]] = {}
    for a in alerts:
        if a.get("status") != "منتهية":
            open_by_sym.setdefault(a["symbol"], []).append(a)
    watch = set(symbols or CORE)                                  # يُرصد الجديدُ من هذه وحدها، ويُتابَع القائمُ أينما كان
    syms = list(dict.fromkeys(list(watch) + list(open_by_sym)))
    sem = asyncio.Semaphore(4)
    new = 0

    async def one(sym: str) -> None:
        nonlocal new
        async with sem:
            try:
                base = await chain(sym)
                if not base:
                    return
                S = base.get("price")
                exps = [e for e in base.get("expirations") or [] if 0 <= (e.get("dte") or 99) <= MAX_DTE][:2]
                want = {a["t"] for a in open_by_sym.get(sym, []) if a.get("t")}
                chs = {}
                for t in dict.fromkeys([e["t"] for e in exps] + list(want)):
                    ch = await chain(sym, t)
                    if ch:
                        chs[t] = ch
                for e in exps:
                    ch = chs.get(e["t"])
                    if not ch or sym not in watch:
                        continue
                    for side, rows in (("C", ch.get("calls")), ("P", ch.get("puts"))):
                        for u in unusual(rows or [], side):
                            if (u["contract"], today) in seen:
                                continue
                            seen.add((u["contract"], today))
                            alerts.append({**u, "symbol": sym, "date": today, "at": _now().isoformat(), "expiry": e["date"], "t": e["t"],
                                           "dte": e.get("dte"), "S": S, "peak": u["entry"], "peak_pct": 0.0, "cur": u["entry"], "status": "مستمرة"})
                            new += 1
                for a in open_by_sym.get(sym, []):
                    ch = chs.get(a.get("t"))
                    if not ch:
                        continue
                    row = next((r for r in (ch.get("calls") if a["type"] == "call" else ch.get("puts")) or [] if r.get("contract") == a["contract"]), None)
                    expired = a["expiry"] < today
                    if row:
                        step(a, row.get("bid"), row.get("last"), expired)
                    elif expired:                                 # لا صفَّ له بعد الانتهاء — يُحسم بآخر عيّنةٍ لا بصفر
                        step(a, None, a.get("cur"), True)
            except Exception as e:                                # noqa: BLE001
                logger.info("الصفقاتُ غيرُ الاعتيادية: {} تعذّر ({})", sym, type(e).__name__)

    try:
        await asyncio.gather(*(one(s) for s in syms))
        for a in alerts:                                          # ما انقضى أجلُه ولم تعد له سلسلةٌ يُحسم بآخر عيّنة
            if a.get("status") != "منتهية" and a["expiry"] < today:
                step(a, None, a.get("cur"), True)
        d["alerts"], d["at"] = alerts, _now().isoformat()
        save(d)
        _JOB["msg"] = f"تنبيهاتٌ جديدة {new}"
        return {"new": new, "total": len(alerts)}
    finally:
        _JOB["on"] = False


def view(limit: int = 200) -> dict:
    d = load()
    al = d.get("alerts") or []
    return {"at": d.get("at"), "rule": {"tp": TP * 100, "sl": SL * 100}, "criteria": {"max_dte": MAX_DTE, "min_vol": MIN_VOL, "vol_oi": VOL_OI, "min_prem": MIN_PREM},
            "stats": stats(al), "alerts": [{**a, "etf": a["symbol"] in ETFS} for a in sorted(al, key=lambda a: a.get("at") or "", reverse=True)[:limit]], "job": dict(_JOB)}

"""‏D1018 — خطّةُ ما قبل الافتتاح الأمريكيّ: أين يكمن الربحُ واتّجاهُه قبل أن تبدأ الجلسة.

المالك 2026-12-11: «السوقُ الأمريكيُّ أصبح 23 ساعة، فلديه إمكانيةُ أن يتحضّر ويتجهّز قبل بدء الجلسة لاكتشاف الأرباح أين تكمن في اتّجاه الفرصة».

قبل الافتتاح بنحو ساعةٍ وأربع ساعات (‏15:45 و‏16:45 بتوقيت الرياض — قبل افتتاح الشتاء ‏17:30 والصيف ‏16:30 كلاهما للأولى):
لأنشط ‎400‎ رمزٍ له خيارات (‏uoa.wide_list) تُقرأ الأسعارُ دفعةً (خمسون رمزاً في الطلب — حصّةُ ‏yahoo_live المستقلّة، ثمانيةُ طلبات)،
ولكلّ رمزٍ ثلاثةُ شهود على الاتّجاه:
  · **الفجوة**: سعرُ ما قبل الجلسة (أو الجلسة الليلية إن حملها المصدر) مقابل إغلاق أمس — ‎±1.5٪‎ فأكثر شاهد.
  · **التدفّق**: صافي مال الصفقات غير الاعتيادية في الشراء مقابل البيع ليومين (‏uoa) — ‎200‎ ألفٍ فأكثر شاهد.
  · **فرصةُ صقر**: فرصةُ اليوم الموافَق عليها في مسح الرسم وجهتُها (‏saqr_council.opportunities).
ويُضاف وسمُ «نتائجُ اليوم» إن كان إعلانُ الأرباح في يومه (تقلّبٌ مضاعف — لا شاهدٌ على الاتّجاه).
ما اتّفق عليه شاهدان فأكثر بلا معارض ⇒ بندٌ في الخطّة باتّجاهه وأسبابه، مرتّبةً بعدد الشهود ثمّ بحجم الفجوة والتدفّق.

والخطّةُ ترتّب فرصَ اليوم في صيد صقر (ما اتّفقت عليه أوّلاً) — ولا تُضيف دخولاً لم توافق عليه بواباتُه، ولا تُخفّف منها شيئاً.
"""
from __future__ import annotations

import asyncio
import json
import os
from datetime import datetime, timedelta, timezone

GAP_MIN, FLOW_MIN, TOP = 1.5, 200_000.0, 25
_JOB = {"on": False}


def _path() -> str:
    d = os.path.join(os.environ.get("SP_STATE_DIR", "/app/storage"), "saqr")
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, "presession.json")


def load() -> dict:
    try:
        with open(_path(), encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except Exception:                                             # noqa: BLE001
        return {}


def _num(v):
    return float(v) if isinstance(v, (int, float)) else None


def ext_gap(q: dict) -> tuple[float | None, str]:
    """فجوةُ ما قبل الجلسة: الليليةُ إن حملها المصدر، وإلا ما قبل الافتتاح — مقابل إغلاق أمس."""
    prev = _num(q.get("regularMarketPreviousClose")) or _num(q.get("regularMarketPrice"))
    for k, lbl in (("overnightMarketPrice", "الجلسة الليلية"), ("preMarketPrice", "ما قبل الافتتاح")):
        px = _num(q.get(k))
        if px and prev:
            return round((px / prev - 1) * 100, 2), lbl
    return None, ""


def flows(alerts: list[dict], since: str) -> dict[str, float]:
    """صافي مال الصفقات غير الاعتيادية لكلّ رمز منذ ‏since: الشراءُ موجبٌ والبيعُ سالب."""
    out: dict[str, float] = {}
    for a in alerts or []:
        if (a.get("date") or "") >= since:
            out[a["symbol"]] = out.get(a["symbol"], 0.0) + (a.get("prem") or 0) * (1 if a.get("type") == "call" else -1)
    return out


def build(quotes: dict, flow: dict, opps: dict, today: str) -> list[dict]:
    """الشهودُ الثلاثة ⇒ بنودُ الخطّة (شاهدان فأكثر بلا معارض)."""
    items = []
    for sym in set(quotes) | set(flow) | set(opps):
        q = quotes.get(sym) or {}
        gap, src = ext_gap(q)
        votes, why = [], []
        if gap is not None and abs(gap) >= GAP_MIN:
            votes.append(1 if gap > 0 else -1)
            why.append(f"فجوة {gap:+.1f}٪ في {src}")
        f = flow.get(sym) or 0.0
        if abs(f) >= FLOW_MIN:
            votes.append(1 if f > 0 else -1)
            why.append(f"تدفّقٌ غير اعتياديّ {'شراءً' if f > 0 else 'بيعاً'} بنحو {abs(f) / 1e6:.1f} مليون دولار")
        o = opps.get(sym)
        if o:
            votes.append(1 if o.get("side") == "long" else -1)
            why.append(f"فرصةُ صقر اليوم ({o.get('setup') or ''} · جودة {o.get('quality') or '—'})".replace(" ( · ", " ("))
        if len(votes) < 2 or abs(sum(votes)) != len(votes):         # شاهدان فأكثر، ولا معارضَ بينها
            continue
        et = q.get("earningsTimestamp")
        earn = isinstance(et, (int, float)) and datetime.fromtimestamp(et, tz=timezone.utc).date().isoformat() == today
        items.append({"symbol": sym, "name": q.get("shortName") or (o or {}).get("name"), "side": "long" if votes[0] > 0 else "short",
                      "votes": len(votes), "gap": gap, "gap_src": src or None, "flow": round(f), "opp": bool(o), "earnings": earn,
                      "price": _num(q.get("preMarketPrice")) or _num(q.get("regularMarketPrice")), "why": why})
    items.sort(key=lambda x: (-x["votes"], -(abs(x["gap"] or 0) + abs(x["flow"]) / 1e6)))
    return items[:TOP]


async def plan() -> dict:
    """تُبنى الخطّةُ وتُحفظ."""
    from app.services import uoa
    from app.services.live_quote import yahoo_quotes
    from app.services import saqr_council as CN
    if _JOB["on"]:
        return {"busy": True}
    _JOB["on"] = True
    try:
        syms = await uoa.wide_list() or list(uoa.CORE)
        syms = list(dict.fromkeys(list(uoa.CORE) + syms))
        quotes: dict = {}
        for i in range(0, len(syms), 50):
            quotes.update(await yahoo_quotes(syms[i:i + 50]) or {})
            await asyncio.sleep(0.2)
        now = datetime.now(timezone.utc)
        since = (now - timedelta(days=3)).date().isoformat()
        flow = flows(uoa.load().get("alerts") or [], since)
        try:
            opps = CN.opportunities("us", wide=True)
        except Exception:                                         # noqa: BLE001
            opps = {}
        items = build(quotes, flow, opps, now.date().isoformat())
        d = {"at": now.isoformat(), "date": now.date().isoformat(), "read": len(quotes), "items": items}
        tmp = _path() + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False)
        os.replace(tmp, _path())
        return {"read": len(quotes), "items": len(items)}
    finally:
        _JOB["on"] = False


def sides(today: str | None = None) -> dict[str, str]:
    """{رمز: اتّجاه} من خطّة اليوم — لترتيب صيد صقر وحده."""
    d = load()
    today = today or datetime.now(timezone.utc).date().isoformat()
    return {x["symbol"]: x["side"] for x in d.get("items") or []} if d.get("date") == today else {}


def view() -> dict:
    d = load()
    return {"at": d.get("at"), "date": d.get("date"), "read": d.get("read") or 0, "items": d.get("items") or [],
            "rules": {"gap": GAP_MIN, "flow": FLOW_MIN}}

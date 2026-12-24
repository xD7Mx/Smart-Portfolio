"""‏D1018 — خطّةُ ما قبل الافتتاح الأمريكيّ: أين يكمن الربحُ واتّجاهُه قبل أن تبدأ الجلسة.

المالك 2026-12-11: «السوقُ الأمريكيُّ أصبح 23 ساعة، فلديه إمكانيةُ أن يتحضّر ويتجهّز قبل بدء الجلسة لاكتشاف الأرباح أين تكمن في اتّجاه الفرصة».

قبل الافتتاح بنحو ساعةٍ وأربع ساعات (‏15:45 و‏16:45 بتوقيت الرياض — قبل افتتاح الشتاء ‏17:30 والصيف ‏16:30 كلاهما للأولى):
لأنشط ‎400‎ رمزٍ له خيارات (‏uoa.wide_list) تُقرأ الأسعارُ دفعةً (خمسون رمزاً في الطلب — حصّةُ ‏yahoo_live المستقلّة، ثمانيةُ طلبات)،
ولكلّ رمزٍ ثلاثةُ شهود على الاتّجاه:
  · **الفجوة**: سعرُ ما قبل الجلسة (أو الجلسة الليلية إن حملها المصدر) مقابل إغلاق أمس — ‎±1.5٪‎ فأكثر شاهد.
  · **التدفّق**: صافي مال الصفقات غير الاعتيادية في الشراء مقابل البيع ليومين (‏uoa) — ‎200‎ ألفٍ فأكثر شاهد.
  · **فرصةُ صقر**: فرصةُ اليوم الموافَق عليها في مسح الرسم وجهتُها (‏saqr_council.opportunities).
  · **الخبر** (‏D1019 — المالك: «محيطاً بجميع أخبار الرموز والعقود، ويعرف من المستفيدُ من الخبر ومن غيرُ المستفيد»): خبرُ الشركة نفسِها بقراءة
    صقر القائمة (‏saqr_council.read_news — قوّةٌ 2 فأكثر)، وأخبارُ السوق الأمريكيّ اليوم يقرؤها النموذجُ مرّةً فيسمّي **المستفيدين والمتضرّرين**
    من مجال المسح وحده وبسببٍ من العنوان نفسِه (رمزٌ خارج المجال يُحذف — لا اختلاق) — حدثٌ قوّتُه 2 فأكثر شاهد.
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
NEWS_MIN, POOL = 2, 30
US_QUERIES = ["stock market today", "premarket movers", "stocks to watch today", "stock upgrade downgrade analyst", "earnings beat miss shares",
              "Fed rates stocks", "tariffs stocks impact", "chip stocks", "FDA approval shares", "merger acquisition deal shares"]
SPILL_PROMPT = """أنت محلّلُ أسهمٍ أمريكيّ محترف قبل افتتاح الجلسة. أمامك عناوينُ أخبار السوق الأخيرة وقائمةُ رموزٍ مسموحة.
لكلّ حدثٍ مؤثّرٍ في العناوين: من المستفيدُ ومن المتضرّر من الرموز المسموحة وحدها (الشركةُ نفسُها، ومنافسوها، ومورّدوها، وعملاؤها، وقطاعُها) —
والسببُ من العنوان نفسِه بجملةٍ عربيةٍ قصيرة. لا تُضف معلومةً من خارج العناوين، ولا رمزاً من خارج القائمة، ولا حدثاً بلا عنوان.
strength: 1 أثرٌ طفيف · 2 حدثٌ مهمّ · 3 حدثٌ جوهريّ.
JSON فقط: {{"events": [{{"event": "...", "strength": 2, "up": [{{"s": "SYM", "why": "..."}}], "down": [{{"s": "SYM", "why": "..."}}]}}]}}

الرموزُ المسموحة: {syms}

العناوين:
{heads}
"""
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
    from app.services.live_quote import prev_close
    px = _num(q.get("regularMarketPrice"))                        # ‏D1157: خارج الجلسة «سعرُها» هو إغلاقُ أمس، و«السابقُ» ما قبله — فكانت الفجوةُ تحمل حركةَ أمس معها
    prev = px if px and q.get("marketState") not in (None, "REGULAR") else prev_close(q) or px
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


def spill_map(events: list[dict], allowed: set[str]) -> tuple[list[dict], dict[str, dict]]:
    """أحداثُ النموذج ⇒ (أحداثٌ نظيفة، {رمز: {"sign","why","strength"}}): الرمزُ خارج المجال يُحذف، والحدثُ دون ‏NEWS_MIN لا يشهد."""
    clean, out = [], {}
    for e in events or []:
        if not isinstance(e, dict) or not str(e.get("event") or "").strip():
            continue
        st = e.get("strength")
        st = max(0, min(3, int(st))) if isinstance(st, (int, float)) else 0
        up = [x for x in e.get("up") or [] if isinstance(x, dict) and str(x.get("s") or "").upper() in allowed]
        dn = [x for x in e.get("down") or [] if isinstance(x, dict) and str(x.get("s") or "").upper() in allowed]
        if not up and not dn:
            continue
        clean.append({"event": str(e["event"])[:200], "strength": st, "up": [{"s": x["s"].upper(), "why": str(x.get("why") or "")[:140]} for x in up],
                      "down": [{"s": x["s"].upper(), "why": str(x.get("why") or "")[:140]} for x in dn]})
        if st < NEWS_MIN:
            continue
        for sign, xs in ((1, up), (-1, dn)):
            for x in xs:
                s = x["s"].upper()
                if s not in out or st > out[s]["strength"]:
                    out[s] = {"sign": sign, "strength": st, "why": f"{'مستفيدٌ' if sign > 0 else 'متضرّرٌ'} من خبر: {str(e['event'])[:90]}"}
    return clean, out


def news_votes(company: dict, spill: dict) -> dict[str, dict]:
    """شاهدُ الخبر لكلّ رمز: خبرُ الشركة نفسِها (قوّة ≥2) أوّلاً، وإلا أثرُ أخبار السوق عليه؛ ومتعارضان ⇒ لا شاهد."""
    out = {}
    for s in set(company) | set(spill):
        c = company.get(s) or {}
        cs = (1 if c.get("impact") == "إيجابي" else -1 if c.get("impact") == "سلبي" else 0) if (c.get("strength") or 0) >= NEWS_MIN else 0
        sp = spill.get(s)
        if cs and sp and sp["sign"] != cs:
            continue
        if cs:
            out[s] = {"sign": cs, "why": f"خبرُ الشركة: {c.get('event') or c.get('impact')}"}
        elif sp:
            out[s] = {"sign": sp["sign"], "why": sp["why"]}
    return out


def build(quotes: dict, flow: dict, opps: dict, today: str, news: dict | None = None) -> list[dict]:
    """الشهودُ الأربعة ⇒ بنودُ الخطّة (شاهدان فأكثر بلا معارض)."""
    items = []
    news = news or {}
    for sym in set(quotes) | set(flow) | set(opps) | set(news):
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
        nw = news.get(sym)
        if nw:
            votes.append(nw["sign"])
            why.append(nw["why"])
        if len(votes) < 2 or abs(sum(votes)) != len(votes):         # شاهدان فأكثر، ولا معارضَ بينها
            continue
        et = q.get("earningsTimestamp")
        earn = isinstance(et, (int, float)) and datetime.fromtimestamp(et, tz=timezone.utc).date().isoformat() == today
        items.append({"symbol": sym, "name": q.get("shortName") or (o or {}).get("name"), "side": "long" if votes[0] > 0 else "short",
                      "votes": len(votes), "gap": gap, "gap_src": src or None, "flow": round(f), "opp": bool(o), "news": bool(nw), "earnings": earn,
                      "price": _num(q.get("preMarketPrice")) or _num(q.get("regularMarketPrice")), "why": why})
    items.sort(key=lambda x: (-x["votes"], -(abs(x["gap"] or 0) + abs(x["flow"]) / 1e6)))
    return items[:TOP]


async def read_news(syms: list[str], quotes: dict, flow: dict, opps: dict) -> tuple[list[dict], dict]:
    """‏D1019: أخبارُ السوق اليوم (عناوين «جوجل نيوز» — مصدرٌ قائم) ⇒ المستفيدون والمتضرّرون من المجال؛ وأخبارُ الشركات لأقوى ‏POOL مرشّحاً
    (عناوينُ ياهو بقراءة صقر القائمة، مخبّأةٌ ساعتين). وتعذُّرُ أيٍّ منها ⇒ لا شاهدَ منه (لا اختلاق)."""
    from app.services import saqr_council as CN
    from app.services import research_desk as RD
    from app.services.news_fetcher import _collect, _dedup_stories
    allowed = {s.upper() for s in syms}
    events, spill = [], {}
    try:
        heads = _dedup_stories(await asyncio.wait_for(_collect(US_QUERIES, "Markets", max_age_days=2, count=8, lang="en"), 40))[:70]
        if heads:
            body = "\n".join(f"- [{str(h.get('published') or '')[:10]}] {h.get('headline')} ({h.get('source') or ''})" for h in heads)
            got = await RD._gemini([{"text": SPILL_PROMPT.format(syms=", ".join(sorted(allowed)), heads=body)}], max_tokens=3000, temperature=0.1)
            events, spill = spill_map((got or {}).get("events") if isinstance(got, dict) else [], allowed)
    except Exception:                                             # noqa: BLE001
        pass
    pool = sorted(set(quotes) | set(flow) | set(opps), key=lambda s: -(abs(ext_gap(quotes.get(s) or {})[0] or 0) + abs(flow.get(s) or 0) / 1e6
                                                                      + (5 if s in opps else 0)))[:POOL]
    company: dict = {}
    try:
        hd = dict(zip(pool, await asyncio.gather(*(CN.heads_us(s) for s in pool))))
        company = {k: v for k, v in (await CN.read_news("us", hd)).items() if v}
    except Exception:                                             # noqa: BLE001
        pass
    return events, news_votes(company, spill)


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
        events, news = await read_news(syms, quotes, flow, opps)
        items = build(quotes, flow, opps, now.date().isoformat(), news)
        d = {"at": now.isoformat(), "date": now.date().isoformat(), "read": len(quotes), "items": items, "events": events[:12]}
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
    return {"at": d.get("at"), "date": d.get("date"), "read": d.get("read") or 0, "items": d.get("items") or [], "events": d.get("events") or [],
            "rules": {"gap": GAP_MIN, "flow": FLOW_MIN}}

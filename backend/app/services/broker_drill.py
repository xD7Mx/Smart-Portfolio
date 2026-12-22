"""‏D1100 — امتحانُ التنفيذ قبل الحساب الأساسيّ: كلَّ يومِ تداولٍ يُباع في مزاد الإغلاق سهمُ الأمس ويُشترى سهمٌ للغد، بالطريق الذي يسلكه مسارُ الارتداد نفسِه.

المالك 2026-12-21: «هيا أنجز العمل لننتقل للحساب الأساسيّ ونبدأ رحلة النجاح». والجاهزيةُ في ‏docs/IBKR_LIVE_PLAN.md عشرُ صفقاتٍ متتاليةٍ عبر الوسيط بلا خطأ تنفيذ، وإشاراتُ
مسار الارتداد نحو 14 في السنة فلا تكتمل بها قبل أشهر. والامتحانُ يُتمّها في أحدَ عشر يومَ تداول:

- سهمٌ واحدٌ من TQQQ ثمّ من UPRO بالتناوب، بأمرٍ محدَّدٍ في مزاد الإغلاق (‏broker_mirror.auction ثمّ ‏auction_fill — لا طريقَ ثانياً، وإلا امتُحن غيرُ ما سيعمل).
- على الحساب التجريبيّ وحده، وبعلامة ‏saqr:test، ولا يدخل محفظةَ صقر ولا نتائجَه.
- الصفقةُ النظيفةُ شراءٌ ثمّ بيعٌ نُفّذا. وأمرٌ لم يصل أو لم يُنفَّذ والإغلاقُ ضمن حدّه، أو سهمٌ اشتُري وليس في الحساب، خطأٌ يُعيد العدَّ من الصفر.
- يتنحّى يومَ يكون لمسار الارتداد مركزٌ أو أمر، ويتوقّف بإيقاف المالك أوامرَ صقر إلى IBKR، وينتهي وحده عند العاشرة بلا سهمٍ باقٍ.
"""
from __future__ import annotations

import os
from datetime import datetime, timedelta

from app.services import broker_ibkr as BK
from app.services import broker_mirror as BM
from app.services import saqr_rebound as RB

NEED = 10                                       # صفقاتٌ متتاليةٌ بلا خطأ تنفيذ
FROM, TO = 8, RB.DIP_TO                         # بعد قرار المسار بدقيقتين (15:52) وقبل أن يُغلق بابُ المزاد
FUNDS = tuple(f for _, f in RB.PAIRS)


def _path() -> str:
    d = os.path.join(os.environ.get("SP_STATE_DIR", "/app/storage"), "saqr")
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, "broker_drill.json")


def load() -> dict:
    from app.core.state_file import load_json
    return {"clean": 0, "hold": {}, "rows": [], "day": None, "done": None, "why": None, **load_json(_path())}


def save(d: dict) -> None:
    from app.core.state_file import save_json
    d["rows"] = d["rows"][-60:]
    save_json(_path(), d)


def view() -> dict | None:
    """لبطاقة الوسيط: كم صفقةً متتاليةً نظيفة، وما يمنع التالية إن كان."""
    if not BK.configured() or BK.live():                          # ‏D1101: اكتمل قبل ربط الأساسيّ
        return None
    d = load()
    return {"clean": d["clean"], "need": NEED, "done": bool(d["done"]), "why": d["why"]}


def _open(d: dict) -> list[dict]:
    return [r for r in d["rows"] if r["state"] in ("retry", "sent")]


def halted() -> None:
    """‏D1102: أوقف المالكُ الأوامر — فما أُلغي من أوامر الامتحان ليس خطأَ تنفيذ."""
    d = load()
    if rows := _open(d):
        for r in rows:
            r["halted"] = True
        save(d)


def _fault(d: dict, text: str) -> None:
    d.update(clean=0, why=f"{text}، فبدأ العدّ من جديد.")


def _day(iso: str) -> str:
    from app.services.research_paper import MONTHS
    return f"{int(iso[8:])} {MONTHS[int(iso[5:7]) - 1]}"


async def tick(now: datetime | None = None) -> None:
    """دقيقةُ المزاد: تسجيلُ ما أُرسل بعد الإغلاق بدقيقة، ثمّ أمرُ اليوم في وقته."""
    from app.services import saqr_trader as T
    if not BK.configured() or BK.live():
        return
    now = now or T._now()
    d, clock = load(), T.us_clock(now)
    await _settle(d, now)
    if clock and not d["done"]:
        await _decide(d, now, clock)


async def _settle(d: dict, now: datetime) -> None:
    for r in _open(d):
        if now < datetime.fromisoformat(r["close"]) + timedelta(seconds=RB.AFTER_S):
            continue
        px = await RB.close_px(r, now)
        got = await BM.auction_fill(r, now, px)
        if got is None:                                           # لم يُحسم بعد — في الدقيقة التالية
            continue
        (n, at, fee), buy, sent = got, r["side"] == "BUY", r["state"] == "sent"
        r.update(state="done" if n else "missed", px=at if n else None, fee=fee, official=px)
        if n and buy:
            d["hold"][r["fund"]] = {"date": r["date"], "px": at}
        elif n:
            d["hold"].pop(r["fund"], None)
            d["clean"] += 1
            if d["clean"] >= NEED:
                d.update(done=now.isoformat(), why=None)
        elif not r.get("halted") and (px is None or (px <= r["lmt"] if buy else px >= r["lmt"])):
            _fault(d, f"أمر {'شراء' if buy else 'بيع'} {r['fund']} يوم {_day(r['date'])} " + ("لم تنفّذه IBKR" if sent else f"لم يصل إلى IBKR ({r.get('err')})"))
        save(d)


async def _decide(d: dict, now: datetime, clock: tuple[datetime, datetime]) -> None:
    from app.services import saqr_trader as T
    from app.services.live_quote import must_quotes as yahoo_quotes
    m, close_m, today = RB._minutes(now, clock)
    if not close_m - FROM <= m < close_m - TO:
        return
    st = T.load()
    if BM.channel(st, "SELL", {"bk": True}) != "broker":
        return
    late = [r for r in _open(d) if r["state"] == "retry" and r["date"] == today]
    if late or d["day"] == today:                                 # ما لم يؤكَّد وصولُه يُعاد بعلامته نفسِها
        for r in late:
            await _send(d, r)
        return
    if RB.pos_of(st) or st.get("dip_q"):
        d.update(day=today, why="ينتظر: لمسار الارتداد مركزٌ أو أمرٌ في السوق.")
        save(d)
        return
    snap, err = await BK.snapshot()
    if snap is None:
        d["why"] = f"ينتظر الاتصال بـIBKR ({err})."
        save(d)
        return
    if snap.get("paper") is not True or not str(snap.get("account") or "").startswith("DU"):
        return                                                    # للحساب التجريبيّ وحده
    q = await yahoo_quotes(list(FUNDS))
    px = {}
    for f in FUNDS:
        row = q.get(f) or {}
        at = row.get("regularMarketTime")
        px[f] = RB.clean_quote(row) if isinstance(at, (int, float)) and now.timestamp() - at <= 150 else (None, None, None)
    if any(v[0] is None for v in px.values()):
        d["why"] = "ينتظر سعراً حيّاً لـTQQQ وUPRO."
        save(d)
        return
    gone = [f for f in d["hold"] if BM._held(snap, f) < 1]
    if gone and m < close_m - TO - 1:                             # قد لا تكون المراكزُ حُمّلت بعد إعادة الاتّصال — نظرةٌ أخرى
        return
    d["why"] = None
    for f in gone:
        _fault(d, f"سهم {f} المشترى يوم {_day(d['hold'].pop(f)['date'])} ليس في الحساب")
    base = {"date": today, "close": clock[1].isoformat(), "qty": 1, "state": "retry"}
    new = [{**base, "side": "SELL", "fund": f, "lmt": round(px[f][0] * RB.FLOOR, 2), "had": 1} for f in d["hold"]]
    f = next((x for x in FUNDS if x not in d["hold"]), None)
    if f and d["clean"] + len(new) < NEED:                        # والأخيرةُ تُباع ولا يُشترى بعدها
        new.append({**base, "side": "BUY", "fund": f, "lmt": round(px[f][1] * RB.CAP, 2), "had": 0})
    for r in new:
        r["ref"] = BM.ref("test", f"drill-{today}-{r['fund']}", "in" if r["side"] == "BUY" else "out")
    d["rows"] += new
    d["day"] = today
    save(d)                                                       # في الدفتر أوّلاً ثمّ إلى IBKR
    for r in new:
        await _send(d, r)


async def _send(d: dict, r: dict) -> None:
    err = await BM.auction(r)
    r.update(err=err, state="retry" if err else "sent")
    save(d)

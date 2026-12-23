"""‏D1130 — امتحانُ العقد اليوميّ على الحساب التجريبيّ: كلَّ يوم تداولٍ أربعةُ عقودٍ من ‏XSPBW بأوامرَ حقيقيّة، تُشترى قبيل الإغلاق وتُحسم بإغلاق الجلسة التالية.

المالك 2026-12-23: «نعم أقبل، لأنّ الوسيط حتى الآن بمالٍ تجريبيّ، لا تتردّد الآن» — على أن يبدأ الأساسيُّ بعقدٍ واحدٍ بعد عشر عملياتٍ نظيفة.

أقوى مسارات صقر (‏D1105 · ‏D1116 · ‏D1118) يشتري هذا العقدَ في أيّام القوّة وحدها، نحو 44 يوماً في السنة — فلم يخرج به إلى الوسيط أمرٌ واحدٌ بعد، ولا يُعرف قبل ليلته الأولى
أيُقبل أمرُه ويُنفَّذ بسعره ويُحسم بما حُسب له. فهذا يشتريه كلَّ يومٍ بالطريق نفسِه من ‏saqr_range: قراءتُه (‏read) ودرجتُه وحدُّ سعره (‏one) وأمرُه (‏order) وما نُفّذ منه (‏filled)
وإغلاقُه الرسميّ (‏close_of) وحسمُه (‏paid) — لا طريقَ ثانياً، وإلا امتُحن غيرُ ما سيعمل.

- أربعةُ عقودٍ في الليلة، واحدٌ من كلّ درجة: بُعدُ أقوى الليالي (‏−0.7) وليلة القوّة العادية (‏−0.8) ثمّ أقربُ منهما وأبعد (‏−0.6 · ‏−0.9) — بعلامة ‏saqr:test، ولا تدخل محفظةَ
  صقر ولا نتائجَه. ‏D1136 (المالك: «فأنا متأخّرٌ يومين عملٍ عن الدخول بمالٍ حقيقيّ»): كانا عقدين فيكتمل الامتحانُ في خمس ليالٍ، وبالأربعة في ثلاث — وفيها جلسةٌ مختصرةٌ
  وعطلةٌ طويلة — ويُعرف سعرُ السوق الحقيقيُّ عند أربعة أبعادٍ كلَّ ليلة.
- العمليةُ النظيفة: أمرٌ وصل، ونُفّذ بحدّه فأدنى، ووُجد عقدُه في الحساب في يوم حسمه، وحُسم بإغلاق المؤشّر الرسميّ — ربح أم خسر.
- وأمرٌ لم يصل، أو عقدٌ نُفّذ وليس في الحساب، أو بقي فيه بعد انتهائه، خطأٌ يُعيد العدَّ من الصفر. وما طلب السوقُ فيه أكثرَ من الحدّ ليس خطأً ولا عملية.
- ينتظر قرارَ صقر أوّلاً ولا يشتري درجةً اشتراها، ويقف بإيقاف المالك الأوامرَ أو فكّه الربط، وينتهي وحده عند العاشرة.
"""
from __future__ import annotations

import os
from datetime import datetime, timedelta

from app.services import broker_ibkr as BK
from app.services import broker_mirror as BM
from app.services import saqr_range as RG

NEED = 10                                       # عملياتٌ متتاليةٌ بلا خطأ تنفيذ
WAYS = (("b", RG.HOT_DOWN), ("a", RG.ONE_DOWN), ("c", RG.BACK_DOWN), ("d", 0.9))   # درجاتُ الليلة: كأقوى الليالي، ثمّ كليلة القوّة العادية، ثمّ أقربُ وأبعد (‏D1136)
FEE_S = 180                                     # أقصى انتظارٍ لخبر العمولة بعد الإغلاق


def _path() -> str:
    d = os.path.join(os.environ.get("SP_STATE_DIR", "/app/storage"), "saqr")
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, "broker_drill_idx.json")


def load() -> dict:
    from app.core.state_file import load_json
    return {"clean": 0, "rows": [], "day": None, "done": None, "why": None, **load_json(_path())}


def save(d: dict) -> None:
    from app.core.state_file import save_json
    d["rows"] = d["rows"][-60:]
    save_json(_path(), d)


def view() -> dict | None:
    """لشاشة الوسيط: كم عمليةً متتاليةً نظيفة، وآخرُ العقود بثمنها وما دفعت."""
    if not BK.configured() or BK.live():
        return None
    d = load()
    return {"clean": d["clean"], "need": NEED, "done": bool(d["done"]), "why": d["why"],
            "rows": [{"k": r["k"] * 10, "exp": r["exp"], "state": r["state"], "px": r.get("px"), "paid": r.get("paid"), "pl": r.get("pl")} for r in reversed(d["rows"][-4:])]}


def _open(d: dict) -> list[dict]:
    return [r for r in d["rows"] if r["state"] in ("retry", "sent")]


def halted() -> None:
    """أوقف المالكُ الأوامر أو فكّ الربط — فما أُلغي من أوامر الامتحان ليس خطأَ تنفيذ."""
    d = load()
    if rows := _open(d):
        for r in rows:
            r["halted"] = True
        save(d)


def _fault(d: dict, text: str) -> None:
    d.update(clean=0, why=f"{text}، فبدأ العدّ من جديد.")


def _name(r: dict) -> str:
    return f"العقد عند {r['k'] * 10:,.0f} لجلسة {RG.dm(r['exp'])}"


async def tick(now: datetime | None = None) -> None:
    """دقيقةٌ حول الإغلاق: يُتابَع أمرا الليلة، ثمّ يُحسم ما انتهت جلستُه، ثمّ يُشترى للجلسة القادمة في دقائق شراء صقر نفسِها."""
    from app.services import saqr_trader as T
    if not BK.configured() or BK.live():                          # للتجريبيّ وحده
        return
    now = now or T._now()
    d, clock = load(), T.us_clock(now)
    for day in sorted({r["date"] for r in _open(d)}):
        await _night(d, [r for r in _open(d) if r["date"] == day], now)
    await _settle(d, now)
    await _quotes(d, now)
    if clock and not d["done"] and d["day"] != RG._today(now) and RG._time(now, clock):
        await _buy(d, now, clock)


async def _send(d: dict, r: dict) -> None:
    res, err = await BK.place(RG.order(r, r))                     # بعلامته نفسِها في كلّ إعادة — فلا أمرَ ثانياً إن وصل الأوّلُ وضاع ردُّه
    r.update({"state": "sent", "err": None} if res is not None else {"state": "retry", "err": err or "بلا سبب"})
    save(d)


async def _night(d: dict, rows: list[dict], now: datetime) -> None:
    """أوامرُ الليلة حتى تُنفَّذ أو يُغلق السوق — ثمّ يُلغى ما بقي ويُسجَّل ما نُفّذ وحده."""
    q, today = rows[0], RG._today(now) == rows[0]["date"]
    late = (now - datetime.fromisoformat(q["close"])).total_seconds()
    if late < RG.TO_M * 60:
        for r in rows:
            if r["state"] == "retry" and not r.get("halted"):
                await _send(d, r)
    over = now >= datetime.fromisoformat(q["end"])                # انتهى العقدُ والبوّابةُ منقطعة — فلا مركزَ يدلّ على ما نُفّذ
    snap, _ = await BK.snapshot()
    if snap is None and not over:
        return
    got = {} if snap is None else RG.filled(snap, {"exp": q["exp"], "legs": rows}, today)
    for r in rows:
        if (x := got.get(r["id"])) and (x[2] or not today or late >= FEE_S):
            r.update(state="held", px=x[1], fee=x[2] or (RG.FEE if today else 0.0))
    left = [r for r in rows if r["id"] not in got]
    if left and late >= RG.CUT_S:
        if today and not q.get("cut"):
            for r in rows:
                r["cut"] = True
            save(d)
            await BK.cancel(q["ref"].rsplit("-", 1)[0])           # ويُقرأ ما نُفّذ قبل الإلغاء في الدقيقة التالية
            return
        for r in left:
            sent = r["state"] == "sent"
            r["state"] = "missed"
            if r.get("halted"):
                continue
            if not sent:
                _fault(d, f"{_name(r)} لم يصل أمره إلى الوسيط ({r.get('err')})")
            elif snap is None:
                _fault(d, f"{_name(r)} انقطع الاتصال حتى انتهى، ولا يُعرف ما نُفّذ منه")
            else:
                d["why"] = f"{_name(r)} لم يُشترَ: طلب السوق فوق حدّ السعر."
    save(d)


async def _settle(d: dict, now: datetime) -> None:
    """يُحسم العقدُ بإغلاق جلسته الرسميّ كما يُحسم في محفظة صقر — وقربَ الحدّ يُنتظر الرقمُ النهائيّ."""
    px: dict = {}
    for r in [x for x in d["rows"] if x["state"] == "held"]:
        end = datetime.fromisoformat(r["end"])
        if now < end + timedelta(minutes=RG.SETTLE_M):
            continue
        if r["exp"] not in px:
            px[r["exp"]] = await RG.close_of(r["exp"], end, now)
        x = px[r["exp"]]
        if x is None or (RG._today(now) == r["exp"] and now < end + timedelta(minutes=RG.NEAR_M) and abs(x - r["k"] * 10) < 1):
            continue
        paid = 100 * RG.paid([r], x)
        r.update(state="done", official=round(x, 2), paid=paid, pl=round(paid - 100 * r["px"] - r["fee"], 2))
        d["clean"] = min(NEED, d["clean"] + 1)
        if d["clean"] >= NEED and not d["done"]:
            d.update(done=now.isoformat(), why=None)
        save(d)


async def _quotes(d: dict, now: datetime) -> None:
    """عرضُ العقود وطلبُها كما كانت في دقائق الشراء (يصلان متأخّرين ربعَ ساعة): بهما يُعرف كم يوفّر أمرٌ أصبر. وتعذّرُهما لا يغيّر شيئاً."""
    rows = [r for r in d["rows"] if r["date"] == RG._today(now) and r["state"] in ("held", "missed") and "ask" not in r]
    if not rows or not RG.QUOTE_M[0] <= (now - datetime.fromisoformat(rows[0]["close"])).total_seconds() / 60 < RG.QUOTE_M[1]:
        return
    got, _ = await BK.quotes([{"sym": RG.SYM, "expiry": r["exp"].replace("-", ""), "strike": float(r["k"]), "right": r["right"]} for r in rows])
    for r, x in zip(rows, got or []):
        if a := RG.ask_of(x):
            r.update(ask=a, bid=x.get("bid"))
    if got:
        save(d)


async def _buy(d: dict, now: datetime, clock: tuple[datetime, datetime]) -> None:
    from app.services import saqr_trader as T
    from app.services.saqr_rebound import _next_day
    today, st = RG._today(now), T.load()
    if BM.channel(st, "SELL", {"bk": True}) != "broker":          # أوقف المالكُ الأوامر أو فكّ الربط، أو المربوطُ ليس حسابَ هذا الدفتر
        return
    m = st.get("rng_meta") or {}
    if RG.on(st) and not (m.get("date") == today and m.get("done")):   # قرارُ صقر أوّلاً — فلا يلتقي الأمران على درجةٍ واحدة
        return

    def wait(text: str) -> None:
        d["why"] = text
        save(d)
    snap, err = await BK.snapshot()
    if snap is None:
        return wait(f"ينتظر الاتصال بالوسيط ({err}).")
    if snap.get("paper") is not True or not str(snap.get("account") or "").startswith("DU"):
        return
    gone = [r for r in d["rows"] if r["state"] == "held" and r["exp"] >= today and not RG._have(snap, r["exp"], r)]
    if gone and now < clock[1] + timedelta(minutes=RG.TO_M - 1):  # قد لا تكون المراكزُ حُمّلت بعد إعادة الاتّصال — نظرةٌ أخرى
        return
    x, err = await RG.read(now, clock[1])
    if x is None or x["px"] is None or x["vol"] is None:
        return wait(err or ("لم يصل سعر S&P 500 الآن." if x["px"] is None else "لم تصل قراءة VIX1D بعد."))
    d["why"] = None
    for r in gone:
        r["state"] = "lost"
        _fault(d, f"{_name(r)} نُفّذ وليس في الحساب")
    for r in [y for y in d["rows"] if y["state"] == "done" and y["exp"] < today and "out" not in y]:
        r["out"] = not RG._have(snap, r["exp"], r)
        if not r["out"]:
            _fault(d, f"{_name(r)} باقٍ في الحساب بعد انتهائه")
    nxt = _next_day(datetime.fromisoformat(today).date(), 1)
    base = {"date": today, "close": clock[1].isoformat(), "exp": nxt.isoformat(), "end": T.us_clock(datetime.combine(nxt, datetime.min.time(), clock[1].tzinfo) + timedelta(hours=12))[1].isoformat(),
            "spx": round(x["px"], 2), "vol": round(x["vol"], 2), "right": "C", "qty": 1, "state": "retry"}
    taken = {g["k"] for g in (st.get("rng_q") or {}).get("legs") or [] if g["right"] == "C"} | {s["k"] for p in RG.mine(st) if p["expiry"] == base["exp"] for s in p["sides"] if s["right"] == "C"}
    new = []
    for i, down in WAYS[:max(0, NEED - d["clean"] - sum(1 for r in d["rows"] if r["state"] == "held"))]:   # وما يُتمّ العشرَ لا يُشترى بعده
        o = RG.one(x["px"], x["vol"], down=down)
        while o and o["k"] in taken:
            o = RG.one(x["px"], x["vol"], o["k"], down)
        if o:
            taken.add(o["k"])
            new.append({**base, "id": i, "k": o["k"], "cap": o["cap"], "ref": BM.ref("test", f"idx-{today}-{i}", "in")})
    if not new and RG.one(x["px"], x["vol"]) is None:
        d["why"] = f"قراءة VIX1D ({x['vol']:.2f}) خارج المدى المقيس: لا عقد للجلسة القادمة."
    d["rows"] += new
    d["day"] = today
    save(d)                                                       # في الدفتر أوّلاً ثمّ إلى الوسيط
    for r in new:
        await _send(d, r)

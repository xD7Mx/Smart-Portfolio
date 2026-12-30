"""‏D1130 — امتحانُ ليلة القوّة على الحساب التجريبيّ: كلَّ يوم تداولٍ أوامرُ حقيقيّة على S&P 500 لجلسة الغد، تُرسل قبيل الإغلاق وتُحسم بإغلاق الجلسة التالية.

المالك 2026-12-23: «نعم أقبل، لأنّ الوسيط حتى الآن بمالٍ تجريبيّ، لا تتردّد الآن» — على أن يبدأ الأساسيُّ بعقدٍ واحدٍ بعد عشر عملياتٍ نظيفة.

أقوى مسارات صقر (‏D1105 · ‏D1116 · ‏D1118) يشتري في أيّام القوّة وحدها، نحو 44 يوماً في السنة — فلم يخرج به إلى الوسيط أمرٌ واحدٌ بعد، ولا يُعرف قبل المال الحقيقيّ:
أيُقبل أمرُه ويُنفَّذ بسعره ويُحسم بما حُسب له. فهذا يرسله كلَّ يومٍ بقراءة المسار ودرجته وإغلاقه الرسميّ (‏saqr_range) وبأمره وحسمه (‏saqr_spread) — لا طريقَ ثانياً.

- ‏D1137 (2026-12-23): الأمرُ عقدان عاديّان على XSP معاً (‏saqr_spread) لا العقدُ الثنائيّ — فليس للثنائيّ بائعٌ لجلسة الغد في مساء اليوم، وامتحانُه لا يُنفَّذ منه شيء.
- خمسةُ أوامرَ في الليلة، كلٌّ منها عقدان: عند حدّ أقوى الليالي وحوله درجةً ودرجتين — بعلامة الامتحان فلا تمسّ محفظةَ صقر ولا نتائجَه. ‏D1136 (المالك: «فأنا متأخّرٌ يومين عملٍ عن
  الدخول بمالٍ حقيقيّ»): كانت اثنين ثمّ أربعة، وبالخمسة يكتمل الامتحانُ في ليلتين.
- ‏D1145 (2026-12-23): أوّلُ ليلةٍ نُفّذ فيها أربعةٌ من خمسة، وبخمسةٍ بعدها تنقص العشرُ واحداً فتتأخّر ليلةً كاملة — فما لم يُشترَ يُعوَّض بسادسٍ في الليلة التالية.
- وحدُّ سعر الامتحان (‏LIMIT) أوسعُ من حدّ المسار ليُنفَّذ كلَّ ليلة: الامتحانُ للتنفيذ والحسم لا للربح. وحدُّ المسار نفسُه محفوظٌ مع كلّ أمر (‏rule)، فيُعرف أكان المسارُ يشتري بذاك السعر.
- العمليةُ النظيفة: أمرٌ وصل، ونُفّذ بحدّه فأدنى، ووُجد عقداه في الحساب في يوم حسمه، وحُسم بإغلاق المؤشّر الرسميّ — ربح أم خسر.
- وأمرٌ لم يصل، أو عقدٌ نُفّذ وليس في الحساب، أو بقي فيه بعد انتهائه، خطأٌ يُعيد العدَّ من الصفر. وما طلب السوقُ فيه أكثرَ من الحدّ ليس خطأً ولا عملية.
- ينتظر قرارَ صقر أوّلاً، ويقف بإيقاف المالك الأوامرَ أو فكّه الربط.
- ‏D1158 (المالك 2026-12-24: «اعتمد رفع امتحان التنفيذ من 10 إلى 30 عملية تجريبية مكتملة، موزعة على خمس ليالٍ مختلفة على الأقل»): وينتهي وحده عند الثلاثين في خمس ليالٍ. ويُحفظ لكلّ أمرٍ
  السعرُ المحسوب (‏est) ووقتُ الإرسال (‏sent_at) والعرضُ والطلبُ عنده (‏quote) وحدُّه وثمنُه ووقتُ تنفيذه (‏filled_at) وعمولتُه وتسويتُه ونتيجتُه — وما رُفض (‏log · miss) وما لم يُنفَّذ يبقى في
  الدفتر ويُحسم نظريّاً (‏would) فيدخل التقييم. والكشفُ في ‏broker_exam. ولا يفتح اكتمالُه الحسابَ الأساسيّ: مراجعةٌ مستقلّة ثمّ كلمةُ المالك (‏scripts/ops/ibkr_ready.py).
- ‏D1159 (المالك 2026-12-24: «سجّل Bid وAsk اللحظيين عند إرسال الأمر، وليس بعد 15 دقيقة. إذا كانت البيانات متأخرة، اكتب ذلك بوضوح ولا تعتبرها أسعار لحظة التنفيذ»): ‏quote تُقرأ مع الإرسال
  في الثواني نفسِها ولا تؤخّره (فتأخيرُ الأمر يغيّر ما يُقاس)، ومعها وقتُها وأهي لحظيّةٌ (‏live) أم متأخّرةٌ ربعَ ساعة — والمتأخّرةُ لا تدخل حساباً. و‏after ما قاله البيانُ المتأخّرُ عن تلك الدقيقة حين وصل، للاطّلاع وحده. والعقدان بسعرهما الصافي معاً، وسعرُ كلّ
  عقدٍ محفوظٌ لإثباته (‏legs). و‏events سجلٌّ لا يُقصّ: كلُّ تصفيرٍ للعدّاد بسببه وما بلغه، وكلُّ ليلةٍ مرّت بلا أمرٍ وسببُها.
- ‏D1166 (2026-12-24): العقدُ المشترى في أمرٍ هو المبيعُ في جاره، وIBKR ترفض الأمرين معاً (الرمز 201) فسقطت ثلاثةٌ من ستّة — فتخرج غيرُ المتجاورة أوّلاً، ثمّ ما بينها
  متى نُفّذت (‏saqr_spread.clash)، ولكلّ دفعةٍ قراءتُها عند إرسالها. وما لم يُنفَّذ جارُه حتى الإغلاق لم يُرسل: «لم يُشترَ»، لا خطأ.
- ‏D1213 (2026-12-29): بروفةُ دقائق الإغلاق بالدفاتر كلِّها أظهرت أنّ أمرَ امتحانٍ يطلب السوقُ فيه فوق حدّه يبقى مفتوحاً فيمنع أمرَ خطّةٍ على العقد نفسِه — فما سعرُه
  المحسوبُ قريبٌ من الحدّ (‏last) يخرج آخراً: بعد جاره، وليلةَ الإشارة بعد أوامر الخطط (‏_ahead). العقودُ وعددُها وحدُّها كما هي.
- ‏D1223 (المالك 2026-12-29: «لماذا لا ينتهي الامتحان خلال يوم او يومين»): القاعدةُ نفسُها — ثلاثون في خمس ليالٍ — وعددُ الليلة كان من اختياري فأخّرها إلى يناير:
  تسعةٌ بدل خمسة (الزيادةُ حدودٌ أقربُ إلى السعر وأرخص)، وليلةَ الإتمام أمرٌ واحدٌ فوق الباقي فلا يؤخّرها أمرٌ لم يُشترَ. وحجمُ الأمر والخططُ كما هي.
- ‏D1231 (2026-12-29): أسقط الوسيطُ ثلاثةَ أوامرَ من تسعةٍ وأعاد العدَّ من الصفر، وقال السبب: لا يقبل حدّاً أبعدَ من سعر السوق بنحو 32 سنتاً — وقد خرج بـ0.95
  ما سعرُه 0.56 إلى 0.61. فحدُّ الأمر ‏LIMIT، ولا يعلو ثمنَه المحسوبَ بأكثر من ‏ROOM (وأبعدُ ما نُفّذ فوق المحسوب 9 سنتات). والعقودُ وعددُها كما هي.
"""
from __future__ import annotations

import asyncio
import os
from datetime import datetime, timedelta

from app.core.config import settings
from app.services import broker_exam as EX
from app.services import broker_ibkr as BK
from app.services import broker_mirror as BM
from app.services import saqr_range as RG
from app.services import saqr_spread as SS

NEED, NIGHTS = 30, 5                            # ‏D1158: عملياتٌ متتاليةٌ بلا خطأ تنفيذ، في خمس ليالٍ مختلفةٍ على الأقلّ
WAYS = tuple(zip("abcdefghijk", (0, -1, 1, -2, 2, 3, 4, 5, 6, 7, 8)))    # أوامرُ الليلة: حدُّ أقوى الليالي ثمّ ما حوله بدرجات XSP
NIGHT, SPARE = 9, 1                             # وما زاد على التسعة يعوّض ما لم يُشترَ في الليلة السابقة وحده؛ والاحتياطُ فوق الباقي ليلةَ الإتمام (‏D1223)
LIMIT, ROOM = 0.95, 0.25                        # أعلى كلفةٍ يقبلها أمرُ الامتحان من الدولار الذي يدفعه · وأبعدُ ما يعلو به حدُّه ثمنَه المحسوب (‏D1231)
FEE_S = 180                                     # أقصى انتظارٍ لخبر العمولة بعد الإغلاق
LAG_M, SEE_M = 15, 4                            # البيانُ بلا اشتراكٍ متأخّرٌ ربعَ ساعة — فما قاله عن دقيقة الإرسال يصل بعدها بربع ساعة، وتُعاد قراءتُه أربعَ دقائق
QUOTE_WAIT = 20.0                               # أقصى ما تُنتظر قراءةُ العرض والطلب بعد الإرسال، بالثواني — ثمّ يُقال «غير متوفّر»


def _path() -> str:
    d = os.path.join(os.environ.get("SP_STATE_DIR", "/app/storage"), "saqr")
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, "broker_drill_idx.json")


def load() -> dict:
    from app.core.state_file import load_json
    return {"clean": 0, "nights": [], "rows": [], "events": [], "day": None, "done": None, "why": None, **load_json(_path())}


def save(d: dict) -> None:
    """‏D1159: وما أوقفه المالكُ والامتحانُ في منتصف إرسالٍ أو قراءةٍ لا تمحو علامتَه نسخةٌ أقدم."""
    from app.core.state_file import save_json
    off = {r.get("ref") for r in load()["rows"] if r.get("halted")}
    for r in d["rows"]:
        if r.get("ref") in off:
            r["halted"] = True
    save_json(_path(), d)


def view() -> dict | None:
    """لشاشة الوسيط: كم عمليةً متتاليةً نظيفةً وفي كم ليلة، وآخرُ العقود بثمنها المحسوب والمنفَّذ وما دفعت، والربحُ النظريُّ في مقابل الفعليّ."""
    if not BK.configured() or BK.live():
        return None
    d = load()
    return {"clean": d["clean"], "need": NEED, "nights": len(d["nights"]), "need_nights": NIGHTS, "done": bool(d["done"]), "why": d["why"], "cmp": EX.brief(d["rows"]),
            "rows": [{"k": r["k"] * 10, "date": r["date"], "exp": r["exp"], "state": "refused" if r["state"] == "missed" and r.get("miss") == "refused" else r["state"], "est": EX.est(r), "px": r.get("px"), "paid": r.get("paid"), "pl": r.get("pl")} for r in reversed(d["rows"]) if r["date"] == d["rows"][-1]["date"]]}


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
    _event(d, "reset", text, clean=d["clean"], nights=len(d["nights"]))
    d.update(clean=0, nights=[], why=f"{text}، فبدأ العدّ من جديد.")


def _event(d: dict, kind: str, text: str, **kw) -> None:
    """‏D1159: ما جرى خارج صفوف الأوامر يبقى كلُّه — والسببُ نفسُه في الليلة نفسِها مرّةً واحدة."""
    from app.services import saqr_trader as T
    now = T._now()
    e = {"date": RG._today(now), "kind": kind, "text": text}
    if not any({k: x.get(k) for k in e} == e for x in d["events"]):
        d["events"].append({**e, "at": now.isoformat(timespec="seconds"), **kw})


def _name(r: dict) -> str:
    return f"أمر {r['k'] * 10:,.0f} لجلسة {RG.dm(r['exp'])}"


async def tick(now: datetime | None = None) -> None:
    """دقيقةٌ حول الإغلاق: تُتابَع أوامرُ الليلة، ثمّ يُحسم ما انتهت جلستُه، ثمّ يُشترى للجلسة القادمة في دقائق شراء صقر نفسِها."""
    from app.services import saqr_trader as T
    if not BK.configured() or BK.live():                          # للتجريبيّ وحده
        return
    now = now or T._now()
    d, clock = load(), T.us_clock(now)
    for day in sorted({r["date"] for r in _open(d)}):
        await _night(d, [r for r in _open(d) if r["date"] == day], now)
    await _settle(d, now)
    await _fees(d, now)
    await _after(d, now)
    if clock and not d["done"] and d["day"] != RG._today(now) and RG._time(now, clock):
        await _buy(d, now, clock)
    if clock and not d["done"] and d["day"] != (day := RG._today(now)) and clock[1] <= now < clock[1] + timedelta(hours=1) and not any(e["date"] == day and e["kind"] == "none" for e in d["events"]):
        _event(d, "none", "مرّت دقائقُ الشراء بلا أمر")            # أوقف المالكُ الأوامر، أو لم يقرّر صقر، أو لم تصل قراءة — وسببُ الانتظار قبله في السجلّ نفسِه
        save(d)


async def _send(d: dict, r: dict) -> None:
    from app.services import saqr_trader as T
    r.pop("wait", None)
    r["sent_at"] = T._now().isoformat(timespec="seconds")
    res, err = await BK.place(SS.order(r, r))                     # بعلامته نفسِها في كلّ إعادة — فلا أمرَ ثانياً إن وصل الأوّلُ وضاع ردُّه
    if res is None:                                               # ‏D1158: وكلُّ رفضٍ بوقته وسببه يبقى، ولو قُبل الأمرُ بعده
        r["log"] = [*(r.get("log") or []), {"at": r["sent_at"], "err": err or "بلا سبب"}]
    elif res.get("again") and r.get("log"):                       # كان قد وصل وضاع ردُّه — فوقتُه وقتُ محاولته تلك
        r["sent_at"] = r["log"][-1]["at"]
    r.update({"state": "sent", "err": None} if res is not None else {"state": "retry", "err": err or "بلا سبب"})
    save(d)


async def _night(d: dict, rows: list[dict], now: datetime) -> None:
    """أوامرُ الليلة حتى تُنفَّذ أو يُغلق السوق — ثمّ يُلغى ما بقي ويُسجَّل ما نُفّذ وحده."""
    q, today = rows[0], RG._today(now) == rows[0]["date"]
    late = (now - datetime.fromisoformat(q["close"])).total_seconds()
    if late < RG.TO_M * 60 and (again := [r for r in rows if r["state"] == "retry" and not r.get("halted")]):
        await _go(d, again)
    over = now >= datetime.fromisoformat(q["end"])                # انتهى العقدُ والبوّابةُ منقطعة — فلا مركزَ يدلّ على ما نُفّذ
    snap, _ = await BK.snapshot()
    if not today and BK.partial(snap):                            # ‏D1181: تُنتظر القائمةُ حتى تكتمل
        snap = None
    if snap is None and not over:
        return
    if snap is None:
        got = {}
    elif today:
        got = {r["id"]: x for r in rows if (x := SS.filled(snap, r["ref"], r["k"]))}
    else:                                                         # انقطعت البوّابةُ ليلتَها فلا تنفيذاتِ تُقرأ — والعقودُ في الحساب، ولا يُعرف سعرُها
        there = SS.inside(SS.without(snap, q["exp"], SS.others("test", q["exp"])), q["exp"], [r["k"] for r in rows])
        got = {r["id"]: (1, None, None) for r in rows if r["k"] in there}
    for r in rows:
        if (x := got.get(r["id"])) and (x[2] or not today or late >= FEE_S):
            r.update(state="held", px=x[1], fee=x[2] or (SS.FEE if today else None), filled_at=_when(snap, r["ref"]) if today else None, legs=_legs(snap, r) if today else None)
            if today and not x[2]:                                # لم يصل خبرُ العمولة — فهي المفروضةُ لا المقروءة، ويُقال ذلك
                r["fee_est"] = True
    left = [r for r in rows if r["id"] not in got]
    if today and not q.get("cut"):                                # ‏D1158: قُبل ثمّ أسقطه الوسيطُ قبل أن نلغيه — رفضٌ لا «السوقُ أغلى»
        off = {h.get("ref"): h.get("status") for h in (snap or {}).get("history") or [] if h.get("status") in ("Cancelled", "ApiCancelled", "Inactive") and not h.get("filled")}
        for r in left:
            if r["state"] == "sent" and r["ref"] in off and not r.get("halted"):
                r.update(miss="refused", err=f"أسقطه الوسيط: {off[r['ref']]}")
    if left and late >= RG.CUT_S:
        if today and not q.get("cut"):
            for r in rows:
                r["cut"] = True
            save(d)
            await BK.cancel(q["ref"].rsplit("-", 1)[0])           # ويُقرأ ما نُفّذ قبل الإلغاء في الدقيقة التالية
            return
        for r in left:
            sent, wait = r["state"] == "sent", r.pop("wait", None)
            r["state"] = "missed"
            if r.get("halted"):
                continue
            r["miss"] = "refused" if not sent else "unknown" if snap is None else r.get("miss") or "price"
            if wait and not r.get("log"):                               # لم يُرسل: جارُه في السوق لم يُنفَّذ حتى الإغلاق — فاته السعرُ كجاره، وليس خطأَ إرسال
                r.update(miss="price", err=SS.BUSY)
                d["why"] = f"{_name(r)} لم يُرسل: {SS.BUSY}."
            elif not sent:
                _fault(d, f"{_name(r)} لم يصل أمره إلى الوسيط ({r.get('err')})")
            elif snap is None:
                _fault(d, f"{_name(r)} انقطع الاتصال حتى انتهى، ولا يُعرف ما نُفّذ منه")
            elif r["miss"] == "refused":
                _fault(d, f"{_name(r)} لم يقبله الوسيط ({r['err']})")
            else:
                d["why"] = f"{_name(r)} لم يُشترَ: طلب السوق فوق حدّ السعر."
    save(d)


def _when(snap: dict, ref: str) -> str | None:
    """وقتُ آخر تنفيذٍ من الأمر كما تقوله IBKR."""
    ts = [str(f["t"]) for f in snap.get("fills") or [] if f.get("ref") == ref and f.get("t")]
    return max(ts, key=lambda t: datetime.fromisoformat(t)) if ts else None


def _legs(snap: dict, r: dict) -> list | None:
    """ثمنا العقدين كما نُفّذا: [المبيع، المشترى] — إثباتٌ للسعر الصافي لا سعرٌ يُحكم به."""
    px = {f.get("strike"): f.get("px") for f in snap.get("fills") or [] if f.get("ref") == r["ref"] and f.get("sec") == "OPT"}
    two = [px.get(float(r["k"])), px.get(float(r["k"] - SS.WIDE))]
    return two if all(x is not None for x in two) else None


async def _fees(d: dict, now: datetime) -> None:
    """‏D1159: عمولةٌ لم يصل خبرُها في دقائق الإغلاق فسُجّلت المفروضةُ مكانها — تُقرأ متى وصلت."""
    rows = [r for r in d["rows"] if r.get("fee_est") and r["state"] == "held" and r["date"] == RG._today(now)]
    if not rows or (snap := (await BK.snapshot())[0]) is None:
        return
    for r in rows:
        if (x := SS.filled(snap, r["ref"], r["k"])) and x[2]:
            r["fee"] = x[2]
            r.pop("fee_est")
            save(d)


async def _settle(d: dict, now: datetime) -> None:
    """يُحسم الأمرُ بعقديه بإغلاق جلسته الرسميّ — وبين الحدّين أو قربَهما يُنتظر الرقمُ النهائيّ. ‏D1158: وما لم يُنفَّذ يُحفظ له ما كان سيدفعه (‏would) بلا أن يُعدّ عملية."""
    px: dict = {}
    for r in [x for x in d["rows"] if x["state"] == "held" or x["state"] in ("missed", "lost") and "would" not in x and not x.get("halted")]:
        end = datetime.fromisoformat(r["end"])
        if now < end + timedelta(minutes=RG.SETTLE_M):
            continue
        if r["exp"] not in px:
            px[r["exp"]] = await RG.close_of(r["exp"], end, now)
        x = px[r["exp"]]
        if x is None or (RG._today(now) == r["exp"] and now < end + timedelta(minutes=RG.NEAR_M) and (r["k"] - SS.WIDE) * 10 - 1 < x < r["k"] * 10 + 1):
            continue
        paid = round(100 * SS.paid(r["k"], x), 2)
        if r["state"] != "held":
            r.update(official=round(x, 2), would=paid)
            save(d)
            continue
        r.update(state="done", official=round(x, 2), paid=paid, pl=None if r["px"] is None else round(paid - 100 * r["px"] - r["fee"], 2))
        d["clean"], d["nights"] = min(NEED, d["clean"] + 1), sorted({*d["nights"], r["date"]})
        if d["clean"] >= NEED and len(d["nights"]) >= NIGHTS and not d["done"]:
            d.update(done=now.isoformat(), why=None)
        save(d)


async def _net(rows: list[dict]) -> dict:
    """العرضُ والطلبُ الصافيان لعقدَي كلّ أمرٍ معاً (علامتُه ⇐ قراءتُه): ‏ask كلفةُ الشراء فوراً — يُباع الأعلى بطلبه ويُشترى الأدنى بعرضه — و‏bid عكسُها. و‏live: ألحظيّان هما؟"""
    from app.services import saqr_trader as T
    ks, q = sorted({float(k) for r in rows for k in (r["k"], r["k"] - SS.WIDE)}), {}
    for i in range(0, len(ks), 6):                                # والوسيطُ يقرأ ستّةَ عقودٍ في المرّة
        part = ks[i:i + 6]
        got, _ = await BK.quotes([{"sym": SS.SYM, "expiry": rows[0]["exp"].replace("-", ""), "strike": k, "right": "P"} for k in part])
        at = T._now().isoformat(timespec="seconds")
        q |= {k: {**x, "at": at} for k, x in zip(part, got or []) if x.get("type") in (1, 3, 4) and x.get("bid") and x.get("ask")}
    out = {}
    for r in rows:
        if (hi := q.get(float(r["k"]))) and (lo := q.get(float(r["k"] - SS.WIDE))):
            out[r["ref"]] = {"live": settings.IBKR_LIVE_QUOTES == "yes" and hi["type"] == lo["type"] == 1, "type": [hi["type"], lo["type"]], "bid": round(SS.WIDE - hi["ask"] + lo["bid"], 2), "ask": round(SS.WIDE - hi["bid"] + lo["ask"], 2),
                             "at": min(hi["at"], lo["at"]), "legs": [[hi["bid"], hi["ask"]], [lo["bid"], lo["ask"]]]}
    return out


def _ahead(due: list[dict]) -> bool:
    """‏D1213: ما قد لا يُنفَّذ من أوامر الامتحان (‏last) يخرج بعد غيره: بعد جاره، وليلةَ الإشارة بعد أوامر الخطط — فأمرٌ واقفٌ في السوق يمنع كلَّ أمرٍ يقابله على عقده
    حتى الإغلاق (قِيس في بروفةٍ على 216 ليلة: فاتت المعتمدةَ 60 منها). ولا يُنتظر شيءٌ متى بقي على الإغلاق دقيقتان."""
    from app.services import broker_big as BG
    from app.services import broker_fast as FA
    from app.services import broker_goal as GO
    from app.services import saqr_trader as T
    if not due or (datetime.fromisoformat(due[0]["close"]) - T._now()).total_seconds() <= 60 * FA.WAIT_M:
        return False
    return any(not r.get("last") for r in due) or bool(due[0].get("strong")) and any(
        b["day"] != due[0]["date"] or any(x["state"] == "retry" for x in b["rows"]) for b in (m.load() for m in (FA, GO, BG)))


async def _go(d: dict, rows: list[dict], snap: dict | None = None) -> None:
    """‏D1166: ما اشترك مع أمرٍ لم يُنفَّذ في عقدٍ واحدٍ ينتظره — فالمشترى في أمرٍ هو المبيعُ في جاره، وIBKR ترفض الجهتين معاً. فتخرج الأوامرُ دفعتين: غيرُ المتجاورة
    فوراً، ثمّ ما بينها متى نُفّذت؛ وما طال انتظارُه يُعاد في الدقيقة التالية."""
    due = list(rows)
    for r in due:
        r["wait"] = True
    for i in range(SS.LOOKS):
        if snap is None or i:
            snap = (await BK.snapshot())[0]
            save(d)                                               # أوقفها المالكُ وهي تنتظر — فالحفظُ يعيد علامتَه
            due = [r for r in due if not r.get("halted")]
        turn = [r for r in due if not r.get("last")] if _ahead(due) else due
        if not turn:
            break
        part, near = [], [x for x in rows if x["state"] == "sent"] if snap is None else []      # ولا خبرَ من البوّابة ⇐ ما أُرسل ما زال في السوق
        for r in turn:
            if not SS.clash(snap, r["exp"], r["k"], me=r["ref"]) and all(abs(r["k"] - x["k"]) != SS.WIDE for x in part + near):
                part.append(r)
        if part:
            await _batch(d, part)
        due = [r for r in due if r not in part and not r.get("halted")]
        if not due:
            return
        await asyncio.sleep(SS.LOOK_S)
    save(d)


async def _batch(d: dict, rows: list[dict]) -> None:
    """‏D1159: تُطلب قراءةُ العرض والطلب ثمّ تُرسل الأوامرُ معها بلا انتظارها — فالأمرُ يخرج لحظةَ قراره كما يخرج أمرُ صقر. وما تعذّر يبقى غيرَ متوفّر."""
    read = asyncio.create_task(_net(rows))
    await asyncio.sleep(0)                                        # فتسبق القراءةُ أوّلَ أمر
    for r in rows:
        if not r.get("halted"):                                   # أوقفها المالكُ وهي تُرسل — فلا يخرج ما بعدها
            await _send(d, r)
    try:
        got = await asyncio.wait_for(read, QUOTE_WAIT)
    except Exception:                                             # noqa: BLE001 — قياسٌ لا يُسقط أمراً
        got = {}
    for r in rows:
        r["quote"] = got.get(r["ref"])
        if r["state"] == "retry" and r.get("log"):                # ومحاولتُه المرفوضةُ تحفظ قراءتَها، فما بعدها غيرُها
            r["log"][-1]["quote"] = r["quote"]
    save(d)


async def _after(d: dict, now: datetime) -> None:
    """ما قاله البيانُ المتأخّرُ عن دقيقة الإرسال حين وصل بعدها بربع ساعة — للاطّلاع وحده: متأخّرٌ باسمه، ولا يدخل حساباً، ولا يُقرأ متى كانت القراءةُ عند الإرسال لحظيّة."""
    age = lambda r: (now - datetime.fromisoformat(r["sent_at"])).total_seconds() / 60 if r.get("sent_at") else -1      # noqa: E731
    rows = [r for r in d["rows"] if r["date"] == RG._today(now) and "after" not in r and not (r.get("quote") or {}).get("live") and LAG_M - .5 <= age(r) < LAG_M + SEE_M]
    if not rows:
        return
    got = await _net(rows)
    for r in rows:
        if x := got.get(r["ref"]):
            r["after"] = {**x, "live": False}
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
        _event(d, "wait", text)
        save(d)
    snap, err = await BK.snapshot()
    if snap is None:
        return wait(f"ينتظر الاتصال بالوسيط ({err}).")
    if snap.get("paper") is not True or not str(snap.get("account") or "").startswith("DU"):
        return
    due: dict = {}
    for r in d["rows"]:
        if r["state"] == "held" and r["exp"] >= today:
            due.setdefault(r["exp"], []).append(r)
    gone = [r for exp, rs in due.items() for there in [SS.inside(SS.without(snap, exp, SS.others("test", exp)), exp, [r["k"] for r in rs])] for r in rs if r["k"] not in there]
    if gone and now < clock[1] + timedelta(minutes=RG.TO_M - 1):  # قد لا تكون المراكزُ حُمّلت بعد إعادة الاتّصال — نظرةٌ أخرى
        return
    known = not BK.partial(snap)                                  # ‏D1181: قائمةٌ ناقصةٌ لا يُحكم بها على عقدٍ أنّه غاب ولا أنّه خرج — ويُحسم بالإغلاق الرسميّ
    x, err = await RG.read(now, clock[1])
    if x is None or x["px"] is None or x["vol"] is None:
        return wait(err or ("لم يصل سعر S&P 500 الآن." if x["px"] is None else "لم تصل قراءة VIX1D بعد."))
    d["why"] = None
    for r in gone if known else ():
        r["state"] = "lost"
        _fault(d, f"{_name(r)} نُفّذ وليس في الحساب")
    for r in [y for y in d["rows"] if known and y["state"] == "done" and y["exp"] < today and "out" not in y]:
        r["out"] = not SS.held(snap, r["exp"])
        if not r["out"]:
            _fault(d, f"{_name(r)} باقٍ في الحساب بعد انتهائه")
    nxt = _next_day(datetime.fromisoformat(today).date(), 1)
    base = {"date": today, "close": clock[1].isoformat(), "exp": nxt.isoformat(), "end": T.us_clock(datetime.combine(nxt, datetime.min.time(), clock[1].tzinfo) + timedelta(hours=12))[1].isoformat(),
            "spx": round(x["px"], 2), "vol": round(x["vol"], 2), "right": "P", "qty": 1, "state": "retry", "strong": RG.strong(x["closes"], x["px"])}      # وليلةُ القوّة نفسُها تُعرف من غيرها
    o, new = RG.one(x["px"], x["vol"], down=RG.HOT_DOWN), []
    own = [r for r in d["rows"] if r["state"] == "held"]
    left = NEED - d["clean"] - len(own)                           # وما يُتمّ العددَ لا يُشترى بعده إلا احتياطُه — أو أن تنقص الليالي
    if left > 0:
        left += SPARE
    elif len({*d["nights"], *(r["date"] for r in own)}) < NIGHTS:
        left = 1
    short = sum(1 for r in d["rows"] if r["state"] == "missed" and r["date"] == d["rows"][-1]["date"])
    for i, far in WAYS[:max(0, min(left, NIGHT + short))] if o else ():
        k = o["k"] + far
        new.append({**base, "id": i, "k": k, "cap": LIMIT, "rule": SS.limit(x["px"], x["vol"], k), "ref": BM.ref("test", f"idx-{today}-{i}", "in")})
        new[-1]["est"] = EX.est(new[-1])
        new[-1]["cap"] = LIMIT if new[-1]["est"] is None else min(LIMIT, round(new[-1]["est"] + ROOM, 2))
        if round((new[-1]["est"] or 1) + SS.REACH, 2) > LIMIT:    # ‏D1213: قد يطلب السوقُ فيه فوق الحدّ فيقف حتى الإغلاق — فيخرج بعد غيره
            new[-1]["last"] = True
    if o is None:
        d["why"] = f"قراءة VIX1D ({x['vol']:.2f}) خارج المدى المقيس: لا عقد للجلسة القادمة."
        _event(d, "none", d["why"])
    d["rows"] += new
    d["day"] = today
    save(d)                                                       # في الدفتر أوّلاً ثمّ إلى الوسيط
    if new:
        await _go(d, new, snap)

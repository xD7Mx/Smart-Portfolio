"""‏D1131 · ‏D1164 · ‏D1165 — صيدُ العقود الرخيصة على الحساب التجريبيّ: ما يكشفه رادارُنا من شراءٍ كبيرٍ على عقود الشركات.

المالك 2026-12-23: «المنافس أعطانا عقوداً حقيقيّة… النتيجةُ النهائية أنّه يقتنص عقوداً وتنجح بكلّ ثقة». وبدأ بعقدٍ واحدٍ في اليوم بهدف ‎+50٪ ووقف النصف (‏H120).
وقال 2026-12-24 عن COIN 100 الذي التقطه الرادارُ ولم يُشترَ: «المشكلة في الشروط لا تقيد الرادار حتى نبدا نربح». فقيس كلُّ شرطٍ وحدَه على 5,773 تنبيهاً في
تسعة أيّام (‏radar_open_probe): فتحُها كلِّها يخسر 20٪ من كلّ عقد، والذي كان يخنقه وقفُ النصف — أكثرُ ما تضاعف هبط قبلها إلى نصفه — ثمّ سقفُ السعر والعقدُ
الواحد. والذي يختار هو حركةُ السهم والمال (‏H187).

- أوّلُ ثلاث شركاتٍ في اليوم، بمليون دولارٍ فأكثر، والسهمُ في جهة العقد باثنين بالمئة فأكثر، لأسبوعين فأقلّ وعقدٍ بـ3.5$ فأقلّ، بين 10:15 و15:00.
- عقدٌ واحدٌ من كلٍّ بسعرٍ محدَّدٍ فوق عرض التنبيه بـ3٪، يُلغى إن لم يُنفَّذ في عشر دقائق. بلا وقف، ولا يبقى العقدُ بعد يوم انتهائه. وما اشتُري بالقاعدة السابقة
  يخرج بها.
- والرابحُ يُترك (‏D1165 — من صور المالك 2026-12-24: باع المنافسُ COIN بـ‎+111٪ وMSTR بـ‎+126٪، «مؤشّراته عكست»): متى ربح العقدُ نصفَ ثمنه بِيع عند أوّل نصف ساعةٍ
  تُغلق فيها شمعةُ هايكن آشي على سهمه ضدَّه. قِيس على عقود القاعدة نفسِها فرفع متوسّطَها من ‎+36 إلى ‎+70٪ (‏radar_exit_probe)، وقطعُ الخاسر بالانعكاس أضرّها فلا يُعمل به (‏H188).
- ‏D1175: وأُوقف الشراءُ به في 2026-12-25 بإذن المالك (‏OFF) — امتُحنت القاعدةُ على 33 يوماً لم تُختَر عليها فخسرت 35٪ من ثمن العقد (‏H205). والرصدُ يبقى، وما اشتُري يُتابَع حتى بيعه.
- الطريقُ طريقُ حصص المختبر (‏broker_mirror._step) — وسجلُّه وحدَه: لا يدخل محفظةَ صقر ولا نتائجَه، وخطؤه لا يوقف أوامرَ صقر.
- للتجريبيّ وحدَه، ويقف بإيقاف المالك الأوامرَ أو فكّه الربط.
"""
from __future__ import annotations

import asyncio
import os
from datetime import datetime, timedelta

from app.services import broker_ibkr as BK
from app.services import broker_mirror as BM
from app.services import plan_gate as PG

PREM, MOVE, DTE, ASK, FROM, TO, DAY = 1_000_000, 2.0, 14, 3.5, 615, 900, 3      # المالُ · حركةُ السهم ٪ · الأجل · عرضُ العقد · دقائقُ اليوم في نيويورك · عقودُ اليوم
OVER, RUN, STOP = 0.03, 1.5, 0.5                                       # فوق العرض · ما يبلغه العقدُ من ثمنه فيُلاحَق ربحُه · وقفُ ما اشتُري قبل ‏D1164 (صفٌّ بلا stop_x)
FRAME = 30                                                             # دقائقُ شمعة هايكن آشي التي يُباع الرابحُ بانعكاسها
FRESH_S = 10 * 60                                                      # تنبيهٌ أقدمُ من هذا فات سعرُه
SOON = 5                                                               # ثوانٍ يُؤجَّل بها بيعُ السوق (‏D1242): البوّابةُ لا تقبله إلا بموعد
LAST_MIN = 15                                                          # ومن يوم الانتهاء: يخرج قبل الإغلاق بهذا — والجلسةُ قد تكون نصفَ يوم
OFF: str | None = "2026-12-25"                                         # ‏D1175: يومَ أُوقف الشراء — وNone يعمل
_BUSY = asyncio.Lock()                                                 # مسحُ الرادار ودورةُ صقر عملان مستقلّان — فلا يكتب أحدُهما فوق صفٍّ أضافه الآخر


def _path() -> str:
    d = os.path.join(os.environ.get("SP_STATE_DIR", "/app/storage"), "saqr")
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, "broker_hunt.json")


def load(path: str | None = None) -> dict:
    from app.core.state_file import load_json
    return {"rows": [], **load_json(path or _path())}


def save(d: dict, path: str | None = None) -> None:
    from app.core.state_file import save_json
    d["rows"] = d["rows"][-1000:]
    save_json(path or _path(), d)


def _live_rows(d: dict) -> list[dict]:
    return [r for r in d["rows"] if r["bk"]["state"] not in BM.TERMINAL]


def view(load=load) -> dict | None:
    """لشاشة الوسيط: كم صفقةً أُغلقت وربحت وبكم، وآخرُ العقود — ومعها كلُّ ما لم يُغلق."""
    return board(load()) if BK.configured() and not BK.live() else None


def board(d: dict) -> dict:
    done = [r["bk"] for r in d["rows"] if r["bk"]["state"] == "closed"]
    return {"n": len(done), "wins": sum(b["pl"] > 0 for b in done), "pl": round(sum(b["pl"] for b in done), 2),
            "rows": [{"date": r["date"], "sym": r["symbol"], "type": r["type"], "strike": r["strike"], "expiry": r["expiry"], "state": r["bk"]["state"],
                      "px": r["bk"].get("fill_px"), "out": r["bk"].get("exit_px"), "end": bool(r["bk"].get("ended")), "pl": r["bk"].get("pl")} for i, r in reversed(list(enumerate(d["rows"]))) if i >= len(d["rows"]) - 5 or r["bk"]["state"] not in BM.TERMINAL]}


def told(v: dict | None) -> dict | None:
    """‏D1175: لوحةُ الصيد ومعها يومُ إيقافه — و‏board تشاركه فيه لوحاتٌ أخرى تعمل."""
    return v and {**v, "off": OFF}


def _own() -> dict:
    """ما تحتاجه خطواتُ الوسيط من الدفتر: مفتاحا المالك وحدهما — فلا مركزَ من محفظة صقر ولا عدّادَ أخطائها."""
    from app.services import saqr_trader as T
    st = T.load()
    return {"market": "us", "acct": st.get("acct"), "settings": st.get("settings") or {}, "bk_meta": {"held": BM.meta(st).get("held")}, "positions": [], "log": []}


def free(sym: str, day: str, K: float, step: int = -1) -> float:
    """‏D1167: مسارا البوت على SPY قد يختاران العقدَ نفسَه، وبيعُ الأوّل مودَعٌ عند IBKR إلى 15:55 — فترفض شراءَ الثاني (الرمز 201: لا أمران على جهتي عقدٍ واحد). فيأخذ الثاني
    الدرجةَ التي تليه."""
    from app.services import broker_cvd as CV
    from app.services import broker_flow as FL
    held = {r["strike"] for d in (CV.load(), FL.load()) for r in d["rows"] if r["symbol"] == sym and r["expiry"] == day and r["bk"]["state"] not in BM.TERMINAL}
    while K in held:
        K += step
    return K


def halted(load=load) -> list[str]:
    """أوقف المالكُ الأوامر أو فكّ الربط ⇐ علاماتُ المشتريات المعلّقة لتُلغى معه."""
    return [r["bk"]["ref"] for r in _live_rows(load()) if r["bk"]["state"] == "sent"]


def _at(a: dict) -> datetime:
    return datetime.fromisoformat(str(a["at"]).replace("Z", "+00:00"))


def fits(a: dict, day: str) -> bool:
    """الصيغةُ كلُّها إلا حركةَ السهم — فتلك تحتاج إغلاقَ أمس."""
    from app.services import uoa as U
    from app.services.market_session import NY
    if a.get("date") != day or a.get("src", "live") != "live" or a["symbol"] in U.ETFS or a["symbol"].startswith("^") or not a.get("S"):
        return False
    t = _at(a).astimezone(NY)
    return (0 < (a.get("entry") or 0) <= ASK and (a.get("prem") or 0) >= PREM and (a["dte"] if a.get("dte") is not None else 99) <= DTE
            and FROM <= t.hour * 60 + t.minute <= TO)


def picks(alerts: list[dict], prev: dict, day: str) -> list[dict]:
    """ما يستوفي الصيغةَ بترتيب وصوله، والأكبرُ مالاً إن اجتمعا في لحظة — والسهمُ مرّةً واحدة."""
    ok = [a for a in alerts if fits(a, day) and prev.get(a["symbol"])
          and (a["S"] / prev[a["symbol"]] - 1) * 100 * (1 if a["type"] == "call" else -1) >= MOVE]
    out: dict = {}
    for a in sorted(ok, key=lambda a: (_at(a), -a["prem"])):
        out.setdefault(a["symbol"], a)
    return list(out.values())


def _today_rows(d: dict, day: str) -> tuple[set, int]:
    """(أسهمُ اليوم، ما بقي من عقوده) — وما فات سعرُه لا يأخذ مكاناً."""
    mine = [r for r in d["rows"] if r["date"] == day]
    return {r["symbol"] for r in mine}, DAY - sum(r["bk"]["state"] != "skipped" for r in mine)


async def _prev(syms: list[str], day: str) -> dict:
    """إغلاقُ الجلسة السابقة لكلّ سهم — وما لم يصل لا يُشترى به."""
    from app.services import uoa as U
    from app.services.market_data import market_service as M
    out = {}
    for s in syms:
        try:
            v = sorted((U._bdate(b), b["close"]) for b in await asyncio.wait_for(M.get_bars(s, "1d"), 25) or [] if b.get("close"))
            out[s] = next((c for d, c in reversed(v) if d < day), None)
        except Exception:                                         # noqa: BLE001
            out[s] = None
    return out


async def wanted(d: dict, day: str) -> list[dict]:
    """تنبيهاتُ اليوم التي تستوفي الصيغةَ ولم يأخذها هذا الدفتر بعد. ‏D1170: لحساب الوسيط ولمحفظة صقر — القرارُ واحدٌ ولكلٍّ دفترُه."""
    from app.services import uoa as U
    if not PG.allowed("hunt"):
        return []
    had, left = _today_rows(d, day)
    alerts = [a for a in U.load().get("alerts") or [] if a["symbol"] not in had and fits(a, day)] if left > 0 else []
    return picks(alerts, await _prev(sorted({x["symbol"] for x in alerts}), day), day) if alerts else []


def enter(d: dict, ok: list[dict], day: str, now: datetime) -> bool:
    """تُكتب صفوفُها في الدفتر — ويعود بـTrue إن كان فيها ما لم يفت سعرُه."""
    fresh = False
    for a in ok:
        had, left = _today_rows(d, day)
        if left <= 0:
            break
        if a["symbol"] in had:
            continue
        late = (now - _at(a)).total_seconds() > FRESH_S
        fresh |= not late
        d["rows"].append({"id": f"{day}-{a['symbol']}", "date": day, "at": a["at"], "contract": a["contract"], "symbol": a["symbol"], "type": a["type"], "strike": float(a["strike"]),
                          "expiry": a["expiry"], "t": a.get("t"), "prem": a["prem"], "S": a["S"], "alert": a["entry"], "qty": 1, "ask": a["entry"] * (1 + OVER), "take_x": 0, "stop_x": 0.0, "run_x": RUN,
                          "opened": now.isoformat(), "bk": {"sleeve": "hunt", "state": "skipped", "why": "فات وقته"} if late else {"sleeve": "hunt", "state": "new"}})
    return fresh


async def seek(now: datetime | None = None) -> None:
    """بعد كلّ مسحٍ للرادار: ما يستوفي الصيغةَ يُشترى منه عقدٌ واحد — حتى ثلاث شركاتٍ في اليوم."""
    from app.services import saqr_trader as T
    from app.services.saqr_range import _today
    if OFF:
        return
    now = now or T._now()
    clock, day = T.us_clock(now), _today(now)
    if not BM.enabled(_own()) or not clock or not clock[0] <= now < clock[1]:
        return
    ok = await wanted(load(), day)
    async with _BUSY:
        d = load()
        fresh = enter(d, ok, day, now)
        if ok:
            save(d)
    if fresh:
        await tick(now)


async def tick(now: datetime | None = None) -> None:
    await follow(load, save, _BUSY, now)


async def follow(load, save, busy: asyncio.Lock, now: datetime | None = None, after: timedelta = timedelta(0)) -> None:
    """في كلّ دورةٍ والسوقُ مفتوح: ما أُرسل يُتابَع حتى يخرج. والشراءُ يُنفَّذ في ثوانٍ، فيُودَع هدفُه في الدورة نفسِها. و‏D1156: لدفتر الصيد ودفتر التدفّق — كلٌّ بعلامته وهدفه ووقفه.
    و‏D1218: ‏after مهلةٌ بعد الإغلاق يُقيَّد فيها ما نُفّذ في آخر دقيقتين — تنفيذاتُ اليوم لا تعود غداً — ولا بيعَ فيها."""
    from app.services import saqr_trader as T
    if not BK.configured() or BK.live():
        return
    now = now or T._now()
    clock = T.us_clock(now)
    if not clock or not clock[0] <= now < clock[1] + after:
        return
    async with busy:
        d, own = load(), _own()
        for _ in range(3):
            if not _live_rows(d) or (snap := (await BK.snapshot())[0]) is None:
                return
            F, was = BM._fills(snap), [r["bk"]["state"] for r in d["rows"]]
            live = {o.get("ref"): o for o in snap.get("orders") or []}   # أوامرُنا القائمةُ لدى IBKR بحالها وسعرها
            for r in _live_rows(d):
                await outside(r, snap, F)
            there = set(live)
            for r in _live_rows(d):
                if _gone(r, snap, F, there, now):
                    r["bk"].update(state="error", err="خرج ولم يصل خبر سعره")
                else:
                    await _one(own, r, F, live, now, clock)
                save(d)
            if [r["bk"]["state"] for r in d["rows"]] == was or not any(r["bk"]["state"] in ("sent", "open", "closing") for r in _live_rows(d)):
                return
            await asyncio.sleep(BM.LOOK_S)


def exits(r: dict) -> list[str]:
    """علاماتُ أوامر الخروج المودَعة لدى IBKR: الهدفُ والمؤجَّل — ولصفقة اليوم وقفاها (‏D1238)."""
    return [*(BM.ref(r["bk"]["sleeve"], r["id"], k) for k in ("tp", "tx")), *(ref for ref, _ in r["bk"].get("refs") or [])]


async def clear(r: dict) -> None:
    """تُلغى أوامرُ الخروج المودَعة قبل بيعٍ أو تبديل. و‏D1252: لصفقة اليوم بطلبٍ واحدٍ لأوامرها كلِّها — كانت تُلغى علامةً علامة، ثانيةٌ لكلّ ما أُودع منذ شرائها، فيتأخّر البيعُ بها."""
    b = r["bk"]
    for k in [*([] if b.get("shut") else [BM.ref(b["sleeve"], r["id"], "tx")]), BM.ref(b["sleeve"], r["id"] + "-s", "x")[:-2]] if r.get("steps") else exits(r):
        await BK.cancel(k)


def _gone(r: dict, snap: dict, F: dict, there: set, now: datetime) -> bool:
    """‏D1218: أخرج في جلسةٍ مضت ولم يُقرأ تنفيذُه؟ لا أمرَ خروجٍ له عند IBKR ولا مركزَ في قائمةٍ كاملة — فبيعُه الآن بيعُ ما لا نملك."""
    from app.services.saqr_range import _today
    b, c = r["bk"], BM.contract_of(r)
    if snap.get("full") is not True or b["state"] not in ("exits", "open-noexit", "closing") or not b.get("filled") or _today(datetime.fromisoformat(b["filled"])) >= _today(now):
        return False
    refs = {*exits(r), *(b.get("outs") or [])}
    return not refs & (there | set(F)) and not any(x.get("sec") == "OPT" and x.get("qty") and (x["sym"], str(x.get("expiry")).replace("-", ""), x.get("strike"), x.get("right")) == (c["sym"], c["expiry"], c["strike"], c["right"])
                                                   for x in snap.get("positions") or [])


def due(r: dict, now: datetime, clock: tuple, lead: int) -> bool:
    """أحان بيعُه؟ في آخر جلسةٍ له بدقائقها الأخيرة — و‏D1218: ‏leave تلك الجلسةُ متى سبقت انتهاءَه، وما فاتته يُباع في التي تليها فوراً."""
    from app.services.saqr_range import _today
    day, today = r.get("leave") or r["expiry"], _today(now)
    return day < today or (day == today and now >= clock[1] - timedelta(minutes=lead))


async def outside(r: dict, snap: dict, F: dict) -> None:
    """‏D1245: ما باعه المالكُ من عقود صفقة اليوم بنفسه في تطبيق الوسيط — تنفيذُ بيعٍ على عقدها بعد شرائها بلا علامة صقر. يُحسب من بيعها بسعره وعمولته، وتُلغى
    أوامرُ خروجها: إلغاؤها المتبادلُ بينها وحدَها، فلو بقي وقفٌ منها لباع ما لم يعد لدينا. وما بقي من العقود تُودَع أوامرُه بعدده (‏saqr_day.rest)."""
    b, c = r["bk"], BM.contract_of(r)
    if not r.get("steps") or not b.get("filled"):
        return
    for f in snap.get("fills") or []:
        if f.get("sec") != "OPT" or f.get("side") != "SLD" or not f.get("exec") or str(f.get("ref") or "").startswith("saqr:") or not f.get("t") or datetime.fromisoformat(f["t"]) < datetime.fromisoformat(r["opened"]) \
                or (f.get("sym"), str(f.get("expiry")).replace("-", ""), f.get("strike"), f.get("right")) != (c["sym"], c["expiry"], c["strike"], c["right"]):
            continue
        k, was = f"ext:{f['exec']}", b.setdefault("ext", {})
        if k not in was:
            was[k] = min(int(f["qty"]), max(int(b["fill_qty"]) - _sold(r, F)[0], 0))
            if not was[k]:
                continue
            F[k] = {"qty": float(was[k]), "px": float(f["px"]), "fee": float(f.get("fee") or 0)}
            await clear(r)
            if _sold(r, F)[0] >= int(b["fill_qty"]):
                b["out"] = "manual"
            else:
                from app.services.saqr_day import left
                b.setdefault("parts", []).append({"ref": k, "who": left(r)[-was[k]:], "at": f["t"], "px": f["px"], "fee": round(F[k]["fee"], 2), "done": f["t"], "why": "manual"})
                b.update(rest={}, shut=True, kept=None)
        elif was[k]:
            F[k] = {"qty": float(was[k]), "px": float(f["px"]), "fee": float(f.get("fee") or 0)}


async def _one(own: dict, r: dict, F: dict, there: dict, now: datetime, clock: tuple) -> None:
    from app.services.saqr_range import _today
    b = r["bk"]
    if b.get("parts"):                                            # ‏D1240: ما بِيع من عقودها بهدفه وحدَه
        from app.services.saqr_day import parts
        parts(r, F, there, now)
    if b["state"] == "open" and b.get("partial") and (f := F.get(b.get("ref"))) and f["qty"] > int(b["fill_qty"]):   # ‏D1233: نُفّذ منه شيءٌ بين اللقطة والإلغاء — فلا يُباع أقلُّ ممّا يُملك
        b.update(fill_px=f["px"], fill_qty=int(f["qty"]), fee_in=round(f["fee"], 2))
    if r["expiry"] < _today(now):                                 # لا يُعرف خروجُه (انقطعت البوّابةُ يومَ انتهائه) — فلا تُختلق له نتيجة
        b.update(state="error", err="انقضى أجله ولم يصل خبر بيعه")
        return
    if b["state"] == "closing":
        return await _again(r, F, there, now)
    if b["state"] == "open-noexit":                               # أمرا الخروج بعلامتيهما نفسيهما — فإعادتُهما لا تنشئ ثانياً
        b["state"] = "open"
    if r.get("steps") and b["state"] in ("new", "sent"):          # ‏D1249: شراءُ المضاربة اليومية — وما رفضه الوسيطُ يُعرف من فوره
        from app.services import saqr_day as DY
        await DY.enter(own, r, F, there, now)
    else:
        await BM._step(own, r, F, now, None)
    if b["state"] == "unfilled":                                  # نُفّذ بين اللقطة والإلغاء؟ — فلا يبقى مركزٌ بلا خروج
        await asyncio.sleep(BM.LOOK_S)
        if f := BM._fills((await BK.snapshot())[0] or {}).get(b["ref"]):
            b.update(state="open", why=None, fill_px=f["px"], fill_qty=int(f["qty"]), fee_in=round(f["fee"], 2), filled=now.isoformat())
        return
    if b["state"] not in ("exits", "open-noexit"):
        return
    b["sold"] = _sold(r, F)[0]
    if r.get("steps") and b["sold"] >= int(b["fill_qty"]):        # ‏D1238: باعه وقفُه المحفوظُ لدى IBKR — ويُقيَّد ولو عاد الخادمُ بعد الإغلاق (‏D1255)
        from app.services import saqr_day as DY
        b["out"] = DY.way(b, F)
        return await _again(r, F, there, now)
    if now >= clock[1]:
        return
    last, fp = due(r, now, clock, r.get("last_min", LAST_MIN)), float(b["fill_px"])
    if r.get("steps"):                                            # ‏D1232: المضاربةُ اليومية — ثمنُها على سعر أصلها الآن، وربحُها محفوظ، وجهةُ السوق حارسُها
        from app.services import saqr_day as DY
        return await DY.mind(r, now, last, there)
    bid = await BM._bid(r, own)
    if r.get("run_x") and bid and not b.get("ran") and bid >= fp * r["run_x"]:
        b["ran"] = now.isoformat()
    if last or (b.get("ran") and await _turned(r, now)) or (bid and (bid <= fp * r.get("stop_x", STOP) or (b["state"] == "open-noexit" and r["take_x"] and bid >= fp * r["take_x"]))):   # وما لم تقبل IBKR هدفَه يُباع عنده من هنا
        await _sell(r, bid, now)


def heikin(bars: list[dict], now: datetime) -> list[tuple]:
    """[(إغلاقُ الشمعة، 1 صاعدةٌ أو ‎-1)] من شموع الخمس دقائق (بتوقيت الرياض كما يكتبها get_bars) — المكتملُ وحدَه، والجلسةُ الرسميّة وحدَها."""
    from app.services.market_session import NY, RY
    G: dict = {}
    for x in bars:
        t = datetime.strptime(str(x["date"])[:16], "%Y-%m-%d %H:%M").replace(tzinfo=RY).astimezone(NY)
        k = t.hour * 60 + t.minute - 570
        if not 0 <= k < 390 or None in (x.get("open"), x.get("high"), x.get("low"), x.get("close")):
            continue
        s = t.replace(hour=9, minute=30) + timedelta(minutes=k // FRAME * FRAME)
        g = G.get(s)
        G[s] = [x["open"], x["high"], x["low"], x["close"]] if g is None else [g[0], max(g[1], x["high"]), min(g[2], x["low"]), x["close"]]
    out, ho, pc = [], None, None
    for s in sorted(G):
        end = s + timedelta(minutes=FRAME)
        if end + timedelta(minutes=1) > now:                      # آخرُ خمس دقائقَ منها تصل بعد إغلاقها بلحظات
            break
        c = sum(G[s]) / 4
        ho = (G[s][0] + G[s][3]) / 2 if ho is None else (ho + pc) / 2
        pc = c
        out.append((end, 1 if c > ho else -1))
    return out


async def _turned(r: dict, now: datetime) -> bool:
    """أأغلقت شمعةٌ على السهم ضدَّ العقد بعد أن بلغ ربحَه؟ وما لم تصل شموعُه لا يُباع به."""
    from app.services.market_data import market_service as M
    try:
        ha = heikin(await asyncio.wait_for(M.get_bars(r["symbol"], "5m"), 20) or [], now)
    except Exception:                                             # noqa: BLE001
        return False
    side, since = 1 if r["type"] == "call" else -1, datetime.fromisoformat(r["bk"]["ran"])
    return any(t > since and c == -side for t, c in ha)


def _sold(r: dict, F: dict, but: set = frozenset()) -> tuple[int, float | None, float]:
    """‏D1233: ما بِيع من العقود بأوامر خروجها كلِّها — (العدد، متوسّطُ سعره، عمولتُه): فالأمرُ الواحد قد يُنفَّذ بعضُه ويُباع الباقي بأمرٍ بعده."""
    b = r["bk"]
    got = [f for k in [*(b.get("outs") or []), *(b.get("ext") or {}), *exits(r)] if k not in but and (f := F.get(k)) and f["qty"]]
    n = sum(f["qty"] for f in got)
    return int(n), sum(f["px"] * f["qty"] for f in got) / n if n else None, sum(f["fee"] for f in got)


async def _out(r: dict, n: int, now: datetime) -> tuple:
    """(العلامة، الجواب، الخطأ) لبيع ‏n بسعر السوق من فوره — مؤجَّلاً ثوانيَ كما تقبله البوّابة (‏D1242: كان دقيقةً). وبعلامةٍ جديدةٍ كلَّ مرّة، فالملغى لا يُعاد بعلامته."""
    from app.services.market_session import NY
    from app.services.saqr_trader import _now
    late = _now() - now                                           # ما مضى منذ بدأت الدقيقة: وقتُ الأمر من الساعة الآن لا من أوّلها
    now += late if timedelta(0) < late < timedelta(minutes=10) else timedelta(0)
    outs = r["bk"].setdefault("outs", [])
    outs.append(BM.ref(r["bk"]["sleeve"], f"{r['id']}-x{len(outs) + 1}", "out"))
    at = (now + timedelta(seconds=SOON)).astimezone(NY).strftime("%Y%m%d %H:%M:%S") + " US/Eastern"
    return outs[-1], *await BK.place({**BM.contract_of(r), "ref": outs[-1], "side": "SELL", "qty": n, "kind": "MKT", "gat": at})


async def _sell(r: dict, bid: float | None, now: datetime) -> None:
    """يُلغى الهدفُ والبيعُ المؤجَّل وما لم يُنفَّذ من بيع بعضها، ويُباع الباقي بسعر السوق."""
    b = r["bk"]
    await clear(r)
    for x in [x for x in b.get("parts") or [] if not x.get("px")]:
        await BK.cancel(x["ref"])
    _, res, err = await _out(r, int(b["fill_qty"]) - int(b.get("sold") or 0), now)
    b.update(state="closing", trig=bid, sent_x=now.isoformat(), err=None if res is not None else err)


async def _again(r: dict, F: dict, there: dict, now: datetime) -> None:
    """بيعٌ أُرسل: يُسجَّل متى نُفّذ — أيَّ أوامر الخروج نُفّذ — ولا يُعاد إلا إن لم يعد عند IBKR (رُفض أو انقضى يومُه)."""
    b = r["bk"]
    n, px, fee = _sold(r, F)
    if n >= int(b["fill_qty"]):
        pl = round((px - float(b["fill_px"])) * 100 * int(b["fill_qty"]) - float(b.get("fee_in") or 0) - fee, 2)
        b.update(state="closed", exit_px=round(px, 4), fee_out=round(fee, 2), pl=pl, closed=now.isoformat())
        if apart := {x["ref"] for x in b.get("parts") or [] if x.get("px")}:
            _, px, fee = _sold(r, F, apart)
            b["tail"] = [round(px, 4), round(fee, 2)]
        return
    b["sold"] = n
    if b["outs"][-1] not in there and BM._age(b["sent_x"], now) >= (45 if r.get("steps") else BM.AGAIN_S):      # ‏D1256: وصفقةُ اليوم بيعُها السابقُ أسقط أوامرَ خروجها — والبوّابةُ لا تبيع ما ليس في الحساب
        await _sell(r, b.get("trig"), now)

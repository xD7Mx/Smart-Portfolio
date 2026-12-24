"""‏D1131 — صيدُ العقود الرخيصة على الحساب التجريبيّ: كلَّ يومٍ عقدٌ واحدٌ على شركةٍ بما يكشفه رادارُنا، بصيغةٍ جُمّدت قبل أن تُمتحن.

المالك 2026-12-23: «المنافس أعطانا عقوداً حقيقيّة… النتيجةُ النهائية أنّه يقتنص عقوداً وتنجح بكلّ ثقة»، وقبلها «دعنا نركّز هنا كيف نصطاد العقودَ الرخيصة».

مؤشّراتُ المنافس على 363 ألف عقدٍ حقيقيٍّ لا تربح (‏H115)، وما لا تقيسه الأسعارُ الماضيةُ هو الرادارُ نفسُه: من يشتري بالملايين الآن. وهذه الصيغةُ ربحت خمسةَ
أيّامٍ من ستّة — وهي من أفضل 392 صيغةً جُرّبت، فلا يُحكم لها ولا عليها إلا بما يأتي (‏H120). ويقول هذا أيضاً ما لا يقوله الماضي: أيُنفَّذ الشراءُ بسعر التنبيه،
أم لا يُنفَّذ إلا ما نزل بعده.

- أوّلُ تنبيهٍ في اليوم على شركةٍ بمليونَي دولارٍ فأكثر، والسهمُ في جهته بنصفٍ بالمئة فأكثر، لأسبوعٍ فأقلّ وعقدٍ بدولارين فأقلّ، بين 10:15 و15:00. وما بعده لا يُنظر إليه.
- عقدٌ واحدٌ بسعرٍ محدَّدٍ فوق عرض التنبيه بـ3٪، يُلغى إن لم يُنفَّذ في عشر دقائق. والهدفُ ‎+50٪ مودَعٌ عند IBKR، والوقفُ عند نصف الثمن، ولا يبقى العقدُ بعد يوم انتهائه.
- الطريقُ طريقُ حصص المختبر (‏broker_mirror._step) — وسجلُّه وحدَه: لا يدخل محفظةَ صقر ولا نتائجَه، وخطؤه لا يوقف أوامرَ صقر.
- للتجريبيّ وحدَه، ويقف بإيقاف المالك الأوامرَ أو فكّه الربط.
"""
from __future__ import annotations

import asyncio
import os
from datetime import datetime, timedelta

from app.services import broker_ibkr as BK
from app.services import broker_mirror as BM

PREM, MOVE, DTE, ASK, FROM, TO = 2_000_000, 0.5, 7, 2.0, 615, 900      # المالُ · حركةُ السهم ٪ · الأجل · عرضُ العقد · دقائقُ اليوم في نيويورك
OVER, TAKE, STOP = 0.03, 1.5, 0.5                                      # فوق العرض · الهدفُ والوقفُ من ثمن الشراء
FRESH_S = 10 * 60                                                      # تنبيهٌ أقدمُ من هذا فات سعرُه
LAST_MIN = 15                                                          # ومن يوم الانتهاء: يخرج قبل الإغلاق بهذا — والجلسةُ قد تكون نصفَ يوم
_BUSY = asyncio.Lock()                                                 # مسحُ الرادار ودورةُ صقر عملان مستقلّان — فلا يكتب أحدُهما فوق صفٍّ أضافه الآخر


def _path() -> str:
    d = os.path.join(os.environ.get("SP_STATE_DIR", "/app/storage"), "saqr")
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, "broker_hunt.json")


def load() -> dict:
    from app.core.state_file import load_json
    return {"rows": [], **load_json(_path())}


def save(d: dict) -> None:
    from app.core.state_file import save_json
    d["rows"] = d["rows"][-250:]
    save_json(_path(), d)


def _live_rows(d: dict) -> list[dict]:
    return [r for r in d["rows"] if r["bk"]["state"] not in BM.TERMINAL]


def view(load=load) -> dict | None:
    """لشاشة الوسيط: كم صفقةً أُغلقت وربحت وبكم، وآخرُ العقود."""
    if not BK.configured() or BK.live():
        return None
    d = load()
    done = [r["bk"] for r in d["rows"] if r["bk"]["state"] == "closed"]
    return {"n": len(done), "wins": sum(b["pl"] > 0 for b in done), "pl": round(sum(b["pl"] for b in done), 2),
            "rows": [{"date": r["date"], "sym": r["symbol"], "type": r["type"], "strike": r["strike"], "expiry": r["expiry"], "state": r["bk"]["state"],
                      "px": r["bk"].get("fill_px"), "out": r["bk"].get("exit_px"), "pl": r["bk"].get("pl")} for r in reversed(d["rows"][-5:])]}


def _own() -> dict:
    """ما تحتاجه خطواتُ الوسيط من الدفتر: مفتاحا المالك وحدهما — فلا مركزَ من محفظة صقر ولا عدّادَ أخطائها."""
    from app.services import saqr_trader as T
    st = T.load()
    return {"market": "us", "acct": st.get("acct"), "settings": st.get("settings") or {}, "bk_meta": {"held": BM.meta(st).get("held")}, "positions": [], "log": []}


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


def pick(alerts: list[dict], prev: dict, day: str) -> dict | None:
    """أوّلُ تنبيهٍ يستوفي الصيغة، والأكبرُ مالاً إن اجتمعا في لحظة."""
    ok = [a for a in alerts if fits(a, day) and prev.get(a["symbol"])
          and (a["S"] / prev[a["symbol"]] - 1) * 100 * (1 if a["type"] == "call" else -1) >= MOVE]
    return min(ok, key=lambda a: (_at(a), -a["prem"]), default=None)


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


async def seek(now: datetime | None = None) -> None:
    """بعد كلّ مسحٍ للرادار: أوّلُ ما يستوفي الصيغةَ اليوم يُشترى منه عقدٌ واحد — ومرّةً في اليوم."""
    from app.services import saqr_trader as T
    from app.services import uoa as U
    from app.services.saqr_range import _today
    now = now or T._now()
    clock, day, own = T.us_clock(now), _today(now), _own()
    if not BM.enabled(own) or not clock or not clock[0] <= now < clock[1] or any(r["date"] == day for r in load()["rows"]):
        return
    alerts = [a for a in U.load().get("alerts") or [] if fits(a, day)]
    a = pick(alerts, await _prev(sorted({x["symbol"] for x in alerts}), day), day) if alerts else None
    if a is None:
        return
    late = (now - _at(a)).total_seconds() > FRESH_S
    row = {"id": f"{day}-{a['symbol']}", "date": day, "at": a["at"], "contract": a["contract"], "symbol": a["symbol"], "type": a["type"], "strike": float(a["strike"]),
           "expiry": a["expiry"], "t": a.get("t"), "prem": a["prem"], "S": a["S"], "alert": a["entry"], "qty": 1, "ask": a["entry"] * (1 + OVER), "take_x": TAKE,
           "opened": now.isoformat(), "bk": {"sleeve": "hunt", "state": "skipped", "why": "فات وقته"} if late else {"sleeve": "hunt", "state": "new"}}
    async with _BUSY:
        d = load()
        if any(r["date"] == day for r in d["rows"]):
            return
        d["rows"].append(row)
        save(d)
    if not late:
        await tick(now)


async def tick(now: datetime | None = None) -> None:
    await follow(load, save, _BUSY, now)


async def follow(load, save, busy: asyncio.Lock, now: datetime | None = None) -> None:
    """في كلّ دورةٍ والسوقُ مفتوح: ما أُرسل يُتابَع حتى يخرج. والشراءُ يُنفَّذ في ثوانٍ، فيُودَع هدفُه في الدورة نفسِها. و‏D1156: لدفتر الصيد ودفتر التدفّق — كلٌّ بعلامته وهدفه ووقفه."""
    from app.services import saqr_trader as T
    if not BK.configured() or BK.live():
        return
    now = now or T._now()
    clock = T.us_clock(now)
    if not clock or not clock[0] <= now < clock[1]:
        return
    async with busy:
        d, own = load(), _own()
        for _ in range(3):
            if not _live_rows(d) or (snap := (await BK.snapshot())[0]) is None:
                return
            F, was = BM._fills(snap), [r["bk"]["state"] for r in d["rows"]]
            there = {o.get("ref") for o in snap.get("orders") or []}
            for r in _live_rows(d):
                await _one(own, r, F, there, now, clock)
                save(d)
            if [r["bk"]["state"] for r in d["rows"]] == was or not any(r["bk"]["state"] in ("sent", "open", "closing") for r in _live_rows(d)):
                return
            await asyncio.sleep(BM.LOOK_S)


async def _one(own: dict, r: dict, F: dict, there: set, now: datetime, clock: tuple) -> None:
    from app.services.saqr_range import _today
    b = r["bk"]
    if r["expiry"] < _today(now):                                 # لا يُعرف خروجُه (انقطعت البوّابةُ يومَ انتهائه) — فلا تُختلق له نتيجة
        b.update(state="error", err="انقضى أجله ولم يصل خبر بيعه")
        return
    if b["state"] == "closing":
        return await _again(r, F, there, now)
    if b["state"] == "open-noexit":                               # أمرا الخروج بعلامتيهما نفسيهما — فإعادتُهما لا تنشئ ثانياً
        b["state"] = "open"
    await BM._step(own, r, F, now, None)
    if b["state"] == "unfilled":                                  # نُفّذ بين اللقطة والإلغاء؟ — فلا يبقى مركزٌ بلا خروج
        await asyncio.sleep(BM.LOOK_S)
        if f := BM._fills((await BK.snapshot())[0] or {}).get(b["ref"]):
            b.update(state="open", why=None, fill_px=f["px"], fill_qty=int(f["qty"]), fee_in=round(f["fee"], 2), filled=now.isoformat())
        return
    if b["state"] not in ("exits", "open-noexit"):
        return
    last, fp = r["expiry"] == _today(now) and now >= clock[1] - timedelta(minutes=r.get("last_min", LAST_MIN)), float(b["fill_px"])
    bid = await BM._bid(r, own)
    if last or (bid and (bid <= fp * r.get("stop_x", STOP) or (b["state"] == "open-noexit" and r["take_x"] and bid >= fp * r["take_x"]))):   # وما لم تقبل IBKR هدفَه يُباع عنده من هنا
        await _sell(r, bid, now)


async def _sell(r: dict, bid: float | None, now: datetime) -> None:
    """يُلغى الهدفُ والبيعُ المؤجَّل، ويُباع بسعر السوق بعد دقيقة — فلا يُعاد إرسالُه كلّما تحرّك السعر. وبعلامةٍ جديدةٍ كلَّ مرّة، فالملغى لا يُعاد بعلامته."""
    from app.services.market_session import NY
    b, outs = r["bk"], r["bk"].setdefault("outs", [])
    for k in ("tp", "tx"):
        await BK.cancel(BM.ref(b["sleeve"], r["id"], k))
    outs.append(BM.ref(b["sleeve"], f"{r['id']}-x{len(outs) + 1}", "out"))
    at = (now + timedelta(minutes=1)).astimezone(NY).strftime("%Y%m%d %H:%M:%S") + " US/Eastern"
    res, err = await BK.place({**BM.contract_of(r), "ref": outs[-1], "side": "SELL", "qty": int(b["fill_qty"]), "kind": "MKT", "gat": at})
    b.update(state="closing", trig=bid, sent_x=now.isoformat(), err=None if res is not None else err)


async def _again(r: dict, F: dict, there: set, now: datetime) -> None:
    """بيعٌ أُرسل: يُسجَّل متى نُفّذ — أيَّ أوامر الخروج نُفّذ — ولا يُعاد إلا إن لم يعد عند IBKR (رُفض أو انقضى يومُه)."""
    b = r["bk"]
    for k in [*b["outs"], *(BM.ref(b["sleeve"], r["id"], x) for x in ("tp", "tx"))]:
        f = F.get(k)
        if f and f["qty"] >= int(b["fill_qty"]):
            pl = round((f["px"] - float(b["fill_px"])) * 100 * int(b["fill_qty"]) - float(b.get("fee_in") or 0) - f["fee"], 2)
            b.update(state="closed", exit_px=f["px"], fee_out=round(f["fee"], 2), pl=pl, closed=now.isoformat())
            return
    if b["outs"][-1] not in there and BM._age(b["sent_x"], now) >= BM.AGAIN_S:
        await _sell(r, b.get("trig"), now)

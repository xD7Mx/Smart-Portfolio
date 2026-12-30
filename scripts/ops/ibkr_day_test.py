#!/usr/bin/env python3
"""‏D1247 — امتحانُ أوامر المضاربة اليومية لدى الوسيط: صفقةٌ حقيقيّةٌ على الحساب التجريبيّ بعقدٍ كالذي يشتريه صقر، وبشيفرته نفسِها (‏broker_hunt.follow
ثمّ ‏saqr_day.mind)، من شرائها حتى خروجها — وبعد كلّ خطوةٍ يُسأل الوسيطُ نفسُه عمّا عنده.

المالك 2026-12-30: «انتهِ من الامتحانات لأنني أحببت هذه الخطة… المهم أن يتقن صقر أوامر الوسيط بدقة، وجميع ما ربطناه به للوسيط، حتى لا نواجه مفاجآت».

  ١ شراءُ عقدين بحدّ صقر: كم انتظر، وبكم نُفّذ
  ٢ ومعه لدى الوسيط: وقفُ الخسارة بسعره، والبيعُ قبل الإغلاق — لعقدين
  ٣ الربح: يُرفع الوقفُ إلى نصفه، ويُودَع المتحرّكُ بنسبته
  ٤ الإعدادات والصفقةُ مفتوحة: «بلا وقف» يُسقط أمرَه، والمتحرّكُ بنسبته الجديدة
  ٥ هدفُ العقد الأوّل: يُباع وحدَه، ويبقى أمرا الثاني لعقدٍ واحد
  ٦ والثاني يبيعه الوسيطُ وحدَه وصقرُ متوقّف: بوقف الخسارة (‏day) أو بالوقف المتحرّك (‏trail) — وكم أخذ، وبكم
  ٧ وبعده: لا أمرَ معلَّقٌ ولا عقدٌ باقٍ، والنتيجةُ في دفتر صقر من التنفيذات نفسِها؛ وبيعُ ما لا نملكه مرفوض

ولأنّ الربحَ لا يُصنع عند الطلب، يُفترض في الخطوات ٣–٦ ثمنُ شراءٍ أقلّ من الحقيقيّ (‏fill_px في دفتر الامتحان وحدَه) فتبلغ الصفقةُ حدودَها بسعر السوق كما هو؛
والأوامرُ وأسعارُها وتنفيذُها حقيقيّة. ولا يمسّ محفظةَ صقر ولا دفترَ المضاربة. للتجريبيّ وحدَه، والسوقُ مفتوح، ولا صفقةَ يوميّةً مفتوحة.

‏with (‏D1254): الخروجُ يُرسَل مع الشراء نفسِه — شراءٌ لا يُنفَّذ ينقضي وحدَه وتسقط أوامرُه، ثمّ شراءٌ يُنفَّذ فتقوم أوامرُ خروجه عند الوسيط وصقرُ لم
يعمل بعد، ثمّ الخطواتُ كلُّها. وما اجتاز اعتُمد في المضاربة اليومية من فوره (‏saqr_day.prove)، وما لم يجتز بقي على ما كان.

    python /app/scripts/ops/ibkr_day_test.py day|trail|with
"""
import asyncio
import sys
import time
from datetime import date, timedelta

sys.path.insert(0, "/app")
from app.services import broker_hunt as HU              # noqa: E402
from app.services import broker_ibkr as BK              # noqa: E402
from app.services import broker_mirror as BM            # noqa: E402
from app.services import market_side as MS              # noqa: E402
from app.services import saqr_day as DY                 # noqa: E402
from app.services import saqr_trader as T               # noqa: E402
from app.services.saqr_range import _today              # noqa: E402
from app.services.saqr_rebound import _next_day         # noqa: E402

CASH, BEAT, LIVE = 420.0, 4.0, ("PreSubmitted", "Submitted")
fail, D = 0, {"rows": []}


def say(ok, label: str, detail="") -> bool:
    global fail
    fail = fail or (0 if ok else 1)
    print(f"{'✔' if ok else '✘'} {label}{' — ' + str(detail) if detail != '' else ''}", flush=True)
    return bool(ok)


async def beat() -> None:
    """دقيقةٌ من دقائق صقر، بشيفرته."""
    await HU.follow(lambda: D, lambda d: None, LOCK, T._now())


async def until(done, wait: float, work=beat) -> float | None:
    """كم مضى حتى تمّ — أو ‏None."""
    t = time.monotonic()
    while time.monotonic() - t < wait:
        if work:
            await work()
        if await done() if asyncio.iscoroutinefunction(done) else done():
            return round(time.monotonic() - t, 1)
        await asyncio.sleep(BEAT)
    return None


async def held(r: dict) -> dict:
    """ما لدى الوسيط الآن من أوامر هذه الصفقة: النوعُ ⇐ (سعرُه، عددُه، حالُه، علامتُه)."""
    s = (await BK.snapshot())[0] or {}
    return {o["type"]: (o.get("stop"), int(o.get("qty") or 0), o.get("status"), o["ref"]) for o in s.get("orders") or [] if str(o.get("ref") or "").startswith(BM.ref("test", r["id"], "")[:-1])}


async def own(r: dict) -> int:
    c, s = BM.contract_of(r), (await BK.snapshot())[0] or {}
    return int(sum(x.get("qty") or 0 for x in s.get("positions") or [] if x.get("sec") == "OPT" and (x["sym"], str(x.get("expiry")).replace("-", ""), x.get("strike"), x.get("right")) == (c["sym"], c["expiry"], c["strike"], c["right"])))


def there(h: dict, kind: str, qty: int, px: float | None = None) -> bool:
    x = h.get(kind)
    return bool(x) and x[1] == qty and x[2] in LIVE and (px is None or abs((x[0] or 0) - px) < .006)


async def before(contract: str) -> float | None:
    """أدنى سعرٍ للعقد قبل ربع ساعة — وهو ما يقيس عليه الوسيطُ التجريبيُّ حدَّ الشراء (قِيس 2026-12-30: يقبل حتى 25 سنتاً فوقه)."""
    import httpx
    try:
        async with httpx.AsyncClient(timeout=12, headers={"User-Agent": "Mozilla/5.0"}) as c:
            x = (await c.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{contract}?range=1d&interval=1m")).json()["chart"]["result"][0]
        n = time.time()
        px = [v for t, v in zip(x.get("timestamp") or [], x["indicators"]["quote"][0]["close"]) if v and n - 1140 <= t <= n - 780]
        return min(px) if px else None
    except Exception:
        return None


async def choose() -> dict | None:
    now, m = T._now(), (MS.load().get("rows") or [[None] * 5])[-1]
    first = "call" if (m[3] or 0) + (m[4] or 0) > 0 else "put"
    day = date.fromisoformat(_today(now))
    next_, best, side = _next_day(day, 1).isoformat(), None, first
    for k in (first, "put" if first == "call" else "call"):        # الامتحانُ للأوامر لا للجهة: يُؤخذ أوّلُ عقدٍ لم يرتفع في ربع ساعته فيقبل الوسيطُ حدَّه
        async for c, _ in DY._funds(next_, 1 if k == "call" else -1, CASH, 2):
            if c and c["n"] >= 2:
                was = await before(c["contract"])
                print(f"• {c['contract']}: حدُّ الأمر {c['lmt']} وسعرُه قبل ربع ساعة {was}", flush=True)
                if was and c["lmt"] <= was + .2:
                    best, side = c, k
                    break
                best, side = best or c, side if best else k
        else:
            continue
        break
    if not best:
        return None
    return {"id": f"t{int(time.time())}", "date": day.isoformat(), "at": now.isoformat(), "contract": best["contract"], "symbol": best["symbol"], "type": side, "strike": best["strike"], "expiry": best["expiry"], "t": best["t"], "S": best["S"],
            "ask": best["lmt"], "entry_px": best["lmt"], "est": best["px"], "qty": 2, "take_x": 0, "stop_x": 0.0, "cut": .5, "trail": .15, "aim": 0, "half": True, "legs": None, "steps": True, "leave": day.isoformat(), "gat": DY.AT, "last_min": DY.LAST,
            "wait_min": 2, "opened": now.isoformat(), "bk": {"sleeve": "test", "state": "new"}}


async def trade(r: dict, how: str) -> None:
    b, was, alone = r["bk"], await own(r), None

    async def bought() -> bool:
        return (BM._fills((await BK.snapshot())[0] or {}).get(b.get("ref")) or {}).get("qty") == 2
    print(f"• {r['symbol']} {'شراء' if r['type'] == 'call' else 'بيع'} {r['strike']:g} · ينتهي {r['expiry']} · العرضُ المحسوب {r['est']} · حدُّ الأمر {r['ask']}", flush=True)
    for _ in range(12):                                            # ‏D1249: سعرُ الوسيط في التجريبيّ متأخّرٌ ربعَ ساعة — وما ردّه يُعاد كما يعيده صقر
        if DY.joined():                                            # ‏D1254: يُرسَل ثمّ يُترك — فما يقوم عند الوسيط بعد التنفيذ قام وحدَه
            await DY.enter(T.load("us"), r, {}, {}, T._now())
            alone = b["state"] == "sent" and await until(bought, 110, None) is not None and await held(r)
        t = await until(lambda: b["state"] in ("exits", "open-noexit", "unfilled", "skipped", "error"), 150)
        if not (b.get("late") or b["state"] == "unfilled"):
            break
        print(f"• ردّ الوسيطُ سعرَ الشراء: يقبل دون {b.get('cap')} وسعرُ السوق عنده {b.get('mkt')}، والمحسوبُ {r['est']} — يُعاد بعد دقيقة" if b.get("late") else
              f"• لم يُنفَّذ خلال مهلته بحدّ {r['ask']} — يُعاد بعد دقيقة", flush=True)
        await asyncio.sleep(60)
        new = await choose()
        if new:
            r.clear()
            r.update(new)
            b = r["bk"]
    if not say(b["state"] == "exits", "١ الشراء: أُرسل ونُفّذ عقدان بحدّه", f"{b.get('fill_qty')} بسعر {b.get('fill_px')} بعد {t} ث · {b.get('why') or b.get('err') or ''}"):
        return
    if DY.joined():
        say(alone and there(alone, "STP", 2) and there(alone, "MKT", 2), "١ب وقام وقفُ الخسارة والبيعُ قبل الإغلاق عند الوسيط مع التنفيذ، وصقرُ لم يعمل بعد", alone)
    paid, h = float(b["fill_px"]), await held(r)
    say(there(h, "STP", 2, DY.math.floor(paid * 50 + 1e-6) / 100 if paid < 3 else None) and there(h, "MKT", 2), "٢ ومعه لدى الوسيط: وقفُ الخسارة 50٪ والبيعُ قبل الإغلاق، لعقدين", h)

    def cheap() -> None:                                           # كأنّه اشتُري بأقلّ: فالطلبُ الآن ربحٌ 30٪
        b["fill_px"] = round(b["bid"] / 1.3, 4)
    b["fill_px"], b["hi"] = round(b["bid"] / 1.3, 4), b["bid"]
    first = b["rest"]["stop"]["ref"]
    ok = lambda: (b.get("rest") or {}).get("stop", {}).get("up") and (b["rest"].get("lock") or {}).get("ok")          # noqa: E731
    t, h = await until(ok, 60), await held(r)
    x = b.get("rest") or {}
    say(t is not None and there(h, "STP", 2, x["stop"]["px"]) and h["STP"][3] == first and x["stop"]["px"] > b["fill_px"] and there(h, "TRAIL", 2) and there(h, "MKT", 2), "٣ وعند ربح 30٪: رُفع الوقفُ في أمره نفسِه إلى نصف الربح وأُودع المتحرّك 15٪، والبيعُ قبل الإغلاق باقٍ",
        f"ثمنُ الشراء المفترض {b['fill_px']} · الطلب {b['bid']} · {h}")
    if hasattr(DY, "kept"):
        t, h = await until(lambda: b.get("kept"), 30), await held(r)
        say(t is not None and abs(b["kept"] - max(h.get(k, (0,))[0] or 0 for k in ("STP", "TRAIL"))) < .03, "٣ب و«محفوظ» تقول سعرَ أمر الوسيط نفسِه", b.get("kept"))

    r.update(cut=0, trail=.18, half=False)
    t, h = await until(lambda: "stop" not in b["rest"] and (b["rest"].get("lock") or {}).get("ok") and b["rest"]["lock"]["at"][0] == .18, 60), await held(r)
    say(t is not None and "STP" not in h and there(h, "TRAIL", 2) and there(h, "MKT", 2), "٤ وتغييرُ الإعداد والصفقةُ مفتوحة: «بلا وقف» أسقط أمرَه، والمتحرّكُ 18٪", h)

    cheap()
    r["legs"] = [.2, 0]
    t = await until(lambda: any(p.get("px") for p in b.get("parts") or []) or b["state"] != "exits", 90)
    part = next((p for p in b.get("parts") or [] if p.get("px")), {})
    if not say(t is not None and part, "٥ وهدفُ العقد الأوّل: بِيع وحدَه", f"بسعر {part.get('px')} والطلبُ {b.get('bid')} بعد {t} ث"):
        return
    await beat()
    h = await held(r)
    say(there(h, "MKT", 1) and all(v[1] == 1 for v in h.values()) and await own(r) == was + 1, "٥ب وبقي الثاني بأوامره لعقدٍ واحد", h)

    # ٦ الوسيطُ وحدَه: يُودَع الوقفُ فوق سعر السوق فيُفعَّل من فوره، ولا يُنادى صقر حتى يُنفَّذ
    seen = b["bid"]
    if how == "trail":
        r.update(cut=0, trail=.05, half=False)
        b["hi"] = round(1.15 * seen, 4)
    else:
        r.update(cut=1 - 1.06 * seen / b["fill_px"], trail=0, half=False)
    await DY.rest(r)
    x = b["rest"].get("lock" if how == "trail" else "stop") or {}

    async def gone() -> bool:
        return bool(BM._fills((await BK.snapshot())[0] or {}).get(x.get("ref")))
    # قِيس مرّتين (2026-12-30): التجريبيُّ يفحص الوقفَ عند الثانية 59 من كلّ دقيقة، ويبيع في ثاني فحصٍ يجده بلغه — 91 و93 ثانية
    t = await until(gone, 150, None)
    f = BM._fills((await BK.snapshot())[0] or {}).get(x.get("ref")) or {}
    say(t is not None, f"٦ وباع الوسيطُ الثانيَ وحدَه بوقف{'ه المتحرّك' if how == 'trail' else ' الخسارة'}، وصقرُ متوقّف", f"سعرُ الأمر {x.get('px')} · نُفّذ {f.get('px')} والطلبُ قبله {seen} · بعد {t} ث · {x.get('err') or ''}")
    b["fill_px"] = paid
    await until(lambda: b["state"] == "closed", 60)
    say(b["state"] == "closed" and b.get("out") == ("lock" if how == "trail" else "stop"), "٧ ودفترُ صقر: أُغلقت بسببها وسعرها من التنفيذ", f"{b.get('out')} · متوسّطُ البيع {b.get('exit_px')} · النتيجة {b.get('pl')}$ بعمولةٍ {round((b.get('fee_in') or 0) + (b.get('fee_out') or 0), 2)}$")


async def lapse(r: dict) -> None:
    """‏D1254 · ‏D1249: شراءٌ بحدٍّ بعيدٍ ومعه خروجُه — ينقضي عند الوسيط بعد دقيقته، وتسقط معه أوامرُه، وصقرُ متوقّف."""
    was, x = await own(r), {**r, "id": r["id"] + "0", "bk": {"sleeve": "test", "state": "new"}}
    DY._join(x, T._now())
    ref = BM.ref("test", x["id"], "in")
    res, err = await BK.place({**DY._want(x, BM.tick(float(r["est"]) * .5), ref), "ttl": 60})
    if not say(res is not None and not res.get("dropped"), "٠ شراءٌ بحدٍّ بعيدٍ ومعه خروجُه: قبله الوسيط", err or res.get("status")):
        return
    await asyncio.sleep(4)
    h = await held(x)
    say(there(h, "LMT", 2) and there(h, "STP", 2) and there(h, "MKT", 2), "٠أ وأوامرُه الثلاثة لديه، والخروجُ ينتظر التنفيذ", h)

    async def none() -> bool:
        return not await held(x)
    t = await until(none, 110, None)
    say(t is not None and await own(r) == was, "٠ب وانقضى وحدَه وسقطت معه أوامرُ الخروج، ولم يُشترَ شيء", f"بعد {t} ث · {await held(x)}")
    if t is None:
        await BK.cancel(ref)


async def close(r: dict, was: int) -> None:
    """لا يُترك بعده شيء: يُلغى ما بقي ويُباع."""
    b = r["bk"]
    if b["state"] in ("exits", "open-noexit", "open"):
        await HU._sell(r, b.get("bid"), T._now())
    if b["state"] in ("sent", "closing", "exits"):
        await until(lambda: b["state"] in ("closed", "unfilled", "error"), 150)
    await asyncio.sleep(3)
    h, n = await held(r), await own(r)
    say(not h and n == was, "٧ب ولا أمرَ معلَّقٌ ولا عقدٌ باقٍ", (h, n))
    res, err = await BK.place({**BM.contract_of(r), "ref": BM.ref("test", r["id"] + "-no", "out"), "side": "SELL", "qty": 1, "kind": "LMT", "lmt": round(max(float(r["est"]), .05), 2)})
    say(res is None and bool(err), "٧ج وبيعُ ما لا نملكه مرفوض", err or "قُبل!")
    if res is not None:
        await BK.cancel(BM.ref("test", r["id"] + "-no", "out"))


async def main(how: str) -> None:
    global LOCK
    LOCK = asyncio.Lock()
    MS.against = lambda *a, **k: False                             # الامتحانُ للأوامر: لا يقطعه انقلابُ الجهة
    now, s = T._now(), (await BK.snapshot())[0] or {}
    clock = T.us_clock(now)
    if not say(s.get("paper") is True and str(s.get("account") or "").startswith("DU"), "متّصلٌ بالحساب التجريبيّ"):
        return
    if not say(clock and clock[0] + timedelta(minutes=15) <= now <= clock[1] - timedelta(minutes=25), "السوقُ مفتوح وفي الوقت متّسع"):
        return
    if not say(not HU._live_rows(DY.load()), "ولا صفقةَ يوميّةً مفتوحة"):
        return
    r = await choose()
    if not say(r, "عقدٌ كالذي يشتريه صقر", "" if r else "لا عقدَ يسع اثنين الآن"):
        return
    was = await own(r)
    D["rows"].append(r)
    if how == "with":
        DY.joined = lambda: True
    try:
        if how == "with":
            await lapse(r)
        await trade(r, how)
    finally:
        await close(r, was)
        if how == "with":
            DY.prove(not fail, T._now())


if __name__ == "__main__":
    mode = (sys.argv[1] if len(sys.argv) > 1 else "day").strip()
    if mode not in ("day", "trail", "with"):
        print("✘ وضعٌ غيرُ مقبول — day أو trail أو with")
        sys.exit(2)
    asyncio.run(main(mode))
    print("\nالنتيجة: " + ("✘ لم يجتز" if fail else "✔ اجتاز"))
    sys.exit(fail)

#!/usr/bin/env python3
"""‏D1070 — امتحانُ أوامر الحساب التجريبيّ قبل أن يرسل صقر أمراً (بوّابةُ التنفيذ في ‏docs/IBKR_LIVE_PLAN.md).

  place : أمرُ شراءٍ لا يُنفَّذ (عقدُ بيعٍ بعيدٌ عن السعر بسعر 0.01$)، ثمّ إعادتُه بالعلامة نفسها (لا أمرَ ثانٍ)، ثمّ إلغاؤه،
          ومعه أوامرُ يجب أن يرفضها الوسيط — يعمل والسوقُ مغلق.
  stop  : ‏D1102 زرُّ الإيقاف — أمرُ شراءِ سهمٍ لا يُنفَّذ (بعشر السعر)، ثمّ «إيقاف» أوامر صقر كما يضغطه المالك: يُلغى الأمرُ عند IBKR ولا يُرسل
          غيرُه، ثمّ تُعاد كما كانت — يعمل والسوقُ مغلق.
  exits : والسوقُ مفتوح — شراءُ عقدٍ رخيص (0.05–0.30$)، ثمّ أمرا الخروج المودَعان بإلغاءٍ متبادل (الهدفُ ×4، والبيعُ عند 15:45 بتوقيت
          نيويورك)، ثمّ يُلغيان ويُباع العقدُ بسعر الطلب — ليُعرف أنّ IBKR تقبلهما على عقود الخيارات قبل أن يعتمد عليهما صقر.
  idx   : ‏D1130 العقدُ اليوميّ — أمرُ شراءِ عقد الجلسة القادمة على ‏XSPBW بطريق صقر نفسِه (‏saqr_range.order) بسنتٍ لا يُنفَّذ، ثمّ إعادتُه بعلامته،
          ثمّ إلغاؤه: أتقبله IBKR على هذا الحساب؟ — يعمل قبل الجلسة، فيُعرف الجوابُ قبل دقائق الشراء.

  next  : ‏H121 هل لعقد الغد بائعٌ في جلسة اليوم؟ — ثلاثةُ أوامر شراءٍ حقيقيّة بعقدٍ واحد وحدٍّ 0.97$: عقدُ اليوم (مقارنةٌ: عرضُه ظاهر)
          وعقدان لأجل الغد. ما نُفّذ يُطبع سعرُه ووقتُه، وما لم يُنفَّذ يبقى إلى الإغلاق — فوقتُ تنفيذه هو وقتُ ظهور السوق. وإعادتُه
          تقرأ ما جرى ولا تُرسل أمراً ثانياً.

  spread: ‏D1137 عقدا XSP في أمرٍ واحد — أمرٌ حقيقيٌّ واحدٌ لأجل اليوم بطريق صقر (‏saqr_spread.order): أيُنفَّذ، وبكم، وكم عمولتُه، وكيف تقول IBKR تنفيذَه ومركزَه.
          ولأجل اليوم وحده فيُحسم بعد ساعات ولا يلتقي بأوامر الامتحان الليليّ. وتشغيلُه ثانيةً في اليوم نفسِه يقرأ ما جرى ولا يُرسل أمراً ثانياً.

  climb : ‏D1178 أمرُ العقدين المتدرّج — بسنتٍ يرتفع إلى أربعةٍ فلا يُنفَّذ، والسوقُ مغلق: أتقبل IBKR أن يُرفع سعرُ الأمر نفسِه، ثمّ أن يُرفع إلى حدٍّ أعلى
          بعلامته، ثمّ أن يُلغى؟ — فيُعرف الجوابُ قبل دقائق الشراء.

للحساب التجريبيّ وحده (الوسيطُ يرفض غيرَه)، وكلُّ أمرٍ بعلامة ‏saqr:test. يطبع ✔ أو ✘ لكلّ خطوة.
    python /app/scripts/ops/ibkr_order_test.py place|stop|exits|idx|next|spread|climb
"""
import asyncio
import sys
import time
from datetime import datetime, timedelta, timezone

sys.path.insert(0, "/app")
from app.services import broker_ibkr as BK              # noqa: E402
from app.services.options_chain import chain           # noqa: E402

fail = 0


def say(ok: bool, label: str, detail: str = "") -> None:
    global fail
    if not ok:
        fail = 1
    print(f"{'✔' if ok else '✘'} {label}{' — ' + detail if detail else ''}")


async def snap() -> dict:
    s, err = await BK.snapshot()
    return s or {}


async def status_of(ref: str) -> str | None:
    s = await snap()
    for o in (s.get("orders") or []) + (s.get("history") or []):
        if o.get("ref") == ref:
            return o.get("status")
    return None


async def filled_px(ref: str) -> float | None:
    s = await snap()
    xs = [f for f in s.get("fills") or [] if f.get("ref") == ref]
    return xs[-1].get("px") if xs else None


async def pick(sym: str, min_dte: int, ask_lo: float | None = None, ask_hi: float | None = None, far: bool = False):
    ch = await chain(sym)
    exps = [e for e in (ch or {}).get("expirations") or [] if e["dte"] >= min_dte]
    if not exps:
        return None
    e = exps[0]
    ch2 = await chain(sym, e["t"])
    px = (ch2 or {}).get("price")
    puts = (ch2 or {}).get("puts") or []
    if far:
        rows = [r for r in puts if r.get("strike") and px and r["strike"] <= px * 0.85]
        r = rows[-1] if rows else None
    else:
        rows = [r for r in puts if r.get("ask") and r.get("bid") and ask_lo <= r["ask"] <= ask_hi]
        r = max(rows, key=lambda r: r["strike"]) if rows else None
    if not r:
        return None
    return {"sym": sym, "expiry": e["date"].replace("-", ""), "strike": r["strike"], "right": "P", "ask": r.get("ask"), "bid": r.get("bid")}


async def place_test() -> None:
    v = await BK.view()
    say(bool(v.get("connected")) and str((v.get("snapshot") or {}).get("account") or "").startswith("DU"), "متّصلٌ بالحساب التجريبيّ")
    if not v.get("connected"):
        return
    k = await pick("SPY", 3, far=True)
    say(k is not None, "عقدُ الامتحان", f"SPY {k['strike']} بيع · {k['expiry']}" if k else "لا عقد")
    if not k:
        return
    ref = f"saqr:test:{int(time.time())}:test"
    o = {"ref": ref, "sym": k["sym"], "expiry": k["expiry"], "strike": k["strike"], "right": "P", "side": "BUY", "qty": 1, "kind": "LMT", "lmt": 0.01}
    r1, e1 = await BK.place(o)
    say(r1 is not None and r1.get("again") is False, "أمرُ شراءٍ بسعر 0.01$ قُبل", f"{(r1 or {}).get('status')} · {e1 or ''}")
    r2, e2 = await BK.place(o)
    say(r2 is not None and r2.get("again") is True and r2.get("id") == (r1 or {}).get("id"), "العلامةُ نفسُها لا تُنشئ أمراً ثانياً",
        f"{(r2 or {}).get('id')} = {(r1 or {}).get('id')}")
    await asyncio.sleep(3)
    st = await status_of(ref)
    say(st in ("PreSubmitted", "Submitted", "PendingSubmit"), "الأمرُ ظاهرٌ عند IBKR بانتظار التنفيذ", str(st))
    for bad, why in (({**o, "ref": "manual:1:x:in"}, "علامةٌ بغير صقر"), ({**o, "ref": ref[:-4] + "in", "qty": 7}, "كميّةٌ فوق الحدّ"),
                     ({**o, "ref": ref[:-4] + "in", "lmt": 30.0}, "مبلغٌ فوق الحدّ"),
                     ({**o, "ref": ref[:-4] + "out", "side": "SELL"}, "بيعٌ على المكشوف")):
        r, e = await BK.place(bad)
        say(r is None and bool(e), f"الوسيطُ يرفض: {why}", e or "قُبل!")
    c, ce = await BK.cancel(ref)
    say(c is not None and (c.get("cancelled") or 0) >= 1, "الإلغاءُ ببادئة العلامة", f"{(c or {}).get('cancelled')} · {ce or ''}")
    await asyncio.sleep(3)
    st = await status_of(ref)
    say(st in ("Cancelled", "ApiCancelled", None), "الأمرُ أُلغي عند IBKR", str(st))
    rest = [x for x in (await snap()).get("orders") or [] if str(x.get("ref") or "").startswith("saqr:test")]
    say(not rest, "لا أمرَ امتحانٍ معلّقٌ بعده", str(len(rest)))


async def stop_test() -> None:
    from app.services import broker_mirror as BM
    from app.services import saqr_trader as T
    from app.services.live_quote import yahoo_quotes
    v = await BK.view()
    say(bool(v.get("connected")) and str((v.get("snapshot") or {}).get("account") or "").startswith("DU"), "متّصلٌ بالحساب التجريبيّ")
    st, now = T.load("us"), datetime.now(timezone.utc)
    c = T.us_clock(now)
    shut = c is None or now < c[0] - timedelta(hours=1) or now > c[1] + timedelta(hours=1, minutes=10)      # لا تكتب دورةُ صقر الدفترَ في هذه الساعات
    ready = shut and BM.channel(st, "BUY") == "broker" and not st.get("dip_q")
    say(ready, "السوقُ مغلق، وأوامرُ صقر مفعّلةٌ ولا أمرَ للمسار في المزاد")
    px = ((await yahoo_quotes(["TQQQ"])).get("TQQQ") or {}).get("regularMarketPrice")
    if not v.get("connected") or not ready or not px:
        say(bool(px), "سعرُ TQQQ")
        return
    ref, by = f"saqr:test:stop-{int(time.time())}:test", "امتحانُ زرّ الإيقاف"
    r, e = await BK.place({"sec": "STK", "sym": "TQQQ", "ref": ref, "side": "BUY", "qty": 1, "kind": "LMT", "lmt": round(px * 0.1, 2)})
    say(r is not None, "أمرُ شراءِ سهمٍ لا يُنفَّذ معلَّقٌ عند IBKR", f"{(r or {}).get('status')} · {e or ''}")
    try:
        done = await T.settings({"broker": False}, "us", by)
        await asyncio.sleep(4)
        st = T.load("us")
        now = await status_of(ref)
        rest = [x for x in (await snap()).get("orders") or [] if str(x.get("ref") or "").startswith("saqr:")]
        say(now in ("Cancelled", "ApiCancelled", None) and not rest, "«إيقاف» ألغى الأمرَ عند IBKR ولا أمرَ لصقر بعده", f"{now} · {done[-1:]}")
        say(BM.channel(st, "BUY") == "off", "ولا يُرسل صقر أمراً وهي موقوفة")
    finally:
        await T.settings({"broker": True}, "us", by)
    say(BM.channel(T.load("us"), "BUY") == "broker", "وأُعيدت كما كانت")


async def idx_test() -> None:
    from app.services import saqr_range as RG
    from app.services import saqr_trader as T
    from app.services.live_quote import yahoo_quotes
    from app.services.market_session import NY
    from app.services.saqr_rebound import _next_day
    v = await BK.view()
    say(bool(v.get("connected")) and str((v.get("snapshot") or {}).get("account") or "").startswith("DU"), "متّصلٌ بالحساب التجريبيّ")
    px = ((await yahoo_quotes(["^GSPC"])).get("^GSPC") or {}).get("regularMarketPrice")
    if not v.get("connected") or not px:
        say(bool(px), "سعرُ S&P 500")
        return
    exp = _next_day(T._now().astimezone(NY).date(), 1).isoformat()
    g = {"k": int(px / 10) - 2, "right": "C", "qty": 1, "cap": 0.01, "ref": f"saqr:test:idxtry-{int(time.time())}:test"}
    o = RG.order({"exp": exp}, g)
    r1, e1 = await BK.place(o)
    say(r1 is not None and r1.get("again") is False, f"أمرُ {RG.SYM} كول {g['k']} لجلسة {exp} بسعر 0.01$ قُبل", f"{(r1 or {}).get('status')} · {e1 or ''}")
    if r1 is None:
        return
    r2, _ = await BK.place(o)
    say(r2 is not None and r2.get("again") is True, "العلامةُ نفسُها لا تُنشئ أمراً ثانياً")
    await asyncio.sleep(5)
    st = await status_of(g["ref"])
    say(st in ("PreSubmitted", "Submitted", "PendingSubmit"), "الأمرُ ظاهرٌ عند IBKR بانتظار التنفيذ", str(st))
    c, ce = await BK.cancel(g["ref"])
    await asyncio.sleep(4)
    st = await status_of(g["ref"])
    say(c is not None and (c.get("cancelled") or 0) >= 1 and st in ("Cancelled", "ApiCancelled", None), "وأُلغي", f"{st} · {ce or ''}")


async def next_test() -> None:
    from app.services import saqr_range as RG
    from app.services import saqr_trader as T
    from app.services.live_quote import yahoo_quotes
    from app.services.market_session import NY
    from app.services.saqr_rebound import _next_day
    v = await BK.view()
    s = v.get("snapshot") or {}
    say(bool(v.get("connected")) and str(s.get("account") or "").startswith("DU"), "متّصلٌ بالحساب التجريبيّ")
    if not v.get("connected") or not str(s.get("account") or "").startswith("DU"):
        return
    ny = T._now().astimezone(NY)
    day, nxt = ny.date().isoformat(), _next_day(ny.date(), 1).isoformat()
    tag = f"saqr:test:next-{ny:%Y%m%d}"
    old = [x for x in (s.get("orders") or []) + (s.get("history") or []) if str(x.get("ref") or "").startswith(tag)]
    if not old:
        px = ((await yahoo_quotes(["^GSPC"])).get("^GSPC") or {}).get("regularMarketPrice")
        if not px or not 9 * 60 + 35 <= ny.hour * 60 + ny.minute <= 15 * 60 + 50:
            say(False, "سعرُ S&P 500 في الجلسة", f"{px} · {ny:%H:%M}")
            return
        k = int(px / 10)
        print(f"  S&P 500 عند {px:,.2f} · {ny:%H:%M} بتوقيت نيويورك")
        for name, exp, kk in (("today", day, k - 2), ("near", nxt, k + 2), ("far", nxt, k - 7)):
            r, e = await BK.place(RG.order({"exp": exp}, {"k": kk, "right": "C", "qty": 1, "cap": 0.97, "ref": f"{tag}-{name}:in"}))
            say(r is not None, f"أمرُ {kk}C لأجل {exp} بحدّ 0.97$ وصل", f"{(r or {}).get('status')} · {e or ''}")
    for i in range(1 if old else 9):                              # دقيقةٌ ونصفٌ لما له بائع
        await asyncio.sleep(2 if old else 10)
        s = await snap()
        got = [f for f in s.get("fills") or [] if str(f.get("ref") or "").startswith(tag)]
        if len(got) >= 3:
            break
    for f in got:
        print(f"  نُفّذ {f.get('strike'):g}{f.get('right')} لأجل {f.get('expiry')} بسعر {f.get('px')} · {f.get('t')} · العمولة {f.get('fee')}")
    done = {f.get("ref") for f in got}
    for o in (s.get("orders") or []) + (s.get("history") or []):
        if str(o.get("ref") or "").startswith(tag) and o.get("ref") not in done:
            print(f"  بلا تنفيذ: {o.get('ref')} · {o.get('status')} · {str(o.get('err') or o.get('msg') or '')[:120]}")
    say(any("-today:" in str(r) for r in done), "عقدُ اليوم نُفّذ (المقارنة)")
    say(any("-near:" in str(r) or "-far:" in str(r) for r in done), "ولعقد الغد بائعٌ في جلسة اليوم")


async def spread_test() -> None:
    from app.services import saqr_spread as SS
    from app.services import saqr_trader as T
    from app.services.live_quote import yahoo_quotes
    from app.services.market_session import NY
    s = await snap()
    say(str(s.get("account") or "").startswith("DU"), "متّصلٌ بالحساب التجريبيّ")
    if not str(s.get("account") or "").startswith("DU"):
        return
    ny = T._now().astimezone(NY)
    day, ref = ny.date().isoformat(), f"saqr:test:spr-{ny:%Y%m%d}:in"
    sent = [x for k in ("orders", "history", "fills") for x in s.get(k) or [] if x.get("ref") == ref]
    if not sent:
        px = ((await yahoo_quotes(["^GSPC"])).get("^GSPC") or {}).get("regularMarketPrice")
        if not px or not 9 * 60 + 35 <= ny.hour * 60 + ny.minute <= 15 * 60 + 50:
            say(False, "سعرُ S&P 500 في الجلسة", f"{px} · {ny:%H:%M}")
            return
        k = int(px / 10) - 1
        print(f"  S&P 500 عند {px:,.2f} · {ny:%H:%M} بتوقيت نيويورك")
        r, e = await BK.place(SS.order({"exp": day}, {"k": k, "qty": 1, "cap": 0.97, "ref": ref}))
        say(r is not None, f"أمرُ العقدين {k}/{k - SS.WIDE} لأجل {day} بكلفةٍ لا تجاوز 97$ وصل", f"{(r or {}).get('status')} · {e or ''}")
        if r is None:
            return
    got = []
    for _ in range(1 if sent else 6):
        await asyncio.sleep(2 if sent else 8)
        s = await snap()
        got = [f for f in s.get("fills") or [] if f.get("ref") == ref]
        if len(got) >= 3 and any(f.get("fee") for f in got):
            break
    for f in got:
        print(f"  نُفّذ {f.get('sec')} {f.get('side')} {f.get('strike') or ''}{f.get('right') or ''} لأجل {f.get('expiry')} · {f.get('qty')} بسعر {f.get('px')} · {f.get('t')} · العمولة {f.get('fee')}")
    for o in (s.get("orders") or []) + (s.get("history") or []):
        if o.get("ref") == ref:
            print(f"  الأمر: {o.get('sec')} · {o.get('status')} · حدُّه {o.get('lmt')} · نُفّذ {o.get('filled')} بمتوسّط {o.get('avg')}")
    ks = [f["strike"] for f in got if f.get("side") == "SLD" and f.get("strike")] or [f["strike"] for f in got if f.get("strike")]
    x = SS.filled(s, ref, max(ks)) if ks else None
    say(x is not None, "قُرئ تنفيذُ العقدين كما يقرؤه صقر", f"العدد {x[0]} · الكلفة {x[1] * 100:.2f}$ · العمولة {x[2]}$" if x else "لم يُنفَّذ بعد")
    if x:
        say(max(ks) in SS.inside(s, day, [max(ks)]), "والعقدان في الحساب", str(SS.held(s, day)))


async def climb_test() -> None:
    from app.services import saqr_spread as SS
    from app.services import saqr_trader as T
    from app.services.live_quote import yahoo_quotes
    from app.services.market_session import NY
    from app.services.saqr_rebound import _next_day
    s, now = await snap(), T._now()
    c = T.us_clock(now)
    shut = c is None or now < c[0] - timedelta(hours=1) or now > c[1] + timedelta(hours=1)
    px = ((await yahoo_quotes(["^GSPC"])).get("^GSPC") or {}).get("regularMarketPrice")
    say(str(s.get("account") or "").startswith("DU") and shut and bool(px), "متّصلٌ بالحساب التجريبيّ والسوقُ مغلق", f"S&P 500 {px}")
    if fail:
        return
    exp, k, ref = _next_day(_next_day(now.astimezone(NY).date(), 1), 1).isoformat(), int(px / 10) - 1, f"saqr:test:climb-{int(time.time())}:test"
    o = SS.order({"exp": exp}, {"k": k, "w": 1, "qty": 1, "cap": 0.04, "ref": ref, "climb": {"start": 0.01, "secs": 45}})
    r, e = await BK.place(o)
    say(r is not None, f"أمرُ العقدين {k}/{k - 1} لأجل {exp} من سنتٍ إلى أربعةٍ وصل", f"{(r or {}).get('status')} · {e or ''}")
    if r is None:
        return

    async def seen():
        xs = [x for x in (await snap()).get("orders") or [] if x.get("ref") == ref]
        return [(x.get("id"), x.get("status"), round(1 + float(x["lmt"]), 2) if x.get("lmt") is not None else None) for x in xs]
    path = []
    for _ in range(8):
        path += [x for x in await seen() if x not in path]
        await asyncio.sleep(7)
    print("  " + " · ".join(f"{st} {p}" for _, st, p in path))
    up = [p for _, _, p in path]
    say(len({i for i, _, _ in path}) == 1 and up[-1:] == [0.04] and up == sorted(up) and len(up) >= 3, "رُفع سعرُ الأمر نفسِه إلى حدّه عند IBKR ولا أمرَ ثانياً", str(up))
    r2, e2 = await BK.place({**SS.order({"exp": exp}, {"k": k, "w": 1, "qty": 1, "cap": 0.05, "ref": ref})})
    await asyncio.sleep(4)
    last = await seen()
    say(bool(r2 and r2.get("again")) and [p for _, _, p in last] == [0.05], "والعلامةُ نفسُها بحدٍّ أعلى ترفعه ولا تُنشئ أمراً", f"{last} · {e2 or ''}")
    await BK.cancel(ref)
    await asyncio.sleep(4)
    st = await status_of(ref)
    say(st in ("Cancelled", "ApiCancelled", None), "ثمّ أُلغي عند IBKR", str(st))


async def exits_test() -> None:
    from app.services.market_session import NY
    ny = datetime.now(NY)
    if not (9 * 60 + 45 <= ny.hour * 60 + ny.minute <= 15 * 60 + 15) or ny.weekday() > 4:
        say(False, "امتحانُ الخروج والسوقُ مفتوح وحده (9:45–15:15 بتوقيت نيويورك)", ny.strftime("%a %H:%M"))
        return
    k = await pick("SPY", 0, 0.05, 0.30)
    say(k is not None, "عقدٌ رخيصٌ للامتحان", f"SPY {k['strike']} بيع · {k['expiry']} · العرض {k['ask']}" if k else "لا عقد")
    if not k:
        return
    base = f"saqr:test:{int(time.time())}"
    c = {x: k[x] for x in ("sym", "expiry", "strike", "right")}
    r, e = await BK.place({**c, "ref": base + ":in", "side": "BUY", "qty": 1, "kind": "LMT", "lmt": round(k["ask"] + 0.01, 2)})
    say(r is not None, "شراءُ عقدٍ واحد", e or (r or {}).get("status", ""))
    fp = None
    for _ in range(12):
        await asyncio.sleep(5)
        fp = await filled_px(base + ":in")
        if fp:
            break
    say(fp is not None, "نُفّذ الشراء", f"{fp}")
    if not fp:
        await BK.cancel(base + ":in")
        return
    gat = ny.strftime("%Y%m%d") + " 15:45:00 US/Eastern"
    t1, e1 = await BK.place({**c, "ref": base + ":tp", "side": "SELL", "qty": 1, "kind": "LMT", "lmt": round(min(fp * 4, 100), 2), "oca": base + ":x"})
    t2, e2 = await BK.place({**c, "ref": base + ":tx", "side": "SELL", "qty": 1, "kind": "MKT", "gat": gat, "oca": base + ":x"})
    await asyncio.sleep(5)
    s1, s2 = await status_of(base + ":tp"), await status_of(base + ":tx")
    say(t1 is not None and s1 in ("PreSubmitted", "Submitted"), "أمرُ الهدف ×4 مودَعٌ عند IBKR", f"{s1} · {e1 or ''}")
    say(t2 is not None and s2 in ("PreSubmitted", "Submitted"), "أمرُ البيع عند 15:45 مودَعٌ عند IBKR (مؤجَّلٌ بإلغاءٍ متبادل)", f"{s2} · {e2 or ''}")
    await BK.cancel(base + ":tp")
    await BK.cancel(base + ":tx")
    await asyncio.sleep(3)
    bid = None
    ch = await chain("SPY")
    for e_ in (ch or {}).get("expirations") or []:
        if e_["date"].replace("-", "") == k["expiry"]:
            ch2 = await chain("SPY", e_["t"])
            row = next((x for x in (ch2 or {}).get("puts") or [] if x.get("strike") == k["strike"]), None)
            bid = (row or {}).get("bid")
    lmt = round(max((bid or 0.01) - 0.01, 0.01), 2)
    o, oe = await BK.place({**c, "ref": base + ":out", "side": "SELL", "qty": 1, "kind": "LMT", "lmt": lmt})
    sp = None
    for _ in range(12):
        await asyncio.sleep(5)
        sp = await filled_px(base + ":out")
        if sp:
            break
    say(sp is not None, "بِيع العقدُ بعد الامتحان", f"{fp} ⇐ {sp}" if sp else (oe or "لم يُنفَّذ — يُراجَع في تبويب «الوسيط»"))


mode = (sys.argv[1] if len(sys.argv) > 1 else "place").strip()
TESTS = {"place": place_test, "stop": stop_test, "exits": exits_test, "idx": idx_test, "next": next_test, "spread": spread_test, "climb": climb_test}
if mode not in TESTS:
    print("✘ وضعٌ غيرُ مقبول — place أو stop أو exits أو idx أو next أو spread أو climb")
    sys.exit(2)
asyncio.run(TESTS[mode]())
print("\nالنتيجة: " + ("✘ لم يجتز" if fail else "✔ اجتاز"))
sys.exit(fail)

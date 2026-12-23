#!/usr/bin/env python3
"""كاشفُ التسليم للقراءة وحدها (‏D1098 · D1100): مسارُ الارتداد وحدَه يعمل، وقراءةُ المؤشّرين تصل من الخادم، والوسيطُ يعرف أمرَ الأسهم ويرفض
ما سوى الصندوقين، ومهمّةُ المزاد مجدولة، وعدّادُ امتحان التنفيذ. لا يكتب شيئاً، ولا يطبع رقماً من الحساب."""
import asyncio
import sys
from datetime import datetime, timezone

sys.path.insert(0, "/app")
from app.services import broker_drill as BD        # noqa: E402
from app.services import broker_ibkr as BK         # noqa: E402
from app.services import saqr_rebound as RB        # noqa: E402
from app.services import saqr_trader as T          # noqa: E402

BAD = []


def say(ok, text):
    print(("✔ " if ok else "✘ ") + text)
    if not ok:
        BAD.append(text)


async def main():
    now = datetime.now(timezone.utc)
    st = T.load("us")
    s = T.cfg(st)
    on = [k for k in T.PATHS if s.get(k)]
    say("dip" in on and "rng" in on and not s.get("auto"), f"المساراتُ العاملة: {on} · الصيدُ المعتاد: {'يعمل' if s.get('auto') else 'موقوف'}")
    say(s.get("broker", True) is not False, "أوامرُ صقر إلى IBKR مفعّلة")
    d, err = await RB.read(now)
    if d is None:
        say(False, f"قراءةُ المؤشّرين: {err}")
    else:
        for i, x in d.items():
            v = RB._show(x)
            say(v["px"] is not None and len(x["closes"]) >= RB.SMA_N + 50,
                f"{i}: {len(x['closes'])} إغلاقاً حتى {x['dates'][-1]} · {v['px']} والمتوسّط {v['avg']} · RSI(2) {v['rsi']} · يشتري عند {v['buy_at']} فأدنى · {x['fund']} {v['fund_px']}")
        print("  " + RB._waits(d, None))
    h = await BK.health()
    say(bool(h.get("connected")) and h.get("paper") is True, f"الوسيط: {'متّصل' if h.get('connected') else 'غير متّصل'}" + (f" ({h.get('err')})" if h.get("err") else ""))
    # سهمٌ من غير الصندوقين: يرفضه الوسيطُ نفسُه قبل أن يصل إلى IBKR — وبه يُعرف أنّ الوسيطَ الجديد هو العامل
    res, why = await BK.place({"sec": "STK", "sym": "AAPL", "ref": "saqr:test:deliver-d1098:test", "side": "BUY", "qty": 1, "kind": "LOC", "lmt": 1.0})
    say(res is None and why == "السهمُ ليس من صندوقَي المسار", f"سهمٌ من غير الصندوقين: {why}")
    from app.scheduler import scheduler as S
    say(callable(getattr(S, "job_saqr_auction", None)), "مهمّةُ دقائق المزاد في المجدول")
    c = T.us_clock(now)
    print("  السوق الآن:", "مفتوح" if c and c[0] <= now < c[1] else "مغلق")
    v = BD.view() or {}
    print(f"  امتحانُ التنفيذ: {v.get('clean')} من {v.get('need')}" + (" — اكتمل" if v.get("done") else "") + (f" · {v['why']}" if v.get("why") else ""))
    say_ = {"retry": "لم يصل بعد", "sent": "في المزاد", "done": "نُفّذ", "missed": "لم يُنفَّذ"}
    for x in BD.load()["rows"][-6:]:
        print(f"    {x['date']} · {'شراء' if x['side'] == 'BUY' else 'بيع'} {x['qty']} {x['fund']} بحدّ {x['lmt']}: {say_.get(x['state'], x['state'])}"
              + (f" بسعر {x['px']} والإغلاقُ الرسميّ {x.get('official')} وعمولة {x.get('fee')}" if x["state"] == "done" else "") + (f" ({x['err']})" if x.get("err") else ""))
    q = st.get("dip_q")
    print("  أمرُ المسار:", f"{q['side']} {q['qty']} {q['fund']} بحدّ {q['lmt']}" if q else "لا أمر", "· قرارُ اليوم:", (st.get("dip_meta") or {}).get("why"))
    print("✘ " + " · ".join(BAD) if BAD else "✔ التسليمُ سليم")
    return 1 if BAD else 0


sys.exit(asyncio.run(main()))

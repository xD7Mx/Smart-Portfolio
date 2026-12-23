#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها: أوامرُ امتحان التنفيذ في مزاد الإغلاق كما سجّلها التطبيق (السعرُ والإغلاقُ الرسميُّ والعمولة)، وقرارُ اليوم في مسارَي الارتداد
والنطاق، وحالُ محفظة التجارب إن بدأت. لا يكتب شيئاً ولا يُرسل أمراً، ويمتنع عن أيّ رقمٍ متى كانت البوّابةُ على غير الحساب التجريبيّ."""
import asyncio
import sys

sys.path.insert(0, "/app")
from app.services import broker_drill as BD        # noqa: E402
from app.services import broker_drill_idx as BX    # noqa: E402
from app.services import broker_hunt as HU         # noqa: E402
from app.services import broker_ibkr as BK         # noqa: E402
from app.services import saqr_trader as T          # noqa: E402

NIGHT = {"retry": "لم يصل بعد", "sent": "في السوق", "held": "نُفّذ وبانتظار الحسم", "done": "حُسم", "missed": "لم يُشترَ", "lost": "ليس في الحساب"}
STATE = {"retry": "لم يصل بعد", "sent": "في المزاد", "done": "نُفّذ", "missed": "لم يُنفَّذ"}


async def main():
    h = await BK.health()
    if h.get("paper") is not True:
        print("البوّابةُ ليست على الحساب التجريبيّ أو لا اتّصال — لا يُقرأ رقم")
        return
    v = BD.view() or {}
    print(f"امتحانُ التنفيذ: {v.get('clean')} من {v.get('need')}", "· " + v["why"] if v.get("why") else "")
    for x in BD.load()["rows"][-4:]:
        print(f"  {x['date']} · {'شراء' if x['side'] == 'BUY' else 'بيع'} {x['qty']} {x['fund']} بحدّ {x['lmt']}: {STATE.get(x['state'], x['state'])}"
              + (f" بسعر {x['px']} · الإغلاقُ الرسميّ {x.get('official')} · العمولة {x.get('fee')}$" if x["state"] == "done" else "") + (f" ({x['err']})" if x.get("err") else ""))
    d = BX.load()                                                 # ‏D1130 · ‏D1137: أوامرُ ليلة القوّة، كلٌّ بعقديه
    print(f"امتحانُ العقد اليوميّ: {d['clean']} من {BX.NEED}" + (" · اكتمل" if d["done"] else ""), "· " + d["why"] if d["why"] else "")
    for x in d["rows"][-10:]:
        print(f"  {x['date']} · عند {x['k'] * 10:,.0f} فأعلى لجلسة {x['exp']} بحدّ {x['cap']} (حدُّ المسار {x.get('rule')}): {NIGHT.get(x['state'], x['state'])}" + (f" · الثمن {x['px']} · العمولة {x.get('fee')}$" if x.get("px") else "") + (f" · عرضُ السوق {x['bid']}–{x['ask']}" if x.get("ask") is not None else "") + f" · S&P {x.get('spx')} · VIX1D {x.get('vol')}"
              + (f" · العرضُ وقتَها {x.get('ask')} والطلبُ {x.get('bid')}" if x.get("ask") else "") + (f" · الإغلاقُ الرسميّ {x['official']} · دفع {x['paid']}$ · الربح {x['pl']}$" if x["state"] == "done" else "") + (f" ({x['err']})" if x.get("err") else ""))
    w = HU.view() or {}                                            # ‏D1131: صيدُ العقود الرخيصة
    print(f"صيدُ العقود الرخيصة: رابحة {w.get('wins')} من {w.get('n')} · {w.get('pl')}$")
    for x in HU.load()["rows"][-6:]:
        b = x["bk"]
        print(f"  {x['date']} {x['at'][11:16]}Z · {x['symbol']} {x['type']} {x['strike']} إلى {x['expiry']} · عرضُ التنبيه {x['alert']} بمال {x['prem']:,.0f}$: {b['state']}" + (f" · الثمن {b['fill_px']} · العمولة {b.get('fee_in')}$" if b.get("fill_px") else "")
              + (f" · بِيع بـ{b['exit_px']} · الربح {b['pl']}$" if b["state"] == "closed" else "") + (f" ({b.get('err') or b.get('why')})" if b.get("err") or b.get("why") else ""))
    for book in ("us", "lab"):
        if book == "lab" and not getattr(T, "has_lab", lambda: False)():
            print("محفظةُ التجارب: لم تبدأ بعد")
            continue
        st = T.load(book)
        c = T.cfg(st)
        print(f"المحفظة {book}: يعمل {[k for k in ('dip', 'rng', 'fwd', 'gap', 'day', 'trend', 'vol') if c.get(k)]} · مراكز {len(st.get('positions') or [])} · مغلقة {len(st.get('closed') or [])}"
              + (f" · البداية {st.get('capital')}$ · النقد {st.get('cash')}$" if book == "lab" else ""))
        for k, nm in (("dip_meta", "الارتداد"), ("rng_meta", "النطاق")):
            m = st.get(k) or {}
            nx = m.get("next") or {}
            print(f"  {nm} ({m.get('date')}):", m.get("why") or "لا قرارَ مسجَّلاً", "· التالي:", nx.get("why") or nx or "—")


asyncio.run(main())

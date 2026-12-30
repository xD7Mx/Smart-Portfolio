#!/usr/bin/env python3
"""كاشفُ المضاربة اليومية (‏D1232) — قراءةٌ فقط، لا يرسل أمراً ولا يكتب.

    docker exec sp_backend python /app/scripts/audit/day_d1232_probe.py

  ١ جهةُ السوق: كم قراءةً في يومها، ومتى اتّفقت وثبتت وتبدّلت، وما أكمل إليه السوقُ بعدها
  ٢ صفقاتُ اليوم عند IBKR: الحدُّ والتنفيذُ وأعلى ما بلغ وسببُ الخروج والنتيجة
  ٣ محفظةُ صقر أمامها: السعرُ والعمولةُ والنتيجةُ نفسُها
  ٤ والسوقُ مفتوح: قراءةُ هذه اللحظة، وما كان سيُختار في كلّ جهةٍ بالرصيد
"""
import asyncio
import os
import sys
import tempfile
from collections import Counter
from datetime import date, datetime

sys.path.insert(0, "/app")
os.environ.setdefault("LASTGOOD_PATH", os.path.join(tempfile.mkdtemp(), "lastgood.json"))
from app.services import market_side as MS  # noqa: E402
from app.services import plan_gate as PG  # noqa: E402
from app.services import saqr_day as DY  # noqa: E402
from app.services import saqr_trader as T  # noqa: E402
from app.services.saqr_range import _today  # noqa: E402
from app.services.saqr_rebound import _next_day  # noqa: E402

now, AR = T._now(), {"call": "شراء", "put": "بيع", None: "لا جهة"}
d, st, m = DY.load(), T.load("us"), MS.load()
R = m["rows"]
print("١ البوّابة", "مفتوحة" if PG.allowed(DY.KEY) else "مغلقة", "· المسار", bool(T.cfg(st).get("fwd")), "· صقر", "يعمل" if st.get("on") else "موقوف", "· عددُ العقود", T.cfg(st).get("lots") or "تلقائي", "· المخاطر", {k: T.cfg(st).get(k) for k in ("size", *DY.AUTO)}, DY.rule(st), "· يوم القراءات", m["date"] or "—", "· عددُها", len(R), "· من", R[0][0] if R else "—", "إلى", R[-1][0] if R else "—")
if R:
    print("   اتّفقت في", sum(bool(r[5]) for r in R), "قراءة:", dict(Counter(AR[r[5]] for r in R)), "· الآن", MS.word(m), "منذ", m["since"])
    last, say = None, []
    for i, r in enumerate(R):                                          # متى كان سيُشترى: أوّلُ ثباتٍ بعد 10:30، ثمّ كلُّ تبدّل
        got = MS.steady([x for x in R[:i + 1] if x[0] >= DY.FROM]) if DY.FROM <= r[0] <= DY.TO else None
        if got and got[0] != last:
            last = got[0]
            say.append(f"{r[0]} {AR[last]} ({r[1]} من {r[2]} شركةً فوق افتتاحها · SPY {r[3]:+d} · QQQ {r[4]:+d})")
    print("   أوقاتُ الشراء الممكنة:", " · ".join(say) or "لم تثبت جهةٌ في وقت الشراء")
    print("   كلَّ ربع ساعة:", " ".join(f"{r[0]}={r[1]}/{r[2]},{r[3]:+d},{r[4]:+d}" for r in R if r[0][3:] in ("00", "15", "30", "45")))
print("   آخرُ سببٍ لعدم الشراء:", d.get("at"), d["why"] or "—", "· المانعُ الآن:", DY.why_not(d, st, now, T.us_clock(now)) or "لا مانع")
for r in d["rows"][-8:]:
    b, c = r["bk"], next((x for x in st["closed"] if x.get("day") == r["id"]), None) or next((x for x in st["positions"] if x.get("day") == r["id"]), None)
    print("٢", r["id"], AR[r["type"]], f"{r['strike']:g}", r["expiry"], r["from"], "منذ", r["since"], "·", b["state"], "عدد", b.get("fill_qty") or r["qty"], f"(طُلب {r['want']})" if r.get("want") else "(تلقائي)", "حدّ", r["ask"], "محسوب", r["est"], "نُفّذ", b.get("fill_px"), "أعلى", b.get("hi"), "محفوظ", b.get("lock"), "لدى الوسيط", b.get("rest"), "خرج", b.get("exit_px"), b.get("out"), "نتيجة", b.get("pl"), b.get("err") or "")
    if b.get("fill_px"):
        same = c and c.get("entry_px") == b["fill_px"] and (b["state"] != "closed" or (c.get("exit_px") == b["exit_px"] and abs(c["pl"] - b["pl"]) < .011))
        print("٣  محفظةُ صقر:", "مطابقة ✔" if same else "غيرُ مطابقة ✘" if c else "لم تُكتب ✘", c and {k: c.get(k) for k in ("entry_px", "exit_px", "pl", "reason")})
print(f"٣ رصيدُ محفظة صقر {T.equity(st):.2f} · بدأت {st['started'][:16]} برأس مال {st['capital']:.2f} · مفتوحة {len(st['positions'])} · مغلقة {len(st['closed'])} · للصفقة {DY.money(st, now):.2f}")
print("٣ نسبةُ الفوز أمام كلّ مسارٍ في «الإعدادات» من صفقاته المنفَّذة (‏D1259):", " · ".join(f"{k} {round(100 * v['wins'] / v['n'])}٪ ({v['wins']} من {v['n']}، متوسّط {v['avg']:+.1f}٪ منذ {v['since']})" for k, v in T.path_record(st).items()) or "لا صفقات")


async def look():
    clock = T.us_clock(now)
    if not clock or not clock[0] <= now < clock[1]:
        print("٤ السوقُ مغلق.")
        return
    got = await MS.read(now)
    print("٤ قراءةُ هذه اللحظة:", got[0] if got else "لم تكتمل (قبل أوّل نصف ساعةٍ أو لم يصل السعر)")
    day = _today(now)
    for side in ("call", "put"):
        c, seen = await DY.pick(side, day, _next_day(date.fromisoformat(day), 1).isoformat(), DY.money(st, now), T.cfg(st).get("lots") or 1)
        print("  ", AR[side], "· من الراصد", len(DY.listed(side, day, _next_day(date.fromisoformat(day), 1).isoformat())), "·", c and {k: c.get(k) for k in ("symbol", "strike", "expiry", "px", "lmt", "n", "wide", "delta", "from")} or ("لا عقدَ يناسب" if seen else "لم تصل الأسعار"))
asyncio.run(look())
print("قُرئ", datetime.now().strftime("%H:%M:%S"))

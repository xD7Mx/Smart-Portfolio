#!/usr/bin/env python3
"""كاشفُ تسليم D862–D865 على الخادم — قارئٌ فقط، لا يكتب في قاعدة ولا مخبّأ ولا قرص.

    docker exec sp_backend python /app/scripts/audit/deliver_d865_probe.py

  ١ ‏D863: رسمُ تاسي لتقارير المحفظة من شموع تاسي الحقيقية — لليوم ولآخر التقارير المحفوظة بيوم إنشائها.
  ٢ ‏D855: مصدرا نتائج الأرباح — «ناسداك» للأمريكيّ و«تداول» المخزَّنة للسعوديّ — يصلان ويُلوّنان.
  ٣ ‏D862 · D864 · D865: الواجهةُ والورقةُ المنشورتان تحملان التعديلات (علاماتٌ تبقى بعد التصغير).
"""
import asyncio
import os
import re
import sys
import time
import urllib.request

for _p in ("/app", "backend", "."):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from app.services import cache                                   # noqa: E402

cache.set = lambda *a, **k: None                                 # قارئٌ فقط: لا يُخبّأ شيءٌ من هنا
bad = 0


def say(ok, label, det=""):
    global bad
    bad += not ok
    print(f"{'✔' if ok else '✘'} {label}" + (f" — {det}" if det else ""))


async def main():
    from app.api.v1.endpoints import reports as R
    from app.services import earnings_results as ER
    from datetime import date
    t = time.time()
    today = date.today().isoformat()
    out = await R.tasi_chart(today)
    svg = (out or {}).get("svg") or ""
    say(bool(svg) and all(k in svg for k in ("EMA 20", "EMA 50", "Stoch RSI")),
        "١ رسمُ تاسي لتقارير المحفظة من الشموع الحقيقية (رسمُ قسم الأبحاث)",
        f"آخرُ شمعة {(out or {}).get('asof', '—')} · {len(svg)//1024} ك.ب · {time.time() - t:.1f}ث")
    m = re.search(r"C ([\d,\.]+) ([+\-][\d,\.]+) \(([+\-][\d\.]+)%\)", svg)
    if m:
        print(f"   إغلاقُ آخر شمعة {m.group(1)} · التغيّر {m.group(2)} ({m.group(3)}%)")
    try:
        from sqlalchemy import select
        from app.core.database import AsyncSessionLocal
        from app.models.market import Report
        async with AsyncSessionLocal() as db:
            rows = (await db.execute(select(Report).order_by(Report.generated_at.desc()).limit(4))).scalars().all()
        for r in rows:
            day = R._riyadh_day(r.generated_at)
            c = await R.tasi_chart(day)
            say(bool(c and c.get("svg")), f"١ب تقريرُ «{r.report_period}»", f"أُنشئ {day} · تاسي حتى {(c or {}).get('asof', '—')}")
        if not rows:
            print("   لا تقاريرَ محفوظة بعد")
    except Exception as e:                                         # noqa: BLE001
        say(False, "١ب قراءةُ التقارير المحفوظة", type(e).__name__)

    for sym in ("AAPL", "NVDA"):
        t = time.time()
        rows = await ER.us(sym)
        say(bool(rows), f"٢ نتائجُ أرباح {sym} من «ناسداك»",
            (" · ".join(f"{x['d']} {x['tone'] or '—'} ({x['sur']:+.1f}٪)" if x.get("sur") is not None else f"{x['d']} —" for x in (rows or [])[:4])
             or "لا صفوف") + f" · {time.time() - t:.1f}ث")
    for code in ("2222", "1120"):
        rows = ER.sa(code)
        say(rows is not None, f"٢ نتائجُ «تداول» المخزَّنة لـ{code}",
            " · ".join(f"{x['d']} {x['tone']}" for x in (rows or [])[-3:]) or "لا نتائجَ مخزَّنة")


asyncio.run(main())

# ٣ الواجهةُ المنشورة
MARKS = (("بطاقةُ الأحداث عند الضغط (D865)", "pc-evpop"), ("برتقاليُّ التجزئة (D864)", "--ev-orange"),
         ("رسمُ تاسي في تقرير المحفظة (D863)", "report-tasi-chart"))


def get(u, t=10):
    return urllib.request.urlopen(u, timeout=t).read().decode("utf-8", "replace")


base = html = None
for u in (*filter(None, [os.environ.get("SP_FRONT_URL")]), "http://sp_frontend:3000/", "http://frontend:3000/", "http://sp_nginx/"):
    try:
        html, base = get(u, 8), u.rstrip("/")
        break
    except Exception:                                              # noqa: BLE001
        continue
if not base:
    say(False, "٣ الوصولُ إلى الواجهة من داخل الخادم")
else:
    todo, seen, text = re.findall(r'/assets/[\w\-.]+\.(?:js|css)', html), set(), ""
    while todo and len(seen) < 160:
        a = todo.pop()
        if a in seen:
            continue
        seen.add(a)
        try:
            body = get(base + a)
        except Exception:                                          # noqa: BLE001
            continue
        text += body
        todo += ["/assets/" + x for x in re.findall(r'["\'/(]([\w\-.]+\.(?:js|css))["\')]', body) if not x.startswith("http")]
    for label, needle in MARKS:
        say(needle in text, f"٣ {label}", f"{len(seen)} ملفّاً")
print("\nالنتيجة:", "التسليمُ على الخادم سليم ✔" if not bad else f"✖ {bad} لم يُطابق")
sys.exit(1 if bad else 0)

#!/usr/bin/env python3
"""قراءةٌ فقط — ‏D1218 · ‏D1220: قوّةُ السوق الآن كما تقرؤها خطّتا عقد الشركات، والشركاتُ التي كانتا ستختاران منها، وفارقُ عقودهما الحقيقيّ في السوق.

تُقرأ والسوقُ مفتوح: خارجَه لا عروض. لا أمرَ ولا كتابةَ في دفتر، وكلُّ ما يُطبع أسعارُ سوقٍ عامّة.
"""
import asyncio
import os
import sys

sys.path.insert(0, "/app" if os.path.isdir("/app/app") else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "backend"))
from app.services import broker_firm as FM          # noqa: E402
from app.services import broker_firm50 as F5        # noqa: E402
from app.services import saqr_plans as SP           # noqa: E402
from app.services import saqr_trader as T           # noqa: E402
from app.services.saqr_range import _today          # noqa: E402


async def main() -> None:
    now = T._now()
    day = _today(now)
    st, over = await FM.mood(now)
    print("قوّةُ السوق الآن:", "غير متوفّرة (خارج الجلسة)" if st is None else round(st, 1), "· فوق متوسّط 200 يوم:", over, "· الشراءُ دون", FM.BUY)
    for name, d in (("الوسيط", FM.load()), ("صقر", SP.load("firm")), ("الوسيط بهدف 50٪", F5.load())):
        print(f"دفترُ {name}: صفوف {len(d['rows'])} · آخرُ قرار {d['day'] or '—'} · القوّةُ المسجَّلة {d['st']} · {d['why'] or '—'}")
    rows = await FM.field(now)
    print("الشركات:", len(rows), "· بلا موعد نتائج:", sum(not r["e"] for r in rows), "·", " ".join(r["s"] for r in rows))
    FM.WIDE = 1.0                                                # في هذه العمليّة وحدَها: ليُقرأ الفارقُ كلُّه لا ما يجتازه
    got = await FM.offers(rows, day)
    for name, kind in (("دون السعر بحركة يوم", FM.MAIN), ("عند السعر", F5.KIND)):
        mine = FM.shaped(got, kind.deep)
        w = sorted(r["wide"] for r in mine)
        if not w:
            print(f"{name}: لا عروض الآن")
            continue
        ok = [r for r in mine if r["wide"] <= .03 + 1e-9]
        fit = [r for r in ok if r["est"] * 100 <= FM.CAP]
        print(f"{name}: عقودٌ مقروءة {len(mine)} · الفارقُ من الثمن: الوسيط {w[len(w) // 2]:.1%} · ثلاثةُ أرباعها دون {w[len(w) * 3 // 4]:.1%} · ضمن 3٪: {len(ok)} · ومنها ما يكفيه الرصيد: {len(fit)}")
        for r in FM.ranked(fit)[:6]:
            print(f"  {r['s']:5} درجة {r['strike']:g} · ينتهي {r['expiry']} · الثمن {r['est'] * 100:.0f}$ · الفارق {r['wide']:.1%} · الرخص {r['cheap']:.2f} · صعودُ ستّة أشهر {r['m6']:+.0%} · الارتباط {r['corr']:.2f}")


asyncio.run(main())

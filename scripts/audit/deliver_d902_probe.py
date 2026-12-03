#!/usr/bin/env python3
"""كاشفُ تسليم D902 على الخادم — قارئٌ فقط: لا يكتب في القاعدة ولا في المخزن، ولا يجلب من «تداول» إلا بالأمر الصريح.

    docker exec sp_backend python /app/scripts/audit/deliver_d902_probe.py            قراءةُ المخزَّن وحده
    docker exec -e SP_D902_FETCH=1 sp_backend python /app/scripts/audit/deliver_d902_probe.py   ويقرأ ملكيةَ ثلاث شركاتٍ حيّةً من «تداول»
    docker exec -e SP_D902_FETCH=all sp_backend python /app/scripts/audit/deliver_d902_probe.py ويقرأ الكونَ كلَّه كما تفعل مهمّةُ 15:14
                                                                                          (يكتب ما تكتبه المهمّةُ نفسُها، لا غير)

  ١ جداولُ التوزيعات الرسمية المحفوظة: كم شركة، وكم منها منتظم (ربعيّ/نصفيّ)، وأعلى العوائد بإغلاق اليوم
  ٢ الملكيةُ الأجنبيةُ اليومية: كم شركةً قُرئت وتاريخُ «تداول» الغالب، والتغطيةُ مقابل الكون، والأعلى بالقيمة وبالنسبة وإجماليُّها
  ٣ (‏SP_D902_FETCH) قراءةٌ حيّةٌ لثلاث شركات: الصفحةُ مرّةً والملكيةُ فوقها — أو (‏=all) القراءةُ اليوميةُ كلُّها قبل الحساب
"""
import asyncio
import os
import sys
from collections import Counter
from datetime import date

for _p in ("/app", "backend", "."):
    if _p not in sys.path:
        sys.path.insert(0, _p)
bad = 0


def say(ok, label, det=""):
    global bad
    bad += not ok
    print(f"{'✔' if ok else '✘'} {label}" + (f" — {det}" if det else ""))


async def main():
    if os.environ.get("SP_D902_FETCH") == "all":
        from app.services.report_stats import refresh_all
        t0 = asyncio.get_event_loop().time()
        rep = await refresh_all()
        say(rep["foreign"] > 0, "٠ القراءةُ اليوميةُ كلُّها (كمهمّة 15:14)", f"{rep} · {asyncio.get_event_loop().time() - t0:.0f} ثانية")
    from app.data.market_universe import MARKET_UNIVERSE as U
    from app.data.universe import main_market
    from app.services import report_stats as RS, research_paper as RP, tadawul_market as TM
    today = date.today()
    rows_all, _live, at = TM.usable_rows()
    syms = [s for s in main_market(U) if (U.get(s) or {}).get("sector") not in RS.FUND_SECTORS]
    rows = {s: (rows_all or {}).get(s) or {} for s in syms}
    prices = {s: RP._f(r.get("price")) for s, r in rows.items()}
    names = {s: (U.get(s) or {}).get("name_ar") or s for s in syms}
    sectors = {s: (U.get(s) or {}).get("sector") for s in syms}
    print(f"الكون: {len(syms)} شركةً غيرَ صندوق · مسعَّرة {sum(1 for v in prices.values() if v)} · اللقطة {at}")

    tabs = sum(1 for s in syms if RS.official_rows(s))
    dv = RS.regular_dividends(prices, names, sectors, today, RS.official_rows, capital=RS.capital_after)   # ‏D904: كما يحسبها التقرير
    say(tabs > 150 and dv["regular"] > 0, "١ جداولُ التوزيعات الرسمية المحفوظة، والمنتظمُ منها", f"جداول {tabs} · منتظم {dv['regular']} من {dv['scanned']}")
    for x in dv["rows"]:
        print(f"    {x['name']} ({x['symbol']}) · {x['freq_ar']} · آخر {x['last']} · أحقية {x['eligibility']}{' (قادمة)' if x['upcoming'] else ''} · عائد {x['yield']}%")

    reads = RS.foreign_readings(syms)
    fresh = [r for r in reads.values() if r.get("read") == today.isoformat()]
    ats = Counter(str(r.get("at")) for r in reads.values())
    fund = dict(zip(syms, await asyncio.to_thread(lambda: [RP._fundamentals(s) for s in syms])))
    universe = sum(1 for s in syms if prices.get(s))
    fo = RS.foreign_ownership(RP.company_caps({s: r for s, r in rows.items() if prices.get(s)}, fund), names, sectors, reads, today, universe)
    say(fo["count"] >= RS.FO_MIN_COVER * universe and fo["by_value"], "٢ الملكيةُ الأجنبيةُ اليومية وتغطيتُها",
        f"مقروءة {len(reads)} (اليوم {len(fresh)}) · صالحة {fo['count']} من {universe} · بقيمة {fo['with_value']} · تاريخُ «تداول» الغالب "
        f"{ats.most_common(2)} · الإجماليّ {round((fo['total'] or 0) / 1e9, 2)} مليار")
    print("    الأعلى بالقيمة: " + " · ".join(f"{x['name']} {x['value'] / 1e9:.2f}م ({x['pct']}%)" for x in fo["by_value"]))
    print("    الأعلى بالنسبة: " + " · ".join(f"{x['name']} {x['pct']}%" for x in fo["by_pct"]))

    if os.environ.get("SP_D902_FETCH") == "1":
        from app.services import tadawul_ownership as TO
        got = []
        for s in ("1120", "2222", "4190"):
            t0 = asyncio.get_event_loop().time()
            r = await TO.refresh_foreign(s)
            got.append(f"{s}: {r.get('actual')}% · {r.get('at')} · {asyncio.get_event_loop().time() - t0:.1f}ث" if r.get("ok") else f"{s}: ✘ {r.get('error')}")
        say(all("✘" not in g for g in got), "٣ قراءةٌ حيّةٌ من «تداول»", " | ".join(got))

    print(f"\n{'✔ التسليمُ سليم' if not bad else f'✘ {bad} بندٌ لم يتحقّق'}")
    return 1 if bad else 0

sys.exit(asyncio.run(main()))

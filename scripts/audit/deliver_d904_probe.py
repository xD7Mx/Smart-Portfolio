#!/usr/bin/env python3
"""كاشفُ تسليم D904 على الخادم — قارئٌ فقط: لا يكتب في القاعدة ولا في المخزن ولا يجلب من «تداول» شيئاً.

    docker exec sp_backend python /app/scripts/audit/deliver_d904_probe.py

  ١ أساسُ الأسهم: لكلّ شركةٍ مسعَّرةٍ غيرِ صندوق — أسهمُ آخر قوائمٍ (المتحقَّقُ منها) مقابل الأسهم المصدرة اليوم من ملفّ «تداول»: كم لها
    مصدرة، وكم تخالف القوائمَ بأكثر من 3% (وأكبرُها بأحداث رأس مالها)، وكم وراء النطاق فلا قيمةَ لها
  ٢ التملّكُ الأجنبيّ: الأعلى بالقيمة بأسهم القوائم (قبل) وبالمصدرة (بعد)، والإجماليّان
  ٣ التوزيعات: المنتظمون بلا سؤالٍ عن أحداث رأس المال وبه، ومن غاب وسببُه، والعشرةُ الأعلى بعده — ولكلٍّ منها توزيعاتُ سنته كما في «تداول»
"""
import asyncio
import math
import sys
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
    from app.data.market_universe import MARKET_UNIVERSE as U
    from app.data.universe import main_market
    from app.services import lastgood, report_stats as RS, research_paper as RP, tadawul_market as TM
    from app.services import tadawul_financials as TF
    from app.services.capital_events import effective, events_of
    from app.services.split_watch import LEDGER
    today = date.today()
    rows_all, _live, at = TM.usable_rows()
    syms = [s for s in main_market(U) if (U.get(s) or {}).get("sector") not in RS.FUND_SECTORS]
    rows = {s: (rows_all or {}).get(s) or {} for s in syms}
    prices = {s: RP._f(r.get("price")) for s, r in rows.items()}
    names = {s: (U.get(s) or {}).get("name_ar") or s for s in syms}
    sectors = {s: (U.get(s) or {}).get("sector") for s in syms}
    priced = {s: r for s, r in rows.items() if prices.get(s)}
    fund = dict(zip(syms, await asyncio.to_thread(lambda: [RP._fundamentals(s) for s in syms])))
    print(f"الكون: {len(syms)} شركةً غيرَ صندوق · مسعَّرة {len(priced)} · اللقطة {at}")

    # ١ أساسُ الأسهم
    led = lastgood.load(LEDGER) or {}
    have, both, far, dev = 0, 0, [], []
    for s in priced:
        px = prices[s]
        xb = RP.usable_shares(fund.get(s) or {}, px)
        iss = TF.issued_shares(s)
        have += bool(iss)
        if iss and xb:
            both += 1
            r = iss / xb
            if not RP.ISSUED_BAND[0] <= r <= RP.ISSUED_BAND[1]:
                far.append((s, r))
            elif abs(r - 1) > 0.03:
                dev.append((s, r))
    dev.sort(key=lambda x: -abs(math.log(x[1])))
    say(have >= 0.8 * len(priced), "١ الأسهمُ المصدرةُ اليوم من ملفّ «تداول»",
        f"لها مصدرة {have} من {len(priced)} · ولها قوائمُ أيضاً {both} · تخالف القوائمَ بأكثر من 3% {len(dev)} · وراء النطاق (لا قيمة) {len(far)}")
    for s, r in dev[:15] + far:
        ev = [f"{e['k']}:{e['d']}" for e in events_of(s) if e.get("d", "") >= "2024-06-01" and effective(e.get("t"))]
        lg = [f"{x.get('f')}:{x.get('d')}" for x in led.get(s) or []]
        print(f"    {names[s]} ({s}) · المصدرة ÷ القوائم {r:.3f} · إفصاحاتٌ منفَّذة {ev[-4:]} · سجلُّ الأسهم {lg[-3:]}")

    # ٢ التملّكُ الأجنبيّ قبل وبعد
    reads = RS.foreign_readings(syms)
    universe = len(priced)
    old = RS.foreign_ownership(RP.company_caps(priced, fund, issued=lambda s: None), names, sectors, reads, today, universe)
    new = RS.foreign_ownership(RP.company_caps(priced, fund), names, sectors, reads, today, universe)
    say(bool(new["by_value"]) and new["with_value"] >= 0.9 * old["with_value"], "٢ التملّكُ الأجنبيّ بالأسهم المصدرة",
        f"بقيمة {old['with_value']} ← {new['with_value']} · الإجماليّ {round((old['total'] or 0) / 1e9, 2)} ← {round((new['total'] or 0) / 1e9, 2)} مليار")
    print("    قبل: " + " · ".join(f"{x['name']} {x['value'] / 1e9:.2f}" for x in old["by_value"]))
    print("    بعد: " + " · ".join(f"{x['name']} {x['value'] / 1e9:.2f} ({x['pct']}%)" for x in new["by_value"]))

    # ٣ التوزيعات
    plain = RS.regular_dividends(prices, names, sectors, today, RS.official_rows, limit=15)
    dv = RS.regular_dividends(prices, names, sectors, today, RS.official_rows, capital=RS.capital_after)
    say(dv["regular"] > 0 and dv["rows"], "٣ التوزيعاتُ المنتظمة على أساسٍ واحد",
        f"منتظمٌ بلا سؤال {plain['regular']} ← به {dv['regular']} · غاب لحدثِ رأس مال {len(dv['capital'])} من {dv['scanned']}")
    print("    الخمسةَ عشرَ الأعلى بلا سؤال: " + " · ".join(f"{x['name']} {x['yield']}%" for x in plain["rows"]))
    for c in dv["capital"]:
        print(f"    غاب: {c['name']} ({c['symbol']}) منذ {c['since']} — {c['why']}")
    for x in dv["rows"]:
        rs = RS._merged(RS.official_rows(x["symbol"]))[-x["freq"]:]
        print(f"    {x['name']} ({x['symbol']}) · {x['freq_ar']} · سعر {x['price']} · سنتُه {x['annual']} = "
              + " + ".join(f"{r['amount']:g} ({r['eligibility']})" for r in rs) + f" · عائد {x['yield']}%")

    print(f"\n{'✔ التسليمُ سليم' if not bad else f'✘ {bad} بندٌ لم يتحقّق'}")
    return 1 if bad else 0

sys.exit(asyncio.run(main()))

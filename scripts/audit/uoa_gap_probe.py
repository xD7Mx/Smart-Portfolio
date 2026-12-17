#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها (المالك 2026-12-17: «لماذا تختبر على ثلاثة صناديق؟ أليس لدينا رادارٌ يكشف جميعَ تنبيهات السوق الأمريكيّ كما فعلنا
أوّلَ يوم؟»): قواعدُ اليوم نفسُها على كلّ تنبيهات الراصد بأسعارها الحقيقية — لا على نموذج تسعير:

  ١ مسارُ التدفّق (بيعٌ لأجل يومين أو أقلّ والسوقُ هابط، ×4 بلا وقف) مقسوماً بفجوة افتتاح SPY يومَ التنبيه (‏D1084: ≥ +0.5٪ تُترك)
  ٢ عقودُ الشراء لأجل يومين أو أقلّ يومَ فجوةٍ هابطة ≥ 1٪ (مسارُ الفجوة ‏H024) — ويومَ فجوةٍ صاعدة ≥ 1٪ والسوقُ هابط (‏H030)
  ٣ عقودُ الشراء والبيع لأجل يومين أو أقلّ في كلّ الأيّام (العشوائيُّ من الراصد نفسِه)
في النصفين (الأقدمُ والأحدث). لا يكتب شيئاً.
"""
import asyncio
import sys

sys.path.insert(0, "/app")
from app.services import uoa as U                   # noqa: E402


async def main() -> None:
    from app.services.market_data import market_service as M
    d = U.load()
    al = [a for a in d.get("alerts") or [] if a.get("entry") and a.get("path") is not None and (a.get("dte") if a.get("dte") is not None else 99) <= 2]
    reg = await U.regime_map()
    sb = await asyncio.wait_for(M.get_bars("SPY", "1d"), 40) or []
    rows = sorted((U._bdate(b), b.get("open"), b.get("close")) for b in sb if U._bdate(b))
    gap = {rows[i][0]: rows[i][1] / rows[i - 1][2] - 1 for i in range(1, len(rows)) if rows[i][1] and rows[i - 1][2]}
    today = U._today()
    days = sorted({str(a.get("date") or "")[:10] for a in al})
    mid = days[len(days) // 2] if days else ""
    print(f"تنبيهاتٌ لأجل يومين أو أقلّ بأسعارها: {len(al)} · الأيّام {len(days)} ({days[0] if days else '—'} ← {days[-1] if days else '—'})")

    def score(xs, tp=3.0):
        out = []
        for a in xs:
            pct, _, _ = U.sim(a["entry"], a["path"], tp, None, (a.get("expiry") or "9999") < today)
            if pct is not None:
                out.append((str(a.get("date"))[:10], pct))
        return out

    def show(name, xs):
        r = score(xs)
        if not r:
            print(f"  {name:58s} —"); return
        v = [p for _, p in r]; a1 = [p for dd, p in r if dd < mid]; a2 = [p for dd, p in r if dd >= mid]
        f = lambda z: f"{sum(z) / len(z):+6.1f}% ({len(z)})" if z else "   —   "
        nd = len({dd for dd, _ in r})
        print(f"  {name:58s} n={len(v):4d} · أيّام {nd:3d} · {sum(v) / len(v):+6.1f}% · فوز {100 * sum(1 for p in v if p > 0) / len(v):3.0f}% · النصفان {f(a1)} / {f(a2)}")

    g = lambda a: gap.get(str(a.get("date"))[:10])
    r = lambda a: reg.get(str(a.get("date"))[:10])
    puts, calls = [a for a in al if a.get("type") == "put"], [a for a in al if a.get("type") == "call"]
    print("══ ١ مسارُ التدفّق على الراصد (بيعٌ · السوقُ هابط · ×4 بلا وقف)")
    fw = [a for a in puts if r(a) == "down"]
    show("كما كان", fw)
    show("   يومَ فجوةٍ صاعدة ≥ +0.5٪ (يُترك منذ D1084)", [a for a in fw if (g(a) or 0) >= 0.005])
    show("   بقيّةُ الأيّام (القاعدةُ الآن)", [a for a in fw if (g(a) or 0) < 0.005])
    print("══ ٢ عقودُ الشراء على الراصد بحسب فجوة SPY")
    show("فجوةٌ هابطة ≤ −1٪ (مسارُ الفجوة)", [a for a in calls if (g(a) or 0) <= -0.01])
    show("فجوةٌ صاعدة ≥ +1٪ والسوقُ هابط (طريقةُ المنافس · H030)", [a for a in calls if (g(a) or 0) >= 0.01 and r(a) == "down"])
    show("فجوةٌ صاعدة ≥ +1٪ (كلُّ اتّجاه)", [a for a in calls if (g(a) or 0) >= 0.01])
    print("══ ٣ العشوائيُّ من الراصد نفسِه")
    show("كلُّ عقود البيع", puts)
    show("كلُّ عقود الشراء", calls)
    show("عقودُ الشراء والسوقُ صاعد (‏H002)", [a for a in calls if r(a) == "up"])


asyncio.run(main())

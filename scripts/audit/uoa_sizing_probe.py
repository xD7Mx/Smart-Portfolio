#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها (المالك 2026-12-15: «لو وضعتُ رأسَ المال غداً 200 دولار سيعمل ويسخّر المساراتِ المناسبة بالتكيّف؟»):
مسارُ التدفّق على تنبيهات الراصد بأسعارها الحقيقية (مع السوق · ستّةٌ في اليوم بأعلى قيمة · جنيٌ +300٪ للبيع و+100٪ للشراء · بلا وقف
· وإلا الانتهاء) محفظةً واحدة: حدُّ الصفقة الثابت (200$) مقابل نسبةٍ من قيمة المحفظة — من 200$ و1,000$ و5,000$. لا يكتب شيئاً."""
import asyncio
import sys

sys.path.insert(0, "/app")
from app.services import uoa as U                   # noqa: E402

FEE, COST = 0.65, U.COST


def trade(a: dict, today: str):
    e, path = a["entry"], a.get("path") or []
    take = e * (4.0 if a["type"] == "put" else 2.0)
    if (a.get("expiry") or "9999") >= today:                    # المحسومةُ وحدها: ما لم ينتهِ أجلُه لا يُعدّ رابحاً ولا خاسراً (لا انحيازَ للرابح المبكر)
        return None
    for p in path:
        if p[1] is not None and p[1] >= take:
            return p[0], take * (1 - COST) / (e * (1 + COST))
    if not path:
        return None
    last = next((p[3] for p in reversed(path) if p[3] is not None), None)
    return (path[-1][0], last * (1 - COST) / (e * (1 + COST))) if last is not None else None


async def main() -> None:
    today = U._today()
    reg = await U.regime_map()
    w = [a for a in U.load().get("alerts") or [] if a.get("entry") and a.get("path") and U.with_regime(a, reg) == "with"]
    rows = []
    for a in w:
        t = trade(a, today)
        if t:
            rows.append((a["date"], -(a.get("prem") or 0), a["entry"], t[0], t[1], a["symbol"]))
    rows.sort()
    days = sorted({r[0] for r in rows})
    print(f"صفقاتٌ محسومة {len(rows)} في {len(days)} يوماً · من {days[0] if days else '—'} إلى {days[-1] if days else '—'}"
          f" · متوسّطُ الصفقة {sum(r[4] - 1 for r in rows) / max(1, len(rows)) * 100:+.1f}% · وسيطُ كلفة العقد {sorted(r[2] for r in rows)[len(rows) // 2] * 100 if rows else 0:.0f}$")
    pols = {"الثابتُ الحاليّ 200$": lambda e: 200.0, "نسبة 5٪": lambda e: e * 0.05, "نسبة 10٪": lambda e: e * 0.10,
            "نسبة 20٪": lambda e: e * 0.20, "نسبة 33٪": lambda e: e * 0.33, "الأكبرُ من 200$ و10٪": lambda e: max(200.0, e * 0.10)}
    for start in (200.0, 1000.0, 5000.0):
        print(f"\n══ من {start:,.0f}$")
        for name, pol in pols.items():
            cash, opn, peak, mdd, low, n = start, [], start, 0.0, start, 0
            for d in days:
                keep = []
                for o in opn:
                    if o[0] < d:
                        cash += o[1] * o[2] * 100 * o[3] - FEE * o[1]
                    else:
                        keep.append(o)
                opn = keep
                eq = cash + sum(o[1] * o[2] * 100 for o in opn)
                peak = max(peak, eq); mdd = max(mdd, 1 - eq / peak); low = min(low, eq)
                k = 0
                for r in (r for r in rows if r[0] == d):
                    if k >= 6 or len(opn) >= 10:
                        break
                    b = pol(eq)
                    if cash < b:
                        break
                    q = min(int(b // (r[2] * 100)), int(cash // (r[2] * 100 + FEE)))
                    if q < 1:
                        continue
                    cash -= q * (r[2] * 100 + FEE)
                    opn.append((r[3], q, r[2], r[4])); k += 1; n += 1
            eq = cash + sum(o[1] * o[2] * 100 * o[3] - FEE * o[1] for o in opn)
            peak = max(peak, eq); mdd = max(mdd, 1 - eq / peak); low = min(low, eq)
            print(f"  {name}: النهاية {eq:,.0f}$ ({(eq / start - 1) * 100:+.0f}%) · صفقات {n} · أعمقُ تراجع {mdd * 100:.0f}% · أدنى قيمة {low:,.0f}$")


asyncio.run(main())

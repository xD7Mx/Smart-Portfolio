#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها (المالك 2026-12-15: «المحرّكُ يخرج بشكلٍ متدرّج 40% ثمّ 60% أو 200%»): الخروجُ المتدرّج مقابلَ الهدف الواحد على
تنبيهات الراصد بأسعارها الحقيقية. كلُّ دفعةٍ من المركز مركزٌ صغيرٌ بهدفه، والباقي إلى الانتهاء — فعائدُ الدرج = المتوسّطُ الموزونُ لعوائد
أهدافه. ويُقاس على النصفين (الأقدم · الأحدث). لا يكتب شيئاً."""
import asyncio
import sys

sys.path.insert(0, "/app")
from app.services import uoa as U                   # noqa: E402

LADDERS = {
    "هدفٌ واحد +200% (الحالي)": [(1.0, 2.0)],
    "هدفٌ واحد +100%": [(1.0, 1.0)],
    "40% عند +40% · 60% عند +200%": [(0.4, 0.4), (0.6, 2.0)],
    "40% عند +40% · 60% عند +60%": [(0.4, 0.4), (0.6, 0.6)],
    "ثلثٌ عند +40% · ثلثٌ عند +60% · ثلثٌ عند +200%": [(1 / 3, 0.4), (1 / 3, 0.6), (1 / 3, 2.0)],
    "نصفٌ عند +100% · نصفٌ عند +200%": [(0.5, 1.0), (0.5, 2.0)],
    "ربعٌ عند +40% · ربعٌ عند +100% · نصفٌ عند +200%": [(0.25, 0.4), (0.25, 1.0), (0.5, 2.0)],
    "هدفٌ واحد +300%": [(1.0, 3.0)],
    "هدفٌ واحد +500%": [(1.0, 5.0)],
    "بلا هدف — إلى الانتهاء": [(1.0, None)],
    "نصفٌ عند +200% · نصفٌ عند +400%": [(0.5, 2.0), (0.5, 4.0)],
    "نصفٌ عند +200% · نصفٌ إلى الانتهاء": [(0.5, 2.0), (0.5, None)],
    "ثلثٌ عند +100% · ثلثٌ عند +300% · ثلثٌ إلى الانتهاء": [(1 / 3, 1.0), (1 / 3, 3.0), (1 / 3, None)],
}


async def main() -> None:
    al = [a for a in U.load().get("alerts") or [] if a.get("entry") and a.get("path") is not None]
    reg = await U.regime_map()
    today = U._today()
    days = sorted({str(a.get("date") or "")[:10] for a in al}); mid = days[len(days) // 2] if days else ""
    sets = {"البيع مع السوق (المسار)": [a for a in al if a["type"] == "put" and U.with_regime(a, reg) == "with"],
            "البيعُ مع السوق — المحسومةُ وحدها (انتهى أجلُها)": [a for a in al if a["type"] == "put" and U.with_regime(a, reg) == "with" and (a.get("expiry") or "9999") < today],
            "البيعُ كلُّه": [a for a in al if a["type"] == "put"]}
    for name, xs in sets.items():
        print(f"══ {name}: {len(xs)} تنبيهاً · النصفان عند {mid}")
        for lname, lad in LADDERS.items():
            rows = []
            for a in xs:
                exp = (a.get("expiry") or "9999") < today
                r = 0.0
                for w, tp in lad:
                    p, _, _ = U.sim(a["entry"], a["path"], tp, None, exp)
                    if p is None:
                        r = None; break
                    r += w * p
                if r is not None:
                    rows.append((str(a.get("date") or "")[:10], r))
            if not rows:
                continue
            v = [r for _, r in rows]; h1 = [r for d, r in rows if d < mid]; h2 = [r for d, r in rows if d >= mid]
            neg = sorted(v)[: max(1, len(v) // 10)]
            print(f"  {lname}: متوسّط {sum(v) / len(v):+.1f}% · فوز {100 * sum(1 for x in v if x > 0) / len(v):.0f}% · النصفان "
                  f"{(sum(h1) / len(h1) if h1 else 0):+.1f}% / {(sum(h2) / len(h2) if h2 else 0):+.1f}% · أسوأُ عُشرٍ {sum(neg) / len(neg):+.1f}%")


asyncio.run(main())

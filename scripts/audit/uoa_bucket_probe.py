#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها (المالك 2026-12-16: «لا تنتظر أسبوعين أو ستّين يوماً — نتائجُ الماضي واختباراتُه إثباتُنا للمستقبل»):
على تنبيهات الراصد المحسومة (انتهى أجلُها) مع اتّجاه السوق وبأسعارها الحقيقية:
١ هدفُ البيع ×3 مقابل ×4 (+200٪ / +300٪) — ومعه يومُ 15 ديسمبر بعد أن حُسم.
٢ الشرائحُ: كلفةُ العقد (الرخيصُ البعيدُ عن السعر — نظيرُ عقود المؤشّر التي تتّسع لحدّ 200$) · الأجل · الصناديقُ مقابل الأسهم.
٣ مقاعدُ اليوم: أعلى ستّةٍ بالقيمة مقابل عقدٍ أو عقدين لكلّ رمز.
٤ عمقُ السجلّ: كم يوماً يحفظ الراصدُ من التنبيهات الحيّة. لا يكتب شيئاً."""
import asyncio
import sys
from collections import Counter

sys.path.insert(0, "/app")
from app.services import uoa as U                   # noqa: E402

ETF = {"SPY", "QQQ", "IWM", "DIA", "^SPX", "XLF", "XLE", "XLK", "SMH", "GLD", "SLV", "TLT"}


def dte(a: dict) -> int:
    try:
        from datetime import date
        return (date.fromisoformat(a["expiry"]) - date.fromisoformat(a["date"])).days
    except Exception:                                             # noqa: BLE001
        return -1


def line(name: str, xs: list[tuple[str, float]], mid: str) -> None:
    if not xs:
        print(f"  {name}: —"); return
    v = [r for _, r in xs]; h1 = [r for d, r in xs if d < mid]; h2 = [r for d, r in xs if d >= mid]
    print(f"  {name}: n={len(v)} · متوسّط {sum(v) / len(v):+.1f}% · فوز {100 * sum(1 for x in v if x > 0) / len(v):.0f}%"
          f" · النصفان {(sum(h1) / len(h1) if h1 else 0):+.1f}% ({len(h1)}) / {(sum(h2) / len(h2) if h2 else 0):+.1f}% ({len(h2)})")


async def main() -> None:
    today = U._today()
    reg = await U.regime_map()
    al = U.load().get("alerts") or []
    live_days = Counter(a["date"] for a in al if a.get("src", "live") == "live")
    print(f"══ ٤ السجلّ: {len(al)} تنبيهاً · الحيُّ في {len(live_days)} يوماً {sorted(live_days.items())[:3]} … {sorted(live_days.items())[-3:]}"
          f" · المنتهي {sum(1 for a in al if (a.get('expiry') or '9999') < today)}")
    w = [a for a in al if a.get("entry") and a.get("path") and (a.get("expiry") or "9999") < today and U.with_regime(a, reg) == "with"]
    days = sorted({a["date"] for a in w}); mid = days[len(days) // 2] if days else ""
    print(f"   المحسومُ مع السوق: {len(w)} · من {days[0] if days else '—'} إلى {days[-1] if days else '—'} · المنتصف {mid}")

    def r(a: dict, tp_put: float = 3.0) -> float | None:
        p, _, _ = U.sim(a["entry"], a["path"], tp_put if a["type"] == "put" else 1.0, None, True)
        return p
    puts = [a for a in w if a["type"] == "put"]
    print("\n══ ١ هدفُ البيع (مع السوق · بلا وقف · وإلا الانتهاء)")
    for name, tp in (("×3 (+200٪)", 2.0), ("×4 (+300٪ — الحاليّ)", 3.0), ("×5 (+400٪)", 4.0)):
        line(name, [(a["date"], x) for a in puts if (x := r(a, tp)) is not None], mid)
        line(f"   وحده 15 ديسمبر {name}", [(a["date"], x) for a in puts if a["date"] == "2026-12-15" and (x := r(a, tp)) is not None], mid)

    print("\n══ ٢ الشرائح (البيعُ ×4 · الشراءُ ×2)")
    for kind in ("put", "call"):
        xs = [a for a in w if a["type"] == kind]
        for lab, f in (("العقدُ ≤ 30$", lambda a: a["entry"] <= 0.30), ("30–100$", lambda a: 0.30 < a["entry"] <= 1.0),
                       ("100–300$", lambda a: 1.0 < a["entry"] <= 3.0), ("> 300$", lambda a: a["entry"] > 3.0),
                       ("الأجلُ 0–1 يوم", lambda a: 0 <= dte(a) <= 1), ("2–7 أيام", lambda a: 2 <= dte(a) <= 7), ("8–14", lambda a: 8 <= dte(a) <= 14),
                       ("> 14", lambda a: dte(a) > 14), ("الصناديق", lambda a: a["symbol"] in ETF), ("الأسهم", lambda a: a["symbol"] not in ETF)):
            line(f"{kind} · {lab}", [(a["date"], x) for a in xs if f(a) and (x := r(a)) is not None], mid)

    print("\n══ ٣ مقاعدُ اليوم (ستّة · بأعلى قيمة)")
    PREM = lambda a: -(a.get("prem") or 0)
    VOI = lambda a: -((a.get("vol") or 0) / max(a.get("oi") or 0, 1))
    for name, per, flt, key in (("الحاليّ", 99, lambda a: True, PREM), ("عقدٌ لكلّ رمز", 1, lambda a: True, PREM), ("عقدان لكلّ رمز", 2, lambda a: True, PREM),
                                ("الأجلُ ≤ يوم وحده · بأعلى قيمة", 99, lambda a: 0 <= dte(a) <= 1, PREM),
                                ("الأجلُ ≤ يوم · عقدٌ لكلّ رمز", 1, lambda a: 0 <= dte(a) <= 1, PREM),
                                ("الأجلُ ≤ يوم · بأعلى حجمٍ إلى القائم", 99, lambda a: 0 <= dte(a) <= 1, VOI),
                                ("الأجلُ ≤ 7 · بأعلى قيمة", 99, lambda a: 0 <= dte(a) <= 7, PREM),
                                ("كلُّ الآجال · بأعلى حجمٍ إلى القائم", 99, lambda a: True, VOI)):
        out = []
        for d in days:
            seen: Counter = Counter(); n = 0
            for a in sorted((a for a in w if a["date"] == d and flt(a)), key=key):
                if n >= 6:
                    break
                if seen[a["symbol"]] >= per or (x := r(a)) is None:
                    continue
                seen[a["symbol"]] += 1; n += 1; out.append((d, x))
        line(name, out, mid)


asyncio.run(main())

#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها (‏D1030 — المالك 2026-12-15: «كلّما وجدتُ شيئاً جديداً عند المنافس… طوِّر المسارَ بجهدٍ أقلّ»):
يقيس متغيّراتِ مسار التدفّق على كلّ تنبيهات الراصد بأسعارها الحقيقية — لا على الرابح وحده:
الجهةُ × مع السوق أو عكسه × الأجلُ × حدُّ المال × نسبةُ الحجم إلى الاهتمام × وقتُ التنبيه × الهدفُ والوقف.
المتوسّطُ على الكلّ (المحسومُ بنتيجته والقائمُ بسعره الآن)، وثباتُه في نصفي المدّة (الأقدمُ والأحدث) كي لا يُختار متغيّرٌ بحظّ نصفٍ واحد.
لا يكتب شيئاً.
    docker exec sp_backend python /app/scripts/audit/uoa_rule_probe.py        (مهمّةُ ‏ops: ‏probe)
"""
import asyncio
import itertools
import os
import sys

sys.path.insert(0, "/app")
from app.services import uoa as U                   # noqa: E402

MIN_N = int(os.environ.get("MIN_N", "40"))


def tod(a: dict) -> str:
    """وقتُ التنبيه بتوقيت نيويورك: الساعةُ الأولى · منتصفُ الجلسة · الساعةُ الأخيرة · من الماضي (إغلاقُ يومه)."""
    t = str(a.get("at") or "")
    if a.get("src") == "hist" or len(t) < 16:
        return "close"
    h, m = int(t[11:13]), int(t[14:16])
    ny = (h - 5) * 60 + m                                   # ‏UTC−5 (توقيتُ الشتاء — المدّةُ المقيسة كلُّها شتاء)
    return "open" if ny < 10 * 60 + 30 else "late" if ny >= 15 * 60 else "mid"


def dte_b(a: dict) -> str:
    d = a.get("dte")
    if d is None:
        return "?"
    return "0" if d <= 0 else "1-2" if d <= 2 else "3-7" if d <= 7 else "8-14" if d <= 14 else "15+"


async def main() -> None:
    d = U.load()
    al = [a for a in d.get("alerts") or [] if a.get("entry") and a.get("path") is not None]
    reg = await U.regime_map()
    today = U._today()
    for a in al:
        a["_w"] = U.with_regime(a, reg)
        a["_tod"], a["_dte"] = tod(a), dte_b(a)
        a["_ratio"] = (a.get("vol") or 0) / max(a.get("oi") or 0, 1)
        a["_exp"] = (a.get("expiry") or "9999") < today
    days = sorted({str(a.get("date") or a.get("at", ""))[:10] for a in al})
    mid = days[len(days) // 2] if days else ""
    print(f"التنبيهات {len(al)} · الأيام {len(days)} ({days[0] if days else '—'} ← {days[-1] if days else '—'}) · نصفان عند {mid}")

    def res(xs, tp, sl):
        out = []
        for a in xs:
            pct, _, _ = U.sim(a["entry"], a["path"], tp, sl, a["_exp"])
            if pct is not None:
                out.append((str(a.get("date") or a.get("at", ""))[:10], pct))
        return out

    def summ(r):
        if not r:
            return None
        v = [p for _, p in r]
        a1 = [p for dd, p in r if dd < mid]; a2 = [p for dd, p in r if dd >= mid]
        return {"n": len(v), "avg": sum(v) / len(v), "win": 100 * sum(1 for p in v if p > 0) / len(v),
                "h1": sum(a1) / len(a1) if a1 else None, "h2": sum(a2) / len(a2) if a2 else None, "n1": len(a1), "n2": len(a2)}

    # ١ خطُّ الأساس: المسارُ كما هو اليوم (مع السوق · ‏+100٪ بلا وقف)
    base = [a for a in al if a["_w"] == "with"]
    b = summ(res(base, 1.0, None))
    print(f"══ المسارُ الحاليّ (مع السوق، ‏+100٪ بلا وقف): {b}")
    # ٢ المتغيّرات
    F = {
        "side": {"put": lambda a: a["type"] == "put", "call": lambda a: a["type"] == "call", "any": lambda a: True},
        "dir": {"with": lambda a: a["_w"] == "with", "against": lambda a: a["_w"] == "against", "any": lambda a: True},
        "dte": {k: (lambda k: lambda a: a["_dte"] == k)(k) for k in ("0", "1-2", "3-7", "8-14", "15+")} | {"any": lambda a: True},
        "prem": {"50k": lambda a: (a.get("prem") or 0) >= 5e4, "250k": lambda a: (a.get("prem") or 0) >= 2.5e5, "1m": lambda a: (a.get("prem") or 0) >= 1e6},
        "ratio": {"2x": lambda a: a["_ratio"] >= 2, "5x": lambda a: a["_ratio"] >= 5, "20x": lambda a: a["_ratio"] >= 20},
        "tod": {k: (lambda k: lambda a: a["_tod"] == k)(k) for k in ("open", "mid", "late", "close")} | {"any": lambda a: True},
    }
    EX = [(0.3, None), (0.5, None), (1.0, None), (2.0, None), (None, None), (0.5, -0.5), (1.0, -0.5), (1.0, -0.35)]
    rows = []
    keys = list(F)
    for combo in itertools.product(*[list(F[k].items()) for k in keys]):
        xs = [a for a in al if all(f(a) for _, f in combo)]
        if len(xs) < MIN_N:
            continue
        for tp, sl in EX:
            s = summ(res(xs, tp, sl))
            if s and s["n"] >= MIN_N and s["n1"] >= MIN_N // 3 and s["n2"] >= MIN_N // 3:
                rows.append(({k: n for k, (n, _) in zip(keys, combo)}, tp, sl, s))
    print(f"══ متغيّراتٌ مقيسة {len(rows)} (‏n ≥ {MIN_N}، وفي كلّ نصفٍ ≥ {MIN_N // 3})")
    steady = [r for r in rows if r[3]["h1"] is not None and r[3]["h2"] is not None and r[3]["h1"] > 0 and r[3]["h2"] > 0]
    steady.sort(key=lambda r: -min(r[3]["h1"], r[3]["h2"]))
    print(f"══ الرابحةُ في النصفين معاً: {len(steady)} — أعلاها بأضعف نصفيها:")
    for f, tp, sl, s in steady[:30]:
        print(f"  {f} · هدف {'+%d%%' % (tp * 100) if tp else 'بلا'} · وقف {'%d%%' % (sl * 100) if sl else 'بلا'} — "
              f"n={s['n']} فوز {s['win']:.0f}% متوسّط {s['avg']:+.1f}% · النصفان {s['h1']:+.1f}% / {s['h2']:+.1f}%")


asyncio.run(main())

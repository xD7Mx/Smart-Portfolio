"""‏D1078 — لقطةُ العقود القائمة اليوميّة لكلّ سعر تنفيذ (‏SPY · QQQ · IWM).

المالك 2026-12-17: «نعم ابدأ الحفظ، لكن إذا كانت غيرَ مجديةٍ أو تأخذ مساحةً من الذاكرة فلنوفّر العناء والجهد». فهي صغيرةٌ عمداً:
مرّةً في اليوم بعد الافتتاح (العقودُ القائمة تُحدَّث قبله)، الآجالُ حتى 14 يوماً، وأسعارُ التنفيذ في ‏±8٪ من السعر، ملفٌّ مضغوطٌ واحدٌ
لليوم (نحو عشرات الكيلوبايتات)، ويُحذف ما مضى عليه 400 يوم. وغايتُها كانت قياسَ مستويات «جاما» وحوائط الشراء والبيع الحقيقيّة: قيست
2026-12-29 على تاريخٍ مفتوحٍ فلم تردّ السعرَ ولم تجذبه (‏H025)، وبقيت قراءتُها — ميلُ العقود القائمة إلى الكول — شرطَ انتظارٍ في خطّة اليوم
المجمَّدة (‏H284)، فاستمرّ الحفظ؛ ومتى رُفضت ‏H284 أُوقف. والقياسُ البديلُ (الأسعارُ المستديرة حيث تتكدّس العقود) لم يجد أثراً (‏H026).
"""
from __future__ import annotations

import gzip
import json
import os
from datetime import datetime, timedelta

UNIV = ["SPY", "QQQ", "IWM"]
MAX_DTE, BAND, KEEP_DAYS = 14, 0.08, 400


def _dir() -> str:
    d = os.path.join(os.environ.get("SP_STATE_DIR", "/app/storage"), "oi")
    os.makedirs(d, exist_ok=True)
    return d


def prune(today: str, keep: int = KEEP_DAYS) -> int:
    """يحذف لقطاتٍ مضى عليها أكثرُ من ‏keep يوماً — ويعيد عددَها."""
    cut = (datetime.fromisoformat(today) - timedelta(days=keep)).date().isoformat()
    n = 0
    for f in os.listdir(_dir()):
        if f.endswith(".json.gz") and f[:10] < cut:
            os.remove(os.path.join(_dir(), f))
            n += 1
    return n


async def snap(now: datetime | None = None) -> dict:
    """لقطةُ اليوم إن لم تكن — {‏bytes · rows} أو سببُ تركها."""
    from app.services.market_session import NY
    from app.services.options_chain import chain
    now = now or datetime.now(NY)
    today = now.astimezone(NY).date().isoformat()
    path = os.path.join(_dir(), f"{today}.json.gz")
    if os.path.exists(path):
        return {"skip": "لقطةُ اليوم موجودة"}
    out, rows = {"date": today, "at": now.isoformat(), "band": BAND, "max_dte": MAX_DTE, "syms": {}}, 0
    for sym in UNIV:
        base = await chain(sym)
        px = (base or {}).get("price")
        if not px:
            continue
        exps = {}
        for e in (base or {}).get("expirations") or []:
            if (e.get("dte") or 0) > MAX_DTE:
                continue
            ch = await chain(sym, e["t"])
            book: dict[float, list] = {}
            for side, i in (("calls", 0), ("puts", 1)):
                for r in (ch or {}).get(side) or []:
                    k = r.get("strike")
                    if not k or abs(k / px - 1) > BAND:
                        continue
                    b = book.setdefault(float(k), [None, None, None, None])
                    b[i], b[2 + i] = r.get("oi"), r.get("iv")
            exps[e["date"]] = [[k, *v] for k, v in sorted(book.items())]
            rows += len(exps[e["date"]])
        out["syms"][sym] = {"price": px, "exp": exps}
    if not rows:
        return {"skip": "لا سلسلةَ اليوم"}
    data = gzip.compress(json.dumps(out, separators=(",", ":")).encode("utf-8"))
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, path)
    return {"bytes": len(data), "rows": rows, "pruned": prune(today)}


def lean(sym: str, day: str, width: dict[str, float]) -> float | None:
    """‏D1222 · ‏H025: أين تميل العقودُ القائمة قرب السعر — (جاما الكول − جاما البوت) ÷ مجموعهما، لعقود 1–10 أيّامٍ ضمن 2.5٪ من السعر.

    ‏width: الحركةُ المتوقَّعة لكلّ انتهاءٍ من ثمن عقديه عند السعر (نسبةً إليه)، وما لم يُقرأ منها يُمدّ بجذر الأيّام. فوق 0.30 تهدأ الحركة، ودون الصفر تتّسع."""
    import math
    from datetime import date
    try:
        with gzip.open(os.path.join(_dir(), f"{day}.json.gz"), "rt", encoding="utf-8") as f:
            z = json.load(f)["syms"].get(sym) or {}
    except (OSError, ValueError, KeyError):
        return None
    width = {e: w for e, w in width.items() if e > day and w > 0}
    if not width or not z.get("price"):
        return None

    def age(e: str) -> int:
        a, b = date.fromisoformat(day), date.fromisoformat(e)
        return max(1, sum(1 for i in range(1, (b - a).days + 1) if (a + timedelta(days=i)).weekday() < 5))
    up = dn = 0.0
    for e, ks in (z.get("exp") or {}).items():
        if not 1 <= (date.fromisoformat(e) - date.fromisoformat(day)).days <= 10:
            continue
        a = e if e in width else max(width)
        v = width[a] * (age(e) / age(a)) ** .5
        for k, c, q, *_ in ks:
            if abs(k / z["price"] - 1) <= .025:
                g = math.exp(-.5 * (math.log(k / z["price"]) / v) ** 2) / v
                up, dn = up + g * (c or 0), dn + g * (q or 0)
    return round((up - dn) / (up + dn), 2) if up + dn else None

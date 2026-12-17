#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها (المالك 2026-12-17: «أريد غداً أن تكون المحفظةُ خضراء سواءٌ كان السوقُ هابطاً أو صاعداً — معقولٌ أنّ راصدَ التنبيهات
على الكون الأمريكيّ عاجزٌ عن اختيار أفضل الصفقات لكلّ اتّجاه؟»): على كلّ تنبيهات الراصد لأجل يومين أو أقلّ بأسعارها الحقيقية، يُختار الاتّجاهُ
بحركة السوق لحظةَ التنبيه — ‏SPY فوق افتتاح يومه ⇐ عقودُ الشراء، ودونه ⇐ عقودُ البيع (وبعتبة 0.3٪) — مقابل عكسه وكلِّ التنبيهات، يوماً يوماً
(الأيّامُ لا الصفقاتُ هي وحدةُ الاستقلال)، والهدفُ ×4 بلا وقف. لا يكتب شيئاً.
"""
import asyncio
import datetime as dt
import sys

sys.path.insert(0, "/app")
from app.services import uoa as U                   # noqa: E402


async def main() -> None:
    import httpx
    r = httpx.get("https://query1.finance.yahoo.com/v8/finance/chart/SPY?range=60d&interval=5m", headers={"User-Agent": "Mozilla/5.0"}, timeout=40)
    res = r.json()["chart"]["result"][0]
    q = res["indicators"]["quote"][0]
    px: dict = {}
    for i, t in enumerate(res["timestamp"]):
        if q["close"][i] is None:
            continue
        u = dt.datetime.fromtimestamp(t, dt.timezone.utc)
        px.setdefault(u.date().isoformat(), []).append((u, q["open"][i], q["close"][i]))

    def spy_move(at: str):
        try:
            u = dt.datetime.fromisoformat(at.replace("Z", "+00:00")).astimezone(dt.timezone.utc)
        except ValueError:
            return None
        bars = px.get(u.date().isoformat())
        if not bars:
            return None
        o = bars[0][1]
        last = [c for (t, _, c) in bars if t <= u]
        return (last[-1] / o - 1) if last and o else None

    today = U._today()
    al = [a for a in U.history() if a.get("entry") and a.get("path") is not None and (a.get("dte") if a.get("dte") is not None else 99) <= 2
          and a.get("src", "live") == "live" and a.get("at")]
    rows = []
    for a in al:
        mv = spy_move(str(a["at"]))
        if mv is None:
            continue
        pct, _, _ = U.sim(a["entry"], a["path"], 3.0, None, (a.get("expiry") or "9999") < today)
        if pct is None:
            continue
        rows.append((str(a.get("date"))[:10], a["type"], mv, pct))
    days = sorted({x[0] for x in rows})
    print(f"تنبيهاتٌ حيّةٌ بأسعارها ووقتها: {len(rows)} · الأيّام {len(days)} ({days[0] if days else '—'} ← {days[-1] if days else '—'})")

    def line(name, xs):
        if not xs:
            print(f"  {name:44s} —"); return
        v = [x[3] for x in xs]
        per = {}
        for d_, _, _, p in xs:
            per.setdefault(d_, []).append(p)
        dd = " · ".join(f"{d_[5:]}:{sum(z) / len(z):+.0f}%({len(z)})" for d_, z in sorted(per.items()))
        green = sum(1 for z in per.values() if sum(z) / len(z) > 0)
        print(f"  {name:44s} n={len(v):4d} · {sum(v) / len(v):+6.1f}% · فوز {100 * sum(1 for p in v if p > 0) / len(v):3.0f}% · أيّامٌ خضراء {green}/{len(per)}\n      {dd}")

    for th in (0.0, 0.003):
        w = [x for x in rows if (x[1] == "call" and x[2] > th) or (x[1] == "put" and x[2] < -th)]
        a_ = [x for x in rows if (x[1] == "call" and x[2] < -th) or (x[1] == "put" and x[2] > th)]
        print(f"══ عتبةُ حركة SPY لحظةَ التنبيه {th * 100:.1f}٪")
        line("مع حركة السوق", w)
        line("عكسَها", a_)
    line("كلُّ التنبيهات", rows)


asyncio.run(main())

#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها (المالك 2026-12-21 بصور المنافس: «تقرير الصفقات غير الاعتيادية ليوم الجمعة — نسبة نجاح 80٪»): هل في الصفقة غير الاعتيادية خبرٌ؟

الفكرةُ التي يقوم عليها المنافسُ ومسارُ التدفّق في صقر: السهمُ يتحرّك بعد التنبيه في اتّجاهه. وتُقاس بالسهم نفسِه لا بالعقد (فلا نموذجَ تسعيرٍ ولا
قمّةَ عقد): من إغلاق شمعة الخمس دقائق التي وقع فيها التنبيه إلى إغلاق اليوم، ثمّ إلى إغلاق اليوم التالي — مطروحاً منه حركةُ السوق (SPY × بيتا السهم)،
وبجهة التنبيه (شراءٌ +، بيعٌ −). وحدةُ القياس السهمُ في اليوم (تنبيهاتُه في اليوم الواحد رأيٌ واحد)، والدلالةُ ‏t بها وبالأيّام.
  ١ كلُّ التنبيهات · ٢ شرائحُ حُدّدت قبل القياس (أكبرُ ربعٍ بالقيمة · الحجمُ عشرةُ أضعاف القائم · أجلُ اليوم والغد · شراءٌ وحده · بيعٌ وحده)
  ٣ صناديقُ المؤشّرات وحدها (بلا طرح السوق) · ٤ جمعةُ المنافس (2026-12-18): اللمسُ عنده والمحقَّقُ بخروجٍ ثابت على راصدنا
لا يكتب شيئاً.
"""
import asyncio
import datetime as dt
import math
import statistics as stt
import sys
from collections import defaultdict

sys.path.insert(0, "/app")
from app.services import uoa as U                   # noqa: E402

IDX = {"SPY", "QQQ", "IWM", "DIA", "^SPX", "TQQQ", "SQQQ", "SOXL", "SOXS", "SMH", "XLF", "XLE", "XLK", "GLD", "SLV", "TLT", "HYG", "EEM", "FXI", "UVXY",
       "VXX", "TNA", "TZA", "SPXL", "SPXS", "UPRO", "SPXU", "KRE", "XBI", "ARKK", "EWZ", "GDX", "USO", "UNG", "LQD", "KWEB", "IBIT", "BITO", "ETHA", "NVDL",
       "TSLL", "MSTU", "MSTX", "XLV", "XLI", "XLU", "XLP", "XLY", "XLC", "XLB", "XOP", "SOXX", "VOO", "RSP", "MSTY", "SVIX", "BOIL", "KOLD", "LABU", "LABD"}


def t(v):
    return stt.mean(v) / (stt.stdev(v) / math.sqrt(len(v))) if len(v) > 2 and stt.stdev(v) > 0 else float("nan")


async def main() -> None:
    import httpx
    al = [a for a in U.history() if a.get("src", "live") == "live" and a.get("at") and a.get("symbol") and a.get("type") in ("call", "put")]
    days = sorted({str(a["date"])[:10] for a in al})
    syms = sorted({a["symbol"] for a in al})
    print(f"تنبيهاتٌ حيّة: {len(al)} · رموز {len(syms)} · أيّام {len(days)} ({days[0]} ← {days[-1]})")
    P: dict = {}
    async with httpx.AsyncClient(timeout=40, headers={"User-Agent": "Mozilla/5.0"}) as c:
        for s in ["SPY"] + [x for x in syms if x != "SPY"]:
            try:
                r = (await c.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?range=60d&interval=5m")).json()["chart"]["result"][0]
                q, off, d = r["indicators"]["quote"][0]["close"], r["meta"]["gmtoffset"], defaultdict(list)
                for ts, px in zip(r["timestamp"], q):
                    if px:
                        x = dt.datetime.fromtimestamp(ts + off, dt.timezone.utc)
                        if 570 <= x.hour * 60 + x.minute < 960:
                            d[x.date().isoformat()].append((ts, px))
                P[s] = dict(d)
            except Exception:                                 # noqa: BLE001
                continue
            await asyncio.sleep(0.12)
    spy = P.get("SPY") or {}
    allD = sorted(spy)
    ret = {s: {allD[i]: p[allD[i]][-1][1] / p[allD[i - 1]][-1][1] - 1 for i in range(1, len(allD)) if p.get(allD[i]) and p.get(allD[i - 1])} for s, p in P.items()}

    def beta(s):
        k = [d for d in ret[s] if d in ret["SPY"]]
        if len(k) < 20:
            return 1.0
        a, b = [ret[s][d] for d in k], [ret["SPY"][d] for d in k]
        ma, mb = stt.mean(a), stt.mean(b)
        return max(-1.0, min(4.0, sum((x - ma) * (y - mb) for x, y in zip(a, b)) / sum((y - mb) ** 2 for y in b)))
    B = {s: beta(s) for s in P}

    def move(s, ts):
        """(إلى إغلاق اليوم، إلى إغلاق اليوم التالي) من إغلاق الشمعة التي فيها ‏ts."""
        d = dt.datetime.fromtimestamp(ts - 5 * 3600, dt.timezone.utc).date().isoformat()
        b = (P.get(s) or {}).get(d)
        i = next((k for k, (u, _) in enumerate(b or []) if u <= ts < u + 300), None)
        if i is None or i >= len(b) - 2:
            return None
        nx = next((x for x in allD if x > d), None)
        n = (P[s].get(nx) or [None])[-1] if nx else None
        return b[-1][1] / b[i][1] - 1, (n[1] / b[i][1] - 1 if n else None)
    rows = []
    for a in al:
        s = a["symbol"]
        if s not in P:
            continue
        ts = dt.datetime.fromisoformat(str(a["at"]).replace("Z", "+00:00")).timestamp()
        m, k = move(s, ts), move("SPY", ts)
        if not m or not k:
            continue
        g = 1 if a["type"] == "call" else -1
        adj = 0.0 if s in IDX else B[s]
        rows.append({"s": s, "d": str(a["date"])[:10], "typ": a["type"], "prem": a.get("prem") or 0, "vo": (a.get("vol") or 0) / max(a.get("oi") or 0, 1),
                     "dte": a.get("dte") if a.get("dte") is not None else 99, "x": g * (m[0] - adj * k[0]) * 1e4,
                     "y": g * (m[1] - adj * k[1]) * 1e4 if m[1] is not None and k[1] is not None else None})
    st = [r for r in rows if r["s"] not in IDX]
    ix = [r for r in rows if r["s"] in ("SPY", "QQQ", "IWM")]
    print(f"مقيسٌ على السهم نفسِه: {len(rows)} تنبيهاً · أسهمٌ {len(st)} · صناديقُ المؤشّرات {len(ix)}")

    def show(name, xs):
        for key, lab in (("x", "إلى إغلاق اليوم"), ("y", "إلى إغلاق الغد")):
            g = defaultdict(list)
            for r in xs:
                if r[key] is not None:
                    g[(r["s"], r["d"])].append(r[key])
            v = [stt.mean(z) for z in g.values()]
            if len(v) < 20:
                print(f"  {name:34s} {lab}: عيّنةٌ صغيرة ({len(v)})"); continue
            dd = defaultdict(list)
            for (_, d), z in g.items():
                dd[d].append(stt.mean(z))
            by = [stt.mean(z) for z in dd.values()]
            print(f"  {name:34s} {lab}: {stt.mean(v):+6.1f} جزءاً من عشرة آلاف (t {t(v):+.2f}) · وسيط {stt.median(v):+5.1f} · أصاب {100 * sum(z > 0 for z in v) / len(v):.0f}%"
                  f" · سهمٌ/يوم {len(v)} · بالأيّام t {t(by):+.2f} ({len(by)})")
    q3 = sorted(r["prem"] for r in st)[int(len(st) * 0.75)] if st else 0
    print("══ ١ الأسهمُ بعد طرح السوق: هل تتحرّك باتّجاه التنبيه؟")
    show("كلُّ التنبيهات", st)
    print("══ ٢ الشرائحُ المحدَّدةُ سلفاً")
    show(f"أكبرُ ربعٍ بالقيمة (≥ {q3 / 1e3:,.0f} ألف)", [r for r in st if r["prem"] >= q3])
    show("الحجمُ ≥ 10 أضعاف القائم", [r for r in st if r["vo"] >= 10])
    show("أجلُ اليوم والغد", [r for r in st if r["dte"] <= 1])
    show("عقودُ الشراء وحدها", [r for r in st if r["typ"] == "call"])
    show("عقودُ البيع وحدها", [r for r in st if r["typ"] == "put"])
    print("══ ٣ SPY · QQQ · IWM بلا طرح")
    show("كلُّ التنبيهات", ix)
    print("══ ٤ جمعةُ المنافس 2026-12-18 على راصدنا (عندهم: 71 صفقة، 61 شراءً؛ لمس +40٪ ‏79٪ و+100٪ ‏51٪)")
    today = U._today()
    fr = [a for a in al if str(a["date"])[:10] == "2026-12-18" and a.get("entry") and a.get("path")]
    for lab, xs in (("كلُّها", fr), ("شراء", [a for a in fr if a["type"] == "call"]), ("بيع", [a for a in fr if a["type"] == "put"]),
                    ("شراءٌ لأجل اليوم", [a for a in fr if a["type"] == "call" and a.get("dte") == 0])):
        if not xs:
            continue
        pk = [a.get("peak_pct") or 0 for a in xs]
        f = lambda tp, sl: [r for r in (U.sim(a["entry"], a["path"], tp, sl, (a.get("expiry") or "9999") < today)[0] for a in xs) if r is not None]      # noqa: E731
        s1, s2, s3 = f(0.4, None), f(1.0, -0.5), f(None, None)
        print(f"  {lab:18s} n={len(xs):4d} · لمس +40٪ {100 * sum(p >= 40 for p in pk) / len(pk):.0f}% · +100٪ {100 * sum(p >= 100 for p in pk) / len(pk):.0f}% · +500٪ {100 * sum(p >= 500 for p in pk) / len(pk):.0f}%"
              f" ‖ المحقَّق: هدف +40٪ بلا وقف {stt.mean(s1):+.0f}% · هدف +100٪ وقف −50٪ {stt.mean(s2):+.0f}% · إلى الإغلاق {stt.mean(s3):+.0f}%")


asyncio.run(main())

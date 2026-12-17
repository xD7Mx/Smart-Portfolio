"""يومُ الفجوة الصاعدة بشموع الساعة (سنتان) — التحقّقُ الثاني لِما وُجد يوميّاً على 22 سنة (‏gapup.py)، وبالدخول متأخّراً أيضاً
(درسُ الارتداد السعوديّ ‏H027: أثرٌ في الافتتاح وحده لا يُدرَك):

  أ) شراءٌ لأجل اليوم عند السعر يومَ فجوةٍ صاعدة ≥ +1٪ والاتّجاهُ البطيءُ هابطٌ عند إغلاق الأمس — الدخولُ عند الافتتاح (9:30)
     وعند إغلاق الشمعة الأولى (10:30) — مقابل الشراء نفسِه في كلّ الأيّام
  ب) مسارُ التدفّق (بيعٌ والاتّجاهُ هابط) يومَ فجوةٍ صاعدة ≥ +0.5٪ مقابل بقيّة أيّامه
الهدفُ ×4 على أعلى الشمعة (وأدناها للبيع)، وإلا الإغلاق؛ بلاك-شولز بتقلّب مؤشّر الخوف للأمس × ‏IVM، وفارقٌ 3٪ لكلّ جهة.

    IVM=1.6 python3 scripts/research/saqr_paths/gapup_hourly.py
"""
import datetime as dt
import os
import sys
import time

import httpx
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from load import bars        # noqa: E402
from paths import bs         # noqa: E402
import paths2 as p2          # noqa: E402

COST = 0.03
IVM = float(os.environ.get("IVM", "1.6"))
NY = dt.timezone(dt.timedelta(hours=-5))
vix, reg, _a, _v = p2.market()
vx = {d: v / 100 for d, v in vix.items()}
vxn = {b["date"]: b["close"] / 100 for b in bars("VXN")}


def hourly(sym):
    r = httpx.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=730d&interval=60m", headers={"User-Agent": "Mozilla/5.0"}, timeout=40)
    res = r.json()["chart"]["result"][0]
    q = res["indicators"]["quote"][0]
    out = {}
    for i, t in enumerate(res["timestamp"]):
        if q["close"][i] is None:
            continue
        ts = dt.datetime.fromtimestamp(t, dt.timezone.utc).astimezone(dt.timezone(dt.timedelta(seconds=res["meta"]["gmtoffset"])))
        out.setdefault(ts.date().isoformat(), []).append((ts.hour * 60 + ts.minute, q["open"][i], q["high"][i], q["low"][i], q["close"][i]))
    return out


def run(bars_day, S_in, t_in, K, iv, call):
    """من دقيقة الدخول ‏t_in (منذ منتصف الليل) إلى 15:45 — ×4 أو الإغلاق."""
    T = lambda m: max(960 - m, 15) / 60 / 8760
    p0 = float(bs(S_in, K, T(t_in), iv, call))
    if p0 <= S_in * 0.0002:
        return None
    for (m, o, h, l, c) in bars_day:
        if m + 60 <= t_in:
            continue
        x = h if call else l
        if float(bs(x, K, T(m + 30), iv, call)) >= 4 * p0:
            return (4 * p0 * (1 - COST)) / (p0 * (1 + COST)) - 1
    c = bars_day[-1][4]
    return (float(bs(c, K, 15 / 60 / 8760, iv, call)) * (1 - COST)) / (p0 * (1 + COST)) - 1


rows = []        # (يوم, رمز, نوعُ الدخول, نوعُ العقد, اتّجاهُ الأمس, فجوة, عائد)
for sym in ("SPY", "QQQ", "IWM"):
    d1 = {b["date"]: b for b in bars(sym)}
    days = sorted(d1)
    prev = {days[i]: days[i - 1] for i in range(1, len(days))}
    H = hourly(sym)
    time.sleep(1)
    for d, bd in sorted(H.items()):
        bd = sorted(x for x in bd if 570 <= x[0] < 960)
        if len(bd) < 6 or d not in prev or d not in d1:
            continue
        dp = prev[d]
        iv = (vxn.get(dp) if sym == "QQQ" else None) or ((vx.get(dp) or 0) * (1.25 if sym != "SPY" else 1.0))
        if not iv:
            continue
        iv *= IVM
        gap = d1[d]["open"] / d1[dp]["close"] - 1
        o0 = bd[0][1]
        for lab, S_in, t_in in (("الافتتاح", o0, 570), ("10:30", bd[0][4], 630)):
            for call in (True, False):
                r = run(bd, S_in, t_in, S_in, iv, call)
                if r is not None:
                    rows.append((d, sym, lab, "call" if call else "put", reg.get(dp, ""), gap, r))
print(f"صفقات {len(rows)} · من {min(r[0] for r in rows)} إلى {max(r[0] for r in rows)} · ‏IVM={IVM}")
mid = sorted({r[0] for r in rows})[len({r[0] for r in rows}) // 2]


def stat(name, xs):
    if len(xs) < 12:
        print(f"  {name:50s} n={len(xs)} — عيّنةٌ صغيرة"); return
    v = np.array([x[6] for x in xs]); h1 = np.array([x[6] for x in xs if x[0] < mid]); h2 = np.array([x[6] for x in xs if x[0] >= mid])
    f = lambda a: f"{a.mean() * 100:+6.1f}%" if len(a) >= 5 else "   —  "
    print(f"  {name:50s} n={len(v):5d} · {v.mean() * 100:+6.1f}% · فوز {(v > 0).mean() * 100:3.0f}% · ×4 {(v > 1).mean() * 100:3.0f}% · النصفان {f(h1)} / {f(h2)}")


for lab in ("الافتتاح", "10:30"):
    C = [r for r in rows if r[2] == lab and r[3] == "call"]
    P = [r for r in rows if r[2] == lab and r[3] == "put"]
    print(f"\n══ الدخولُ عند {lab}")
    stat("أ) شراء · فجوة ≥ +1٪ والاتّجاهُ هابط", [r for r in C if r[5] >= 0.01 and r[4] == "down"])
    stat("   شراء · فجوة ≥ +1٪ (كلُّ اتّجاه)", [r for r in C if r[5] >= 0.01])
    stat("   شراء · فجوة ≥ +1٪ والاتّجاهُ صاعد", [r for r in C if r[5] >= 0.01 and r[4] == "up"])
    stat("   شراء · كلُّ الأيّام (عشوائيّ)", C)
    stat("ب) التدفّق (بيع · هابط) كما هو", [r for r in P if r[4] == "down"])
    stat("   التدفّق يومَ فجوةٍ صاعدة ≥ +0.5٪", [r for r in P if r[4] == "down" and r[5] >= 0.005])
    stat("   التدفّق بلا فجوةٍ صاعدة ≥ +0.5٪", [r for r in P if r[4] == "down" and r[5] < 0.005])
    stat("   بيع · كلُّ الأيّام (عشوائيّ)", P)

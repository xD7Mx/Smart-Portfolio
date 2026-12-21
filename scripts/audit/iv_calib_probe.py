#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها — معايرةُ نموذج التسعير بأسعار الراصد الحقيقية (أساسُ كلّ قياسات الـ22 سنة: النموذجُ يسعّر بمؤشّر الخوف × ‏IVM،
والمنظومةُ رابحةٌ في 95٪ من السنوات عند ×1.6 وتنهار عند ×2.0 — فما المعايرةُ الحقيقية؟). لكلّ تنبيهٍ حيٍّ على SPY وQQQ وIWM لأجل يومين أو أقلّ
وسعرُ تنفيذه في حدود 2٪ من السعر لحظتَه: التقلّبُ الضمنيُّ من سعره الحقيقيّ ÷ مؤشّر الخوف للأمس (‏VXN لـQQQ، و×1.25 لـIWM كما في القياس).
لا يكتب شيئاً.
"""
import asyncio
import datetime as dt
import math
import statistics as stt
import sys

sys.path.insert(0, "/app")
from app.services import uoa as U                   # noqa: E402

N = lambda x: 0.5 * (1 + math.erf(x / math.sqrt(2)))


def bs(S, K, T, s, call):
    if T <= 0 or s <= 0:
        return max(0.0, (S - K) if call else (K - S))
    d1 = (math.log(S / K) + s * s / 2 * T) / (s * math.sqrt(T)); d2 = d1 - s * math.sqrt(T)
    return S * N(d1) - K * N(d2) if call else K * N(-d2) - S * N(-d1)


def implied(px, S, K, T, call):
    lo, hi = 0.01, 5.0
    if bs(S, K, T, hi, call) < px or bs(S, K, T, lo, call) > px:
        return None
    for _ in range(60):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if bs(S, K, T, m, call) < px else (lo, m)
    return (lo + hi) / 2


async def main() -> None:
    import httpx
    H = {"User-Agent": "Mozilla/5.0"}
    intr, daily = {}, {}
    for s in ("SPY", "QQQ", "IWM", "^VIX", "^VXN"):
        if not s.startswith("^"):
            r = httpx.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?range=60d&interval=5m", headers=H, timeout=40).json()["chart"]["result"][0]
            q = r["indicators"]["quote"][0]
            intr[s] = [(dt.datetime.fromtimestamp(t, dt.timezone.utc), q["close"][i]) for i, t in enumerate(r["timestamp"]) if q["close"][i]]
        r = httpx.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?range=3mo&interval=1d", headers=H, timeout=40).json()["chart"]["result"][0]
        daily[s] = {dt.datetime.fromtimestamp(t, dt.timezone.utc).date().isoformat(): c for t, c in zip(r["timestamp"], r["indicators"]["quote"][0]["close"]) if c}
    vdays = sorted(daily["^VIX"])
    rows = []
    for a in U.history():
        sym = a.get("symbol")
        if sym not in intr or a.get("src", "live") != "live" or not a.get("entry") or not a.get("at") or not a.get("strike") or not a.get("expiry"):
            continue
        u = dt.datetime.fromisoformat(str(a["at"]).replace("Z", "+00:00")).astimezone(dt.timezone.utc)
        sp = [c for t, c in intr[sym] if t <= u and t.date() == u.date()]
        if not sp:
            continue
        S, K = sp[-1], float(a["strike"])
        if abs(K / S - 1) > 0.02:
            continue
        exp_close = dt.datetime.fromisoformat(a["expiry"] + "T21:00:00+00:00")
        T = (exp_close - u).total_seconds() / (365 * 86400)
        if T <= 0 or T > 3 / 365:
            continue
        iv = implied(float(a["entry"]), S, K, T, a.get("type") == "call")
        pd_ = max((d for d in vdays if d < u.date().isoformat()), default=None)
        if not iv or not pd_:
            continue
        base = (daily["^VXN"].get(pd_) if sym == "QQQ" else None) or daily["^VIX"][pd_] * (1.25 if sym == "IWM" else 1.0)
        et = u - dt.timedelta(hours=5)                     # نيويورك شتاءً (‏EST)
        rows.append((sym, a.get("type"), abs(K / S - 1), T * 365 * 24, iv / (base / 100), et.hour * 60 + et.minute))
    print(f"تنبيهاتٌ قريبةٌ من السعر بأسعارها الحقيقية: {len(rows)}")
    for name, sel in (("الكلّ", lambda r: True), ("عند السعر (≤ 0.5٪)", lambda r: r[2] <= 0.005), ("0.5–2٪ عن السعر", lambda r: r[2] > 0.005),
                      ("باقٍ ≤ 7 ساعات (يومُ الانتهاء)", lambda r: r[3] <= 7), ("باقٍ > 7 ساعات", lambda r: r[3] > 7),
                      ("SPY", lambda r: r[0] == "SPY"), ("QQQ", lambda r: r[0] == "QQQ"), ("IWM", lambda r: r[0] == "IWM"),
                      ("عقودُ البيع", lambda r: r[1] == "put"), ("عقودُ الشراء", lambda r: r[1] == "call")):
        x = [r[4] for r in rows if sel(r)]
        if len(x) >= 5:
            q = stt.quantiles(x, n=4)
            print(f"  {name:32s} n={len(x):4d} · وسيطُ ‏IVM {stt.median(x):.2f} · الربيعان {q[0]:.2f}–{q[2]:.2f}")
    # ‏D1095: عند السعر (≤ 0.5٪) بحسب ساعة التنبيه بتوقيت نيويورك — تقلّبُ الدخول عند 10:30 هو أكبرُ مجهولٍ في القياس
    print("  ── عند السعر (≤ 0.5٪) بحسب الساعة:")
    for lab, lo, hi in (("9:30–10:30", 570, 630), ("10:30–12:00", 630, 720), ("12:00–14:00", 720, 840), ("14:00–16:00", 840, 960)):
        for dl, f in (("يومُ الانتهاء", lambda r: r[3] <= 7), ("الغدُ فأبعد", lambda r: r[3] > 7)):
            x = [r[4] for r in rows if r[2] <= 0.005 and lo <= r[5] < hi and f(r)]
            if len(x) >= 5:
                q = stt.quantiles(x, n=4)
                print(f"    {lab:12s} {dl:12s} n={len(x):4d} · وسيطُ ‏IVM {stt.median(x):.2f} · الربيعان {q[0]:.2f}–{q[2]:.2f}")


asyncio.run(main())

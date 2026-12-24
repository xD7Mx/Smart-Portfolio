#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها — عقدُ المنافس ساعةَ نشره (المالك 2026-12-24: «المنافس نزل عقد قبل نص ساعة كوين 101»).

ما تقوله مؤشّراتُ المالك على سهمه الآن، وأين السعرُ من المحور ودرجاته، وثمنُ العقد وفرقُه وتداولُه في السلسلة، وما التقطه رادارُنا على السهم نفسِه. لا يكتب شيئاً.
"""
import asyncio
import datetime as dt
import sys
from zoneinfo import ZoneInfo

sys.path.insert(0, "/app")
from app.services import options_chain as OC                        # noqa: E402
from app.services import uoa as U                                   # noqa: E402

NY = ZoneInfo("America/New_York")
SYM, K = "COIN", 101.0


def group(b, m):
    out = {}
    for t, o, h, lo, x, v in b:
        k = t.replace(hour=0, minute=0, second=0) + dt.timedelta(minutes=570 + ((t.hour * 60 + t.minute - 570) // m) * m)
        g = out.get(k)
        out[k] = (k, o, h, lo, x, v) if g is None else (k, g[1], max(g[2], h), min(g[3], lo), x, g[5] + v)
    return [out[k] for k in sorted(out)]


def delta(g):
    _, o, h, lo, c, v = g
    w, body = h - max(o, c) + min(o, c) - lo, abs(c - o)
    r = .5 * (w + 2 * body) / (w + body) if w + body > 0 else .5
    return v * (r or .5) * (1 if c >= o else -1)


def colors(G):
    """لونُ CVD بهايكن آشي ولونُ هايكن آشي للسعر عند آخر شمعة."""
    cum, ho, hp, pc, pp = 0.0, None, None, None, None
    for g in G:
        o, cum = cum, cum + delta(g)
        hc = (o + cum) / 2
        ho, pc = hc if ho is None else (ho + pc) / 2, hc
        c = sum(g[1:5]) / 4
        hp, pp = (g[1] + c) / 2 if hp is None else (hp + pp) / 2, c
    return ("أخضر" if hc > ho else "أحمر"), ("أخضر" if c > hp else "أحمر")


async def bars(c, sym, rng, iv, pre=False):
    z = await c.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range={rng}&interval={iv}&includePrePost={'true' if pre else 'false'}")
    if z.status_code != 200:
        print("  تعذّر", sym, z.status_code)
        return []
    r = (z.json()["chart"]["result"] or [{}])[0]
    q = (r.get("indicators", {}).get("quote") or [{}])[0]
    return [(dt.datetime.fromtimestamp(t, NY), o, h, lo, x, v or 0) for t, o, h, lo, x, v in zip(r.get("timestamp") or [], *(q.get(k, []) for k in ("open", "high", "low", "close", "volume"))) if None not in (o, h, lo, x)]


async def main():
    import httpx
    now = dt.datetime.now(NY)
    print(f"══ {SYM} {K:g} · الآن {now:%Y-%m-%d %H:%M} نيويورك")
    async with httpx.AsyncClient(timeout=20, headers={"User-Agent": "Mozilla/5.0"}) as c:
        b = await bars(c, SYM, "1mo", "5m")
        await asyncio.sleep(1.2)
        p = [x for x in await bars(c, SYM, "1d", "5m", True) if x[0].date() == now.date()]
        await asyncio.sleep(1.2)
        btc = await bars(c, "BTC-USD", "2d", "30m", True)
        await asyncio.sleep(1.2)
    day = max(x[0].date() for x in b)
    y = [x for x in b if x[0].date() == day] if day < now.date() else [x for x in b if x[0].date() == max(z[0].date() for z in b if z[0].date() < day)]
    H, L, C = max(x[2] for x in y), min(x[3] for x in y), y[-1][4]
    P = (H + L + C) / 3
    px = (p or b)[-1][4]
    print(f"إغلاقُ {y[0][0].date()} {C:.2f} (أعلى {H:.2f} أدنى {L:.2f}) · السعرُ الآن {px:.2f} ({100 * (px / C - 1):+.1f}٪) · {'قبل الافتتاح: من ' + format(p[0][1], '.2f') + ' وأعلاه ' + format(max(x[2] for x in p), '.2f') if p else 'لا تداولَ قبل الافتتاح'}")
    print("  الدرجات: " + " · ".join(f"{n} {v:.2f} ({100 * (v / px - 1):+.1f}٪)" for n, v in sorted({"المحور": P, "R1": 2 * P - L, "S1": 2 * P - H, "R2": P + H - L, "S2": P - H + L}.items(), key=lambda z: -z[1])))
    print("  المؤشّر: " + " · ".join(f"{m} د: CVD {a}، هايكن آشي {h}" for m in (15, 30, 60) for a, h in [colors(group(b, m))]))
    ds = sorted({x[0].date() for x in b})[-6:]
    print("  دلتا الأيّام: " + " · ".join(f"{d:%m-%d} {'+' if (z := sum(delta(x) for x in b if x[0].date() == d)) > 0 else ''}{100 * z / max(1, sum(x[5] for x in b if x[0].date() == d)):.1f}٪ (إغلاق {[x for x in b if x[0].date() == d][-1][4]:.2f})" for d in ds))
    if btc:
        print(f"  بتكوين الآن {btc[-1][4]:,.0f} · قبل يوم {btc[max(0, len(btc) - 49)][4]:,.0f} ({100 * (btc[-1][4] / btc[max(0, len(btc) - 49)][4] - 1):+.1f}٪) · CVD 30 د {colors(btc)[0]}، هايكن آشي {colors(btc)[1]}")
    print("══ العقدُ في السلسلة")
    async def chain(t=None):                                         # من المصدر مباشرةً، فلا تُكتب ذاكرةُ الخدمة
        d = await OC._get(f"/v7/finance/options/{SYM}", {"date": t} if t else None)
        res = ((d or {}).get("optionChain") or {}).get("result") or []
        return OC.shape_chain(res[0]) if res else {}
    first = await chain()
    for e in first.get("expirations", [])[:5]:
        await asyncio.sleep(1.2)
        z = await chain(e["t"])
        for side in ("calls", "puts"):
            for r in z.get(side) or []:
                if abs(r["strike"] - K) < .01 or (side == "calls" and abs(r["strike"] - K) <= 1.01):
                    print(f"  {e['date']} (بعد {e['dte']} يوم) {'كول' if side == 'calls' else 'بوت'} {r['strike']:g}: آخر {r['last']} · عرض {r['bid']} · طلب {r['ask']} · تداول {r['volume']} · قائمة {r['oi']} · تقلّب {r['iv']} · {r['pct'] and round(r['pct'])}٪ · آخر صفقة {str(r['last_trade'])[:16]}")
    if not first:
        print("  لا سلسلةَ الآن")
    al = [a for a in U.history() if a.get("symbol") == SYM][-14:]
    print(f"══ رادارُنا على {SYM}: {len(al)} تنبيهاً أخيراً")
    for a in al:
        print("  " + " · ".join(f"{k} {a[k]}" for k in ("at", "type", "strike", "expiry", "entry", "premium", "S") if a.get(k) is not None))


asyncio.run(main())

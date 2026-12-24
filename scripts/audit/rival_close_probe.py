#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها — ماذا صنعت عقودُ المنافس في يومها (المالك 2026-12-24: كوين 100 و101، ثمّ «تسلا كول 395 ينتهي اليوم، وقفي 40، طلبات بـ70»)؟

لكلّ عقد: أسعارُه منذ نشره بالدقائق — متى نُفّذ طلبُه، وأعلاه وأدناه بعدها وآخرُه، وهل بلغ وقفَه أو ضعفَه أوّلاً؛ وسهمُه ومؤشّرُ المالك عليه ساعةَ النشر، وما قاله رادارُنا.
لا يكتب شيئاً."""
import asyncio
import datetime as dt
import sys
from zoneinfo import ZoneInfo

sys.path.insert(0, "/app")
from app.services import uoa as U                                   # noqa: E402

NY = ZoneInfo("America/New_York")
# (السهم، رمزُ العقد، سعرُ التنفيذ، وقتُ النشر، الطلبُ، الوقف)
BOOK = [("COIN", "COIN261231C00100000", 100, "2026-12-22 15:40", 2.10, None), ("COIN", "COIN261231C00101000", 101, "2026-12-24 09:31", 3.27, None), ("TSLA", "TSLA261224C00395000", 395, "2026-12-24 11:30", .70, .40),
        ("MSFT", "MSFT261224C00465000", 465, "2026-12-24 11:54", .20, .01), ("MSTR", "MSTR270122C00080000", 80, "2026-12-22 15:45", 1.00, None)]


async def bars(c, sym, rng, iv):
    z = await c.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range={rng}&interval={iv}")
    await asyncio.sleep(1.2)
    if z.status_code != 200:
        print("  تعذّر", sym, z.status_code)
        return []
    r = (z.json()["chart"]["result"] or [{}])[0]
    q = (r.get("indicators", {}).get("quote") or [{}])[0]
    return [(dt.datetime.fromtimestamp(t, NY), o, h, lo, x, v or 0) for t, o, h, lo, x, v in zip(r.get("timestamp") or [], *(q.get(k, []) for k in ("open", "high", "low", "close", "volume"))) if None not in (o, h, lo, x)]


def color(b, m):
    """لونُ CVD بهايكن آشي ولونُ هايكن آشي للسعر عند آخر شمعةٍ من m دقيقة."""
    G = {}
    for t, o, h, lo, x, v in b:
        k = (t.date(), (t.hour * 60 + t.minute - 570) // m)
        g = G.get(k)
        G[k] = (o, h, lo, x, v) if g is None else (g[0], max(g[1], h), min(g[2], lo), x, g[4] + v)
    cum, ho, hp, pc, pp = 0.0, None, None, None, None
    for k in sorted(G):
        o, h, lo, c, v = G[k]
        w, body = h - max(o, c) + min(o, c) - lo, abs(c - o)
        r = .5 * (w + 2 * body) / (w + body) if w + body > 0 else .5
        a, cum = cum, cum + v * (r or .5) * (1 if c >= o else -1)
        hc, x = (a + cum) / 2, (o + h + lo + c) / 4
        ho, pc = hc if ho is None else (ho + pc) / 2, hc
        hp, pp = (o + x) / 2 if hp is None else (hp + pp) / 2, x
    return f"{'أخضر' if hc > ho else 'أحمر'}/{'أخضر' if x > hp else 'أحمر'}"


async def main():
    import httpx
    print(f"الآن {dt.datetime.now(NY):%Y-%m-%d %H:%M} نيويورك")
    async with httpx.AsyncClient(timeout=20, headers={"User-Agent": "Mozilla/5.0"}) as c:
        for s, sym, k, at, px, stop in BOOK:
            t0 = dt.datetime.strptime(at, "%Y-%m-%d %H:%M").replace(tzinfo=NY)
            z = await bars(c, sym, "5d", "5m")
            if t0.date() == dt.datetime.now(NY).date():
                z = await bars(c, sym, "1d", "1m") or z
            after = [b for b in z if b[0] >= t0]
            print(f"══ {s} {k} · نُشر {at} · طلبُه {px}$" + (f" ووقفُه {stop}$" if stop else ""))
            if not after:
                print("  لا تداولَ مسجَّلاً بعد نشره")
                continue
            i = next((i for i, b in enumerate(after) if b[3] <= px), None) if stop else 0
            if i is None:
                print(f"  لم يُنفَّذ طلبُه: أدناه بعد النشر {min(b[3] for b in after):.2f}$ · آخرُه {after[-1][4]:.2f}$ عند {after[-1][0]:%m-%d %H:%M}")
            else:
                p = after[i:]
                hit = next((("وقفُه" if stop and b[3] <= stop else "ضعفُه", b[0]) for b in p if (stop and b[3] <= stop) or b[2] >= 2 * px), None)
                top, low = max(p, key=lambda b: b[2]), min(p, key=lambda b: b[3])
                print(f"  نُفّذ {p[0][0]:%m-%d %H:%M} · أعلاه {top[2]:.2f}$ ({100 * (top[2] / px - 1):+.0f}٪) {top[0]:%m-%d %H:%M} · أدناه {low[3]:.2f}$ ({100 * (low[3] / px - 1):+.0f}٪) {low[0]:%m-%d %H:%M} · آخرُه {p[-1][4]:.2f}$ ({100 * (p[-1][4] / px - 1):+.0f}٪) {p[-1][0]:%m-%d %H:%M}"
                      f" · أوّلُ ما بلغ: {f'{hit[0]} عند {hit[1]:%m-%d %H:%M}' if hit else 'لا هذا ولا ذاك'}")
            b = await bars(c, s, "1mo", "5m")
            a, y = [x for x in b if x[0] < t0], [x for x in b if x[0].date() < t0.date()]
            y = [x for x in y if x[0].date() == y[-1][0].date()]
            H, L, C = max(x[2] for x in y), min(x[3] for x in y), y[-1][4]
            d0 = [x for x in a if x[0].date() == t0.date()]
            print(f"  السهمُ عند النشر {a[-1][4]:.2f} ({100 * (a[-1][4] / C - 1):+.1f}٪ عن أمس) · المحور {(H + L + C) / 3:.2f}" + (f" · أعلى اليوم حتى النشر {max(x[2] for x in d0):.2f} وأدناه {min(x[3] for x in d0):.2f}" if d0 else "") + f" · آخرُه {b[-1][4]:.2f}"
                  f" · CVD/هايكن آشي: " + " · ".join(f"{m}د {color(a, m)}" for m in (5, 15, 30, 60)))
            al = [x for x in U.history() if x.get("symbol") == s and x.get("date") == at[:10]]
            print(f"  رادارُنا على {s} في يوم النشر: {len(al)} تنبيهاً" + "".join(f"\n    {x['type']} {x['strike']:g} لأجل {x['expiry'][5:]} بـ{x['entry']} عند {dt.datetime.fromisoformat(str(x['at']).replace('Z', '+00:00')).astimezone(NY):%H:%M} · مالٌ {x.get('prem', 0) / 1e6:.2f} مليون · آخرُه ×{x['ticks'][-1][1] / x['entry']:.2f}" for x in al[-14:] if x.get("ticks") and x.get("entry")))


asyncio.run(main())

#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها (‏D1033 — المالك 2026-12-15: «قِس السوقَ السعوديّ»): أدواتُ المنافس المقيسةُ في الأمريكيّ على الأسهم السعودية —
وصقرٌ السعوديُّ يتداول الأسهمَ لا العقود، فالمقياسُ عائدُ السهم نفسِه بعد العمولة (0.155٪ لكلّ جهة) وفارقٍ تقديريّ (0.10٪).

لكلّ سهمٍ في السوق الرئيسة: يوميُّ عشر سنين (ياهو ‏.SR، من الحصّة نفسِها). الإشارات: حجمٌ فوق 150٪ في يومٍ صاعد · ‏MFI ≥ 60 مع ‏RSI فوق خطّه ·
«لولو» المجتمع · انطلاقُ الانضغاط صعوداً · تحوّلُ 5-8-13 صعوداً · نابضُ وايكوف. ومرشّحُ السوق: مؤشّرٌ متساوي الأوزان من الأسهم نفسِها
فوق متوسّطَيه 20 و50 (صاعد) أو بلا مرشّح. والخروج: احتفاظٌ 5 أو 10 أو 20 يوماً، أو جنيٌ ووقف (+5/−3 · +8/−4 · +10/−5) خلال 20 يوماً.
والحظّ: دخولٌ عشوائيٌّ في السهم نفسِه بضعف العدد — والميزةُ فرقُ المتوسّطين سنةً سنة، في نصفي المدّة كلٌّ بذاته.
لا يكتب شيئاً.
    docker exec sp_backend python /app/scripts/audit/sa_signals_probe.py        (مهمّةُ ‏ops: ‏probe)
"""
import asyncio
import math
import random
import sys

sys.path.insert(0, "/app")
import numpy as np                                   # noqa: E402

COST = 0.00155 + 0.0010
GAP = 10
EXITS = [("h5", 5, None, None), ("h10", 10, None, None), ("h20", 20, None, None),
         ("tp5sl3", 20, 0.05, -0.03), ("tp8sl4", 20, 0.08, -0.04), ("tp10sl5", 20, 0.10, -0.05)]


def ema(x, n):
    k, out = 2 / (n + 1), np.empty_like(x)
    out[0] = x[0]
    for i in range(1, len(x)):
        out[i] = out[i - 1] + k * (x[i] - out[i - 1])
    return out


def sma(x, n):
    c = np.cumsum(np.insert(x, 0, 0.0)); out = np.full_like(x, np.nan)
    out[n - 1:] = (c[n:] - c[:-n]) / n
    return out


def rsi(c, n=14):
    d = np.diff(c, prepend=c[0]); up, dn = np.maximum(d, 0), np.maximum(-d, 0)
    au, ad = ema(up, 2 * n - 1), ema(dn, 2 * n - 1)
    return 100 - 100 / (1 + au / np.maximum(ad, 1e-12))


def prev(a, k=1):
    return np.concatenate([np.repeat(a[:1], k), a[:-k]])


def rollmax(x, n):
    out = np.full_like(x, np.nan)
    for i in range(n, len(x)):
        out[i] = x[i - n:i].max()
    return out


def rollmin(x, n):
    out = np.full_like(x, np.nan)
    for i in range(n, len(x)):
        out[i] = x[i - n:i].min()
    return out


def signals(h, l, c, v):
    va20 = sma(v, 20); up = c > prev(c)
    tp = (h + l + c) / 3; mf = tp * v; upm = tp > prev(tp)
    mfi = 100 - 100 / (1 + sma(np.where(upm, mf, 0.0), 14) / np.maximum(sma(np.where(~upm, mf, 0.0), 14), 1e-9))
    r14 = rsi(c); rup = r14 > ema(r14, 9)
    m20 = sma(c, 20); sd = np.sqrt(np.maximum(sma(c * c, 20) - m20 * m20, 0))
    tr = np.maximum(h - l, np.maximum(abs(h - prev(c)), abs(l - prev(c)))); atr = sma(tr, 20)
    sq = ((m20 + 2 * sd) < (m20 + 1.5 * atr)) & ((m20 - 2 * sd) > (m20 - 1.5 * atr))
    mid = (rollmax(h, 20) + rollmin(l, 20)) / 2
    val = ema(np.nan_to_num(c - (mid + m20) / 2), 5)
    fire = ~sq & np.array([sq[max(0, i - 3):i].any() for i in range(len(c))])
    e5, e8, e13, e50 = ema(c, 5), ema(c, 8), ema(c, 13), ema(c, 50)
    stack = (e5 > e8) & (e8 > e13)
    rlo = rollmin(l, 20)
    dval = c * v > 1e6                                     # قيمةُ يومٍ فوق مليون ريال — لا أسهمَ خاملة
    return {
        "vrr150_up": (v > 1.5 * va20) & up & dval,
        "mfi60": (mfi >= 60) & rup & dval,
        "lulu": (mfi >= 60) & rup & (val > prev(val)) & (v > va20) & dval,
        "sqz_fire_up": fire & (val > 0) & (val > prev(val)) & dval,
        "ma_5813_up": stack & ~prev(stack) & (c > e50) & dval,
        "wyckoff_spring": (l < rlo) & (c > rlo) & (v > 1.5 * va20) & (c > prev(c)) & dval,
    }


def gate(idx):
    out, last = [], -10 ** 9
    for i in idx:
        if i - last >= GAP:
            out.append(i); last = i
    return out


def outcome(o, h, l, c, i, hold, tp, sl):
    """دخولٌ بإغلاق يوم الإشارة، وخروجٌ بالقاعدة — العائدُ بعد الكلفة (يُرجع ‏None إن لم يكفِ التاريخ)."""
    if i + hold >= len(c):
        return None
    e = c[i]
    for j in range(i + 1, i + hold + 1):
        if sl is not None and l[j] <= e * (1 + sl):
            px = min(o[j], e * (1 + sl))                   # فجوةٌ دون الوقف: سعرُ الافتتاح
            return px / e - 1 - 2 * COST
        if tp is not None and h[j] >= e * (1 + tp):
            px = max(o[j], e * (1 + tp)) if o[j] > e * (1 + tp) else e * (1 + tp)
            return px / e - 1 - 2 * COST
    return c[i + hold] / e - 1 - 2 * COST


async def main() -> None:
    from app.services import bars as B
    from app.services import tadawul_market as TM
    from app.services.market_data import market_service as M
    from app.services.usage_tracker import can_call, record
    rows, _, _ = TM.usable_rows()
    syms = sorted(rows or {})
    print(f"الأسهم {len(syms)}")
    data = {}
    for s in syms:
        if not can_call("yahoo"):
            print("الحصّةُ نفدت — يتوقّف الجلب"); break
        record("yahoo")
        try:
            b = B.clean_daily(await asyncio.wait_for(M._yahoo()._fetch_chart_points(f"{s}.SR", "10y", "1d"), 30))
        except Exception:                                  # noqa: BLE001
            continue
        b = [x for x in b if x.get("close") and x.get("high") and x.get("low") and x.get("open")]
        if len(b) >= 300:
            data[s] = b
    print(f"لها تاريخٌ كافٍ {len(data)}")
    # المؤشّرُ متساوي الأوزان واتّجاهُه
    rets: dict[str, list] = {}
    for b in data.values():
        for k in range(1, len(b)):
            rets.setdefault(b[k]["date"][:10], []).append(b[k]["close"] / b[k - 1]["close"] - 1)
    days = sorted(rets); lvl = np.cumprod([1 + float(np.clip(np.mean(rets[d]), -0.2, 0.2)) for d in days])
    e20, e50 = ema(lvl, 20), ema(lvl, 50)
    mup = {d: bool(lvl[i] > e20[i] > e50[i]) for i, d in enumerate(days) if i >= 50}
    alld = sorted({b[k]["date"][:10] for b in data.values() for k in range(len(b))}); mid = alld[len(alld) // 2]
    print(f"المدّة {alld[0]} ← {alld[-1]} · النصفان عند {mid}")
    rnd = random.Random(7)
    R: dict = {}                                            # (إشارة, مرشّح, خروج) ⇒ {"real": {سنة: [..]}, "rand": {سنة: [..]}}
    for s, b in data.items():
        o, h, l, c, v = (np.array([float(x.get(k) or 0) for x in b]) for k in ("open", "high", "low", "close", "volume"))
        d = [x["date"][:10] for x in b]
        sg = signals(h, l, c, v)
        pool = list(range(60, len(c) - 21))
        for name, m in sg.items():
            for flt in ("any", "mkt_up"):
                mm = m & np.array([i >= 60 and (flt == "any" or mup.get(d[i], False)) for i in range(len(c))])
                idx = gate(np.flatnonzero(mm))
                if not idx:
                    continue
                k = len(idx)
                rid = sorted(rnd.sample(pool, min(len(pool), 2 * k))) if pool else []
                if flt == "mkt_up":
                    rid = [i for i in rid if mup.get(d[i], False)] or rid
                for ex, hold, tp, sl in EXITS:
                    slot = R.setdefault((name, flt, ex), {"real": {}, "rand": {}})
                    for i in idx:
                        r = outcome(o, h, l, c, i, hold, tp, sl)
                        if r is not None:
                            slot["real"].setdefault(d[i][:4], []).append(r)
                    for i in rid:
                        r = outcome(o, h, l, c, i, hold, tp, sl)
                        if r is not None:
                            slot["rand"].setdefault(d[i][:4], []).append(r)
    print("══ النتائج (المتوسّطُ بعد الكلفة · الميزةُ فوق العشوائيّ في النصفين · ‏t على فروق السنين)")
    out = []
    for key, sl_ in R.items():
        yrs = sorted(set(sl_["real"]) & set(sl_["rand"]))
        if len(yrs) < 6:
            continue
        diff = {y: np.mean(sl_["real"][y]) - np.mean(sl_["rand"][y]) for y in yrs}
        h1 = [diff[y] for y in yrs if y < mid[:4]]; h2 = [diff[y] for y in yrs if y >= mid[:4]]
        def t(a):
            return float(np.mean(a) / (np.std(a, ddof=1) / math.sqrt(len(a)))) if len(a) > 2 and np.std(a) > 0 else 0.0
        allr = [x for y in yrs for x in sl_["real"][y]]
        n1 = sum(len(sl_["real"][y]) for y in yrs if y < mid[:4]); n2 = len(allr) - n1
        out.append((key, len(allr), float(np.mean(allr)), float(np.mean([x > 0 for x in allr])), float(np.mean(h1)) if h1 else None,
                    float(np.mean(h2)) if h2 else None, t(h1), t(h2), n1, n2))
    ok = [r for r in out if r[4] is not None and r[5] is not None and r[4] > 0 and r[5] > 0 and r[6] >= 1.5 and r[7] >= 1.5 and r[8] >= 40 and r[9] >= 40]
    ok.sort(key=lambda r: -min(r[6], r[7]))
    print(f"قِيس {len(out)} مساراً · تفوّق في النصفين (‏t ≥ 1.5 · ‏n ≥ 40 في كلٍّ) {len(ok)}")
    for key, n, m, w, e1, e2, t1, t2, n1, n2 in ok[:25]:
        print(f"  {key} · n={n} متوسّط {m * 100:+.2f}٪ فوز {w:.0%} · الميزة {e1 * 100:+.2f}٪ / {e2 * 100:+.2f}٪ (t={t1:.1f}/{t2:.1f})")
    print("── كلُّ إشارةٍ بأفضل خروجٍ لها بلا مرشّح (للمقارنة):")
    for name in ("vrr150_up", "mfi60", "lulu", "sqz_fire_up", "ma_5813_up", "wyckoff_spring"):
        rs = [r for r in out if r[0][0] == name and r[0][1] == "any"]
        if rs:
            b = max(rs, key=lambda r: min(r[6], r[7]))
            print(f"  {name}: {b[0][2]} · n={b[1]} متوسّط {b[2] * 100:+.2f}٪ · الميزة {(b[4] or 0) * 100:+.2f}٪ / {(b[5] or 0) * 100:+.2f}٪ (t={b[6]:.1f}/{b[7]:.1f})")


asyncio.run(main())

#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها (المالك 2026-12-15 بصور المنافس: عقودُ مؤشّر S&P 500 بـ«قوّة إشارة» ‏+645٪…+1,153٪ وAAPL):
١ تنبيهاتُ الراصد اليوم بأعلى قيمةٍ بلغها كلُّ عقدٍ بعد تنبيهه (مقياسُ المنافس نفسُه: القمّةُ لا الخروج) وما اشتراه مسارُ التدفّق منها.
٢ توزيعُ مقاعد المسار على التاريخ: أعلى ستّةٍ بالقيمة (الحاليّ) مقابلَ عقدٍ أو عقدين لكلّ رمز — بأسعار الراصد الحقيقية وهدفِ المسار.
٣ هل يجلب مصدرُ الخيارات سلسلةَ المؤشّر (‏^SPX) — طلبٌ واحد. لا يكتب شيئاً."""
import asyncio
import sys

sys.path.insert(0, "/app")
from app.services import uoa as U                   # noqa: E402
from app.services import saqr_trader as T          # noqa: E402


def peak(a: dict) -> float | None:
    hs = [r[1] for r in a.get("path") or [] if len(r) > 1 and r[1]]          # المسارُ [اليوم، الأعلى، الأدنى، الإغلاق]
    return max(hs) if hs else None


async def main() -> None:
    d = U.load()
    al = d.get("alerts") or []
    today = U._today()
    st = T.load("us")
    bought = {p["contract"] for p in st["positions"] + (st.get("closed") or []) if p.get("fwd")}
    reg = await U.regime_map()
    print(f"══ ١ تنبيهاتُ اليوم {today} — مرصودةٌ حيّاً {sum(1 for a in al if a.get('date') == today and a.get('src', 'live') == 'live')}")
    for kind in ("put", "call"):
        xs = [a for a in al if a.get("date") == today and a.get("src", "live") == "live" and a.get("type") == kind and a.get("entry")]
        rows = sorted((((peak(a) or a["entry"]) / a["entry"] - 1, a) for a in xs), key=lambda x: -x[0])
        th = {k: sum(1 for r, _ in rows if r * 100 >= k) for k in (100, 200, 300, 500, 1000)}
        print(f"  {kind}: {len(xs)} تنبيهاً · رموزٌ {len({a['symbol'] for a in xs})} · بلغت القمّةُ ≥ " + " · ".join(f"+{k}%:{v}" for k, v in th.items()))
        for r, a in rows[:22]:
            print(f"    {a['symbol']:<6} {a['contract']:<22} {a.get('strike')!s:>8} ينتهي {a.get('expiry')} · تنبيهٌ {a['entry']:.2f} ⇐ قمّةٌ {peak(a) or 0:.2f}"
                  f" ({r * 100:+.0f}%) · قيمةٌ {(a.get('prem') or 0) / 1e3:,.0f} ألف · حجم {a.get('vol')} / {a.get('oi')} · {U.with_regime(a, reg) or '—'}"
                  f"{' · اشتراه المسار' if a['contract'] in bought else ''}")

    for ln in st.get("log") or []:
        if str(ln.get("at") or "")[:10] == today and ln.get("kind") == "sell":
            print(f"  سجلُّ البيع {str(ln.get('at'))[11:16]}: {ln.get('text')}")
    print("\n══ ٢ مقاعدُ المسار (ستّةٌ في اليوم بأعلى قيمة) — مع السوق، بهدف المسار (البيعُ +300٪ · الشراءُ +100٪) بلا وقف")
    w = [a for a in al if a.get("src", "live") == "live" and a.get("entry") and a.get("path") is not None and U.with_regime(a, reg) == "with"]
    days = sorted({a["date"] for a in w})
    mid = days[len(days) // 2] if days else ""

    def ret(a: dict) -> float | None:
        p, _, _ = U.sim(a["entry"], a["path"], 3.0 if a["type"] == "put" else 1.0, None, (a.get("expiry") or "9999") < today)
        return p
    for name, per in (("الحاليّ: أعلى ستّةٍ بالقيمة", 99), ("عقدٌ واحدٌ لكلّ رمز", 1), ("عقدان لكلّ رمز", 2)):
        out = []
        for day in days:
            if day >= today:
                continue
            seen: dict[str, int] = {}
            n = 0
            for a in sorted((a for a in w if a["date"] == day), key=lambda a: -(a.get("prem") or 0)):
                if n >= T.FWD_MAX_DAY:
                    break
                if seen.get(a["symbol"], 0) >= per:
                    continue
                r = ret(a)
                if r is None:
                    continue
                seen[a["symbol"]] = seen.get(a["symbol"], 0) + 1
                n += 1
                out.append((day, r))
        if not out:
            continue
        v = [r for _, r in out]; h1 = [r for d_, r in out if d_ < mid]; h2 = [r for d_, r in out if d_ >= mid]
        print(f"  {name}: {len(v)} صفقةً في {len({d_ for d_, _ in out})} يوماً · متوسّط {sum(v) / len(v):+.1f}% · فوز {100 * sum(1 for x in v if x > 0) / len(v):.0f}%"
              f" · بـ200$ للصفقة {sum(v) * 2:+,.0f}$ · النصفان {(sum(h1) / len(h1) if h1 else 0):+.1f}% / {(sum(h2) / len(h2) if h2 else 0):+.1f}%")

    print("\n══ ٣ سلسلةُ المؤشّر ‎^SPX‎ من مصدر الخيارات (طلبٌ واحد)")
    from app.services.options_chain import chain
    ch = await chain("^SPX")
    if not ch:
        print("  لا سلسلة — المصدرُ لا يعيد المؤشّر")
        return
    px = ch.get("price") or ch.get("spot") or ch.get("S")
    puts = ch.get("puts") or []
    print(f"  الأجلُ {ch.get('expiry')} · السعر {px} · عقودُ البيع {len(puts)} · المفاتيح {sorted(ch.keys())[:12]}")
    near = [r for r in puts if px and 0.98 * px <= (r.get("strike") or 0) <= px]
    for r in sorted(near, key=lambda r: -(r.get("strike") or 0))[:8]:
        print(f"    {r.get('contract')} · {r.get('strike')} · طلب {r.get('bid')} / عرض {r.get('ask')} · حجم {r.get('volume') or r.get('vol')} · قائم {r.get('oi') or r.get('openInterest')}")


asyncio.run(main())

#!/usr/bin/env python3
"""‏D1013 كاشفٌ للقراءة وحدها: عقدُ ORCL ‎102C‎ (ينتهي 11 ديسمبر) الذي ضاعف منافسُ المالك فيه ‎200%‎ — ماذا رأى صقرٌ الأمريكيُّ ولماذا لم يدخل.
يقرأ: شموعَ ORCL والعقد (يوميّ · ‎5m‎)، وإعداداتِ صقر وبوّاباته، وما سجّله عن ORCL في سجلّه وإشاراته، وموقعَ ORCL في المسح ودفتر العقود. لا يكتب شيئاً."""
import asyncio
import json
import sys
from datetime import datetime, timezone

sys.path.insert(0, "/app")
from app.services import chart_scan as CS          # noqa: E402
from app.services import saqr_trader as T          # noqa: E402
from app.services.market_data import market_service as M   # noqa: E402


def ts(b):
    t = b.get("time") or b.get("t") or b.get("date")
    if isinstance(t, (int, float)):
        return datetime.fromtimestamp(t if t < 1e12 else t / 1000, tz=timezone.utc).strftime("%m-%d %H:%M")
    return str(t)[:16]


async def bars(sym, tf, n):
    try:
        b = await asyncio.wait_for(M.get_bars(sym, tf), 40) or []
    except Exception as e:                         # noqa: BLE001
        return f"تعذّر: {type(e).__name__}: {str(e)[:80]}"
    return [(ts(x), x.get("open"), x.get("high"), x.get("low"), x.get("close"), x.get("volume")) for x in b[-n:]]


async def main():
    print("══ ORCL يوميّ (آخر 25) ══")
    for r in (await bars("ORCL", "1d", 25) if True else []):
        print("  ", r)
    print("══ ORCL ‎1h‎ (آخر 40) ══")
    for r in await bars("ORCL", "1h", 40):
        print("  ", r)
    for k in ("ORCL261211C00102000", "ORCL261211C00100000", "ORCL261211C00105000"):
        print(f"══ {k} ‎1d‎ ══")
        r = await bars(k, "1d", 15)
        print("  ", r if isinstance(r, str) else "\n   ".join(map(str, r)))
        print(f"══ {k} ‎1h‎ ══")
        r = await bars(k, "1h", 40)
        print("  ", r if isinstance(r, str) else "\n   ".join(map(str, r)))
    st = T.load("us") or {}
    print("══ صقر الأمريكيّ ══")
    print("  الإعدادات:", json.dumps(st.get("settings") or {}, ensure_ascii=False)[:900])
    print("  النقد:", st.get("cash"), "· مراكز:", len(st.get("positions") or []), "· مغلقة:", len(st.get("closed") or []))
    print("  البوّابات:", json.dumps(st.get("gates") or [], ensure_ascii=False)[:900])
    for c in (st.get("closed") or [])[-8:]:
        print("  مغلق:", c.get("contract"), c.get("opened", "")[:10], "→", c.get("closed_at", c.get("closed", ""))[:10] if isinstance(c.get("closed_at", c.get("closed")), str) else "", c.get("pl_pct"), c.get("reason"))
    print("══ ما قيل عن ORCL في السجلّ والإشارات ══")
    for l in st.get("log") or []:
        if "ORCL" in json.dumps(l, ensure_ascii=False):
            print("  سجلّ:", l.get("at", "")[:16], l.get("kind"), str(l.get("text"))[:300])
    for s in st.get("signals") or []:
        if "ORCL" in json.dumps(s, ensure_ascii=False):
            print("  إشارة:", json.dumps(s, ensure_ascii=False)[:400])
    print("  آخرُ عشر سجلّات:")
    for l in (st.get("log") or [])[:10]:
        print("   ", l.get("at", "")[:16], l.get("kind"), str(l.get("text"))[:220])
    d = CS.load("us") or {}
    print("══ المسح الأمريكيّ ══", d.get("at"), "· الكون", d.get("universe"), "· قُرئ", d.get("read"), "· فرص", len(d.get("items") or []))
    for x in d.get("items") or []:
        if x.get("symbol") == "ORCL":
            print("  ORCL فرصة:", json.dumps({k: x.get(k) for k in ("setup", "side", "quality", "horizon", "rr", "where", "algo", "fund", "council")}, ensure_ascii=False)[:900])
    for x in d.get("rejected") or []:
        if x.get("symbol") == "ORCL":
            print("  ORCL مرفوض:", json.dumps(x, ensure_ascii=False)[:500])
    print("══ آخرُ الإشارات (لماذا لا يدخل) ══", len(st.get("signals") or []))
    from collections import Counter
    why = Counter()
    for s in st.get("signals") or []:
        w = str(s.get("why") or s.get("verdict") or "")[:90]
        why[w] += 1
    for w, n in why.most_common(12):
        print(f"   {n}× {w}")
    for s in (st.get("signals") or [])[:6]:
        print("   ", json.dumps({k: s.get(k) for k in ("at", "sym", "contract", "verdict", "why")}, ensure_ascii=False)[:300])
    try:
        from app.services import option_picks as OP
        for b_ in OP.book_budgets():
            bb = OP.book_load(b_) or {}
            items = bb.get("items") or bb.get("open") or []
            print(f"══ دفتر العقود ({b_}$) ══", bb.get("at") or bb.get("updated"), "· بنود", len(items), "· مفاتيح", list(bb)[:12])
            for it in items[:6]:
                print("   ", json.dumps({k: it.get(k) for k in ("symbol", "contract", "opened", "score", "status", "dte", "ask", "why")}, ensure_ascii=False)[:300])
    except Exception as e:                         # noqa: BLE001
        print("  الدفتر تعذّر:", type(e).__name__, e)
    try:
        bk = None
        print("══ دفتر العقود ══", type(bk).__name__)
        if isinstance(bk, dict):
            for k, v in bk.items():
                if "ORCL" in json.dumps(v, ensure_ascii=False)[:100000]:
                    print("  ORCL في الدفتر:", k, json.dumps(v, ensure_ascii=False)[:300])
    except Exception as e:                         # noqa: BLE001
        print("  الدفتر تعذّر:", e)


asyncio.run(main())

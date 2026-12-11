#!/usr/bin/env python3
"""‏D1007 كاشفٌ للقراءة وحدها: ماذا تقول بطاقاتُ الفرص والعقود فعلاً — نصوصُ «لماذا» وأسبابُ الفرصة وأصواتُ الخوارزمية وسطورُ الشواهد،
بأطوالها، لتُختصر على ما يقوله الخادم لا على ما يُظنّ. لا يكتب شيئاً."""
import sys

sys.path.insert(0, "/app")
from app.services import chart_scan as CS        # noqa: E402
from app.services import saqr_trader as T        # noqa: E402

for m in ("sa", "us"):
    d = CS.load(m) or {}
    items = d.get("items") or []
    print(f"\n══ فرص {m}: {len(items)} ══")
    for x in items[:3]:
        print(f"• {x.get('symbol')} · {x.get('setup')} · {x.get('where')} · weekly={x.get('weekly')}")
        for r in (x.get("reasons") or [])[:6]:
            print(f"   سبب[{len(r)}]: {r}")
        for v in ((x.get("algo") or {}).get("votes") or []):
            print(f"   صوت {v.get('name')}[{len(v.get('say') or '')}]: {v.get('say')}")
        for mm in ((x.get("council") or {}).get("members") or [])[:8]:
            print(f"   شاهد {mm.get('role')}[{len(mm.get('say') or '')}]: {mm.get('say')}")
        lk = x.get("link") or {}
        if lk.get("link"):
            print(f"   الرابط[{len(lk['link'])}]: {lk['link']}")
    st = T.load(m) or {}
    pos = st.get("positions") or []
    print(f"\n══ مراكز {m}: {len(pos)} ══")
    for p in pos[:4]:
        print(f"• {p.get('symbol')} {p.get('kind')} {p.get('type')}")
        for w in (p.get("why") or [])[:8]:
            print(f"   لماذا[{len(w)}]: {w}")

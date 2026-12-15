#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها: مراكزُ صقر الأمريكيّ المفتوحة وصفقاتُه المغلقة اليوم — العقدُ والمسارُ والكميةُ وسعرُ الدخول والكلفةُ والهدفُ
والأجلُ وسعرُ الطلب الآن والنتيجة. لا يكتب شيئاً."""
import sys
from datetime import datetime, timezone

sys.path.insert(0, "/app")
from app.services import saqr_trader as T          # noqa: E402

st = T.load("us")
path = lambda p: "زخم" if p.get("vol") else "تدفّق" if p.get("fwd") else "اتّجاه" if p.get("trend") else "أخرى"
print(f"النقد {st['cash']:.2f} · مفتوحة {len(st['positions'])} · مغلقة {len(st.get('closed') or [])}")
for p in st["positions"]:
    val = T.mark_of(p)
    print(f"  [{path(p)}] {p.get('contract')} · {p.get('type')} {p.get('strike')} · ينتهي {p.get('expiry')} · {p.get('qty')} × {p.get('entry_px')}"
          f" = {p.get('cost'):.2f}$ · الهدف ×{p.get('take_x')} · الطلب الآن {p.get('bid')} · القيمة {val:.2f}$ ({(val / p['cost'] - 1) * 100 if p.get('cost') else 0:+.1f}%) · {str(p.get('opened'))[11:16]}")
today = datetime.now(timezone.utc).date().isoformat()
for c in st.get("closed") or []:
    if str(c.get("closed") or "")[:10] == today:
        print(f"  مغلقة [{path(c)}] {c.get('contract')} · {c.get('reason_ar')} · {c.get('pl'):+.2f}$ ({c.get('pl_pct'):+.1f}%)")

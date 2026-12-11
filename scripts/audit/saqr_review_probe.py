#!/usr/bin/env python3
"""مراجعةُ المشرف اليومية (للقراءة وحدها): صقرٌ الأمريكيُّ — الرصيدُ والمراكزُ والمغلقةُ وأسبابُها، والإشاراتُ وأسبابُها، والصيدُ الأخير؛
والصفقاتُ غيرُ الاعتيادية إن نُشرت؛ واستهلاكُ حصّة ياهو. لا يكتب شيئاً."""
import json
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone

sys.path.insert(0, "/app")
from app.services import saqr_trader as T  # noqa: E402

st = T.load("us")
now = datetime.now(timezone.utc)
d1, d7 = (now - timedelta(days=1)).isoformat(), (now - timedelta(days=7)).isoformat()
print("══ صقر الأمريكيّ")
print("رأسُ المال", st.get("capital"), "· النقد", st.get("cash"), "· مراكز", len(st.get("positions") or []), "· مغلقة", len(st.get("closed") or []),
      "· يعمل", st.get("on"), "· بدأت", st.get("started"))
print("الإعدادات:", json.dumps(st.get("settings"), ensure_ascii=False))
for p in st.get("positions") or []:
    print("  مركز:", p.get("contract"), "دخول", p.get("entry_px"), "كلفة", p.get("cost"), "الآن", p.get("bid"), "ربح", p.get("pl"), p.get("pl_pct"), "مصدر", p.get("src"))
for lbl, since in (("آخر يوم", d1), ("آخر أسبوع", d7)):
    cl = [c for c in st.get("closed") or [] if (c.get("closed") or "") >= since]
    print(f"المغلقة {lbl}: {len(cl)} · المحقَّق {round(sum(c.get('pl') or 0 for c in cl), 2)}")
    for c in cl[-10:]:
        print("   ", c.get("contract"), c.get("pl"), c.get("pl_pct"), c.get("reason_ar"))
sig = [s for s in st.get("signals") or [] if (s.get("at") or "") >= d1]
print(f"الإشاراتُ آخر يوم: {len(sig)} ·", dict(Counter(s.get("verdict") for s in sig)))
why = Counter(str(s.get("why") or "")[:70] for s in sig if s.get("verdict") == "refused")
for w, n in why.most_common(8):
    print(f"   {n}× {w}")
print("الصيد:", json.dumps(st.get("hunt_meta"), ensure_ascii=False)[:500])
for g in (st.get("log") or [])[-8:]:
    print("  سجلّ:", str(g.get("at"))[:16], g.get("kind"), str(g.get("text"))[:150])
try:
    from app.services import uoa
    v = uoa.view(5)
    print("══ الصفقاتُ غيرُ الاعتيادية:", json.dumps(v.get("stats", {}).get("all", {}), ensure_ascii=False)[:400], "· الماضي", v.get("bf"))
except Exception as e:                                            # noqa: BLE001
    print("══ الصفقاتُ غيرُ الاعتيادية: غيرُ منشورةٍ بعد على الخادم", type(e).__name__)
from app.services import usage_tracker as UT  # noqa: E402
print("══ الحصّة:", {k: UT.used(k) if hasattr(UT, "used") else None for k in ("yahoo", "yahoo_live")}, "الحدّ", UT.limit_for("yahoo"))

#!/usr/bin/env python3
"""‏D1013/D1014 كاشفٌ للقراءة وحدها بعد النشر: هل اشتقّ صقرٌ الأمريكيُّ العقودَ من فرص اليوم (‏hunt_meta.from_opps) وما إشاراتُه الأخيرة،
وهل سجّل راصدُ الصفقات غير الاعتيادية تنبيهاتٍ ولوحةَ نتائجه. لا يكتب شيئاً."""
import json
import sys

sys.path.insert(0, "/app")
from app.services import saqr_trader as T          # noqa: E402
from app.services import uoa as U                   # noqa: E402

st = T.load("us")
print("══ صقر الأمريكيّ ══")
print("hunt_meta:", json.dumps(st.get("hunt_meta"), ensure_ascii=False)[:600])
print("cash:", st.get("cash"), "positions:", len(st.get("positions") or []), "closed:", len(st.get("closed") or []))
for p in (st.get("positions") or [])[-5:]:
    print("  مركز:", p.get("contract"), p.get("src"), p.get("entry_px"), (p.get("why") or [""])[0][:120])
print("── آخر الإشارات ──")
for s in (st.get("signals") or [])[-12:]:
    print("  ", s.get("at", "")[:16], s.get("sym"), s.get("verdict"), str(s.get("why"))[:140])
print("── آخر السجلّ ──")
for g in (st.get("log") or [])[-8:]:
    print("  ", g.get("at", "")[:16], g.get("kind"), str(g.get("text"))[:160])
print("══ الصفقات غير الاعتيادية ══")
v = U.view(15)
print("at:", v.get("at"), "job:", v.get("job"))
print("stats.all:", json.dumps(v["stats"]["all"], ensure_ascii=False))
for a in v["alerts"]:
    print("  ", a["symbol"], a["type"], a["strike"], a["expiry"], "vol", a["vol"], "oi", a["oi"], "prem", a["prem"], "entry", a["entry"], "peak%", a.get("peak_pct"), "rule", a.get("rule_pct"))

#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها: لكلّ صفقةٍ أغلقها صقر اليوم — سعرُ بيعها ووقتُه، وعيّناتُ الراصد للعقد نفسِه حول ذلك الوقت (‏ticks منذ D1041)،
وشمعةُ يومه — ليُعرف أكان سعرُ البيع سعرَ السوق أم غيابَ تسعير. لا يكتب شيئاً."""
import sys

sys.path.insert(0, "/app")
from app.services import saqr_trader as T          # noqa: E402
from app.services import uoa as U                   # noqa: E402

st = T.load("us")
today = U._today()
al = {}
for a in U.load().get("alerts") or []:
    al.setdefault(a["contract"], []).append(a)
for c in st.get("closed") or []:
    if str(c.get("closed") or "")[:10] != today:
        continue
    print(f"══ {c['contract']} · بيع {c.get('exit_px')} عند {str(c.get('closed'))[11:16]} · {c.get('reason')} · {c.get('pl'):+.2f}$ · آخرُ طلبٍ محفوظ {c.get('bid')}")
    for a in al.get(c["contract"], []):
        tk = a.get("ticks") or []
        print(f"   تنبيه {a.get('date')} {a.get('entry')} · الشمعة {(a.get('path') or [None])[-1]} · عيّنات {len(tk)}: {tk[-12:]}")
for p in st["positions"]:
    print(f"══ مفتوح {p['contract']} · الطلب {p.get('bid')} · {p.get('marked')}")

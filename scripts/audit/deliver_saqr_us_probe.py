#!/usr/bin/env python3
"""كاشفُ صقر الأمريكيّ على الخادم — قارئٌ فقط: يقرأ الدفترَ وآخرَ قرارات الصيد ولا يكتب شيئاً.

    docker exec sp_backend python /app/scripts/audit/deliver_saqr_us_probe.py

يقيس أين يقف الصيدُ: رأسُ المال والنقدُ والمقاعدُ وميزانيةُ الصفقة، والمراكزُ القائمة، ودفترُ «عقود الخيارات» وتوصياتُه، وفرصُ اليوم
بموافقة صقر الكاملة ودرجاتُ خوارزميّتها، وأسبابُ الرفض في آخر دورةٍ مجمّعةً بعددها.
"""
import collections
import json
import sys

sys.path.insert(0, "/app")
from app.services import saqr_trader as T  # noqa: E402
from app.services import option_picks as OP  # noqa: E402
from app.services import saqr_council as CN  # noqa: E402
from app.services import chart_scan as CS  # noqa: E402

st = T.load("us")
c = T.cfg(st)
eq = T.equity(st)
frac, seats0 = T.tier(eq)
seats, budget = T.seats_budget(st, eq, frac, seats0)
print(f"رأسُ المال {eq:,.2f}$ · النقد {st.get('cash', 0):,.2f}$ · المقاعد {seats} · ميزانيةُ الصفقة {budget:,.2f}$ · "
      f"حدُّ الصفقة {c.get('per_trade')} · أقصى المراكز {c.get('max_positions')} · آليّ {c.get('auto')} · الوضع {c.get('mode')}")
print(f"المراكز القائمة: {len(st.get('positions') or [])}")
for p in st.get("positions") or []:
    print(f"  · {p.get('symbol')} {p.get('contract') or ''} كمية {p.get('qty')} كلفة {p.get('cost')}")
print(f"أوامرٌ معلّقة: {len(st.get('orders') or [])}")
print(f"دفاترُ العقود: {OP.book_budgets()}")
bk, recs = T.book_for(budget)
print(f"الدفترُ المستعمل: {bk} · توصياتٌ قائمة: {len(recs)}")
for r in recs[:10]:
    print(f"  · {r.get('symbol')} {r.get('type')} {r.get('contract')} درجة {(r.get('card') or {}).get('score')}")
opps = CN.opportunities("us")
scan = CS.fresh("us") or {}
items = scan.get("items") or []
print(f"مسحُ الرسم: {len(items)} فرصة · بموافقة صقر الكاملة: {len(opps)}")
g = collections.Counter(((x.get("algo") or {}).get("grade_ar") or "—") for x in items)
print("  درجاتُ الخوارزمية في المسح:", dict(g))
g2 = collections.Counter(((x.get("algo") or {}).get("grade_ar") or "—") for x in opps.values())
print("  ودرجاتُها في الموافَق عليها:", dict(g2))
v = collections.Counter(((x.get("council") or {}).get("verdict") or "—") for x in items)
print("  أحكامُ صقر في المسح:", dict(v))
print("آخرُ دورة صيد:", json.dumps(st.get("hunt_meta") or {}, ensure_ascii=False))
why = collections.Counter()
for s in st.get("signals") or []:
    w = str(s.get("why") or "")
    key = w.split("—")[0].split("(")[0].strip()[:70]
    why[(s.get("verdict"), key)] += 1
print("أسبابُ القرار في آخر دورة:")
for (vd, k), n in why.most_common(15):
    print(f"  {n:>3} × [{vd}] {k}")
day = st.get("day") or {}
print(f"اليوم: صفقاتٌ جديدة {day.get('new')} · محقّق {day.get('pl')}")
closed = st.get("closed") or st.get("history") or []
print(f"صفقاتٌ مغلقة في الدفتر: {len(closed)}")

#!/usr/bin/env python3
"""كاشفٌ للقراءة وحدها: أداءُ صقر الأمريكيّ منذ أوّل دفتر — كلُّ نسخةٍ من المحفظة (العاملةُ وما في الأرشيف) بصفقاتها ومساراتها، وصفقاتُ الحساب التجريبيّ:
النسخُ المجرَّبة والعقدُ اليوميّ من الرادار وامتحانُ العقدين. ودفاترُ الحساب الأساسيّ لا يُقرأ منها شيء. لا يكتب شيئاً."""
import glob
import json
import os
import sys
from collections import defaultdict

sys.path.insert(0, "/app")
from app.services import broker_drill_idx as DI  # noqa: E402
from app.services import broker_hunt as BH  # noqa: E402
from app.services import saqr_trader as T  # noqa: E402

AR = {"fwd": "التدفق", "gap": "الفجوة", "trend": "الاتجاه", "vol": "زخم الحجم", "dip": "الارتداد", "rng": "النطاق", "day": "اليومي"}
path = lambda c: next((v for k, v in AR.items() if c.get(k)), "الاختيار الأول" if c.get("src") == "saqr" else str(c.get("src") or "يدوي"))   # noqa: E731
tot, seen = defaultdict(lambda: [0, 0, 0.0]), set()


def book(name: str, st: dict) -> None:
    if st.get("acct") == "live":
        print(f"── {name}: دفترُ الحساب الأساسيّ — لا يُقرأ")
        return
    cl = sorted(st.get("closed") or [], key=lambda c: str(c.get("closed")))
    print(f"── {name}: بدأ {str(st.get('started'))[:10]} برأس مال {st.get('capital')} · النقد {round(st.get('cash') or 0, 2)} · مفتوحة {len(st.get('positions') or [])} · مغلقة {len(cl)}"
          f" · الصافي {round(sum(c.get('pl') or 0 for c in cl), 2)}")
    for c in cl:
        key = (c.get("id"), str(c.get("closed")), c.get("contract"))
        dup = key in seen
        seen.add(key)
        if not dup:
            t = tot[path(c)]
            t[0] += 1; t[1] += (c.get("pl") or 0) > 0; t[2] += c.get("pl") or 0      # noqa: E702
        print(f"     {str(c.get("opened"))[:16]}→{str(c.get("closed"))[:16]} [{path(c)}] {c.get('contract')} · كلفة {c.get('cost')} · {c.get('pl')}$ ({c.get('pl_pct')}%) · {c.get('reason_ar')}{' · مكرّرة' if dup else ''}")


for m in ("us", "own", "lab"):
    try:
        p = T._path(m)
        if os.path.exists(p):
            book(f"العاملة {m}", json.load(open(p, encoding="utf-8")))
    except Exception as e:                                        # noqa: BLE001
        print("تعذّر", m, type(e).__name__)
for f in sorted(glob.glob(os.path.join(os.path.dirname(T._path("us")), "archive", "*.json"))):
    n = os.path.basename(f)
    if n.startswith("lab") or "sa" in n.split("-")[0].split("_"):
        print("── أرشيف", n, "(تاريخُ السوق أو السعوديّ) — لا يُعدّ")
        continue
    try:
        book("أرشيف " + n, json.load(open(f, encoding="utf-8")))
    except Exception as e:                                        # noqa: BLE001
        print("تعذّر", n, type(e).__name__)
print("══ بحسب المسار (صفقاتٌ لا تتكرّر):", {k: f"{v[0]} · ربحت {v[1]} · {v[2]:+.2f}$" for k, v in tot.items()})
st = T.load("us")
for k, L in (st.get("lab") or {}).items():
    r = [x.get("bk", x) for x in L.get("rows") or []]
    d = [x for x in r if x.get("pl") is not None]
    print(f"══ الحساب التجريبيّ · {k}: صفوف {len(r)} · مغلقة {len(d)} · ربحت {sum(x['pl'] > 0 for x in d)} · {round(sum(x['pl'] for x in d), 2)}$")
print("══ عقدُ الرادار اليوميّ:", json.dumps(BH.view(), ensure_ascii=False)[:600])
print("══ امتحانُ العقدين:", json.dumps(DI.view(), ensure_ascii=False)[:900])

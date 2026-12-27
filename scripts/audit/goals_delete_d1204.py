#!/usr/bin/env python3
"""حارسُ D1204 (المالك 2026-12-27): «اجعل الأهداف الاستثمارية قابلةً للحذف».

الثلاثةُ المدمجةُ (المليون · صافي الربح · استرداد رأس المال) كانت تُعدَّل ولا تُحذف. فالمحذوفُ يُحفظ على الخادم، ولا يعود
بتعديل هدفٍ آخر، وهدفُه باقٍ ليُستعاد كما كان، والمحادثةُ لا تذكره. والشاشةُ يقيسها dash_main_d1188.mjs (البند ٩).

    python3 scripts/audit/goals_delete_d1204.py
"""
import asyncio
import os
import pathlib
import sys
import tempfile

tmp = tempfile.mkdtemp()
os.environ["LASTGOOD_PATH"], os.environ["SP_STATE_DIR"] = tmp + "/lg.json", tmp
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "backend"))
from app.api.v1.endpoints import goals as G  # noqa: E402
from app.services import ai_chat_rules as R  # noqa: E402

G._BUILTIN_PATH = tmp + "/goals_builtin.json"
fail = 0


def check(ok, label, det=""):
    global fail
    fail = fail or int(not ok)
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {det}" if det else ""))


save = lambda **p: asyncio.run(G.save_builtin_config(p, None))  # noqa: E731
say = lambda g=(): R._goals_answer("ما اهداف المحفظة", {"الأهداف": list(g), "المحفظة": {"إجمالي الثروة": 60000}, "مقاييس المخاطر": {"net_profit": 900}})  # noqa: E731
check(G._load_builtin_cfg()["hidden"] == [], "١ الأصلُ: لا محذوف")
save(million_target=750000)
save(hidden=["million", "غير معروف"])
c = G._load_builtin_cfg()
check(c["hidden"] == ["million"] and c["million_target"] == 750000, "٢ المحذوفُ يُحفظ وهدفُه باقٍ، والاسمُ الغريبُ يُهمل", str(c))
save(growth_target_pct=50)
check(G._load_builtin_cfg()["hidden"] == ["million"], "٣ وتعديلُ هدفٍ آخر لا يعيد المحذوف")
a = say() or ""
check("المليون" not in a and "استرداد رأس المال" in a, "٤ والمحادثةُ لا تذكر ما حُذف", a.splitlines()[0] if a else "—")
save(hidden=["million", "income", "growth"])
check((say() or "").startswith("لا توجد أهداف حالياً.") and "صندوق" in (say([{"goal_name": "صندوق"}]) or ""), "٥ وبلا هدفٍ تقول ذلك، وأهدافُ المالك تبقى مذكورة")
save(hidden=[])
c = G._load_builtin_cfg()
check(c["hidden"] == [] and c["million_target"] == 750000 and c["growth_target_pct"] == 50, "٦ والاستعادةُ تعيده برقمه كما كان")
print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)

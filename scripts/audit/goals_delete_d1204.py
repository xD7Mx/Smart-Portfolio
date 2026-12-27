#!/usr/bin/env python3
"""حارسُ D1204 (المالك 2026-12-27): «اجعل الأهداف الاستثمارية قابلةً للحذف».

ثمّ: «الأساسيين اثنين، الأول هدف المليون الثاني استرداد المال، اجعل الاسم قابل للتعديل وبدون استعادة بل كخيارات مساعدة في
إضافة الأهداف». فالأصلُ هدفان، والمحذوفُ لا يعود بتعديل غيره، والاسمُ يُحفظ كما كتبه المالك، والمحادثةُ تتبع ذلك كلَّه.
والشاشةُ يقيسها dash_main_d1188.mjs (البند ٩).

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
c = G._load_builtin_cfg()
check(c["hidden"] == ["income"] and c["names"] == G.BUILTIN_NAMES, "١ الأصلُ هدفان: المليونُ واسترداد رأس المال")
save(million_target=750000, names={"million": "  بيت العمر  "})
c = G._load_builtin_cfg()
check(c["hidden"] == ["income"] and c["names"]["million"] == "بيت العمر" and "• بيت العمر: ثروتك 60,000" in (say() or "") and "8" in say(), "٢ الاسمُ يُعدَّل ويُحفظ، والمحادثةُ تقوله بهدفه", (say() or "").splitlines()[-2])
save(names={"million": "   ", "غريب": "س"})
check(G._load_builtin_cfg()["names"] == G.BUILTIN_NAMES, "٢ والاسمُ الفارغُ يعود إلى أصله، والمفتاحُ الغريبُ يُهمل")
save(hidden=["million", "غير معروف"], names={"million": None})
c = G._load_builtin_cfg()
check(c["hidden"] == ["million"] and c["million_target"] == 750000, "٢ المحذوفُ يُحفظ ورقمُه باقٍ، والاسمُ الغريبُ يُهمل", str(c))
save(growth_target_pct=50)
check(G._load_builtin_cfg()["hidden"] == ["million"], "٣ وتعديلُ هدفٍ آخر لا يعيد المحذوف")
a = say() or ""
check("المليون" not in a and "استرداد رأس المال" in a, "٤ والمحادثةُ لا تذكر ما حُذف", a.splitlines()[0] if a else "—")
save(hidden=["million", "income", "growth"])
check((say() or "").startswith("لا توجد أهداف حالياً.") and "صندوق" in (say([{"goal_name": "صندوق"}]) or ""), "٥ وبلا هدفٍ تقول ذلك، وأهدافُ المالك تبقى مذكورة")
save(hidden=[])
c = G._load_builtin_cfg()
check(c["hidden"] == [] and c["million_target"] == 750000 and c["growth_target_pct"] == 50, "٦ والقائمةُ الفارغةُ تعني الثلاثةَ كلَّها لا الأصل")


class _DB:                                                        # هدفُ المالك: الاسمُ يُعدَّل، والفارغُ لا يمحوه
    g = type("g", (), {"goal_name": "صندوق", "current_value": 0, "target_value": 100, "completion_percentage": 0})()

    async def execute(self, *_):
        return type("r", (), {"scalar_one_or_none": lambda s: _DB.g})()

    async def commit(self):
        pass


asyncio.run(G.update_goal(1, 40.0, " صندوق السفر ", _DB()))
a = _DB.g.goal_name
asyncio.run(G.update_goal(1, 50.0, "  ", _DB()))
check(a == "صندوق السفر" and _DB.g.goal_name == a and _DB.g.completion_percentage == 50, "٧ واسمُ هدف المالك يُعدَّل، والفارغُ لا يمحوه", a)
print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)

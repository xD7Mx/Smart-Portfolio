#!/usr/bin/env python3
"""حارسُ D851 — هيكلةُ المستشار الآليّ (المالك 2026-11-30: «المستشارُ الآليّ مو عاجبني — أعد هيكلته بالكامل»).
كان عشرةَ أقسامٍ متتابعةً في بطاقةٍ واحدة يضيع فيها القرار.
  ١ الحكمُ أوّلاً، ثمّ تبويباتٌ أربعة: اليوم · الهدف · لماذا · اسأل المستشار — والمختارُ يُتذكَّر.
  ٢ «اليوم»: عدُّ الأفعال، والأفعالُ بترتيب الإلحاح، و«احتفظ» سطرٌ واحد، والأوامرُ بخططها.
  ٣ «الهدف»: الخطّةُ والحلول؛ «لماذا»: النقاطُ والحمايةُ والمكتبة (وغيرُ المتوفّر يُسمّى)؛ «اسأل»: المحادثة — ولا قسمَ يُعرض مرّتين.

    python3 scripts/audit/advisor_tabs_d851.py
"""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
src = (ROOT / "frontend/src/components/governance/AutopilotCard.tsx").read_text(encoding="utf-8")
css = (ROOT / "frontend/src/styles/globals.css").read_text(encoding="utf-8")
fail = 0


def check(ok, label):
    global fail
    fail |= not ok
    print(f"{'PASS' if ok else 'FAIL'} {label}")


body = src[src.index("export default function AutopilotCard"):]
check('[["today", "اليوم"], ["goal", "الهدف"], ["why", "لماذا"], ["ask", "اسأل المستشار"]]' in src and 'localStorage.setItem("sp_ap_tab", t)' in src
      and body.index("{data.verdict}") < body.index('data-role="ap-tabs"'),
      "١ الحكمُ أوّلاً ثمّ تبويباتٌ أربعة، والمختارُ يُتذكَّر")
today = body[body.index('{tab === "today" && (<>'):body.index('{tab === "goal" && (<>')]
check('data-role="ap-counts"' in today and "sortActs(data.actions)" in today and 'a.action !== "احتفظ"' in today
      and 'data-role="ap-holds"' in today and "<RoboOrders />" in today,
      "٢ «اليوم»: عدُّ الأفعال، وترتيبُ الإلحاح، و«احتفظ» سطرٌ واحد، والأوامر")
goal = body[body.index('{tab === "goal" && (<>'):body.index('{tab === "why" && (<>')]
why = body[body.index('{tab === "why" && (<>'):body.index('{tab === "ask"')]
check("<GoalPlan />" in goal and "data.solutions" in goal and "data.points" in why and "data.protections" in why and "data.principles" in why
      and "غير متوفّر" in why and '{tab === "ask" && <AutopilotChat />}' in body
      and all(body.count(x) == 1 for x in ("<RoboOrders />", "<GoalPlan />", "<AutopilotChat />")),
      "٣ لكلّ قسمٍ تبويبُه ولا يُعرض مرّتين، وغيرُ المتوفّر يُسمّى")
check(".ap-tab { flex: 1 0 auto; min-height: 34px;" in css and "prefers-reduced-motion: reduce) { .ap-pane { animation: none; }" in css,
      "٣ هدفُ اللمس ≥ 32px والتبديلُ بانسيابيةٍ تحترم تقليلَ الحركة")
print("\nالنتيجة:", "نظيف ✔" if not fail else "عطب ✖")
sys.exit(fail)

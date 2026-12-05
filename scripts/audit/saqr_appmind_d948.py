#!/usr/bin/env python3
"""حارسُ D948 — صقر يقرأ عقلَ التطبيق الواحد (محرّكاته ونماذجه) لكلّ سهمٍ سعوديّ.

المالك (2026-12-05): «التعلّمُ نوعان: نوعٌ أنا أسقيه به من تطبيقي الشامل…».
قِيس قبلها: صقر يأخذ من محرّكات التطبيق الدرجةَ الماليةَ بوّابةً وحدها — لا السعرَ العادل ولا نجومَ تاسي ولا نموذجَ الأبحاث ولا صافيَ أصول الريت.

  ١ الملفُّ من مخازن التطبيق وحدها: فجوةُ السعر العادل بثقته، والدرجة، وسطورُ المحرّكات (‏app_mind) كما يقرؤها «رأيُ الذكاء»
  ٢ الشاهد: رخيصٌ بثقةٍ وشركةٌ جيّدة ⇒ يوافق الشراء؛ غالٍ أو ضعيفةٌ ماليّاً ⇒ يتحفّظ؛ ثقةٌ منخفضة أو لا تقييم ⇒ غير متوفّر
  ٣ المجلسُ السعوديُّ يحمل «تقارير الأبحاث» ثمّ «محرّكات التطبيق» بالترتيب، ومعه سطورُ الملفّ لقراءة صقر الأخيرة — والأمريكيُّ كما هو
  ٤ جمعُ الشواهد يملأ الملفَّ لكلّ مرشّحٍ سعوديّ، وقراءةُ صقر الأخيرة تزنه مع الشواهد

    python3 scripts/audit/saqr_appmind_d948.py
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
B = ROOT / "backend"
fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}" + (f" — {detail}" if detail else ""))


HARNESS = r'''
import inspect, json
from datetime import date
from app.services import lastgood, saqr_appmind as AM, saqr_council as SC
lastgood.save("market:fundamentals", {
    "1120": {"fair_value": 120.0, "fair_value_low": 105.0, "fair_value_high": 135.0, "fair_value_conf": "متوسطة", "finance_score": 75.0,
             "score_asof": date.today().isoformat()},
    "2010": {"fair_value": 80.0, "fair_value_conf": "متوسطة", "finance_score": 70.0, "score_asof": date.today().isoformat()},
    "3030": {"fair_value": 130.0, "fair_value_conf": "منخفضة", "finance_score": 70.0, "score_asof": date.today().isoformat()},
    "4040": {"fair_value": 100.0, "fair_value_conf": "متوسطة", "finance_score": 30.0, "score_asof": date.today().isoformat()}})
R = {}
f = AM.facts("1120", 100.0)
R["facts"] = {"up": f["up"], "score": f["score"], "fv_line": any("السعرُ العادل 120.00" in x and "105.00–135.00" in x for x in f["lines"]),
              "grade_line": any("الدرجةُ المالية 75" in x for x in f["lines"])}
v = lambda s, side="long": AM.member(side, AM.facts(s, 100.0))["v"]
R["member"] = {"cheap_good": v("1120"), "dear": v("2010"), "low_conf": v("3030"), "weak_co": v("4040"), "none": v("9999"), "dear_short": v("2010", "short")}
ev = {"side": "long", "market": "sa", "ccy": "ريال", "price": 100.0, "app": AM.facts("1120", 100.0)}
bd = SC.judge(ev)
R["roles"] = [m["role"] for m in bd["members"]][-2:]
R["roles_sa"] = list(SC.ROLES_SA)[-2:]
R["app_lines"] = len(bd.get("app_lines") or [])
bu = SC.judge({**ev, "market": "us", "ccy": "$"})
R["us"] = [m["role"] for m in bu["members"]] == list(SC.ROLES) and "app_lines" not in bu
R["collect"] = "AM.facts(s, c.get(\"price\"))" in inspect.getsource(SC.collect)
R["link"] = 'ctx["app_engines"] = bd["app_lines"]' in inspect.getsource(SC.link)
R["pool"] = 120.0 in SC._numbers({"app_engines": f["lines"]})
print("RESULT " + json.dumps(R, ensure_ascii=False, default=str))
'''
work = Path(tempfile.mkdtemp(prefix="sp_d948_"))
env = dict(os.environ, PYTHONPATH=str(B), SP_STATE_DIR=str(work), LASTGOOD_PATH=str(work / "lg.json"),
           JWT_SECRET="d948-test", APP_PASSWORD="pw-d948", SCHEDULER_ENABLED="false", TELEGRAM_ENABLED="false")
try:
    pr = subprocess.run([sys.executable, "-c", HARNESS], cwd=str(work), env=env, capture_output=True, text=True, timeout=180)
finally:
    subprocess.run(["rm", "-rf", str(work)])
line = next((x for x in pr.stdout.splitlines() if x.startswith("RESULT ")), None)
if not line:
    check(False, "السيناريو يعمل", (pr.stderr.strip().splitlines() or ["?"])[-1][:240])
else:
    R = json.loads(line[7:])
    f = R["facts"]
    check(f["up"] == 20.0 and f["score"] == 75.0 and f["fv_line"] and f["grade_line"],
          "١ الملفُّ من مخازن التطبيق: فجوةُ السعر العادل بنطاقه، والدرجة، وسطورُ المحرّكات", json.dumps(f, ensure_ascii=False))
    check(R["member"] == {"cheap_good": "ok", "dear": "warn", "low_conf": "na", "weak_co": "warn", "none": "na", "dear_short": "ok"},
          "٢ الشاهد: رخيصٌ بثقةٍ وشركةٌ جيّدة يوافق، والغالي أو الضعيفةُ ماليّاً تحفّظ، والثقةُ المنخفضةُ وغيابُ التقييم «غير متوفّر»",
          json.dumps(R["member"]))
    check(R["roles"] == ["تقارير الأبحاث", "محرّكات التطبيق"] == R["roles_sa"] and R["app_lines"] >= 2 and R["us"],
          "٣ المجلسُ السعوديُّ يحمل «تقارير الأبحاث» ثمّ «محرّكات التطبيق» ومعه سطورُ الملفّ، والأمريكيُّ كما هو",
          f"{R['roles']} · سطور {R['app_lines']} · الأمريكيّ {R['us']}")
    check(R["collect"] and R["link"] and R["pool"], "٤ جمعُ الشواهد يملأ الملفّ، وقراءةُ صقر الأخيرة تزنه وأرقامُه مقبولة",
          f"الجمع {R['collect']} · القراءة {R['link']} · الأرقام {R['pool']}")
print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)

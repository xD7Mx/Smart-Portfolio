#!/usr/bin/env python3
"""حارسُ D949 — صقر يتعلّم من نفسه: من نتائج صفقاته، ويسعى إلى ما لم يُحِط به.

المالك (2026-12-05): «… والنوعُ الآخر من صقر — يُحيط بما لم يُحِط به في كلّ شيء — من أجل التداول الخوارزميّ الآليّ».
قِيس قبلها: أوزانُ الشواهد ثابتة (‏W)، والمركزُ لا يحفظ حكمَ شواهده يومَ الدخول، ولا يعرف صقر ما ينقصه عن الأسهم التي يتابعها.

  ١ الدفتر: كلُّ مركزٍ يفتحه صقر (السعوديُّ والأمريكيّ) يحمل حكمَ كلِّ شاهدٍ ودرجتَه يومَ الدخول
  ٢ الدروس: لكلّ شاهدٍ حين وافق وحين تحفّظ — العددُ والفوزُ ومتوسّطُ العائد — والوزنُ المتكيّف بين نصفٍ ومرّةٍ ونصف ولا يتحرّك قبل عشر صفقات
  ٣ الحكم: الوزنُ المتكيّف يدخل درجةَ صقر، وبلا سجلٍّ تبقى الدرجةُ كما كانت
  ٤ القراءةُ الأخيرة تحمل سجلَّه (صدقُ كلِّ شاهدٍ وسجلُّه في السهم)، وتيليجرام يعرفه
  ٥ الفجوات: ما يتابعه بلا رأيٍ من تقارير الأبحاث أو بلا سعرٍ عادل — وتقاريرُ تلك الشركات تُقرأ أوّلاً

    python3 scripts/audit/saqr_learn_d949.py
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
import asyncio, inspect, json
from app.services import saqr_learn as SL, saqr_council as SC, saqr_sa as SSA, saqr_trader as SQ, saqr_brief as SB, research_desk as RD
R = {}
# ١
pos = SL.stamp({"id": "x"}, {"members": [{"role": "المسار", "v": "ok", "say": "…"}, {"role": "الأخبار", "v": "warn", "say": "…"}], "score": 77})
R["stamp"] = pos.get("council0") == [{"role": "المسار", "v": "ok"}, {"role": "الأخبار", "v": "warn"}] and pos.get("score0") == 77
R["wired"] = "SL.stamp(pos, best[\"board\"])" in inspect.getsource(SSA) and "SL.stamp(pos, bd)" in inspect.getsource(SQ)
# ٢ عشرون صفقة: «المسار» وافق في عشرٍ ربح ثمانياً، «الأخبار» وافق في عشرٍ ربح اثنتين، «الحجم» وافق في خمسٍ فقط
closed = []
for i in range(20):
    a = i < 10
    win = (i < 8) or (10 <= i < 12)
    cn = [{"role": "المسار", "v": "ok" if a else "na"}, {"role": "الأخبار", "v": "ok" if not a else "warn"}]
    if i < 5:
        cn.append({"role": "الحجم", "v": "ok"})
    closed.append({"symbol": "1120" if i < 3 else "2010", "pl": 10.0 if win else -5.0, "pl_pct": 10.0 if win else -5.0, "council0": cn, "reason_ar": "الهدف" if win else "الوقف"})
les = SL.lessons_of(closed)
les["factors"] = SL.factors_of(les)
R["les"] = {"n": les["n"], "rate": les["rate"], "path_ok": les["roles"]["المسار"]["ok"], "news_ok": les["roles"]["الأخبار"]["ok"],
            "factors": les["factors"], "sym": les["symbols"]["1120"]}
txt = SL.text(les, "1120")
R["text"] = any("«المسار»: حين وافق ربحتَ 8 من 10" in x and "×1.5" in x for x in txt) and any("وفي هذا السهم نفسه: 3 صفقةً" in x for x in txt)
# ٣ الوزنُ في الحكم
ev = {"side": "long", "market": "us", "ccy": "$", "price": 100, "tr": None}
SL.factors = lambda m: {}
s0 = SC.judge(ev)["score"]
SL.factors = lambda m: {r: 1.5 for r in SC.ROLES}
s1 = SC.judge(ev)["score"]
R["weights"] = {"plain": s0, "adapted": s1}
# ٤ القراءةُ الأخيرة وتيليجرام
SL.lessons = lambda m: les
seen = {}
async def fake_gem(parts, **k):
    seen["p"] = parts[0]["text"]
    return {"decision": "انتظار", "confidence": "منخفضة", "link": "", "conflict": "", "watch": ""}
RD._gemini = fake_gem
SL.factors = lambda m: {}
bd = SC.judge({**ev, "market": "sa", "ccy": "ريال"})
asyncio.run(SC.link("1120", "الراجحي", "sa", "long", bd, price=100))
R["link"] = "my_record" in seen.get("p", "") and "حين وافق ربحتَ 8 من 10" in seen.get("p", "")
R["brief"] = "SL.brief()" in inspect.getsource(SB.knowledge)
# ٥ الفجوات
SC.opportunities = lambda m, **k: {"1120": {}, "2010": {}}
SQ.load = lambda m="us": {"positions": [{"symbol": "7010"}], "closed": []}
from app.services import saqr_research as SR, lastgood
SR.current = lambda today=None: {"companies": {"1120": {"n": 1}}}
lastgood.save("market:fundamentals", {"2010": {"fair_value": 90.0}})
g = SL.gaps("sa")
R["gaps"] = {"watching": g["watching"], "no_research": g["no_research"], "no_fv": g["no_fair_value"]}
items = [{"company": "1120", "t": 1}, {"company": "7010", "t": 2}, {"t": 3}, {"company": "2010", "t": 4}]
R["prio"] = [x["t"] for x in SL.prioritize(items, set(g["no_research"]))]
R["ingest"] = "SL.prioritize(q, set(SL.gaps(\"sa\")[\"no_research\"]))" in inspect.getsource(RD.ingest)
print("RESULT " + json.dumps(R, ensure_ascii=False, default=str))
'''
work = Path(tempfile.mkdtemp(prefix="sp_d949_"))
env = dict(os.environ, PYTHONPATH=str(B), SP_STATE_DIR=str(work), LASTGOOD_PATH=str(work / "lg.json"),
           JWT_SECRET="d949-test", APP_PASSWORD="pw-d949", SCHEDULER_ENABLED="false", TELEGRAM_ENABLED="false")
try:
    pr = subprocess.run([sys.executable, "-c", HARNESS], cwd=str(work), env=env, capture_output=True, text=True, timeout=180)
finally:
    subprocess.run(["rm", "-rf", str(work)])
line = next((x for x in pr.stdout.splitlines() if x.startswith("RESULT ")), None)
if not line:
    check(False, "السيناريو يعمل", (pr.stderr.strip().splitlines() or ["?"])[-1][:240])
else:
    R = json.loads(line[7:])
    check(R["stamp"] and R["wired"], "١ كلُّ مركزٍ يحمل حكمَ شواهده ودرجتَه يومَ الدخول — في السوقين", f"الختم {R['stamp']} · الموصول {R['wired']}")
    L = R["les"]
    check(L["n"] == 20 and L["rate"] == 50.0 and L["path_ok"]["wins"] == 8 and L["path_ok"]["n"] == 10 and L["news_ok"]["wins"] == 2
          and L["factors"] == {"المسار": 1.5, "الأخبار": 0.5} and L["sym"] == {"n": 3, "wins": 3, "avg": 10.0} and R["text"],
          "٢ الدروس لكلّ شاهد، والوزنُ المتكيّف بين ×0.5 و×1.5 — و«الحجم» بخمس صفقاتٍ لا يتحرّك", json.dumps(L, ensure_ascii=False))
    w = R["weights"]
    check(w["adapted"] != w["plain"], "٣ الوزنُ المتكيّف يدخل درجةَ صقر، وبلا سجلٍّ تبقى كما كانت", json.dumps(w))
    check(R["link"] and R["brief"], "٤ القراءةُ الأخيرة تحمل سجلَّه، وتيليجرام يعرفه", f"القراءة {R['link']} · تيليجرام {R['brief']}")
    g = R["gaps"]
    check(g == {"watching": ["1120", "2010", "7010"], "no_research": ["2010", "7010"], "no_fv": ["1120", "7010"]} and R["prio"] == [2, 4, 1, 3] and R["ingest"],
          "٥ الفجوات: ما يتابعه بلا رأيٍ للأبحاث أو بلا سعرٍ عادل — وتقاريرُ تلك الشركات تُقرأ أوّلاً", json.dumps({**g, "prio": R["prio"]}, ensure_ascii=False))
print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)

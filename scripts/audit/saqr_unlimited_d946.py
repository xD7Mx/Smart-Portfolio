#!/usr/bin/env python3
"""حارسُ D946 — تعلّمُ صقر من مفكرة السوق غيرُ محدود.

المالك (2026-12-05): «تعلّمُ صقر خلِّه غيرَ محدودٍ على الخيارات التي ذكرتُها» (التقريرُ اليوميّ · الجزيرة كابيتال · الراجحي المالية · جدوى).

قِيس قبلها — خمسةُ أسقف:
  · الحفظ: خلاصةٌ أقدمُ من سنةٍ تُحذف (‏KEEP_NOTES_DAYS=365)
  · القراءة: نهاراً عشرةُ أيامٍ وستّةُ تقارير، وليلاً تسعون يوماً وستّةَ عشرَ تقريراً — وأرشيفُ الراجحي سنةٌ واثنتا عشرةَ صفحة
  · الاستخلاص: أوّلُ اثني عشرَ قطاعاً وعشرين شركةً وستّةِ مؤشّراتٍ وستّةِ مخاطر من كلّ تقرير
  · صقر: نافذةُ ثلاثة أسابيع، وعشرةُ قطاعات وستّةُ مؤشّرات وأربعُ مخاطر في رأس النموذج، ونصوصٌ مقصوصة
  · تيليجرام: ستّةٌ وخمسةٌ وأربعة

  ١ الحفظُ بلا حذف: خلاصةٌ عمرُها سنتان ونصف تبقى
  ٢ القراءةُ بلا سقف: الطابورُ يضمّ الأرشيفَ كلَّه، والليلُ بلا عدد، وأرشيفُ الراجحي حتى آخر صفحة (وحارسُ الحلقة بالمؤشّر المكرَّر)
  ٣ الاستخلاصُ كلُّ ما في التقرير: ثلاثون قطاعاً وخمسون شركة وخمسةَ عشرَ مؤشّراً واثنتا عشرةَ مخاطرة
  ٤ صقر يقرأ كلَّ ما قُرئ: تقريرٌ عمرُه سنتان في الخلاصة، والأحدثُ لكلّ بيتٍ يَنسخ الأقدم، وكلُّ القطاعات والشركات والمؤشّرات في رأس النموذج بلا قصّ
  ٥ وتيليجرام يعرف ذلك كلَّه

    python3 scripts/audit/saqr_unlimited_d946.py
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
from datetime import date, timedelta
from app.services import research_desk as RD, research_reports as RR, saqr_research as SR
R = {}
T = date(2026, 12, 5)
d = lambda k: (T - timedelta(days=k)).isoformat()
# ١
k = {"read": {"old": {"date": d(900)}}, "notes": [{"key": "old", "date": d(900)}, {"key": "new", "date": d(1)}]}
R["prune"] = len(RD.prune(k, T)["notes"])
# ٢
items = [{"url": f"u{i}", "date": d(i * 200), "kind": "تقرير شركة"} for i in range(6)]
R["queue"] = len(RD.queue(items, {}, T, None))
cli, allit, arc = inspect.getsource(RD.ingest_cli), inspect.getsource(RD._all_items), inspect.getsource(RR._arc)
R["cli"] = "budget=None if night" in cli and "days=None" in cli
R["arc"] = "_arc(full=True)" in allit and 'floor = "" if full' in arc and "after in seen" in arc
# ٣
obj = {"sectors": [{"name": f"قطاع{i}", "view": "إيجابي"} for i in range(30)],
       "companies": [{"name": f"شركة{i}", "symbol": f"{1000 + i}", "view": "سلبي"} for i in range(50)],
       "macro": [f"مؤشّر {i}" for i in range(15)], "risks": [f"خطر {i}" for i in range(12)]}
n = RD._clean_note(obj)
R["clean"] = [len(n["sectors"]), len(n["companies"]), len(n["macro"]), len(n["risks"])]
# ٤
long = "ملاحظةٌ طويلة " * 40
secs = ["البنوك", "التأمين", "الاتصالات", "الطاقة", "النقل", "الأدوية", "المرافق العامة", "الإعلام والترفيه", "إنتاج الأغذية", "المواد الأساسية",
        "الرعاية الصحية", "الخدمات المالية"]
notes = [{"source": "الجزيرة كابيتال", "date": d(730), "sectors": [{"name": "البنوك", "view": "إيجابي", "note": "قديم"}], "companies": [], "macro": ["مؤشّرٌ قديم 1.5%"], "risks": []},
         {"source": "الجزيرة كابيتال", "date": d(2), "sectors": [{"name": "البنوك", "view": "سلبي", "note": long}], "companies": [], "macro": [], "risks": []},
         {"source": "جدوى للاستثمار", "date": d(400), "sectors": [{"name": s, "view": "إيجابي", "note": ""} for s in secs],
          "companies": [{"symbol": f"{2000 + i}", "name": f"ش{i}", "view": "إيجابي"} for i in range(40)],
          "macro": [f"المؤشّر رقم {i} عند {i}.{i}%" for i in range(14)], "risks": [f"خطرٌ {i}" for i in range(9)]}]
D = SR.digest(notes, T)
b = D["sectors"]["البنوك"]
txt = SR.text_block(D)
R["digest"] = {"n": D["n"], "from": D["from"], "banks": [b["pos"], b["neg"], b["last"]], "sectors": len(D["sectors"]), "companies": len(D["companies"]),
               "macro": len(D["macro"]), "risks": len(D["risks"])}
R["text"] = {"all_secs": all(f"- {s}:" in txt for s in secs), "all_cos": all(f"({2000 + i})" in txt for i in range(40)),
             "all_macro": all(f"المؤشّر رقم {i} " in txt for i in range(14)), "old_macro": "مؤشّرٌ قديم" in txt, "full_note": long.strip() in txt}
# ٥
br = SR.brief(D)
R["brief"] = {"pos": len(br["قطاعات مستهدفة"]), "cos": len(br["رأيها في الشركات"]), "macro": len(br["مؤشرات اقتصادية"]), "risks": len(br["مخاطر"])}
print("RESULT " + json.dumps(R, ensure_ascii=False, default=str))
'''
work = Path(tempfile.mkdtemp(prefix="sp_d946_"))
env = dict(os.environ, PYTHONPATH=str(B), SP_STATE_DIR=str(work), LASTGOOD_PATH=str(work / "lg.json"),
           JWT_SECRET="d946-test", APP_PASSWORD="pw-d946", SCHEDULER_ENABLED="false", TELEGRAM_ENABLED="false")
try:
    pr = subprocess.run([sys.executable, "-c", HARNESS], cwd=str(work), env=env, capture_output=True, text=True, timeout=180)
finally:
    subprocess.run(["rm", "-rf", str(work)])
line = next((x for x in pr.stdout.splitlines() if x.startswith("RESULT ")), None)
if not line:
    check(False, "السيناريو يعمل", (pr.stderr.strip().splitlines() or ["?"])[-1][:240])
else:
    R = json.loads(line[7:])
    check(R["prune"] == 2, "١ الحفظُ بلا حذف: خلاصةٌ عمرُها سنتان ونصف تبقى", f"باقٍ {R['prune']} من 2")
    check(R["queue"] == 6 and R["cli"] and R["arc"], "٢ القراءةُ بلا سقف: الأرشيفُ كلُّه في الطابور، والليلُ بلا عدد، والراجحي حتى آخر صفحة",
          f"الطابور {R['queue']} من 6 (أقدمُها ألفُ يوم) · الليل {R['cli']} · الراجحي {R['arc']}")
    check(R["clean"] == [30, 50, 15, 12], "٣ الاستخلاصُ كلُّ ما في التقرير", f"قطاعات·شركات·مؤشّرات·مخاطر = {R['clean']} من [30, 50, 15, 12]")
    g, t = R["digest"], R["text"]
    check(g["n"] == 3 and g["banks"] == [1, 1, g["banks"][2]] and g["banks"][2] == "2026-12-03" and g["sectors"] == 12 and g["companies"] == 40
          and g["macro"] == 15 and g["risks"] == 9 and all(t.values()),
          "٤ صقر يقرأ كلَّ ما قُرئ — الأقدمُ حاضر، والأحدثُ لكلّ بيتٍ ينسخ الأقدم، وكلُّه في رأس النموذج بلا قصّ", json.dumps({**g, **t}, ensure_ascii=False))
    br = R["brief"]
    check(br == {"pos": 11, "cos": 40, "macro": 15, "risks": 9}, "٥ وتيليجرام يعرف ذلك كلَّه", json.dumps(br))
print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)

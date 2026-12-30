#!/usr/bin/env python3
"""حارسُ D1073 — منهجيّةُ صقر وسجلُّ فرضيّاتها (المالك 2026-12-16: «أريد أن نتطوّر بشكلٍ تصاعديٍّ وتراكميّ وليس ضرباتِ حظّ، حتى نخرج
بمنهجيّةٍ منضبطةٍ واعتماديّة على المدى القريب ثمّ المتوسّط ثمّ البعيد»).

  ١ المنهجيّةُ مكتوبةٌ بأقسامها: المبادئ · سُلَّمُ الدليل · معاييرُ الاعتماد · المقاييس · الإيقاع · إدارةُ التغيير · الآجال
  ٢ سجلُّ الفرضيّات صالح: لكلٍّ رقمٌ فريدٌ وفكرةٌ وحالٌ من أربع ودرجةٌ ودليلٌ وتاريخُ تسجيل
  ٢ب ومصدرُها (المالك · صقر · المنافس) — والمعاييرُ واحدة: فكرةُ المالك تُرفض إن لم تتفوّق (قرارُه)
  ٣ المعتمَدُ له قرارٌ في سجلّ الأعطال (‏registry.json) — ولا قرارَ مذكورٌ إلا وهو فيه
  ٤ كلُّ مسارٍ يعمل في صقر افتراضاً له فرضيّةٌ معتمدة — وما رُفضت فرضيّتُه لا يعمل إلا بأمر المالك (‏D1098)
  ٥ كلُّ حصّة مختبرٍ في الوسيط لها فرضيّةٌ في المختبر، ولا فرضيّةَ مختبرٍ بلا حصّة — والمرفوضُ لا يجري في المختبر
  ٦ كاشفُ المراجعة اليوميّة يعرض أحدثَ ما في سجلّ صقر وصفقاته المغلقة لا أقدمَه (‏D1103)
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
fail = 0


def check(ok, label, detail=""):
    global fail
    if not ok:
        fail = 1
    print(f"{'PASS' if ok else 'FAIL'} {label}{' — ' + detail if detail else ''}")


doc = (ROOT / "docs/SAQR_METHOD.md").read_text(encoding="utf-8") if (ROOT / "docs/SAQR_METHOD.md").exists() else ""
secs = ["## المبادئ", "## سُلَّم الدليل", "## معايير الاعتماد", "## المقاييس", "## الإيقاع", "## إدارة التغيير", "## الآجال"]
check(all(s in doc for s in secs) and "docs/saqr_hypotheses.json" in doc, "١ المنهجيّةُ مكتوبةٌ بأقسامها السبعة وتشير إلى سجلّ فرضيّاتها",
      " · ".join(s for s in secs if s not in doc))

try:
    H = json.loads((ROOT / "docs/saqr_hypotheses.json").read_text(encoding="utf-8"))["hypotheses"]
except Exception as e:                                            # noqa: BLE001
    H = []
    print("   تعذّرت قراءةُ السجلّ:", type(e).__name__)
ids = [h.get("id") for h in H]
ok2 = bool(H) and len(ids) == len(set(ids)) and all(
    re.fullmatch(r"H\d{3}", str(h.get("id"))) and h.get("idea") and h.get("evidence") and h.get("status") in ("adopted", "lab", "rejected", "unmeasurable")
    and isinstance(h.get("level"), int) and 0 <= h["level"] <= 5 and re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(h.get("recorded") or "")) for h in H)
check(ok2, "٢ سجلُّ الفرضيّات صالح: رقمٌ فريدٌ وفكرةٌ وحالٌ ودرجةٌ ودليلٌ وتاريخ", f"{len(H)} فرضيّة")
# ‏D1073 (المالك 2026-12-16: «يتمّ رفضُ أيّ فكرةٍ تكون غيرَ ناجحةٍ أو أسوأ ممّا هو متوفّرٌ حالياً، وحتى لو كانت منّي شخصياً»)
srcs = {h.get("source") for h in H}
owner_rej = [h["id"] for h in H if h.get("source") == "المالك" and h.get("status") == "rejected"]
check(H and srcs <= {"المالك", "صقر", "المنافس"} and all(h.get("source") for h in H) and "لا استثناء لمصدر الفكرة" in doc
      and "حتى لو كانت منّي شخصياً" in doc,
      "٢ب لكلّ فرضيّةٍ مصدرُها، والمعاييرُ واحدةٌ للمصادر كلّها — وفكرةُ المالك تُرفض إن لم تتفوّق",
      f"مرفوضٌ من المالك: {owner_rej}")

reg = {d["id"] for d in json.loads((ROOT / "scripts/audit/registry.json").read_text(encoding="utf-8"))["defects"]}
refs_bad = [(h["id"], r) for h in H for r in h.get("ref") or [] if r not in reg]
adopted_noref = [h["id"] for h in H if h.get("status") == "adopted" and not h.get("ref")]
check(not refs_bad and not adopted_noref, "٣ المعتمَدُ له قرارٌ في سجلّ الأعطال، وكلُّ قرارٍ مذكورٍ موجود", str(refs_bad or adopted_noref))

# ‏D1098: فرضيّةُ المسار الأولى هي حكمُه — والمسارُ يعمل افتراضاً متى اعتُمدت وحده
MAIN = {"dip": "H054", "rng": "H071", "fwd": "H001", "trend": "H014", "vol": "H015", "gap": "H024", "hi52": "H016"}
sys.path.insert(0, str(ROOT / "backend"))
_SB = tempfile.mkdtemp(prefix="sp_d1073_")
os.environ["LASTGOOD_PATH"] = os.path.join(_SB, "lastgood.json")
os.environ["SP_STATE_DIR"] = _SB
from app.services import saqr_trader as T  # noqa: E402
byid = {h.get("id"): h for h in H}
on = {k for m in ("us", "sa") for k in MAIN if T.cfg(T.fresh(1000, True, m)).get(k) and (k == "hi52") == (m == "sa")}
judged = {k for k, i in MAIN.items() if byid.get(i, {}).get("status") == "adopted" and byid[i].get("path") == k}
check(set(T.PATHS) == set(MAIN) and on == judged and "dip" in on, "٤ ما يعمل من المسارات افتراضاً هو ما اعتُمدت فرضيّتُه، وما رُفضت فرضيّتُه موقوف",
      f"يعمل {sorted(on)} · معتمد {sorted(judged)}")

src = (ROOT / "backend/app/services/broker_mirror.py").read_text(encoding="utf-8")
m = re.search(r"LABS = \{(.*?)\n\}", src, re.S)
labs = set(re.findall(r'"(lab-[a-z0-9-]+)"\s*:', m.group(1))) if m else set()
labs |= {"book-day"} if T.LAB_START.get("fwd") else set()             # ‏D1114: والراصدُ في محفظة التجارب فرضيّةٌ كحصص المختبر متى بدأ مفعَّلاً (‏H078 رُفضت فهو موقوف)
from app.services import broker_hunt as HU           # noqa: E402
labs |= {"hunt"} if not HU.OFF and '_hunt("seek")' in (ROOT / "backend/app/scheduler/scheduler.py").read_text(encoding="utf-8") else set()   # ‏D1131: وصيدُ العقود الرخيصة ما دام يعمل
from app.services import plan_gate as PG             # noqa: E402
labs |= set(PG.OWNER_RUN)                                             # ‏D1232: وما شغّله المالكُ باسمه قبل اختباره يُقاس وهو يعمل
hl = {h.get("lab") for h in H if h.get("status") == "lab"}
rej_labs = {h.get("lab") for h in H if h.get("status") == "rejected" and h.get("lab")}
check(labs and labs == hl and not (labs & rej_labs), "٥ كلُّ حصّة مختبرٍ لها فرضيّةٌ في المختبر، ولا مرفوضَ يجري فيه",
      f"الحصص {sorted(labs)} · الفرضيّات {sorted(x for x in hl if x)}")

# ‏D1103: السجلُّ والمغلقةُ يُكتب فيهما الأحدثُ أوّلاً — والكاشفُ كان يعرض آخرَ القائمة، فقرأ المشرفُ ليلةَ 2026-12-22 أسطرَ يوم 18 وحدها.
# يُكتب الدفترُ بدالّة السجلّ نفسِها في مجلّدٍ مؤقّت ثمّ يُشغَّل الكاشفُ عليه كما هو
st = T.fresh(1000, True, "us")
for i in range(30):
    T.log(st, "info", f"سطرٌ رقم {i:02d}")
    st["closed"] = [{"contract": f"C{i:02d}", "pl": 1.0, "pl_pct": 1.0, "reason_ar": "حارس", "closed": T._iso()}] + st["closed"]
T.save(st)
out = subprocess.run([sys.executable, str(ROOT / "scripts/audit/saqr_review_probe.py")], capture_output=True, text=True, timeout=120,
                     env={**os.environ, "PYTHONPATH": str(ROOT / "backend")}).stdout
seen, cl = re.findall(r"سطرٌ رقم (\d\d)", out), re.findall(r"\bC(\d\d)\b", out)
check(seen[:1] == ["29"] and "00" not in seen and cl[:1] == ["29"] and "00" not in cl, "٦ كاشفُ المراجعة اليوميّة يعرض أحدثَ سجلّ صقر ومغلقاته أوّلاً",
      f"السجلّ {seen[:1]}…{seen[-1:]} · المغلقة {cl[:1]}…{cl[-1:]}")

print("\nالنتيجة: " + ("عطب ✖" if fail else "نظيف ✔"))
sys.exit(fail)
